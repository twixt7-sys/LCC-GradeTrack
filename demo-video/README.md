# Demo video graphics

Generated graphics and sounds for the LCC GradeTrack demo video. The plan, storyboard and narration are in [`docs/demo-video-plan.md`](../docs/demo-video-plan.md). These files follow its style: flat colors, hairlines, mono numerals, ruled ledger page, no gradients.

Canvas: 1920×1080, 30 fps. Two themes, matching the app: `paper` (light) and `ink` (dark).

Previews of finished scenes are in [`previews/`](previews/).

![Scene 5 preview](previews/scene05_math.jpg)

## Draft video

A complete draft (4:18, 1080p, a synthetic voiceover with burned-in captions, soft tick sounds) is built from these graphics and from frames rendered by the app's own tests. It is not committed (about 21 MB); rebuild it with:

```bash
flutter test test_screenshots/render_demo_footage_test.dart
```

```bash
python3 tool/video/build_demo.py
```

The first command plays the app through scenes 2 to 8 and saves every frame to `build/demo_frames/` (set `DEMO_FRAMES` to use another folder), plus a manifest per scene with taps and overlay timings. It takes about 4 minutes. The second composites frames, graphics, tap rings, callouts, count-ups, captions and sweeps, mixes the tick sounds, and writes `build/lcc-gradetrack-demo-draft.mp4`. `--only 3,5` renders just those scenes; `--srt file.srt` writes the captions as subtitles (`captions_draft.srt` is one).

### Voiceover

The narrated version uses Kokoro-82M, a free open-source voice (Apache-2.0 license) that runs offline on a CPU. Download the model files once (about 350 MB, not in git) from the [kokoro-onnx release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0): `kokoro-v1.0.onnx` and `voices-v1.0.bin`.

```bash
pip install kokoro-onnx soundfile pillow numpy
```

```bash
python3 tool/video/gen_voice.py --model kokoro-v1.0.onnx --voices voices-v1.0.bin --out build/voice
```

```bash
python3 tool/video/build_demo.py --voice build/voice
```

`gen_voice.py` speaks each sentence of the script (numbers and letters are spelled out in `SPOKEN`), places it near its planned moment without overlapping the previous sentence, and speeds a scene up slightly (at most 20%) rather than cutting it off. `build_demo.py --voice` mixes it at -16 LUFS with the ticks turned down underneath, and times the burned-in captions and the `.srt` to the voice. The default voice is `af_heart`; try others with `--voice` (for example `af_bella`, `am_michael`, `bf_emma`, `bm_george`) and `--speed`.

This is a synthetic voice, so say so in the video description. To use your own voice instead, record it per `docs/demo-video-plan.md` section 5 and replace the voice track in your editor.

To change timing, edit `CAPTION_STARTS` in `build_demo.py` (caption start times per scene). Run `build_demo.py --timeline` to see when each tap and callout happens. The `pace` value of each scene in the footage test stretches that scene's actions to fill its time.

Test-rendered frames are clean and repeatable, but they are not a real device. To use a real phone recording for a scene, scale and crop it as described below and swap it in at that scene in your editor.

## Layout

| Item | Pixels |
|---|---|
| Phone screen window | 432 × 912, top-left at x 424, y 84 (centered at x 640) |
| Phone bezel | 18 px ring around the screen window, drawn by `phone/phone_frame_*.png` |
| Right column (titles, callout chips) | starts at x 1000, 824 px wide |
| Scene counter | top-left, x 96 |
| Ledger rules | every 54 px; the margin rule is at x 68 |

Fitting a phone recording: scale it to 432 px wide, then crop evenly top and bottom to 912 px tall so the status bar falls outside the window. For a 1080×2400 recording the scaled height is 960 px, so crop about 24 px (take the status bar from the top first). The bezel is opaque and hides a few pixels of overflow. Check the result against `phone/phone_screen_matte.png`.

## Layers, bottom to top

1. `backgrounds/bg_<theme>.png`
2. Phone recording (cropped as above)
3. `phone/phone_frame_<theme>.png`
4. `counters/counter_NN_<theme>.png` and `titles/title_NN_<theme>.png`
5. `callouts/<id>_<theme>.png` (one at a time, 2 s or more each)
6. `video/countup_*` where used
7. `video/sweep_<theme>` on scene changes

