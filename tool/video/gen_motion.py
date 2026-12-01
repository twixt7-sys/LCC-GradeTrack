#!/usr/bin/env python3
"""Animated demo-video graphics and sound.

    python3 tool/video/gen_motion.py            # everything
    python3 tool/video/gen_motion.py sweep sfx  # only some parts

Parts: sweep, sfx, countup, tape. Needs ffmpeg on PATH.
Output: demo-video/assets/video/ (PNG sequences, WebM with alpha, scene 1 MP4;
ProRes 4444 .mov goes to video/prores/, which is git-ignored because of size),
demo-video/assets/sfx/.
"""
import math
import os
import shutil
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

import ledger as L

SWEEP_FRAMES = 30          # 15 frames cover, 15 frames reveal; cut at frame 15
LEG = 15
RATE = 48000


# ------------------------------------------------------------------ sweep ---

def sweep_frame(theme: L.Theme, f: int) -> Image.Image:
    """Curtain wipe. Frames 0-14: a page-colored panel covers the screen from the
    left, edge = ruler line. Frames 15-29: the panel leaves to the right.
    Cut the scene on frame 15 (fully covered)."""
    img = Image.new('RGBA', (L.W, L.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if f < LEG:
        p = L.ease_out_cubic((f + 1) / LEG)
        x0, x1, edge, side = 0, round(L.W * p), round(L.W * p), -1
    else:
        p = L.ease_out_cubic((f - LEG + 1) / LEG)
        x0, x1, edge, side = round(L.W * p), L.W, round(L.W * p), 1
    if x1 - x0 <= 0:
        return img
    d.rectangle((x0, 0, x1, L.H), fill=theme.bg + (255,))
    for y in range(L.RULE_STEP, L.H, L.RULE_STEP):
        d.line([(x0, y), (x1, y)], fill=theme.hairline, width=1)
    if f < LEG - 1 or (LEG <= f < 2 * LEG - 1):
        # edge line and ticks (ticks point into the panel)
        d.line([(edge, 0), (edge, L.H)], fill=theme.text, width=4)
        for i, y in enumerate(range(L.RULE_STEP, L.H, L.RULE_STEP), start=1):
            ln = 48 if i % 5 == 0 else 22
            d.line([(edge, y), (edge + side * ln, y)], fill=theme.text, width=3)
        v = 1 + 4 * edge / L.W
        label = f'{v:.2f}'
        fnt = L.font('monob', 30)
        tx = edge - 22 if side < 0 else edge + 22
        L.draw_text(d, (tx, 96), label, fnt, theme.text, anchor='rs' if side < 0 else 'ls')
    return img


def tick_times(leg_start_s: float = 0.0):
    """Times (s) when the ruler reading crosses 1.5, 2.0, ... 5.0 on one leg."""
    out = []
    for v in np.arange(1.5, 5.01, 0.5):
        p = (v - 1) / 4
        tau = 1 - (1 - p) ** (1 / 3)               # invert ease-out cubic
        out.append((leg_start_s + tau * LEG / L.FPS, float(v)))
    return out


def sweep():
    base = os.path.join(L.OUT, 'video')
    for theme in L.THEMES.values():
        seq = os.path.join(base, f'sweep_{theme.name}')
        shutil.rmtree(seq, ignore_errors=True)
        os.makedirs(seq)
        for f in range(SWEEP_FRAMES):
            sweep_frame(theme, f).save(os.path.join(seq, f'sweep_{f:03d}.png'), optimize=True)
        enc_alpha(seq, 'sweep_%03d.png', base, f'sweep_{theme.name}', L.FPS)
    print('sweep done')


def enc_alpha(seq_dir, pattern, out_dir, name, fps):
    """Alpha video: VP9 WebM (small, committed) and ProRes 4444 (Resolve)."""
    src = os.path.join(seq_dir, pattern)
    run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', src,
         '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '0', '-crf', '24',
         '-auto-alt-ref', '0', os.path.join(out_dir, f'{name}.webm')])
    pro = os.path.join(out_dir, 'prores')
    os.makedirs(pro, exist_ok=True)
    run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', src,
         '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le',
         os.path.join(pro, f'{name}.mov')])


