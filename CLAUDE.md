# CLAUDE.md — indie-metrics-dashboard codebase guide

## What this is

`indie-metrics-dashboard` is a read-only terminal dashboard for indie app revenue metrics,
powered by the RevenueCat Charts API. It fetches 6 core charts, caches results locally,
and renders a Rich terminal UI.

## Stack

- **Python 3.11+**, type annotations throughout
- **`uv`** for dependency management and running tools
- **`ruff`** for lint + format — always `uv run ruff`, never bare `ruff`
- **`pytest`** for tests
- **`httpx`** for HTTP (not urllib, not requests)
- **`diskcache`** for persistent cache (`~/.cache/indie-metrics/`)
- **`rich`** for terminal rendering
- **`typer`** for CLI

## Entry points

- `indie_metrics/cli.py` — Typer app, two commands: `dashboard` and `clear-cache`
- `indie_metrics/charts.py` — `RCChartsClient`, `extract_summary`, `extract_latest_value`
- `indie_metrics/display.py` — `render_dashboard`, formatters

## Conventions

- TDD: write tests before implementation
- Always `uv run ruff format` before committing (not bare `ruff format`)
- Auth: `RC_API_KEY` env var, `RC_PROJECT_ID` env var
- Cache TTL: 900s (15 min). Rate limit: 5 req/min — respect it.
- `realtime=false` is always passed to the Charts API (required for sandbox + most plans)

## Running

```bash
# Install
uv sync --extra dev

# Run dashboard (requires env vars)
RC_API_KEY=sk_... RC_PROJECT_ID=projXXX uv run indie-metrics dashboard

# Run with options
uv run indie-metrics dashboard --days 90 --refresh

# Tests
uv run pytest tests/ -v

# Lint + format
uv run ruff check .
uv run ruff format .
```

## RC Charts API notes

- Valid chart names: revenue, mrr, mrr_movement, arr, actives, actives_new, actives_movement,
  customers_active, customers_new, churn, subscription_status, subscription_retention,
  trials, trials_new, trials_movement, trial_conversion_rate, conversion_to_paying,
  refund_rate, ltv_per_customer, ltv_per_paying_customer, cohort_explorer
- **Funnels = dashboard-only** (not in Charts API)
- `values` format: `[unix_timestamp, segment_0, segment_1, ...]`
- `summary.total` is pre-computed — don't sum `values` manually
- `filtering_allowed` and `segmenting_allowed` vary by chart — check before using

## Testing approach

Tests mock httpx.get and use tmp_path for cache isolation.
No real RC API calls in the test suite — all fixtures use SAMPLE_CHART constant.
Cache tests verify hit/miss behavior and TTL semantics.
