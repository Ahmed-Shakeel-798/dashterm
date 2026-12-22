from pathlib import Path

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Static

from dashterm.history import read_events, render_history


class HistoryScreen(ModalScreen):
    """Every to-do you created or finished, day by day."""

    BINDINGS = [("escape", "dismiss", "Close"), ("f2", "dismiss", "Close")]

    def __init__(self, path: Path | None) -> None:
        super().__init__()
        self._path = path

    def compose(self) -> ComposeResult:
        events = read_events(self._path) if self._path else []
        with VerticalScroll(id="history-box"):
            yield Static(render_history(events), id="history-text")

    def on_mount(self) -> None:
        box = self.query_one("#history-box")
        box.border_title = "History"
        box.border_subtitle = "Esc to close"
