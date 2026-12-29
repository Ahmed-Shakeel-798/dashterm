import json
from datetime import datetime, timedelta

import pytest

from dashterm.alarms import GRACE, AlarmStore, next_occurrence, parse_alarm

NOW = datetime(2026, 12, 29, 14, 0, 30)


def p(text, now=NOW):
    return parse_alarm(text, now)


def test_time_later_today_and_earlier_means_tomorrow():
    assert p("15:30").due == datetime(2026, 12, 29, 15, 30)
    assert p("13:00").due == datetime(2026, 12, 30, 13, 0)
    assert p("14:00").due == datetime(2026, 12, 30, 14, 0)  # already passed this minute


@pytest.mark.parametrize(
    "text,hour,minute",
    [("7:30", 7, 30), ("07:05", 7, 5), ("7pm", 19, 0), ("7:30pm", 19, 30), ("7:30 PM", 19, 30),
     ("12am", 0, 0), ("12pm", 12, 0), ("12:15am", 0, 15), ("0:00", 0, 0), ("23:59", 23, 59)],
)
def test_time_formats(text, hour, minute):
    due = p(text).due
    assert (due.hour, due.minute) == (hour, minute) and due.second == 0


def test_label_and_default_label():
    assert p("7:30 wake up now").label == "wake up now"
    assert p("7:30").label == "Alarm"


def test_daily_keyword():
    a = p("7:30 daily gym")
    assert a.repeat is True and a.label == "gym"
    assert p("7pm every day").repeat is True
    assert p("7:30 dailyish").repeat is False  # only the whole word counts


def test_relative_timers():
    assert p("in 20m tea").due == datetime(2026, 12, 29, 14, 20, 30)
    assert p("in 1h30m").due == datetime(2026, 12, 29, 15, 30, 30)
    assert p("in 2h").due == datetime(2026, 12, 29, 16, 0, 30)
    assert p("in 20m tea").label == "tea" and p("in 5m").label == "Timer"
    assert p("in 5m").repeat is False


@pytest.mark.parametrize(
    "text",
    ["", "   ", "wake up", "7", "5 jobs", "25:00", "7:61", "13pm", "0pm", "in", "in 0m", "in 25h", "in soon"],
)
def test_bad_input_gives_a_hint(text):
    with pytest.raises(ValueError) as err:
        p(text)
    assert str(err.value)


def test_next_occurrence():
    due = datetime(2026, 12, 25, 7, 30)
    assert next_occurrence(due, NOW) == datetime(2026, 12, 30, 7, 30)
    future = datetime(2026, 12, 30, 7, 30)
    assert next_occurrence(future, NOW) == future


def make(tmp_path, moments=None):
    state = {"now": NOW}
    return AlarmStore(tmp_path / "alarms.json", clock=lambda: state["now"]), state


def test_add_persists_and_sorts(tmp_path):
    store, _ = make(tmp_path)
    store.add("18:00 late")
    store.add("15:00 early")
    assert [a.label for a in store.items] == ["early", "late"]
    again, _ = make(tmp_path)
    assert [(a.label, a.due) for a in again.items] == [(a.label, a.due) for a in store.items]
    assert [a.id for a in again.items] == [a.id for a in store.items]


def test_bad_text_adds_nothing(tmp_path):
    store, _ = make(tmp_path)
    with pytest.raises(ValueError):
        store.add("nonsense")
    assert store.items == [] and not (tmp_path / "alarms.json").exists()


def test_one_off_alarm_rings_once_then_is_removed(tmp_path):
    store, clock = make(tmp_path)
    store.add("14:05 tea")
    assert store.collect_due() == ([], [])
    clock["now"] = datetime(2026, 12, 29, 14, 5, 10)
    ring, missed = store.collect_due()
    assert [a.label for a in ring] == ["tea"] and missed == []
    assert store.items == []
    assert store.collect_due() == ([], [])  # does not ring twice


def test_daily_alarm_rings_and_moves_to_tomorrow(tmp_path):
    store, clock = make(tmp_path)
    store.add("14:05 daily gym")
    clock["now"] = datetime(2026, 12, 29, 14, 5, 1)
    ring, _ = store.collect_due()
    assert len(ring) == 1
    assert store.items[0].due == datetime(2026, 12, 30, 14, 5)
    assert store.collect_due() == ([], [])


def test_alarm_found_long_after_its_time_is_missed_not_rung(tmp_path):
    store, clock = make(tmp_path)
    store.add("14:05 once")
    store.add("14:10 daily every")
    clock["now"] = datetime(2026, 12, 29, 20, 0, 0)  # app was closed all afternoon
    ring, missed = store.collect_due()
    assert ring == [] and [a.label for a in missed] == ["once", "every"]
    assert [a.label for a in store.items] == ["every"]
    assert store.items[0].due == datetime(2026, 12, 30, 14, 10)


def test_grace_period_boundary(tmp_path):
    store, clock = make(tmp_path)
    store.add("14:05 x")
    clock["now"] = datetime(2026, 12, 29, 14, 5) + GRACE
    assert len(store.collect_due()[0]) == 1
    store2, clock2 = make(tmp_path / "b")
    store2.add("14:05 x")
    clock2["now"] = datetime(2026, 12, 29, 14, 5) + GRACE + timedelta(seconds=1)
    assert len(store2.collect_due()[1]) == 1


def test_disabled_alarms_do_not_ring_and_reenable_picks_a_future_time(tmp_path):
    store, clock = make(tmp_path)
    alarm = store.add("14:05 daily gym")
    store.toggle(alarm.id)
    assert store.items[0].enabled is False
    clock["now"] = datetime(2026, 12, 29, 15, 0)
    assert store.collect_due() == ([], [])
    store.toggle(alarm.id)
    assert store.items[0].enabled is True
    assert store.items[0].due == datetime(2026, 12, 30, 14, 5)


def test_remove(tmp_path):
    store, _ = make(tmp_path)
    a = store.add("15:00 a")
    store.add("16:00 b")
    store.remove(a.id)
    assert [x.label for x in store.items] == ["b"]
    assert [x.label for x in make(tmp_path)[0].items] == ["b"]


def test_snooze_rings_again_as_a_one_off(tmp_path):
    store, clock = make(tmp_path)
    store.add("14:05 daily gym")
    clock["now"] = datetime(2026, 12, 29, 14, 5, 2)
    ring, _ = store.collect_due()
    again = store.snooze(ring[0], 5)
    assert again.due == datetime(2026, 12, 29, 14, 10, 2) and again.repeat is False
    assert len(store.items) == 2  # tomorrow's daily one and the snooze
    clock["now"] = datetime(2026, 12, 29, 14, 10, 5)
    assert [a.label for a in store.collect_due()[0]] == ["gym"]


def test_corrupt_file_is_kept(tmp_path):
    (tmp_path / "alarms.json").write_text("{bad")
    store, _ = make(tmp_path)
    assert store.items == [] and "unreadable" in store.warning
    assert (tmp_path / "alarms.json.bad").exists()
    store.add("15:00 ok")
    assert json.loads((tmp_path / "alarms.json").read_text())["alarms"][0]["label"] == "ok"


def test_save_failure_is_reported_not_raised(tmp_path):
    blocker = tmp_path / "blocked"
    blocker.write_text("x")
    store = AlarmStore(blocker / "alarms.json", clock=lambda: NOW)
    store.add("15:00 ok")
    assert store.last_error and [a.label for a in store.items] == ["ok"]