def run(cmd):
    subprocess.run(cmd, check=True)


# -------------------------------------------------------------------- sfx ---

def tone(freq: float, dur: float, gain: float, decay: float = 0.006) -> np.ndarray:
    n = int(RATE * dur)
    t = np.arange(n) / RATE
    env = np.exp(-t / decay)
    env[: int(RATE * 0.0007)] *= np.linspace(0, 1, int(RATE * 0.0007))   # no click
    s = np.sin(2 * math.pi * freq * t) + 0.35 * np.sin(2 * math.pi * freq * 2 * t)
    return gain * env * s / 1.35


def write_wav(path: str, mono: np.ndarray):
    mono = np.clip(mono, -1, 1)
    pcm = (mono * 32767).astype('<i2')
    stereo = np.repeat(pcm[:, None], 2, axis=1)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(stereo.tobytes())


def place(buf: np.ndarray, at_s: float, snd: np.ndarray):
    i = int(at_s * RATE)
    buf[i:i + len(snd)] += snd[: len(buf) - i]


def sfx():
    out = os.path.join(L.OUT, 'sfx')
    write_wav(os.path.join(out, 'tick_hard.wav'), tone(1500, 0.06, 0.30))
    write_wav(os.path.join(out, 'tick_soft.wav'), tone(2100, 0.05, 0.18, 0.004))
    # Ruler sweep: one tick per 0.5 on the reading, pitch rises with the reading;
    # the reveal leg repeats it quieter.
    buf = np.zeros(int(RATE * (SWEEP_FRAMES / L.FPS + 0.2)))
    for leg, gain in ((0.0, 0.30), (LEG / L.FPS, 0.16)):
        for t, v in tick_times(leg):
            place(buf, t, tone(900 + 260 * (v - 1), 0.05, gain))
    write_wav(os.path.join(out, 'sweep_ticks.wav'), buf)
    print('sfx done')


# ---------------------------------------------------------------- countup ---

COUNT_FRAMES = 36
HOLD_FRAMES = 24
CU_W, CU_H = 960, 300


