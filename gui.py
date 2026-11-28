"""
Desktop GUI entry point for the Gaming DNS Benchmarker built with CustomTkinter.

Provides a Crimson Noir / ROG-inspired dark gaming interface over the shared
benchmarking engine with non-blocking background execution, live progress
updates, one-click IP copying, and optional CSV/JSON report export.
"""

from pathlib import Path
import sys
import threading
from typing import Optional

import customtkinter as ctk

from src.reporter import save_results
from src.runner import ServerBenchmark, load_config, run_benchmarks


def _get_resource_root() -> Path:
    """Resolve bundled resource root for both source runs and PyInstaller executables."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def _get_output_root() -> Path:
    """Resolve writable base directory for saving reports next to the app or script."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


RESOURCE_ROOT = _get_resource_root()
OUTPUT_ROOT = _get_output_root()
DEFAULT_CONFIG = RESOURCE_ROOT / "config" / "dns_servers.json"
DEFAULT_ICON = RESOURCE_ROOT / "images" / "app_icon.ico"
DEFAULT_RESULTS_DIR = OUTPUT_ROOT / "results"

# Crimson Noir / ROG palette (60% obsidian, 30% dark charcoal surfaces, 10% crimson accents)
THEME = {
    "bg": "#080708",                # Deep lace-black window background
    "surface": "#141114",           # Obsidian charcoal card & panel surface
    "surface_border": "#2B1418",    # Subtle dark crimson card border
    "header_bar": "#1C0B0F",        # Crimson-tinted table header strip
    "row_odd": "#120E10",           # Alternating table row (odd)
    "row_even": "#191316",          # Alternating table row (even)
    "accent": "#C71F24",            # ROG Crimson for primary CTA & progress bar
    "accent_hover": "#9E161B",      # Deeper crimson hover state
    "accent_soft": "#F26A6D",       # Bright coral-crimson for headers & active labels
    "text_primary": "#F4E8DA",      # Warm ivory-white for fatigue-free reading
    "text_muted": "#A39396",        # Muted warm gray for secondary metadata
    "ip_text": "#F2B8B5",           # Soft warm coral for crisp IP visibility
    "btn_secondary": "#23191C",     # Secondary button fill
    "btn_secondary_hover": "#3B2227",
    "btn_border": "#4A1D24",        # Subtle crimson border on secondary buttons
    "top_bg": "#0E1C16",            # Dark emerald tint so the winning server pops
    "top_border": "#10b981",        # Emerald highlight border for Top Pick
    "scrollbar": "#3A1B21",
    "scrollbar_hover": "#C71F24",
}

# Fixed column layout (header label, pixel width, text anchor) calibrated for zero clipping
TABLE_COLUMNS = [
    ("Rank", 48, "center"),
    ("Provider", 118, "w"),
    ("Category", 74, "center"),
    ("Primary IP", 124, "w"),
    ("Avg Ping", 76, "e"),
    ("Jitter", 68, "e"),
    ("Loss", 58, "e"),
    ("DNS Resolve", 92, "e"),
    ("Score", 62, "e"),
    ("Status", 82, "center"),
    ("Action", 84, "center"),
]

# Functional status colors kept distinct from the crimson UI for instant scanning
STATUS_COLORS = {
    "Excellent": "#22c55e",
    "Good": "#4ade80",
    "Fair": "#facc15",
    "Poor": "#fb923c",
    "DNS Only": "#38bdf8",
    "Offline": "#ef4444",
}


def _format_ms(value: Optional[float]) -> str:
    """Format a millisecond metric for UI display, falling back to N/A."""
    return f"{value:.1f} ms" if value is not None else "N/A"


