import 'package:flutter_test/flutter_test.dart';
import 'package:opentof_app/domain/jump.dart';
import 'package:opentof_app/domain/jump_assembler.dart';
import 'package:opentof_app/domain/sensor_events.dart';

final t0 = DateTime(2026, 1, 1);

JumpEvent ev(int id, JumpEventType type, int t) => JumpEvent(
  jumpId: id,
  type: type,
  deviceTimeMs: t,
  receivedAt: t0.add(Duration(milliseconds: t)),
);

JumpEvent takeoff(int id, int t) => ev(id, JumpEventType.takeoff, t);
JumpEvent landing(int id, int t) => ev(id, JumpEventType.landing, t);

/// Feeds a takeoff and a landing; returns the jump the landing completed.
Jump? jump(JumpAssembler a, int id, int takeoffMs, int landingMs) {
  expect(a.onEvent(takeoff(id, takeoffMs)), isNull);
  return a.onEvent(landing(id, landingMs));
}

void main() {
  test('a jump is complete with its landing: flight = landing - takeoff', () {
    final a = JumpAssembler();
    expect(a.onEvent(takeoff(1, 1000)), isNull);
    final j = a.onEvent(landing(1, 2150))!;
    expect(j.flightMs, 1150);
    expect(j.contactMs, isNull); // no previous landing
    expect(j.missedEvent, isFalse);
    expect(j.landedAt, t0.add(const Duration(milliseconds: 2150)));
  });

  test('contact time = takeoff - previous landing', () {
    final a = JumpAssembler();
    jump(a, 1, 1000, 2000);
    final j = jump(a, 2, 2250, 3400)!;
    expect(j.contactMs, 250);
    expect(j.flightMs, 1150);
    expect(j.missedEvent, isFalse);
  });

  test('a series of jumps keeps measuring contact and flight', () {
    final a = JumpAssembler();
    final jumps = [
      for (var i = 1; i <= 5; i++) jump(a, i, i * 1000, i * 1000 + 700)!,
    ];
    expect(jumps.map((j) => j.flightMs), everyElement(700));
    expect(jumps.first.contactMs, isNull);
    expect(jumps.skip(1).map((j) => j.contactMs), everyElement(300));
    expect(jumps.map((j) => j.missedEvent), everyElement(isFalse));
  });

  test('a jump id gap flags the next jump and drops its contact time', () {
    final a = JumpAssembler();
    jump(a, 1, 1000, 2000);
    final j = jump(a, 3, 4000, 5000)!;
    expect(j.missedEvent, isTrue);
    expect(j.contactMs, isNull); // the landing before it (id 2) is unknown
    // The jump after it is fine again.
    expect(jump(a, 4, 5200, 6000)!.missedEvent, isFalse);
  });

  test('a lost landing flags the next jump', () {
    final a = JumpAssembler();
    jump(a, 1, 1000, 2000);
    a.onEvent(takeoff(2, 2200)); // landing 2 lost
    final j = jump(a, 3, 4000, 5000)!;
    expect(j.missedEvent, isTrue);
    expect(j.contactMs, isNull);
  });

  test('a lost takeoff: the landing yields no jump and flags the next', () {
    final a = JumpAssembler();
    jump(a, 1, 1000, 2000);
    expect(a.onEvent(landing(2, 3000)), isNull); // takeoff 2 lost
    final j = jump(a, 3, 3300, 4000)!;
    expect(j.missedEvent, isTrue);
    expect(j.contactMs, 300); // landing 2 is known
  });

  test('a landing for a different id than the open takeoff is no jump', () {
    final a = JumpAssembler();
    a.onEvent(takeoff(1, 1000));
    expect(a.onEvent(landing(2, 2000)), isNull);
  });

  test('a second landing of the same id is no second jump', () {
    final a = JumpAssembler();
    jump(a, 1, 1000, 2000);
    expect(a.onEvent(landing(1, 2100)), isNull);
  });

  test('connecting mid-flight: a lone first landing is no warning', () {
    final a = JumpAssembler();
    expect(a.onEvent(landing(7, 1000)), isNull);
    final j = jump(a, 8, 1200, 2200)!;
    expect(j.missedEvent, isFalse);
    expect(j.contactMs, 200);
  });

  test('the first id after connecting never landing is no warning', () {
    final a = JumpAssembler();
    a.onEvent(takeoff(5, 1000)); // first id seen, its landing lost
    expect(jump(a, 6, 3000, 4000)!.missedEvent, isFalse);
  });

  test('a later incomplete id is a warning', () {
    final a = JumpAssembler();
    a.onEvent(landing(4, 500)); // baseline
    a.onEvent(takeoff(5, 1000)); // landing lost
    expect(jump(a, 6, 3000, 4000)!.missedEvent, isTrue);
  });

  test('a jump id far behind is a sensor restart: new baseline', () {
    final a = JumpAssembler();
    jump(a, 500, 100000, 101000);
    final j = jump(a, 1, 102000, 103000)!; // ids start over, time goes on
    expect(j.missedEvent, isFalse);
    expect(j.contactMs, isNull);
    expect(jump(a, 2, 103300, 104000)!.contactMs, 300);
  });

  test(
    'a jump id exactly 0x8000 behind is a restart, 0x7FFF ahead is a gap',
    () {
      final a = JumpAssembler();
      jump(a, 0x8000, 1000, 2000);
      expect(jump(a, 0, 3000, 4000)!.missedEvent, isFalse); // 0x8000 back
      final b = JumpAssembler();
      jump(b, 0, 1000, 2000);
      expect(jump(b, 0x7FFF, 3000, 4000)!.missedEvent, isTrue); // ahead
    },
  );

  test('a device time going backwards is a sensor restart', () {
    final a = JumpAssembler();
    jump(a, 1, 50000, 51000);
    jump(a, 2, 51200, 52000);
    // Rebooted with an id that happens to continue: no gap, no contact time.
    final j = jump(a, 3, 100, 900)!;
    expect(j.missedEvent, isFalse);
    expect(j.contactMs, isNull);
    expect(j.flightMs, 800);
  });

  test('a restart mid-jump drops the open takeoff', () {
    final a = JumpAssembler();
    jump(a, 1, 50000, 51000);
    a.onEvent(takeoff(2, 51200));
    // Rebooted: the landing of the new id 2 must not pair with the old
    // takeoff 2.
    expect(a.onEvent(landing(2, 100)), isNull);
  });

  test('an equal device time is no restart', () {
    final a = JumpAssembler();
    jump(a, 1, 1000, 2000);
    final j = jump(a, 2, 2000, 3000)!; // takeoff at the landing time
    expect(j.contactMs, 0);
    expect(j.missedEvent, isFalse);
  });

  test('jump ids and device times wrap around', () {
    final a = JumpAssembler();
    const landed = 0xFFFFFF00;
    jump(a, 0xFFFF, landed - 1000, landed);
    // Takeoff just before the 32-bit wrap, landing after it.
    final j = jump(a, 0, landed + 200, landed + 1200 - 0x100000000)!;
    expect(j.missedEvent, isFalse);
    expect(j.contactMs, 200);
    expect(j.flightMs, 1000);
  });

  test('a device time far ahead (half the range) is no restart', () {
    final a = JumpAssembler();
    jump(a, 1, 1000, 2000);
    final j = jump(a, 2, 2000 + 0x7FFFFFFF, 3000 + 0x7FFFFFFF)!;
    expect(j.contactMs, 0x7FFFFFFF);
  });

  test('reset forgets the baseline and the open takeoff', () {
    final a = JumpAssembler();
    jump(a, 1, 1000, 2000);
    a.onEvent(takeoff(2, 2200));
    a.reset();
    expect(a.onEvent(landing(2, 3000)), isNull); // takeoff 2 forgotten
    final b = JumpAssembler();
    jump(b, 1, 1000, 2000);
    b.reset();
    final j = jump(b, 9, 4000, 5000)!; // no gap to id 1 any more
    expect(j.missedEvent, isFalse);
    expect(j.contactMs, isNull);
  });
}
