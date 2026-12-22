import json
from datetime import datetime, timedelta, timezone

from dashterm.history import HistoryLog, read_events
from dashterm.todos import TodoStore

TZ = timezone(timedelta(hours=5))


def make_store(tmp_path, *moments):
    it = iter(moments)
    log = HistoryLog(tmp_path / "history.jsonl")
    return TodoStore(tmp_path / "todos.json", clock=lambda: next(it), history=log), log


def test_every_change_is_logged(tmp_path):
    store, log = make_store(
        tmp_path,
        datetime(2026, 12, 22, 9, 0, tzinfo=TZ),   # created_at stamp
        datetime(2026, 12, 22, 9, 0, tzinfo=TZ),   # event time
        datetime(2026, 12, 22, 18, 0, tzinfo=TZ),  # completed_at
        datetime(2026, 12, 22, 18, 0, tzinfo=TZ),
        datetime(2026, 12, 22, 19, 0, tzinfo=TZ),  # reopen: only the event time
        datetime(2026, 12, 22, 20, 0, tzinfo=TZ),  # delete
    )
    store.add("gym")
    store.toggle(0)
    store.toggle(0)
    store.remove(0)
    events = read_events(log.path)
    assert [e["event"] for e in events] == ["created", "completed", "reopened", "deleted"]
    assert {e["text"] for e in events} == {"gym"}
    assert len({e["id"] for e in events}) == 1
    assert events[0]["time"] == "2026-12-22T09:00:00+05:00"
    assert events[1]["time"] == "2026-12-22T18:00:00+05:00"
    assert events[1]["created_at"] == "2026-12-22T09:00:00+05:00"
    assert events[3]["was_done"] is False


def test_deleting_keeps_the_history(tmp_path):
    store, log = make_store(tmp_path, *[datetime(2026, 12, 22, 9, i, tzinfo=TZ) for i in range(10)])
    store.add("temp")
    store.remove(0)
    assert store.items == []
    assert [e["event"] for e in read_events(log.path)] == ["created", "deleted"]


def test_log_is_json_lines_and_appends(tmp_path):
    log = HistoryLog(tmp_path / "sub" / "history.jsonl")
    log.append("t1", "created", "a", "héllo")
    log.append("t2", "completed", "a", "héllo")
    lines = log.path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and json.loads(lines[0])["text"] == "héllo"


def test_read_events_skips_damaged_lines(tmp_path):
    p = tmp_path / "history.jsonl"
    good = json.dumps({"time": "t", "event": "created", "id": "a", "text": "x"})
    p.write_text(f"{good}\nnot json\n{{\"time\": 1}}\n\n{good}\n", encoding="utf-8")
    assert len(read_events(p)) == 2
    assert read_events(tmp_path / "missing.jsonl") == []


def test_migrated_items_are_logged_as_imported(tmp_path):
    path = tmp_path / "todos.json"
    path.write_text(json.dumps({"items": [{"text": "old", "done": True}]}))
    log = HistoryLog(tmp_path / "history.jsonl")
    TodoStore(path, history=log)
    TodoStore(path, history=log)  # a second start must not log it again
    events = read_events(log.path)
    assert [e["event"] for e in events] == ["imported"]
    assert events[0]["done"] is True and events[0]["created_known"] is False


def test_history_failure_does_not_lose_the_item(tmp_path):
    blocker = tmp_path / "blocked"
    blocker.write_text("a file, so it cannot be a folder")
    store = TodoStore(tmp_path / "todos.json", history=HistoryLog(blocker / "history.jsonl"))
    store.add("keep me")
    assert store.last_error and "history" in store.last_error
    assert [i.text for i in TodoStore(tmp_path / "todos.json").items] == ["keep me"]
    store.add("works again?")  # still tries, still doesn't crash
