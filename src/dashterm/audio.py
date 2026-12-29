"""Windows audio access (system volume and live output level) via pycaw."""

import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class AudioStatus:
    volume: float  # master volume, 0.0-1.0
    muted: bool
    peak: float  # loudness of audio playing right now, 0.0-1.0


class AudioUnavailable(Exception):
    """Raised when audio cannot be read (non-Windows, no device, no pycaw)."""


class AudioReader:
    """Reads the default output device. Create once; call read() repeatedly."""

    def __init__(self) -> None:
        if sys.platform != "win32":
            raise AudioUnavailable("audio is only supported on Windows")
        try:
            from ctypes import POINTER, cast

            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import (
                AudioUtilities,
                IAudioEndpointVolume,
                IAudioMeterInformation,
            )

            device = AudioUtilities.GetSpeakers()
            # Newer pycaw wraps the raw COM device in `_dev`.
            raw = getattr(device, "_dev", device)
            self._volume = cast(
                raw.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None),
                POINTER(IAudioEndpointVolume),
            )
            self._meter = cast(
                raw.Activate(IAudioMeterInformation._iid_, CLSCTX_ALL, None),
                POINTER(IAudioMeterInformation),
            )
        except Exception as exc:  # missing pycaw, no device, COM errors
            raise AudioUnavailable(str(exc)) from exc

    def read(self) -> AudioStatus:
        try:
            return AudioStatus(
                volume=float(self._volume.GetMasterVolumeLevelScalar()),
                muted=bool(self._volume.GetMute()),
                peak=float(self._meter.GetPeakValue()),
            )
        except Exception as exc:  # device unplugged or changed
            raise AudioUnavailable(str(exc)) from exc

    def set_volume(self, level: float) -> None:
        """Set the master volume (0.0-1.0)."""
        level = max(0.0, min(1.0, level))
        try:
            self._volume.SetMasterVolumeLevelScalar(level, None)
        except Exception as exc:
            raise AudioUnavailable(str(exc)) from exc

    def set_mute(self, muted: bool) -> None:
        try:
            self._volume.SetMute(1 if muted else 0, None)
        except Exception as exc:
            raise AudioUnavailable(str(exc)) from exc


def stepped_volume(current: float, delta: float) -> float:
    """current + delta, kept in 0..1 and rounded so repeated steps stay tidy."""
    return round(max(0.0, min(1.0, current + delta)), 2)
