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
