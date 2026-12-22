from dashterm.app import DashtermApp


async def test_app_shows_all_panels():
    app = DashtermApp()
    async with app.run_test() as pilot:
        for panel_id in ("clock", "system", "network", "sound", "launcher"):
            assert app.query_one(f"#{panel_id}") is not None
        await pilot.press("ctrl+q")