Scene themes: 1 paper, 2 to 4 ink, 5 and 6 paper, 7 to 9 ink.

## Files

| Folder | What |
|---|---|
| `backgrounds/` | Ruled page, paper and ink, 1920×1080 |
| `phone/` | Bezel overlays, screen matte (opaque and alpha) |
| `counters/` | `01 / PROBLEM` to `09 / CLOSE`, transparent |
| `titles/` | Scene title and one-line caption for the right column, transparent |
| `callouts/` | 18 callouts × 2 themes: hairline box on the phone, leader line, mono label chip |
| `cards/` | `titlecard_*` (scene 2), `endcard_*` (scene 9), `thumbnail_1280x720.png` |
| `video/scene01_tape.mp4` | 20 s ledger tape for the opening, paper theme |
| `video/sweep_<theme>/` and `.webm` | Ruler-sweep transition, 30 frames, transparent |
| `video/countup_<value>_<theme>/` and `.webm` | 87.20%, 2.00, 1.73, 87.98% counting up, 60 frames, transparent |
| `video/prores/` | ProRes 4444 versions of every transparent clip (not in git, see below) |
| `sfx/` | `sweep_ticks.wav`, `countup_ticks.wav`, `tick_hard.wav`, `tick_soft.wav` |

Which format to import: DaVinci Resolve reads the PNG sequences (Media Pool → Import Media, tick "Image Sequence") and ProRes 4444 `.mov`; the Windows version does not read WebM. Clipchamp keeps transparency for PNG images only: use the static PNGs there and its own wipe transition instead of the sweep.

## Ruler sweep

A page-colored panel covers the outgoing scene from the left, then leaves to the right. The edge is a ruler line with ticks every 54 px, and a mono reading counts from 1.00 to 5.00 as the line moves.

- Frames 0 to 14 cover, frames 15 to 29 reveal. Cut from the outgoing to the incoming scene on frame 15, when the screen is fully covered.
- Use the sweep in the theme of the incoming scene. At the cut, the panel matches that scene's background and ruled lines, so the cut is invisible.
- Start `sfx/sweep_ticks.wav` on the first frame of the sweep. Its ticks follow the reading (pitch rises with the number), quieter on the reveal.

Suggested use: 1→2 `sweep_ink`, 4→5 `sweep_paper`, 6→7 `sweep_ink`, 8→9 `sweep_ink`. Within a theme (2→3, 3→4, 5→6, 7→8) let the phone stay and crossfade its content instead.

## Count-ups

Place the clip over the phone area or the right column. The number counts in grey for 36 frames and lands in full color with a blue underline, then holds for 24 frames. Start `sfx/countup_ticks.wav` with it. In scene 5, land `countup_8720` on the same moment the app's total shows 87.20.

## Callouts

Boxes come from the real app layout, measured by `test_screenshots/callout_boxes_test.dart` into `tool/video/callout_boxes.json` (a 390×844 layout). A different phone lays things out slightly differently. To fit your recording, read the box off its first frame as fractions of the full frame and render your own:

```bash
python3 tool/video/gen_callouts.py --box 0.04,0.37,0.92,0.27 --label "Points = average × weight" --color blue --theme paper --aspect 2.222 --out my_callout.png
```

`--aspect` is the frame height divided by its width (1080×2400 is 2.222). Colors: blue for emphasis, amber for upcoming or warnings, green for passed, red for errors only.

## Regenerate

Needs Python 3.10 or newer with Pillow and numpy, plus ffmpeg on the PATH.

```bash
pip install pillow numpy
```

```bash
python3 tool/video/gen_static.py --names "Name One, Name Two"
```

```bash
python3 tool/video/gen_callouts.py
```

```bash
python3 tool/video/gen_motion.py
```

`gen_motion.py` also takes part names (`sweep`, `sfx`, `countup`, `tape`) to render only some. `preview.py` composites a scene from an app screenshot:

```bash
python3 tool/video/preview.py 5 test_screenshots/out/04_subject_breakdown_light.png preview.png
```

Refresh the app screenshots and callout boxes after any UI change:

```bash
flutter test test_screenshots --update-goldens
```

```bash
flutter test test_screenshots/callout_boxes_test.dart
```

The `video/prores/` folder is about 41 MB and ignored by git; `gen_motion.py` recreates it.
