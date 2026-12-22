from datetime import datetime

from textual.widgets import Static


def format_clock(now: datetime) -> str:
    """Render the time large-ish on one line and the date beneath it."""
    return f"[b]{now:%H:%M:%S}[/b]\n{now:%A, %d %B %Y}"


class ClockPanel(Static):
    """Live date and time, refreshed every second."""

    def on_mount(self) -> None:
        self.border_title = "Clock"
        self.update_clock()
        self.set_interval(1, self.update_clock)

    def update_clock(self) -> None:
        self.update(format_clock(datetime.now()))