def countup_frame(theme: L.Theme, target: float, suffix: str, f: int, decimals: int = 2):
    img = Image.new('RGBA', (CU_W, CU_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    p = L.ease_out_cubic(min(1.0, f / (COUNT_FRAMES - 1)))
    v = target * p
    done = f >= COUNT_FRAMES - 1
    s = f'{v:.{decimals}f}' if not done else f'{target:.{decimals}f}'
    fnt = L.font('monob', 210)
    x = 8
    L.draw_text(d, (x, 215), s, fnt, theme.text if done else theme.muted, spacing=-9)
    w = L.text_width(d, s, fnt, -9)
    if suffix:
        L.draw_text(d, (x + w + 6, 215), suffix, L.font('monob', 120), theme.text if done else theme.muted)
    if done:
        d.rectangle((x + 4, 252, x + 4 + 140, 258), fill=theme.blue)
    return img


COUNTUPS = [('8720', 87.20, '%'), ('200', 2.00, ''), ('173', 1.73, ''), ('8798', 87.98, '%')]


def countup():
    base = os.path.join(L.OUT, 'video')
    for theme in L.THEMES.values():
        for name, val, suf in COUNTUPS:
            out = f'countup_{name}_{theme.name}'
            seq = os.path.join(base, out)
            shutil.rmtree(seq, ignore_errors=True)
            os.makedirs(seq)
            for f in range(COUNT_FRAMES + HOLD_FRAMES):
                countup_frame(theme, val, suf, f).save(os.path.join(seq, f'f_{f:03d}.png'), optimize=True)
            enc_alpha(seq, 'f_%03d.png', base, out, L.FPS)
    # Ticks for the counting: 12 soft ticks following the same easing.
    buf = np.zeros(int(RATE * 1.4))
    for k in range(1, 13):
        tau = 1 - (1 - k / 12) ** (1 / 3)
        place(buf, tau * (COUNT_FRAMES - 1) / L.FPS, tone(1700 + 40 * k, 0.04, 0.14, 0.004))
    write_wav(os.path.join(L.OUT, 'sfx', 'countup_ticks.wav'), buf)
    print('countup done')


# ------------------------------------------------------------------- tape ---

TAPE_SECONDS = 20
ROWS = [  # (label, text, y_rule_index, appear_s)
    ('Quizzes', '85.0 × 20%', 4, 2.0),
    ('Assignments', '94.0 × 15%', 6, 3.2),
    ('Activities', '90.0 × 25%', 8, 4.4),
    ('Exams', '84.0 × 40%', 10, 5.6),
    ('Midterm', '?? × 40%', 12, 7.4),
]
TYPE_CPS = 22.0   # characters per second for the typing effect


def typed(s: str, t: float, start: float) -> str:
    n = int(max(0.0, t - start) * TYPE_CPS)
    return s[:n]


def tape_frame(theme: L.Theme, bg: Image.Image, t: float) -> Image.Image:
    img = bg.copy()
    d = ImageDraw.Draw(img)
    lab = L.font('semi', 46)
    num = L.font('monom', 46)
    cx = 520
    num_x = 1400
    ry = lambda i: i * L.RULE_STEP - 12                  # baseline just above a rule

    if t > 0.6:
        L.draw_text(d, (cx, ry(2)), typed('WEEK BEFORE MIDTERMS', t, 0.6),
                    L.font('monob', 28), theme.muted, spacing=4)
    for label, text, idx, at in ROWS:
        if t < at:
            continue
        col = theme.blue if label == 'Midterm' else theme.text
        L.draw_text(d, (cx, ry(idx)), typed(label, t, at), lab, col)
        L.draw_text(d, (num_x, ry(idx)), typed(text, t, at + 0.25), num, col, anchor='rs')
    # total line
    if t > 9.0:
        y = ry(14)
        d.line([(cx, y - 56), (num_x, y - 56)], fill=theme.text, width=3)
        L.draw_text(d, (cx, y), 'Σ', L.font('monob', 52), theme.muted)
        # hand calculation attempts, each struck out; the last stays "?"
        attempts = [(9.6, '= 86.9', 11.4), (11.6, '= 87.4', 13.2)]
        shown = False
        for start, s, strike in attempts:
            if start <= t < strike + 0.35:
                x_end = L.draw_text(d, (num_x, y), typed(s, t, start), num, theme.text, anchor='rs')
                if t > strike:
                    w = L.text_width(d, s, num)
                    k = min(1.0, (t - strike) / 0.3)
                    d.line([(num_x - w, y - 16), (num_x - w + w * k, y - 16)], fill=theme.red, width=4)
                shown = True
        if not shown and t >= 13.5:
            blink = int(t * 2) % 2 == 0
            L.draw_text(d, (num_x, y), '= ?' + ('_' if blink else ''), num, theme.text, anchor='rs')
    if t > 14.2:
        big = L.font('title', 76)
        L.draw_text(d, (cx, ry(16) + 4), typed('Grade right now?', t, 14.2), big, theme.text, spacing=-1)
    if t > 16.2:
        L.draw_text(d, (cx, ry(18)), typed('Needed on the midterm?', t, 16.2),
                    L.font('monob', 40), theme.blue)
    return img


def tape():
    theme = L.PAPER
    bg = L.ledger_background(theme)
    out = os.path.join(L.OUT, 'video', 'scene01_tape.mp4')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    p = subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
         '-s', f'{L.W}x{L.H}', '-r', str(L.FPS), '-i', '-', '-c:v', 'libx264',
         '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'medium', '-movflags', '+faststart', out],
        stdin=subprocess.PIPE)
    for i in range(TAPE_SECONDS * L.FPS):
        p.stdin.write(tape_frame(theme, bg, i / L.FPS).convert('RGB').tobytes())
    p.stdin.close()
    p.wait()
    # a single still of the final state for review
    tape_frame(theme, bg, 19.0).convert('RGB').save(os.path.join(L.OUT, 'video', 'scene01_tape_last_frame.png'))
    print('tape done')


PARTS = {'sweep': sweep, 'sfx': sfx, 'countup': countup, 'tape': tape}

if __name__ == '__main__':
    todo = sys.argv[1:] or list(PARTS)
    for name in todo:
        PARTS[name]()
