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
