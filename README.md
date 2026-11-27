<p align="center">
  <img src="images/MR_logo_clean.png" alt="MR Logo" width="85" />
</p>

# 🎮 Gaming DNS Benchmarker — Cross-Platform Latency & Stability Suite

**End-to-end concurrent DNS benchmarking engine, Crimson Noir (ROG-inspired) CustomTkinter desktop application, and Rich terminal CLI built to optimize online gaming connectivity.**

[![Windows App](https://img.shields.io/badge/Windows-.exe%20Release-C71F24?style=flat&logo=windows&logoColor=white)](https://github.com/MikaelRadan/Gaming-DNS-Benchmarker/releases)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![GUI](https://img.shields.io/badge/GUI-CustomTkinter-10B981?style=flat)](https://github.com/TomSchimansky/CustomTkinter)
[![CLI](https://img.shields.io/badge/CLI-Rich-F59E0B?style=flat)](https://github.com/Textualize/rich)
[![DNS](https://img.shields.io/badge/Engine-dnspython-8B5CF6?style=flat)](https://www.dnspython.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-475569?style=flat)](#quick-start)

⬇️ **Standalone Windows Executable:** [Download `Gaming-DNS-Benchmarker.exe` (GitHub Releases)](https://github.com/MikaelRadan/Gaming-DNS-Benchmarker/releases)  
📄 **Deep-Dive Documentation:** [Engineering & Technical Report (`TECHNICAL_REPORT.md`)](TECHNICAL_REPORT.md)  
⚙️ **Editable Server Catalog:** [13 Gaming & Global DNS Config (`config/dns_servers.json`)](config/dns_servers.json)

This repository is organized into three integrated layers sharing one core engine:

* **Part 1 — Concurrent Probing & Scoring Engine (`src/`):** Privilege-free cross-platform ICMP probing (`pinger.py`), cache-bypassing UDP/53 resolution timing via `dnspython` (`dns_tester.py`), multi-threaded `ThreadPoolExecutor` orchestration (`runner.py`) with a stability-first scoring formula, and timestamped `CSV` / `JSON` export (`reporter.py`).
* **Part 2 — Crimson Noir / ROG Desktop Application (`gui.py` & `.exe`):** Non-blocking `CustomTkinter` desktop suite styled with a 60–30–10 obsidian-and-crimson palette, thread-safe live progress updates, one-click clipboard buttons, sub-1ms VPN/TUN interference alerts, and a standalone `PyInstaller` executable.
* **Part 3 — High-Speed Terminal Interface (`main.py`):** Scriptable `Rich` CLI benchmarker featuring live progress bars, color-coded quality tiers, a highlighted `Top Pick` recommendation card, and flexible CLI flags (`--no-save`, `--config`, `--output-dir`).

---

## 🖼️ Live Interface Previews

### 🖥️ Desktop Application (`Crimson Noir / ROG Theme`)
<p align="center">
  <img src="images/gui_preview.png" alt="Gaming DNS Benchmarker Desktop GUI" width="900" />
</p>

### ⌨️ Terminal Interface (`Rich CLI`)
<p align="center">
  <img src="images/cli_preview.png" alt="Gaming DNS Benchmarker Rich CLI" width="850" />
</p>

---

## 🖥️ Application Architecture & Core Capabilities

Built with a decoupled backend so both the desktop app and terminal runner execute identical network probes against **5 real-world gaming platforms** (`Steam`, `Riot Games`, `Activision`, `Epic Games`, and `PlayStation`):

* ⚡ **Concurrent Multi-Threaded Probing:** Dispatches all **13 DNS providers** in parallel via `ThreadPoolExecutor` (`as_completed`), streaming live progress callbacks to the UI and cutting total benchmark duration from over a minute down to seconds.
* 🎯 **Stability-First Gaming Score (`0–100`):** Penalizes **Jitter** (`1.50x`) and **Packet Loss** (`1.50x`) five times harder than raw **Avg Ping** (`0.30x`), surfacing servers that prevent rubber-banding and dropped hit registration rather than just chasing raw latency.
* 🛡️ **Privilege-Free & Windowless Execution:** Wraps native OS `ping` utilities with platform-normalized flags (Windows / Linux / macOS) and `CREATE_NO_WINDOW`—requiring zero Administrator/root rights and producing zero flashing CMD windows in `.exe` mode.
* 🔍 **Cache-Bypassing DNS Resolution:** Instantiates an isolated `dns.resolver.Resolver(configure=False)` timed with `time.perf_counter()`, measuring genuine upstream resolution speed without contamination from the operating system's local DNS cache.
* ⚠️ **Smart VPN / TUN Detection & `DNS Only` Handling:** Automatically detects local TUN adapter interception (`avg_ms <= 1.0`) with an advisory banner, and gracefully scores ICMP-blocked resolvers under a dedicated `DNS Only` tier instead of falsely marking them offline.
* 📋 **One-Click Copy & Timestamped Snapshots:** Highlights the `#1` working server in an emerald `Top Pick` card with instant clipboard copy buttons for both `Primary` and `Secondary` IPs, plus one-click `CSV` / `JSON` report exports into `results/`.

---

## 📊 Weighted Stability Scoring Snapshot

Full mathematical formulation, edge-case handling (`Offline` & `DNS Only`), and concurrency details are documented in [`TECHNICAL_REPORT.md`](TECHNICAL_REPORT.md):

| Metric | Penalty Weight | Why It Matters in Online Gaming |
| :--- | :---: | :--- |
| **Jitter (`ms`)** | `1.50x` | Latency spikes directly trigger rubber-banding and erratic movement prediction. |
| **Packet Loss (`%`)** | `1.50x` | Dropped packets cause unregistered shots, teleporting, and voice cutouts. |
| **DNS Fail Rate (`%`)** | `1.00x` | Failed lookups break game launchers, lobbies, and matchmaking endpoints. |
| **Avg Ping (`ms`)** | `0.30x` | Core responsiveness baseline—steady moderate ping beats spiky low ping. |
| **DNS Resolve (`ms`)** | `0.20x` | Governs login speed, store loading, and lobby server handshakes. |

---

## 🌐 Included DNS Providers

All 13 providers and target domains are fully customizable inside `config/dns_servers.json` without editing Python source code:

| # | Provider | Category | Primary IP | Secondary IP |
| :---: | :--- | :---: | :--- | :--- |
| 1 | **Cloudflare** | `Global` | `1.1.1.1` | `1.0.0.1` |
| 2 | **Google DNS** | `Global` | `8.8.8.8` | `8.8.4.4` |
| 3 | **Quad9** | `Global` | `9.9.9.9` | `149.112.112.112` |
| 4 | **OpenDNS** | `Global` | `208.67.222.222` | `208.67.220.220` |
| 5 | **AdGuard DNS** | `Global` | `94.140.14.14` | `94.140.15.15` |
| 6 | **Control D** | `Global` | `76.76.2.0` | `76.76.10.0` |
| 7 | **Yandex DNS** | `Global` | `77.88.8.8` | `77.88.8.1` |
| 8 | **Electro** | `Gaming` | `78.157.42.100` | `78.157.42.101` |
| 9 | **Radar Game** | `Gaming` | `10.202.10.10` | `10.202.10.11` |
| 10 | **403 Online** | `Gaming` | `10.202.10.202` | `10.202.10.102` |
| 11 | **Shecan** | `Gaming` | `178.22.122.100` | `185.51.200.2` |
| 12 | **Shelter** | `Gaming` | `94.103.125.157` | `94.103.125.158` |
| 13 | **Begzar** | `Gaming` | `185.55.226.26` | `185.55.225.25` |

---

## 🚀 Quick Start

### Option 1 — Standalone Windows Executable (Zero Setup)
1. Open the **[Releases](https://github.com/MikaelRadan/Gaming-DNS-Benchmarker/releases)** page.
2. Download **`Gaming-DNS-Benchmarker.exe`**.
3. Double-click to launch the desktop GUI and click **Start Benchmark**.

### Option 2 — Run from Source

```bash
# 1. Clone the repository
git clone [https://github.com/MikaelRadan/Gaming-DNS-Benchmarker.git](https://github.com/MikaelRadan/Gaming-DNS-Benchmarker.git)
cd Gaming-DNS-Benchmarker

# 2. Create and activate a virtual environment
python -m venv .venv

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

**Launch Desktop GUI:**
```bash
python gui.py
```

**Run CLI Benchmarker:**
```bash
# Standard benchmark (prints ranked table & saves CSV/JSON reports)
python main.py

# Fast console run without writing report files
python main.py --no-save

# Custom config or export directory
python main.py --config config/dns_servers.json --output-dir results
```

### Option 3 — Build Standalone `.exe` Locally

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "Gaming-DNS-Benchmarker" --add-data "config/dns_servers.json;config" --collect-all customtkinter gui.py
```

The portable executable is generated at `dist/Gaming-DNS-Benchmarker.exe`.

---

## 📂 Project Structure

```text
Gaming-DNS-Benchmarker/
├── config/
│   └── dns_servers.json      # Configurable DNS providers, gaming domains & runtime limits
├── images/
│   ├── MR_logo_clean.png     # Project branding logo
│   ├── gui_preview.png       # Crimson Noir / ROG desktop UI screenshot
│   └── cli_preview.png       # Rich CLI terminal output screenshot
├── src/
│   ├── __init__.py
│   ├── pinger.py             # Cross-platform ICMP ping wrapper (latency, jitter, packet loss)
│   ├── dns_tester.py         # Direct cache-bypassing DNS resolver via dnspython
│   ├── runner.py             # Concurrent ThreadPoolExecutor engine & weighted scoring model
│   └── reporter.py           # Rich terminal renderer & timestamped CSV/JSON exporter
├── gui.py                    # CustomTkinter desktop GUI entry point (PyInstaller-ready)
├── main.py                   # Argparse + Rich CLI entry point
├── README.md                 # Project overview, visual previews & quick-start guide
├── TECHNICAL_REPORT.md       # Deep-dive architecture, concurrency & scoring methodology
├── requirements.txt          # Pinned Python dependencies
└── .gitignore                # Excludes .venv/, results/, build/, dist/ & local OS files
```

---

<div align="center">
  <img src="images/MR_logo_clean.png" alt="MR Logo" width="52" />
  <p>Engineered by <strong><a href="https://github.com/MikaelRadan">Amir Hossein Pourramzan</a></strong></p>
</div>
