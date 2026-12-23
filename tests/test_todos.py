import json

from dashterm.todos import TodoStore, default_todo_path


def test_empty_when_no_file(tmp_path):
    store = TodoStore(tmp_path / "todos.json")
    assert store.items == [] and store.warning is None


def test_add_toggle_remove_persist(tmp_path):
    path = tmp_path / "sub" / "todos.json"
    store = TodoStore(path)
    store.add("  buy milk ")
    store.add("write report")
    store.toggle(0)
    again = TodoStore(path)
    assert [(i.text, i.done) for i in again.items] == [("buy milk", True), ("write report", False)]
    assert again.done_count == 1
    again.remove(0)
    assert [i.text for i in TodoStore(path).items] == ["write report"]


def test_blank_items_are_ignored(tmp_path):
    store = TodoStore(tmp_path / "todos.json")
    assert store.add("   ") is None
    assert store.items == []
    assert not (tmp_path / "todos.json").exists()


def test_toggle_twice_restores(tmp_path):
    store = TodoStore(tmp_path / "todos.json")
    store.add("x")
    store.toggle(0)
    store.toggle(0)
    assert store.items[0].done is False


def test_corrupt_file_is_kept_and_reported(tmp_path):
    path = tmp_path / "todos.json"
    path.write_text("{not json")
    store = TodoStore(path)
    assert store.items == [] and "unreadable" in store.warning
    assert (tmp_path / "todos.json.bad").read_text() == "{not json"
    store.add("fresh")
    assert json.loads(path.read_text())["items"][0]["text"] == "fresh"


def test_wrong_shape_is_treated_as_corrupt(tmp_path):
    path = tmp_path / "todos.json"
    path.write_text(json.dumps({"items": [{"nope": 1}]}))
    assert TodoStore(path).warning is not None


def test_default_path_is_next_to_config():
    assert default_todo_path().name == "todos.json"
    assert default_todo_path().parent.name == "dashterm"


from datetime import datetime, timedelta, timezone

TZ = timezone(timedelta(hours=5))


def fixed_clock(*moments):
    it = iter(moments)
    return lambda: next(it)


def test_add_and_complete_record_timestamps(tmp_path):
    clock = fixed_clock(
        datetime(2026, 12, 22, 9, 0, 0, tzinfo=TZ),
        datetime(2026, 12, 22, 18, 30, 5, tzinfo=TZ),
        datetime(2026, 12, 22, 19, 0, 0, tzinfo=TZ),
    )
    store = TodoStore(tmp_path / "todos.json", clock=clock)
    item = store.add("gym")
    assert item.created_at == "2026-12-22T09:00:00+05:00"
    assert item.completed_at is None and item.created_known is True
    assert len(item.id) == 8
    store.toggle(0)
    assert store.items[0].completed_at == "2026-12-22T18:30:05+05:00"
    store.toggle(0)  # reopening clears the completion time
    assert store.items[0].completed_at is None


def test_ids_are_unique_and_survive_reload(tmp_path):
    path = tmp_path / "todos.json"
    store = TodoStore(path)
    store.add("a")
    store.add("b")
    assert store.items[0].id != store.items[1].id
    ids = [i.id for i in store.items]
    assert [i.id for i in TodoStore(path).items] == ids


def test_timestamps_survive_reload(tmp_path):
    path = tmp_path / "todos.json"
    store = TodoStore(path)
    store.add("a")
    store.toggle(0)
    again = TodoStore(path).items[0]
    assert again.created_at == store.items[0].created_at
    assert again.completed_at == store.items[0].completed_at


def test_old_format_file_is_upgraded_and_flagged(tmp_path):
    path = tmp_path / "todos.json"
    path.write_text(json.dumps({"items": [{"text": "old", "done": False}, {"text": "fin", "done": True}]}))
    moment = datetime(2026, 12, 22, 10, 0, 0, tzinfo=TZ)
    store = TodoStore(path, clock=lambda: moment)
    old, fin = store.items
    assert old.created_known is False and old.created_at == "2026-12-22T10:00:00+05:00"
    assert old.completed_at is None
    assert fin.completed_at == "2026-12-22T10:00:00+05:00"
    assert old.id and fin.id and old.id != fin.id
    saved = json.loads(path.read_text())
    assert saved["version"] == 2 and saved["items"][0]["id"] == old.id
    # A second load keeps the same ids (the upgrade happens only once).
    assert [i.id for i in TodoStore(path, clock=lambda: moment).items] == [old.id, fin.id]


def test_tasks_completed_on_earlier_days_are_archived(tmp_path):
    path = tmp_path / "todos.json"
    day = {"now": datetime(2026, 12, 22, 9, 0, tzinfo=TZ)}
    store = TodoStore(path, clock=lambda: day["now"])
    store.add("done today")
    store.add("done today too")
    store.add("still open")
    store.toggle(0)
    store.toggle(1)
    assert store.archive_old() == 0  # same day: nothing leaves
    day["now"] = datetime(2026, 12, 23, 0, 5, tzinfo=TZ)  # just after midnight
    assert store.archive_old() == 2
    assert [i.text for i in store.items] == ["still open"]
    assert [i.text for i in TodoStore(path, clock=lambda: day["now"]).items] == ["still open"]


def test_open_tasks_from_earlier_days_are_kept(tmp_path):
    day = {"now": datetime(2026, 12, 22, 9, 0, tzinfo=TZ)}
    store = TodoStore(tmp_path / "todos.json", clock=lambda: day["now"])
    store.add("never finished")
    day["now"] = datetime(2027, 1, 5, 9, 0, tzinfo=TZ)
    assert store.archive_old() == 0
    assert [i.text for i in store.items] == ["never finished"]


def test_archived_tasks_stay_in_history_and_load_archives(tmp_path):
    from dashterm.history import HistoryLog, read_events

    day = {"now": datetime(2026, 12, 22, 9, 0, tzinfo=TZ)}
    log = HistoryLog(tmp_path / "history.jsonl")
    store = TodoStore(tmp_path / "todos.json", clock=lambda: day["now"], history=log)
    store.add("gym")
    store.toggle(0)
    day["now"] = datetime(2026, 12, 23, 8, 0, tzinfo=TZ)
    reopened = TodoStore(tmp_path / "todos.json", clock=lambda: day["now"], history=log)
    assert reopened.items == []  # archived at startup
    assert [e["event"] for e in read_events(log.path)] == ["created", "completed"]


def test_unreadable_completion_time_is_not_archived(tmp_path):
    store = TodoStore(tmp_path / "todos.json")
    store.add("odd")
    store.toggle(0)
    store.items[0].completed_at = "garbage"
    assert store.archive_old() == 0 and len(store.items) == 1


def test_archive_done_removes_all_finished_tasks(tmp_path):
    store = TodoStore(tmp_path / "todos.json")
    for t in ("a", "b", "c"):
        store.add(t)
    store.toggle(0)
    store.toggle(2)
    assert store.archive_done() == 2
    assert [i.text for i in store.items] == ["b"]
    assert store.archive_done() == 0
    assert [i.text for i in TodoStore(tmp_path / "todos.json").items] == ["b"]
