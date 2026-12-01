import 'package:flutter_test/flutter_test.dart';
import 'package:opentof_app/data/ble/ble_protocol.dart';
import 'package:opentof_app/domain/sensor_events.dart';

final t = DateTime(2026, 1, 1);

void main() {
  test('health parses PLL lock and little-endian millihertz', () {
    final health = BleProtocol.parseHealth([1, 3, 0x7D, 0x59, 6, 0])!;
    expect(health.pllLocked, isTrue);
    expect(health.pllFrequencyHz, 416.125);
    expect(health.uptimeSeconds, isNull);
    final acquiring = BleProtocol.parseHealth([1, 1, 0, 0x59, 6, 0])!;
    expect(acquiring.pllLocked, isFalse);
    expect(acquiring.pllFrequencyHz, 416);
  });

  test('health handles absent PLL, extensions and invalid prefixes', () {
    final demo = BleProtocol.parseHealth([1, 0, 0, 0, 0, 0])!;
    expect(demo.pllLocked, isNull);
    expect(demo.pllFrequencyHz, isNull);
    final extended = BleProtocol.parseHealth([
      1,
      0x83,
      0x7D,
      0x59,
      6,
      0,
      0x78,
      0x56,
      0x34,
      0x12,
      42,
    ])!;
    expect(extended.pllLocked, isTrue);
    expect(extended.pllFrequencyHz, 416.125);
    expect(extended.uptimeSeconds, 0x12345678);
    expect(BleProtocol.parseHealth([]), isNull);
    expect(BleProtocol.parseHealth([1, 3, 0, 0, 0]), isNull);
    expect(BleProtocol.parseHealth([2, 3, 0, 0, 0, 0]), isNull);
  });

  test('uptime is available without a PLL and rejects truncated values', () {
    expect(
      BleProtocol.parseHealth([1, 0, 0, 0, 0, 0, 0, 0, 0, 0])!.uptimeSeconds,
      0,
    );
    final max = BleProtocol.parseHealth([
      1,
      0,
      0,
      0,
      0,
      0,
      0xFF,
      0xFF,
      0xFF,
      0xFF,
    ])!;
    expect(max.uptimeSeconds, 0xFFFFFFFF);
    expect(max.pllLocked, isNull);
    for (var length = 7; length < 10; length++) {
      expect(
        BleProtocol.parseHealth([1, ...List.filled(length - 1, 0)]),
        isNull,
      );
    }
  });

  test('event parses the fixed little-endian protocol 3 layout', () {
    final e = BleProtocol.parseEvent([
      3, // proto
      0x34, 0x12, // jump_id 0x1234
      0x01, // landing
      0xD2, 0x04, 0x00, 0x00, // 1234 ms
    ], t)!;
    expect(e.jumpId, 0x1234);
    expect(e.type, JumpEventType.landing);
    expect(e.stage, JumpEventStage.finalized);
    expect(e.deviceTimeMs, 1234);
    expect(e.confidence, isNull);
    expect(e.reasons, 0);
    expect(e.extras, isEmpty);
    expect(e.receivedAt, t);
  });

  test('takeoff encoding round-trips through parseEvent', () {
    final bytes = BleProtocol.encodeEvent(
      jumpId: 0xFFFF,
      type: JumpEventType.takeoff,
      deviceTimeMs: 0xFFFFFFFF,
    );
    final e = BleProtocol.parseEvent(bytes, t)!;
    expect(e.jumpId, 0xFFFF);
    expect(e.type, JumpEventType.takeoff);
    expect(e.stage, JumpEventStage.finalized);
    expect(e.deviceTimeMs, 0xFFFFFFFF);
    expect(e.confidence, isNull);
    expect(e.reasons, 0);
    expect(e.extras, isEmpty);
  });

  test('malformed events are rejected', () {
    List<int> ok() => [3, 1, 0, 0, 0, 0, 0, 0];
    expect(BleProtocol.parseEvent(ok().sublist(0, 7), t), isNull);
    expect(BleProtocol.parseEvent([...ok(), 0], t), isNull);
    expect(
      BleProtocol.parseEvent([1, ...ok().sublist(1)], t),
      isNull, // old proto
    );
    final badKind = ok()..[3] = 0x02;
    expect(BleProtocol.parseEvent(badKind, t), isNull);
  });

  test('foreignProtocol names unsupported versions, not malformed data', () {
    expect(BleProtocol.foreignProtocol([1, 1, 0, 0, 0, 0, 0, 0, 255, 0]), 1);
    expect(BleProtocol.foreignProtocol([2, 1, 0, 0, 0, 0, 0, 0]), 2);
    expect(BleProtocol.foreignProtocol([3, 1, 0, 0, 0, 0, 0, 0]), isNull);
    expect(BleProtocol.foreignProtocol([]), isNull);
  });

  test('battery level 0-100 only', () {
    expect(BleProtocol.parseBattery([0]), 0);
    expect(BleProtocol.parseBattery([100]), 100);
    expect(BleProtocol.parseBattery([101]), isNull);
    expect(BleProtocol.parseBattery([]), isNull);
  });

  test('name round-trips UTF-8', () {
    const name = 'Trampolin Süd';
    expect(BleProtocol.parseName(BleProtocol.encodeName(name)), name);
    expect(BleProtocol.parseName([]), isNull);
  });

  test('parseUtf8String backs every Device Information field the same way', () {
    expect(
      BleProtocol.parseUtf8String(BleProtocol.encodeName('OpenToF')),
      'OpenToF',
    );
    expect(BleProtocol.parseUtf8String([]), isNull);
  });

  test('device information UUIDs are the Bluetooth SIG assigned numbers', () {
    expect(BleProtocol.deviceInformationService, '180a');
    expect(BleProtocol.manufacturerNameCharacteristic, '2a29');
    expect(BleProtocol.modelNumberCharacteristic, '2a24');
    expect(BleProtocol.serialNumberCharacteristic, '2a25');
    expect(BleProtocol.hardwareRevisionCharacteristic, '2a27');
    expect(BleProtocol.firmwareRevisionCharacteristic, '2a26');
    expect(BleProtocol.softwareRevisionCharacteristic, '2a28');
  });
}
