import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../domain/routine.dart';
import '../../l10n/app_localizations.dart';
import '../../state/providers.dart';

/// Start (only while the athlete is jumping) or Cancel the routine.
class RoutineActions extends ConsumerWidget {
  const RoutineActions({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final running = ref.watch(
      sessionProvider.select((s) => s.routine.phase == RoutinePhase.running),
    );
    final lastJump = ref.watch(sessionProvider.select((s) => s.lastJump));
    final timeout = ref.watch(
      settingsProvider.select((s) => s.inactivityTimeout),
    );
    final now = ref.watch(nowProvider).value ?? ref.read(clockProvider)();
    final controller = ref.read(sessionProvider.notifier);

    if (running) {
      return SizedBox(
        height: 52,
        child: OutlinedButton.icon(
          onPressed: controller.cancelRoutine,
          icon: const Icon(Icons.stop),
          label: Text(l.cancelRoutine),
        ),
      );
    }

    final canStart = RoutineMachine.canStart(
      lastJump: lastJump,
      now: now,
      timeout: timeout,
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SizedBox(
          height: 52,
          child: FilledButton.icon(
            onPressed: canStart ? controller.startRoutine : null,
            icon: const Icon(Icons.play_arrow),
            label: Text(l.startRoutine),
          ),
        ),
        if (!canStart)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
              l.startDisabledHint,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: Theme.of(context).colorScheme.onSurfaceVariant,
              ),
            ),
          ),
      ],
    );
  }
}
