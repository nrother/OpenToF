import 'package:flutter/material.dart';

import '../../domain/jump.dart';
import '../../domain/routine.dart';
import '../../l10n/app_localizations.dart';
import '../format.dart';
import '../widgets/info_widgets.dart';

/// Status banner + jump table (one row per target jump) + running total for a routine
/// (running, complete or cancelled). Optional columns: flight-time change,
/// time on bed and total jump time; with the time columns the units move into
/// the headers so the table still fits a phone.
class RoutinePanel extends StatelessWidget {
  const RoutinePanel({
    super.key,
    required this.routine,
    this.showContact = false,
    this.showTotal = false,
    this.showDelta = false,
  });

  final RoutineState routine;
  final bool showContact;
  final bool showTotal;

  /// Flight-time change to the previous jump (for #1: the one before Start),
  /// in ms.
  final bool showDelta;

  bool get _compact => showContact || showTotal;

  int get _columns =>
      3 + (showContact ? 1 : 0) + (showTotal ? 1 : 0) + (showDelta ? 1 : 0);

  /// Seconds cell text: with unit normally, bare number in compact mode.
  String _secs(BuildContext context, AppLocalizations l, double? v) {
    if (v == null) return '–';
    final n = formatSecondsValue(context, v);
    return _compact ? n : l.seconds(n);
  }

  String _secsHeader(AppLocalizations l, String label) =>
      _compact ? l.columnSeconds(label) : label;

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;

    final (String status, Color color) = switch (routine.phase) {
      RoutinePhase.running when routine.paused => (
        l.routinePaused,
        scheme.error,
      ),
      RoutinePhase.running => (
        // The jump in progress (the highlighted row), not the ones done.
        l.routineRunning(routine.jumps.length + 1, routine.targetJumps),
        scheme.primary,
      ),
      RoutinePhase.complete => (l.routineComplete, Colors.green.shade700),
      RoutinePhase.cancelled => (
        routine.cancelReason == CancelReason.inactivity
            ? l.routineCancelledInactivity
            : l.routineCancelledUser,
        scheme.error,
      ),
      RoutinePhase.idle => ('', scheme.onSurface),
    };

    final headerStyle = theme.textTheme.labelMedium?.copyWith(
      color: scheme.onSurfaceVariant,
    );
    final mono = theme.textTheme.bodyLarge?.copyWith(
      fontFeatures: const [FontFeature.tabularFigures()],
    );

    TableRow row(List<Widget> cells, {Color? background}) => TableRow(
      decoration: background == null ? null : BoxDecoration(color: background),
      children: [
        for (final c in cells)
          Padding(
            padding: EdgeInsets.symmetric(
              vertical: 5,
              horizontal: _compact ? 4 : 8,
            ),
            child: c,
          ),
      ],
    );

