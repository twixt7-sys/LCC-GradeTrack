// Plays the app through the demo-video scenes and saves every frame as a PNG,
// plus a manifest (taps and overlay timings) per scene.
//
//   DEMO_FRAMES=/some/dir flutter test test_screenshots/render_demo_footage_test.dart
//
// Then tool/video/build_demo.py composites the frames with the graphics.
// This is the "test-rendered frames" option from docs/demo-video-plan.md: clean
// and repeatable, but not a real device. Replace with a phone recording for the
// final cut if you prefer.
import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/rendering.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lcc_gradetrack/core/models/models.dart';
import 'package:lcc_gradetrack/core/providers/providers.dart';
import 'package:lcc_gradetrack/core/services/pin_service.dart';
import 'package:lcc_gradetrack/ui.dart';

import '../test/support/harness.dart';

const _w = 390.0;
const _h = 844.0;
const _fps = 30;
const _pixelRatio =
    0.75; // x the test view scale of 2 = 1.5x the layout (585x1266)

final String _root = Platform.environment['DEMO_FRAMES'] ?? 'build/demo_frames';

/// Records one scene: frames, taps and overlay timings.
class Rec {
  Rec(this.tester, this.name, this.seconds, this.theme, {this.pace = 1.0}) {
    dir = Directory('$_root/$name');
    if (dir.existsSync()) dir.deleteSync(recursive: true);
    dir.createSync(recursive: true);
  }

  final WidgetTester tester;
  final String name;
  final double seconds;
  final String theme;

  /// Stretches every hold, typing speed, scroll and overlay so the actions
  /// fill the scene's time budget.
  final double pace;
  late final Directory dir;
  int frame = 0;
  final taps = <Map<String, Object>>[];
  final overlays = <Map<String, Object>>[];

  int get total => (seconds * _fps).round();

  Future<void> _capture() async {
    await tester.runAsync(() async {
      RenderObject? ro = tester.element(find.byType(MaterialApp)).renderObject;
      while (ro != null && !ro.isRepaintBoundary) {
        ro = ro.parent;
      }
      // Same capture the golden comparator uses.
      final layer = ro!.debugLayer! as OffsetLayer;
      final image = await layer.toImage(
        ro.paintBounds,
        pixelRatio: _pixelRatio,
      );
      final data = await image.toByteData(format: ui.ImageByteFormat.png);
      File('${dir.path}/f_${frame.toString().padLeft(5, '0')}.png')
          .writeAsBytesSync(data!.buffer.asUint8List());
      image.dispose();
    });
    frame++;
  }

  Future<void> frames(int n) async {
    for (var i = 0; i < n; i++) {
      await tester.pump(const Duration(microseconds: 33333));
      await _capture();
    }
  }

  Future<void> hold(double s) => frames((s * _fps * pace).round());

  /// Lets freshly shown images decode (real time), then keeps capturing.
  Future<void> settleImages() async {
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 300)),
    );
  }

  void _logTap(Finder f) {
    final c = tester.getCenter(f.first);
    taps.add({'frame': frame, 'x': c.dx, 'y': c.dy});
  }

  Future<void> tap(Finder f, {double after = 0.8}) async {
    _logTap(f);
    await tester.tapAt(tester.getCenter(f.first));
    await hold(after);
  }

  /// Types one character at a time so the typing is visible.
  Future<void> type(Finder f, String text, {double cps = 10}) async {
    _logTap(f);
    final per = (_fps / cps * pace).round().clamp(1, 90);
    for (var i = 1; i <= text.length; i++) {
      await tester.enterText(f.first, text.substring(0, i));
      await frames(per);
    }
  }

  /// Drags a scrollable by [dy] over [s] seconds (negative = scroll down).
  Future<void> scroll(Finder f, double dy, double s) async {
    final start = tester.getCenter(f.first);
    final g = await tester.startGesture(start);
    final steps = (s * _fps * pace).round();
    for (var i = 0; i < steps; i++) {
      await g.moveBy(Offset(0, dy / steps));
      await frames(1);
    }
    await g.up();
    await hold(0.5);
  }

  /// Shows an overlay (callout or count-up) from now for [sec] seconds. With
  /// [wait] the scene holds for that long.
  Future<void> overlay(String id, double sec, {bool wait = true}) async {
    overlays.add({
      'id': id,
      'start': frame,
      'end': frame + (sec * _fps * pace).round(),
    });
    if (wait) await hold(sec);
  }

  Future<void> finish() async {
    if (frame > total) {
      throw StateError('$name overran: $frame frames, budget $total');
    }
    stdout.writeln(
      '$name: ${(frame / _fps).toStringAsFixed(1)} s of $seconds s',
    );
    await frames(total - frame);
    File('${dir.path}/manifest.json').writeAsStringSync(
      jsonEncode({
        'fps': _fps,
        'frames': frame,
        'theme': theme,
        'viewport': [_w, _h],
        'taps': taps,
        'overlays': overlays,
      }),
    );
  }
}

