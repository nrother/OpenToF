import 'package:flutter_test/flutter_test.dart';
import 'package:opentof_app/domain/battery_estimator.dart';
import 'package:opentof_app/domain/chart_event.dart';
import 'package:opentof_app/domain/csv_exporter.dart';
import 'package:opentof_app/domain/jump.dart';
import 'package:opentof_app/domain/routine.dart';

final t0 = DateTime(2026, 1, 1, 12);

void main() {
  group('CsvExporter', () {
    test('rows, empty unknown contact and missed flag, no footer', () {
      final state = RoutineState(
        phase: RoutinePhase.complete,
        jumps: [
          Jump(flightMs: 1200, contactMs: 200, landedAt: t0),
          Jump(flightMs: 1500, landedAt: t0, missedEvent: true),
        ],
      );
      final csv = CsvExporter.build(state).split('\r\n');
      expect(
        csv[0],
        'jump,flight_time_s,contact_time_s,total_time_s,height_m_beta,'
        'missed_event',
      );
      expect(csv[1], '1,1.200,0.200,1.400,1.766,0');
      expect(csv[2], '2,1.500,,,2.759,1');
      expect(csv[3], ''); // trailing CRLF
    });

    test('routine start/stop markers interleave with jumps by time', () {
      final jumps = [
        Jump(flightMs: 1200, landedAt: t0.add(const Duration(seconds: 1))),
        Jump(flightMs: 1000, landedAt: t0.add(const Duration(seconds: 3))),
      ];
      final events = [
        ChartEvent(at: t0, type: ChartEventType.routineStarted),
        ChartEvent(
          at: t0.add(const Duration(seconds: 4)),
          type: ChartEventType.routineStopped,
        ),
        // Non-routine events are ignored in the export.
        ChartEvent(
          at: t0.add(const Duration(seconds: 2)),
          type: ChartEventType.disconnected,
        ),
      ];
      final csv = CsvExporter.buildJumps(jumps, events: events).split('\r\n');
      expect(csv[1], 'routine_start,,,,,');
      expect(csv[2], '1,1.200,,,1.766,0');
      expect(csv[3], '2,1.000,,,1.226,0');
      expect(csv[4], 'routine_stop,,,,,');
      expect(csv[5], ''); // trailing CRLF
    });

    test('a marker at the same time as a jump stays in list order', () {
      final jumps = [
        for (var i = 0; i < 40; i++)
          Jump(
            flightMs: 1000 + i,
            landedAt: t0.add(Duration(seconds: i)),
          ),
      ];
      final events = [
        ChartEvent(
          at: t0.add(const Duration(seconds: 20)),
          type: ChartEventType.routineStopped,
        ),
      ];
      final csv = CsvExporter.buildJumps(jumps, events: events).split('\r\n');
      expect(csv[21], startsWith('21,1.020,'));
      expect(csv[22], 'routine_stop,,,,,');
      expect(csv[23], startsWith('22,1.021,'));
      expect(csv, hasLength(1 + 40 + 1 + 1));
    });

    test('an empty export is the header only', () {
      expect(
        CsvExporter.buildJumps(const []),
        '${CsvExporter.columns.join(',')}\r\n',
      );
    });

    test('file name is timestamped', () {
      expect(
        CsvExporter.fileName(DateTime(2026, 3, 4, 5, 6, 7)),
        'opentof_routine_20260304_050607.csv',
      );
      expect(
        CsvExporter.fileName(DateTime(2026, 11, 28, 15, 16, 17), kind: 'jumps'),
        'opentof_jumps_20261128_151617.csv',
      );
    });
  });

  group('BatteryEstimator', () {
    test('null with fewer than 2 readings or too short a span', () {
      final b = BatteryEstimator();
      expect(b.remaining(), isNull);
      b.add(t0, 90);
      expect(b.remaining(), isNull);
      b.add(t0.add(const Duration(minutes: 1)), 89);
      expect(b.remaining(), isNull);
    });

    test('extrapolates a steady drain', () {
      // 10 % per hour, currently at 50 % -> 5 h left.
      final b = BatteryEstimator();
      b.add(t0, 60);
      b.add(t0.add(const Duration(hours: 1)), 50);
      expect(b.remaining()!.inMinutes, closeTo(300, 1));
    });

    test('least-squares slope over more than two readings', () {
      // 60, 58, 50 % at 0, 1, 2 h: slope -5 %/h, 50 % left -> 10 h.
      final b = BatteryEstimator();
      b.add(t0, 60);
      b.add(t0.add(const Duration(hours: 1)), 58);
      b.add(t0.add(const Duration(hours: 2)), 50);
      expect(b.remaining(), const Duration(hours: 10));
    });

    test('null until the level has dropped by minDrop', () {
      final b = BatteryEstimator(minDrop: 5);
      b.add(t0, 60);
      b.add(t0.add(const Duration(hours: 1)), 56);
      expect(b.remaining(), isNull);
      b.add(t0.add(const Duration(hours: 2)), 55);
      expect(b.remaining(), isNotNull);
    });

    test('null when level is flat', () {
      final b = BatteryEstimator();
      b.add(t0, 80);
      b.add(t0.add(const Duration(hours: 1)), 80);
      expect(b.remaining(), isNull);
    });

    test('rising level (charging) clears history', () {
      final b = BatteryEstimator();
      b.add(t0, 60);
      b.add(t0.add(const Duration(hours: 1)), 50);
      b.add(t0.add(const Duration(hours: 2)), 70);
      expect(b.readings.length, 1);
      expect(b.remaining(), isNull);
    });

    test('caps stored readings', () {
      final b = BatteryEstimator(maxReadings: 3);
      for (var i = 0; i < 10; i++) {
        b.add(t0.add(Duration(minutes: i)), 90);
      }
      expect(b.readings.length, 3);
    });
  });
}
