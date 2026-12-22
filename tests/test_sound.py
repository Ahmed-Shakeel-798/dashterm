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
    import re

    status = AudioStatus(1.0, True, 1.0)
    for width in (24, 30, 40):
        for line in format_sound(status, 1.0, width).splitlines():
            assert len(re.sub(r"\[/?red\]", "", line)) <= width
