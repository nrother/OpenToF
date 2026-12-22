import '../data/sensor/sensor.dart';
import '../domain/jump.dart';
import '../domain/routine.dart';
import '../domain/sensor_health.dart';
import '../domain/timeline.dart';
import '../domain/sensor_events.dart';

/// Marks "not passed" in [SessionState.copyWith], so nullable fields can be
/// set to null explicitly.
const Object _keep = Object();

/// Everything the UI shows about the paired sensor's session.
class SessionState {
  const SessionState({
    this.connection = SensorConnectionState.disconnected,
    this.batteryLevel,
    this.batteryRemaining,
    this.lastJump,
    this.previousJump,
    this.timeline = Timeline.empty,
    this.routine = RoutineState.idle,
    this.deviceName,
    this.deviceInfo,
    this.protocolMismatch = false,
    this.health,
    this.buttonPress,
  });

  final SensorConnectionState connection;
  final int? batteryLevel;

  /// Estimated battery time left; null while unknown.
  final Duration? batteryRemaining;

  /// The last plausible jump.
  final Jump? lastJump;

  /// The plausible jump before [lastJump] (for the flight-time change).
  final Jump? previousJump;

  /// Recent jumps and chart markers.
  final Timeline timeline;

  final RoutineState routine;
  final String? deviceName;

  /// Device Information Service fields, re-read on every connection. Null
  /// until the first successful read.
  final DeviceInfo? deviceInfo;

  /// The connected sensor sends events in a protocol version this app does
  /// not understand. Cleared on disconnect or when a supported event arrives.
  final bool protocolMismatch;

  /// Latest device health while connected; null otherwise (or if the
  /// firmware does not publish it).
  final SensorHealth? health;

  /// Most recent physical button press reported by the sensor.
  final ButtonPressEvent? buttonPress;

  bool get isConnected => connection == SensorConnectionState.connected;

  /// Flight-time change of [lastJump] in ms, or null without a previous jump.
  int? get lastFlightDeltaMs => lastJump?.flightDeltaMs(previousJump);

  SessionState copyWith({
    SensorConnectionState? connection,
    Object? batteryLevel = _keep,
    Object? batteryRemaining = _keep,
    Object? lastJump = _keep,
    Object? previousJump = _keep,
    Timeline? timeline,
    RoutineState? routine,
    Object? deviceName = _keep,
    Object? deviceInfo = _keep,
    bool? protocolMismatch,
    Object? health = _keep,
    ButtonPressEvent? buttonPress,
  }) {
    T? pick<T>(Object? v, T? current) =>
        identical(v, _keep) ? current : v as T?;
    return SessionState(
      connection: connection ?? this.connection,
      batteryLevel: pick(batteryLevel, this.batteryLevel),
      batteryRemaining: pick(batteryRemaining, this.batteryRemaining),
      lastJump: pick(lastJump, this.lastJump),
      previousJump: pick(previousJump, this.previousJump),
      timeline: timeline ?? this.timeline,
      routine: routine ?? this.routine,
      deviceName: pick(deviceName, this.deviceName),
      deviceInfo: pick(deviceInfo, this.deviceInfo),
      protocolMismatch: protocolMismatch ?? this.protocolMismatch,
      health: pick(health, this.health),
      buttonPress: buttonPress ?? this.buttonPress,
    );
  }
}
