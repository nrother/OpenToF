import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/sensor/sensor.dart';
import '../domain/battery_estimator.dart';
import '../domain/chart_event.dart';
import '../domain/jump.dart';
import '../domain/jump_assembler.dart';
import '../domain/routine.dart';
import '../domain/sensor_events.dart';
import '../domain/timeline.dart';
import 'providers.dart';
import 'session_state.dart';

export 'session_state.dart';

/// Owns the sensor connection and everything derived from it:
/// sensor events -> [JumpAssembler] -> routine, timeline, sounds. Rebuilt
/// (state reset) whenever the paired device or the sensor backend changes.
class SessionController extends Notifier<SessionState> {
  static const _tickInterval = Duration(milliseconds: 200);

  DateTime _now() => ref.read(clockProvider)();

  Sensor? _sensor;
  JumpAssembler _assembler = JumpAssembler();
  RoutineMachine _machine = RoutineMachine();
  BatteryEstimator _battery = BatteryEstimator();
  bool _wasConnected = false;
  final List<StreamSubscription<dynamic>> _subs = [];

  @override
  SessionState build() {
    final pairedId = ref.watch(
      settingsProvider.select((s) => s.pairedDeviceId),
    );
    final backend = ref.watch(sensorBackendProvider);
    _assembler = JumpAssembler();
    _machine = RoutineMachine();
    _battery = BatteryEstimator();
    _wasConnected = false;
    final timer = Timer.periodic(_tickInterval, (_) => _tick());
    ref.onDispose(() {
      timer.cancel();
      _detach();
    });

    final sensor = pairedId == null ? null : backend.open(pairedId);
    if (sensor != null) _attach(sensor);
    return SessionState(
      connection:
          sensor?.currentConnectionState ?? SensorConnectionState.disconnected,
      deviceName: ref.read(settingsProvider).pairedDeviceName,
    );
  }

  void _attach(Sensor sensor) {
    _sensor = sensor;
    _subs.addAll([
      sensor.connectionState.listen(_onConnection),
      sensor.events.listen(_onSensorEvent),
      sensor.buttonPresses.listen(_onButtonPress),
      sensor.batteryLevel.listen(_onBattery),
      sensor.health.listen((h) => state = state.copyWith(health: h)),
      sensor.unsupportedProtocol.listen(
        (_) => state = state.copyWith(protocolMismatch: true),
      ),
    ]);
    unawaited(sensor.connect().catchError((Object _) {}));
  }

  void _detach() {
    for (final s in _subs) {
      unawaited(s.cancel());
    }
    _subs.clear();
    final sensor = _sensor;
    _sensor = null;
    if (sensor != null) unawaited(sensor.dispose());
  }

  /// Stops the sensor connection for good (used when quitting the app).
  Future<void> shutdown() async => _sensor?.disconnect();

  // ---- sensor events ----

  void _onButtonPress(ButtonPressEvent press) {
    if (press.type == ButtonPressType.tripleClick) {
      final settings = ref.read(settingsProvider);
      if (settings.isPaired && settings.pairedDeviceId == _sensor?.id) {
        ref.read(settingsProvider.notifier).unpair();
      }
      return;
    }
    state = state.copyWith(buttonPress: press);
  }

  void _onConnection(SensorConnectionState c) {
    final connected = c == SensorConnectionState.connected;
    _machine.setConnected(connected);
    var timeline = state.timeline;
    // Mark only real transitions: reaching `connected`, and losing an
    // established connection (not each failed reconnect attempt).
    if (connected && !_wasConnected) {
      timeline = timeline.addEvent(ChartEventType.connected, _now());
    } else if (c == SensorConnectionState.disconnected && _wasConnected) {
      timeline = timeline.addEvent(ChartEventType.disconnected, _now());
    }
    if (c != SensorConnectionState.connecting) _wasConnected = connected;
    state = state.copyWith(
      connection: c,
      routine: _machine.state,
      timeline: timeline,
      protocolMismatch: connected ? null : false,
      health: connected ? state.health : null,
    );
    if (connected) {
      unawaited(_refreshName());
      unawaited(_refreshDeviceInfo());
    }
  }

  Future<void> _refreshName() async {
    try {
      final name = await _sensor?.readName();
      if (!ref.mounted || name == null || name.isEmpty) return;
      state = state.copyWith(deviceName: name);
      ref.read(settingsProvider.notifier).setPairedName(name);
    } catch (_) {
      // Name is cosmetic; keep the cached one.
    }
  }

