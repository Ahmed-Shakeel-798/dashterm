from dataclasses import dataclass


@dataclass(frozen=True)
class AppEntry:
    name: str
    target: str  # what os.startfile receives
    kind: str = "app"  # "app" or "steam"
