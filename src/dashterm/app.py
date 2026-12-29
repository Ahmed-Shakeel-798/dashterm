from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Grid, Horizontal
from textual.widgets import Footer, Header

from dashterm.alarms import AlarmStore, open_alarm_store
from dashterm.config import Config, load_config
from dashterm.themes import DEFAULT_THEME, THEMES
from dashterm.todos import TodoStore, open_store
from dashterm.widgets.clock import ClockPanel
from dashterm.widgets.history_screen import HistoryScreen
from dashterm.widgets.launcher import LauncherBar
from dashterm.widgets.network import NetworkPanel
from dashterm.widgets.sound import SoundPanel
from dashterm.widgets.system import SystemPanel
from dashterm.widgets.todo import TodoSidebar


class DashtermApp(App):
    """The dashterm dashboard."""

    TITLE = "◢◤  D A S H T E R M  ◥◣"
    CSS_PATH = "app.tcss"
    AUTO_FOCUS = "#launcher-input"
    BINDINGS = [
        ("ctrl+q", "quit", "Quit"),
        ("ctrl+t", "focus_todo", "To-do"),
        ("ctrl+l", "focus_launcher", "Launcher"),
        ("ctrl+r", "focus_alarm", "Alarm"),
        ("ctrl+b", "toggle_sidebar", "Hide/show to-do"),
        ("f2", "show_history", "History"),
        Binding("f3,ctrl+down", "volume_down", "Vol -", show=False),
        Binding("f4,ctrl+up", "volume_up", "Vol +", show=False),
        Binding("f5", "toggle_mute", "Mute", show=False),
    ]

    def __init__(
        self,
        config: Config | None = None,
        todos: TodoStore | None = None,
        alarms: AlarmStore | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.config = config if config is not None else load_config()
        self.todos = todos if todos is not None else open_store(self.config.data_dir)
        self.alarms = alarms if alarms is not None else open_alarm_store(self.config.data_dir)

    def action_focus_todo(self) -> None:
        sidebar = self.query_one(TodoSidebar)
        sidebar.display = True
        self.query_one("#todo-input").focus()

    def action_volume_up(self) -> None:
        self.query_one(SoundPanel).change_volume(self.config.volume_step / 100)

    def action_volume_down(self) -> None:
        self.query_one(SoundPanel).change_volume(-self.config.volume_step / 100)

    def action_toggle_mute(self) -> None:
        self.query_one(SoundPanel).toggle_mute()

    def action_show_history(self) -> None:
        history = self.todos.history
        self.push_screen(HistoryScreen(history.path if history else None))

    def action_toggle_sidebar(self) -> None:
        sidebar = self.query_one(TodoSidebar)
        sidebar.display = not sidebar.display
        if not sidebar.display and sidebar.has_focus_within:
            self.query_one("#launcher-input").focus()

    def action_focus_alarm(self) -> None:
        self.query_one("#alarm-input").focus()

    def action_focus_launcher(self) -> None:
        self.query_one("#launcher-input").focus()

    def on_mount(self) -> None:
        for theme in THEMES:
            self.register_theme(theme)
        wanted = self.config.theme or DEFAULT_THEME
        if wanted not in self.available_themes:
            self.notify(
                f"Unknown theme '{wanted}'. Press Ctrl+P and search 'theme' to see the list.",
                title="Config",
                severity="warning",
                timeout=10,
            )
            wanted = DEFAULT_THEME
        self.theme = wanted  # others stay available from Ctrl+P
        if self.config.todo_start_hidden:
            self.query_one(TodoSidebar).display = False
        for warning in self.config.warnings:
            self.notify(warning, title="Config", severity="warning", timeout=10)

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="body"):
            with Grid(id="grid"):
                yield ClockPanel(id="clock")
                yield SystemPanel(id="system")
                yield NetworkPanel(id="network")
                yield SoundPanel(id="sound")
            yield TodoSidebar(id="todo")
        yield LauncherBar(id="launcher")
        yield Footer()
