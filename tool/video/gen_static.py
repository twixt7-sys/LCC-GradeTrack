#!/usr/bin/env python3
"""Static demo-video graphics: backgrounds, phone bezel, counters, titles,
title card, end card, thumbnail.

    python3 tool/video/gen_static.py [--names "A, B, C"]

Output: demo-video/assets/ (PNG, 1920x1080 unless noted).
"""
import argparse
import os

from PIL import Image, ImageChops, ImageDraw

import ledger as L

SS = 4  # supersampling for rounded shapes


def rr_mask(box, radius) -> Image.Image:
    """Antialiased rounded-rectangle mask (L) the size of the canvas."""
    big = Image.new('L', (L.W * SS, L.H * SS), 0)
    d = ImageDraw.Draw(big)
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1), radius=radius * SS, fill=255)
    return big.resize((L.W, L.H), Image.LANCZOS)


def backgrounds():
    for t in L.THEMES.values():
        L.save(L.ledger_background(t).convert('RGB'), 'backgrounds', f'bg_{t.name}.png')


def phone():
    sx0, sy0, sx1, sy1 = L.screen_rect()
    inner = rr_mask((sx0, sy0, sx1, sy1), L.SCREEN_RADIUS)
    outer_box = (sx0 - L.BEZEL, sy0 - L.BEZEL, sx1 + L.BEZEL, sy1 + L.BEZEL)
    outer = rr_mask(outer_box, L.SCREEN_RADIUS + L.BEZEL)
    outer_in = rr_mask(
        (outer_box[0] + 2, outer_box[1] + 2, outer_box[2] - 2, outer_box[3] - 2),
        L.SCREEN_RADIUS + L.BEZEL - 2,
    )
    ring = ImageChops.subtract(outer, inner)
    edge = ImageChops.subtract(outer, outer_in)
    for t in L.THEMES.values():
        img = Image.new('RGBA', (L.W, L.H), (0, 0, 0, 0))
        body = Image.new('RGBA', (L.W, L.H), t.bezel + (255,))
        img.paste(body, (0, 0), ring)
        line = Image.new('RGBA', (L.W, L.H), t.bezel_line + (255,))
        img.paste(line, (0, 0), ImageChops.multiply(edge, ring))
        L.save(img, 'phone', f'phone_frame_{t.name}.png')
    # Screen matte: white where the recording shows (for track mattes).
    L.save(inner.convert('RGB'), 'phone', 'phone_screen_matte.png')
    alpha = Image.new('RGBA', (L.W, L.H), (255, 255, 255, 0))
    alpha.putalpha(inner)
    L.save(alpha, 'phone', 'phone_screen_matte_alpha.png')


def counters():
    for t in L.THEMES.values():
        for n, label, _title, _cap in L.SCENES:
            img = L.canvas(transparent=True)
            d = ImageDraw.Draw(img)
            f = L.font('monob', 30)
            x = L.MARGIN_X
            y = 92
            x = L.draw_text(d, (x, y), f'{n:02d}', f, t.blue, spacing=2)
            x = L.draw_text(d, (x, y), ' / ', L.font('mono', 30), t.faint, spacing=2)
            L.draw_text(d, (x, y), label, f, t.text, spacing=5)
            d.rectangle((L.MARGIN_X, y + 16, L.MARGIN_X + 44, y + 19), fill=t.blue)
            L.save(img, 'counters', f'counter_{n:02d}_{t.name}.png')


def wrap(draw, s, f, max_w, spacing=0):
    lines, cur = [], ''
    for word in s.split():
        trial = (cur + ' ' + word).strip()
        if L.text_width(draw, trial, f, spacing) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def titles():
    for t in L.THEMES.values():
        for n, _label, title, caption in L.SCENES:
            img = L.canvas(transparent=True)
            d = ImageDraw.Draw(img)
            size = 80
            f = L.font('title', size)
            while L.text_width(d, title, f, -1) > L.RIGHT_W and size > 40:
                size -= 2
                f = L.font('title', size)
            d.rectangle((L.RIGHT_X, 168, L.RIGHT_X + 64, 172), fill=t.blue)
            L.draw_text(d, (L.RIGHT_X, 262), title, f, t.text, spacing=-1)
            cf = L.font('monom', 30)
            y = 322
            for line in wrap(d, caption, cf, L.RIGHT_W):
                L.draw_text(d, (L.RIGHT_X, y), line, cf, t.muted)
                y += 44
            L.save(img, 'titles', f'title_{n:02d}_{t.name}.png')


