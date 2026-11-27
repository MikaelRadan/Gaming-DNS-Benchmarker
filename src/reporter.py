"""
Terminal reporting and file export utilities for DNS benchmark results.

Renders ranked benchmark results as a color-coded Rich table with a top-pick
recommendation panel, and exports timestamped CSV and JSON reports.
"""

import csv
from datetime import datetime
import json
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.runner import ServerBenchmark


def _format_ms(value: Optional[float]) -> str:
    """Format a millisecond metric for display, falling back to N/A if unavailable."""
    return f"{value:.1f} ms" if value is not None else "N/A"


def _status_style(status: str) -> str:
    """Return a Rich color style string corresponding to a server's status tier."""
    styles = {
        "Excellent": "bold green",
        "Good": "green",
        "Fair": "yellow",
        "Poor": "dark_orange",
        "DNS Only": "cyan",
        "Offline": "bold red",
    }
    return styles.get(status, "white")


def print_results_table(results: list[ServerBenchmark], console: Console) -> None:
    """Render ranked benchmark results as a formatted table and highlight the best server."""
    table = Table(
        title="Gaming DNS Benchmark Results",
        show_header=True,
        header_style="bold magenta",
        border_style="bright_black",
    )

    table.add_column("Rank", justify="center", style="bold")
    table.add_column("Provider", style="bold white")
    table.add_column("Category", justify="center", style="dim")
    table.add_column("Primary IP", style="cyan")
    table.add_column("Avg Ping", justify="right")
    table.add_column("Jitter", justify="right")
    table.add_column("Loss", justify="right")
    table.add_column("DNS Resolve", justify="right")
    table.add_column("Score", justify="right", style="bold")
    table.add_column("Status", justify="center")

    for rank, item in enumerate(results, start=1):
        style = _status_style(item.status)
        table.add_row(
            f"#{rank}",
            item.name,
            item.category,
            item.primary_ip,
            _format_ms(item.ping.avg_ms),
            _format_ms(item.ping.jitter_ms),
            f"{item.ping.packet_loss:.1f}%",
            _format_ms(item.dns.avg_resolve_ms),
            f"[{style}]{item.score:.1f}[/{style}]",
            f"[{style}]{item.status}[/{style}]",
        )

    console.print()
    console.print(table)

    # Display a quick-copy recommendation box for the highest-ranked working DNS server
    working = [r for r in results if r.dns.is_working]
    if not working:
        console.print(
            Panel(
                "[bold red]No reachable DNS servers found.[/bold red]\n"
                "Check your internet connection or firewall settings and try again.",
                title="Recommendation",
                border_style="red",
            )
        )
        return

    best = working[0]
    recommendation = (
        f"[bold green]Best Gaming DNS:[/bold green] [bold white]{best.name}[/bold white] "
        f"({best.category}) — Score: [bold green]{best.score:.1f}/100[/bold green]\n"
        f"[cyan]Primary DNS:[/cyan]   {best.primary_ip}\n"
        f"[cyan]Secondary DNS:[/cyan] {best.secondary_ip}\n"
        f"[dim]Avg Ping: {_format_ms(best.ping.avg_ms)} | "
        f"Jitter: {_format_ms(best.ping.jitter_ms)} | "
        f"DNS Resolve: {_format_ms(best.dns.avg_resolve_ms)}[/dim]"
    )

    console.print()
    console.print(
        Panel(
            recommendation,
            title="Top Pick",
            border_style="green",
            expand=False,
        )
    )

    # Warn if suspiciously low (<1ms) ping times suggest a local VPN/TUN adapter is intercepting ICMP
    if best.ping.avg_ms is not None and best.ping.avg_ms <= 1.0:
        console.print(
            "[yellow]Note:[/yellow] Sub-1ms ping detected. If a VPN (TUN mode) is active, "
            "disable it to measure true ISP latency to each DNS server.\n"
        )


def _serialize_benchmark(rank: int, item: ServerBenchmark) -> dict:
    """Convert a ServerBenchmark object into a flat dictionary for CSV/JSON export."""
    return {
        "rank": rank,
        "name": item.name,
        "category": item.category,
        "primary_ip": item.primary_ip,
        "secondary_ip": item.secondary_ip,
        "score": item.score,
        "status": item.status,
        "ping_avg_ms": item.ping.avg_ms,
        "ping_min_ms": item.ping.min_ms,
        "ping_max_ms": item.ping.max_ms,
        "jitter_ms": item.ping.jitter_ms,
        "packet_loss_pct": item.ping.packet_loss,
        "dns_avg_resolve_ms": item.dns.avg_resolve_ms,
        "dns_success_rate_pct": item.dns.success_rate,
    }


def save_results(
    results: list[ServerBenchmark],
    output_dir: Path,
) -> tuple[Path, Path]:
    """
    Save ranked benchmark results to timestamped CSV and JSON files.

    Creates the target directory automatically if it does not already exist.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    rows = [
        _serialize_benchmark(rank, item)
        for rank, item in enumerate(results, start=1)
    ]

    csv_path = output_dir / f"benchmark_{timestamp}.csv"
    json_path = output_dir / f"benchmark_{timestamp}.json"

    # Export tabular report for spreadsheet analysis
    if rows:
        with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    # Export structured report with metadata for programmatic use
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "server_count": len(rows),
        "results": rows,
    }
    with json_path.open("w", encoding="utf-8") as json_file:
        json.dump(payload, json_file, indent=2)

    return csv_path, json_path