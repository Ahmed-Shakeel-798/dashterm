import threading
import time
from datetime import datetime, timedelta

from dashterm.alarms import AlarmStore
from dashterm.app import DashtermApp
from dashterm.config import Config
from dashterm.ring import Ringer
from dashterm.todos import TodoStore
from dashterm.widgets.alarm_screen import AlarmScreen

NOW = datetime(2026, 12, 29, 14, 0, 0)


class FakeRinger:
    def __init__(self):
        self.starts = self.stops = 0

    def start(self):
        self.starts += 1

    def stop(self):
        self.stops += 1


def make_app(tmp_path, config=None):
    state = {"now": NOW}
    store = AlarmStore(tmp_path / "alarms.json", clock=lambda: state["now"])
    ringer = FakeRinger()
    app = DashtermApp(
        config=config or Config(),
        todos=TodoStore(tmp_path / "todos.json"),
        alarms=store,
        ringer=ringer,
    )
    return app, store, state, ringer


# --- the beeping itself -------------------------------------------------------

def test_ringer_beeps_until_stopped():
    calls = []
    ringer = Ringer(beep=lambda freq, ms: calls.append(freq))
    ringer.start()
    time.sleep(0.3)
    assert ringer.ringing and calls[:2] == [880, 1175]
    ringer.stop()
    assert not ringer.ringing
    count = len(calls)
    time.sleep(0.3)
    assert len(calls) == count  # really silent after stop


def test_ringer_gives_up_after_max_seconds():
    ringer = Ringer(beep=lambda f, ms: None, max_seconds=0.5)
    ringer.start()
    time.sleep(2.5)
    assert not ringer.ringing
    ringer.stop()


def test_ringer_without_a_sound_device_is_silent_not_broken():
    Ringer(beep=None).start()  # off Windows: does nothing

    def broken(freq, ms):
        raise RuntimeError("no device")

    ringer = Ringer(beep=broken)
    ringer.start()
    time.sleep(0.2)
    assert not ringer.ringing  # gave up quietly
    ringer.stop()


def test_ringer_start_twice_does_not_double_up():
    seen = set()
    ringer = Ringer(beep=lambda f, ms: seen.add(threading.get_ident()))
    ringer.start()
    ringer.start()
    time.sleep(0.2)
    ringer.stop()
    assert len(seen) == 1


# --- the alarm screen -----------------------------------------------------

async def test_due_alarm_shows_screen_and_starts_ringing(tmp_path):
    app, store, clock, ringer = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        store.add("14:05 stand up")
        assert not isinstance(app.screen, AlarmScreen)
        clock["now"] = datetime(2026, 12, 29, 14, 5, 3)
        app.check_alarms()
        await pilot.pause(0.1)
        assert isinstance(app.screen, AlarmScreen)
        assert "stand up" in app.screen.query_one("#alarm-body").render().plain
        assert "14:05" in app.screen.query_one("#alarm-body").render().plain
        assert ringer.starts == 1 and ringer.stops == 0


async def test_enter_dismisses_and_stops_the_sound(tmp_path):
    app, store, clock, ringer = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        store.add("14:05 stand up")
        clock["now"] = datetime(2026, 12, 29, 14, 5, 3)
        app.check_alarms()
        await pilot.pause(0.1)
        await pilot.press("enter")
        await pilot.pause(0.1)
        assert not isinstance(app.screen, AlarmScreen)
        assert ringer.stops == 1
        assert store.items == []  # a one-off is finished
        app.check_alarms()
        await pilot.pause(0.1)
        assert ringer.starts == 1  # does not ring again


async def test_snooze_brings_it_back_after_the_snooze_time(tmp_path):
    app, store, clock, ringer = make_app(tmp_path, Config(snooze_minutes=7))
    async with app.run_test(size=(120, 36)) as pilot:
        store.add("14:05 stand up")
        clock["now"] = datetime(2026, 12, 29, 14, 5, 3)
        app.check_alarms()
        await pilot.pause(0.1)
        await pilot.press("s")
        await pilot.pause(0.1)
        assert not isinstance(app.screen, AlarmScreen) and ringer.stops == 1
        assert [a.label for a in store.items] == ["stand up"]
        assert store.items[0].due == datetime(2026, 12, 29, 14, 12, 3)
        assert any("Snoozed for 7 min" in n.message for n in app._notifications)
        clock["now"] = datetime(2026, 12, 29, 14, 12, 10)
        app.check_alarms()
        await pilot.pause(0.1)
        assert isinstance(app.screen, AlarmScreen) and ringer.starts == 2


