import 'package:flutter_test/flutter_test.dart';
import 'package:opentof_app/data/sensor/sensor.dart';
import 'package:opentof_app/domain/jump.dart';
import 'package:opentof_app/domain/routine.dart';
import 'package:opentof_app/domain/sensor_health.dart';
import 'package:opentof_app/domain/timeline.dart';
import 'package:opentof_app/state/session_state.dart';

final t0 = DateTime(2026, 1, 1, 12);
final j1 = Jump(flightMs: 1000, landedAt: t0);
final j2 = Jump(flightMs: 1012, landedAt: t0);
const health = SensorHealth(pllLocked: true, pllFrequencyHz: 416);
const info = DeviceInfo(firmwareRevision: '0.8.0');
final timeline = const Timeline().addJump(j1);
const routine = RoutineState(phase: RoutinePhase.running);

final full = SessionState(
  connection: SensorConnectionState.connected,
  batteryLevel: 50,
  batteryRemaining: const Duration(hours: 2),
  lastJump: j2,
  previousJump: j1,
  timeline: timeline,
  routine: routine,
  deviceName: 'Gym',
  deviceInfo: info,
  protocolMismatch: true,
  health: health,
);

List<Object?> fields(SessionState s) => [
  s.connection,
  s.batteryLevel,
  s.batteryRemaining,
  s.lastJump,
  s.previousJump,
  s.timeline,
  s.routine,
  s.deviceName,
  s.deviceInfo,
  s.protocolMismatch,
  s.health,
];

void main() {
  test('copyWith without arguments keeps every field', () {
    expect(fields(full.copyWith()), fields(full));
  });

  test('copyWith sets every field', () {
    final s = const SessionState().copyWith(
      connection: SensorConnectionState.connected,
      batteryLevel: 50,
      batteryRemaining: const Duration(hours: 2),
      lastJump: j2,
      previousJump: j1,
      timeline: timeline,
      routine: routine,
      deviceName: 'Gym',
      deviceInfo: info,
      protocolMismatch: true,
      health: health,
    );
    expect(fields(s), fields(full));
  });

  test('nullable fields can be cleared explicitly', () {
    final s = full.copyWith(
      batteryLevel: null,
      batteryRemaining: null,
      lastJump: null,
      previousJump: null,
      deviceName: null,
      deviceInfo: null,
      health: null,
    );
    expect(fields(s), [
      SensorConnectionState.connected,
      null,
      null,
      null,
      null,
      timeline,
      routine,
      null,
      null,
      true,
      null,
    ]);
  });

  test('defaults', () {
    const s = SessionState();
    expect(s.connection, SensorConnectionState.disconnected);
    expect(s.isConnected, isFalse);
    expect(s.protocolMismatch, isFalse);
    expect(s.timeline.jumps, isEmpty);
    expect(s.routine.phase, RoutinePhase.idle);
    expect(s.lastFlightDeltaMs, isNull);
  });

  test('isConnected only when connected', () {
    for (final c in SensorConnectionState.values) {
      expect(
        SessionState(connection: c).isConnected,
        c == SensorConnectionState.connected,
      );
    }
  });

  test('flight delta of the last jump', () {
    expect(full.lastFlightDeltaMs, 12);
    expect(full.copyWith(previousJump: null).lastFlightDeltaMs, isNull);
    expect(full.copyWith(lastJump: null).lastFlightDeltaMs, isNull);
    expect(j1.flightDeltaMs(j2), -12);
    expect(j1.flightDeltaMs(j1), 0);
  });
}
