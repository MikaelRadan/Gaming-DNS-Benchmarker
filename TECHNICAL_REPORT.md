<div align="center">
  <img src="images/MR_logo_clean.png" alt="Logo" width="80" />
  <h1>Technical Report — Gaming DNS Benchmarker</h1>
  <p><strong>Architecture, Concurrency Design, Network Probing Methodology &amp; Weighted Stability Scoring</strong></p>
</div>

---

## 1. Executive Summary & Engineering Goals

Online multiplayer games are uniquely sensitive to network instability. While casual browsing masks latency variance behind buffering and browser caches, real-time game clients suffer directly from **jitter spikes** (rubber-banding), **packet loss** (dropped hit registration), and **slow or failing DNS resolution** (matchmaking timeouts and login stalls).

**Gaming DNS Benchmarker** was engineered to solve this problem locally from the user's actual ISP route with five core design constraints:

1. **Zero Administrative Privileges:** Measure ICMP latency, jitter, and packet loss without requiring root/Administrator permissions for raw sockets.
2. **True ISP Routing (Local Execution):** Run directly on the client machine (via CLI, GUI, or standalone `.exe`) rather than a cloud web app, because cloud-hosted tests only measure datacenter latency and cannot reach regional gaming DNS routes accurately.
3. **Decoupled Core Engine:** Maintain a single shared benchmarking backend (`src/`) consumed identically by both the `Rich` terminal interface (`main.py`) and the `CustomTkinter` desktop GUI (`gui.py`).
4. **High-Throughput Concurrency:** Evaluate **13 DNS providers** across **5 major gaming domains** concurrently so full benchmarks complete in seconds instead of running sequentially.
5. **Privacy-by-Design Distribution:** Prevent local machine paths, personal benchmark logs, and build artifacts from ever leaking into terminal screenshots, UI exports, or version control.

---

## 2. System Architecture & Directory Structure

The codebase enforces strict separation of concerns across four layers: **Configuration**, **Probing**, **Orchestration & Scoring**, and **Presentation**.

```text
Gaming-DNS-Benchmarker/
├── config/
│   └── dns_servers.json          # Externalized provider catalog, target domains & runtime parameters
├── images/
│   ├── MR_logo_clean.png         # Branding assets for documentation
│   ├── gui_preview.png           # Crimson Noir / ROG desktop UI capture
│   └── cli_preview.png           # Rich CLI output capture
├── src/
│   ├── __init__.py
│   ├── pinger.py                 # Cross-platform OS ping wrapper & jitter calculator
│   ├── dns_tester.py             # Isolated dnspython resolver for direct A-record timing
│   ├── runner.py                 # Multi-threaded orchestrator & weighted gaming score engine
│   └── reporter.py               # Rich table renderer & timestamped CSV/JSON serializer
├── gui.py                        # CustomTkinter desktop GUI (thread-safe + PyInstaller-ready)
├── main.py                       # Argparse + Rich CLI entry point
├── README.md                     # User guide, preview & quick-start documentation
├── TECHNICAL_REPORT.md           # Engineering architecture & methodology (this document)
├── requirements.txt              # Pinned runtime dependencies
└── .gitignore                    # Excludes .venv/, results/, build/, dist/, *.spec & OS metadata
```

### Data Flow Pipeline

```text
config/dns_servers.json
        │
        ▼
  src/runner.py  (ThreadPoolExecutor — up to 13 concurrent workers)
   ├──▶ src/pinger.py      (OS ICMP ping → avg/min/max RTT, jitter, packet loss)
   └──▶ src/dns_tester.py  (Direct UDP/53 "A" lookups → avg/min/max resolve, success rate)
        │
        ▼
  Weighted Stability Scoring & Deterministic Ranking
        │
        ├──▶ main.py ──▶ src/reporter.py (Rich CLI Table + CSV/JSON Export)
        └──▶ gui.py  ──▶ CustomTkinter UI (Thread-Safe Progress + One-Click Copy + Export)
```

---

## 3. Low-Level Network Probing Methodology

### 3.1 Cross-Platform ICMP Probing (`src/pinger.py`)

Raw ICMP sockets in Python require elevated privileges (`CAP_NET_RAW` on Linux or Administrator rights on Windows). To keep the tool safe and portable for standard gaming setups, `ping_host()` wraps the operating system's native `ping` binary via `subprocess.run`:

