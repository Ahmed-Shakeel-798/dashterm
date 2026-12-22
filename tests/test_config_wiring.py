from textual.widgets import Input, OptionList

from dashterm.app import DashtermApp
from dashterm.config import Config
from dashterm.launcher.models import AppEntry
from dashterm.widgets.launcher import LauncherBar
from dashterm.widgets.system import SystemPanel


async def test_app_loads_config_from_file(tmp_path, monkeypatch):
    cfg_dir = tmp_path / "xdg" / "dashterm"
    cfg_dir.mkdir(parents=True)
    (cfg_dir / "config.toml").write_text("[clock]\nuse_24h = false\n")
    monkeypatch.setattr("dashterm.config.sys.platform", "linux")
    assert DashtermApp().config.use_24h is False


async def test_warnings_are_shown_as_notifications():
    app = DashtermApp(config=Config(warnings=["system.refresh_seconds must be >= 0.5"]))
    async with app.run_test() as pilot:
        await pilot.pause(0.1)
        assert any("refresh_seconds" in n.message for n in app._notifications)


async def test_system_interval_comes_from_config(monkeypatch):
    seen = []
    original = SystemPanel.set_interval

    def spy(self, interval, *args, **kwargs):
        seen.append(interval)
        return original(self, interval, *args, **kwargs)

    monkeypatch.setattr(SystemPanel, "set_interval", spy)
    app = DashtermApp(config=Config(system_refresh_seconds=7))
    async with app.run_test():
        assert seen == [7]


async def test_aliases_and_max_suggestions():
    cfg = Config(max_suggestions=2, aliases={"notes": "C:\\notes.txt", "steam": "alias-steam"})
    launched = []
    entries = [AppEntry("Steam", "real-steam"), AppEntry("Stellar", "a"), AppEntry("Stencil", "b")]
    app = DashtermApp(config=cfg)
    bar = LauncherBar(loader=lambda: entries, launcher=launched.append, id="launcher")
    app.compose = lambda: iter([bar])
    async with app.run_test() as pilot:
        await pilot.pause(0.2)
        app.query_one(Input).focus()
        for ch in "ste":
            await pilot.press(ch)
        await pilot.pause(0.1)
        assert app.query_one("#suggestions", OptionList).option_count == 2
        await pilot.press("enter")
        await pilot.pause(0.1)
        # the alias wins over the indexed app with the same name
        assert launched[0].target == "alias-steam"
        assert launched[0].kind == "alias"


async def test_sidebar_starts_hidden_when_configured(tmp_path):
    from dashterm.todos import TodoStore
    from dashterm.widgets.todo import TodoSidebar

    app = DashtermApp(config=Config(todo_start_hidden=True), todos=TodoStore(tmp_path / "t.json"))
    async with app.run_test(size=(100, 30)) as pilot:
        assert app.query_one(TodoSidebar).display is False
        assert app.focused.id == "launcher-input"
        await pilot.press("ctrl+b")
        assert app.query_one(TodoSidebar).display is True


async def test_sidebar_visible_by_default(tmp_path):
    from dashterm.todos import TodoStore
    from dashterm.widgets.todo import TodoSidebar

    app = DashtermApp(todos=TodoStore(tmp_path / "t.json"))
    async with app.run_test():
        assert app.query_one(TodoSidebar).display is True


async def test_data_dir_setting_controls_where_files_go(tmp_path):
    from pathlib import Path

    target = tmp_path / "cloud" / "dash"
    app = DashtermApp(config=Config(data_dir=target))
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "a", "enter")
        await pilot.pause(0.1)
    assert (target / "todos.json").exists()
    assert (target / "history.jsonl").exists()
