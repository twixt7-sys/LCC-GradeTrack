#!/usr/bin/env python3
"""Narration for the demo video, synthesized with Kokoro-82M (free, Apache-2.0).

    python3 tool/video/gen_voice.py --model kokoro-v1.0.onnx --voices voices-v1.0.bin \\
        --out build/voice [--voice af_heart] [--speed 1.0]

Model files (downloaded once, about 350 MB, not in git):
  https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0
Install:  pip install kokoro-onnx soundfile

Each sentence is synthesized separately and placed near the start time planned in
build_demo.CAPTION_STARTS, never overlapping the previous sentence. If a scene
does not fit its footage, that scene is spoken a little faster (capped), never
cut off. Writes <out>/sNN_KK.wav and <out>/voice.json for build_demo.py --voice.
This is a synthetic voice: say so in the video description.
"""
import argparse
import json
import os

import numpy as np

import build_demo as B

# What is said, per sentence. Same sentence count and order as B.CAPTIONS; the
# captions keep digits, the speech spells numbers and letters out.
SPOKEN = {
    1: ["It's the week before midterms.", 'You know your quiz scores.',
        'You know what each exam is worth.',
        "Most of us work it out on a calculator, and hope it's right.",
        "But what's your grade right now?",
        'And what do you need on the next exam?'],
    2: ['This is L C C GradeTrack, a grade tracker for Legacy College of Compostela students.',
        'Record your scores, and it works out your weighted grades and your G W A.',
        'Everything stays on your phone.'],
    3: ['Setup takes a minute.',
        'Enter your name, pick the semester, and review the grade scale: eighty-eight and up is one point seven five, eighty-five is two point zero zero.',
        'You can change it in Settings.', 'A pin is optional.',
        'Now add a subject: I T one twenty-six, Mobile Development, three units.',
        "The weights must total one hundred percent, or the app won't save.",
        'Quizzes twenty, assignments fifteen, activities twenty-five, exams forty.'],
    4: ['Now record a score.', 'Quiz three, eighteen out of twenty.',
        'If you type a score higher than the total, the app stops you and says why.',
        'The percent is computed as you type: ninety.',
        'Save it, and it lands on the timeline, grouped by date.',
        "Open the subject to see every score by component, with each component's average."],
    5: ['Open the breakdown.',
        "Quizzes average eighty-five percent and count for twenty percent, so that's seventeen points.",
        'Add all four components: eighty-seven point two percent.',
        "On the scale, that's two point zero zero.",
        'Back on Home, your G W A multiplies each grade by its units and divides by the total units.',
        'Twenty-four point two five over fourteen is one point seven three.',
        'The marker on the ruler shows where you stand.'],
    6: ['Now the useful part.',
        'The midterm is coming up, worth forty percent of this subject.',
        'Add it to the Planner before it happens.', 'Pick a target, say one point seven five.',
        'The app works backwards: score at least eighty-seven point nine eight percent on the remaining work.',
        'Want to experiment? The calculator lets you change any grade and watch the G W A move.',
        'Nothing is saved.'],
    7: ['Progress shows your G W A by term: two point one zero, one point nine two, now one point seven three.',
        'Lower is better, and the chart says so.',
        'Below that, every subject against the passing line.'],
    8: ['GradeTrack works without internet.',
        "There's no account, no tracking, and the app has no network permission.",
        'Lock it with a pin or fingerprint.',
        'Export a backup file, a P D F grade report, or a spreadsheet.',
        'If you change phones, restore from the backup.'],
    9: ['L C C GradeTrack.', 'Built with Flutter and S Q Lite for I T one twenty-six, Mobile Development.',
        'Know your standing before grades come out.'],
}

GAP = 0.35          # minimum silence between sentences (s)
EDGE = 0.6          # keep clear of the scene edges, where the sweeps play
MAX_SPEED = 1.2


def planned_starts(n, seconds):
    return [a for a, _b, _t in B.caption_windows(n, seconds)]


def schedule(durs, planned, seconds):
    t, out = 0.0, []
    for d, p in zip(durs, planned):
        start = max(p, t + (GAP if out else 0.0), EDGE)
        out.append((start, start + d))
        t = start + d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--voices', required=True)
    ap.add_argument('--out', default=os.path.join(B.L.ROOT, 'build', 'voice'))
    ap.add_argument('--voice', default='af_heart')
    ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--scenes', help='comma list of scene numbers (default all)')
    args = ap.parse_args()

    import soundfile as sf
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(args.model, args.voices)
    os.makedirs(args.out, exist_ok=True)
    only = {int(x) for x in args.scenes.split(',')} if args.scenes else None
    manifest = {'voice': args.voice, 'scenes': {}}

    for n, _theme, seconds, _kind, _src in B.SCENES:
        if only and n not in only:
            continue
        spoken, captions = SPOKEN[n], B.CAPTIONS[n]
        assert len(spoken) == len(captions), f'scene {n}: spoken and caption counts differ'
        planned = planned_starts(n, seconds)
        speed = args.speed
        while True:
            clips = [kokoro.create(s, voice=args.voice, speed=speed, lang='en-us') for s in spoken]
            sr = clips[0][1]
            durs = [len(c[0]) / sr for c in clips]
            slots = schedule(durs, planned, seconds)
            fits = slots[-1][1] <= seconds - EDGE
            if fits or speed >= args.speed * MAX_SPEED - 1e-6:
                break
            speed = min(speed * 1.04, args.speed * MAX_SPEED)
        status = 'fits' if fits else 'OVERRUNS'
        print(f'scene {n}: speed {speed:.2f}, ends {slots[-1][1]:.1f}s of {seconds}s ({status})', flush=True)
        rows = []
        for k, ((samples, _sr), (a, b)) in enumerate(zip(clips, slots)):
            path = os.path.join(args.out, f's{n:02d}_{k:02d}.wav')
            sf.write(path, samples, sr)
            rows.append({'start': round(a, 3), 'end': round(b, 3), 'caption': captions[k],
                         'spoken': spoken[k], 'file': os.path.basename(path)})
            drift = a - planned[k]
            if drift > 2.0:
                print(f'   sentence {k + 1} starts {drift:.1f}s later than planned', flush=True)
        manifest['scenes'][str(n)] = {'rate': sr, 'speed': round(speed, 3), 'fits': fits, 'sentences': rows}

    path = os.path.join(args.out, 'voice.json')
    if only and os.path.exists(path):
        with open(path) as fh:
            old = json.load(fh)
        old['scenes'].update(manifest['scenes'])
        manifest = old
    with open(path, 'w') as fh:
        json.dump(manifest, fh, indent=1)
    print('voice ->', args.out)


if __name__ == '__main__':
    main()
