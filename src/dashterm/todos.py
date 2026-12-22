"""To-do items, saved as JSON next to the config file."""

import json
import os
from dataclasses import dataclass
from pathlib import Path

from dashterm.config import config_path


@dataclass
class TodoItem:
    text: str
    done: bool = False


def default_todo_path() -> Path:
    return config_path().parent / "todos.json"


class TodoStore:
    """An ordered list of items that is saved after every change."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_todo_path()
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
            self.items = [
                TodoItem(str(entry["text"]), bool(entry.get("done", False)))
                for entry in data["items"]
                if str(entry["text"]).strip()
            ]
        except (ValueError, KeyError, TypeError):
            # Keep the unreadable file instead of silently overwriting it.
            backup = self.path.with_suffix(".json.bad")
            try:
                os.replace(self.path, backup)
                self.warning = f"To-do file was unreadable; kept a copy as {backup.name}"
            except OSError:
                self.warning = "To-do file was unreadable and was ignored"
            self.items = []

    def save(self) -> None:
        """Write atomically so a crash cannot leave a half-written file."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        payload = {"items": [{"text": i.text, "done": i.done} for i in self.items]}
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def add(self, text: str) -> TodoItem | None:
        text = text.strip()
        if not text:
            return None
        item = TodoItem(text)
        self.items.append(item)
        self.save()
        return item

    def toggle(self, index: int) -> None:
        self.items[index].done = not self.items[index].done
        self.save()

    def remove(self, index: int) -> None:
        del self.items[index]
        self.save()

    @property
    def done_count(self) -> int:
        return sum(1 for i in self.items if i.done)