class GamingDnsApp(ctk.CTk):
    """Main desktop application window for the Gaming DNS Benchmarker."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.title("Gaming DNS Benchmarker")
        self.geometry("1120x750")
        self.minsize(1060, 680)
        self.configure(fg_color=THEME["bg"])

        # Apply custom window & taskbar icon (re-applied after 250ms to override CTk default)
        self._apply_icon()
        self.after(250, self._apply_icon)

        self.results: list[ServerBenchmark] = []
        self.is_running = False
        self.total_servers = 0
        self.total_domains = 0
        self.completed_servers = 0
        self.top_pick: Optional[ServerBenchmark] = None

        self._load_metadata()
        self._build_ui()

    def _apply_icon(self) -> None:
        """Apply the custom .ico branding to the title bar and taskbar safely."""
        if DEFAULT_ICON.exists():
            try:
                self.iconbitmap(str(DEFAULT_ICON))
            except Exception:
                pass

    def _load_metadata(self) -> None:
        """Read server and domain counts from config to display in the header."""
        if DEFAULT_CONFIG.exists():
            cfg = load_config(DEFAULT_CONFIG)
            self.total_servers = len(cfg.get("servers", []))
            self.total_domains = len(cfg.get("test_domains", []))

    def _build_ui(self) -> None:
        """Construct the header, controls, top-pick card, and ranked results table."""
        # --- Header & Action Controls ---
        header_frame = ctk.CTkFrame(
            self,
            fg_color=THEME["surface"],
            border_color=THEME["surface_border"],
            border_width=1,
            corner_radius=12,
        )
        header_frame.pack(fill="x", padx=20, pady=(18, 10))

        # Subtle ROG crimson accent bar on the left edge of the header
        accent_bar = ctk.CTkFrame(
            header_frame,
            width=4,
            height=46,
            fg_color=THEME["accent"],
            corner_radius=2,
        )
        accent_bar.pack(side="left", padx=(14, 0), pady=14)

        title_block = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_block.pack(side="left", padx=14, pady=14)

        ctk.CTkLabel(
            title_block,
            text="Gaming DNS Benchmarker",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_block,
            text=(
                f"{self.total_servers} DNS Providers  •  "
                f"{self.total_domains} Gaming Domains  •  "
                "Ping, Jitter & Resolve Speed"
            ),
            font=ctk.CTkFont(size=12),
            text_color=THEME["text_muted"],
        ).pack(anchor="w", pady=(2, 0))

        button_block = ctk.CTkFrame(header_frame, fg_color="transparent")
        button_block.pack(side="right", padx=18, pady=14)

        self.export_btn = ctk.CTkButton(
            button_block,
            text="Export CSV / JSON",
            width=148,
            height=38,
            corner_radius=8,
            fg_color=THEME["btn_secondary"],
            hover_color=THEME["btn_secondary_hover"],
            border_color=THEME["btn_border"],
            border_width=1,
            text_color=THEME["text_primary"],
            state="disabled",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._export_reports,
        )
        self.export_btn.pack(side="left", padx=(0, 10))

        self.start_btn = ctk.CTkButton(
            button_block,
            text="Start Benchmark",
            width=165,
            height=38,
            corner_radius=8,
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._start_benchmark,
        )
        self.start_btn.pack(side="left")

        # --- Progress Bar & Status Row ---
        progress_frame = ctk.CTkFrame(self, fg_color="transparent")
        progress_frame.pack(fill="x", padx=22, pady=(2, 8))

        self.status_label = ctk.CTkLabel(
            progress_frame,
            text="Ready — Click 'Start Benchmark' to test all configured DNS servers.",
            font=ctk.CTkFont(size=12),
            text_color=THEME["text_muted"],
        )
        self.status_label.pack(side="left")

        self.progress_bar = ctk.CTkProgressBar(
            progress_frame,
            width=280,
            height=10,
            corner_radius=5,
            progress_color=THEME["accent"],
            fg_color=THEME["surface"],
            border_color=THEME["surface_border"],
            border_width=1,
        )
        self.progress_bar.set(0.0)
        self.progress_bar.pack(side="right")

        # --- Top Pick Highlight Card ---
        self.top_card = ctk.CTkFrame(
            self,
            fg_color=THEME["top_bg"],
            border_color=THEME["top_border"],
            border_width=1,
            corner_radius=12,
        )
        self.top_card.pack(fill="x", padx=20, pady=(2, 10))

        top_left = ctk.CTkFrame(self.top_card, fg_color="transparent")
        top_left.pack(side="left", padx=18, pady=12)

        self.top_title_label = ctk.CTkLabel(
            top_left,
            text="Top Pick: —",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#34d399",
        )
        self.top_title_label.pack(anchor="w")

        self.top_details_label = ctk.CTkLabel(
            top_left,
            text="Run a benchmark to find the fastest and most stable DNS server for your connection.",
            font=ctk.CTkFont(size=12),
            text_color=THEME["text_primary"],
        )
        self.top_details_label.pack(anchor="w", pady=(3, 0))

        top_right = ctk.CTkFrame(self.top_card, fg_color="transparent")
        top_right.pack(side="right", padx=18, pady=12)

        self.copy_primary_btn = ctk.CTkButton(
            top_right,
            text="Copy Primary IP",
            width=142,
            height=32,
            corner_radius=8,
            fg_color="#0f766e",
            hover_color="#0d9488",
            text_color="#FFFFFF",
            state="disabled",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: self._copy_top_pick(primary=True),
        )
        self.copy_primary_btn.pack(side="left", padx=(0, 8))

        self.copy_secondary_btn = ctk.CTkButton(
            top_right,
            text="Copy Secondary IP",
            width=152,
            height=32,
            corner_radius=8,
            fg_color=THEME["btn_secondary"],
            hover_color=THEME["btn_secondary_hover"],
            border_color=THEME["top_border"],
            border_width=1,
            text_color=THEME["text_primary"],
            state="disabled",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: self._copy_top_pick(primary=False),
        )
        self.copy_secondary_btn.pack(side="left")

        # --- VPN Detection Warning Banner (shown only if sub-1ms ping is detected) ---
        self.vpn_notice = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#facc15",
            anchor="w",
        )

        # --- Ranked Results Table Container ---
        self.table_container = ctk.CTkFrame(
            self,
            fg_color=THEME["surface"],
            border_color=THEME["surface_border"],
            border_width=1,
            corner_radius=12,
        )
        self.table_container.pack(fill="both", expand=True, padx=20, pady=(4, 18))

        # Sticky column header bar (extra right padding compensates for the scrollbar below)
        header_row = ctk.CTkFrame(
            self.table_container,
            fg_color=THEME["header_bar"],
            corner_radius=8,
        )
        header_row.pack(fill="x", padx=(10, 24), pady=(10, 4))

        for col_name, col_width, anchor in TABLE_COLUMNS:
            ctk.CTkLabel(
                header_row,
                text=col_name,
                width=col_width,
                anchor=anchor,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=THEME["accent_soft"],
            ).pack(side="left", padx=3, pady=8)

        # Scrollable rows container
        self.rows_frame = ctk.CTkScrollableFrame(
            self.table_container,
            fg_color="transparent",
            scrollbar_button_color=THEME["scrollbar"],
            scrollbar_button_hover_color=THEME["scrollbar_hover"],
        )
        self.rows_frame.pack(fill="both", expand=True, padx=6, pady=(0, 8))

        self._render_empty_placeholder()

    def _render_empty_placeholder(self) -> None:
        """Show a centered message inside the table before the first benchmark run."""
        for widget in self.rows_frame.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.rows_frame,
            text=f"No results yet. Press 'Start Benchmark' to test all {self.total_servers} DNS providers.",
            font=ctk.CTkFont(size=13),
            text_color=THEME["text_muted"],
        ).pack(pady=80)

    def _start_benchmark(self) -> None:
        """Launch the benchmark suite on a background thread to keep the GUI responsive."""
        if self.is_running:
            return

        if not DEFAULT_CONFIG.exists():
            self.status_label.configure(
                text=f"Error: Config file not found ({DEFAULT_CONFIG.name}).",
                text_color="#ef4444",
            )
            return

        self.is_running = True
        self.completed_servers = 0
        self.results = []
        self.top_pick = None

        self.start_btn.configure(state="disabled", text="Benchmarking...")
        self.export_btn.configure(state="disabled")
        self.copy_primary_btn.configure(state="disabled")
        self.copy_secondary_btn.configure(state="disabled")
        self.vpn_notice.pack_forget()
        self.progress_bar.set(0.0)
        self.status_label.configure(
            text=f"Starting benchmark for {self.total_servers} DNS servers...",
            text_color=THEME["accent_soft"],
        )

        # Run network I/O off the main Tk event loop
        worker = threading.Thread(target=self._run_worker, daemon=True)
        worker.start()

    def _run_worker(self) -> None:
        """Background worker thread executing concurrent ping and DNS tests."""
        try:
            def on_server_done(result: ServerBenchmark) -> None:
                self.completed_servers += 1
                # Marshal progress updates back to the main GUI thread safely
                self.after(
                    0,
                    self._update_progress,
                    self.completed_servers,
                    self.total_servers,
                    result.name,
                    result.primary_ip,
                )

            ranked = run_benchmarks(DEFAULT_CONFIG, on_server_done=on_server_done)
            self.after(0, self._on_benchmark_finished, ranked)
        except Exception as exc:
            self.after(0, self._on_benchmark_error, str(exc))

    def _update_progress(self, done: int, total: int, name: str, ip: str) -> None:
        """Update progress bar and live status text as each server completes."""
        ratio = done / total if total > 0 else 1.0
        self.progress_bar.set(ratio)
        self.status_label.configure(
            text=f"Testing ({done}/{total}) — Finished {name} ({ip})",
            text_color=THEME["accent_soft"],
        )

    def _on_benchmark_finished(self, ranked_results: list[ServerBenchmark]) -> None:
        """Populate the ranked table and top-pick recommendation card."""
        self.results = ranked_results
        self.is_running = False

        self.start_btn.configure(state="normal", text="Run Again")
        self.export_btn.configure(state="normal")
        self.progress_bar.set(1.0)
        self.status_label.configure(
            text=f"Completed — Ranked {len(ranked_results)} DNS providers.",
            text_color="#4ade80",
        )

        self._render_results_table(ranked_results)
        self._update_top_pick(ranked_results)

    def _on_benchmark_error(self, message: str) -> None:
        """Handle unexpected runtime errors gracefully without crashing the window."""
        self.is_running = False
        self.start_btn.configure(state="normal", text="Start Benchmark")
        self.status_label.configure(
            text=f"Benchmark failed: {message}",
            text_color="#ef4444",
        )

    def _update_top_pick(self, ranked_results: list[ServerBenchmark]) -> None:
        """Highlight the #1 working DNS provider and activate quick-copy buttons."""
        working = [r for r in ranked_results if r.dns.is_working]
        if not working:
            self.top_title_label.configure(
                text="Top Pick: No reachable DNS servers found",
                text_color="#ef4444",
            )
            self.top_details_label.configure(
                text="Check your internet connection or firewall settings and try again."
            )
            return

        best = working[0]
        self.top_pick = best

        self.top_title_label.configure(
            text=f"Top Pick: {best.name} ({best.category})  —  Score {best.score:.1f}/100",
            text_color="#34d399",
        )
        self.top_details_label.configure(
            text=(
                f"Primary: {best.primary_ip}   |   Secondary: {best.secondary_ip}   |   "
                f"Ping: {_format_ms(best.ping.avg_ms)}   |   "
                f"Jitter: {_format_ms(best.ping.jitter_ms)}   |   "
                f"DNS Resolve: {_format_ms(best.dns.avg_resolve_ms)}"
            )
        )
        self.copy_primary_btn.configure(state="normal", text=f"Copy {best.primary_ip}")
        self.copy_secondary_btn.configure(state="normal", text=f"Copy {best.secondary_ip}")

        # Warn if sub-1ms ping suggests a VPN (TUN mode) is intercepting ICMP locally
        if best.ping.avg_ms is not None and best.ping.avg_ms <= 1.0:
            self.vpn_notice.configure(
                text="Note: Sub-1ms ping detected. Disable any active VPN (TUN mode) to measure true ISP latency."
            )
            self.vpn_notice.pack(fill="x", padx=24, pady=(0, 6), before=self.table_container)

    def _render_results_table(self, ranked_results: list[ServerBenchmark]) -> None:
        """Render color-coded benchmark rows inside the scrollable table frame."""
        for widget in self.rows_frame.winfo_children():
            widget.destroy()

        for rank, item in enumerate(ranked_results, start=1):
            row_bg = THEME["row_odd"] if rank % 2 == 1 else THEME["row_even"]
            row_frame = ctk.CTkFrame(self.rows_frame, fg_color=row_bg, corner_radius=6)
            row_frame.pack(fill="x", pady=2)

            status_color = STATUS_COLORS.get(item.status, THEME["text_primary"])
            rank_color = THEME["accent_soft"] if rank == 1 else THEME["text_primary"]

            values = [
                (f"#{rank}", rank_color, "bold"),
                (item.name, THEME["text_primary"], "bold"),
                (item.category, THEME["text_muted"], "normal"),
                (item.primary_ip, THEME["ip_text"], "normal"),
                (_format_ms(item.ping.avg_ms), THEME["text_primary"], "normal"),
                (_format_ms(item.ping.jitter_ms), THEME["text_primary"], "normal"),
                (f"{item.ping.packet_loss:.1f}%", THEME["text_primary"], "normal"),
                (_format_ms(item.dns.avg_resolve_ms), THEME["text_primary"], "normal"),
                (f"{item.score:.1f}", status_color, "bold"),
                (item.status, status_color, "bold"),
            ]

            for (text, color, weight), (_, col_width, anchor) in zip(values, TABLE_COLUMNS[:-1]):
                ctk.CTkLabel(
                    row_frame,
                    text=text,
                    width=col_width,
                    anchor=anchor,
                    font=ctk.CTkFont(size=12, weight=weight),
                    text_color=color,
                ).pack(side="left", padx=3, pady=7)

            # Per-row quick-copy button with guaranteed full width
            copy_btn = ctk.CTkButton(
                row_frame,
                text="Copy IP",
                width=78,
                height=26,
                corner_radius=6,
                fg_color=THEME["btn_secondary"],
                hover_color=THEME["accent"],
                border_color=THEME["btn_border"],
                border_width=1,
                text_color=THEME["text_primary"],
                font=ctk.CTkFont(size=11, weight="bold"),
            )
            copy_btn.configure(
                command=lambda ip=item.primary_ip, btn=copy_btn: self._copy_to_clipboard(ip, btn)
            )
            copy_btn.pack(side="left", padx=4, pady=5)

    def _copy_top_pick(self, primary: bool) -> None:
        """Copy the Top Pick server's primary or secondary IP to the system clipboard."""
        if not self.top_pick:
            return
        ip_value = self.top_pick.primary_ip if primary else self.top_pick.secondary_ip
        btn = self.copy_primary_btn if primary else self.copy_secondary_btn
        self._copy_to_clipboard(ip_value, btn)

    def _copy_to_clipboard(self, text: str, button: ctk.CTkButton) -> None:
        """Copy a string to the OS clipboard and flash temporary button confirmation."""
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()

        original_text = button.cget("text")
        button.configure(text="Copied!")

        def _restore() -> None:
            if button.winfo_exists():
                button.configure(text=original_text)

        self.after(1200, _restore)

    def _export_reports(self) -> None:
        """Save current benchmark results to timestamped CSV and JSON files."""
        if not self.results:
            return

        csv_path, json_path = save_results(self.results, DEFAULT_RESULTS_DIR)
        csv_rel = csv_path.relative_to(OUTPUT_ROOT) if csv_path.is_relative_to(OUTPUT_ROOT) else csv_path.name
        json_rel = json_path.relative_to(OUTPUT_ROOT) if json_path.is_relative_to(OUTPUT_ROOT) else json_path.name

        self.status_label.configure(
            text=f"Exported: {csv_rel} & {json_rel}",
            text_color="#4ade80",
        )


def main() -> None:
    """Launch the Gaming DNS Benchmarker desktop application."""
    app = GamingDnsApp()
    app.mainloop()


if __name__ == "__main__":
    main()