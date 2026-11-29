import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../domain/chart_event.dart';
import '../../domain/timeline.dart';
import '../../l10n/app_localizations.dart';
import '../../state/providers.dart';
import '../format.dart';
import 'jump_chart.dart';

/// The jump chart with Pause/Resume, Clear and a legend of the visible
/// markers.
class ChartCard extends ConsumerWidget {
  const ChartCard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final timeline = ref.watch(sessionProvider.select((s) => s.timeline));
    final session = ref.read(sessionProvider.notifier);
    final window = ref.watch(settingsProvider.select((s) => s.window));
    final liveNow = ref.watch(nowProvider).value ?? ref.read(clockProvider)();
    final frozenAt = timeline.frozenAt;
    final now = frozenAt ?? liveNow;
    final empty = !timeline.jumps.any((j) => inWindow(j.landedAt, now, window));
    final visibleTypes = {
      for (final e in timeline.events)
        if (inWindow(e.at, now, window)) e.type,
    };
    final muted = theme.textTheme.bodySmall?.copyWith(
      color: theme.colorScheme.onSurfaceVariant,
    );

    return Card(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    l.chartTitle,
                    overflow: TextOverflow.ellipsis,
                    style: theme.textTheme.titleMedium,
                  ),
                ),
                TextButton.icon(
                  onPressed: frozenAt == null
                      ? session.pauseChart
                      : session.resumeChart,
                  icon: Icon(
                    frozenAt == null ? Icons.pause : Icons.play_arrow,
                    size: 18,
                  ),
                  label: Text(frozenAt == null ? l.pauseChart : l.resumeChart),
                ),
                TextButton(
                  onPressed: session.clearHistory,
                  child: Text(l.clear),
                ),
              ],
            ),
            Stack(
              alignment: Alignment.center,
              children: [
                JumpChart(
                  jumps: timeline.jumps,
                  events: timeline.events,
                  now: now,
                  window: window,
                  formatAxis: (v) => formatAxisValue(context, v),
                  startLabel: l.chartSecondsAgo(window.inSeconds),
                  midLabel: l.chartSecondsAgo(window.inSeconds ~/ 2),
                  nowLabel: frozenAt == null ? l.chartNow : l.chartPaused,
                ),
                if (empty) Text(l.chartEmpty, style: muted),
              ],
            ),
            if (visibleTypes.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Wrap(
                  spacing: 16,
                  children: [
                    for (final t in ChartEventType.values)
                      if (visibleTypes.contains(t))
                        Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              chartEventIcon(t),
                              size: 14,
                              color: chartEventColor(t, theme.colorScheme),
                            ),
                            const SizedBox(width: 4),
                            Text(
                              _eventLabel(l, t),
                              style: theme.textTheme.labelSmall,
                            ),
                          ],
                        ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}

String _eventLabel(AppLocalizations l, ChartEventType t) => switch (t) {
  ChartEventType.connected => l.connectionConnected,
  ChartEventType.disconnected => l.connectionDisconnected,
  ChartEventType.routineStarted => l.chartRoutineStarted,
  ChartEventType.routineStopped => l.chartRoutineStopped,
  ChartEventType.implausibleJump => l.chartImplausibleJump,
};
