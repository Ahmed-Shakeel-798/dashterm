from datetime import datetime

from textual.widgets import Static


def format_clock(now: datetime, use_24h: bool = True) -> str:
    """Render the time on one line and the date beneath it."""
    time_text = f"{now:%H:%M:%S}" if use_24h else f"{now:%I:%M:%S %p}".lstrip("0")
    return f"[b]{time_text}[/b]\n{now:%A, %d %B %Y}"


class ClockPanel(Static):
    """Live date and time, refreshed every second."""

    def on_mount(self) -> None:
        self.border_title = "Clock"
        self.update_clock()
        self.set_interval(1, self.update_clock)

    def update_clock(self) -> None:
        self.update(format_clock(datetime.now(), self.app.config.use_24h))
