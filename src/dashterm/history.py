"""Append-only log of to-do events, one JSON object per line (history.jsonl).

Lines are only ever added, never edited or removed, so the record of what you
did on each day survives deleting or archiving items.
"""

import json
from pathlib import Path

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
