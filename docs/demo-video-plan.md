# LCC GradeTrack: demo video plan

Target: 4 minutes 18 seconds, 1920×1080, 30 fps, English narration with burned-in captions and a separate SRT. Audience: IT 126 class, instructor and anyone judging the project. Allowed range is 3 to 5 minutes; this leaves room to trim or add one scene.

This plan is self-contained so a new session can build from it. The app is merged to `main` of `twixt7-sys/LCC-GradeTrack` (PR #1) and was verified from rendered screenshots and tests. The `README.md` has the grade formulas and screenshots.

## 1. Decisions

| Decision | Default in this plan | Alternative |
|---|---|---|
| Voice | Your own voice, recorded on a phone or USB mic | Text-to-speech (see section 5.4) |
| Language | English (the app UI is English) | Filipino narration with English UI terms, same timing |
| Screen source | Real phone, recorded with Android's built-in screen recorder | Android emulator on your PC, or frames rendered by a Flutter test (section 4.3) |
| Editor | DaVinci Resolve (free) | Clipchamp (built into Windows 11, easier, fewer audio tools) |
| Music | Sound design only (ticks tied to the ruler), optional quiet bed | Royalty-free instrumental, ducked under the voice |
| Aspect | 16:9 for the class and upload | Cut a 9:16 version afterwards from the same timeline |

## 2. Style: "registrar's ledger"

The video should look like the app. The app uses flat color, hairlines instead of shadows, mono numerals and no gradients, so the video does too.

- **Canvas:** a page with faint ruled lines (hairline `#E3E1DA` on paper `#F6F5F1`, or `#262B33` on ink `#0B0D10`). The page color follows the app theme of the scene.
- **Type:** Schibsted Grotesk ExtraBold for titles, JetBrains Mono for every number, label and caption. Both are in `assets/fonts/`.
- **Phone:** a flat outline frame, 1 px hairline, no 3D mockup, no shadow. It stays on screen across scenes; only the content changes (a persistent device), so cuts feel continuous.
- **Layout:** the phone sits left of center at about 920 px tall. The right side holds one mono label and callouts. A scene counter sits top-left like a ledger entry: `03 / SETUP`.
- **Callouts:** a hairline rectangle around the exact UI element, a leader line and a mono label such as `Σ(avg × weight) = 87.20`. Blue for emphasis, amber for upcoming, laurel for passed, red only for errors.
- **Numbers as the hero:** the three numbers from the proposal (87.20, 2.00, 1.73) count up in large mono type with a soft tick sound.
- **Banned:** gradients, glow, lens flares, emoji, whoosh sound effects, spinning or bouncing motion, stock "tech" footage, filler words in narration.

### Motion rules

- One easing everywhere: ease-out cubic, the same curve the app uses. No bounce.
- Transitions run 12 to 15 frames (about 0.45 s). In-scene moves (zoom, callout in) run 8 to 12 frames.
- Cut on action: the voice starts about 0.3 s before the picture changes.
- Every tap or result stays on screen for at least 2 seconds before anything covers it.

### Transition set (use only these)

1. **Ruler sweep:** a page-colored panel covers the outgoing scene from the left, then leaves to the right. Its edge is a ruler line with tick marks, like the app's grade ruler, and a mono reading counts 1.00 to 5.00 as it moves. Each leg is 15 frames (0.5 s); cut scenes at the fully covered frame. The panel takes the incoming scene's page color, so the cut is invisible. A tick sound plays as the reading passes each half step.
2. **Persistent device:** the phone stays put while its content crossfades. Used inside a scene.
3. **Match cut on a number:** in scene 5 the large count-up figure (87.20%) lands at the same moment as the app's breakdown total, so the graphic hands over to the real screen.
4. **Loupe:** scale the recording up 2× around one element with a hairline mask, hold, scale back.
5. **Theme flip:** scenes 5 and 6 are in the light theme, the rest dark. The ruler sweep covers the change.

## 3. Storyboard and narration

The script is 433 words. At a speaking pace of about 140 words per minute that is 3.1 minutes of speech in a 4:18 video, so about a quarter of the time is silence while the screen does the work. Scenes 4 to 9 are deliberately sparse so each action can finish before the next sentence. Read every line aloud with a timer before recording and trim any scene that runs long. Numbers are written the way they are spoken.

| # | Time | Scene | Picture | Words |
|---|---|---|---|---|
| 1 | 0:00 to 0:20 | The problem | Ruled page. A ledger tape of mono numbers builds line by line: `Quizzes 85.0 × 20%`, `Exams 84.0 × 40%` and so on, ending in `= ?` and `Midterm: what do I need?`. Ruler sweep into the app. | 45 |
| 2 | 0:20 to 0:34 | Meet the app | Logo crest, wordmark, subtitle `Legacy College of Compostela · IT 126`, tagline. Phone frame slides in with the welcome screen. | 31 |
| 3 | 0:34 to 1:14 | Setup | Onboarding: name and program, current term, grade scale (hold 3 s), optional PIN, Start empty. Add subject IT 126. Remove Quizzes to show `80% — 20% left` in amber, save is blocked, add it back, `100%` in laurel, save. | 69 |
| 4 | 1:14 to 1:52 | Record scores | Add score: type 21 out of 20, the error appears, fix to 18, `90.00%` computes. Save. Scores timeline grouped by date. Open IT 126: scores by component with averages. | 58 |
| 5 | 1:52 to 2:32 | The math, visible | Light theme. Breakdown table with callouts, formula strip, scale grid highlighting 2.00. Home: GWA 1.73 on the ruler. Overlay types `Σ(units × grade) ÷ Σ units = 24.25 ÷ 14`. | 69 |
| 6 | 2:32 to 3:12 | Plan ahead | Light theme. Planner shows the midterm. Target chips, pick 1.75, card says `Score at least 87.98%`. Calculator: change one grade, GWA moves. | 65 |
| 7 | 3:12 to 3:32 | Progress | Dark. GWA per term line draws 2.10, 1.92, 1.73. Subject bars with the passing tick. Distribution. | 35 |
| 8 | 3:32 to 4:04 | Private and portable | About screen with the privacy note, PIN lock screen and unlock, Backup and export screen. For a real recording, also toggle airplane mode on in the shade to show the app still works. | 42 |
| 9 | 4:04 to 4:18 | Close | End card: crest, wordmark, tagline, `Flutter · Dart · SQLite`, `IT 126 Mobile Development`, names, repository URL. | 19 |

### Narration script

Scene 1
> It's the week before midterms. You know your quiz scores. You know what each exam is worth. Most of us work it out on a calculator, and hope it's right. But what's your grade right now? And what do you need on the next exam?

Scene 2
> This is LCC GradeTrack, a grade tracker for Legacy College of Compostela students. Record your scores, and it works out your weighted grades and your GWA. Everything stays on your phone.

Scene 3
> Setup takes a minute. Enter your name, pick the semester, and review the grade scale: eighty-eight and up is one point seven five, eighty-five is two point zero zero. You can change it in Settings. A PIN is optional. Now add a subject: IT 126, Mobile Development, three units. The weights must total one hundred percent, or the app won't save. Quizzes twenty, assignments fifteen, activities twenty-five, exams forty.

Scene 4
> Now record a score. Quiz three, eighteen out of twenty. If you type a score higher than the total, the app stops you and says why. The percent is computed as you type: ninety. Save it, and it lands on the timeline, grouped by date. Open the subject to see every score by component, with each component's average.

Scene 5
> Open the breakdown. Quizzes average eighty-five percent and count for twenty percent, so that's seventeen points. Add all four components: eighty-seven point two percent. On the scale, that's two point zero zero. Back on Home, your GWA multiplies each grade by its units and divides by the total units. Twenty-four point two five over fourteen is one point seven three. The marker on the ruler shows where you stand.

Scene 6
> Now the useful part. The midterm is coming up, worth forty percent of this subject. Add it to the Planner before it happens. Pick a target, say one point seven five. The app works backwards: score at least eighty-seven point nine eight percent on the remaining work. Want to experiment? The calculator lets you change any grade and watch the GWA move. Nothing is saved.

Scene 7
> Progress shows your GWA by term: two point one zero, one point nine two, now one point seven three. Lower is better, and the chart says so. Below that, every subject against the passing line.

Scene 8
> GradeTrack works without internet. There's no account, no tracking, and the app has no network permission. Lock it with a PIN or fingerprint. Export a backup file, a PDF grade report, or a spreadsheet. If you change phones, restore from the backup.

Scene 9
> LCC GradeTrack. Built with Flutter and SQLite for IT 126, Mobile Development. Know your standing before grades come out.

Writing rules used: short sentences, contractions, no adjectives that sell ("seamless", "powerful"), every claim matches something on screen at that moment.

## 4. Capturing the screen

A first draft already exists, built from frames rendered by the app's own tests (section 4.3, second option), with the narration as captions and no voice. See `demo-video/README.md`, "Draft video". It uses the same storyboard, so a real phone recording and your own voice can replace it scene by scene.

### 4.1 Prepare the phone

- Charge it above 80%, turn on Do Not Disturb, turn off auto-brightness and set brightness to about 75%, lock rotation to portrait.
- Developer options: turn on **Show taps** so viewers see where you touch.
- Keep the system font and display size on default (the app caps text scale at 1.3).
- Install the release build from the CI artifact (`lcc-gradetrack-release`). Without `adb`, copy the APK to the phone and open it.
- Hide personal data: use a fresh install, the profile name `Juan Dela Cruz`, no real student number.
- Record with Android's built-in screen recorder (Quick Settings → Screen record). It needs no cable. Alternatives are `scrcpy --record file.mp4` once `adb` works, or the emulator below.

### 4.2 Two clean sessions (important)

The sample data and manual entry collide: IT 126 is unique per term, so loading the sample semester on top of a manually added IT 126 fails. Shoot in two separate clean installs.

- **Session A, scenes 3 and 4:** fresh install, onboarding, choose **Start empty**, add IT 126 live. Before recording scene 4, add Quiz 1 (16/20) and Quiz 2 (17/20) off-camera so Quiz 3 is the third. Add the other IT 126 scores off-camera too (below) so the numbers match the proposal.
- **Session B, scenes 5 to 8:** Settings → Backup & export → Delete all data, then onboarding, choose **Sample semester**. The sample reproduces the proposal exactly: IT 126 = 87.20% → 2.00, GWA 1.73, past terms 2.10 and 1.92, midterm upcoming next Wednesday. Dates are relative to today, so shoot all of Session B in one sitting.
- IT 126 scores that give 87.20%: Quizzes 16/20, 17/20, 18/20; Assignment 47/50; Activities 44/50, 46/50; Exam 42/50. For scene 4 in Session B, delete Quiz 3 first and re-add it live, so the numbers stay 87.20.

### 4.3 Fallbacks

- **Emulator** (your `flutter doctor` shows Android emulator 37.2 installed): run `flutter run --release` on it and use the emulator's Record and Playback panel. No cable or driver problems, and the status bar is identical in every take.
- **Test-rendered frames** (no device at all): a Flutter widget test taps through each scene and saves a PNG per frame, then `ffmpeg` joins them. This is already how the README screenshots are made (`test_screenshots/`). It gives perfectly clean, repeatable footage but it is not a real device, so use it for inserts and zooms, not as the main proof.

### 4.4 Shooting technique

- One scene per recording, with a 2 s still hold at the start and end for editing handles.
- Rehearse each scene twice. Move slowly: one deliberate tap, then wait for the result before the next.
- Keep typing short: use values that are quick to enter, and have them ready in a note.
- Record at the phone's native resolution (about 1080×2400). Crop the status bar in the edit instead of using demo mode.

## 5. Voiceover (smooth and clean)

### 5.1 Record

- A quiet room with soft surfaces (a bedroom with the door closed, or a closet with clothes). Switch off fans and air conditioning; close windows.
- A USB mic, or the phone's voice recorder held 15 cm from your mouth, slightly off to the side, with a sock or foam over the mic as a pop filter. Keep the same distance for every take.
- Record each scene as its own file: WAV, or the best quality the app offers. Aim for peaks around −12 dBFS, never clipping.
- Record 10 seconds of room tone at the start of the session.
- Do three takes per scene. Read standing, smile slightly on the first words, pause at every full stop, drink water between scenes.
- Pronunciation: write "one point seven three" and "twenty-four point two five" out loud once to check pace.

### 5.2 Clean (Audacity, free)

1. Select the room tone, Effect → Noise Reduction → Get Noise Profile.
2. Select all, Noise Reduction at 12 dB, sensitivity 6, smoothing 3. Listen for watery artifacts and lower the dB if you hear them.
3. High-pass filter at 80 Hz. If the voice sounds boomy, cut 2 dB around 250 Hz; add 1 to 2 dB around 3 to 5 kHz for clarity.
4. Compressor: ratio 3:1, threshold about −18 dB.
5. Trim silence: about 0.3 s between sentences, 0.7 s between scenes. Soften breaths but keep them; fully removing them sounds robotic. Put 10 ms crossfades on every cut to avoid clicks.

### 5.3 Level

Target −16 LUFS integrated, true peak below −1.5 dB. In `ffmpeg`:

```bash
ffmpeg -i voice.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 voice_norm.wav
```

### 5.4 If you use text-to-speech instead

- The first full cut uses Kokoro-82M (free, Apache-2.0, runs offline on a CPU); see `demo-video/README.md`, "Voiceover". The model files come from GitHub releases, so no account or API key is needed.
- Clipchamp has built-in natural voices on Windows 11. Pick one calm, neutral voice and use it for the whole video.
- Generate one clip per paragraph so you control the pauses, then apply the same cleanup and loudness steps.
- Spell numbers out as in the script. Listen for wrong stress on "GWA" ("G-W-A") and "Compostela", and respell if needed.
- Say in the video description that the voice is synthetic.

## 6. Sound design and music

- **Sound first:** a soft tick when the ruler sweep passes each tick mark, a quieter tick on each number as it counts up. Generate them with `ffmpeg` (a 20 ms sine burst at 1.2 kHz with a fast fade) so nothing needs licensing.
- **Optional bed:** quiet instrumental, 70 to 90 BPM, no drums, about −28 LUFS, ducked another 6 dB under narration. Use a source with a clear license (YouTube Audio Library, Pixabay Music) and note the license in the credits.
- No whoosh, riser or impact sounds.

## 7. Editing

### 7.1 Setup

- Timeline 1920×1080 at 30 fps. Tracks: V1 ruled page background, V2 phone recording with a rounded-rectangle mask, V3 callouts and titles, A1 voice, A2 music, A3 sound design.
- Rough cut first with the voice only, then drop recordings under it, then graphics, then sound, then captions.

### 7.2 Graphics to prepare

Generated and committed in `demo-video/` (see `demo-video/README.md` for the layout numbers, layer order and how to use each file). They are made by scripts in `tool/video/` with Pillow, numpy and `ffmpeg`, using the bundled fonts, so they match the app:

- Ruled backgrounds in paper and ink, and the phone bezel with a screen matte.
- Title card, end card, thumbnail, scene counters (`01 / PROBLEM` to `09 / CLOSE`) and right-column titles.
- 18 callouts per theme, with boxes measured from the real app layout. A script renders new ones for your own recording.
- The ledger tape animation for scene 1 (20 s, with the typing and struck-out hand calculations).
- The ruler sweep as PNG sequences, WebM and ProRes 4444, with its tick sound track.
- Count-ups for 87.20%, 2.00, 1.73 and 87.98%, with tick sounds.

### 7.3 Captions

- Burn in captions in Schibsted Grotesk 36 px, white on a 70% black bar under the phone area, at most two lines. Also export a separate SRT. Captions matter because classroom projectors are often muted.

### 7.4 Export

- H.264 MP4, 1920×1080, 30 fps, 12 Mbps, AAC 192 kbps. Also export a 720p copy for sharing.
- A still thumbnail (the ruler with 1.73) for the upload.
- Do not commit the video to git. Upload it to YouTube (unlisted) or Google Drive and link it from the README.

## 8. Schedule

| Step | Time |
|---|---|
| Lock the script, timed read-through | 1 hour |
| Prepare the phone, rehearse scenes | 1 hour |
| Record screen sessions A and B | 1.5 hours |
| Record and clean the voice | 2 hours |
| Generate graphics and sounds | 2 hours |
| Edit, transitions, captions | 4 hours |
| Export and review | 1 hour |

About two working days. Voice and screen recordings can happen in parallel.

## 9. Quality checks before sharing

- Runtime between 3:30 and 4:30.
- Voice at −16 LUFS ±1, no peaks above −1.5 dB, no audible clicks, hum or breath bursts. Listen on phone speaker, laptop speakers and headphones.
- Every sentence matches what is on screen at that moment; every tap is visible for at least 2 seconds.
- The same easing and the same five transitions throughout; fonts only Schibsted Grotesk and JetBrains Mono.
- Numbers in the video match the app: 87.20%, 2.00, 1.73, 87.98%, 2.10, 1.92.
- Captions match the narration word for word.
- Mute test: watch once with sound off. The message should still be clear.
- 720p test: callout text is readable on a phone.
- Show it to one person who hasn't seen the app. They should be able to say what it does and what you need to enter.
- No personal data, no notification pop-ups, no battery warning in any frame.

## 10. Risks

| Risk | Handling |
|---|---|
| USB debugging still fails | Use the built-in screen recorder, or the emulator |
| Take has a stumble or a wrong tap | Record each scene separately and re-shoot only that scene |
| Sample data dates look different on another day | Shoot Session B in one sitting |
| Voice quality varies between sessions | Record all voice in one session with the same mic distance |
| Video runs over 5 minutes | Cut scene 7 or the calculator part of scene 6 first |
| Music license unclear | Use sound design only |
