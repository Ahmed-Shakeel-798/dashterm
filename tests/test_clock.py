from datetime import datetime

from dashterm.app import DashtermApp
from dashterm.widgets.clock import ClockPanel, format_clock


def test_format_clock():
    text = format_clock(datetime(2026, 3, 5, 9, 7, 3))
    assert "09:07:03" in text
    assert "Thursday, 05 March 2026" in text


async def test_clock_panel_renders_time():
    app = DashtermApp()
    async with app.run_test():
        clock = app.query_one(ClockPanel)
        assert clock.border_title == "Clock"
        assert ":" in str(clock.query_one("#clock-text").render())


def test_format_clock_12_hour():
    afternoon = format_clock(datetime(2026, 3, 5, 15, 7, 3), use_24h=False)
    assert "3:07:03 PM" in afternoon
    assert "12:00:00 AM" in format_clock(datetime(2026, 3, 5, 0, 0, 0), use_24h=False)
