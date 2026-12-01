#!/usr/bin/env python3
"""Composite a scene preview from the generated assets and an app screenshot.

    python3 tool/video/preview.py SCENE_NUMBER SCREENSHOT.png [out.png]

The screenshot is scaled to 432 px wide and cropped to 432x912, the same rule
to use on a real phone recording in the editor.
"""
import os
import sys

from PIL import Image

import ledger as L


def fit_screen(shot: Image.Image) -> Image.Image:
    s = L.SCREEN_W / shot.width
    shot = shot.resize((L.SCREEN_W, round(shot.height * s)), Image.LANCZOS)
    top = max(0, (shot.height - L.SCREEN_H) // 2)
    return shot.crop((0, top, L.SCREEN_W, top + L.SCREEN_H))


def compose(scene: int, shot_path: str, theme: str | None = None, callouts=()) -> Image.Image:
    name = theme or L.SCENE_THEME[scene]
    a = os.path.join(L.OUT)
    img = Image.open(os.path.join(a, 'backgrounds', f'bg_{name}.png')).convert('RGBA')
    shot = fit_screen(Image.open(shot_path).convert('RGBA'))
    img.alpha_composite(shot, (L.SCREEN_X, L.SCREEN_Y))
    for layer in (f'phone/phone_frame_{name}.png', f'counters/counter_{scene:02d}_{name}.png',
                  f'titles/title_{scene:02d}_{name}.png', *callouts):
        img.alpha_composite(Image.open(os.path.join(a, layer)).convert('RGBA'))
    return img


if __name__ == '__main__':
    scene = int(sys.argv[1])
    out = sys.argv[3] if len(sys.argv) > 3 else f'/tmp/preview_{scene:02d}.png'
    compose(scene, sys.argv[2]).convert('RGB').save(out)
    print(out)
