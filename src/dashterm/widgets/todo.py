from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import Input, OptionList


def render_item(text: str, done: bool) -> Text:
    if done:
        return Text(f"☑ {text}", style="dim strike")
    return Text(f"☐ {text}")


class TodoList(OptionList):
    """The list itself. Its keys show in the footer while it has focus."""

    BINDINGS = [
        Binding("space", "toggle_done", "Done / not done"),
        Binding("d,delete,backspace", "delete_item", "Delete"),
        Binding("escape", "back_to_input", "Add new"),
    ]

    def action_toggle_done(self) -> None:
        self.query_ancestor(TodoSidebar).toggle_highlighted()

    def action_delete_item(self) -> None:
        self.query_ancestor(TodoSidebar).delete_highlighted()

    def action_back_to_input(self) -> None:
        self.query_ancestor(TodoSidebar).query_one("#todo-input", Input).focus()


class TodoSidebar(Vertical):
    """To-do list. Add with the input, toggle done with Space/Enter, delete with d."""

    def compose(self) -> ComposeResult:
        yield TodoList(id="todo-list")
        yield Input(placeholder="New to-do, Enter to add", id="todo-input")

    def on_mount(self) -> None:
        self.store = self.app.todos
        if self.store.warning:
            self.app.notify(self.store.warning, title="To-do", severity="warning", timeout=10)
        self.hide_done = self.app.config.todo_hide_done
        if self.hide_done:
            self.store.archive_done()  # finished earlier today, before this start
        self.refresh_list()
        self.set_interval(60, self.roll_over)  # clear yesterday's tasks after midnight

    def roll_over(self) -> None:
        if self.store.archive_old():
            self.report_errors()
            self.refresh_list(self.options.highlighted)

    @property
    def options(self) -> OptionList:
        return self.query_one("#todo-list", TodoList)

    def refresh_list(self, highlight: int | None = None) -> None:
        options = self.options
        options.clear_options()
        for item in self.store.items:
            options.add_option(render_item(item.text, item.done))
        total = len(self.store.items)
        if not total:
            self.border_title = "To-do"
        elif self.hide_done:
            self.border_title = f"To-do ({total})"
        else:
            self.border_title = f"To-do ({self.store.done_count}/{total})"
        if total:
            options.highlighted = min(highlight if highlight is not None else 0, total - 1)

    def report_errors(self) -> None:
        if self.store.last_error:
            self.app.notify(f"Could not save: {self.store.last_error}", severity="error", timeout=10)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        item = self.store.add(event.value)
        self.report_errors()
        if item is not None:
            event.input.value = ""
            self.refresh_list(highlight=len(self.store.items) - 1)

    def toggle_highlighted(self) -> None:
        index = self.options.highlighted
        if index is None:
            return
        item = self.store.items[index]
        self.store.toggle(index)
        if self.hide_done and item.done:
            text = item.text
            self.store.archive_done()
            self.report_errors()
            self.app.notify(f"Done: {text}  (see F2 for history)", timeout=3)
        else:
            self.report_errors()
        self.refresh_list(highlight=index)

    def delete_highlighted(self) -> None:
        index = self.options.highlighted
        if index is None:
            return
        self.store.remove(index)
        self.report_errors()
        self.refresh_list(highlight=index)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.toggle_highlighted()

    def on_key(self, event: events.Key) -> None:
        # From the input, Down moves into the list (when there is something to pick).
        if event.key == "down" and isinstance(self.app.focused, Input) and self.store.items:
            self.options.focus()
            event.stop()
            event.prevent_default()
