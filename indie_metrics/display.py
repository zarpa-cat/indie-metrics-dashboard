"""Rich terminal dashboard renderer."""

from __future__ import annotations

from typing import Any

from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

console = Console()


def _fmt_currency(value: float) -> str:
    if value >= 1_000:
        return f"${value:,.0f}"
    return f"${value:.2f}"


def _fmt_percent(value: float) -> str:
    return f"{value:.1f}%"


def _fmt_count(value: float) -> str:
    return f"{value:,.0f}"


def _trend_color(value: float, higher_is_better: bool = True) -> str:
    if value == 0:
        return "dim"
    return "green" if (value > 0) == higher_is_better else "red"


def make_metric_panel(title: str, value: str, subtitle: str = "", color: str = "cyan") -> Panel:
    content = Text(value, style=f"bold {color}", justify="center")
    if subtitle:
        content.append(f"\n{subtitle}", style="dim")
    return Panel(content, title=f"[bold]{title}[/bold]", border_style=color, expand=True)


def render_dashboard(charts: dict[str, dict[str, Any]], days: int = 30) -> None:
    """Render the full dashboard to the terminal."""
    from indie_metrics.charts import extract_latest_value, extract_summary

    console.rule(f"[bold cyan]Indie Metrics Dashboard[/bold cyan] — last {days} days")
    console.print()

    # --- Revenue row ---
    rev = charts.get("revenue", {})
    rev_summary = extract_summary(rev)
    rev_total = rev_summary.get("Revenue", 0.0)
    rev_txns = rev_summary.get("Transactions", 0.0)

    mrr = charts.get("mrr", {})
    mrr_summary = extract_summary(mrr)
    mrr_total = mrr_summary.get("Monthly Recurring Revenue (MRR)", 0.0) or extract_latest_value(mrr)

    actives = charts.get("actives", {})
    actives_val = extract_latest_value(actives)

    churn = charts.get("churn", {})
    churn_val = extract_latest_value(churn)

    conv = charts.get("conversion_to_paying", {})
    conv_val = extract_latest_value(conv)

    trial_conv = charts.get("trial_conversion_rate", {})
    trial_val = extract_latest_value(trial_conv)

    panels = [
        make_metric_panel(
            "Revenue",
            _fmt_currency(rev_total),
            f"{_fmt_count(rev_txns)} transactions",
            "green",
        ),
        make_metric_panel(
            "MRR",
            _fmt_currency(mrr_total),
            "monthly recurring",
            "cyan",
        ),
        make_metric_panel(
            "Active Subscribers",
            _fmt_count(actives_val),
            "current",
            "blue",
        ),
    ]
    console.print(Columns(panels, equal=True, expand=True))
    console.print()

    panels2 = [
        make_metric_panel(
            "Churn Rate",
            _fmt_percent(churn_val),
            "lower is better",
            "red" if churn_val > 5 else "yellow" if churn_val > 2 else "green",
        ),
        make_metric_panel(
            "Conversion to Paying",
            _fmt_percent(conv_val),
            "free → paid",
            "magenta",
        ),
        make_metric_panel(
            "Trial Conversion",
            _fmt_percent(trial_val),
            "trial → paid",
            "magenta",
        ),
    ]
    console.print(Columns(panels2, equal=True, expand=True))
    console.print()

    # --- Recent revenue table ---
    rev_values = rev.get("values", [])
    if rev_values:
        table = Table(title="Recent Daily Revenue", show_header=True, header_style="bold cyan")
        table.add_column("Date", style="dim", width=12)
        table.add_column("Revenue", justify="right")
        table.add_column("Transactions", justify="right")

        import datetime

        for row in rev_values[-14:]:  # last 14 days
            if len(row) >= 3:
                ts, rev_val, txn_val = row[0], row[1], row[2]
                day = datetime.date.fromtimestamp(ts).isoformat()
                table.add_row(
                    day,
                    _fmt_currency(rev_val),
                    _fmt_count(txn_val),
                )
        console.print(table)
        console.print()

    console.rule("[dim]Powered by RevenueCat Charts API[/dim]")
