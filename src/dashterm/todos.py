"""To-do items, saved as JSON next to the config file."""

import json
import os
import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from dashterm.config import config_path


def now_local() -> datetime:
    """Current time with the local UTC offset."""
    return datetime.now().astimezone()


def stamp(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


def new_id() -> str:
    return secrets.token_hex(4)


@dataclass
class TodoItem:
    text: str
    done: bool = False
    id: str = field(default_factory=new_id)
    created_at: str = ""
    completed_at: str | None = None
    # False for items that existed before timestamps were recorded.
    created_known: bool = True


def default_todo_path() -> Path:
    return config_path().parent / "todos.json"


class TodoStore:
    """An ordered list of items that is saved after every change."""

    def __init__(self, path: Path | None = None, clock: Callable[[], datetime] = now_local) -> None:
        self.path = path or default_todo_path()
        self.clock = clock
        self.items: list[TodoItem] = []
        self.warning: str | None = None
        self.load()

    def load(self) -> None:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return
        except OSError as exc:
            self.warning = f"Could not read to-do list: {exc}"
            return
        try:
            data = json.loads(raw)
            entries = data["items"]
            migrated = False
            items = []
            for entry in entries:
                text = str(entry["text"])
                if not text.strip():
                    continue
                done = bool(entry.get("done", False))
                if "id" in entry:
                    item = TodoItem(
                        text=text,
                        done=done,
                        id=str(entry["id"]),
                        created_at=str(entry.get("created_at", "")),
                        completed_at=entry.get("completed_at"),
                        created_known=bool(entry.get("created_known", True)),
                    )
                else:
                    # Written before timestamps existed: the real times are unknown,
                    # so use today and say so.
                    migrated = True
                    moment = stamp(self.clock())
                    item = TodoItem(
                        text=text,
                        done=done,
                        created_at=moment,
                        completed_at=moment if done else None,
                        created_known=False,
                    )
                items.append(item)
        except (ValueError, KeyError, TypeError):
            # Keep the unreadable file instead of silently overwriting it.
            backup = self.path.with_suffix(".json.bad")
            try:
                os.replace(self.path, backup)
                self.warning = f"To-do file was unreadable; kept a copy as {backup.name}"
            except OSError:
                self.warning = "To-do file was unreadable and was ignored"
            self.items = []
            return
        self.items = items
        if migrated:
            try:
                self.save()
            except OSError as exc:
                self.warning = f"Could not upgrade the to-do file: {exc}"

    def save(self) -> None:
        """Write atomically so a crash cannot leave a half-written file."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        payload = {
            "version": 2,
            "items": [
                {
                    "id": i.id,
                    "text": i.text,
                    "done": i.done,
                    "created_at": i.created_at,
                    "completed_at": i.completed_at,
                    "created_known": i.created_known,
                }
                for i in self.items
            ],
        }
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def add(self, text: str) -> TodoItem | None:
        text = text.strip()
        if not text:
            return None
        item = TodoItem(text, created_at=stamp(self.clock()))
        self.items.append(item)
        self.save()
        return item

    def toggle(self, index: int) -> None:
        item = self.items[index]
        item.done = not item.done
        item.completed_at = stamp(self.clock()) if item.done else None
        self.save()

    def remove(self, index: int) -> None:
        del self.items[index]
        self.save()

    @property
    def done_count(self) -> int:
        return sum(1 for i in self.items if i.done)
