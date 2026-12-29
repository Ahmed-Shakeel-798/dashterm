from dashterm.app import DashtermApp


async def test_app_shows_all_panels():
    app = DashtermApp()
    async with app.run_test() as pilot:
        for panel_id in ("clock", "system", "network", "sound", "launcher"):
            assert app.query_one(f"#{panel_id}") is not None
        await pilot.press("ctrl+q")


async def test_panels_are_bordered_and_sized():
    app = DashtermApp()
    async with app.run_test(size=(100, 30)):
        for panel_id in ("clock", "system", "network", "sound"):
            panel = app.query_one(f"#{panel_id}")
            assert panel.region.height >= 5
            assert panel.styles.border_top[0] == "double"
