import os
from dataclasses import dataclass

import psutil
from textual.widgets import Static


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


def format_stats(s: SystemStats) -> str:
    return (
        f"CPU  {bar(s.cpu_percent)} {s.cpu_percent:5.1f}%\n"
        f"RAM  {bar(s.ram_percent)} {s.ram_percent:5.1f}%  {gib(s.ram_used)}/{gib(s.ram_total)}\n"
        f"Disk {bar(s.disk_percent)} {s.disk_percent:5.1f}%  {gib(s.disk_used)}/{gib(s.disk_total)}"
    )


class SystemPanel(Static):
    """Live CPU, RAM and disk usage."""

    def on_mount(self) -> None:
        self.border_title = "System"
        psutil.cpu_percent(interval=None)  # prime the counter
        self.refresh_stats()
        self.set_interval(self.app.config.system_refresh_seconds, self.refresh_stats)

    def refresh_stats(self) -> None:
        self.update(format_stats(read_stats()))