async def test_two_alarms_at_once_share_one_screen(tmp_path):
    app, store, clock, ringer = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        store.add("14:05 first")
        store.add("14:05 second")
        clock["now"] = datetime(2026, 12, 29, 14, 5, 2)
        app.check_alarms()
        await pilot.pause(0.1)
        body = app.screen.query_one("#alarm-body").render().plain
        assert "first" in body and "second" in body
        assert ringer.starts == 1


async def test_alarm_arriving_while_one_is_ringing_is_added(tmp_path):
    app, store, clock, ringer = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        store.add("14:05 first")
        store.add("14:06 second")
        clock["now"] = datetime(2026, 12, 29, 14, 5, 2)
        app.check_alarms()
        await pilot.pause(0.1)
        clock["now"] = datetime(2026, 12, 29, 14, 6, 2)
        app.check_alarms()
        await pilot.pause(0.1)
        body = app.screen.query_one("#alarm-body").render().plain
        assert "first" in body and "second" in body
        assert ringer.starts == 1  # one screen, one sound
        await pilot.press("enter")
        await pilot.pause(0.1)
        assert ringer.stops == 1 and not isinstance(app.screen, AlarmScreen)


async def test_snoozing_several_snoozes_all_of_them(tmp_path):
    app, store, clock, ringer = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        store.add("14:05 first")
        store.add("14:05 second")
        clock["now"] = datetime(2026, 12, 29, 14, 5, 2)
        app.check_alarms()
        await pilot.pause(0.1)
        await pilot.press("s")
        await pilot.pause(0.1)
        assert sorted(a.label for a in store.items) == ["first", "second"]


async def test_daily_alarm_keeps_its_place_after_ringing(tmp_path):
    app, store, clock, ringer = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        store.add("14:05 daily gym")
        clock["now"] = datetime(2026, 12, 29, 14, 5, 3)
        app.check_alarms()
        await pilot.pause(0.1)
        await pilot.press("enter")
        await pilot.pause(0.1)
        assert [a.due for a in store.items] == [datetime(2026, 12, 30, 14, 5)]


async def test_alarm_missed_while_closed_is_reported_not_rung(tmp_path):
    state = {"now": NOW}
    store = AlarmStore(tmp_path / "alarms.json", clock=lambda: state["now"])
    store.add("14:05 overslept")
    state["now"] = datetime(2026, 12, 29, 20, 0)  # next start, hours later
    ringer = FakeRinger()
    app = DashtermApp(todos=TodoStore(tmp_path / "t.json"), alarms=store, ringer=ringer)
    async with app.run_test(size=(120, 36)) as pilot:
        await pilot.pause(0.1)
        assert not isinstance(app.screen, AlarmScreen) and ringer.starts == 0
        assert any("Missed alarm: 14:05 overslept" in n.message for n in app._notifications)
        assert store.items == []


async def test_alarms_are_checked_every_second_on_their_own(tmp_path):
    app, store, clock, ringer = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        store.add("14:05 by itself")
        clock["now"] = datetime(2026, 12, 29, 14, 5, 3)
        await pilot.pause(1.4)  # no manual check: the timer finds it
        assert isinstance(app.screen, AlarmScreen) and ringer.starts == 1


async def test_clock_panel_list_updates_when_an_alarm_finishes(tmp_path):
    from textual.widgets import OptionList

    app, store, clock, ringer = make_app(tmp_path)
    async with app.run_test(size=(120, 36)) as pilot:
        store.add("14:05 once")
        app.query_one("#alarm-list", OptionList).clear_options()
        app.query_one("ClockPanel").refresh_alarms()
        assert app.query_one("#alarm-list", OptionList).option_count == 1
        clock["now"] = datetime(2026, 12, 29, 14, 5, 3)
        app.check_alarms()
        await pilot.pause(0.1)
        await pilot.press("enter")
        await pilot.pause(0.1)
        assert app.query_one("#alarm-list", OptionList).option_count == 0
