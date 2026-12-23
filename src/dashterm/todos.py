"""To-do items, saved as JSON next to the config file."""

import json
import os
import secrets
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from dashterm.config import config_path
from dashterm.history import HistoryLog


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


def default_data_dir() -> Path:
    return config_path().parent


def default_todo_path() -> Path:
    return default_data_dir() / "todos.json"


def open_store(data_dir: Path | None = None) -> "TodoStore":
    """The to-do list and its history log, both kept in one folder."""
    folder = data_dir or default_data_dir()
    return TodoStore(folder / "todos.json", history=HistoryLog(folder / "history.jsonl"))


class TodoStore:
    """An ordered list of items that is saved after every change."""

    def __init__(
        self,
        path: Path | None = None,
        clock: Callable[[], datetime] = now_local,
        history: HistoryLog | None = None,
    ) -> None:
        if path is None:
            path = default_todo_path()
            if history is None:  # the normal app setup keeps the log beside the list
                history = HistoryLog(path.with_name("history.jsonl"))
        self.path = path
        self.clock = clock
        self.history = history
        self.items: list[TodoItem] = []
        self.warning: str | None = None
        # Set when the last change could not be written to disk; None when it worked.
        self.last_error: str | None = None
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
        self.archive_old()
        if migrated:
            self._persist(
                *[("imported", i, {"done": i.done, "created_known": False}) for i in items if not i.created_known]
            )
            if self.last_error:
                self.warning = f"Could not upgrade the to-do file: {self.last_error}"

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

    def _persist(self, *events: tuple[str, "TodoItem", dict]) -> None:
        """Save the list and log events. Failures go to last_error, not exceptions."""
        errors = []
        try:
            self.save()
        except OSError as exc:
            errors.append(f"to-do list: {exc}")
        if self.history is not None:
            when = stamp(self.clock())
            for name, item, extra in events:
                try:
                    self.history.append(when, name, item.id, item.text, **extra)
                except OSError as exc:
                    errors.append(f"history: {exc}")
                    break
        self.last_error = "; ".join(errors) or None

    def add(self, text: str) -> TodoItem | None:
        text = text.strip()
        if not text:
            return None
        item = TodoItem(text, created_at=stamp(self.clock()))
        self.items.append(item)
        self._persist(("created", item, {}))
        return item

    def toggle(self, index: int) -> None:
        item = self.items[index]
        item.done = not item.done
        item.completed_at = stamp(self.clock()) if item.done else None
        if item.done:
            self._persist(("completed", item, {"created_at": item.created_at}))
        else:
            self._persist(("reopened", item, {}))

    def remove(self, index: int) -> None:
        item = self.items.pop(index)
        self._persist(("deleted", item, {"was_done": item.done}))

    def archive_old(self) -> int:
        """Drop tasks completed on an earlier day from the list.

        They stay in the history log, which already holds their completion.
        Returns how many were removed.
        """
        if not any(i.done for i in self.items):
            return 0
        today = self.clock().date()
        keep = []
        for item in self.items:
            try:
                finished = datetime.fromisoformat(item.completed_at).date() if item.done else None
            except (TypeError, ValueError):
                finished = None  # unreadable time: keep it rather than lose it
            if finished is None or finished >= today:
                keep.append(item)
        removed = len(self.items) - len(keep)
        if removed:
            self.items = keep
            self._persist()
        return removed

    def archive_done(self) -> int:
        """Drop every completed task from the list right now (history keeps them)."""
        keep = [i for i in self.items if not i.done]
        removed = len(self.items) - len(keep)
        if removed:
            self.items = keep
            self._persist()
        return removed

    @property
    def done_count(self) -> int:
        return sum(1 for i in self.items if i.done)
