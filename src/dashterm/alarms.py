"""Alarms and timers, saved as JSON (alarms.json) next to the to-do list.

Times are wall-clock local times (a 7:30 alarm rings at 7:30 whatever the date).
"""

import json
import os
import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

GRACE = timedelta(seconds=90)  # an alarm this late still rings; later counts as missed

HELP = 'Try "7:30 wake up", "7pm daily gym", or "in 20m tea".'

_TIME = re.compile(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", re.IGNORECASE)
_RELATIVE = re.compile(r"^in\s+(?:(\d+)\s*h(?:ours?|rs?)?)?\s*(?:(\d+)\s*m(?:in(?:ute)?s?)?)?\b", re.IGNORECASE)


def now_local() -> datetime:
    return datetime.now()


@dataclass
class Alarm:
    label: str
    due: datetime  # the next time it rings
    repeat: bool = False  # rings every day at the same time
    enabled: bool = True
    id: str = field(default_factory=lambda: secrets.token_hex(4))


@dataclass
class ParsedAlarm:
    due: datetime
    label: str
    repeat: bool


def parse_alarm(text: str, now: datetime) -> ParsedAlarm:
    """Turn what you typed into an alarm. Raises ValueError with a hint if it can't."""
    text = text.strip()
    if not text:
        raise ValueError(HELP)

    rel = _RELATIVE.match(text)
    if rel and (rel.group(1) or rel.group(2)):
        delta = timedelta(hours=int(rel.group(1) or 0), minutes=int(rel.group(2) or 0))
        if delta <= timedelta(0):
            raise ValueError("The timer must be longer than 0 minutes.")
        if delta > timedelta(days=1):
            raise ValueError("A timer can be at most 24 hours. Use a time like 7:30 instead.")
        label = text[rel.end():].strip()
        return ParsedAlarm(now.replace(microsecond=0) + delta, label or "Timer", False)

    m = _TIME.match(text)
    if not m or (m.group(2) is None and m.group(3) is None):
        raise ValueError(f"I need a time first. {HELP}")
    hour, minute, meridiem = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
    if meridiem:
        if not 1 <= hour <= 12:
            raise ValueError(f"{hour}{meridiem} is not a valid 12-hour time.")
        hour = hour % 12 + (12 if meridiem == "pm" else 0)
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"{m.group(0).strip()} is not a valid time.")

    rest = text[m.end():].strip()
    repeat = False
    word = re.match(r"^(daily|every\s*day)\b", rest, re.IGNORECASE)
    if word:
        repeat = True
        rest = rest[word.end():].strip()

    due = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if due <= now:
        due += timedelta(days=1)
    return ParsedAlarm(due, rest or "Alarm", repeat)


def next_occurrence(due: datetime, now: datetime) -> datetime:
    """The first daily repeat of `due` that is still in the future."""
    while due <= now:
        due += timedelta(days=1)
    return due


def open_alarm_store(data_dir: Path | None = None) -> "AlarmStore":
    from dashterm.todos import default_data_dir

    return AlarmStore((data_dir or default_data_dir()) / "alarms.json")


class AlarmStore:
    """The alarm list, saved after every change."""

    def __init__(self, path: Path, clock: Callable[[], datetime] = now_local) -> None:
        self.path = path
        self.clock = clock
        self.items: list[Alarm] = []
        self.warning: str | None = None
        self.last_error: str | None = None
        self.load()

    def load(self) -> None:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return
        except OSError as exc:
            self.warning = f"Could not read alarms: {exc}"
            return
        try:
            self.items = [
                Alarm(
                    label=str(e["label"]),
                    due=datetime.fromisoformat(e["due"]),
                    repeat=bool(e.get("repeat", False)),
                    enabled=bool(e.get("enabled", True)),
                    id=str(e["id"]),
                )
                for e in json.loads(raw)["alarms"]
            ]
        except (ValueError, KeyError, TypeError):
            backup = self.path.with_suffix(".json.bad")
            try:
                os.replace(self.path, backup)
                self.warning = f"Alarm file was unreadable; kept a copy as {backup.name}"
            except OSError:
                self.warning = "Alarm file was unreadable and was ignored"
            self.items = []

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        payload = {
            "alarms": [
                {
                    "id": a.id,
                    "label": a.label,
                    "due": a.due.isoformat(timespec="seconds"),
                    "repeat": a.repeat,
                    "enabled": a.enabled,
                }
                for a in self.items
            ]
        }
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def _persist(self) -> None:
        try:
            self.save()
            self.last_error = None
        except OSError as exc:
            self.last_error = f"alarms: {exc}"

    def _sort(self) -> None:
        self.items.sort(key=lambda a: (not a.enabled, a.due))

    def add(self, text: str) -> Alarm:
        """Add from typed text. Raises ValueError (with a hint) if it can't be read."""
        parsed = parse_alarm(text, self.clock())
        alarm = Alarm(parsed.label, parsed.due, parsed.repeat)
        self.items.append(alarm)
        self._sort()
        self._persist()
        return alarm

    def remove(self, alarm_id: str) -> None:
        self.items = [a for a in self.items if a.id != alarm_id]
        self._persist()

    def toggle(self, alarm_id: str) -> None:
        """Switch an alarm off or on. Switching on picks the next future time."""
        for alarm in self.items:
            if alarm.id == alarm_id:
                alarm.enabled = not alarm.enabled
                if alarm.enabled:
                    alarm.due = self._future(alarm)
        self._sort()
        self._persist()

    def _future(self, alarm: Alarm) -> datetime:
        now = self.clock()
        if alarm.due > now:
            return alarm.due
        # Only daily alarms have a time worth repeating; a one-off becomes tomorrow's.
        return next_occurrence(alarm.due, now)

    def snooze(self, alarm: Alarm, minutes: int) -> Alarm:
        """Ring the same label again in a few minutes, as a one-off."""
        again = Alarm(alarm.label, self.clock().replace(microsecond=0) + timedelta(minutes=minutes))
        self.items.append(again)
        self._sort()
        self._persist()
        return again

    def collect_due(self) -> tuple[list[Alarm], list[Alarm]]:
        """Alarms that should ring now, and ones that were missed while closed.

        One-off alarms are removed once collected. Daily alarms move to their
        next time. Disabled alarms are left alone.
        """
        now = self.clock()
        ring, missed = [], []
        for alarm in list(self.items):
            if not alarm.enabled or alarm.due > now:
                continue
            (ring if now - alarm.due <= GRACE else missed).append(Alarm(alarm.label, alarm.due, alarm.repeat, True, alarm.id))
            if alarm.repeat:
                alarm.due = next_occurrence(alarm.due, now)
            else:
                self.items.remove(alarm)
        if ring or missed:
            self._sort()
            self._persist()
        return ring, missed