  Future<void> _refreshDeviceInfo() async {
    try {
      final info = await _sensor?.readDeviceInfo();
      if (!ref.mounted || info == null || info.isEmpty) return;
      state = state.copyWith(deviceInfo: info);
    } catch (_) {
      // Informational only; keep whatever was read before (if anything).
    }
  }

  void _onSensorEvent(JumpEvent e) {
    if (state.protocolMismatch) {
      state = state.copyWith(protocolMismatch: false);
    }
    final jump = _assembler.onEvent(e);
    if (jump != null) _onJump(jump);
  }

  void _onJump(Jump jump) {
    if (jump.isImplausible) {
      // Almost certainly a sensor glitch (docs/DECISIONS.md): left out of the
      // routine, the last-jump display, the timeline jumps and CSV, but shown
      // as a chart marker so it's visible while debugging the firmware.
      state = state.copyWith(
        timeline: state.timeline.addEvent(
          ChartEventType.implausibleJump,
          jump.landedAt,
        ),
      );
      return;
    }
    final before = _machine.state;
    _machine.onJump(jump);
    state = state.copyWith(
      previousJump: state.lastJump,
      lastJump: jump,
      timeline: _withStopMarker(
        before,
        state.timeline.addJump(jump),
        jump.landedAt,
      ),
      routine: _machine.state,
    );
    final after = _machine.state;
    if (after.jumps.length > before.jumps.length) {
      _playFor(after.jumps.length, after.targetJumps);
    }
  }

  void _onBattery(int level) {
    _battery.add(_now(), level);
    state = state.copyWith(
      batteryLevel: level,
      batteryRemaining: _battery.remaining(),
    );
  }

  // ---- audio ----

  /// Jumps before the last use the per-jump beep; the last one (the routine's
  /// target) only the final sound.
  void _playFor(int jumpNumber, int target) {
    final settings = ref.read(settingsProvider);
    final audio = ref.read(audioServiceProvider);
    if (jumpNumber >= target) {
      if (settings.finalBeep) unawaited(audio.playFinalBeep());
    } else if (settings.perJumpBeep) {
      unawaited(audio.playJumpBeep());
    }
  }

  // ---- routine ----

  /// Adds the "routine stopped" marker if the routine was running in
  /// [before] and isn't any more (completed or cancelled, whatever the reason).
  Timeline _withStopMarker(
    RoutineState before,
    Timeline timeline,
    DateTime at,
  ) {
    final stopped =
        before.phase == RoutinePhase.running &&
        _machine.state.phase != RoutinePhase.running;
    return stopped
        ? timeline.addEvent(ChartEventType.routineStopped, at)
        : timeline;
  }

  void _updateRoutine(void Function() change) {
    final before = _machine.state;
    change();
    if (identical(before, _machine.state)) return;
    state = state.copyWith(
      routine: _machine.state,
      timeline: _withStopMarker(before, state.timeline, _now()),
    );
  }

  void _tick() => _updateRoutine(() => _machine.tick(_now()));

  void cancelRoutine() => _updateRoutine(_machine.cancel);

  bool startRoutine() {
    final settings = ref.read(settingsProvider);
    final started = _machine.start(
      lastJump: state.lastJump,
      now: _now(),
      timeout: settings.inactivityTimeout,
      jumpsPerRoutine: settings.jumpsPerRoutine,
    );
    if (started) {
      // No sound here: jump #1 is the one in progress, it beeps on landing.
      state = state.copyWith(
        routine: _machine.state,
        timeline: state.timeline.addEvent(
          ChartEventType.routineStarted,
          _now(),
        ),
      );
    }
    return started;
  }

  // ---- chart ----

  void clearHistory() =>
      state = state.copyWith(timeline: state.timeline.cleared());

  /// Freezes the chart view at the current time. Jumps and sensor events keep
  /// being recorded; they show up again after [resumeChart].
  void pauseChart() =>
      state = state.copyWith(timeline: state.timeline.paused(_now()));

  void resumeChart() =>
      state = state.copyWith(timeline: state.timeline.resumed());

  // ---- device ----

  Future<void> renameDevice(String name) async {
    final sensor = _sensor;
    if (sensor == null) return;
    await sensor.writeName(name);
    if (!ref.mounted) return;
    state = state.copyWith(deviceName: name);
    ref.read(settingsProvider.notifier).setPairedName(name);
  }
}
