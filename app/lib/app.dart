import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'domain/app_settings.dart';
import 'l10n/app_localizations.dart';
import 'state/providers.dart';
import 'ui/double_back_to_exit.dart';
import 'ui/main/main_screen.dart';

class OpenToFApp extends ConsumerWidget {
  const OpenToFApp({super.key});

  /// Blue of the OpenToF logo (img/opentof-logo.svg).
  static const _seed = Color(0xFF0153E3);

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    // Instantiate the session so the sensor connects as soon as the app opens.
    ref.read(sessionProvider);
    // Android: keeps the BLE connection alive in the background while paired.
    ref.watch(foregroundServiceProvider);
    final themeMode = ref.watch(settingsProvider.select((s) => s.themeMode));
    final language = ref.watch(settingsProvider.select((s) => s.language));

    return MaterialApp(
      onGenerateTitle: (context) => AppLocalizations.of(context).appTitle,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: _seed),
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: _seed,
          brightness: Brightness.dark,
        ),
        useMaterial3: true,
      ),
      localizationsDelegates: const [
        AppLocalizations.delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: AppLocalizations.supportedLocales,
      locale: switch (language.languageCode) {
        final code? => Locale(code),
        null => null,
      },
      themeMode: switch (themeMode) {
        AppThemeMode.system => ThemeMode.system,
        AppThemeMode.light => ThemeMode.light,
        AppThemeMode.dark => ThemeMode.dark,
      },
      home: const DoubleBackToExit(child: MainScreen()),
    );
  }
}
