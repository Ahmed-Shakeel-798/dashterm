from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Input, OptionList


def render_item(text: str, done: bool) -> Text:
    if done:
        return Text(f"☑ {text}", style="dim strike")
    return Text(f"☐ {text}")


class TodoSidebar(Vertical):
    """To-do list. Add with the input, toggle done with Space/Enter, delete with d."""

    def compose(self) -> ComposeResult:
        yield OptionList(id="todo-list")
        yield Input(placeholder="Add a to-do, Enter to save", id="todo-input")

    def on_mount(self) -> None:
        self.store = self.app.todos
        if self.store.warning:
            self.app.notify(self.store.warning, title="To-do", severity="warning", timeout=10)
        self.refresh_list()

    @property
    def options(self) -> OptionList:
        return self.query_one("#todo-list", OptionList)

    def refresh_list(self, highlight: int | None = None) -> None:
        options = self.options
        options.clear_options()
        for item in self.store.items:
            options.add_option(render_item(item.text, item.done))
        total = len(self.store.items)
        self.border_title = f"To-do ({self.store.done_count}/{total})" if total else "To-do"
        if total:
            options.highlighted = min(highlight if highlight is not None else 0, total - 1)

    def save_failed(self, exc: OSError) -> None:
        self.app.notify(f"Could not save to-do list: {exc}", severity="error")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        try:
            item = self.store.add(event.value)
        except OSError as exc:
            self.save_failed(exc)
            return
        if item is not None:
            event.input.value = ""
            self.refresh_list(highlight=len(self.store.items) - 1)

    def toggle_highlighted(self) -> None:
        index = self.options.highlighted
        if index is None:
            return
        try:
            self.store.toggle(index)
        except OSError as exc:
            self.save_failed(exc)
        self.refresh_list(highlight=index)

    def delete_highlighted(self) -> None:
        index = self.options.highlighted
        if index is None:
            return
        try:
            self.store.remove(index)
        except OSError as exc:
            self.save_failed(exc)
        self.refresh_list(highlight=index)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.toggle_highlighted()

    def on_key(self, event: events.Key) -> None:
        in_input = isinstance(self.app.focused, Input)
        if in_input:
            if event.key == "down" and self.store.items:
                self.options.focus()
            else:
                return
        elif event.key == "space":
            self.toggle_highlighted()
        elif event.key in ("d", "delete"):
            self.delete_highlighted()
        elif event.key in ("escape", "a", "i"):
            self.query_one("#todo-input", Input).focus()
        else:
            return
        event.stop()
        event.prevent_default()
