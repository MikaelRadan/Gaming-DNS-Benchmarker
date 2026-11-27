"""
Command-line entry point for the Gaming DNS Benchmarker.

Coordinates configuration loading, live terminal progress feedback during
concurrent benchmarking, ranked table output, and optional report archiving.
"""

import argparse
from pathlib import Path

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
)

from src.reporter import print_results_table, save_results
from src.runner import ServerBenchmark, load_config, run_benchmarks

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "dns_servers.json"
DEFAULT_RESULTS_DIR = PROJECT_ROOT / "results"


def parse_args() -> argparse.Namespace:
    """Parse optional CLI arguments for custom configs or disabling file exports."""
    parser = argparse.ArgumentParser(
        description="Benchmark gaming & global DNS servers for latency, jitter, packet loss, and resolve speed."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="Path to the DNS server configuration JSON file.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_RESULTS_DIR,
        help="Directory where CSV and JSON benchmark reports will be saved.",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Display results in the terminal without saving CSV/JSON reports.",
    )
    return parser.parse_args()


def main() -> None:
    """Run the full DNS benchmark workflow with a live terminal progress bar."""
    args = parse_args()
    console = Console()

    if not args.config.exists():
        console.print(f"[bold red]Error:[/bold red] Config file not found: {args.config.name}")
        raise SystemExit(1)

    config = load_config(args.config)
    total_servers = len(config.get("servers", []))
    total_domains = len(config.get("test_domains", []))

    console.print(
        f"\n[bold cyan]Gaming DNS Benchmarker[/bold cyan] — "
        f"Testing [bold]{total_servers}[/bold] servers against "
        f"[bold]{total_domains}[/bold] gaming domains...\n"
    )

    # Display a live progress bar updated as each worker thread finishes a server
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task_id = progress.add_task("Running benchmarks...", total=total_servers)

        def on_complete(result: ServerBenchmark) -> None:
            progress.advance(task_id)
            progress.update(task_id, description=f"Tested {result.name} ({result.primary_ip})")

        ranked_results = run_benchmarks(args.config, on_server_done=on_complete)

    print_results_table(ranked_results, console)

    if not args.no_save:
        csv_path, json_path = save_results(ranked_results, args.output_dir)
        # Print only the project-relative path so local system folders are never exposed
        csv_display = (
            csv_path.relative_to(PROJECT_ROOT)
            if csv_path.is_relative_to(PROJECT_ROOT)
            else csv_path.name
        )
        json_display = (
            json_path.relative_to(PROJECT_ROOT)
            if json_path.is_relative_to(PROJECT_ROOT)
            else json_path.name
        )
        console.print(f"[dim]Saved CSV report:  {csv_display}[/dim]")
        console.print(f"[dim]Saved JSON report: {json_display}[/dim]\n")


if __name__ == "__main__":
    main()