Future<void> _start(WidgetTester tester, TestApp app) async {
  tester.view.physicalSize = const Size(_w, _h) * 2;
  tester.view.devicePixelRatio = 2;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(app.widget());
  await tester.pumpAndSettle();
  await tester.runAsync(
    () => Future<void>.delayed(const Duration(milliseconds: 500)),
  );
  await tester.pumpAndSettle();
}

ProviderContainer _container(WidgetTester tester) =>
    ProviderScope.containerOf(tester.element(find.byType(MaterialApp)));

Finder _next() => find.byKey(const Key('onboarding-next'));

Finder _sem(String label) => find.bySemanticsLabel(label);

void main() {
  setUpAll(loadAppFonts);

  testWidgets(
    'scenes 2 to 4: fresh install',
    timeout: const Timeout(Duration(minutes: 40)),
    (tester) async {
      final app = await createTestApp(
        onboarded: false,
        sample: false,
        theme: ThemeMode.dark,
      );
      await _start(tester, app);

      // Scene 2 (14 s): welcome screen. The phone slides in at 5 s.
      var r = Rec(tester, 's02', 14, 'ink');
      await r.hold(12.6);
      await r.tap(_next(), after: 0);
      await r.finish();

      // Scene 3 (40 s): setup and the first subject.
      r = Rec(tester, 's03', 40, 'ink', pace: 1.15);
      await r.hold(1.0);
      await r.type(
        find.byKey(const Key('onboarding-name')),
        'Juan Dela Cruz',
        cps: 10,
      );
      await r.hold(0.6);
      await r.tap(_next(), after: 2.2); // term
      await r.tap(_next(), after: 0.4); // grade scale
      await r.overlay('c3_scale', 5.0);
      await r.tap(_next(), after: 1.8); // lock
      await r.tap(_next(), after: 1.5); // ready
      await r.tap(_next(), after: 2.5); // start empty -> Home
      await r.tap(find.text('Add subject'), after: 1.0);
      await r.type(find.byKey(const Key('code-field')), 'IT 126', cps: 9);
      await r.type(
        find.byKey(const Key('title-field')),
        'Mobile Development',
        cps: 14,
      );
      await r.hold(0.8);
      await r.tap(find.byTooltip('Remove component').first, after: 0.3);
      await r.overlay('c3_weights_short', 3.6);
      await r.tap(find.byTooltip('Save'), after: 2.0); // blocked, toast
      await r.tap(find.text('Add component'), after: 0.8);
      await r.type(
        find.widgetWithText(TextFormField, 'Component').last,
        'Quizzes',
        cps: 12,
      );
      await r.overlay('c3_weights_ok', 3.0);
      await r.tap(find.byTooltip('Save'), after: 2.5);
      await r.finish();

      // Quietly add the scores that exist before Quiz 3.
      final c = _container(tester);
      final gb = c.read(gradebookProvider).requireValue;
      final subject = gb.subjects.firstWhere((s) => s.code == 'IT 126');
      final comps = gb.componentsOf(subject.id!);
      int comp(String n) => comps.firstWhere((x) => x.name == n).id!;
      final now = DateTime.now();
      Score score(String n, int cid, double s, double t, int daysAgo) => Score(
        componentId: cid,
        title: n,
        score: s,
        total: t,
        date: DateTime(now.year, now.month, now.day - daysAgo),
        createdAt: now,
        updatedAt: now,
      );
      await c.read(gradebookProvider.notifier).mutate((repo) async {
        for (final s in [
          score('Quiz 1 – Dart Basics', comp('Quizzes'), 16, 20, 40),
          score('Quiz 2 – Layouts', comp('Quizzes'), 17, 20, 26),
          score('Assignment 1 – Wireframes', comp('Assignments'), 47, 50, 30),
          score('Lab 1 – Counter App', comp('Activities'), 44, 50, 33),
          score('Lab 2 – Navigation', comp('Activities'), 46, 50, 12),
          score('Prelim Exam', comp('Exams'), 42, 50, 35),
        ]) {
          await repo.saveScore(s);
        }
      });
      await tester.pumpAndSettle();

      // Scene 4 (38 s): record Quiz 3.
      r = Rec(tester, 's04', 38, 'ink', pace: 1.42);
      await r.hold(1.5);
      await r.tap(_sem('Add'), after: 0.8);
      await r.tap(find.text('Score'), after: 1.0);
      await r.tap(find.text('Quiz'), after: 0.6);
      await r.type(
        find.widgetWithText(TextFormField, 'Quiz 3').first,
        'Quiz 3 – Flutter Widgets',
        cps: 16,
      );
      await r.type(find.byKey(const Key('total-field')), '20', cps: 4);
      await r.type(find.byKey(const Key('score-field')), '21', cps: 4);
      await r.overlay('c4_error', 3.0);
      await r.type(find.byKey(const Key('score-field')), '18', cps: 4);
      await r.overlay('c4_percent', 3.5);
      await r.tap(find.byTooltip('Save'), after: 2.0);
      await r.tap(_sem('Scores'), after: 3.5);
      await r.tap(_sem('Subjects'), after: 1.2);
      await r.tap(find.text('IT 126'), after: 5.0);
      await r.finish();
    },
  );

  testWidgets(
    'scenes 5 and 6: sample semester, light',
    timeout: const Timeout(Duration(minutes: 40)),
    (tester) async {
      final app = await createTestApp(theme: ThemeMode.light);
      await _start(tester, app);

      // Scene 5 (40 s): the math.
      var r = Rec(tester, 's05', 40, 'paper', pace: 1.1);
      await r.hold(2.0);
      await r.tap(
        find.textContaining('Mobile Development', findRichText: true),
        after: 1.5,
      );
      await r.tap(find.text('Breakdown'), after: 0.6);
      await r.overlay('countup_8720', 4.5);
      await r.overlay('c5_table', 3.0);
      await r.overlay('c5_total', 3.0);
      await r.overlay('c5_formula', 3.0);
      await r.scroll(find.byType(ListView).last, -600, 1.2);
      await r.overlay('c5_scale_cell', 3.5);
      await r.tap(find.byTooltip('Back'), after: 1.0);
      await r.overlay('countup_173', 3.5);
      await r.overlay('c5_gwa', 3.5);
      await r.overlay('c5_ruler', 3.5);
      await r.finish();

      // Scene 6 (40 s): plan ahead.
      r = Rec(tester, 's06', 40, 'paper', pace: 1.55);
      await r.hold(1.0);
      await r.tap(_sem('Planner'), after: 0.8);
      await r.overlay('c6_midterm', 4.0);
      await r.tap(_sem('Subjects'), after: 0.8);
      await r.tap(find.text('IT 126'), after: 1.0);
      await r.tap(find.text('Breakdown'), after: 1.0);
      await r.tap(find.text('1.50').first, after: 2.0);
      await r.tap(find.text('1.75').first, after: 0.6);
      await r.overlay('c6_target', 4.0);
      await r.tap(find.byTooltip('Back'), after: 1.0);
      await r.tap(_sem('Show analysis tabs'), after: 0.8);
      await r.tap(_sem('Calculator'), after: 3.0);
      // Rows are sorted by code: CC 104, GE 4, IT 123, IT 126, PE 3, each with
      // label, units and grade fields, so PE 3's grade is the 15th field.
      await r.type(find.byType(TextField).at(14), '2.00', cps: 5);
      await r.hold(3.5);
      await r.finish();
    },
  );

  testWidgets(
    'scenes 7 and 8: sample semester, dark',
    timeout: const Timeout(Duration(minutes: 40)),
    (tester) async {
      final app = await createTestApp(theme: ThemeMode.dark);
      await _start(tester, app);

      // Scene 7 (20 s): progress.
      var r = Rec(tester, 's07', 20, 'ink', pace: 1.2);
      await r.hold(1.0);
      await r.tap(_sem('Show analysis tabs'), after: 0.8);
      await r.tap(_sem('Progress'), after: 6.0);
      await r.scroll(find.byType(ListView).last, -420, 1.5);
      await r.hold(4.0);
      await r.scroll(find.byType(ListView).last, -420, 1.5);
      await r.finish();

      // PIN set quietly before scene 8.
      final c = _container(tester);
      final profile = c.read(gradebookProvider).requireValue.profile!;
      final salt = PinService.newSalt();
      final hash = PinService.hash('2468', salt);
      await c
          .read(gradebookProvider.notifier)
          .mutate(
            (repo) => repo.saveProfile(
              profile.copyWith(pinHash: () => hash, pinSalt: () => salt),
            ),
          );
      await tester.pumpAndSettle();

      // Scene 8 (32 s): private and portable.
      r = Rec(tester, 's08', 32, 'ink', pace: 1.05);
      await r.hold(0.8);
      await r.tap(_sem('Open menu'), after: 0.2);
      await r.settleImages();
      await r.hold(1.2);
      await r.tap(find.text('About').first, after: 0.8);
      await r.settleImages();
      await r.hold(6.5); // the privacy note
      await r.tap(find.byTooltip('Back'), after: 1.0);
      await r.tap(find.text('JC'), after: 1.5);
      await r.tap(find.text('Lock now'), after: 2.0);
      for (final d in '2468'.split('')) {
        await r.tap(_sem(d).last, after: 0.5);
      }
      await r.hold(1.5);
      await r.tap(_sem('Open menu'), after: 0.2);
      await r.settleImages();
      await r.hold(1.3);
      await r.tap(find.text('Backup & export'), after: 0.6);
      await r.overlay('c8_backup', 4.0);
      await r.overlay('c8_pdf', 4.0);
      await r.finish();
    },
  );
}
