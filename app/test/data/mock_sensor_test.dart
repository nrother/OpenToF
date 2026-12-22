import 'package:flutter_test/flutter_test.dart';
import 'package:opentof_app/data/sensor/mock_sensor.dart';
import 'package:opentof_app/data/sensor/sensor.dart';
import 'package:opentof_app/domain/jump.dart';
import 'package:opentof_app/domain/jump_assembler.dart';
import 'package:opentof_app/domain/sensor_events.dart';

void main() {
  late MockSensor s;
  late List<JumpEvent> events;

  setUp(() async {
    s = MockSensor();
    events = [];
    s.events.listen(events.add);
    await s.connect();
  });

  tearDown(() => s.close());

  Future<Jump?> feedAll(JumpAssembler a) async {
    await Future<void>.delayed(Duration.zero);
    Jump? last;
    for (final e in events) {
      last = a.onEvent(e) ?? last;
    }
    events.clear();
    return last;
  }

  test('connect reports connected', () {
    expect(s.currentConnectionState, SensorConnectionState.connected);
  });

  test('emitJump sends a takeoff and a landing sharing a jump id', () async {
    s.emitJump(flightMs: 1234);
    await Future<void>.delayed(Duration.zero);
    expect(events.map((e) => e.type), [
      JumpEventType.takeoff,
      JumpEventType.landing,
    ]);
    expect(events.map((e) => e.jumpId).toSet(), {1});
    expect(events[1].deviceTimeMs - events[0].deviceTimeMs, 1234);
  });

  test('button press events are emitted while connected', () async {
    final presses = <ButtonPressEvent>[];
    s.buttonPresses.listen(presses.add);
    s.emitButtonPress(ButtonPressType.long);
    await Future<void>.delayed(Duration.zero);
    expect(presses.map((press) => press.type), [ButtonPressType.long]);
  });

  test('contact time is measured from the previous landing', () async {
    final a = JumpAssembler();
    s.emitJump();
    s.emitJump(flightMs: 1100, contactMs: 230);
    final j = (await feedAll(a))!;
    expect(j.flightMs, 1100);
    expect(j.contactMs, 230);
  });

  test('events while disconnected are lost and show up as a gap', () async {
    final a = JumpAssembler();
    s.emitJump();
    expect((await feedAll(a))!.missedEvent, isFalse);

    s.simulateDisconnect();
    s.emitJump(); // lost
    s.simulateReconnect();
    s.emitJump();
    expect((await feedAll(a))!.missedEvent, isTrue);
  });

  test('dropNextJump skips a jump id', () async {
    s.emitJump();
    s.dropNextJump();
    s.emitJump();
    await Future<void>.delayed(Duration.zero);
    expect(events.map((e) => e.jumpId), [1, 1, 3, 3]);
  });

  test(
    'bouncing alternates takeoffs and landings in step with the clock',
    () async {
      final a = JumpAssembler();
      s.startBouncing();
      await Future<void>.delayed(const Duration(seconds: 6));
      s.stopBouncing();
      await Future<void>.delayed(Duration.zero);
      expect(events.length, greaterThanOrEqualTo(4));
      for (var i = 0; i < events.length; i++) {
        expect(events[i].isLanding, i.isOdd);
      }
      final jumps = [
        for (final e in [...events]) ?a.onEvent(e),
      ];
      expect(jumps, isNotEmpty);
      expect(jumps.map((j) => j.missedEvent), everyElement(isFalse));
      for (final j in jumps) {
        expect(j.flightMs, inInclusiveRange(1000, 1700));
      }
      // Device time stays in step with the phone's receive time.
      final first = events.first;
      for (final e in events) {
        final device = e.deviceTimeMs - first.deviceTimeMs;
        final phone = e.receivedAt.difference(first.receivedAt).inMilliseconds;
        expect((device - phone).abs(), lessThan(50));
      }
    },
  );

  test('battery level is emitted on connect and on change', () async {
    final levels = <int>[];
    s.batteryLevel.listen(levels.add);
    s.setBatteryLevel(55);
    await Future<void>.delayed(Duration.zero);
    expect(levels, [55]);
  });

  test('name can be read and written', () async {
    await s.writeName('Gym A');
    expect(await s.readName(), 'Gym A');
  });

  test('device info returns fixed placeholder values', () async {
    final info = await s.readDeviceInfo();
    expect(info.isEmpty, isFalse);
    expect(info.manufacturerName, 'OpenToF');
    expect(info.modelNumber, isNotNull);
    expect(info.serialNumber, isNotNull);
    expect(info.hardwareRevision, isNotNull);
    expect(info.firmwareRevision, isNotNull);
    expect(info.softwareRevision, isNotNull);
  });

  test('restart starts over: jump ids begin at 1 again', () async {
    s.emitJump();
    s.emitJump();
    s.restart();
    events.clear();
    s.emitJump();
    await Future<void>.delayed(Duration.zero);
    expect(events.first.jumpId, 1);
  });
}