def logo_plate(img: Image.Image, t: L.Theme, cx: int, cy: int, size: int):
    """Crest on a paper-colored disc so its dark blue lettering stays legible."""
    logo = Image.open(os.path.join(L.ROOT, 'assets', 'brand', 'lcc_logo.png')).convert('RGBA')
    logo.thumbnail((size, size), Image.LANCZOS)
    r = int(size * 0.56)
    big = Image.new('L', (4 * 2 * r, 4 * 2 * r), 0)
    ImageDraw.Draw(big).ellipse((0, 0, 4 * 2 * r - 1, 4 * 2 * r - 1), fill=255)
    disc = big.resize((2 * r, 2 * r), Image.LANCZOS)
    plate = Image.new('RGBA', (2 * r, 2 * r), L.PAPER.bg + (255,))
    img.paste(plate, (cx - r, cy - r), disc)
    img.alpha_composite(logo, (cx - logo.width // 2, cy - logo.height // 2))


def draw_ruler(d: ImageDraw.ImageDraw, x0, x1, y, t: L.Theme, value=None, scale=1.0,
               label_size=20):
    """Grade ruler: 1.00 to 3.00 in 0.25 steps, dashed gap, 5.00 stop (as in the app)."""
    main_w = (x1 - x0) * 0.86
    steps = [1 + 0.25 * i for i in range(9)]
    d.line([(x0, y), (x0 + main_w, y)], fill=t.hairline if t.name == 'ink' else t.faint, width=max(2, int(2 * scale)))
    # dashed gap to the failing stop
    x = x0 + main_w + 12 * scale
    while x < x1 - 14 * scale:
        d.line([(x, y), (x + 4 * scale, y)], fill=t.hairline if t.name == 'ink' else t.faint, width=max(2, int(2 * scale)))
        x += 12 * scale
    def xv(g):
        return x0 + (g - 1) / 2 * main_w
    if value is not None:
        d.line([(x0, y), (xv(value), y)], fill=t.blue, width=int(7 * scale))
    mf = L.font('monom', label_size)
    for g in steps:
        major = abs(g - round(g)) < 1e-9
        h = (14 if major else 8) * scale
        d.line([(xv(g), y - h), (xv(g), y + h)], fill=t.muted, width=max(2, int(2 * scale)))
        if major:
            L.draw_text(d, (xv(g), y + 44 * scale), f'{g:.2f}', mf, t.muted, anchor='ms')
    d.line([(x1, y - 14 * scale), (x1, y + 14 * scale)], fill=t.red, width=max(2, int(3 * scale)))
    L.draw_text(d, (x1, y + 44 * scale), '5.00', L.font('monob', label_size), t.red, anchor='ms')
    if value is not None:
        mx = xv(value)
        d.polygon([(mx - 11 * scale, y - 40 * scale), (mx + 11 * scale, y - 40 * scale), (mx, y - 20 * scale)], fill=t.text)


def cards(names: str | None):
    for t in L.THEMES.values():
        # Title card (scene 2)
        img = L.ledger_background(t)
        d = ImageDraw.Draw(img)
        logo_plate(img, t, 520, 540, 520)
        d = ImageDraw.Draw(img)
        x = 960
        d.rectangle((x, 380, x + 64, 384), fill=t.blue)
        L.draw_text(d, (x, 484), 'LCC GradeTrack', L.font('title', 100), t.text, spacing=-2)
        L.draw_text(d, (x, 546), 'Legacy College of Compostela · IT 126', L.font('monom', 30), t.muted)
        L.draw_text(d, (x, 640), 'Know your standing', L.font('semi', 46), t.text)
        L.draw_text(d, (x, 696), 'before grades come out.', L.font('semi', 46), t.text)
        L.save(img.convert('RGB'), 'cards', f'titlecard_{t.name}.png')

        # End card (scene 9)
        img = L.ledger_background(t)
        logo_plate(img, t, 520, 500, 480)
        d = ImageDraw.Draw(img)
        d.rectangle((x, 300, x + 64, 304), fill=t.blue)
        L.draw_text(d, (x, 404), 'LCC GradeTrack', L.font('title', 100), t.text, spacing=-2)
        L.draw_text(d, (x, 466), 'Know your standing before grades come out.', L.font('semi', 36), t.muted)
        y = 560
        for line in ['Flutter · Dart · SQLite', 'IT 126 Mobile Development', 'Legacy College of Compostela']:
            L.draw_text(d, (x, y), line, L.font('monom', 32), t.text)
            y += 50
        if names:
            L.draw_text(d, (x, y + 20), names, L.font('monom', 32), t.blue)
            y += 70
        L.draw_text(d, (x, 900), 'github.com/twixt7-sys/LCC-GradeTrack', L.font('mono', 28), t.muted)
        L.save(img.convert('RGB'), 'cards', f'endcard_{t.name}.png')


def thumbnail():
    t = L.INK
    img = Image.new('RGBA', (1280, 720), t.bg + (255,))
    d = ImageDraw.Draw(img)
    for y in range(36, 720, 36):
        d.line([(0, y), (1280, y)], fill=t.hairline, width=1)
    d.rectangle((72, 92, 72 + 56, 96), fill=t.blue)
    L.draw_text(d, (72, 190), 'LCC GradeTrack', L.font('title', 92), t.text, spacing=-2)
    L.draw_text(d, (72, 246), 'Demo · IT 126 Mobile Development', L.font('monom', 28), t.muted)
    L.draw_text(d, (72, 520), '1.73', L.font('monob', 240), t.text, spacing=-8)
    L.draw_text(d, (700, 500), 'GWA', L.font('monob', 44), t.muted)
    L.draw_text(d, (700, 556), '24.25 ÷ 14 units', L.font('monom', 34), t.muted)
    draw_ruler(d, 72, 1208, 640, t, value=1.73, scale=1.0, label_size=20)
    L.save(img.convert('RGB'), 'cards', 'thumbnail_1280x720.png')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--names', default=None, help='presenter names for the end card')
    args = ap.parse_args()
    backgrounds()
    phone()
    counters()
    titles()
    cards(args.names)
    thumbnail()
    print('static assets ->', L.OUT)


if __name__ == '__main__':
    main()
