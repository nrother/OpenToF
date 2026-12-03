import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../l10n/app_localizations.dart';
import '../../state/providers.dart';
import '../format.dart';
import '../widgets/info_widgets.dart';

/// The last jump's flight time (big), its change to the previous jump, the
/// optional times on bed / total and the (beta) height.
class LastJumpCard extends ConsumerWidget {
  const LastJumpCard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final theme = Theme.of(context);
    final tabular = const [FontFeature.tabularFigures()];
    final jump = ref.watch(sessionProvider.select((s) => s.lastJump));
    final deltaMs = ref.watch(
      sessionProvider.select((s) => s.lastFlightDeltaMs),
    );
    final settings = ref.watch(settingsProvider);

    String secondsOrDash(double? v) =>
        v == null ? '–' : l.seconds(formatSecondsValue(context, v));
    final times = [
      if (settings.showContactTime && jump != null)
        '${l.contactLabel}: ${secondsOrDash(jump.contactSeconds)}',
      if (settings.showTotalTime && jump != null)
        '${l.totalTimeLabel}: ${secondsOrDash(jump.totalSeconds)}',
    ];

    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 16),
        child: Column(
          children: [
            Text(l.lastJump, style: theme.textTheme.titleMedium),
            const SizedBox(height: 4),
            FittedBox(
              fit: BoxFit.scaleDown,
              child: Text(
                jump == null
                    ? l.noJumpYet
                    : l.seconds(
                        formatSecondsValue(context, jump.flightSeconds),
                      ),
                style: theme.textTheme.displayLarge?.copyWith(
                  fontWeight: FontWeight.w600,
                  fontFeatures: tabular,
                ),
              ),
            ),
            if (settings.showFlightDelta && deltaMs != null)
              Text(
                '${l.deltaLabel} ${l.milliseconds(formatDeltaMs(deltaMs))}',
                style: theme.textTheme.titleMedium?.copyWith(
                  color: deltaColor(context, deltaMs),
                  fontWeight: FontWeight.w600,
                  fontFeatures: tabular,
                ),
              ),
            if (times.isNotEmpty)
              Text(
                times.join('   '),
                style: theme.textTheme.bodyLarge?.copyWith(
                  fontFeatures: tabular,
                ),
              ),
            if (jump != null) ...[
              const SizedBox(height: 4),
              Wrap(
                alignment: WrapAlignment.center,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 6,
                children: [
                  Text(
                    '${l.heightLabel}: '
                    '${l.meters(formatMetersValue(context, jump.heightMeters))}',
                    style: theme.textTheme.bodyLarge,
                  ),
                  const BetaTag(),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}