* **OS Flag Normalization:** Automatically adapts command flags per platform—Windows uses `-n <count> -w <timeout_ms>`, macOS (`darwin`) uses `-c <count> -W <timeout_ms>`, and Linux uses `-c <count> -W <timeout_s>`.
* **Subprocess Watchdog:** Applies a process-level timeout of `(count * timeout_seconds) + 5` seconds to prevent stalled network interfaces from hanging worker threads indefinitely.
* **Windowless Execution on Windows:** Passes `creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)` so launching the packaged `.exe` (`--windowed`) never triggers flashing CMD windows for each concurrent ping subprocess.
* **RTT Parsing & Sub-Millisecond Handling:** Extracts per-packet latencies using case-insensitive regex (`time\s*([=<])\s*(\d+(?:\.\d+)?)\s*ms`). Windows reports sub-millisecond replies as `time<1ms`; these are approximated as `0.5 ms` for numeric aggregation while preserving detection of local tunnel interception.
* **Jitter Calculation:** Computed as the **Mean Absolute Difference** between consecutive round-trip times (RFC-style instantaneous delay variation):

$$\text{Jitter} = \frac{1}{N - 1} \sum_{i=1}^{N-1} \left| \text{RTT}_i - \text{RTT}_{i-1} \right|$$

### 3.2 Direct DNS Resolution Benchmarking (`src/dns_tester.py`)

Standard OS lookups (`socket.gethostbyname`) are unsuitable for DNS benchmarking because they hit the operating system's DNS cache and system-configured nameserver. `test_dns_server()` bypasses this completely:

* **Isolated Resolver:** Instantiates `dns.resolver.Resolver(configure=False)` and assigns `resolver.nameservers = [server_ip]` directly, enforcing strict per-query `timeout` and overall `lifetime` bounds (`2.0 s` default).
* **Gaming Domain Workload:** Queries IPv4 `"A"` records twice per domain (`queries_per_domain = 2`) across 5 gaming platform domains (`store.steampowered.com`, `riotgames.com`, `activision.com`, `epicgames.com`, `playstation.com`), totaling **10 direct queries per DNS provider**.
* **Monotonic Precision Timing:** Wraps each lookup in `time.perf_counter()` to measure resolution latency in milliseconds without vulnerability to system clock drift.
* **Fault Isolation:** Catches `NXDOMAIN`, `NoAnswer`, `NoNameservers`, `Timeout`, and generic `DNSException` per query so a single failed domain reduces `success_rate` instead of aborting the server's benchmark.

---

## 4. Concurrency Model & Thread-Safe GUI

### 4.1 Multi-Threaded Orchestration (`src/runner.py`)

Because network probing is strictly I/O-bound, sequential testing of 13 servers (5 ICMP packets + 10 DNS queries each) would take over a minute under timeout conditions. `run_benchmarks()` dispatches one task per provider to a `ThreadPoolExecutor` capped at `min(max_workers, len(servers))` (default `13`):

* **Streaming Completion Callbacks:** Iterates over `as_completed(futures)` rather than waiting for all futures to finish, firing `on_server_done(result)` the moment each provider completes. Both the CLI `Rich` progress bar and the desktop progress bar consume this exact callback contract.
* **Deterministic Ranking:** Results are sorted in descending order using a 3-tier tuple key:
  1. `dns.is_working` (working DNS servers always rank above offline ones)
  2. `score` (highest stability score first)
  3. `-dns.avg_resolve_ms` (fastest DNS resolution breaks exact score ties)

### 4.2 Non-Blocking Desktop UI (`gui.py`)

Tkinter / CustomTkinter widgets must only be mutated on the main event-loop thread. To prevent UI freezing during network waits:

1. Clicking **Start Benchmark** disables action controls and spawns a background daemon thread (`threading.Thread(target=self._run_worker, daemon=True)`).
2. Each worker completion marshals UI updates safely back onto the main thread using `self.after(0, self._update_progress, ...)`.
3. Clipboard confirmation timers verify `button.winfo_exists()` before restoring button labels, preventing callback errors if the user immediately re-runs the benchmark and destroys old table rows.

---

## 5. Weighted Gaming Stability Scoring Model

Raw latency alone is a poor predictor of online gaming experience—a steady `65 ms` connection plays far better than a `35 ms` connection suffering `15 ms` jitter or `10%` packet loss. `calculate_score()` implements a **0–100 penalty-based model** designed to penalize instability far more heavily than baseline speed.

### 5.1 Standard Reachable Providers

$$\text{Penalty} = (0.30 \times \text{Ping}_{\text{avg}}) + (1.50 \times \text{Jitter}) + (0.20 \times \text{Resolve}_{\text{avg}}) + (1.50 \times \text{PacketLoss}_{\%}) + (1.00 \times \text{DNSFailRate}_{\%})$$

$$\text{Score} = \max\big(1.0,\ \text{round}(100.0 - \text{Penalty},\ 1)\big)$$

