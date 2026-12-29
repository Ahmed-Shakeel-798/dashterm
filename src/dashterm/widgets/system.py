import os
from dataclasses import dataclass

import psutil
from textual.widgets import Static

from dashterm.bars import BarColors, colors_from_theme, gradient_bar


@dataclass(frozen=True)
class SystemStats:
    cpu_percent: float
    ram_percent: float
    ram_used: int
    ram_total: int
    disk_percent: float
    disk_used: int
    disk_total: int


def read_stats() -> SystemStats:
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(os.path.abspath(os.sep))
    return SystemStats(
        cpu_percent=psutil.cpu_percent(interval=None),
        ram_percent=mem.percent,
        ram_used=mem.used,
        ram_total=mem.total,
        disk_percent=disk.percent,
        disk_used=disk.used,
        disk_total=disk.total,
    )


def bar(percent: float, width: int = 20) -> str:
    percent = max(0.0, min(100.0, percent))
    filled = round(width * percent / 100)
    return "█" * filled + "░" * (width - filled)


def gib(n: int) -> str:
    return f"{n / 1024**3:.1f}G"


def draw_bar(percent: float, width: int, colors: BarColors | None = None) -> str:
    """A gradient bar when theme colours are known, a plain one otherwise."""
    return gradient_bar(percent, width, colors) if colors else bar(percent, width)


def bar_width(panel_width: int, reserved: int) -> int:
    """Bar length that fits the panel next to its label and number."""
    return max(5, min(30, panel_width - reserved))


def format_stats(s: SystemStats, width: int = 40, colors: BarColors | None = None) -> str:
    w = bar_width(width, 13)  # "CPU  " + " 100.0%"
    return (
        f"CPU  {draw_bar(s.cpu_percent, w, colors)} {s.cpu_percent:5.1f}%\n"
        f"RAM  {draw_bar(s.ram_percent, w, colors)} {s.ram_percent:5.1f}%\n"
        f"     [dim]{gib(s.ram_used)}/{gib(s.ram_total)}[/dim]\n"
        f"Disk {draw_bar(s.disk_percent, w, colors)} {s.disk_percent:5.1f}%\n"
        f"     [dim]{gib(s.disk_used)}/{gib(s.disk_total)}[/dim]"
    )


class SystemPanel(Static):
    """Live CPU, RAM and disk usage."""

    def on_mount(self) -> None:
        self.border_title = "System"
        psutil.cpu_percent(interval=None)  # prime the counter
        self.refresh_stats()
        self.set_interval(self.app.config.system_refresh_seconds, self.refresh_stats)

    def refresh_stats(self) -> None:
        self.stats = read_stats()
        self.show_stats()

    def show_stats(self) -> None:
        self.update(
            format_stats(
                self.stats,
                self.content_size.width or 40,
                colors_from_theme(self.app.current_theme),
            )
        )

    def on_resize(self) -> None:
        if getattr(self, "stats", None) is not None:
            self.show_stats()
