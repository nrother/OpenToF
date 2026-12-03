import 'package:flutter_test/flutter_test.dart';
import 'package:opentof_app/domain/chart_event.dart';
import 'package:opentof_app/domain/jump.dart';
import 'package:opentof_app/domain/timeline.dart';

final t0 = DateTime(2026, 1, 1, 12);
DateTime at(int seconds) => t0.add(Duration(seconds: seconds));
Jump jumpAt(int seconds) => Jump(flightMs: 1000, landedAt: at(seconds));

void main() {
  test('empty by default', () {
    expect(Timeline.empty.jumps, isEmpty);
    expect(Timeline.empty.events, isEmpty);
    expect(Timeline.empty.frozenAt, isNull);
    expect(Timeline.retention, const Duration(minutes: 5));
  });

  test('jumps and events are appended in order and the original is kept', () {
    const t = Timeline();
    final a = t.addJump(jumpAt(1));
    final b = a.addEvent(ChartEventType.connected, at(2)).addJump(jumpAt(3));
    expect(t.jumps, isEmpty);
    expect(a.jumps.map((j) => j.landedAt), [at(1)]);
    expect(b.jumps.map((j) => j.landedAt), [at(1), at(3)]);
    expect(b.events.single.type, ChartEventType.connected);
    expect(b.events.single.at, at(2));
  });

  test('entries older than the retention are pruned, both lists', () {
    var t = const Timeline()
        .addJump(jumpAt(0))
        .addEvent(ChartEventType.connected, at(0))
        .addJump(jumpAt(1));
    t = t.addJump(jumpAt(300)); // 0 is exactly 5 min back: dropped
    expect(t.jumps.map((j) => j.landedAt), [at(1), at(300)]);
    expect(t.events, isEmpty);
    t = t.addEvent(ChartEventType.disconnected, at(301)); // events prune too
    expect(t.jumps.map((j) => j.landedAt), [at(300)]);
  });

  test('while paused, pruning is measured from the frozen time', () {
    var t = const Timeline().addJump(jumpAt(0)).paused(at(10));
    expect(t.frozenAt, at(10));
    t = t.addJump(jumpAt(305)); // 305 - 300 = 5 > 0, but frozen: 10 - 300 < 0
    expect(t.jumps, hasLength(2));
    expect(t.frozenAt, at(10));
    t = t.resumed();
    expect(t.frozenAt, isNull);
    expect(t.jumps, hasLength(2)); // resuming itself prunes nothing
    t = t.addJump(jumpAt(306));
    expect(t.jumps.map((j) => j.landedAt), [at(305), at(306)]);
  });

  test('cleared empties everything but keeps the pause', () {
    final t = const Timeline()
        .addJump(jumpAt(1))
        .addEvent(ChartEventType.routineStarted, at(1))
        .paused(at(2))
        .cleared();
    expect(t.jumps, isEmpty);
    expect(t.events, isEmpty);
    expect(t.frozenAt, at(2));
    expect(const Timeline().cleared().frozenAt, isNull);
  });

  test('pausing and resuming keep the data', () {
    final t = const Timeline()
        .addJump(jumpAt(1))
        .addEvent(ChartEventType.routineStarted, at(1));
    for (final u in [t.paused(at(5)), t.paused(at(5)).resumed()]) {
      expect(u.jumps, hasLength(1));
      expect(u.events, hasLength(1));
    }
  });

  test('jumpsSince / eventsSince are strictly after the given time', () {
    final t = const Timeline()
        .addJump(jumpAt(1))
        .addJump(jumpAt(2))
        .addEvent(ChartEventType.routineStarted, at(1))
        .addEvent(ChartEventType.routineStopped, at(2));
    expect(t.jumpsSince(at(1)).map((j) => j.landedAt), [at(2)]);
    expect(t.jumpsSince(at(0)), hasLength(2));
    expect(t.jumpsSince(at(2)), isEmpty);
    expect(t.eventsSince(at(1)).map((e) => e.type), [
      ChartEventType.routineStopped,
    ]);
    expect(t.eventsSince(at(0)), hasLength(2));
    expect(t.eventsSince(at(2)), isEmpty);
  });

  test('inWindow includes both ends only', () {
    const w = Duration(seconds: 30);
    expect(inWindow(at(0), at(30), w), isTrue);
    expect(inWindow(at(30), at(30), w), isTrue);
    expect(inWindow(at(15), at(30), w), isTrue);
    expect(inWindow(at(-1), at(30), w), isFalse);
    expect(inWindow(at(31), at(30), w), isFalse);
  });
}
