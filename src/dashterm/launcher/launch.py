import os

from dashterm.launcher.models import AppEntry


def launch(entry: AppEntry) -> None:
    """Open the app or game. Windows only."""
    os.startfile(entry.target)  # type: ignore[attr-defined]
