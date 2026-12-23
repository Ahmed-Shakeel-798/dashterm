from textual.widgets import Input, OptionList

from dashterm.app import DashtermApp
from dashterm.launcher.models import AppEntry
from dashterm.widgets.launcher import LauncherBar

ENTRIES = [
    AppEntry("Docker Desktop", "shell:AppsFolder\\Docker"),
    AppEntry("Steam", "shell:AppsFolder\\Steam"),
    AppEntry("Dota 2", "steam://rungameid/570", "steam"),
]


def make_app(launched):
    app = DashtermApp()
    bar = LauncherBar(loader=lambda: ENTRIES, launcher=launched.append, id="launcher")
    app.compose = lambda: iter([bar])  # only the launcher is under test here
    return app


async def type_text(pilot, text):
    for ch in text:
        await pilot.press(ch)
    await pilot.pause(0.1)


async def test_suggestions_appear_while_typing():
    app = make_app([])
    async with app.run_test() as pilot:
        await pilot.pause(0.2)
        app.query_one(Input).focus()
        await type_text(pilot, "dock")
        options = app.query_one("#suggestions", OptionList)
        assert options.display
        assert options.option_count == 1


async def test_enter_launches_highlighted():
    launched = []
    app = make_app(launched)
    async with app.run_test() as pilot:
        await pilot.pause(0.2)
        app.query_one(Input).focus()
        await type_text(pilot, "do")
        await pilot.press("down")
        await pilot.press("enter")
        await pilot.pause(0.1)
        assert len(launched) == 1
        assert launched[0].name in {"Docker Desktop", "Dota 2"}
        assert app.query_one(Input).value == ""


async def test_tab_completes_name():
    app = make_app([])
    async with app.run_test() as pilot:
        await pilot.pause(0.2)
        app.query_one(Input).focus()
        await type_text(pilot, "stea")
        await pilot.press("tab")
        assert app.query_one(Input).value == "Steam"


async def test_enter_without_match_launches_nothing():
    launched = []
    app = make_app(launched)
    async with app.run_test() as pilot:
        await pilot.pause(0.2)
        app.query_one(Input).focus()
        await type_text(pilot, "zzzzqq")
        await pilot.press("enter")
        await pilot.pause(0.1)
        assert launched == []


def test_late_index_result_after_close_is_ignored():
    bar = LauncherBar(loader=lambda: ENTRIES)  # never mounted, like an app that already quit
    bar.set_entries(ENTRIES)  # must not raise


async def test_late_index_result_while_widgets_are_removed_is_ignored():
    app = make_app([])
    async with app.run_test() as pilot:
        await pilot.pause(0.2)
        bar = app.query_one(LauncherBar)
        await bar.query_one("#suggestions").remove()  # as during shutdown
        bar.set_entries(ENTRIES)  # must not raise
