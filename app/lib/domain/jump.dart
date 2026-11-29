/// Standard gravity used for the (beta) jump-height estimate.
const double gravity = 9.81;

/// Flight times above this are almost certainly a sensor glitch, not a real
/// jump (no human is airborne this long on a trampoline). See
/// docs/DECISIONS.md.
const double maxPlausibleFlightSeconds = 2.5;

class Jump {
  const Jump({
    required this.flightMs,
    required this.landedAt,
    this.contactMs,
    this.missedEvent = false,
  });

  /// Airborne duration in milliseconds.
  final int flightMs;

  /// Bed contact time *before* this jump's takeoff, or null if unknown
  /// (the previous landing was not received).
  final int? contactMs;

  /// Phone-side time the landing event was received.
  final DateTime landedAt;

  /// True if a jump was missed (lost events) right before this one.
  final bool missedEvent;

  double get flightSeconds => flightMs / 1000.0;

  double? get contactSeconds => contactMs == null ? null : contactMs! / 1000.0;

  /// Whole jump cycle: bed contact before the takeoff + flight, or null if
  /// the contact time is unknown.
  int? get totalMs => contactMs == null ? null : contactMs! + flightMs;

  double? get totalSeconds => totalMs == null ? null : totalMs! / 1000.0;

  /// Beta estimate: h = g·t²/8 (t = flight time), in meters.
  double get heightMeters => gravity * flightSeconds * flightSeconds / 8.0;

  /// True if the flight time is implausibly long (likely a sensor glitch).
  bool get isImplausible => flightSeconds > maxPlausibleFlightSeconds;

  /// Flight-time change to [previous] in ms (positive = longer), or null
  /// without a previous jump.
  int? flightDeltaMs(Jump? previous) =>
      previous == null ? null : flightMs - previous.flightMs;
}
