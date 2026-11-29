import 'package:flutter_test/flutter_test.dart';
import 'package:opentof_app/data/settings_repository.dart';
import 'package:opentof_app/domain/app_settings.dart';
import 'package:shared_preferences/shared_preferences.dart';

const changed = AppSettings(
  inactivityTimeoutSeconds: 7,
  perJumpBeep: false,
  finalBeep: false,
  windowSeconds: 300,
  jumpsPerRoutine: 25,
  pairedDeviceId: 'id-1',
  pairedDeviceName: 'Gym',
  useMockSensor: true,
  themeMode: AppThemeMode.dark,
  language: AppLanguage.de,
  showContactTime: true,
  showTotalTime: true,
  showFlightDelta: false,
);

/// Every field, so a field a copy forgets shows up as a difference.
List<Object?> fields(AppSettings s) => [
  s.inactivityTimeoutSeconds,
  s.perJumpBeep,
  s.finalBeep,
  s.windowSeconds,
  s.jumpsPerRoutine,
  s.pairedDeviceId,
  s.pairedDeviceName,
  s.useMockSensor,
  s.themeMode,
  s.language,
  s.showContactTime,
  s.showTotalTime,
  s.showFlightDelta,
];

void main() {
  test('defaults', () {
    expect(fields(const AppSettings()), [
      4,
      true,
      true,
      60,
      10,
      null,
      null,
      false,
      AppThemeMode.system,
      AppLanguage.system,
      false,
      false,
      true,
    ]);
    expect(const AppSettings().isPaired, isFalse);
    expect(const AppSettings().inactivityTimeout, const Duration(seconds: 4));
    expect(const AppSettings().window, const Duration(seconds: 60));
  });

  test('copyWith without arguments keeps every field', () {
    expect(fields(changed.copyWith()), fields(changed));
  });

  test('copyWith changes only the given fields', () {
    final c = const AppSettings().copyWith(
      inactivityTimeoutSeconds: 7,
      perJumpBeep: false,
      finalBeep: false,
      windowSeconds: 300,
      jumpsPerRoutine: 25,
      useMockSensor: true,
      themeMode: AppThemeMode.dark,
      language: AppLanguage.de,
      showContactTime: true,
      showTotalTime: true,
      showFlightDelta: false,
    );
    expect(fields(c.withPaired('id-1', 'Gym')), fields(changed));
  });

  test('withPaired keeps everything else; unpairing drops the name', () {
    final p = changed.withPaired('id-2', 'Other');
    expect(fields(p).sublist(0, 5), fields(changed).sublist(0, 5));
    expect(fields(p).sublist(7), fields(changed).sublist(7));
    expect(p.pairedDeviceId, 'id-2');
    expect(p.pairedDeviceName, 'Other');
    expect(p.isPaired, isTrue);
    final u = changed.withPaired(null, 'ignored');
    expect(u.pairedDeviceId, isNull);
    expect(u.pairedDeviceName, isNull);
    expect(u.isPaired, isFalse);
  });

  test('chart window options are 30 s, 1 min and 5 min', () {
    expect(AppSettings.windowOptionsSeconds, [30, 60, 300]);
  });

  test('out-of-range values are clamped or reset', () {
    const d = AppSettings();
    expect(d.copyWith(inactivityTimeoutSeconds: 0).inactivityTimeoutSeconds, 1);
    expect(d.copyWith(inactivityTimeoutSeconds: 1).inactivityTimeoutSeconds, 1);
    expect(
      d.copyWith(inactivityTimeoutSeconds: 30).inactivityTimeoutSeconds,
      30,
    );
    expect(
      d.copyWith(inactivityTimeoutSeconds: 31).inactivityTimeoutSeconds,
      30,
    );
    expect(d.copyWith(jumpsPerRoutine: 0).jumpsPerRoutine, 1);
    expect(d.copyWith(jumpsPerRoutine: 1).jumpsPerRoutine, 1);
    expect(d.copyWith(jumpsPerRoutine: 999).jumpsPerRoutine, 999);
    expect(d.copyWith(jumpsPerRoutine: 1000).jumpsPerRoutine, 999);
    for (final w in AppSettings.windowOptionsSeconds) {
      expect(d.copyWith(windowSeconds: w).windowSeconds, w);
    }
    expect(d.copyWith(windowSeconds: 45).windowSeconds, 60);
    expect(
      changed.copyWith(windowSeconds: 0).windowSeconds,
      AppSettings.defaultWindowSeconds,
    );
  });

  test('language codes', () {
    expect(AppLanguage.system.languageCode, isNull);
    expect(AppLanguage.en.languageCode, 'en');
    expect(AppLanguage.de.languageCode, 'de');
  });

  group('SettingsRepository', () {
    Future<(SettingsRepository, SharedPreferences)> repo(
      Map<String, Object> values,
    ) async {
      SharedPreferences.setMockInitialValues(values);
      final prefs = await SharedPreferences.getInstance();
      return (SettingsRepository(prefs), prefs);
    }

    test('empty storage loads the defaults', () async {
      final (r, _) = await repo({});
      expect(fields(r.load()), fields(const AppSettings()));
    });

    test('save then load round-trips every field', () async {
      final (r, _) = await repo({});
      await r.save(changed);
      expect(fields(r.load()), fields(changed));
    });

    test('unpairing removes the stored pairing', () async {
      final (r, prefs) = await repo({});
      await r.save(changed);
      await r.save(changed.withPaired(null, null));
      expect(prefs.getString('paired_device_id'), isNull);
      expect(prefs.getString('paired_device_name'), isNull);
      expect(r.load().isPaired, isFalse);
    });

    test('a pairing without a name stores no name', () async {
      final (r, prefs) = await repo({'paired_device_name': 'Old'});
      await r.save(const AppSettings().withPaired('id', null));
      expect(prefs.getString('paired_device_id'), 'id');
      expect(prefs.containsKey('paired_device_name'), isFalse);
    });

    test('invalid stored values fall back', () async {
      final (r, _) = await repo({
        'inactivity_timeout_s': 99,
        'window_s': 45,
        'jumps_per_routine': -3,
        'theme_mode': 'sepia',
        'language': 'fr',
      });
      final s = r.load();
      expect(s.inactivityTimeoutSeconds, 30);
      expect(s.windowSeconds, 60);
      expect(s.jumpsPerRoutine, 1);
      expect(s.themeMode, AppThemeMode.system);
      expect(s.language, AppLanguage.system);
    });

    test('a stored name without a pairing is ignored', () async {
      final (r, _) = await repo({'paired_device_name': 'Stale'});
      expect(r.load().pairedDeviceName, isNull);
    });

    test('saving removes obsolete keys of removed settings', () async {
      final (r, prefs) = await repo({
        'show_jump_details': true,
        'hidden_jump_details': <String>['li'],
      });
      await r.save(const AppSettings());
      expect(prefs.containsKey('show_jump_details'), isFalse);
      expect(prefs.containsKey('hidden_jump_details'), isFalse);
    });
  });
}
