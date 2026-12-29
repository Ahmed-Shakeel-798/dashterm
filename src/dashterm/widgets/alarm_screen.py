from datetime import datetime

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Static

from dashterm.alarms import Alarm


class AlarmScreen(ModalScreen[str]):
    """Takes over the dashboard when an alarm rings. Dismisses with 'dismiss' or 'snooze'."""

    BINDINGS = [
        ("enter,escape,space", "stop", "Dismiss"),
        ("s", "snooze", "Snooze"),
    ]

    def __init__(self, alarms: list[Alarm], snooze_minutes: int = 5, use_24h: bool = True) -> None:
        super().__init__()
        self.alarms = list(alarms)
        self.snooze_minutes = snooze_minutes
        self.use_24h = use_24h

    def compose(self) -> ComposeResult:
        with Vertical(id="alarm-box"):
            yield Static(id="alarm-body")
            yield Static(
                f"[@click=screen.stop]Dismiss (Enter)[/]     "
                f"[@click=screen.snooze]Snooze {self.snooze_minutes} min (S)[/]",
                id="alarm-help",
            )

    def on_mount(self) -> None:
        self.query_one("#alarm-box").border_title = "ALARM"
        self.render_body()
        self.set_interval(0.5, self.pulse)

    def add(self, alarms: list[Alarm]) -> None:
        """More alarms went off while this one is showing."""
        self.alarms.extend(alarms)
        self.render_body()

    def render_body(self) -> None:
        body = Text(justify="center")
        for alarm in self.alarms:
            when = f"{alarm.due:%H:%M}" if self.use_24h else f"{alarm.due:%I:%M %p}".lstrip("0")
            body.append(f"⏰  {when}  {alarm.label}\n", style="bold")
        self.query_one("#alarm-body", Static).update(body)

    def pulse(self) -> None:
        self.query_one("#alarm-box").toggle_class("flash")
        self.app.bell()

    def action_stop(self) -> None:
        self.dismiss("dismiss")

    def action_snooze(self) -> None:
        self.dismiss("snooze")
