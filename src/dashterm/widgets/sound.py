from textual.widgets import Static

from dashterm.audio import AudioReader, AudioStatus, AudioUnavailable
from dashterm.widgets.system import bar

PEAK_DECAY = 0.08  # how much the displayed level falls per tick


def format_sound(status: AudioStatus | None, level: float) -> str:
    if status is None:
        return "Audio unavailable"
    mute = "  [red]MUTED[/red]" if status.muted else ""
    return (
        f"Vol    {bar(status.volume * 100)} {status.volume * 100:3.0f}%{mute}\n"
        f"Level  {bar(level * 100)} {level * 100:3.0f}%"
    )


def smooth(previous: float, peak: float) -> float:
    """Rise instantly, fall gradually, so the meter is readable."""
    return max(peak, previous - PEAK_DECAY, 0.0)


class SoundPanel(Static):
    """System volume and a live output level meter."""

    def __init__(self, reader=None, **kwargs) -> None:
        super().__init__(**kwargs)
        self._reader = reader
        self._level = 0.0
        self._status: AudioStatus | None = None

    def on_mount(self) -> None:
        self.border_title = "Sound"
        if self._reader is None:
            try:
                self._reader = AudioReader()
            except AudioUnavailable:
                self._reader = None
        self.tick()
        self.set_interval(0.1, self.tick)

    def tick(self) -> None:
        if self._reader is not None:
            try:
                self._status = self._reader.read()
                self._level = smooth(self._level, self._status.peak)
            except AudioUnavailable:
                self._status = None
        self.update(format_sound(self._status, self._level))
