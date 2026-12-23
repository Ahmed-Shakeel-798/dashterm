from textual.widgets import Input, OptionList

from dashterm.app import DashtermApp
from dashterm.config import Config
from dashterm.todos import TodoStore
from dashterm.widgets.todo import TodoSidebar


def make_app(tmp_path, items=(), hide_done=False):
    store = TodoStore(tmp_path / "todos.json")
    for text in items:
        store.add(text)
    return DashtermApp(config=Config(todo_hide_done=hide_done), todos=store), store


async def type_text(pilot, text):
    for ch in text:
        await pilot.press("space" if ch == " " else ch)


async def test_add_item_through_sidebar(tmp_path):
    app, store = make_app(tmp_path)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t")
        await type_text(pilot, "buy milk")
        await pilot.press("enter")
        await pilot.pause(0.1)
        assert [i.text for i in store.items] == ["buy milk"]
        assert app.query_one("#todo-list", OptionList).option_count == 1
        assert app.query_one("#todo-input", Input).value == ""
        assert app.query_one(TodoSidebar).border_title == "To-do (0/1)"


async def test_mark_done_with_space_and_persist(tmp_path):
    app, store = make_app(tmp_path, ["one", "two"])
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t")
        await pilot.press("down")  # into the list
        await pilot.press("down")  # highlight second item
        await pilot.press("space")
        await pilot.pause(0.1)
        assert [i.done for i in store.items] == [False, True]
        assert app.query_one(TodoSidebar).border_title == "To-do (1/2)"
    assert [i.done for i in TodoStore(tmp_path / "todos.json").items] == [False, True]


async def test_enter_toggles_and_space_untoggles(tmp_path):
    app, store = make_app(tmp_path, ["one"])
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "down", "enter")
        await pilot.pause(0.1)
        assert store.items[0].done is True
        await pilot.press("space")
        await pilot.pause(0.1)
        assert store.items[0].done is False


async def test_delete_with_d(tmp_path):
    app, store = make_app(tmp_path, ["one", "two"])
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "down", "d")
        await pilot.pause(0.1)
        assert [i.text for i in store.items] == ["two"]


async def test_escape_returns_to_input_and_typing_d_in_input_is_text(tmp_path):
    app, store = make_app(tmp_path, ["one"])
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "down", "escape")
        assert app.focused.id == "todo-input"
        await type_text(pilot, "dd")
        assert app.query_one("#todo-input", Input).value == "dd"
        assert len(store.items) == 1


async def test_blank_item_not_added(tmp_path):
    app, store = make_app(tmp_path)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "enter")
        await pilot.pause(0.1)
        assert store.items == []


async def test_focus_shortcuts_and_default_focus(tmp_path):
    app, _ = make_app(tmp_path)
    async with app.run_test() as pilot:
        assert app.focused.id == "launcher-input"
        await pilot.press("ctrl+t")
        assert app.focused.id == "todo-input"
        await pilot.press("ctrl+l")
        assert app.focused.id == "launcher-input"


async def test_existing_items_shown_at_start_and_corrupt_file_warns(tmp_path):
    (tmp_path / "todos.json").write_text("garbage")
    app, _ = make_app(tmp_path)
    async with app.run_test() as pilot:
        await pilot.pause(0.1)
        assert any("unreadable" in n.message for n in app._notifications)


async def test_ctrl_b_hides_and_shows_sidebar(tmp_path):
    app, _ = make_app(tmp_path)
    async with app.run_test(size=(100, 30)) as pilot:
        sidebar = app.query_one(TodoSidebar)
        grid_width = app.query_one("#grid").region.width
        await pilot.press("ctrl+b")
        assert sidebar.display is False
        assert app.query_one("#grid").region.width > grid_width  # panels reclaim the space
        await pilot.press("ctrl+b")
        assert sidebar.display is True


async def test_hiding_sidebar_moves_focus_to_launcher(tmp_path):
    app, _ = make_app(tmp_path)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t")
        assert app.focused.id == "todo-input"
        await pilot.press("ctrl+b")
        assert app.focused.id == "launcher-input"


async def test_ctrl_t_reveals_hidden_sidebar(tmp_path):
    app, _ = make_app(tmp_path)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+b")
        await pilot.press("ctrl+t")
        assert app.query_one(TodoSidebar).display is True
        assert app.focused.id == "todo-input"


