#!/usr/bin/env python3
"""Assemble the draft demo video from test-rendered app frames and the graphics.

    DEMO_FRAMES=/path/to/frames python3 tool/video/build_demo.py [--out demo.mp4]
        [--voice build/voice] [--only 3,5] [--srt captions.srt]

Frames and manifests come from test_screenshots/render_demo_footage_test.dart.
Without --voice the narration from docs/demo-video-plan.md is burned in as
captions timed by sentence length. With --voice (a folder from gen_voice.py) the
voice is mixed in at -16 LUFS and the captions follow it. Needs Pillow, numpy
and ffmpeg.
"""
import argparse
import json
import multiprocessing as mp
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

import ledger as L

FRAMES = os.environ.get('DEMO_FRAMES', os.path.join(L.ROOT, 'build', 'demo_frames'))
A = L.OUT
ASPECT = 844 / 390
SWEEP_LEG = 15

# n, theme, seconds, kind, frame source folder
SCENES = [
    (1, 'paper', 20, 'tape', None),
    (2, 'ink', 14, 'title_phone', 's02'),
    (3, 'ink', 40, 'phone', 's03'),
    (4, 'ink', 38, 'phone', 's04'),
    (5, 'paper', 40, 'phone', 's05'),
    (6, 'paper', 40, 'phone', 's06'),
    (7, 'ink', 20, 'phone', 's07'),
    (8, 'ink', 32, 'phone', 's08'),
    (9, 'ink', 14, 'endcard', None),
]
# transitions into scene N use the sweep in that scene's theme
SWEEP_INTO = {2: 'ink', 5: 'paper', 7: 'ink', 9: 'ink'}

CAPTIONS = {
    1: ["It's the week before midterms.", 'You know your quiz scores.',
        'You know what each exam is worth.',
        "Most of us work it out on a calculator, and hope it's right.",
        "But what's your grade right now?",
        'And what do you need on the next exam?'],
    2: ['This is LCC GradeTrack, a grade tracker for Legacy College of Compostela students.',
        'Record your scores, and it works out your weighted grades and your GWA.',
        'Everything stays on your phone.'],
    3: ['Setup takes a minute.',
        'Enter your name, pick the semester, and review the grade scale: 88 and up is 1.75, 85 is 2.00.',
        'You can change it in Settings.', 'A PIN is optional.',
        'Now add a subject: IT 126, Mobile Development, three units.',
        "The weights must total 100%, or the app won't save.",
        'Quizzes 20, assignments 15, activities 25, exams 40.'],
    4: ['Now record a score.', 'Quiz 3, 18 out of 20.',
        'If you type a score higher than the total, the app stops you and says why.',
        'The percent is computed as you type: 90.',
        'Save it, and it lands on the timeline, grouped by date.',
        "Open the subject to see every score by component, with each component's average."],
    5: ['Open the breakdown.',
        "Quizzes average 85% and count for 20%, so that's 17 points.",
        'Add all four components: 87.2%.', "On the scale, that's 2.00.",
        'Back on Home, your GWA multiplies each grade by its units and divides by the total units.',
        '24.25 over 14 is 1.73.', 'The marker on the ruler shows where you stand.'],
    6: ['Now the useful part.', 'The midterm is coming up, worth 40% of this subject.',
        'Add it to the Planner before it happens.', 'Pick a target, say 1.75.',
        'The app works backwards: score at least 87.98% on the remaining work.',
        'Want to experiment? The calculator lets you change any grade and watch the GWA move.',
        'Nothing is saved.'],
    7: ['Progress shows your GWA by term: 2.10, 1.92, now 1.73.',
        'Lower is better, and the chart says so.',
        'Below that, every subject against the passing line.'],
    8: ['GradeTrack works without internet.',
        "There's no account, no tracking, and the app has no network permission.",
        'Lock it with a PIN or fingerprint.',
        'Export a backup file, a PDF grade report, or a spreadsheet.',
        'If you change phones, restore from the backup.'],
    9: ['LCC GradeTrack.', 'Built with Flutter and SQLite for IT 126, Mobile Development.',
        'Know your standing before grades come out.'],
}

_cache = {}


def asset(*parts) -> Image.Image:
    key = os.path.join(*parts)
    if key not in _cache:
        _cache[key] = Image.open(os.path.join(A, *parts)).convert('RGBA')
    return _cache[key]


