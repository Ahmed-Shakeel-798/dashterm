from textual.app import App, ComposeResult
from textual.containers import Grid
from textual.widgets import Footer, Header

from dashterm.config import Config, load_config
from dashterm.widgets.clock import ClockPanel
from dashterm.widgets.launcher import LauncherBar
from dashterm.widgets.network import NetworkPanel
from dashterm.widgets.sound import SoundPanel
from dashterm.widgets.system import SystemPanel


class DashtermApp(App):
    """The dashterm dashboard."""

    TITLE = "dashterm"
    CSS_PATH = "app.tcss"
    BINDINGS = [("ctrl+q", "quit", "Quit")]

    def __init__(self, config: Config | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.config = config if config is not None else load_config()

    def on_mount(self) -> None:
        for warning in self.config.warnings:
            self.notify(warning, title="Config", severity="warning", timeout=10)

    def compose(self) -> ComposeResult:
        yield Header()
        with Grid(id="grid"):
            yield ClockPanel(id="clock")
            yield SystemPanel(id="system")
            yield NetworkPanel(id="network")
            yield SoundPanel(id="sound")
        yield LauncherBar(id="launcher")
        yield Footer()