    final rows = <TableRow>[
      row([
        Text(l.tableJump, style: headerStyle),
        Text(
          _secsHeader(l, l.tableFlight),
          style: headerStyle,
          textAlign: TextAlign.end,
        ),
        if (showDelta)
          Text(
            _compact ? l.columnMilliseconds(l.deltaLabel) : l.deltaLabel,
            style: headerStyle,
            textAlign: TextAlign.end,
          ),
        if (showContact)
          Text(
            _secsHeader(l, l.contactLabel),
            style: headerStyle,
            textAlign: TextAlign.end,
          ),
        if (showTotal)
          Text(
            _secsHeader(l, l.totalTimeLabel),
            style: headerStyle,
            textAlign: TextAlign.end,
          ),
        Wrap(
          alignment: WrapAlignment.end,
          crossAxisAlignment: WrapCrossAlignment.center,
          spacing: 4,
          children: [
            Text(l.tableHeight, style: headerStyle),
            const BetaTag(),
          ],
        ),
      ]),
      for (var i = 0; i < routine.targetJumps; i++)
        _jumpRow(context, i, row, mono, l),
      row([
        Text(l.tableTotal, style: mono?.copyWith(fontWeight: FontWeight.bold)),
        Text(
          _secs(context, l, routine.totalFlightSeconds),
          style: mono?.copyWith(fontWeight: FontWeight.bold),
          textAlign: TextAlign.end,
        ),
        if (showDelta) const SizedBox.shrink(),
        if (showContact) const SizedBox.shrink(),
        if (showTotal) const SizedBox.shrink(),
        const SizedBox.shrink(),
      ], background: scheme.surfaceContainerHighest),
    ];

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Text(l.routineTitle, style: theme.textTheme.titleMedium),
                const Spacer(),
                Flexible(
                  child: Text(
                    status,
                    textAlign: TextAlign.end,
                    style: theme.textTheme.labelLarge?.copyWith(color: color),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Table(
              columnWidths: {
                0: const FlexColumnWidth(1.2),
                for (var c = 1; c < _columns; c++) c: const FlexColumnWidth(2),
              },
              children: rows,
            ),
          ],
        ),
      ),
    );
  }

  TableRow _jumpRow(
    BuildContext context,
    int index,
    TableRow Function(List<Widget>, {Color? background}) row,
    TextStyle? mono,
    AppLocalizations l,
  ) {
    final scheme = Theme.of(context).colorScheme;
    final jump = index < routine.jumps.length ? routine.jumps[index] : null;
    final previous = jump == null ? null : routine.previousOf(index);
    final isNext =
        routine.phase == RoutinePhase.running && index == routine.jumps.length;
    final dim = mono?.copyWith(color: scheme.outline);

    return row(
      [
        Wrap(
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text('${index + 1}', style: mono),
            if (jump?.missedEvent ?? false)
              Padding(
                padding: const EdgeInsets.only(left: 4),
                child: Tooltip(
                  message: l.missedEventWarning,
                  child: Icon(
                    Icons.warning_amber_rounded,
                    size: 16,
                    color: scheme.error,
                  ),
                ),
              ),
          ],
        ),
        Text(
          _secs(context, l, jump?.flightSeconds),
          style: jump == null ? dim : mono,
          textAlign: TextAlign.end,
        ),
        if (showDelta) _delta(context, l, jump, previous),
        if (showContact) _optional(context, l, jump?.contactSeconds),
        if (showTotal) _optional(context, l, jump?.totalSeconds),
        Text(
          jump == null
              ? '–'
              : l.meters(formatMetersValue(context, jump.heightMeters)),
          style: jump == null ? dim : mono,
          textAlign: TextAlign.end,
        ),
      ],
      background: isNext
          ? scheme.primaryContainer.withValues(alpha: 0.5)
          : null,
    );
  }

  /// Signed flight-time change to [previous] in ms; "–" for empty rows and a
  /// jump #1 without a jump before Start.
  Widget _delta(
    BuildContext context,
    AppLocalizations l,
    Jump? jump,
    Jump? previous,
  ) {
    final theme = Theme.of(context);
    final style = theme.textTheme.bodyLarge?.copyWith(
      fontFeatures: const [FontFeature.tabularFigures()],
    );
    if (jump == null || previous == null) {
      return Text(
        '–',
        style: style?.copyWith(color: theme.colorScheme.outline),
        textAlign: TextAlign.end,
      );
    }
    final ms = jump.flightDeltaMs(previous)!;
    final text = formatDeltaMs(ms);
    return Text(
      _compact ? text : l.milliseconds(text),
      style: style?.copyWith(color: deltaColor(context, ms)),
      textAlign: TextAlign.end,
    );
  }

  Widget _optional(BuildContext context, AppLocalizations l, double? seconds) {
    final theme = Theme.of(context);
    final style = theme.textTheme.bodyLarge?.copyWith(
      fontFeatures: const [FontFeature.tabularFigures()],
      color: seconds == null ? theme.colorScheme.outline : null,
    );
    return Text(
      _secs(context, l, seconds),
      style: style,
      textAlign: TextAlign.end,
    );
  }
}