def paste(base: Image.Image, layer: Image.Image, pos=(0, 0), alpha: float = 1.0):
    """Source-over onto an opaque RGB base; layer is RGBA (straight alpha)."""
    mask = layer.getchannel('A')
    if alpha < 1.0:
        mask = mask.point(lambda v: int(v * alpha))
    base.paste(layer.convert('RGB'), pos, mask)


# Start time (s) of each caption sentence, tuned to the rendered footage. Print
# the event timeline with `python3 tool/video/build_demo.py --timeline` and edit
# these when the footage changes. Scenes without an entry are spread evenly.
CAPTION_STARTS = {
    1: [0.6, 2.0, 4.6, 9.4, 14.2, 16.4],
    2: [0.8, 6.0, 10.0],
    3: [0.5, 2.0, 11.4, 12.4, 18.7, 22.8, 29.6],
    4: [1.5, 4.7, 9.2, 13.7, 19.4, 27.5],
    5: [2.2, 9.5, 12.8, 20.0, 25.4, 30.1, 34.0],
    6: [0.8, 2.4, 6.2, 12.0, 16.5, 26.4, 35.0],
    7: [2.2, 7.0, 10.6],
    8: [2.6, 5.4, 11.0, 20.0, 24.8],
    9: [0.8, 3.0, 7.0],
}


def caption_windows(n: int, seconds: float, lead=0.8, tail=1.2):
    sents = CAPTIONS[n]
    if n in CAPTION_STARTS:
        starts = CAPTION_STARTS[n]
        assert len(starts) == len(sents), f'scene {n}: {len(starts)} starts for {len(sents)} sentences'
        ends = starts[1:] + [seconds - 0.6]
        return [(a, b - 0.15, t) for a, b, t in zip(starts, ends, sents)]
    weights = [max(len(s), 24) for s in sents]
    span = seconds - lead - tail
    out, t = [], lead
    for s, w in zip(sents, weights):
        d = span * w / sum(weights)
        out.append((t, t + d - 0.12, s))
        t += d
    return out


def voice_windows(rows, seconds):
    """Caption windows that follow the recorded or synthesized voice."""
    out = []
    for k, r in enumerate(rows):
        end = r['end'] + 0.3
        if k + 1 < len(rows):
            end = min(end, rows[k + 1]['start'] - 0.05)
        out.append((max(0.0, r['start'] - 0.05), min(end, seconds - 0.2), r['caption']))
    return out


def wrap(draw, text, f, width):
    lines, cur = [], ''
    for w in text.split():
        trial = (cur + ' ' + w).strip()
        if draw.textlength(trial, font=f) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    return lines + [cur] if cur else lines


