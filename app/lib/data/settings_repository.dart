import 'package:shared_preferences/shared_preferences.dart';

import '../domain/app_settings.dart';

/// Loads and saves [AppSettings] in SharedPreferences. Invalid stored values
/// fall back to their defaults (or are clamped).
class SettingsRepository {
  SettingsRepository(this._prefs);

  final SharedPreferences _prefs;

  static const _kTimeout = 'inactivity_timeout_s';
  static const _kPerJump = 'per_jump_beep';
  static const _kFinal = 'final_beep';
  static const _kWindow = 'window_s';
  static const _kJumps = 'jumps_per_routine';
  static const _kPairedId = 'paired_device_id';
  static const _kPairedName = 'paired_device_name';
  static const _kMock = 'use_mock_sensor';
  static const _kTheme = 'theme_mode';
  static const _kLanguage = 'language';
  static const _kShowContact = 'show_contact_time';
  static const _kShowTotal = 'show_total_time';
  static const _kShowDelta = 'show_flight_delta';

  /// Keys of removed settings, deleted on the next save.
  static const _obsolete = ['show_jump_details', 'hidden_jump_details'];

  AppSettings load() {
    const d = AppSettings();
    final pairedId = _prefs.getString(_kPairedId);
    return d
        .copyWith(
          inactivityTimeoutSeconds: _prefs.getInt(_kTimeout),
          perJumpBeep: _prefs.getBool(_kPerJump),
          finalBeep: _prefs.getBool(_kFinal),
          windowSeconds: _prefs.getInt(_kWindow),
          jumpsPerRoutine: _prefs.getInt(_kJumps),
          useMockSensor: _prefs.getBool(_kMock),
          themeMode: AppThemeMode.values.asNameMap()[_prefs.getString(_kTheme)],
          language: AppLanguage.values
              .asNameMap()[_prefs.getString(_kLanguage)],
          showContactTime: _prefs.getBool(_kShowContact),
          showTotalTime: _prefs.getBool(_kShowTotal),
          showFlightDelta: _prefs.getBool(_kShowDelta),
        )
        .withPaired(pairedId, _prefs.getString(_kPairedName));
  }

  Future<void> save(AppSettings s) async {
    await _prefs.setInt(_kTimeout, s.inactivityTimeoutSeconds);
    await _prefs.setBool(_kPerJump, s.perJumpBeep);
    await _prefs.setBool(_kFinal, s.finalBeep);
    await _prefs.setInt(_kWindow, s.windowSeconds);
    await _prefs.setInt(_kJumps, s.jumpsPerRoutine);
    await _prefs.setBool(_kMock, s.useMockSensor);
    await _prefs.setString(_kTheme, s.themeMode.name);
    await _prefs.setString(_kLanguage, s.language.name);
    await _prefs.setBool(_kShowContact, s.showContactTime);
    await _prefs.setBool(_kShowTotal, s.showTotalTime);
    await _prefs.setBool(_kShowDelta, s.showFlightDelta);
    await _setOrRemove(_kPairedId, s.pairedDeviceId);
    await _setOrRemove(_kPairedName, s.pairedDeviceName);
    for (final k in _obsolete) {
      await _prefs.remove(k);
    }
  }

  Future<void> _setOrRemove(String key, String? value) async {
    if (value == null) {
      await _prefs.remove(key);
    } else {
      await _prefs.setString(key, value);
    }
  }
}
