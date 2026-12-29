"""Gradient usage bars that follow the active theme."""

from dataclasses import dataclass


@dataclass(frozen=True)
class BarColors:
    start: str  # left end of the bar
    end: str  # right end of the bar
    track: str  # the empty part


def _rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def mix(a: str, b: str, t: float) -> str:
    """Colour t of the way from a to b (both '#rrggbb')."""
    (r1, g1, b1), (r2, g2, b2) = _rgb(a), _rgb(b)
    r, g, bl = (round(x + (y - x) * t) for x, y in ((r1, r2), (g1, g2), (b1, b2)))
    return f"#{r:02x}{g:02x}{bl:02x}"


def colors_from_theme(theme) -> BarColors | None:
    """Bar colours for a Textual theme, or None if it has no usable hex colours."""
    try:
        start = theme.secondary or theme.primary
        end = theme.primary
        surface = theme.surface or theme.background
        track = mix(surface, theme.foreground, 0.22)
        for value in (start, end, track):
            _rgb(value)
        return BarColors(start, end, track)
    except (AttributeError, TypeError, ValueError):
        return None


def gradient_bar(percent: float, width: int, colors: BarColors) -> str:
    """A bar as markup. Colour runs from start to end across the full width, so
    a fuller bar reaches the 'hot' end."""
    percent = max(0.0, min(100.0, percent))
    filled = round(width * percent / 100)
    cells = []
    for i in range(filled):
        t = i / (width - 1) if width > 1 else 0
        cells.append(f"[{mix(colors.start, colors.end, t)}]█[/]")
    if width > filled:
        cells.append(f"[{colors.track}]{'░' * (width - filled)}[/]")
    return "".join(cells)
