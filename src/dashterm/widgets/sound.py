from textual.widgets import Static

from dashterm.audio import AudioReader, AudioStatus, AudioUnavailable, stepped_volume
from dashterm.bars import BarColors, colors_from_theme
from dashterm.widgets.system import bar_width, draw_bar

# Clickable with the mouse; the keys work too. Actions live on the app.
CONTROLS = (
    "[@click=app.volume_down]◀ F3[/]    "
    "[@click=app.volume_up]F4 ▶[/]    "
    "[@click=app.toggle_mute]F5 Mute[/]"
)

PEAK_DECAY = 0.08  # how much the displayed level falls per tick


def format_sound(
    status: AudioStatus | None, level: float, width: int = 40, colors: BarColors | None = None
) -> str:
    if status is None:
        return "Audio unavailable"
    w = bar_width(width, 13)  # "Level  " + " 100%"
    mute = "\n       [red]MUTED[/red]" if status.muted else ""
    return (
        f"Vol    {draw_bar(status.volume * 100, w, colors)} {status.volume * 100:3.0f}%{mute}\n"
        f"Level  {draw_bar(level * 100, w, colors)} {level * 100:3.0f}%\n\n"
        f"{CONTROLS}"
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

    def _write(self, action) -> None:
        """Run a volume change and show the result, or say why it failed."""
        if self._reader is None:
            self.app.notify("Audio is not available", severity="warning")
            return
        try:
            action(self._reader, self._reader.read())
        except AudioUnavailable as exc:
            self.app.notify(f"Could not change the volume: {exc}", severity="error")
        self.tick()

    def change_volume(self, delta: float) -> None:
        def apply(reader, status: AudioStatus) -> None:
            reader.set_volume(stepped_volume(status.volume, delta))
            if status.muted and delta > 0:
                reader.set_mute(False)  # turning it up should be audible

        self._write(apply)

    def toggle_mute(self) -> None:
        self._write(lambda reader, status: reader.set_mute(not status.muted))

    def tick(self) -> None:
        if self._reader is not None:
            try:
                self._status = self._reader.read()
                self._level = smooth(self._level, self._status.peak)
            except AudioUnavailable:
                self._status = None
        self.update(
            format_sound(
                self._status,
                self._level,
                self.content_size.width or 40,
                colors_from_theme(self.app.current_theme),
            )
        )
