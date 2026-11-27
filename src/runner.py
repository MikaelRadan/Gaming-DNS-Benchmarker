"""
Benchmark orchestration and gaming stability scoring engine.

Loads DNS server configurations, runs ICMP ping and DNS resolution tests
concurrently across a thread pool, and ranks providers using a weighted
scoring formula tailored for online gaming stability.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable, Optional

from src.dns_tester import DnsTestResult, test_dns_server
from src.pinger import PingResult, ping_host


@dataclass
class ServerBenchmark:
    """Aggregated ping metrics, DNS resolution metrics, and final gaming rank data."""
    name: str
    category: str
    primary_ip: str
    secondary_ip: str
    ping: PingResult
    dns: DnsTestResult
    score: float
    status: str


def load_config(config_path: Path) -> dict:
    """Load benchmark settings, target gaming domains, and DNS providers from JSON."""
    with config_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def calculate_score(ping: PingResult, dns: DnsTestResult) -> tuple[float, str]:
    """
    Compute a 0–100 gaming stability score (higher is better) and status label.

    Packet loss and jitter are penalized more heavily than raw latency because
    connection instability causes noticeably worse in-game lag than a steady ping.
    """
    # A server that cannot resolve domains is unusable regardless of ping response
    if not dns.is_working:
        return 0.0, "Offline"

    dns_fail_rate = 100.0 - dns.success_rate
    resolve_ms = dns.avg_resolve_ms or 0.0

    # Handle servers that block ICMP ping packets while still serving valid DNS queries
    if not ping.is_reachable:
        penalty = (resolve_ms * 0.25) + (dns_fail_rate * 1.2) + 15.0
        return max(1.0, round(100.0 - penalty, 1)), "DNS Only"

    avg_ping = ping.avg_ms or 0.0
    jitter = ping.jitter_ms or 0.0

    # Weighted penalty model prioritizing stability (jitter & packet loss) over raw speed
    penalty = (
        (avg_ping * 0.30)
        + (jitter * 1.50)
        + (resolve_ms * 0.20)
        + (ping.packet_loss * 1.50)
        + (dns_fail_rate * 1.00)
    )
    score = max(1.0, round(100.0 - penalty, 1))

    # Map numeric score to a human-readable quality tier
    if score >= 80:
        status = "Excellent"
    elif score >= 60:
        status = "Good"
    elif score >= 40:
        status = "Fair"
    else:
        status = "Poor"

    return score, status


def benchmark_single_server(
    server_cfg: dict,
    domains: list[str],
    settings: dict,
) -> ServerBenchmark:
    """Execute both ICMP ping and DNS lookup tests sequentially for one provider."""
    primary_ip = server_cfg["primary"]
    ping_count = settings.get("ping_count", 5)
    queries_per_domain = settings.get("dns_queries_per_domain", 2)
    timeout = settings.get("timeout_seconds", 2.0)

    # Measure network latency, jitter, and packet loss
    ping_result = ping_host(primary_ip, count=ping_count, timeout_seconds=timeout)

    # Measure actual DNS query resolution time across configured gaming domains
    dns_result = test_dns_server(
        primary_ip,
        domains=domains,
        queries_per_domain=queries_per_domain,
        timeout_seconds=timeout,
    )

    score, status = calculate_score(ping_result, dns_result)

    return ServerBenchmark(
        name=server_cfg["name"],
        category=server_cfg.get("category", "General"),
        primary_ip=primary_ip,
        secondary_ip=server_cfg.get("secondary", "-"),
        ping=ping_result,
        dns=dns_result,
        score=score,
        status=status,
    )


def run_benchmarks(
    config_path: Path,
    on_server_done: Optional[Callable[[ServerBenchmark], None]] = None,
) -> list[ServerBenchmark]:
    """
    Run benchmarks for all configured DNS servers concurrently and return ranked results.

    Args:
        config_path: Path to the JSON configuration file.
        on_server_done: Optional callback triggered as each server finishes (used for UI progress bars).
    """
    config = load_config(config_path)
    settings = config.get("settings", {})
    domains = config.get("test_domains", [])
    servers = config.get("servers", [])

    # Cap worker threads to the number of servers to avoid spawning idle threads
    max_workers = min(settings.get("max_workers", 10), max(1, len(servers)))

    results: list[ServerBenchmark] = []

    # Network I/O is wait-heavy, so multithreading cuts total benchmark time dramatically
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(benchmark_single_server, server, domains, settings)
            for server in servers
        ]
        # Process results as they complete rather than waiting for the slowest server
        for future in as_completed(futures):
            benchmark = future.result()
            results.append(benchmark)
            if on_server_done:
                on_server_done(benchmark)

    # Sort priority: (1) Working DNS first, (2) Highest score, (3) Fastest DNS resolve as tie-breaker
    results.sort(
        key=lambda r: (
            r.dns.is_working,
            r.score,
            -(r.dns.avg_resolve_ms if r.dns.avg_resolve_ms is not None else float("inf")),
        ),
        reverse=True,
    )
    return results


if __name__ == "__main__":
    # Standalone smoke test to verify end-to-end execution from the project root
    default_config = Path(__file__).resolve().parent.parent / "config" / "dns_servers.json"
    ranked = run_benchmarks(default_config)
    for rank, item in enumerate(ranked, start=1):
        print(
            f"#{rank} {item.name:<12} | IP: {item.primary_ip:<15} | "
            f"Score: {item.score:<5} | Status: {item.status:<9} | "
            f"Ping: {item.ping.avg_ms}ms | DNS: {item.dns.avg_resolve_ms}ms"
        )