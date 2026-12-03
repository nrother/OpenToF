import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../domain/version_check.dart';
import '../../l10n/app_localizations.dart';
import '../../state/providers.dart';

/// Warning card shown when the sensor firmware's MAJOR.MINOR differs from the
/// app's (hotfix versions may differ). Nothing while either is unknown.
class VersionMismatchWarning extends ConsumerWidget {
  const VersionMismatchWarning({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final app = ref.watch(appVersionProvider);
    final firmware = ref.watch(
      sessionProvider.select((s) => s.deviceInfo?.firmwareRevision),
    );
    if (firmware == null || versionsCompatible(app, firmware)) {
      return const SizedBox.shrink();
    }
    final l = AppLocalizations.of(context);
    return _WarningCard(
      margin: const EdgeInsets.fromLTRB(16, 8, 16, 0),
      title: l.versionMismatchTitle,
      body: l.versionMismatchBody(app.split(' ').first, firmware),
    );
  }
}

/// Shown while the connected sensor sends events in a protocol version this
/// app does not understand.
class ProtocolMismatchWarning extends ConsumerWidget {
  const ProtocolMismatchWarning({
    super.key,
    this.margin = const EdgeInsets.fromLTRB(16, 8, 16, 0),
  });

  final EdgeInsetsGeometry margin;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final mismatch = ref.watch(
      sessionProvider.select((s) => s.protocolMismatch),
    );
    if (!mismatch) return const SizedBox.shrink();
    final l = AppLocalizations.of(context);
    return _WarningCard(
      margin: margin,
      title: l.protocolMismatchTitle,
      body: l.protocolMismatchBody,
    );
  }
}

class _WarningCard extends StatelessWidget {
  const _WarningCard({
    required this.margin,
    required this.title,
    required this.body,
  });

  final EdgeInsetsGeometry margin;
  final String title;
  final String body;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final text = TextStyle(color: scheme.onErrorContainer);
    return Card(
      margin: margin,
      color: scheme.errorContainer,
      child: ListTile(
        leading: Icon(Icons.warning_amber_rounded, color: scheme.error),
        title: Text(title, style: text),
        subtitle: Text(body, style: text),
      ),
    );
  }
}
