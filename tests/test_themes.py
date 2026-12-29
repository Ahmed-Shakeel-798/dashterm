from dashterm.app import DashtermApp
from dashterm.themes import DEFAULT_THEME, SYNTHWAVE, THEMES


async def test_synthwave_is_the_default_theme():
    app = DashtermApp()
    async with app.run_test():
        assert DEFAULT_THEME == "synthwave"
        assert app.theme == "synthwave"
        assert app.current_theme is SYNTHWAVE or app.current_theme.name == "synthwave"
        assert app.current_theme.dark is True


async def test_builtin_themes_remain_available():
    app = DashtermApp()
    async with app.run_test():
        assert "synthwave" in app.available_themes
        assert "textual-dark" in app.available_themes
        assert "dracula" in app.available_themes


def test_every_theme_has_a_distinct_name_and_full_palette():
    names = [t.name for t in THEMES]
    assert len(names) == len(set(names))
    for t in THEMES:
        for field in ("primary", "secondary", "accent", "background", "surface", "panel", "foreground"):
            assert getattr(t, field), f"{t.name} is missing {field}"


async def test_theme_can_be_chosen_in_config():
    from dashterm.config import Config

    app = DashtermApp(config=Config(theme="dracula"))
    async with app.run_test():
        assert app.theme == "dracula"


async def test_unknown_theme_warns_and_falls_back():
    from dashterm.config import Config

    app = DashtermApp(config=Config(theme="no-such-theme"))
    async with app.run_test() as pilot:
        await pilot.pause(0.1)
        assert app.theme == "synthwave"
        assert any("no-such-theme" in n.message for n in app._notifications)
