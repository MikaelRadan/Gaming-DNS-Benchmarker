"""
Direct DNS query benchmarker for measuring real domain resolution speed and reliability.

Uses `dnspython` with an isolated resolver configuration so queries hit each target
DNS server directly rather than falling back to the operating system's default DNS.
"""

from dataclasses import dataclass
import time
from typing import Optional
import dns.exception
import dns.resolver


@dataclass
class DnsTestResult:
    """Holds resolution latency and reliability statistics for a single DNS server IP."""
    server_ip: str
    queries_sent: int
    queries_succeeded: int
    success_rate: float
    avg_resolve_ms: Optional[float] = None
    min_resolve_ms: Optional[float] = None
    max_resolve_ms: Optional[float] = None

    @property
    def is_working(self) -> bool:
        """Return True if at least one DNS lookup succeeded."""
        return self.queries_succeeded > 0


def test_dns_server(
    server_ip: str,
    domains: list[str],
    queries_per_domain: int = 2,
    timeout_seconds: float = 2.0,
) -> DnsTestResult:
    """
    Query a specific DNS server directly for a list of gaming domains
    and measure resolution latency in milliseconds.

    Args:
        server_ip: IPv4 address of the DNS server to benchmark.
        domains: List of hostnames (e.g., gaming platforms) to resolve.
        queries_per_domain: Number of repeated lookups per domain to average variance.
        timeout_seconds: Maximum wait time per query and overall request lifetime.
    """
    # Bypass system DNS settings so every query targets only the specified server_ip
    resolver = dns.resolver.Resolver(configure=False)
    resolver.nameservers = [server_ip]
    resolver.timeout = timeout_seconds
    resolver.lifetime = timeout_seconds

    latencies: list[float] = []
    total_queries = len(domains) * queries_per_domain

    for domain in domains:
        for _ in range(queries_per_domain):
            # Use perf_counter for high-resolution monotonic timing unaffected by clock drift
            start = time.perf_counter()
            try:
                # Request IPv4 ("A") records to mirror standard game client connections
                resolver.resolve(domain, "A")
                elapsed_ms = (time.perf_counter() - start) * 1000.0
                latencies.append(elapsed_ms)
            except (
                dns.resolver.NXDOMAIN,
                dns.resolver.NoAnswer,
                dns.resolver.NoNameservers,
                dns.exception.Timeout,
                dns.exception.DNSException,
            ):
                # Treat failed or timed-out lookups as dropped queries without halting the run
                continue

    succeeded = len(latencies)
    success_rate = round((succeeded / total_queries) * 100.0, 1) if total_queries > 0 else 0.0

    if succeeded == 0:
        return DnsTestResult(
            server_ip=server_ip,
            queries_sent=total_queries,
            queries_succeeded=0,
            success_rate=0.0,
        )

    return DnsTestResult(
        server_ip=server_ip,
        queries_sent=total_queries,
        queries_succeeded=succeeded,
        success_rate=success_rate,
        avg_resolve_ms=round(sum(latencies) / succeeded, 2),
        min_resolve_ms=round(min(latencies), 2),
        max_resolve_ms=round(max(latencies), 2),
    )


if __name__ == "__main__":
    # Standalone smoke test against Cloudflare and Google public DNS
    sample_domains = ["store.steampowered.com", "riotgames.com", "playstation.com"]
    for ip in ["1.1.1.1", "8.8.8.8"]:
        result = test_dns_server(ip, sample_domains, queries_per_domain=2)
        print(result)