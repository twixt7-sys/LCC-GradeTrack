#!/usr/bin/env python3
"""Callout overlays: a hairline box around a UI element on the phone screen, a
leader line, and a mono label chip in the right column.

    python3 tool/video/gen_callouts.py                       # all presets
    python3 tool/video/gen_callouts.py --box 0.04,0.37,0.92,0.27 \\
        --label "Points = average × weight" --color blue --theme paper --out my.png

Boxes are fractions of the full recording frame (x, y, w, h in 0..1), measured
from the app layout by test_screenshots/callout_boxes_test.dart into
callout_boxes.json (a 390x844 layout). Real phones lay out slightly differently:
open the first frame of your recording, read the box off it in fractions, and
pass it with --box (and --aspect = frame height / width, e.g. 2.222 for
1080x2400). The editor rule is the same: scale the recording to 432 px wide,
then crop evenly top and bottom to 912 px.
"""
import argparse
import json
import os

from PIL import Image, ImageDraw

import ledger as L

# id -> (scene, label, color). Colors: blue (emphasis), amber (upcoming/warn),
# green (passed/ok), red (error only).
PRESETS = {
    'c3_scale': (3, '88%+ → 1.75\n85%+ → 2.00', 'blue'),
    'c3_weights_short': (3, '80% — 20% left\nSave is blocked', 'amber'),
    'c3_weights_ok': (3, '100% — ready to save', 'green'),
    'c4_error': (4, 'Score cannot exceed\ntotal items.', 'red'),
    'c4_percent': (4, '18 ÷ 20 = 90.00%', 'blue'),
    'c5_table': (5, 'Points = average × weight', 'blue'),
    'c5_total': (5, '17.00 + 14.10 + 22.50 + 33.60\n= 87.20', 'blue'),
    'c5_formula': (5, 'grade = Σ(average × weight)', 'blue'),
    'c5_scale_cell': (5, '87.20% → 2.00', 'blue'),
    'c5_gwa': (5, 'Σ(units × grade) ÷ Σ units\n= 24.25 ÷ 14 = 1.73', 'blue'),
    'c5_ruler': (5, '1.73 on the 1.00 → 5.00 scale', 'blue'),
    'c6_target': (6, 'Score at least 87.98%\non remaining work', 'blue'),
    'c6_midterm': (6, 'Midterm · 40% of the grade', 'amber'),
    'c7_chart': (7, '2.10 → 1.92 → 1.73\nLower is better', 'blue'),
    'c7_subjects': (7, 'The tick marks passing (75%)', 'green'),
    'c8_pin': (8, 'PIN or fingerprint', 'blue'),
    'c8_backup': (8, 'Backup file (.json)', 'blue'),
    'c8_pdf': (8, 'Grade report (PDF)', 'blue'),
}


def render_callout(box, label: str, color: str, theme: L.Theme, aspect: float = 844 / 390) -> Image.Image:
    col = {'blue': theme.blue, 'amber': theme.amber, 'green': theme.green, 'red': theme.red}[color]
    img = L.canvas(transparent=True)
    d = ImageDraw.Draw(img, 'RGBA')
    fx, fy, fw, fh = box
    x0, y0 = L.source_point(fx, fy, aspect)
    x1, y1 = L.source_point(fx + fw, fy + fh, aspect)
    pad = 7
    x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    # keep the box inside the phone screen
    sx0, sy0, sx1, sy1 = L.screen_rect()
    x0, y0, x1, y1 = max(x0, sx0 + 2), max(y0, sy0 + 2), min(x1, sx1 - 2), min(y1, sy1 - 2)
    d.rounded_rectangle((x0, y0, x1, y1), radius=10, fill=col + (26,), outline=col, width=3)

    # label chip in the right column
    lines = label.split('\n')
    f = L.font('monom', 28)
    tw = max(L.text_width(d, s, f) for s in lines)
    ch = 28 + 40 * len(lines)
    cw = tw + 52
    ymid = (y0 + y1) / 2
    # keep chips between the title block (above y 480) and the caption area (below y 880)
    cy = min(max(ymid, 480 + ch / 2), 880 - ch / 2)
    cx0, cy0 = L.RIGHT_X, cy - ch / 2

    # leader: box right edge -> out past the bezel -> chip
    x_out = L.SCREEN_X + L.SCREEN_W + L.BEZEL + 36
    path = [(x1, ymid), (x_out, ymid), (x_out, cy), (cx0, cy)]
    d.line(path, fill=col, width=2, joint='curve')
    d.ellipse((x1 - 5, ymid - 5, x1 + 5, ymid + 5), fill=col)

    d.rounded_rectangle((cx0, cy0, cx0 + cw, cy0 + ch), radius=10, fill=theme.surface + (255,),
                        outline=col, width=2)
    d.rectangle((cx0 + 14, cy0 + 16, cx0 + 18, cy0 + ch - 16), fill=col)
    y = cy0 + 20 + 28
    for s in lines:
        L.draw_text(d, (cx0 + 34, y), s, f, theme.text)
        y += 40
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--box', help='x,y,w,h as fractions of the phone screen')
    ap.add_argument('--label')
    ap.add_argument('--color', default='blue', choices=['blue', 'amber', 'green', 'red'])
    ap.add_argument('--theme', default='ink', choices=list(L.THEMES))
    ap.add_argument('--aspect', type=float, default=844 / 390,
                    help='source frame height / width (phone 1080x2400 = 2.222)')
    ap.add_argument('--out', default='callout.png')
    args = ap.parse_args()
    if args.box:
        box = [float(v) for v in args.box.split(',')]
        render_callout(box, (args.label or '').replace('\\n', '\n'), args.color,
                       L.THEMES[args.theme], args.aspect).save(args.out)
        print(args.out)
        return
    boxes = json.load(open(os.path.join(os.path.dirname(__file__), 'callout_boxes.json')))['boxes']
    for cid, (scene, label, color) in PRESETS.items():
        for theme in L.THEMES.values():
            img = render_callout(boxes[cid], label, color, theme)
            L.save(img, 'callouts', f'{cid}_{theme.name}.png')
    print('callouts ->', os.path.join(L.OUT, 'callouts'))


if __name__ == '__main__':
    main()
