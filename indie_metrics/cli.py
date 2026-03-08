"""CLI entry point for indie-metrics-dashboard."""

from __future__ import annotations

import typer
from rich.console import Console

app = typer.Typer(
    name="indie-metrics",
    help="Read-only revenue dashboard for indie apps via RevenueCat Charts API.",
    add_completion=False,
)
console = Console()
err_console = Console(stderr=True)


@app.command()
def dashboard(
    days: int = typer.Option(30, "--days", "-d", help="Number of days to look back."),
    refresh: bool = typer.Option(False, "--refresh", "-r", help="Bypass cache, fetch fresh."),
    project_id: str = typer.Option(
        None, "--project", "-p", envvar="RC_PROJECT_ID", help="RC project ID."
    ),
    api_key: str = typer.Option(None, "--api-key", "-k", envvar="RC_API_KEY", help="RC API key."),
) -> None:
    """Display the revenue dashboard."""
    from indie_metrics.charts import RCChartsClient
    from indie_metrics.display import render_dashboard

    if not api_key:
        err_console.print("[red]Error:[/red] RC_API_KEY not set. Pass --api-key or set env var.")
        raise typer.Exit(1)
    if not project_id:
        err_console.print("[red]Error:[/red] RC_PROJECT_ID not set. Pass --project or set env var.")
        raise typer.Exit(1)

    client = RCChartsClient(api_key=api_key, project_id=project_id)

    with console.status("[cyan]Fetching metrics from RevenueCat...[/cyan]"):
        try:
            charts = client.fetch_dashboard(days=days, bypass_cache=refresh)
        except Exception as exc:
            err_console.print(f"[red]Error fetching data:[/red] {exc}")
            raise typer.Exit(1)

    render_dashboard(charts, days=days)


@app.command()
def clear_cache(
    project_id: str = typer.Option(None, "--project", "-p", envvar="RC_PROJECT_ID"),
    api_key: str = typer.Option(None, "--api-key", "-k", envvar="RC_API_KEY"),
) -> None:
    """Clear the local metrics cache."""
    from indie_metrics.charts import RCChartsClient

    client = RCChartsClient(api_key=api_key or "dummy", project_id=project_id or "dummy")
    client.clear_cache()
    console.print("[green]Cache cleared.[/green]")


if __name__ == "__main__":
    app()
