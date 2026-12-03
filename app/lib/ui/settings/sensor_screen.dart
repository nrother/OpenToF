import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../domain/sensor_health.dart';
import '../../l10n/app_localizations.dart';
import '../../state/providers.dart';
import '../format.dart';
import '../widgets/info_widgets.dart';
import '../widgets/warnings.dart';

/// Everything the paired sensor reports about itself: battery, health and
/// device information (including the detection algorithm). Opened by tapping
/// the sensor in Settings.
class SensorScreen extends ConsumerWidget {
  const SensorScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    final session = ref.watch(sessionProvider);
    final info = session.deviceInfo;
    final health = session.health;
    final battery = session.batteryLevel;
    final remaining = session.batteryRemaining;
    final hz = health?.pllFrequencyHz;
    final uptime = health?.uptimeSeconds;

    return Scaffold(
      appBar: AppBar(
        title: Text(
          session.deviceName ??
              ref.watch(settingsProvider).pairedDeviceName ??
              l.sensorDetails,
        ),
      ),
      body: SafeArea(
        child: ListView(
          children: [
            const VersionMismatchWarning(),
            const ProtocolMismatchWarning(),
            SettingsSection(l.batterySection),
            InfoRow(
              l.batteryLevelLabel,
              battery == null ? null : l.percent(battery),
            ),
            InfoRow(
              l.batteryRemaining,
              remaining == null
                  ? l.batteryRemainingUnknown
                  : formatRemaining(l, remaining),
            ),

            SettingsSection(l.healthSection),
            InfoRow(
              l.sampleRateLabel,
              hz == null ? null : formatHertz(context, hz),
            ),
            InfoRow(l.pllLabel, pllStateText(l, health)),
            InfoRow(
              l.uptimeLabel,
              uptime == null ? null : formatUptime(l, uptime),
            ),

            SettingsSection(l.deviceInfoSection),
            InfoRow(l.manufacturerLabel, info?.manufacturerName),
            InfoRow(l.modelLabel, info?.modelNumber),
            InfoRow(l.serialNumberLabel, info?.serialNumber),
            InfoRow(l.hardwareRevisionLabel, info?.hardwareRevision),
            InfoRow(l.firmwareRevisionLabel, info?.firmwareRevision),
            InfoRow(l.algorithmLabel, info?.softwareRevision),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }
}

/// Null ('–') while no health has arrived; a sensor without a PLL (demo
/// mode) reports it as not available.
String? pllStateText(AppLocalizations l, SensorHealth? health) =>
    switch (health?.pllLocked) {
      _ when health == null => null,
      true => l.pllLocked,
      false => l.pllAcquiring,
      null => l.pllNotAvailable,
    };
