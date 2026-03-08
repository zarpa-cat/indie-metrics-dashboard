"""RevenueCat Charts API client with caching."""

from __future__ import annotations

import os
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import diskcache
import httpx

# Charts that matter for an indie app revenue dashboard
DASHBOARD_CHARTS = [
    "revenue",
    "mrr",
    "actives",
    "churn",
    "conversion_to_paying",
    "trial_conversion_rate",
]

CACHE_TTL = 900  # 15 minutes — safe given RC's 5 req/min rate limit
CACHE_DIR = Path.home() / ".cache" / "indie-metrics"
REQUEST_DELAY = 0.2  # seconds between requests (conservative for 5 req/min)


class RCChartsClient:
    """Read-only RevenueCat Charts API client with disk-based caching."""

    def __init__(
        self,
        api_key: str | None = None,
        project_id: str | None = None,
        cache_ttl: int = CACHE_TTL,
    ):
        self.api_key = api_key or os.environ["RC_API_KEY"]
        self.project_id = project_id or os.environ["RC_PROJECT_ID"]
        self.base_url = f"https://api.revenuecat.com/v2/projects/{self.project_id}/charts"
        self.cache = diskcache.Cache(str(CACHE_DIR))
        self.cache_ttl = cache_ttl

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
        }

    def fetch_chart(
        self,
        chart_name: str,
        start: str,
        end: str,
        resolution: str = "day",
        bypass_cache: bool = False,
    ) -> dict[str, Any]:
        """Fetch a single chart. Returns cached result if fresh."""
        cache_key = f"{self.project_id}:{chart_name}:{start}:{end}:{resolution}"

        if not bypass_cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached  # type: ignore[return-value]

        resp = httpx.get(
            f"{self.base_url}/{chart_name}",
            headers=self._headers(),
            params={
                "start_time": start,
                "end_time": end,
                "realtime": "false",
                "resolution": resolution,
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        self.cache.set(cache_key, data, expire=self.cache_ttl)
        return data

    def fetch_dashboard(
        self,
        days: int = 30,
        bypass_cache: bool = False,
    ) -> dict[str, dict[str, Any]]:
        """Fetch all dashboard charts for the last N days."""
        end = date.today().isoformat()
        start = (date.today() - timedelta(days=days)).isoformat()

        results: dict[str, dict[str, Any]] = {}
        for i, chart in enumerate(DASHBOARD_CHARTS):
            if i > 0:
                time.sleep(REQUEST_DELAY)
            results[chart] = self.fetch_chart(chart, start, end, bypass_cache=bypass_cache)

        return results

    def clear_cache(self) -> None:
        """Evict all cached chart data."""
        self.cache.clear()


def extract_summary(chart_data: dict[str, Any]) -> dict[str, Any]:
    """Pull the summary totals from a chart response."""
    return chart_data.get("summary", {}).get("total", {})


def extract_latest_value(chart_data: dict[str, Any], segment_index: int = 0) -> float:
    """Get the most recent non-zero data point for a chart segment."""
    values = chart_data.get("values", [])
    # Walk backwards to find a non-null value (recent data can lag)
    for row in reversed(values):
        if len(row) > segment_index + 1:
            val = row[segment_index + 1]
            if val is not None and val != 0:
                return float(val)
    return 0.0