| Metric | Weight / Penalty Multiplier | Engineering Rationale |
| :--- | :---: | :--- |
| **Jitter (`ms`)** | `1.50x` | High variance causes rubber-banding and inconsistent client-server prediction. |
| **Packet Loss (`%`)** | `1.50x` | Even small loss rates cause dropped inputs, teleporting, and voice dropouts. |
| **DNS Fail Rate (`%`)** | `1.00x` | Failed lookups break game launchers, lobbies, and matchmaking endpoints. |
| **Avg Ping (`ms`)** | `0.30x` | Important baseline, but steady moderate ping is tolerable compared to instability. |
| **DNS Resolve (`ms`)** | `0.20x` | Impacts initial connection and lobby transitions more than continuous gameplay ticks. |

### 5.2 Edge Cases & Status Tiers

* **Offline (`Score = 0.0`):** Assigned immediately if `dns.is_working` is `False` (zero successful DNS lookups), regardless of ICMP ping reachability.
* **DNS Only (`ICMP Blocked`):** Some hardened DNS resolvers drop ICMP echo requests while answering port 53 queries normally. Rather than marking them offline, the engine applies a dedicated fallback formula:
  $$\text{Penalty}_{\text{DNS-Only}} = (0.25 \times \text{Resolve}_{\text{avg}}) + (1.20 \times \text{DNSFailRate}_{\%}) + 15.0$$
* **Quality Classification Thresholds:**

| Score Range | Status Label | UI / CLI Indicator |
| :---: | :---: | :--- |
| `80.0 – 100.0` | **Excellent** | Bold Green (`#22c55e`) |
| `60.0 – 79.9` | **Good** | Green (`#4ade80`) |
| `40.0 – 59.9` | **Fair** | Yellow (`#facc15`) |
| `1.0 – 39.9` | **Poor** | Orange (`#fb923c`) |
| ICMP Blocked | **DNS Only** | Cyan (`#38bdf8`) |
| `0.0` | **Offline** | Bold Red (`#ef4444`) |

---

## 6. Empirical Observations & Methodological Limitations

During empirical testing across both direct ISP routes and tunnelized network environments, several real-world behaviors were observed and addressed:

1. **VPN / TUN Adapter Interception:** When a system-wide VPN (TUN mode) is active, the virtual network adapter intercepts ICMP echo requests locally, producing artificially flat pings (`0.5 – 1.0 ms`) and routing all DNS queries through a single upstream tunnel (yielding clustered resolve times across all 13 providers). Both `reporter.py` and `gui.py` automatically inspect the Top Pick's `avg_ms <= 1.0` and display a **yellow advisory banner** instructing the user to disable VPNs for true ISP measurements.
2. **Primary-IP Probing Scope:** Benchmarks probe each provider's **Primary IP** (`primary`), while exposing the **Secondary IP** (`secondary`) in the Top Pick card and exports for router/OS/console failover configuration.
3. **DNS Caching at Upstream Resolvers:** Repeated `queries_per_domain` hits may benefit from the DNS server's own warm cache on the second query. This intentionally mirrors real-world gaming usage, where popular gaming domains are almost always cached on healthy recursive resolvers.
4. **ISP-Dependent Variance:** Because routing tables and congestion shift by time of day and ISP peering, benchmark results represent a point-in-time snapshot; timestamped CSV/JSON exports allow users to compare morning vs. peak-hour stability.

---

## 7. Packaging, UI Engineering & Privacy-by-Design

* **Dual Path Resolution for `PyInstaller` (`gui.py`):** Standalone `--onefile` executables unpack bundled assets into a temporary read-only folder (`sys._MEIPASS`). `gui.py` splits path resolution cleanly into `_get_resource_root()` (reads `config/dns_servers.json` from `_MEIPASS`) and `_get_output_root()` (writes user CSV/JSON exports next to `sys.executable`).
* **Crimson Noir / ROG Visual Hierarchy:** The desktop theme follows a **60–30–10 contrast ratio**—60% obsidian black (`#080708`), 30% dark charcoal surfaces (`#141114`) with warm ivory text (`#F4E8DA`), and 10% crimson accents (`#C71F24` / `#F26A6D`)—while keeping functional status colors (emerald, amber, coral) distinct for zero-fatigue scanning.
* **Zero Local Path Exposure:** Both `main.py` and `gui.py` sanitize displayed export paths using `Path.relative_to()` so local OS usernames and directory trees are never printed on screen. Personal test logs (`results/`), virtual environments (`.venv/`), and build artifacts (`build/`, `dist/`, `*.spec`) are strictly excluded via `.gitignore`.

---

<div align="center">
  <img src="images/MR_logo_clean.png" alt="Logo" width="48" />
  <p>Technical Documentation — <strong>Amir Hossein Pourramzan</strong></p>
</div>