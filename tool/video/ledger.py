"""Shared style for the demo video graphics ("registrar's ledger").

Colors and type come from the app (lib/core/theme/tokens.py equivalents in
tokens.dart and app_theme.dart): flat fills, hairlines, mono numerals, no
gradients, no shadows, no glow.

Two themes, matching the app: "paper" (light) and "ink" (dark).
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FONTS = os.path.join(ROOT, 'assets', 'fonts')
OUT = os.path.join(ROOT, 'demo-video', 'assets')

W, H = 1920, 1080
FPS = 30

# Layout (pixels on the 1920x1080 canvas). The phone recording is scaled to
# 432 px wide and cropped to 432x912 so the status bar falls outside.
SCREEN_W, SCREEN_H = 432, 912
SCREEN_CX = 640
SCREEN_X = SCREEN_CX - SCREEN_W // 2          # 424
SCREEN_Y = (H - SCREEN_H) // 2                # 84
BEZEL = 18
SCREEN_RADIUS = 38
RIGHT_X = 1000                                  # right column starts here
RIGHT_W = 824
MARGIN_X = 96
RULE_STEP = 54                                  # ledger rule spacing


def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip('#')
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


@dataclass(frozen=True)
class Theme:
    name: str
    bg: tuple
    surface: tuple
    hairline: tuple
    text: tuple
    muted: tuple
    faint: tuple
    blue: tuple
    green: tuple
    amber: tuple
    red: tuple
    bezel: tuple
    bezel_line: tuple


PAPER = Theme(
    'paper', _rgb('F6F5F1'), _rgb('FFFFFF'), _rgb('E3E1DA'), _rgb('14171C'),
    _rgb('5E6672'), _rgb('9AA0A8'), _rgb('2433C4'), _rgb('1F8A35'),
    _rgb('A86A00'), _rgb('C8331F'), _rgb('14171C'), _rgb('14171C'),
)
INK = Theme(
    'ink', _rgb('0B0D10'), _rgb('14171C'), _rgb('262B33'), _rgb('E9ECF1'),
    _rgb('8A93A0'), _rgb('59616D'), _rgb('8C98FF'), _rgb('3DBE5A'),
    _rgb('F0A818'), _rgb('F0594A'), _rgb('14171C'), _rgb('3A414B'),
)
THEMES = {'paper': PAPER, 'ink': INK}

# Scenes: number, counter label, title, one-line caption (all from the plan).
SCENES = [
    (1, 'PROBLEM', 'The problem', 'What is my grade right now?'),
    (2, 'MEET', 'Meet the app', 'Grades and GWA, on your phone.'),
    (3, 'SETUP', 'Setup', 'Weights must total 100%.'),
    (4, 'SCORES', 'Record scores', 'Score ÷ total = percent.'),
    (5, 'MATH', 'The math, visible', 'Σ(average × weight) = grade'),
    (6, 'PLAN', 'Plan ahead', 'Work backwards from a target.'),
    (7, 'PROGRESS', 'Progress', 'Lower is better.'),
    (8, 'PRIVATE', 'Private and portable', 'No account. No network.'),
    (9, 'CLOSE', 'LCC GradeTrack', 'Know your standing before grades come out.'),
]

# Default theme per scene (plan section 2: scenes 5 and 6 are light).
SCENE_THEME = {1: 'paper', 2: 'ink', 3: 'ink', 4: 'ink', 5: 'paper',
               6: 'paper', 7: 'ink', 8: 'ink', 9: 'ink'}


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    files = {
        'title': 'SchibstedGrotesk-ExtraBold.ttf',
        'bold': 'SchibstedGrotesk-Bold.ttf',
        'semi': 'SchibstedGrotesk-SemiBold.ttf',
        'ui': 'SchibstedGrotesk-Medium.ttf',
        'mono': 'JetBrainsMono-Regular.ttf',
        'monom': 'JetBrainsMono-Medium.ttf',
        'monob': 'JetBrainsMono-Bold.ttf',
    }
    return ImageFont.truetype(os.path.join(FONTS, files[name]), size)


def ease_out_cubic(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def canvas(theme: Theme | None = None, transparent: bool = False) -> Image.Image:
    if transparent or theme is None:
        return Image.new('RGBA', (W, H), (0, 0, 0, 0))
    return Image.new('RGBA', (W, H), theme.bg + (255,))


def text_width(draw: ImageDraw.ImageDraw, s: str, f, spacing: float = 0) -> float:
    return sum(draw.textlength(c, font=f) + spacing for c in s) - (spacing if s else 0)


def draw_text(draw: ImageDraw.ImageDraw, xy, s: str, f, fill, spacing: float = 0,
              anchor: str = 'ls'):
    """Draw text with letter spacing; anchor 'l*' or 'r*' on the x axis."""
    x, y = xy
    if anchor[0] == 'r':
        x -= text_width(draw, s, f, spacing)
    elif anchor[0] == 'm':
        x -= text_width(draw, s, f, spacing) / 2
    va = 's' if len(anchor) < 2 else anchor[1]
    for c in s:
        draw.text((x, y), c, font=f, fill=fill, anchor='l' + va)
        x += draw.textlength(c, font=f) + spacing
    return x


def ledger_background(theme: Theme) -> Image.Image:
    """Ruled page: hairlines every 54 px and one margin rule."""
    img = canvas(theme)
    d = ImageDraw.Draw(img)
    for y in range(RULE_STEP, H, RULE_STEP):
        d.line([(0, y), (W, y)], fill=theme.hairline, width=1)
    d.line([(MARGIN_X - 28, 0), (MARGIN_X - 28, H)], fill=theme.hairline, width=1)
    return img


def rounded_rect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def save(img: Image.Image, *parts: str) -> str:
    path = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)
    return path


def screen_rect() -> tuple[int, int, int, int]:
    return SCREEN_X, SCREEN_Y, SCREEN_X + SCREEN_W, SCREEN_Y + SCREEN_H


def screen_point(fx: float, fy: float) -> tuple[float, float]:
    """Map fractions of the phone screen (0..1) to canvas pixels."""
    return SCREEN_X + fx * SCREEN_W, SCREEN_Y + fy * SCREEN_H


def source_point(fx: float, fy: float, aspect: float) -> tuple[float, float]:
    """Map fractions of the *uncropped* source frame to canvas pixels.

    The recording is scaled to SCREEN_W wide (height = SCREEN_W * aspect, where
    aspect = source height / source width) and cropped evenly top and bottom to
    SCREEN_H. Fractions are what you read off the first frame of a recording.
    """
    full_h = SCREEN_W * aspect
    return (SCREEN_X + fx * SCREEN_W,
            SCREEN_Y + fy * full_h - (full_h - SCREEN_H) / 2)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def tick_positions(count: int, lo: float, hi: float) -> list[float]:
    return [lo + (hi - lo) * i / (count - 1) for i in range(count)]


__all__ = [n for n in dir() if not n.startswith('_')]
_ = math  # keep import for callers using ledger.math
