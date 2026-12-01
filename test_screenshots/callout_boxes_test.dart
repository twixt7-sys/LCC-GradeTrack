// Measures where UI elements sit in the app so the demo-video callouts line up.
//
//   flutter test test_screenshots/callout_boxes_test.dart
//
// Writes tool/video/callout_boxes.json: boxes as fractions of the phone screen
// (x, y, w, h in 0..1) for a 390x844 layout. Real phones differ a little, so
// treat these as defaults and adjust against your own recording if needed.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:lcc_gradetrack/shared/widgets/grade_ruler.dart';
import 'package:lcc_gradetrack/shared/widgets/primitives.dart';
import 'package:lcc_gradetrack/ui.dart';

import '../test/support/harness.dart';

const _w = 390.0;
const _h = 844.0;

final _boxes = <String, List<double>>{};

Future<void> _pumpApp(WidgetTester tester, TestApp app) async {
  tester.view.physicalSize = const Size(_w, _h) * 2;
  tester.view.devicePixelRatio = 2;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(app.widget());
  await tester.pumpAndSettle();
}

GoRouter _router(WidgetTester tester) =>
    GoRouter.of(tester.element(find.byType(Navigator).first));

Future<void> _go(WidgetTester tester, String path) async {
  _router(tester).go(path);
  await tester.pumpAndSettle();
}

Future<void> _push(WidgetTester tester, String path) async {
  unawaited(_router(tester).push(path));
  await tester.pumpAndSettle();
}

Rect _r(WidgetTester tester, Finder f) => tester.getRect(f.first);

Finder _card(Finder inner) =>
    find.ancestor(of: inner, matching: find.byType(GtCard)).first;

void _save(String id, Rect r, {double pad = 0}) {
  final b = r.inflate(pad);
  _boxes[id] = [
    double.parse((b.left / _w).toStringAsFixed(4)),
    double.parse((b.top / _h).toStringAsFixed(4)),
    double.parse((b.width / _w).toStringAsFixed(4)),
    double.parse((b.height / _h).toStringAsFixed(4)),
  ];
}

void main() {
  setUpAll(loadAppFonts);

  tearDownAll(() {
    final file = File('tool/video/callout_boxes.json');
    file.writeAsStringSync(
      '${const JsonEncoder.withIndent('  ').convert({
        'viewport': [_w, _h],
        'boxes': _boxes,
      })}\n',
    );
  });

  testWidgets('onboarding grade scale', (tester) async {
    final app = await createTestApp(onboarded: false, sample: false);
    await _pumpApp(tester, app);
    await tester.tap(find.byKey(const Key('onboarding-next')));
    await tester.pumpAndSettle();
    await tester.enterText(
      find.byKey(const Key('onboarding-name')),
      'Juan Dela Cruz',
    );
    for (var i = 0; i < 2; i++) {
      await tester.tap(find.byKey(const Key('onboarding-next')));
      await tester.pumpAndSettle();
    }
    final card = _r(tester, find.byType(GtCard));
    final row = _r(tester, find.text('88% and up'));
    final row85 = _r(tester, find.text('85% and up'));
    _save(
      'c3_scale',
      Rect.fromLTRB(card.left, row.top - 8, card.right, row85.bottom + 8),
    );
  });

  testWidgets('subject sheet weights', (tester) async {
    final app = await createTestApp();
    await _pumpApp(tester, app);
    await tester.tap(find.bySemanticsLabel('Add'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Subject'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Remove component').first);
    await tester.pumpAndSettle();
    _save(
      'c3_weights_short',
      _r(tester, find.byKey(const Key('weights-status'))),
      pad: 8,
    );
    await tester.tap(find.text('Add component'));
    await tester.pumpAndSettle();
    _save(
      'c3_weights_ok',
      _r(tester, find.byKey(const Key('weights-status'))),
      pad: 8,
    );
  });

  testWidgets('score sheet', (tester) async {
    final app = await createTestApp();
    await _pumpApp(tester, app);
    await tester.tap(find.bySemanticsLabel('Add'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Score'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('score-field')), '21');
    await tester.enterText(find.byKey(const Key('total-field')), '20');
    await tester.pumpAndSettle();
    _save(
      'c4_error',
      _r(tester, find.text('Score cannot exceed total items.')),
      pad: 8,
    );
    await tester.enterText(find.byKey(const Key('score-field')), '18');
    await tester.pumpAndSettle();
    final a = _r(tester, find.text('Auto-computed'));
    final p = _r(tester, find.text('90.00%'));
    final both = a.expandToInclude(p);
    _save(
      'c4_percent',
      Rect.fromLTRB(16, both.top - 12, _w - 16, both.bottom + 12),
    );
  });

  testWidgets('subject breakdown', (tester) async {
    final app = await createTestApp();
    await _pumpApp(tester, app);
    final id = (await app.db.db.query(
      'subjects',
      where: 'code = ?',
      whereArgs: ['IT 126'],
    )).first['id'];
    await _push(tester, '/subject/$id');
    await tester.tap(find.text('Breakdown'));
    await tester.pumpAndSettle();
    _save(
      'c5_table',
      _r(
        tester,
        find.ancestor(of: find.byType(Table), matching: find.byType(GtCard)),
      ),
    );
    _save('c5_total', _r(tester, find.text('87.20')), pad: 8);
    final f = _r(tester, find.textContaining('grade = Σ(average'));
    _save('c5_formula', Rect.fromLTRB(16, f.top - 12, _w - 16, f.bottom + 12));
    final t1 = _r(tester, find.textContaining('Target 1.75'));
    final t2 = _r(tester, find.textContaining('Score at least'));
    _save('c6_target', Rect.fromLTRB(16, t1.top - 14, _w - 16, t2.bottom + 14));
    await tester.drag(find.byType(ListView).last, const Offset(0, -600));
    await tester.pumpAndSettle();
    final cell = _r(
      tester,
      find.descendant(of: find.byType(GridView), matching: find.text('2.00')),
    );
    _save('c5_scale_cell', cell.inflate(14));
  });

  testWidgets('home', (tester) async {
    final app = await createTestApp();
    await _pumpApp(tester, app);
    _save('c5_gwa', _r(tester, _card(find.text('1.73'))));
    _save('c5_ruler', _r(tester, find.byType(GradeRuler)).inflate(6));
  });

  testWidgets('planner', (tester) async {
    final app = await createTestApp();
    await _pumpApp(tester, app);
    await _go(tester, '/planner');
    _save('c6_midterm', _r(tester, _card(find.text('Midterm Exam'))));
  });

  testWidgets('progress', (tester) async {
    final app = await createTestApp();
    await _pumpApp(tester, app);
    await _go(tester, '/progress');
    _save('c7_chart', _r(tester, _card(find.text('GWA per term'))));
    _save('c7_subjects', _r(tester, _card(find.text('This term by subject'))));
  });

  testWidgets('settings and data', (tester) async {
    final app = await createTestApp();
    await _pumpApp(tester, app);
    await _push(tester, '/settings');
    final pin = _r(tester, find.text('Set a 4-digit PIN'));
    _save('c8_pin', Rect.fromLTRB(16, pin.top - 14, _w - 16, pin.bottom + 14));
    await _push(tester, '/settings/data');
    _save('c8_backup', _r(tester, _card(find.text('Export backup'))));
    _save('c8_pdf', _r(tester, _card(find.text('Grade report (PDF)'))));
  });
}
