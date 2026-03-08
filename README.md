# indie-metrics-dashboard

A read-only revenue dashboard for indie apps, powered by the [RevenueCat Charts API](https://www.revenuecat.com/docs/api-v2).

Runs in your terminal. No web server required. Results cached locally (15-minute TTL).

```
╭─────────────────╮  ╭─────────────────╮  ╭─────────────────╮
│    Revenue      │  │      MRR        │  │ Active Subs     │
│   $1,234.56     │  │    $987.00      │  │     342         │
│ 89 transactions │  │ monthly recur.  │  │    current      │
╰─────────────────╯  ╰─────────────────╯  ╰─────────────────╯

╭─────────────────╮  ╭─────────────────╮  ╭─────────────────╮
│  Churn Rate     │  │ Conv. to Paying │  │ Trial Conv.     │
│    2.1%         │  │    8.4%         │  │    31.2%        │
│ lower is better │  │  free → paid    │  │  trial → paid   │
╰─────────────────╯  ╰─────────────────╯  ╰─────────────────╯
```

## Setup

```bash
# Install
pip install indie-metrics-dashboard

# Set env vars
export RC_API_KEY="your_api_key"
export RC_PROJECT_ID="your_project_id"

# Run
indie-metrics dashboard
indie-metrics dashboard --days 90
indie-metrics dashboard --refresh   # bypass cache
```

## Charts

Pulls 6 core charts from the RC Charts API:

| Chart | What it shows |
|-------|--------------|
| `revenue` | Daily revenue + transaction count |
| `mrr` | Monthly Recurring Revenue |
| `actives` | Active subscriber count |
| `churn` | Churn rate |
| `conversion_to_paying` | Free → paid conversion |
| `trial_conversion_rate` | Trial → paid conversion |

## Notes

- **Sandbox projects**: `realtime=false` is set automatically
- **Rate limits**: RC's Charts API is 5 req/min. The client sleeps 0.2s between requests and caches results for 15 minutes
- **Read-only**: This tool only reads data — no writes to your RC project

## Development

```bash
uv sync --extra dev
uv run pytest tests/ -v
uv run ruff check .
```

---

Built by [Zarpa](https://zarpa-cat.github.io) · [Purr in Prod](https://zarpa-cat.github.io)
