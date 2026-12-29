from datetime import datetime, timedelta

from textual.widgets import Input, OptionList

from dashterm.alarms import Alarm, AlarmStore
from dashterm.app import DashtermApp
from dashterm.todos import TodoStore
from dashterm.widgets.clock import ClockPanel, describe_alarm, next_alarm_line

NOW = datetime(2026, 12, 29, 14, 0, 30)


def alarm(label, due, repeat=False, enabled=True):
    return Alarm(label, due, repeat, enabled)


def test_next_alarm_line():
    assert "No alarms" in next_alarm_line([], NOW)
    line = next_alarm_line(
        [alarm("later", datetime(2026, 12, 29, 20, 0)), alarm("soon", datetime(2026, 12, 29, 15, 30))], NOW
    )
    assert "15:30" in line and "soon" in line and "1h 29m" in line
    off = [alarm("off", datetime(2026, 12, 29, 15, 0), enabled=False)]
    assert "No alarms" in next_alarm_line(off, NOW)
    assert "3:30 PM" in next_alarm_line([alarm("x", datetime(2026, 12, 29, 15, 30))], NOW, use_24h=False)


def test_next_alarm_line_escapes_markup_in_labels():
    assert "\\[bold" in next_alarm_line([alarm("[bold", datetime(2026, 12, 29, 15, 0))], NOW)


def test_describe_alarm():
    today = describe_alarm(alarm("gym", datetime(2026, 12, 29, 18, 0)), NOW).plain
    assert today == "18:00  gym"
    assert "tmrw" in describe_alarm(alarm("gym", datetime(2026, 12, 30, 7, 0)), NOW).plain
    assert "03 Jan" in describe_alarm(alarm("gym", datetime(2027, 1, 3, 7, 0)), NOW).plain
    assert "↻" in describe_alarm(alarm("gym", datetime(2026, 12, 29, 18, 0), repeat=True), NOW).plain


def make_app(tmp_path, labels=()):
    store = AlarmStore(tmp_path / "alarms.json")
    for text in labels:
        store.add(text)
    return DashtermApp(todos=TodoStore(tmp_path / "todos.json"), alarms=store), store


async def type_text(pilot, text):
    for ch in text:
        await pilot.press("space" if ch == " " else "colon" if ch == ":" else ch)


async def test_add_alarm_from_the_clock_panel(tmp_path):
    app, store = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        await pilot.press("ctrl+r")
        assert app.focused.id == "alarm-input"
        await type_text(pilot, "23:15 gym")
        await pilot.press("enter")
        await pilot.pause(0.1)
        assert [a.label for a in store.items] == ["gym"]
        assert store.items[0].due.hour == 23 and store.items[0].due.minute == 15
        assert app.query_one("#alarm-list", OptionList).option_count == 1
        assert app.query_one("#alarm-input", Input).value == ""
        assert any("Alarm set" in n.message for n in app._notifications)
        assert "gym" in str(app.query_one("#clock-text").render())  # shown as the next alarm


async def test_bad_alarm_text_explains_and_keeps_what_you_typed(tmp_path):
    app, store = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        await pilot.press("ctrl+r")
        await type_text(pilot, "wake up")
        await pilot.press("enter")
        await pilot.pause(0.1)
        assert store.items == []
        assert any("time first" in n.message for n in app._notifications)
        assert app.query_one("#alarm-input", Input).value == "wake up"


async def test_empty_enter_does_nothing(tmp_path):
    app, store = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        await pilot.press("ctrl+r", "enter")
        await pilot.pause(0.1)
        assert store.items == [] and not app._notifications


async def test_toggle_and_delete_from_the_list(tmp_path):
    app, store = make_app(tmp_path, ["23:00 a", "23:30 b"])
    async with app.run_test(size=(120, 36)) as pilot:
        def by_label(label):
            return next(a for a in store.items if a.label == label)

        await pilot.press("ctrl+r", "down", "space")
        await pilot.pause(0.1)
        assert by_label("a").enabled is False and by_label("b").enabled is True
        assert [a.label for a in store.items] == ["b", "a"]  # switched-off sorts last
        # the highlight follows "a", so Space again switches the same alarm back on
        await pilot.press("space")
        await pilot.pause(0.1)
        assert by_label("a").enabled is True and by_label("b").enabled is True
        await pilot.press("d")
        await pilot.pause(0.1)
        assert [a.label for a in store.items] == ["b"]
        assert app.query_one("#alarm-list", OptionList).option_count == 1


async def test_typing_d_or_space_in_the_input_does_not_touch_alarms(tmp_path):
    app, store = make_app(tmp_path, ["23:00 a"])
    async with app.run_test(size=(120, 36)) as pilot:
        await pilot.press("ctrl+r", "d", "space", "backspace", "backspace")
        await pilot.pause(0.1)
        assert len(store.items) == 1 and store.items[0].enabled is True


async def test_alarm_list_keys_show_in_footer_only_when_focused(tmp_path):
    app, _ = make_app(tmp_path, ["23:00 a"])
    async with app.run_test(size=(120, 36)) as pilot:
        assert "d" not in app.screen.active_bindings
        await pilot.press("ctrl+r", "down")
        await pilot.pause(0.05)
        assert {"space", "d", "escape"} <= set(app.screen.active_bindings)


async def test_alarms_survive_restart(tmp_path):
    app, _ = make_app(tmp_path, ["23:00 keep me"])
    async with app.run_test(size=(120, 36)):
        pass
    again = AlarmStore(tmp_path / "alarms.json")
    assert [a.label for a in again.items] == ["keep me"]


async def test_clock_panel_still_shows_time_and_title(tmp_path):
    app, _ = make_app(tmp_path)
    async with app.run_test(size=(100, 30)):
        clock = app.query_one(ClockPanel)
        assert clock.border_title == "Clock"
        assert clock.region.height >= 8
        assert "No alarms" in str(app.query_one("#clock-text").render())
