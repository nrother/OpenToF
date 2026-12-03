import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../domain/app_settings.dart';
import '../../l10n/app_localizations.dart';
import '../../state/providers.dart';
import '../format.dart';

/// Lets the user export either the recorded routine or all jumps of the
/// last 30 s / 1 min / 5 min (the chart's window options) as CSV.
Future<void> showExportSheet(BuildContext context, WidgetRef ref) async {
  final messenger = ScaffoldMessenger.of(context);
  final l = AppLocalizations.of(context);
  final session = ref.read(sessionProvider);
  final now = ref.read(clockProvider)();
  final routine = session.routine;
  final timeline = session.timeline;
  final export = ref.read(exportServiceProvider);

  final action = await showModalBottomSheet<Future<void> Function()>(
    context: context,
    showDragHandle: true,
    builder: (context) => SafeArea(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
            child: Text(
              l.exportChooserTitle,
              style: Theme.of(context).textTheme.titleMedium,
            ),
          ),
          ListTile(
            leading: const Icon(Icons.format_list_numbered),
            title: Text(l.exportRoutine),
            subtitle: Text(l.jumpCount(routine.jumps.length)),
            enabled: routine.exportable,
            onTap: () =>
                Navigator.pop(context, () => export.shareRoutine(routine)),
          ),
          for (final seconds in AppSettings.windowOptionsSeconds)
            Builder(
              builder: (context) {
                final from = now.subtract(Duration(seconds: seconds));
                final jumps = timeline.jumpsSince(from);
                return ListTile(
                  leading: const Icon(Icons.history),
                  title: Text(l.exportLastWindow(windowLabel(l, seconds))),
                  subtitle: Text(l.jumpCount(jumps.length)),
                  enabled: jumps.isNotEmpty,
                  onTap: () => Navigator.pop(
                    context,
                    () => export.shareJumps(
                      jumps,
                      events: timeline.eventsSince(from),
                    ),
                  ),
                );
              },
            ),
        ],
      ),
    ),
  );
  if (action == null) return;
  try {
    await action();
  } catch (e) {
    messenger.showSnackBar(SnackBar(content: Text(l.exportFailed('$e'))));
  }
}
