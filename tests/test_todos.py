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
