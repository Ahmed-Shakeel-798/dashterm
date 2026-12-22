from dashterm.app import DashtermApp
from dashterm.widgets.system import SystemPanel, SystemStats, bar, format_stats, gib


def test_bar_bounds():
    assert bar(0, 10) == "░" * 10
    assert bar(100, 10) == "█" * 10
    assert bar(50, 10) == "█" * 5 + "░" * 5
    assert bar(150, 10) == "█" * 10
    assert bar(-5, 10) == "░" * 10


def test_gib():
    assert gib(2 * 1024**3) == "2.0G"


def test_format_stats():
    s = SystemStats(25.0, 50.0, 4 * 1024**3, 8 * 1024**3, 75.0, 300 * 1024**3, 400 * 1024**3)
    text = format_stats(s)
    assert "CPU" in text and "25.0%" in text
    assert "4.0G/8.0G" in text
    assert "300.0G/400.0G" in text


async def test_system_panel_renders():
    app = DashtermApp()
    async with app.run_test():
        panel = app.query_one(SystemPanel)
        assert panel.border_title == "System"
        assert "CPU" in str(panel.render())


def test_bar_width_fits_panel():
    from dashterm.widgets.system import bar_width

    assert bar_width(40, 13) == 27
    assert bar_width(100, 13) == 30  # capped
    assert bar_width(10, 13) == 5  # floor


def test_no_line_is_wider_than_the_panel():
    import re

    s = SystemStats(100.0, 100.0, 16 * 1024**3, 16 * 1024**3, 100.0, 999 * 1024**3, 999 * 1024**3)
    for width in (24, 30, 40):
        for line in format_stats(s, width).splitlines():
            assert len(re.sub(r"\[/?dim\]", "", line)) <= width


async def test_system_panel_fits_its_box_at_default_size():
    import re

    app = DashtermApp()
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.pause(0.2)
        panel = app.query_one(SystemPanel)
        width = panel.content_size.width
        for line in str(panel.render()).splitlines():
            assert len(re.sub(r"\[/?dim\]", "", line)) <= width, (width, line)
