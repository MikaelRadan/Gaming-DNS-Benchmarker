<div align="center">
  <img src="images/MR_logo_clean.png" alt="Logo" width="95" />
  <h1>Gaming DNS Benchmarker</h1>
  <p><strong>Fast, concurrent Gaming &amp; Global DNS benchmarker with a Crimson Noir (ROG-inspired) desktop GUI and a Rich CLI.</strong></p>

  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-C71F24?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/GUI-CustomTkinter-141114?style=for-the-badge" alt="CustomTkinter" />
    <img src="https://img.shields.io/badge/CLI-Rich-141114?style=for-the-badge" alt="Rich CLI" />
    <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-C71F24?style=for-the-badge" alt="Cross-Platform" />
  </p>

  <p>
    <a href="#preview">Preview</a> •
    <a href="#features">Features</a> •
    <a href="#quick-start">Quick Start</a> •
    <a href="#included-dns-providers">DNS Providers</a> •
    <a href="#project-structure">Architecture</a> •
    <a href="TECHNICAL_REPORT.md">Technical Report</a>
  </p>
</div>

---

## Overview

Online gaming performance depends on more than raw ping—unstable **jitter**, silent **packet loss**, and sluggish **DNS resolution** cause matchmaking delays, login failures, and latency spikes. **Gaming DNS Benchmarker** concurrently tests **13 curated Gaming & Global DNS providers** directly from your connection against major gaming platforms (Steam, Riot Games, Activision, Epic Games, and PlayStation), ranks them with a weighted stability score, and lets you copy the winning DNS in one click.

> For a deep dive into the concurrency architecture, ICMP/DNS probing design, and weighted scoring formula, read the **[Technical Report](TECHNICAL_REPORT.md)**.

---

## Preview

### Desktop GUI (Crimson Noir / ROG Theme)
<p align="center">
  <img src="images/gui_preview.png" alt="Gaming DNS Benchmarker Desktop GUI" width="900" />
</p>

### Terminal Interface (Rich CLI)
<p align="center">
  <img src="images/cli_preview.png" alt="Gaming DNS Benchmarker CLI Output" width="850" />
</p>

---

## Features

- **Dual Interface (GUI + CLI):** Use the dark-themed `CustomTkinter` desktop app (or standalone `.exe`) or run fast benchmarks straight from your terminal with `Rich`.
- **Concurrent Multi-Threaded Engine:** Benchmarks all 13 DNS providers in parallel using `ThreadPoolExecutor` for results in seconds.
- **Real Network Metrics:** Measures ICMP ping (`avg`, `min`, `max`), **jitter**, **packet loss**, and direct **DNS resolution speed** via `dnspython` (bypassing your OS DNS cache).
- **No Admin Privileges Required:** Uses native OS ping wrappers cleanly without raw socket permissions or flashing console windows.
- **One-Click Copy & Top Pick Card:** Automatically highlights the #1 working DNS server with instant clipboard buttons for Primary and Secondary IPs.
- **Smart VPN Detection:** Detects sub-1ms local TUN/VPN interception and alerts you to disable VPNs for true ISP measurements.
- **Timestamped Exports:** Export benchmark snapshots to both **CSV** and **JSON** for logging and comparison.

---

## Quick Start

### Option 1: Standalone Windows Executable (No Python Required)
1. Go to the **[Releases](https://github.com/MikaelRadan/Gaming-DNS-Benchmarker/releases)** page.
2. Download **`Gaming-DNS-Benchmarker.exe`**.
3. Double-click to launch and hit **Start Benchmark**.

### Option 2: Run from Source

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
# Standard run (prints ranked table & saves CSV/JSON to results/)
python main.py

# Quick run without saving report files
python main.py --no-save

# Custom config or output directory
python main.py --config config/dns_servers.json --output-dir results
```

---

## Included DNS Providers

All 13 providers are configurable via `config/dns_servers.json` (you can easily add, remove, or edit servers and test domains without touching the source code):

| # | Provider | Category | Primary IP | Secondary IP |
| :---: | :--- | :---: | :--- | :--- |
| 1 | **Cloudflare** | Global | `1.1.1.1` | `1.0.0.1` |
| 2 | **Google DNS** | Global | `8.8.8.8` | `8.8.4.4` |
| 3 | **Quad9** | Global | `9.9.9.9` | `149.112.112.112` |
| 4 | **OpenDNS** | Global | `208.67.222.222` | `208.67.220.220` |
| 5 | **AdGuard DNS** | Global | `94.140.14.14` | `94.140.15.15` |
| 6 | **Control D** | Global | `76.76.2.0` | `76.76.10.0` |
| 7 | **Yandex DNS** | Global | `77.88.8.8` | `77.88.8.1` |
| 8 | **Electro** | Gaming | `78.157.42.100` | `78.157.42.101` |
| 9 | **Radar Game** | Gaming | `10.202.10.10` | `10.202.10.11` |
| 10 | **403 Online** | Gaming | `10.202.10.202` | `10.202.10.102` |
| 11 | **Shecan** | Gaming | `178.22.122.100` | `185.51.200.2` |
| 12 | **Shelter** | Gaming | `94.103.125.157` | `94.103.125.158` |
| 13 | **Begzar** | Gaming | `185.55.226.26` | `185.55.225.25` |

---

## Project Structure

```text
Gaming-DNS-Benchmarker/
├── config/
│   └── dns_servers.json      # Configurable DNS providers, test domains & benchmark settings
├── images/
│   ├── MR_logo_clean.png     # Project branding logo
│   ├── gui_preview.png       # Desktop GUI screenshot
│   └── cli_preview.png       # Terminal CLI screenshot
├── src/
│   ├── __init__.py
│   ├── pinger.py             # Cross-platform ICMP ping wrapper (latency, jitter, packet loss)
│   ├── dns_tester.py         # Direct DNS query benchmarker using dnspython
│   ├── runner.py             # Concurrent orchestrator & weighted gaming score engine
│   └── reporter.py           # Rich terminal table renderer & CSV/JSON exporter
├── gui.py                    # CustomTkinter desktop GUI entry point
├── main.py                   # Command-line interface entry point
├── README.md                 # Project overview, previews & quick-start guide
├── TECHNICAL_REPORT.md       # Architecture, concurrency & scoring methodology
├── requirements.txt          # Python dependencies
└── .gitignore                # Excludes local results, virtual envs & build artifacts
```

---

## Building the Standalone Executable

To package the desktop GUI into a single Windows `.exe` using `PyInstaller`:

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "Gaming-DNS-Benchmarker" --add-data "config/dns_servers.json;config" --collect-all customtkinter gui.py
```

The standalone executable will be generated inside `dist/Gaming-DNS-Benchmarker.exe`.

---

<div align="center">
  <img src="images/MR_logo_clean.png" alt="Logo" width="52" />
  <p>Built by <strong>Amir Hossein Pourramzan</strong></p>
</div>