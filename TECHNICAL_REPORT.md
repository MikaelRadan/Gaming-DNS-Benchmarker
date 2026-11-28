<p align="center">
  <img src="images/MR_logo_clean.png" alt="MR Logo" width="85" />
</p>

# 📄 Technical Report — Gaming DNS Benchmarker

**Deep-dive engineering documentation covering decoupled system architecture, multi-threaded network probing, weighted stability scoring, and privacy-by-design packaging.**

[![Release](https://img.shields.io/badge/Release-v1.0.0-C71F24?style=flat&logo=github&logoColor=white)](https://github.com/MikaelRadan/Gaming-DNS-Benchmarker/releases)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-CustomTkinter-10B981?style=flat)](https://github.com/TomSchimansky/CustomTkinter)
[![CLI](https://img.shields.io/badge/CLI-Rich-F59E0B?style=flat)](https://github.com/Textualize/rich)
[![DNS](https://img.shields.io/badge/Engine-dnspython-8B5CF6?style=flat)](https://www.dnspython.org/)

🏠 **Project Overview:** [Back to `README.md`](README.md)  
⬇️ **Standalone Windows Build:** [Download `Gaming-DNS-Benchmarker.exe` (`v1.0.0`)](https://github.com/MikaelRadan/Gaming-DNS-Benchmarker/releases)  
⚙️ **Runtime Configuration:** [Editable Server & Domain Catalog (`config/dns_servers.json`)](config/dns_servers.json)

---

## 🎯 1. Executive Summary & Engineering Goals

Online multiplayer games are uniquely sensitive to network instability. While casual web browsing masks latency variance behind buffering and browser caches, real-time game clients suffer directly from **jitter spikes** (rubber-banding), **packet loss** (dropped hit registration), and **slow or failing DNS resolution** (matchmaking timeouts and launcher login stalls).

**Gaming DNS Benchmarker** was engineered to diagnose these bottlenecks locally from the user's actual ISP route under five strict design constraints:

1. **Zero Administrative Privileges:** Measure ICMP latency, jitter, and packet loss without requiring root or Administrator permissions for raw sockets.
2. **True ISP Routing (Local Execution):** Run directly on the client machine (via CLI, Desktop GUI, or standalone `.exe`) rather than as a cloud web app—cloud servers only measure datacenter latency and cannot accurately probe regional gaming DNS routes.
3. **Decoupled Core Engine:** Maintain a single shared benchmarking backend (`src/`) consumed identically by both the `Rich` terminal interface (`main.py`) and the `CustomTkinter` desktop suite (`gui.py`).
4. **High-Throughput Concurrency:** Evaluate **13 DNS providers** across **5 major gaming platforms** in parallel so full benchmarks finish in seconds rather than stalling sequentially.
5. **Privacy-by-Design Distribution:** Prevent local machine paths, personal ISP benchmark logs, and temporary build artifacts from leaking into UI screenshots, exports, or version control.

---

## 🏗️ 2. System Architecture & Directory Structure

The codebase enforces strict separation of concerns across four layers: **Configuration**, **Network Probing**, **Orchestration & Scoring**, and **Presentation**.

```text
Gaming-DNS-Benchmarker/
├── config/
│   └── dns_servers.json          # Externalized provider catalog, target domains & runtime parameters
├── images/
│   ├── MR_logo_clean.png         # Branding assets for repository & technical documentation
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
├── README.md                     # User guide, visual previews & quick-start documentation
├── TECHNICAL_REPORT.md           # Engineering architecture & methodology (this document)
├── requirements.txt              # Pinned runtime dependencies
└── .gitignore                    # Excludes .venv/, results/, build/, dist/, *.spec & OS metadata
```

### 🔄 Data Flow Pipeline

```text
config/dns_servers.json
        │
        ▼
  src/runner.py  (ThreadPoolExecutor — concurrent per-provider workers)
   ├──▶ src/pinger.py      (OS ICMP ping → avg/min/max RTT, jitter, packet loss)
   └──▶ src/dns_tester.py  (Direct UDP/53 "A" lookups → avg/min/max resolve, success rate)
        │
        ▼
  Weighted Stability Scoring & Deterministic 3-Tier Ranking
        │
        ├──▶ main.py ──▶ src/reporter.py (Rich CLI Table + CSV/JSON Export)
        └──▶ gui.py  ──▶ CustomTkinter UI (Thread-Safe Progress + One-Click Copy + Export)
```

---

## 🔬 3. Low-Level Network Probing Methodology

### 3.1 Cross-Platform ICMP Probing (`src/pinger.py`)

Raw ICMP sockets in Python require elevated privileges (`CAP_NET_RAW` on Linux or Administrator rights on Windows). To keep the tool safe, portable, and frictionless for standard gaming setups, `ping_host()` wraps the operating system's native `ping` binary via `subprocess.run`:

* **OS Flag Normalization:** Automatically adapts command flags per platform—Windows uses `-n <count> -w <timeout_ms>`, macOS (`darwin`) uses `-c <count> -W <timeout_ms>`, and Linux uses `-c <count> -W <timeout_s>`.
* **Subprocess Watchdog:** Applies a hard process-level timeout of `(count * timeout_seconds) + 5` seconds so stalled network interfaces can never hang worker threads indefinitely.
* **Windowless Execution on Windows:** Passes `creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)` so launching the packaged `.exe` (`--windowed`) never spawns flashing console windows for concurrent ping subprocesses.
* **RTT Parsing & Sub-Millisecond Handling:** Extracts per-packet latencies using case-insensitive regex (`time\s*([=<])\s*(\d+(?:\.\d+)?)\s*ms`). Windows reports sub-millisecond replies as `time<1ms`; these are approximated as `0.5 ms` for numeric aggregation while preserving detection of local VPN/TUN interception.
* **Jitter Calculation:** Computed as the **Mean Absolute Difference** between consecutive round-trip times (instantaneous delay variation):

$$\text{Jitter} = \frac{1}{N - 1} \sum_{i=1}^{N-1} \left| \text{RTT}_i - \text{RTT}_{i-1} \right|$$

### 3.2 Direct DNS Resolution Benchmarking (`src/dns_tester.py`)

Standard OS lookups (`socket.gethostbyname`) are unsuitable for DNS benchmarking because they hit the operating system's local DNS cache and system-configured nameserver. `test_dns_server()` bypasses both completely:

* **Isolated Resolver:** Instantiates `dns.resolver.Resolver(configure=False)` and assigns `resolver.nameservers = [server_ip]` directly, enforcing strict per-query `timeout` and overall `lifetime` bounds (`2.0 s` default).
* **Gaming Domain Workload:** Queries IPv4 `"A"` records twice per domain (`queries_per_domain = 2`) across 5 gaming platform domains (`store.steampowered.com`, `riotgames.com`, `activision.com`, `epicgames.com`, `playstation.com`), totaling **10 direct queries per DNS provider**.
* **Monotonic Precision Timing:** Wraps each lookup in `time.perf_counter()` to measure resolution latency in milliseconds without vulnerability to system clock drift.
* **Fault Isolation:** Catches `NXDOMAIN`, `NoAnswer`, `NoNameservers`, `Timeout`, and generic `DNSException` per query so a single failed domain reduces `success_rate` cleanly instead of aborting the server's benchmark.

---

## ⚡ 4. Concurrency Model & Thread-Safe GUI

### 4.1 Multi-Threaded Orchestration (`src/runner.py`)

Because network probing is strictly I/O-bound, testing 13 servers sequentially (5 ICMP packets + 10 DNS queries each) would take over a minute under timeout conditions. `run_benchmarks()` dispatches one task per provider to a `ThreadPoolExecutor` capped at `min(max_workers, max(1, len(servers)))` (configurable via `dns_servers.json` with a safe fallback of `10`) to avoid spawning idle threads:

* **Streaming Completion Callbacks:** Iterates over `as_completed(futures)` rather than blocking on the slowest server, firing `on_server_done(result)` the moment each provider finishes. Both the `Rich` CLI progress bar and the desktop GUI progress bar consume this exact callback contract.
* **Deterministic 3-Tier Ranking:** Results are sorted in descending order using a composite tuple key:
  1. `dns.is_working` — working DNS servers always rank above offline ones.
  2. `score` — highest weighted stability score first.
  3. `-dns.avg_resolve_ms` — fastest DNS resolution breaks exact score ties.

### 4.2 Non-Blocking Desktop UI (`gui.py`)

Tkinter / CustomTkinter widgets must only be mutated on the main event-loop thread. To keep the interface responsive during network waits:

1. Clicking **Start Benchmark** disables action controls and spawns a background daemon thread (`threading.Thread(target=self._run_worker, daemon=True)`).
2. Each worker completion marshals UI updates safely back onto the main thread via `self.after(0, self._update_progress, ...)`.
3. Clipboard confirmation timers verify `button.winfo_exists()` before restoring button labels, preventing callback errors if the user immediately restarts a benchmark and destroys previous table rows.

---

## 📊 5. Weighted Gaming Stability Scoring Model

Raw latency alone is a poor predictor of online gaming experience—a steady `65 ms` connection plays far better than a `35 ms` connection suffering `15 ms` jitter or `10%` packet loss. `calculate_score()` implements a **0–100 penalty-based model** that penalizes instability five times harder than baseline ping.

### 5.1 Standard Reachable Providers

$$\text{Penalty} = (0.30 \times \text{Ping}_{\text{avg}}) + (1.50 \times \text{Jitter}) + (0.20 \times \text{Resolve}_{\text{avg}}) + (1.50 \times \text{PacketLoss}_{\%}) + (1.00 \times \text{DNSFailRate}_{\%})$$

$$\text{Score} = \max\big(1.0,\ \text{round}(100.0 - \text{Penalty},\ 1)\big)$$

| Metric | Penalty Multiplier | Engineering Rationale |
| :--- | :---: | :--- |
| **Jitter (`ms`)** | `1.50x` | High variance causes rubber-banding and erratic client-server prediction. |
| **Packet Loss (`%`)** | `1.50x` | Even minor loss rates cause dropped inputs, teleporting, and voice cutouts. |
| **DNS Fail Rate (`%`)** | `1.00x` | Failed lookups break game launchers, lobbies, and matchmaking endpoints. |
| **Avg Ping (`ms`)** | `0.30x` | Core responsiveness baseline—steady moderate ping beats spiky low ping. |
| **DNS Resolve (`ms`)** | `0.20x` | Impacts initial login and lobby transitions more than continuous gameplay ticks. |

### 5.2 Edge Cases & Quality Classification Tiers

* **Offline (`Score = 0.0`):** Assigned immediately when `dns.is_working` is `False` (zero successful DNS lookups), regardless of ICMP ping reachability.
* **DNS Only (`ICMP Blocked`):** Hardened DNS resolvers sometimes drop ICMP echo packets while serving port 53 queries normally. Rather than misclassifying them as offline, the engine applies a dedicated fallback formula with a fixed `15.0`-point uncertainty offset:

$$\text{Penalty}_{\text{DNS-Only}} = (0.25 \times \text{Resolve}_{\text{avg}}) + (1.20 \times \text{DNSFailRate}_{\%}) + 15.0$$

$$\text{Score}_{\text{DNS-Only}} = \max\big(1.0,\ \text{round}(100.0 - \text{Penalty}_{\text{DNS-Only}},\ 1)\big)$$

| Score Range | Status Tier | UI / CLI Indicator |
| :---: | :---: | :--- |
| `80.0 – 100.0` | **Excellent** | Bold Green (`#22c55e`) |
| `60.0 – 79.9` | **Good** | Green (`#4ade80`) |
| `40.0 – 59.9` | **Fair** | Yellow (`#facc15`) |
| `1.0 – 39.9` | **Poor** | Orange (`#fb923c`) |
| ICMP Blocked | **DNS Only** | Cyan (`#38bdf8`) |
| `0.0` | **Offline** | Bold Red (`#ef4444`) |

---

## 🧪 6. Empirical Observations & Methodological Limitations

> [!IMPORTANT]
> **VPN / TUN Adapter Interception:** When a system-wide VPN (TUN mode) is active, the virtual adapter answers ICMP echoes locally (`0.5 – 1.0 ms`) and routes all DNS traffic through one upstream tunnel, compressing differences across providers. Both `reporter.py` and `gui.py` detect when the Top Pick reports `avg_ms <= 1.0` and raise a **yellow advisory banner** prompting the user to disable VPNs for genuine ISP measurements.

Additional real-world measurement boundaries documented for transparency:

1. **Primary-IP Probing Scope:** Benchmarks actively probe each provider's **Primary IP** (`primary`), while exposing the paired **Secondary IP** (`secondary`) in the Top Pick card and CSV/JSON exports for router, OS, or console failover configuration.
2. **Upstream Resolver Caching:** Repeated `queries_per_domain` hits can benefit from the DNS provider's own warm cache on the second query. This intentionally mirrors real-world gaming sessions, where major platform domains remain hot on healthy recursive resolvers.
3. **Time-of-Day ISP Variance:** Because peering routes and ISP congestion fluctuate between off-peak and evening peak hours, each run represents a point-in-time snapshot—timestamped CSV and JSON exports enable repeatable before/after comparisons.

---

## 📦 7. Packaging, UI Engineering & Privacy-by-Design

* **Dual Path Resolution for `PyInstaller` (`gui.py`):** Standalone `--onefile` executables unpack bundled assets into a temporary read-only folder (`sys._MEIPASS`). `gui.py` splits path lookup cleanly into `_get_resource_root()` (reads `config/dns_servers.json` from `_MEIPASS`) and `_get_output_root()` (writes user CSV/JSON exports next to `sys.executable`).
* **Crimson Noir / ROG Visual Hierarchy:** The desktop theme enforces a **60–30–10 contrast ratio**—60% obsidian black (`#080708`), 30% dark charcoal surfaces (`#141114`) with warm ivory typography (`#F4E8DA`), and 10% crimson accents (`#C71F24` / `#F26A6D`)—while keeping semantic status colors (emerald, amber, coral) distinct for instant scannability.
* **Zero Local Path Exposure:** Both `main.py` and `gui.py` sanitize displayed export paths with `Path.relative_to()` so OS usernames and absolute directory trees never appear in terminal logs or screenshots. Local test outputs (`results/`), virtual environments (`.venv/`), and build artifacts (`build/`, `dist/`, `*.spec`) are strictly excluded via `.gitignore`.

> [!NOTE]
> The standalone executable is compiled directly from `gui.py` using `PyInstaller` with `--onefile --windowed` and bundled `config/dns_servers.json`—meaning both the source-run GUI and the portable `.exe` execute the exact same codebase.

---

<div align="center">
  <img src="images/MR_logo_clean.png" alt="MR Logo" width="52" />
  <p>Technical Documentation by <strong><a href="https://github.com/MikaelRadan">Amir Hossein Pourramzan</a></strong></p>
</div>
