import 'jump.dart';
import 'sensor_events.dart';

/// Combines takeoff/landing events (protocol 3) into [Jump]s.
///
/// - A jump is complete with its landing, provided its takeoff (same jump id)
///   is known. Flight time = landing - takeoff; contact time = takeoff -
///   landing of the previous jump id (unknown if that landing is missing).
/// - Missed jumps: a gap in the jump ids, or a previous jump id that never
///   became a complete jump, flags the next jump. The first id after a
///   (re)start has no baseline and is never flagged, nor does its being
///   incomplete flag the next one.
/// - Sensor restart: an id far behind the last one (≥ 0x8000 back, modulo
///   2¹⁶) or an event time lower than the last one. Both start a new
///   baseline without a warning; the first takeoff after it has no contact
///   time. Call [reset] to forget everything by hand.
class JumpAssembler {
  static const _idMask = 0xFFFF;
  static const _timeMask = 0xFFFFFFFF;

  int? _lastId;
  int? _lastTimeMs;

  /// The open jump: its takeoff arrived, its landing not yet.
  int? _takeoffId;
  int _takeoffMs = 0;
  bool _takeoffMissed = false;

  /// The last landing (id and device time), for the next contact time.
  int? _landingId;
  int _landingMs = 0;

  /// Whether the last id seen (after a baseline) became a complete jump.
  bool _lastComplete = true;

  /// Feeds one event; returns the jump it completed, if any.
  Jump? onEvent(JumpEvent e) {
    if (_isRestart(e)) reset();
    _lastTimeMs = e.deviceTimeMs;

    final isNewId = e.jumpId != _lastId;
    var missed = false;
    if (isNewId) {
      final last = _lastId;
      if (last != null) {
        final step = (e.jumpId - last) & _idMask;
        missed = step > 1 || !_lastComplete;
      }
      _lastId = e.jumpId;
      _lastComplete = last == null; // no baseline: never counts as missed
    }

    if (!e.isLanding) {
      _takeoffId = e.jumpId;
      _takeoffMs = e.deviceTimeMs;
      _takeoffMissed = isNewId ? missed : _takeoffMissed;
      return null;
    }

    final takeoffMs = _takeoffMs;
    final hasTakeoff = _takeoffId == e.jumpId;
    final previousLanding = (e.jumpId - 1) & _idMask == _landingId
        ? _landingMs
        : null;
    _takeoffId = null;
    _landingId = e.jumpId;
    _landingMs = e.deviceTimeMs;
    if (!hasTakeoff) return null; // takeoff lost: no flight time
    _lastComplete = true;
    return Jump(
      flightMs: (e.deviceTimeMs - takeoffMs) & _timeMask,
      contactMs: previousLanding == null
          ? null
          : (takeoffMs - previousLanding) & _timeMask,
      landedAt: e.receivedAt,
      missedEvent: _takeoffMissed,
    );
  }

  bool _isRestart(JumpEvent e) {
    final lastTime = _lastTimeMs;
    final lastId = _lastId;
    if (lastTime == null || lastId == null) return false;
    // Modular distances backwards; a 32-bit time wrap is forward in time.
    final timeBack = (lastTime - e.deviceTimeMs) & _timeMask;
    final idBack = (lastId - e.jumpId) & _idMask;
    return (timeBack != 0 && timeBack < 0x80000000) ||
        (idBack != 0 && idBack <= 0x8000);
  }

  /// Forget all jumps (e.g. the sensor restarted or a different sensor).
  void reset() {
    _lastId = null;
    _lastTimeMs = null;
    _takeoffId = null;
    _takeoffMissed = false;
    _landingId = null;
    _lastComplete = true;
  }
}
