from datetime import date, datetime, timedelta, timezone

from dashterm.app import DashtermApp
from dashterm.history import (
    HistoryLog,
    format_duration,
    group_by_day,
    render_history,
)
from dashterm.todos import TodoStore
from dashterm.widgets.history_screen import HistoryScreen

TZ = timezone(timedelta(hours=5))


def ev(time, event, id="a", text="gym", **extra):
    return {"time": time, "event": event, "id": id, "text": text, **extra}


EVENTS = [
    ev("2026-12-21T08:00:00+05:00", "created", "b", "report"),
    ev("2026-12-22T09:00:00+05:00", "created"),
    ev("2026-12-22T18:30:00+05:00", "completed"),
    ev("2026-12-22T20:00:00+05:00", "deleted", "b", "report"),
]


def test_group_by_day_newest_first_and_ordered_within_day():
    days = group_by_day(EVENTS)
    assert [d for d, _ in days] == [date(2026, 12, 22), date(2026, 12, 21)]
    assert [e["event"] for e in days[0][1]] == ["created", "completed", "deleted"]


def test_group_by_day_skips_bad_times():
    assert group_by_day([ev("nonsense", "created")]) == []


def test_format_duration():
    assert format_duration(timedelta(seconds=20)) == "under a minute"
    assert format_duration(timedelta(minutes=45)) == "45m"
    assert format_duration(timedelta(hours=9, minutes=30)) == "9h 30m"
    assert format_duration(timedelta(days=2, hours=3, minutes=10)) == "2d 3h"


def test_render_history_shows_days_times_and_durations():
    text = render_history(EVENTS).plain
    assert text.index("Tuesday, 22 December 2026") < text.index("Monday, 21 December 2026")
    assert "1 created · 1 completed" in text
    assert "09:00" in text and "18:30" in text
    assert "completed" in text and "gym" in text
    assert "(took 9h 30m)" in text


def test_render_history_empty_and_markup_safe():
    assert "No history yet" in render_history([]).plain
    tricky = render_history([ev("2026-12-22T09:00:00+05:00", "created", text="[bold]x[/bold] [red")])
    assert "[bold]x[/bold] [red" in tricky.plain


def test_no_duration_for_tasks_created_before_tracking():
    events = [
        ev("2026-12-22T09:00:00+05:00", "imported", done=False, created_known=False),
        ev("2026-12-22T18:00:00+05:00", "completed"),
    ]
    assert "took" not in render_history(events).plain


async def test_f2_opens_history_and_escape_closes(tmp_path):
    log = HistoryLog(tmp_path / "history.jsonl")
    store = TodoStore(tmp_path / "todos.json", history=log)
    store.add("gym")
    store.toggle(0)
    app = DashtermApp(todos=store)
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("f2")
        await pilot.pause(0.1)
        assert isinstance(app.screen, HistoryScreen)
        text = app.screen.query_one("#history-text").render().plain
        assert "gym" in text and "created" in text and "completed" in text
        await pilot.press("escape")
        await pilot.pause(0.1)
        assert not isinstance(app.screen, HistoryScreen)


async def test_f2_with_no_history_says_so(tmp_path):
    app = DashtermApp(todos=TodoStore(tmp_path / "todos.json"))  # no log configured
    async with app.run_test() as pilot:
        await pilot.press("f2")
        await pilot.pause(0.1)
        assert "No history yet" in app.screen.query_one("#history-text").render().plain


def test_events_within_a_day_are_sorted_by_time():
    late_first = [
        ev("2026-12-22T20:00:00+05:00", "deleted"),
        ev("2026-12-22T09:00:00+05:00", "created"),
    ]
    assert [e["event"] for e in group_by_day(late_first)[0][1]] == ["created", "deleted"]
