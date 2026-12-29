import pytest

from dashterm.app import DashtermApp
from dashterm.audio import AudioReader, AudioStatus, AudioUnavailable
from dashterm.widgets.sound import SoundPanel, format_sound, smooth


class FakeReader:
    def __init__(self, status):
        self.status = status

    def read(self):
        if self.status is None:
            raise AudioUnavailable("gone")
        return self.status


def test_format_sound():
    text = format_sound(AudioStatus(0.5, False, 0.25), 0.25)
    assert "50%" in text and "25%" in text and "MUTED" not in text
    assert "MUTED" in format_sound(AudioStatus(0.5, True, 0.0), 0.0)
    assert format_sound(None, 0.0) == "Audio unavailable"


def test_smooth_rises_instantly_and_falls_slowly():
    assert smooth(0.1, 0.9) == 0.9
    assert smooth(0.9, 0.0) == pytest.approx(0.82)
    assert smooth(0.05, 0.0) == 0.0


def test_reader_unavailable_off_windows(monkeypatch):
    monkeypatch.setattr("dashterm.audio.sys.platform", "linux")
    with pytest.raises(AudioUnavailable):
        AudioReader()


async def test_panel_with_fake_reader():
    app = DashtermApp()
    async with app.run_test() as pilot:
        panel = app.query_one(SoundPanel)
        panel._reader = FakeReader(AudioStatus(0.4, False, 0.6))
        await pilot.pause(0.25)
        text = str(panel.render())
        assert "40%" in text and "60%" in text


async def test_panel_without_audio_shows_unavailable(monkeypatch):
    def no_audio():
        raise AudioUnavailable("no device")

    monkeypatch.setattr("dashterm.widgets.sound.AudioReader", no_audio)
    app = DashtermApp()
    async with app.run_test():
        assert "unavailable" in str(app.query_one(SoundPanel).render())


def test_sound_lines_fit_panel_width():
    from textual.content import Content

    status = AudioStatus(1.0, True, 1.0)
    for width in (24, 30, 40):
        for line in format_sound(status, 1.0, width).splitlines():
            assert len(Content.from_markup(line).plain) <= width


class FakeEndpoint:
    """Stands in for the Windows COM volume interface."""

    def __init__(self):
        self.level, self.mute, self.fail = 0.5, 0, False

    def SetMasterVolumeLevelScalar(self, level, ctx):
        if self.fail:
            raise OSError("device gone")
        self.level = level

    def SetMute(self, muted, ctx):
        if self.fail:
            raise OSError("device gone")
        self.mute = muted


def make_reader():
    reader = object.__new__(AudioReader)  # skip the Windows-only setup
    reader._volume = FakeEndpoint()
    return reader


def test_set_volume_clamps_to_valid_range():
    reader = make_reader()
    reader.set_volume(0.7)
    assert reader._volume.level == 0.7
    reader.set_volume(3)
    assert reader._volume.level == 1.0
    reader.set_volume(-1)
    assert reader._volume.level == 0.0


def test_set_mute():
    reader = make_reader()
    reader.set_mute(True)
    assert reader._volume.mute == 1
    reader.set_mute(False)
    assert reader._volume.mute == 0


def test_device_errors_become_audio_unavailable():
    reader = make_reader()
    reader._volume.fail = True
    with pytest.raises(AudioUnavailable):
        reader.set_volume(0.5)
    with pytest.raises(AudioUnavailable):
        reader.set_mute(True)


def test_stepped_volume():
    from dashterm.audio import stepped_volume

    assert stepped_volume(0.5, 0.05) == 0.55
    assert stepped_volume(0.98, 0.05) == 1.0
    assert stepped_volume(0.02, -0.05) == 0.0
    assert stepped_volume(0.3, 0.1) == 0.4  # no float drift like 0.30000000000000004


class ControllableReader:
    """A fake output device that records what the panel asks of it."""

    def __init__(self, volume=0.5, muted=False):
        self.volume, self.muted, self.fail = volume, muted, False

    def read(self):
        return AudioStatus(self.volume, self.muted, 0.0)

    def set_volume(self, level):
        if self.fail:
            raise AudioUnavailable("device gone")
        self.volume = level

    def set_mute(self, muted):
        self.muted = muted




async def test_keys_change_volume_in_steps():
    reader = ControllableReader(0.5)
    app = DashtermApp()
    async with app.run_test() as pilot:
        app.query_one(SoundPanel)._reader = reader
        await pilot.press("f4")
        assert reader.volume == 0.55
        await pilot.press("f3", "f3")
        assert reader.volume == 0.45
        await pilot.press("ctrl+up")
        assert reader.volume == 0.5
        await pilot.press("ctrl+down")
        assert reader.volume == 0.45


async def test_volume_stops_at_the_ends():
    reader = ControllableReader(0.98)
    app = DashtermApp()
    async with app.run_test() as pilot:
        app.query_one(SoundPanel)._reader = reader
        await pilot.press("f4")
        assert reader.volume == 1.0
        reader.volume = 0.02
        await pilot.press("f3")
        assert reader.volume == 0.0


async def test_step_comes_from_config():
    from dashterm.config import Config

    reader = ControllableReader(0.5)
    app = DashtermApp(config=Config(volume_step=10))
    async with app.run_test() as pilot:
        app.query_one(SoundPanel)._reader = reader
        await pilot.press("f4")
        assert reader.volume == 0.6


async def test_mute_toggles_and_volume_up_unmutes():
    reader = ControllableReader(0.5)
    app = DashtermApp()
    async with app.run_test() as pilot:
        app.query_one(SoundPanel)._reader = reader
        await pilot.press("f5")
        assert reader.muted is True
        await pilot.press("f5")
        assert reader.muted is False
        await pilot.press("f5", "f4")
        assert reader.muted is False and reader.volume == 0.55
        await pilot.press("f5", "f3")  # turning down while muted leaves it muted
        assert reader.muted is True


async def test_panel_display_updates_after_a_change():
    reader = ControllableReader(0.5)
    app = DashtermApp()
    async with app.run_test(size=(100, 30)) as pilot:
        panel = app.query_one(SoundPanel)
        panel._reader = reader
        await pilot.press("f4")
        await pilot.pause(0.05)
        assert "55%" in panel.render().plain


async def test_buttons_can_be_clicked():
    reader = ControllableReader(0.5)
    app = DashtermApp()
    async with app.run_test(size=(120, 36)) as pilot:
        panel = app.query_one(SoundPanel)
        panel._reader = reader
        await pilot.pause(0.2)
        lines = panel.render().plain.splitlines()
        row = next(i for i, line in enumerate(lines) if "F4" in line)
        col = lines[row].index("F4")
        # the panel has a 1-cell border and 1x2 padding around its text
        await pilot.click(SoundPanel, offset=(col + 1 + 3, row + 2))
        await pilot.pause(0.1)
        assert reader.volume == 0.55


async def test_failure_and_no_audio_are_reported_not_fatal():
    reader = ControllableReader(0.5)
    reader.fail = True
    app = DashtermApp()
    async with app.run_test() as pilot:
        panel = app.query_one(SoundPanel)
        panel._reader = reader
        await pilot.press("f4")
        await pilot.pause(0.1)
        assert any("Could not change" in n.message for n in app._notifications)
        panel._reader = None
        await pilot.press("f4")
        await pilot.pause(0.1)
        assert any("not available" in n.message for n in app._notifications)
