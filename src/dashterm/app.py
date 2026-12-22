from textual.app import App, ComposeResult
from textual.containers import Grid
from textual.widgets import Footer, Header, Static

from dashterm.widgets.clock import ClockPanel
from dashterm.widgets.launcher import LauncherBar
from dashterm.widgets.network import NetworkPanel
from dashterm.widgets.sound import SoundPanel
from dashterm.widgets.system import SystemPanel


class Panel(Static):
    """A bordered placeholder panel."""

    def __init__(self, title: str, **kwargs) -> None:
        super().__init__(f"{title}\n(coming soon)", **kwargs)
        self.border_title = title


class DashtermApp(App):
    """The dashterm dashboard."""

    TITLE = "dashterm"
    CSS_PATH = "app.tcss"
    BINDINGS = [("ctrl+q", "quit", "Quit")]

    def compose(self) -> ComposeResult:
        yield Header()
        with Grid(id="grid"):
            yield ClockPanel(id="clock")
            yield SystemPanel(id="system")
            yield NetworkPanel(id="network")
            yield SoundPanel(id="sound")
        yield LauncherBar(id="launcher")
        yield Footer()
