from textual import events, work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.css.query import NoMatches
from textual.widgets import Input, OptionList

from dashterm.launcher.launch import launch
from dashterm.launcher.models import AppEntry
from dashterm.launcher.search import search
from dashterm.launcher.startmenu import list_start_apps
from dashterm.launcher.steam import list_steam_games


def load_entries() -> list[AppEntry]:
    """Everything launchable: Start Menu apps plus Steam games."""
    entries = list_start_apps() + list_steam_games()
    return sorted(entries, key=lambda e: e.name.lower())


class LauncherBar(Vertical):
    """Input box with live app suggestions. Enter launches the highlighted one."""

    def __init__(self, loader=load_entries, launcher=launch, **kwargs) -> None:
        super().__init__(**kwargs)
        self._loader = loader
        self._launcher = launcher
        self._entries: list[AppEntry] = []
        self._matches: list[AppEntry] = []

    def compose(self) -> ComposeResult:
        yield OptionList(id="suggestions")
        yield Input(placeholder="Launch an app... (type a name, Enter to open)", id="launcher-input")

    def on_mount(self) -> None:
        self.query_one("#suggestions", OptionList).display = False
        self.load_index()

    @work(thread=True)
    def load_index(self) -> None:
        entries = self._loader()
        try:
            self.app.call_from_thread(self.set_entries, entries)
        except RuntimeError:
            pass  # the app was closed while the index was loading

    def set_entries(self, entries: list[AppEntry]) -> None:
        if not self.is_attached:
            return  # closed before the index finished loading
        aliases = [AppEntry(n, t, "alias") for n, t in self.app.config.aliases.items()]
        alias_names = {a.name.lower() for a in aliases}
        self._entries = aliases + [e for e in entries if e.name.lower() not in alias_names]
        try:
            self.update_suggestions(self.query_one(Input).value)
        except NoMatches:
            pass  # the app is shutting down and the widgets are already gone

    def update_suggestions(self, query: str) -> None:
        self._matches = search(query, self._entries, self.app.config.max_suggestions)
        options = self.query_one("#suggestions", OptionList)
        options.clear_options()
        for entry in self._matches:
            tag = {"steam": "Steam", "alias": "Alias"}.get(entry.kind, "App")
            options.add_option(f"{entry.name}  [dim]{tag}[/dim]")
        options.display = bool(self._matches)
        if self._matches:
            options.highlighted = 0

    def on_input_changed(self, event: Input.Changed) -> None:
        self.update_suggestions(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        options = self.query_one("#suggestions", OptionList)
        index = options.highlighted
        if not self._matches or index is None:
            self.app.notify(f"No app matches '{event.value}'", severity="warning")
            return
        entry = self._matches[index]
        try:
            self._launcher(entry)
        except OSError as exc:
            self.app.notify(f"Could not launch {entry.name}: {exc}", severity="error")
            return
        self.app.notify(f"Launched {entry.name}")
        event.input.value = ""

    def on_key(self, event: events.Key) -> None:
        options = self.query_one("#suggestions", OptionList)
        if not self._matches:
            return
        if event.key == "down":
            options.action_cursor_down()
        elif event.key == "up":
            options.action_cursor_up()
        elif event.key == "tab":
            index = options.highlighted or 0
            box = self.query_one(Input)
            box.value = self._matches[index].name
            box.cursor_position = len(box.value)
        else:
            return
        event.stop()
        event.prevent_default()
