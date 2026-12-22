"""Append-only log of to-do events, one JSON object per line (history.jsonl).

Lines are only ever added, never edited or removed, so the record of what you
did on each day survives deleting or archiving items.
"""

import json
from datetime import date, datetime, timedelta
from pathlib import Path

from rich.text import Text

EVENTS = ("created", "completed", "reopened", "deleted", "imported")


class HistoryLog:
    def __init__(self, path: Path) -> None:
        self.path = path

    def append(self, time: str, event: str, item_id: str, text: str, **extra) -> None:
        record = {"time": time, "event": event, "id": item_id, "text": text, **extra}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_events(path: Path) -> list[dict]:
    """All readable events, oldest first. Damaged lines are skipped."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return []
    events = []
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict) and {"time", "event", "id", "text"} <= record.keys():
            events.append(record)
    return events


def group_by_day(events: list[dict]) -> list[tuple[date, list[dict]]]:
    """Events grouped by the day they happened, newest day first.

    Within a day, events are sorted by time.
    """
    days: dict[date, list[dict]] = {}
    for event in events:
        try:
            day = datetime.fromisoformat(event["time"]).date()
        except (TypeError, ValueError):
            continue
        days.setdefault(day, []).append(event)
    for day_events in days.values():
        day_events.sort(key=lambda e: datetime.fromisoformat(e["time"]))
    return sorted(days.items(), key=lambda pair: pair[0], reverse=True)


def format_duration(delta: timedelta) -> str:
    minutes = int(delta.total_seconds() // 60)
    if minutes < 1:
        return "under a minute"
    days, rem = divmod(minutes, 1440)
    hours, mins = divmod(rem, 60)
    parts = [f"{days}d" if days else "", f"{hours}h" if hours else "", f"{mins}m" if mins and not days else ""]
    return " ".join(p for p in parts if p)


_MARKS = {
    "created": ("+", "created", "green"),
    "completed": ("✔", "completed", "bold green"),
    "reopened": ("↺", "reopened", "yellow"),
    "deleted": ("✖", "deleted", "red"),
    "imported": ("•", "existing", "dim"),
}


def render_history(events: list[dict]) -> Text:
    """The whole history as styled text, one section per day."""
    if not events:
        return Text("No history yet. Add a to-do with Ctrl+T.", style="dim")
    created_at = {}
    for e in events:
        if e["event"] == "created":
            try:
                created_at[e["id"]] = datetime.fromisoformat(e["time"])
            except ValueError:
                pass
    out = Text()
    for day, day_events in group_by_day(events):
        made = sum(1 for e in day_events if e["event"] == "created")
        done = sum(1 for e in day_events if e["event"] == "completed")
        out.append(f"{day:%A, %d %B %Y}", style="bold")
        out.append(f"   {made} created · {done} completed\n", style="dim")
        for e in day_events:
            mark, label, style = _MARKS.get(e["event"], ("?", str(e["event"]), ""))
            when = datetime.fromisoformat(e["time"])
            out.append(f"  {when:%H:%M}  ")
            out.append(f"{mark} {label:<9}", style=style)
            out.append(f" {e['text']}")
            started = created_at.get(e["id"])
            if e["event"] == "completed" and started is not None and when >= started:
                out.append(f"  (took {format_duration(when - started)})", style="dim")
            out.append("\n")
        out.append("\n")
    return out
