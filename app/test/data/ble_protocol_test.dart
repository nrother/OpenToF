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

  test('event parses the little-endian layout', () {
    final e = BleProtocol.parseEvent([
      3, // proto
      0x34, 0x12, // jump_id 0x1234
      0x01, // landing
      0xD2, 0x04, 0x01, 0x80, // 0x800104D2 ms
    ], t)!;
    expect(e.jumpId, 0x1234);
    expect(e.type, JumpEventType.landing);
    expect(e.deviceTimeMs, 0x800104D2);
    expect(e.receivedAt, t);
  });

  test('kind 0 is a takeoff, 1 a landing; other values are rejected', () {
    JumpEventType? type(int kind) =>
        BleProtocol.parseEvent([3, 1, 0, kind, 0, 0, 0, 0], t)?.type;
    expect(type(0x00), JumpEventType.takeoff);
    expect(type(0x01), JumpEventType.landing);
    expect(type(0x02), isNull);
    expect(type(0x03), isNull);
    expect(type(0xFF), isNull);
  });

  test('encodeEvent round-trips through parseEvent', () {
    for (final type in JumpEventType.values) {
      final bytes = BleProtocol.encodeEvent(
        jumpId: 0xFFFF,
        type: type,
        deviceTimeMs: 0xFFFFFFFF,
      );
      expect(bytes, hasLength(BleProtocol.eventLength));
      expect(bytes[0], BleProtocol.protocolVersion);
      final e = BleProtocol.parseEvent(bytes, t)!;
      expect(e.jumpId, 0xFFFF);
      expect(e.type, type);
      expect(e.deviceTimeMs, 0xFFFFFFFF);
    }
    // Out-of-range values are masked, not spilled into other fields.
    final e = BleProtocol.parseEvent(
      BleProtocol.encodeEvent(
        jumpId: 0x10002,
        type: JumpEventType.landing,
        deviceTimeMs: 0x100000005,
      ),
      t,
    )!;
    expect(e.jumpId, 2);
    expect(e.deviceTimeMs, 5);
  });

  test('malformed events are rejected', () {
    List<int> ok() => [3, 1, 0, 0, 0, 0, 0, 0];
    expect(BleProtocol.parseEvent(ok(), t), isNotNull);
    expect(BleProtocol.parseEvent(ok().sublist(0, 7), t), isNull);
    expect(BleProtocol.parseEvent([...ok(), 0], t), isNull);
    expect(BleProtocol.parseEvent([], t), isNull);
    // Protocol 2 events (10+ bytes) and other versions.
    expect(BleProtocol.parseEvent([2, 1, 0, 3, 0, 0, 0, 0, 255, 0], t), isNull);
    expect(BleProtocol.parseEvent([2, ...ok().sublist(1)], t), isNull);
    expect(BleProtocol.parseEvent([4, ...ok().sublist(1)], t), isNull);
  });

  test('foreignProtocol names a rejected proto byte, not malformed data', () {
    expect(BleProtocol.foreignProtocol([2, 1, 0, 0, 0, 0, 0, 0, 255, 0]), 2);
    expect(BleProtocol.foreignProtocol([4]), 4);
    expect(BleProtocol.foreignProtocol([3, 1, 0, 0, 0, 0, 0, 0]), isNull);
    expect(BleProtocol.foreignProtocol([3]), isNull);
    expect(BleProtocol.foreignProtocol([]), isNull);
  });

  test('button gesture notifications use the assigned wire values', () {
    const gestures = {
      0: ButtonPressType.short,
      1: ButtonPressType.long,
      2: ButtonPressType.doubleClick,
      3: ButtonPressType.tripleClick,
    };
    for (final entry in gestures.entries) {
      final press = BleProtocol.parseButtonPress([entry.key], t)!;
      expect(press.type, entry.value);
      expect(press.receivedAt, t);
      expect(BleProtocol.encodeButtonPress(entry.value), [entry.key]);
    }

    expect(BleProtocol.parseButtonPress([], t), isNull);
    expect(BleProtocol.parseButtonPress([-1], t), isNull);
    expect(BleProtocol.parseButtonPress([4], t), isNull);
    expect(BleProtocol.parseButtonPress([0, 1], t), isNull);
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

  test('OpenToF UUIDs match PROTOCOL.md and the firmware (BleUuids.h)', () {
    expect(BleProtocol.jumpService, '6f70656e-546f-4600-0001-000000000000');
    expect(
      BleProtocol.nameCharacteristic,
      '6f70656e-546f-4600-0004-000000000000',
    );
    expect(
      BleProtocol.eventCharacteristic,
      '6f70656e-546f-4600-0005-000000000000',
    );
    expect(
      BleProtocol.healthCharacteristic,
      '6f70656e-546f-4600-000b-000000000000',
    );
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
