import re

import pytest
from textual.content import Content

from dashterm.audio import AudioStatus
from dashterm.bars import BarColors, colors_from_theme, gradient_bar, mix
from dashterm.themes import SYNTHWAVE
from dashterm.widgets.sound import format_sound
from dashterm.widgets.system import SystemStats, format_stats

COLORS = BarColors("#000000", "#ffffff", "#444444")


def test_mix_endpoints_and_middle():
    assert mix("#000000", "#ffffff", 0) == "#000000"
    assert mix("#000000", "#ffffff", 1) == "#ffffff"
    assert mix("#000000", "#ffffff", 0.5) == "#808080"


@pytest.mark.parametrize("percent,filled", [(0, 0), (50, 5), (100, 10), (150, 10), (-5, 0)])
def test_gradient_bar_has_right_length_and_fill(percent, filled):
    plain = Content.from_markup(gradient_bar(percent, 10, COLORS)).plain
    assert len(plain) == 10
    assert plain.count("█") == filled and plain.count("░") == 10 - filled


def test_gradient_runs_from_start_to_end_colour():
    markup = gradient_bar(100, 5, COLORS)
    colours = re.findall(r"\[(#[0-9a-f]{6})\]█", markup)
    assert colours[0] == "#000000" and colours[-1] == "#ffffff"
    assert colours == sorted(colours)  # steadily brighter


def test_a_fuller_bar_reaches_the_hot_end():
    half = re.findall(r"\[(#[0-9a-f]{6})\]█", gradient_bar(50, 10, COLORS))
    assert half[-1] != "#ffffff"  # only half way along the gradient


def test_colors_from_theme():
    c = colors_from_theme(SYNTHWAVE)
    assert c.start == SYNTHWAVE.secondary and c.end == SYNTHWAVE.primary
    assert c.track.startswith("#") and len(c.track) == 7


def test_colors_from_theme_unusable_gives_none():
    class Odd:
        secondary = "not-a-colour"
        primary = "#ff0000"
        surface = "#000000"
        background = "#000000"
        foreground = "#ffffff"

    assert colors_from_theme(Odd()) is None
    assert colors_from_theme(None) is None


def test_system_and_sound_lines_still_fit_with_colour():
    s = SystemStats(100.0, 100.0, 16 * 1024**3, 16 * 1024**3, 100.0, 999 * 1024**3, 999 * 1024**3)
    for width in (24, 30, 40):
        for text in (
            format_stats(s, width, COLORS),
            format_sound(AudioStatus(1.0, True, 1.0), 1.0, width, COLORS),
        ):
            for line in text.splitlines():
                assert len(Content.from_markup(line).plain) <= width
