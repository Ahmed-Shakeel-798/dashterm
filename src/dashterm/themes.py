"""Colour themes. SYNTHWAVE is the default: neon pink and cyan on deep indigo."""

from textual.theme import Theme

SYNTHWAVE = Theme(
    name="synthwave",
    primary="#ff2a9d",      # hot neon pink: borders, focus
    secondary="#01cdfe",    # electric cyan: titles, bars
    accent="#b967ff",       # ultraviolet
    warning="#fffb96",      # sunset yellow
    error="#ff3860",
    success="#05ffa1",      # mint neon
    foreground="#f4e9ff",
    background="#140a2a",   # deep indigo
    surface="#1d1040",
    panel="#2a1659",
    dark=True,
    variables={
        "block-cursor-foreground": "#140a2a",
        "block-cursor-background": "#ff2a9d",
        "input-cursor-background": "#01cdfe",
        "input-selection-background": "#b967ff 50%",
        "footer-key-foreground": "#fffb96",
        "footer-description-foreground": "#f4e9ff",
        "border": "#ff2a9d",
        "border-blurred": "#5b2a86",
    },
)

THEMES = [SYNTHWAVE]
DEFAULT_THEME = SYNTHWAVE.name