async def test_sidebar_actions_are_written_to_history(tmp_path):
    from dashterm.history import HistoryLog, read_events

    log = HistoryLog(tmp_path / "history.jsonl")
    store = TodoStore(tmp_path / "todos.json", history=log)
    app = DashtermApp(todos=store)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t")
        for ch in "gym":
            await pilot.press(ch)
        await pilot.press("enter", "down", "space")
        await pilot.pause(0.1)
    assert [e["event"] for e in read_events(log.path)] == ["created", "completed"]


async def test_save_problem_is_reported(tmp_path):
    from dashterm.history import HistoryLog

    blocker = tmp_path / "blocked"
    blocker.write_text("x")
    store = TodoStore(tmp_path / "todos.json", history=HistoryLog(blocker / "h.jsonl"))
    app = DashtermApp(todos=store)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t")
        await pilot.press("a", "enter")
        await pilot.pause(0.1)
        assert any("Could not save" in n.message for n in app._notifications)
        assert [i.text for i in store.items] == ["a"]


async def test_sidebar_hides_yesterdays_completed_tasks(tmp_path):
    path = tmp_path / "todos.json"
    store = TodoStore(path)
    store.add("old done")
    store.add("open")
    store.toggle(0)
    store.items[0].completed_at = "2000-01-01T10:00:00+00:00"  # long ago
    store.save()
    app = DashtermApp(todos=TodoStore(path))
    async with app.run_test() as pilot:
        await pilot.pause(0.1)
        assert app.query_one("#todo-list", OptionList).option_count == 1


async def test_list_keys_are_listed_in_footer_only_when_list_has_focus(tmp_path):
    app, _ = make_app(tmp_path, ["one"])
    async with app.run_test() as pilot:
        def shown():
            return {key for key, _ in app.screen.active_bindings.items()}

        assert "d" not in shown()  # launcher has focus
        await pilot.press("ctrl+t", "down")
        await pilot.pause(0.05)
        assert {"space", "d", "escape"} <= shown()
        descriptions = {b.binding.description for b in app.screen.active_bindings.values()}
        assert "Delete" in descriptions and "Done / not done" in descriptions


async def test_backspace_also_deletes_from_list(tmp_path):
    app, store = make_app(tmp_path, ["one", "two"])
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "down", "backspace")
        await pilot.pause(0.1)
        assert [i.text for i in store.items] == ["two"]


async def test_keys_do_nothing_to_the_list_while_typing(tmp_path):
    app, store = make_app(tmp_path, ["one"])
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "d", "backspace")
        await pilot.pause(0.1)
        assert [i.text for i in store.items] == ["one"]
        assert app.query_one("#todo-input", Input).value == ""  # d typed, then erased


async def test_done_task_disappears_at_once_but_is_kept_in_history(tmp_path):
    from dashterm.history import HistoryLog, read_events

    log = HistoryLog(tmp_path / "history.jsonl")
    store = TodoStore(tmp_path / "todos.json", history=log)
    store.add("one")
    store.add("two")
    app = DashtermApp(config=Config(todo_hide_done=True), todos=store)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "down", "space")
        await pilot.pause(0.1)
        assert [i.text for i in store.items] == ["two"]
        assert app.query_one("#todo-list", OptionList).option_count == 1
        assert app.query_one(TodoSidebar).border_title == "To-do (1)"
        assert any("Done: one" in n.message for n in app._notifications)
    assert [e["event"] for e in read_events(log.path)] == ["created", "created", "completed"]
    assert [i.text for i in TodoStore(tmp_path / "todos.json").items] == ["two"]


async def test_enter_also_hides_done_and_highlight_stays_in_range(tmp_path):
    app, store = make_app(tmp_path, ["one", "two"], hide_done=True)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "down", "down", "enter")  # finish the last one
        await pilot.pause(0.1)
        assert [i.text for i in store.items] == ["one"]
        assert app.query_one("#todo-list", OptionList).highlighted == 0


async def test_done_tasks_left_from_before_are_cleared_at_start(tmp_path):
    store = TodoStore(tmp_path / "todos.json")
    store.add("finished earlier")
    store.add("open")
    store.toggle(0)
    app = DashtermApp(config=Config(todo_hide_done=True), todos=TodoStore(tmp_path / "todos.json"))
    async with app.run_test() as pilot:
        await pilot.pause(0.1)
        assert app.query_one("#todo-list", OptionList).option_count == 1


async def test_hide_done_can_be_turned_off(tmp_path):
    app, store = make_app(tmp_path, ["one"], hide_done=False)
    async with app.run_test() as pilot:
        await pilot.press("ctrl+t", "down", "space")
        await pilot.pause(0.1)
        assert store.items[0].done is True
        assert app.query_one(TodoSidebar).border_title == "To-do (1/1)"
