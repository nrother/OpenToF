import 'chart_event.dart';
import 'jump.dart';

/// Recent jumps and chart markers, kept for [retention] (the longest chart
/// window and export range). Immutable: every change returns a new timeline.
///
/// While the chart view is paused ([frozenAt] set), data is still recorded,
/// but nothing that is still visible in the frozen window is pruned.
class Timeline {
  const Timeline({
    this.jumps = const [],
    this.events = const [],
    this.frozenAt,
  });

  static const empty = Timeline();

  /// Longest chart window offered in Settings; older entries are dropped.
  static const retention = Duration(minutes: 5);

  /// Plausible jumps, oldest first.
  final List<Jump> jumps;

  /// Chart markers, oldest first.
  final List<ChartEvent> events;

  /// Non-null while the chart view is paused: the time its window ends at.
  final DateTime? frozenAt;

  Timeline addJump(Jump jump) =>
      _pruned(jump.landedAt, jumps: [...jumps, jump]);

  Timeline addEvent(ChartEventType type, DateTime at) => _pruned(
    at,
    events: [
      ...events,
      ChartEvent(at: at, type: type),
    ],
  );

  /// Empties jumps and markers; a paused view stays paused.
  Timeline cleared() => Timeline(frozenAt: frozenAt);

  Timeline paused(DateTime at) =>
      Timeline(jumps: jumps, events: events, frozenAt: at);

  Timeline resumed() => Timeline(jumps: jumps, events: events);

  /// Jumps that landed after [from].
  List<Jump> jumpsSince(DateTime from) => [
    for (final j in jumps)
      if (j.landedAt.isAfter(from)) j,
  ];

  /// Markers after [from].
  List<ChartEvent> eventsSince(DateTime from) => [
    for (final e in events)
      if (e.at.isAfter(from)) e,
  ];

  Timeline _pruned(
    DateTime latest, {
    List<Jump>? jumps,
    List<ChartEvent>? events,
  }) {
    final cutoff = (frozenAt ?? latest).subtract(retention);
    return Timeline(
      jumps: [
        for (final j in jumps ?? this.jumps)
          if (j.landedAt.isAfter(cutoff)) j,
      ],
      events: [
        for (final e in events ?? this.events)
          if (e.at.isAfter(cutoff)) e,
      ],
      frozenAt: frozenAt,
    );
  }
}

/// True if [at] falls inside the window of length [window] ending at [now]
/// (both ends included).
bool inWindow(DateTime at, DateTime now, Duration window) =>
    !at.isBefore(now.subtract(window)) && !at.isAfter(now);
