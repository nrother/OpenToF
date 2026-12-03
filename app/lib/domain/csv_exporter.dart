import 'chart_event.dart';
import 'jump.dart';
import 'routine.dart';

/// Builds the jump CSV (a routine, or any list of jumps). Units: seconds and
/// meters with 3 decimals, '.' decimal separator, CRLF line ends; contact and
/// total time are empty when unknown. [events] (used for time-range exports)
/// adds `routine_start`/`routine_stop` marker rows, interleaved by time with
/// the jump rows.
class CsvExporter {
  static const columns = [
    'jump',
    'flight_time_s',
    'contact_time_s',
    'total_time_s',
    'height_m_beta',
    'missed_event',
  ];

  static String build(RoutineState routine) => buildJumps(routine.jumps);

  static String buildJumps(
    List<Jump> jumps, {
    List<ChartEvent> events = const [],
  }) {
    final timedRows = <(DateTime, List<String>)>[
      for (var i = 0; i < jumps.length; i++)
        (jumps[i].landedAt, _jumpRow(jumps[i], i + 1)),
      for (final e in events)
        if (_markerName(e.type) case final name?) (e.at, _markerRow(name)),
    ];
    // List.sort is not stable: break ties by list position, so a marker at
    // the same time as a jump stays after it.
    final order = [for (var i = 0; i < timedRows.length; i++) i]
      ..sort((a, b) {
        final byTime = timedRows[a].$1.compareTo(timedRows[b].$1);
        return byTime != 0 ? byTime : a - b;
      });
    final rows = [columns, for (final i in order) timedRows[i].$2];
    return rows.map((r) => '${r.join(',')}\r\n').join();
  }

  static List<String> _jumpRow(Jump j, int number) => [
    '$number',
    j.flightSeconds.toStringAsFixed(3),
    j.contactSeconds?.toStringAsFixed(3) ?? '',
    j.totalSeconds?.toStringAsFixed(3) ?? '',
    j.heightMeters.toStringAsFixed(3),
    j.missedEvent ? '1' : '0',
  ];

  static String? _markerName(ChartEventType type) => switch (type) {
    ChartEventType.routineStarted => 'routine_start',
    ChartEventType.routineStopped => 'routine_stop',
    _ => null,
  };

  static List<String> _markerRow(String name) => [
    name,
    for (var i = 1; i < columns.length; i++) '',
  ];

  /// `opentof_routine_…csv` for a routine, `opentof_jumps_…csv` otherwise.
  static String fileName(DateTime now, {String kind = 'routine'}) {
    String two(int v) => v.toString().padLeft(2, '0');
    return 'opentof_${kind}_${now.year}${two(now.month)}${two(now.day)}'
        '_${two(now.hour)}${two(now.minute)}${two(now.second)}.csv';
  }
}
