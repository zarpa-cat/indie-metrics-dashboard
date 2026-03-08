"""Tests for the RC Charts API client."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from indie_metrics.charts import (
    DASHBOARD_CHARTS,
    RCChartsClient,
    extract_latest_value,
    extract_summary,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_CHART = {
    "category": "revenue",
    "display_name": "Revenue",
    "start_date": 1741305600,
    "end_date": 1772841600,
    "resolution": "day",
    "segments": [
        {"display_name": "Revenue", "unit": "$"},
        {"display_name": "Transactions", "unit": "#"},
    ],
    "summary": {
        "total": {"Revenue": 1234.56, "Transactions": 89.0},
        "average": {"Revenue": 41.15, "Transactions": 2.97},
    },
    "values": [
        [1741305600, 0.0, 0.0],
        [1741392000, 50.0, 3.0],
        [1741478400, 100.0, 7.0],
        [1741564800, 75.5, 5.0],
    ],
    "last_computed_at": 1772899079307,
}


@pytest.fixture
def mock_client(tmp_path: Path) -> RCChartsClient:
    """Client wired to a temp cache dir (no real HTTP, no env vars needed)."""
    import diskcache

    client = RCChartsClient.__new__(RCChartsClient)
    client.api_key = "test_key"
    client.project_id = "proj_test"
    client.base_url = "https://api.revenuecat.com/v2/projects/proj_test/charts"
    client.cache = diskcache.Cache(str(tmp_path / "cache"))
    client.cache_ttl = 900
    return client


# ---------------------------------------------------------------------------
# extract_summary
# ---------------------------------------------------------------------------


def test_extract_summary_returns_totals():
    result = extract_summary(SAMPLE_CHART)
    assert result["Revenue"] == pytest.approx(1234.56)
    assert result["Transactions"] == pytest.approx(89.0)


def test_extract_summary_missing_key():
    assert extract_summary({}) == {}
    assert extract_summary({"summary": {}}) == {}


# ---------------------------------------------------------------------------
# extract_latest_value
# ---------------------------------------------------------------------------


def test_extract_latest_value_returns_most_recent_nonzero():
    # values: [ts, seg0, seg1] — latest nonzero seg0 is 75.5
    assert extract_latest_value(SAMPLE_CHART, 0) == pytest.approx(75.5)


def test_extract_latest_value_segment1():
    assert extract_latest_value(SAMPLE_CHART, 1) == pytest.approx(5.0)


def test_extract_latest_value_all_zero():
    chart = {"values": [[1741305600, 0.0, 0.0]]}
    assert extract_latest_value(chart, 0) == 0.0


def test_extract_latest_value_empty():
    assert extract_latest_value({}, 0) == 0.0


# ---------------------------------------------------------------------------
# RCChartsClient — caching
# ---------------------------------------------------------------------------


def test_cache_hit_avoids_http(mock_client: RCChartsClient):
    """Second call for the same chart should use cache, not HTTP."""
    cache_key = "proj_test:revenue:2026-01-01:2026-02-01:day"
    mock_client.cache.set(cache_key, SAMPLE_CHART, expire=900)

    with patch("httpx.get") as mock_get:
        result = mock_client.fetch_chart("revenue", "2026-01-01", "2026-02-01")
        mock_get.assert_not_called()

    assert result["display_name"] == "Revenue"


def test_cache_miss_makes_http_request(mock_client: RCChartsClient):
    """Cache miss should call the API and store the result."""
    mock_response = MagicMock()
    mock_response.json.return_value = SAMPLE_CHART
    mock_response.raise_for_status.return_value = None

    with patch("httpx.get", return_value=mock_response) as mock_get:
        result = mock_client.fetch_chart("revenue", "2026-01-01", "2026-02-01")
        mock_get.assert_called_once()

    assert result["display_name"] == "Revenue"

    # Result should now be cached
    cache_key = "proj_test:revenue:2026-01-01:2026-02-01:day"
    assert mock_client.cache.get(cache_key) is not None


def test_bypass_cache_forces_fresh_fetch(mock_client: RCChartsClient):
    """bypass_cache=True should skip cache and always hit the API."""
    cache_key = "proj_test:revenue:2026-01-01:2026-02-01:day"
    mock_client.cache.set(cache_key, {"stale": True}, expire=900)

    mock_response = MagicMock()
    mock_response.json.return_value = SAMPLE_CHART
    mock_response.raise_for_status.return_value = None

    with patch("httpx.get", return_value=mock_response) as mock_get:
        result = mock_client.fetch_chart("revenue", "2026-01-01", "2026-02-01", bypass_cache=True)
        mock_get.assert_called_once()

    assert result["display_name"] == "Revenue"


def test_clear_cache(mock_client: RCChartsClient):
    mock_client.cache.set("some_key", "some_value")
    assert mock_client.cache.get("some_key") == "some_value"
    mock_client.clear_cache()
    assert mock_client.cache.get("some_key") is None


# ---------------------------------------------------------------------------
# Dashboard chart list
# ---------------------------------------------------------------------------


def test_dashboard_charts_count():
    assert len(DASHBOARD_CHARTS) == 6


def test_dashboard_charts_are_strings():
    for chart in DASHBOARD_CHARTS:
        assert isinstance(chart, str)
        assert len(chart) > 0


# ---------------------------------------------------------------------------
# fetch_dashboard — rate-limit delay
# ---------------------------------------------------------------------------


def test_fetch_dashboard_calls_all_charts(mock_client: RCChartsClient):
    """fetch_dashboard should call fetch_chart for each dashboard chart."""
    mock_chart = {**SAMPLE_CHART}
    calls: list[str] = []

    def fake_fetch(name, start, end, resolution="day", bypass_cache=False):
        calls.append(name)
        return mock_chart

    mock_client.fetch_chart = fake_fetch  # type: ignore[method-assign]

    with patch("time.sleep"):  # don't actually wait
        result = mock_client.fetch_dashboard(days=30)

    assert set(calls) == set(DASHBOARD_CHARTS)
    assert len(result) == len(DASHBOARD_CHARTS)