def caption_layer(text: str, theme: L.Theme, centered: bool) -> Image.Image:
    img = Image.new('RGBA', (L.W, L.H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    size = 34
    while True:
        f = L.font('ui', size)
        width = 1500 if centered else L.RIGHT_W - 28
        lines = wrap(d, text, f, width)
        if len(lines) <= (2 if centered else 3) or size <= 26:
            break
        size -= 2
    lh = int(size * 1.32)
    if centered:
        y = 1052 - (len(lines) - 1) * lh
        for ln in lines:
            w = d.textlength(ln, font=f)
            pad = 18
            d.rounded_rectangle((L.W / 2 - w / 2 - pad, y - size - 6, L.W / 2 + w / 2 + pad, y + 12),
                                radius=8, fill=theme.bg + (225,))
            d.text((L.W / 2, y), ln, font=f, fill=theme.text, anchor='ms')
            y += lh
    else:
        y0 = 940
        d.rectangle((L.RIGHT_X, y0 - size + 2, L.RIGHT_X + 4, y0 + (len(lines) - 1) * lh + 10), fill=theme.blue)
        y = y0
        for ln in lines:
            d.text((L.RIGHT_X + 22, y), ln, font=f, fill=theme.text, anchor='ls')
            y += lh
    return img


class Scene:
    def __init__(self, n, theme, seconds, kind, src, voice_rows=None):
        self.n, self.theme_name, self.seconds, self.kind, self.src = n, theme, seconds, kind, src
        self.t = L.THEMES[theme]
        self.frames = round(seconds * L.FPS)
        self.manifest = None
        if src:
            with open(os.path.join(FRAMES, src, 'manifest.json')) as fh:
                self.manifest = json.load(fh)
        self.captions = voice_windows(voice_rows, seconds) if voice_rows else caption_windows(n, seconds)
        self.caption_cache = {}
        self.static_phone = None

    # -- layers -------------------------------------------------------
    def base(self) -> Image.Image:
        if self.static_phone is None:
            img = asset('backgrounds', f'bg_{self.theme_name}.png').convert('RGB')
            paste(img, asset('counters', f'counter_{self.n:02d}_{self.theme_name}.png'))
            if self.kind in ('phone', 'title_phone'):
                paste(img, asset('titles', f'title_{self.n:02d}_{self.theme_name}.png'))
            self.static_phone = img
        return self.static_phone.copy()

    def screen(self, i: int) -> Image.Image:
        path = os.path.join(FRAMES, self.src, f'f_{min(i, self.manifest["frames"] - 1):05d}.png')
        im = Image.open(path).convert('RGB')
        h = round(im.height * L.SCREEN_W / im.width)
        im = im.resize((L.SCREEN_W, h), Image.LANCZOS)
        top = (h - L.SCREEN_H) // 2
        return im.crop((0, top, L.SCREEN_W, top + L.SCREEN_H))

    def phone(self, img: Image.Image, i: int, dy: int = 0, alpha: float = 1.0):
        screen = self.screen(i)
        layer = Image.new('RGBA', (L.W, L.H), (0, 0, 0, 0))
        layer.paste(screen, (L.SCREEN_X, L.SCREEN_Y))
        layer.alpha_composite(asset('phone', f'phone_frame_{self.theme_name}.png'))
        if dy:
            shifted = Image.new('RGBA', (L.W, L.H), (0, 0, 0, 0))
            shifted.paste(layer, (0, dy))
            layer = shifted
        paste(img, layer, alpha=alpha)

    def taps(self, img: Image.Image, i: int):
        for tp in self.manifest['taps']:
            age = i - tp['frame']
            if 0 <= age <= 12:
                x = L.SCREEN_X + tp['x'] * L.SCREEN_W / 390
                full_h = L.SCREEN_W * ASPECT
                y = L.SCREEN_Y + tp['y'] * L.SCREEN_W / 390 - (full_h - L.SCREEN_H) / 2
                p = age / 12
                r = 10 + 26 * L.ease_out_cubic(p)
                a = int(220 * (1 - p))
                patch = Image.new('RGBA', (100, 100), (0, 0, 0, 0))
                d = ImageDraw.Draw(patch)
                col = (255, 255, 255) if self.theme_name == 'ink' else (20, 23, 28)
                d.ellipse((50 - r, 50 - r, 50 + r, 50 + r), outline=col + (a,), width=3)
                if age < 6:
                    d.ellipse((50 - 7, 50 - 7, 50 + 7, 50 + 7), fill=col + (int(a * 0.5),))
                img.paste(patch.convert('RGB'), (int(x - 50), int(y - 50)), patch.getchannel('A'))

    def overlays(self, img: Image.Image, i: int):
        for ov in self.manifest['overlays']:
            if not (ov['start'] <= i < ov['end']):
                continue
            k = i - ov['start']
            left = ov['end'] - i
            fade = min(1.0, (k + 1) / 6, left / 6)
            if ov['id'].startswith('countup'):
                name = ov['id'].replace('countup_', '')
                clip = asset('video', f'countup_{name}_{self.theme_name}', f'f_{min(k, 59):03d}.png')
                paste(img, clip, (L.RIGHT_X, 450), fade)
            else:
                paste(img, asset('callouts', f'{ov["id"]}_{self.theme_name}.png'), alpha=fade)

    def caption(self, img: Image.Image, i: int, centered: bool):
        t = i / L.FPS
        for k, (a, b, text) in enumerate(self.captions):
            if a <= t < b:
                key = (k, centered)
                if key not in self.caption_cache:
                    self.caption_cache[key] = caption_layer(text, self.t, centered)
                fade = min(1.0, (t - a) / 0.2, (b - t) / 0.2)
                paste(img, self.caption_cache[key], alpha=max(0.0, fade))
                return

    def sweep(self, img: Image.Image, i: int):
        out_k = i - (self.frames - SWEEP_LEG)
        into = SWEEP_INTO.get(self.n)
        nxt = SWEEP_INTO.get(self.n + 1)
        if nxt and out_k >= 0:
            paste(img, asset('video', f'sweep_{nxt}', f'sweep_{out_k:03d}.png'))
        elif into and i < SWEEP_LEG:
            paste(img, asset('video', f'sweep_{into}', f'sweep_{SWEEP_LEG + i:03d}.png'))

    # -- one frame ----------------------------------------------------
    def render(self, i: int, tape=None) -> Image.Image:
        if self.kind == 'tape':
            img = Image.frombytes('RGB', (L.W, L.H), tape).copy()
            paste(img, asset('counters', f'counter_{self.n:02d}_{self.theme_name}.png'))
            self.caption(img, i, True)
        elif self.kind == 'endcard':
            img = asset('cards', f'endcard_{self.theme_name}.png').convert('RGB')
            self.caption(img, i, True)
        else:
            t = i / L.FPS
            enter = (5.0, 5.6) if self.kind == 'title_phone' else None
            if enter and t < enter[0]:
                img = asset('cards', f'titlecard_{self.theme_name}.png').convert('RGB')
                self.caption(img, i, True)
            else:
                img = self.base()
                p = 1.0
                if enter and t < enter[1]:
                    p = L.ease_out_cubic((t - enter[0]) / (enter[1] - enter[0]))
                self.phone(img, i, dy=round((1 - p) * 70), alpha=p)
                self.taps(img, i)
                self.overlays(img, i)
                if enter and t < enter[1]:
                    card = asset('cards', f'titlecard_{self.theme_name}.png').convert('RGB')
                    img = Image.blend(card, img, p)
                self.caption(img, i, False)
        self.sweep(img, i)
        return img


def encode(scene_args, out_path, voice_rows=None):
    sc = Scene(*scene_args, voice_rows)
    enc = subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
         '-s', f'{L.W}x{L.H}', '-r', str(L.FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
         '-crf', '17', '-preset', 'medium', '-g', '30', out_path],
        stdin=subprocess.PIPE)
    dec = None
    if sc.kind == 'tape':
        dec = subprocess.Popen(
            ['ffmpeg', '-loglevel', 'error', '-i', os.path.join(A, 'video', 'scene01_tape.mp4'),
             '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    for i in range(sc.frames):
        tape = dec.stdout.read(L.W * L.H * 3) if dec else None
        enc.stdin.write(sc.render(i, tape).tobytes())
    enc.stdin.close()
    enc.wait()
    if dec:
        dec.stdout.close()
        dec.wait()
    return scene_args[0]


# ---------------------------------------------------------------- sound ----

def read_wav(name):
    with wave.open(os.path.join(A, 'sfx', name), 'rb') as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768
    return data.reshape(-1, 2)


def read_pcm(path):
    with wave.open(path, 'rb') as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2, path
        return w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768


def voice_track(scenes, voice, tmp):
    """Place every sentence on one timeline, clean it, level it to -16 LUFS, 48 kHz stereo."""
    vrate = 24000
    total = sum(s[2] for s in scenes) + 1.0
    buf = np.zeros(int(total * vrate), dtype=np.float32)
    start = 0.0
    for n, _theme, secs, _kind, _src in scenes:
        sc = voice['scenes'].get(str(n))
        if sc:
            for row in sc['sentences']:
                rate, clip = read_pcm(os.path.join(voice['dir'], row['file']))
                assert rate == vrate, 'unexpected voice sample rate'
                i = int((start + row['start']) * vrate)
                buf[i:i + len(clip)] += clip[: len(buf) - i]
        start += secs
    raw = os.path.join(tmp, 'voice_raw.wav')
    with wave.open(raw, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(vrate)
        w.writeframes((np.clip(buf, -1, 1) * 32767).astype('<i2').tobytes())
    out = os.path.join(tmp, 'voice_48k.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw, '-af',
                    'highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000', '-ac', '2', out], check=True)
    with wave.open(out, 'rb') as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768
    return data.reshape(-1, 2)


def mix_audio(scenes, path, voice=None, tmp=None):
    rate = 48000
    total = sum(s[2] for s in scenes) + 1.0
    buf = np.zeros((int(total * rate), 2), dtype=np.float32)

    def place(t, name, gain):
        snd = read_wav(name) * gain
        i = int(t * rate)
        buf[i:i + len(snd)] += snd[: len(buf) - i]

    start = 0.0
    for n, theme, secs, kind, src in scenes:
        if src:
            with open(os.path.join(FRAMES, src, 'manifest.json')) as fh:
                m = json.load(fh)
            for tp in m['taps']:
                place(start + tp['frame'] / L.FPS, 'tick_soft.wav', 0.55)
            for ov in m['overlays']:
                if ov['id'].startswith('countup'):
                    place(start + ov['start'] / L.FPS, 'countup_ticks.wav', 0.9)
        if n in SWEEP_INTO:
            place(start - SWEEP_LEG / L.FPS, 'sweep_ticks.wav', 0.9)
        start += secs
    if voice:
        # Ticks sit well under the voice.
        buf *= 0.4
        vo = voice_track(scenes, voice, tmp)
        n = min(len(buf), len(vo))
        buf[:n] += vo[:n]
    buf = np.clip(buf, -1, 1)
    pcm = (buf * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())


def srt_time(t: float) -> str:
    ms = round(t * 1000)
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def write_srt(path: str, voice=None):
    """Captions as SRT, using the same timings as the burned-in captions."""
    start, n, lines = 0.0, 0, []
    for num, _theme, secs, _kind, _src in SCENES:
        rows = voice['scenes'].get(str(num), {}).get('sentences') if voice else None
        for a, b, text in (voice_windows(rows, secs) if rows else caption_windows(num, secs)):
            n += 1
            lines += [str(n), f'{srt_time(start + a)} --> {srt_time(start + b)}', text, '']
        start += secs
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(L.ROOT, 'build', 'lcc-gradetrack-demo-draft.mp4'))
    ap.add_argument('--only', help='comma list of scene numbers (renders clips only, no mux)')
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--timeline', action='store_true', help='print taps and overlays per scene and exit')
    ap.add_argument('--srt', help='write the captions as an SRT file and exit')
    ap.add_argument('--voice', help='folder from gen_voice.py (voice.json and the sentence WAVs)')
    args = ap.parse_args()
    voice = None
    if args.voice:
        with open(os.path.join(args.voice, 'voice.json'), encoding='utf-8') as fh:
            voice = json.load(fh)
        voice['dir'] = args.voice
    if args.srt:
        write_srt(args.srt, voice)
        print('captions ->', args.srt)
        return
    if args.timeline:
        for n, _t, secs, _k, src in SCENES:
            if not src:
                continue
            with open(os.path.join(FRAMES, src, 'manifest.json')) as fh:
                m = json.load(fh)
            ev = [(tp['frame'] / L.FPS, 'tap') for tp in m['taps']]
            ev += [(o['start'] / L.FPS, f"{o['id']} ({(o['end'] - o['start']) / L.FPS:.1f}s)") for o in m['overlays']]
            print(f'scene {n}: footage {m["frames"] / L.FPS:.1f}s of {secs}s')
            print('   ', ', '.join(f'{t:.1f} {name}' for t, name in sorted(ev)))
        return
    tmp = os.path.join(os.path.dirname(args.out), 'demo_clips')
    os.makedirs(tmp, exist_ok=True)
    only = {int(x) for x in args.only.split(',')} if args.only else None
    todo = [s for s in SCENES if not only or s[0] in only]
    jobs = [(s, os.path.join(tmp, f'scene_{s[0]:02d}.mp4'),
             voice['scenes'][str(s[0])]['sentences'] if voice and str(s[0]) in voice['scenes'] else None)
            for s in todo]
    with mp.Pool(args.jobs) as pool:
        for n in pool.starmap(encode, jobs):
            print('scene', n, 'done', flush=True)
    if only:
        return
    lst = os.path.join(tmp, 'list.txt')
    with open(lst, 'w') as fh:
        for _s, p, _v in jobs:
            fh.write(f"file '{p}'\n")
    silent = os.path.join(tmp, 'silent.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', silent],
                   check=True)
    wav = os.path.join(tmp, 'ticks.wav')
    mix_audio(SCENES, wav, voice, tmp)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', wav, '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', args.out], check=True)
    print('video ->', args.out)


if __name__ == '__main__':
    sys.exit(main())
