import 'routine.dart';

/// User choice for light/dark appearance (system = follow the device).
enum AppThemeMode { system, light, dark }

/// App language (system = follow the device, English if it is neither).
enum AppLanguage {
  system,
  en,
  de;

  /// Language code to force, or null to follow the device.
  String? get languageCode => this == system ? null : name;
}

class AppSettings {
  const AppSettings({
    this.inactivityTimeoutSeconds = defaultTimeoutSeconds,
    this.perJumpBeep = true,
    this.finalBeep = true,
    this.windowSeconds = defaultWindowSeconds,
    this.jumpsPerRoutine = RoutineMachine.defaultJumpsPerRoutine,
    this.pairedDeviceId,
    this.pairedDeviceName,
    this.useMockSensor = false,
    this.themeMode = AppThemeMode.system,
    this.language = AppLanguage.system,
    this.showContactTime = false,
    this.showTotalTime = false,
    this.showFlightDelta = true,
  });

  static const defaultTimeoutSeconds = 4;
  static const minTimeoutSeconds = 1;
  static const maxTimeoutSeconds = 30;
  static const windowOptionsSeconds = [30, 60, 300];
  static const defaultWindowSeconds = 60;
  static const minJumpsPerRoutine = 1;

  /// Technical limit only (keeps the routine table and the input sane).
  static const maxJumpsPerRoutine = 999;

  final int inactivityTimeoutSeconds;
  final bool perJumpBeep;
  final bool finalBeep;

  /// Rolling history chart window, one of [windowOptionsSeconds].
  final int windowSeconds;

  /// Jumps after which a routine completes.
  final int jumpsPerRoutine;

  final String? pairedDeviceId;

  /// Last known name of the paired sensor (shown while disconnected).
  final String? pairedDeviceName;

  /// Debug builds only: use the simulated sensor instead of BLE.
  final bool useMockSensor;

  final AppThemeMode themeMode;

  final AppLanguage language;

  /// Show the time on the bed before each jump next to its flight time.
  final bool showContactTime;

  /// Show each jump's total time (time on the bed + flight time).
  final bool showTotalTime;

  /// Show the flight-time change to the previous jump (in ms).
  final bool showFlightDelta;

  Duration get inactivityTimeout => Duration(seconds: inactivityTimeoutSeconds);
  Duration get window => Duration(seconds: windowSeconds);
  bool get isPaired => pairedDeviceId != null;

  static int clampTimeout(int seconds) =>
      seconds.clamp(minTimeoutSeconds, maxTimeoutSeconds);

  static int clampJumps(int jumps) =>
      jumps.clamp(minJumpsPerRoutine, maxJumpsPerRoutine);

  /// [seconds] if it is a window option, the default otherwise.
  static int validWindow(int seconds) =>
      windowOptionsSeconds.contains(seconds) ? seconds : defaultWindowSeconds;

  /// Out-of-range values are clamped (timeout, jumps) or reset (window).
  /// Pairing is changed only by [withPaired].
  AppSettings copyWith({
    int? inactivityTimeoutSeconds,
    bool? perJumpBeep,
    bool? finalBeep,
    int? windowSeconds,
    int? jumpsPerRoutine,
    bool? useMockSensor,
    AppThemeMode? themeMode,
    AppLanguage? language,
    bool? showContactTime,
    bool? showTotalTime,
    bool? showFlightDelta,
  }) => AppSettings(
    inactivityTimeoutSeconds: clampTimeout(
      inactivityTimeoutSeconds ?? this.inactivityTimeoutSeconds,
    ),
    perJumpBeep: perJumpBeep ?? this.perJumpBeep,
    finalBeep: finalBeep ?? this.finalBeep,
    windowSeconds: validWindow(windowSeconds ?? this.windowSeconds),
    jumpsPerRoutine: clampJumps(jumpsPerRoutine ?? this.jumpsPerRoutine),
    pairedDeviceId: pairedDeviceId,
    pairedDeviceName: pairedDeviceName,
    useMockSensor: useMockSensor ?? this.useMockSensor,
    themeMode: themeMode ?? this.themeMode,
    language: language ?? this.language,
    showContactTime: showContactTime ?? this.showContactTime,
    showTotalTime: showTotalTime ?? this.showTotalTime,
    showFlightDelta: showFlightDelta ?? this.showFlightDelta,
  );

  /// Pairs [id] (named [name]), or unpairs with null.
  AppSettings withPaired(String? id, String? name) => AppSettings(
    inactivityTimeoutSeconds: inactivityTimeoutSeconds,
    perJumpBeep: perJumpBeep,
    finalBeep: finalBeep,
    windowSeconds: windowSeconds,
    jumpsPerRoutine: jumpsPerRoutine,
    pairedDeviceId: id,
    pairedDeviceName: id == null ? null : name,
    useMockSensor: useMockSensor,
    themeMode: themeMode,
    language: language,
    showContactTime: showContactTime,
    showTotalTime: showTotalTime,
    showFlightDelta: showFlightDelta,
  );
}
