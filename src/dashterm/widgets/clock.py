from datetime import datetime, timedelta

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import Input, OptionList, Static

from dashterm.alarms import Alarm
from dashterm.history import format_duration


def clock_time(moment: datetime, use_24h: bool = True) -> str:
    return f"{moment:%H:%M}" if use_24h else f"{moment:%I:%M %p}".lstrip("0")


def format_clock(now: datetime, use_24h: bool = True) -> str:
    """Render the time on one line and the date beneath it."""
    time_text = f"{now:%H:%M:%S}" if use_24h else f"{now:%I:%M:%S %p}".lstrip("0")
    return f"[b]{time_text}[/b]\n{now:%A, %d %B %Y}"


def next_alarm_line(alarms: list[Alarm], now: datetime, use_24h: bool = True) -> str:
    """'Next alarm 07:30 gym, in 13h 5m', or a hint when there are none."""
    upcoming = sorted((a for a in alarms if a.enabled), key=lambda a: a.due)
    if not upcoming:
        return "[dim]No alarms set (Ctrl+R to add)[/dim]"
    nxt = upcoming[0]
    wait = format_duration(max(nxt.due - now, timedelta(0)))
    return f"[dim]Next:[/dim] {clock_time(nxt.due, use_24h)} {_escape(nxt.label)} [dim]in {wait}[/dim]"


def _escape(text: str) -> str:
    return text.replace("[", "\\[")


def describe_alarm(alarm: Alarm, now: datetime, use_24h: bool = True) -> Text:
    """One row of the alarm list."""
    line = Text(clock_time(alarm.due, use_24h))
    if alarm.due.date() != now.date():
        line.append(" tmrw" if (alarm.due.date() - now.date()).days == 1 else f" {alarm.due:%d %b}", style="dim")
    line.append(f"  {alarm.label}")
    if alarm.repeat:
        line.append(" ↻", style="dim")
    if not alarm.enabled:
        line.stylize("dim strike")
    return line


class AlarmList(OptionList):
    """The alarms. Its keys show in the footer while it has focus."""

    BINDINGS = [
        Binding("space", "toggle_alarm", "On / off"),
        Binding("d,delete,backspace", "delete_alarm", "Delete"),
        Binding("escape", "back_to_input", "Add new"),
    ]

    def action_toggle_alarm(self) -> None:
        self.query_ancestor(ClockPanel).toggle_highlighted()

    def action_delete_alarm(self) -> None:
        self.query_ancestor(ClockPanel).delete_highlighted()

    def action_back_to_input(self) -> None:
        self.query_ancestor(ClockPanel).query_one("#alarm-input", Input).focus()


class ClockPanel(Vertical):
    """Live date and time, with alarms underneath."""

    def compose(self) -> ComposeResult:
        yield Static(id="clock-text")
        yield AlarmList(id="alarm-list")
        yield Input(placeholder="Alarm: 7:30 gym · in 20m tea", id="alarm-input")

    def on_mount(self) -> None:
        self.border_title = "Clock"
        self.store = self.app.alarms
        if self.store.warning:
            self.app.notify(self.store.warning, title="Alarms", severity="warning", timeout=10)
        self.refresh_alarms()
        self.update_clock()
        self.set_interval(1, self.update_clock)

    @property
    def alarm_list(self) -> AlarmList:
        return self.query_one("#alarm-list", AlarmList)

    def update_clock(self) -> None:
        now = datetime.now()
        use_24h = self.app.config.use_24h
        text = format_clock(now, use_24h) + "\n" + next_alarm_line(self.store.items, now, use_24h)
        self.query_one("#clock-text", Static).update(text)

    def refresh_alarms(self, highlight: int | None = None) -> None:
        options = self.alarm_list
        options.clear_options()
        now, use_24h = datetime.now(), self.app.config.use_24h
        for alarm in self.store.items:
            options.add_option(describe_alarm(alarm, now, use_24h))
        if self.store.items:
            options.highlighted = min(highlight if highlight is not None else 0, len(self.store.items) - 1)
        self.update_clock()

    def report_errors(self) -> None:
        if self.store.last_error:
            self.app.notify(f"Could not save: {self.store.last_error}", severity="error", timeout=10)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        if not event.value.strip():
            return
        try:
            alarm = self.store.add(event.value)
        except ValueError as exc:
            self.app.notify(str(exc), title="Alarm", severity="warning", timeout=8)
            return
        self.report_errors()
        event.input.value = ""
        self.refresh_alarms(highlight=self.store.items.index(alarm))
        when = "tomorrow" if alarm.due.date() != datetime.now().date() else "today"
        self.app.notify(
            f"Alarm set for {clock_time(alarm.due, self.app.config.use_24h)} {when}: {alarm.label}",
            title="Alarm",
            timeout=4,
        )

    def toggle_highlighted(self) -> None:
        index = self.alarm_list.highlighted
        if index is None:
            return
        alarm = self.store.items[index]
        self.store.toggle(alarm.id)  # switched-off alarms sort to the bottom
        self.report_errors()
        self.refresh_alarms(highlight=self.store.items.index(alarm))

    def delete_highlighted(self) -> None:
        index = self.alarm_list.highlighted
        if index is None:
            return
        self.store.remove(self.store.items[index].id)
        self.report_errors()
        self.refresh_alarms(highlight=index)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.toggle_highlighted()

    def on_key(self, event) -> None:
        if event.key == "down" and isinstance(self.app.focused, Input) and self.store.items:
            self.alarm_list.focus()
            event.stop()
            event.prevent_default()
