/// Raw events emitted by a sensor (protocol 3, docs/PROTOCOL.md). Every
/// event is final; takeoffs and landings alternate.
enum JumpEventType { takeoff, landing }

/// One takeoff or landing report. Times are on the device clock (ms since the
/// sensor booted, wraps at 2^32); `receivedAt` is the phone-side receive time.
class JumpEvent {
  const JumpEvent({
    required this.jumpId,
    required this.type,
    required this.deviceTimeMs,
    required this.receivedAt,
  });

  /// Sensor-assigned jump number (uint16, wraps); takeoff and landing of one
  /// jump share it.
  final int jumpId;
  final JumpEventType type;

  /// When the event physically happened.
  final int deviceTimeMs;
  final DateTime receivedAt;

  bool get isLanding => type == JumpEventType.landing;
}

enum ButtonPressType { short, long, doubleClick, tripleClick }

class ButtonPressEvent {
  const ButtonPressEvent({required this.type, required this.receivedAt});

  final ButtonPressType type;
  final DateTime receivedAt;
}
