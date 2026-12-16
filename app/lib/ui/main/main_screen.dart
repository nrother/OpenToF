import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../domain/routine.dart';
import '../../domain/sensor_events.dart';
import '../../l10n/app_localizations.dart';
import '../../state/providers.dart';
import '../settings/settings_screen.dart';
import '../widgets/brand_logo.dart';
import '../widgets/warnings.dart';
import 'chart_card.dart';
import 'export_sheet.dart';
import 'last_jump_card.dart';
import 'routine_actions.dart';
import 'routine_panel.dart';
import 'status_indicators.dart';

class MainScreen extends ConsumerWidget {
  const MainScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    ref.listen(sessionProvider.select((s) => s.buttonPress), (_, press) {
      if (press == null) return;
      final message = switch (press.type) {
        ButtonPressType.short => l.buttonShortPressFeedback,
        ButtonPressType.long => l.buttonLongPressFeedback,
        ButtonPressType.doubleClick => l.buttonDoubleClickFeedback,
        ButtonPressType.tripleClick => null, // Handled by the session.
      };
      if (message == null) return;
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(
          SnackBar(
            content: Text(message),
            duration: const Duration(seconds: 2),
          ),
        );
    });
    final connection = ref.watch(sessionProvider.select((s) => s.connection));
    final battery = ref.watch(sessionProvider.select((s) => s.batteryLevel));
    final routine = ref.watch(sessionProvider.select((s) => s.routine));
    final hasHistory = ref.watch(
      sessionProvider.select((s) => s.timeline.jumps.isNotEmpty),
    );
    final settings = ref.watch(settingsProvider);

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            const BrandMark(height: 34),
            const SizedBox(width: 12),
            Flexible(child: Text(l.appTitle, overflow: TextOverflow.ellipsis)),
          ],
        ),
        actions: [
          if (routine.exportable || hasHistory)
            IconButton(
              icon: const Icon(Icons.ios_share, size: 20),
              tooltip: l.exportTooltip,
              onPressed: () => showExportSheet(context, ref),
            ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 4),
            child: ConnectionIndicator(
              connection: connection,
              paired: settings.isPaired,
            ),
          ),
          BatteryIndicator(level: battery),
          IconButton(
            icon: const Icon(Icons.settings),
            tooltip: l.settings,
            onPressed: () => _openSettings(context),
          ),
        ],
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (!settings.isPaired) ...[
              _PairSensorCard(onTap: () => _openSettings(context)),
              const SizedBox(height: 12),
            ],
            const ProtocolMismatchWarning(margin: EdgeInsets.only(bottom: 12)),
            const LastJumpCard(),
            const SizedBox(height: 12),
            const RoutineActions(),
            if (routine.phase != RoutinePhase.idle) ...[
              const SizedBox(height: 12),
              RoutinePanel(
                routine: routine,
                showContact: settings.showContactTime,
                showTotal: settings.showTotalTime,
                showDelta: settings.showFlightDelta,
              ),
            ],
            const SizedBox(height: 12),
            const ChartCard(),
          ],
        ),
      ),
    );
  }

  void _openSettings(BuildContext context) => Navigator.of(context)
      .push(MaterialPageRoute<void>(builder: (_) => const SettingsScreen()));
}

/// Shown while no sensor is paired: points to the pairing in Settings.
class _PairSensorCard extends StatelessWidget {
  const _PairSensorCard({required this.onTap});

  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Card(
    child: ListTile(
      leading: const Icon(Icons.bluetooth_searching),
      title: Text(AppLocalizations.of(context).pairSensorHint),
      trailing: const Icon(Icons.chevron_right),
      onTap: onTap,
    ),
  );
}
