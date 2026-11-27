"""
Cross-platform ICMP ping wrapper for measuring network latency, jitter, and packet loss.

Uses the operating system's native `ping` utility via subprocess so the benchmark
can run without requiring Administrator/root privileges for raw sockets.
"""

from dataclasses import dataclass
import platform
import re
import subprocess
from typing import Optional


@dataclass
class PingResult:
    """Holds network latency, jitter, and packet loss statistics for a single host."""
    host: str
    sent: int
    received: int
    packet_loss: float
    avg_ms: Optional[float] = None
    min_ms: Optional[float] = None
    max_ms: Optional[float] = None
    jitter_ms: Optional[float] = None

    @property
    def is_reachable(self) -> bool:
        """Return True if at least one ICMP echo reply was received."""
        return self.received > 0


def _calculate_jitter(rtts: list[float]) -> float:
    """
    Calculate jitter as the mean absolute difference between consecutive RTT values.

    High jitter indicates unstable latency spikes, which directly cause rubber-banding
    and micro-stutters in online games.
    """
    if len(rtts) < 2:
        return 0.0
    diffs = [abs(rtts[i] - rtts[i - 1]) for i in range(1, len(rtts))]
    return round(sum(diffs) / len(diffs), 2)


def ping_host(host: str, count: int = 5, timeout_seconds: float = 2.0) -> PingResult:
    """
    Ping a target host using the OS ping command and parse timing metrics.

    Args:
        host: Target IP address or hostname.
        count: Number of ICMP echo requests to send.
        timeout_seconds: Per-packet response timeout in seconds.
    """
    system = platform.system().lower()

    # Build OS-specific ping flags (Windows uses -n/-w in ms; Linux/macOS use -c/-W)
    if system == "windows":
        timeout_ms = int(timeout_seconds * 1000)
        cmd = ["ping", "-n", str(count), "-w", str(timeout_ms), host]
    else:
        # macOS expects -W in milliseconds, while Linux expects seconds
        timeout_val = str(int(timeout_seconds * 1000)) if system == "darwin" else str(int(timeout_seconds))
        cmd = ["ping", "-c", str(count), "-W", timeout_val, host]

    try:
        # Prevent flashing console windows when running from a windowed .exe on Windows
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        # Add a 5-second safety buffer so the subprocess finishes cleanly on slow timeouts
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=count * timeout_seconds + 5,
            creationflags=creation_flags,
        )
        output = proc.stdout
    except (subprocess.TimeoutExpired, OSError):
        return PingResult(host=host, sent=count, received=0, packet_loss=100.0)

    # Extract per-packet round-trip times (handles "time=42ms", "time<1ms", and "time=42.3 ms")
    matches = re.findall(r"time\s*([=<])\s*(\d+(?:\.\d+)?)\s*ms", output, re.IGNORECASE)

    # Approximate sub-millisecond "<1ms" replies as 0.5ms for numeric averaging
    rtts = [0.5 if op == "<" and float(val) == 1.0 else float(val) for op, val in matches[:count]]

    received = len(rtts)
    packet_loss = round(((count - received) / count) * 100.0, 1)

    if received == 0:
        return PingResult(host=host, sent=count, received=0, packet_loss=100.0)

    return PingResult(
        host=host,
        sent=count,
        received=received,
        packet_loss=packet_loss,
        avg_ms=round(sum(rtts) / received, 2),
        min_ms=round(min(rtts), 2),
        max_ms=round(max(rtts), 2),
        jitter_ms=_calculate_jitter(rtts),
    )


if __name__ == "__main__":
    # Standalone smoke test against Cloudflare and Google public DNS
    for ip in ["1.1.1.1", "8.8.8.8"]:
        result = ping_host(ip, count=4)
        print(result)