import 'dart:async';
import 'dart:math' as math;

import '../../domain/sensor_events.dart';
import '../../domain/sensor_health.dart';
import 'sensor.dart';

/// Debug-only simulated sensor. Never selected in release builds.
///
/// Speaks protocol 3 like the real firmware's demo mode: takeoff and landing
/// events on its own device clock, sharing a jump id per jump. [emitJump]
/// sends one jump right away, [startBouncing] keeps jumping like a gymnast.
/// [restart] simulates a sensor reboot.
class MockSensor implements Sensor {
  MockSensor({
    this.id = 'mock-1',
    this._name = 'OpenToF-Mock',
    DateTime Function()? clock,
    int seed = 1,
  }) : _clock = clock ?? DateTime.now,
       _random = math.Random(seed) {
    _epoch = _clock();
  }

  @override
  final String id;
  String _name;
  final DateTime Function() _clock;
  final math.Random _random;
  late DateTime _epoch;

  final _events = StreamController<JumpEvent>.broadcast();
  final _buttonPresses = StreamController<ButtonPressEvent>.broadcast();
  final _battery = StreamController<int>.broadcast();
  final _health = StreamController<SensorHealth>.broadcast();
  final _unsupported = StreamController<int>.broadcast();
  final _state = StreamController<SensorConnectionState>.broadcast();

  SensorConnectionState _current = SensorConnectionState.disconnected;
  bool _wantConnected = false;
  int _batteryLevel = 100;

  /// Simulated PLL state (the real one locks within seconds of boot).
  bool pllLocked = true;

  // Device-side jump bookkeeping (like the firmware's JumpEventPublisher).
  int _jumpId = 0;
  int? _takeoffMs;
  int? _lastLandingMs;
  int _lastEventMs = 0;

  Timer? _bounceTimer;
  bool _inAir = false;

  @override
  Stream<JumpEvent> get events => _events.stream;
  @override
  Stream<ButtonPressEvent> get buttonPresses => _buttonPresses.stream;
  @override
  Stream<int> get batteryLevel => _battery.stream;
  @override
  Stream<SensorHealth> get health => _health.stream;
  @override
  Stream<int> get unsupportedProtocol => _unsupported.stream;
  @override
  Stream<SensorConnectionState> get connectionState => _state.stream;
  @override
  SensorConnectionState get currentConnectionState => _current;

  bool get isBouncing => _bounceTimer != null;

  @override
  Future<void> connect() async {
    _wantConnected = true;
    _setState(SensorConnectionState.connecting);
    await Future<void>.delayed(const Duration(milliseconds: 300));
    if (!_wantConnected) return;
    _setState(SensorConnectionState.connected);
    _battery.add(_batteryLevel);
    _batteryTimer ??= Timer.periodic(const Duration(seconds: 30), (_) {
      if (_batteryLevel > 0) _batteryLevel--;
      if (_current == SensorConnectionState.connected) {
        _battery.add(_batteryLevel);
      }
    });
    _emitHealth();
    _healthTimer ??= Timer.periodic(
      const Duration(seconds: 1),
      (_) => _emitHealth(),
    );
  }

  Timer? _batteryTimer;
  Timer? _healthTimer;

  /// Like the firmware: 416 Hz nominal, uptime counted from the last (re)boot.
  void _emitHealth() {
    if (_current != SensorConnectionState.connected) return;
    _health.add(
      SensorHealth(
        pllLocked: pllLocked,
        pllFrequencyHz: pllLocked ? 416.125 : 416,
        uptimeSeconds: _clock().difference(_epoch).inSeconds,
      ),
    );
  }

  @override
  Future<void> disconnect() async {
    _wantConnected = false;
    stopBouncing();
    _batteryTimer?.cancel();
    _batteryTimer = null;
    _healthTimer?.cancel();
    _healthTimer = null;
    _setState(SensorConnectionState.disconnected);
  }

  @override
  Future<String?> readName() async => _name;

  @override
  Future<void> writeName(String name) async => _name = name;

  @override
  Future<DeviceInfo> readDeviceInfo() async => const DeviceInfo(
    manufacturerName: 'OpenToF',
    modelNumber: 'OpenToF Sensor (simulated)',
    serialNumber: 'MOCK-0001',
    hardwareRevision: '0.1',
    firmwareRevision: '0.9.0',
    softwareRevision: 'MockJumpDetector',
  );

  // ---- Simulation controls (debug UI / tests) ----

  void emitButtonPress(ButtonPressType type) {
    if (_current != SensorConnectionState.connected) return;
    _buttonPresses.add(ButtonPressEvent(type: type, receivedAt: _clock()));
  }

  /// Emits one complete jump immediately: takeoff, then landing. Contact
  /// time is measured from the previous landing (unknown for the first jump).
  void emitJump({int? flightMs, int? contactMs}) {
    emitTakeoff(contactMs: contactMs);
    emitLanding(flightMs: flightMs);
  }

  /// Starts a new jump [contactMs] after the previous landing (random if
  /// null; now for the first jump).
  void emitTakeoff({int? contactMs}) {
    _jumpId = (_jumpId + 1) & 0xFFFF;
    final last = _lastLandingMs;
    _takeoffMs = last == null
        ? math.max(_nowMs(), _lastEventMs)
        : last + (contactMs ?? 150 + _random.nextInt(100));
    _send(JumpEventType.takeoff, _takeoffMs!);
  }

  /// Lands the current jump [flightMs] after its takeoff (random if null).
  void emitLanding({int? flightMs}) {
    final takeoff = _takeoffMs;
    if (takeoff == null) return;
    final landing = takeoff + (flightMs ?? 1000 + _random.nextInt(600));
    _takeoffMs = null;
    _lastLandingMs = landing;
    _send(JumpEventType.landing, landing);
  }

  /// Consumes a jump id without sending anything (a jump the app never
  /// hears of): the next jump shows a gap.
  void dropNextJump() => _jumpId = (_jumpId + 1) & 0xFFFF;

  /// Continuously bounces like a gymnast: contact, takeoff, flight, landing...
  void startBouncing() {
    if (_bounceTimer != null) return;
    _bounceTimer = Timer(Duration.zero, _bounceStep);
  }

  void stopBouncing() {
    _bounceTimer?.cancel();
    _bounceTimer = null;
    _inAir = false;
  }

  void _bounceStep() {
    if (_bounceTimer == null) return;
    final int wait;
    if (_inAir) {
      final takeoff = _takeoffMs;
      emitLanding(
        flightMs: takeoff == null ? null : math.max(0, _nowMs() - takeoff),
      );
      wait = 150 + _random.nextInt(100); // bed contact
    } else {
      final last = _lastLandingMs;
      // Contact and flight are the real times since the last event, so the
      // device clock stays in step with the phone's.
      emitTakeoff(
        contactMs: last == null ? null : math.max(0, _nowMs() - last),
      );
      wait = 1000 + _random.nextInt(600); // flight
    }
    _inAir = !_inAir;
    _bounceTimer = Timer(Duration(milliseconds: wait), _bounceStep);
  }

  int _nowMs() => _clock().difference(_epoch).inMilliseconds;

  void _send(JumpEventType type, int deviceTimeMs) {
    if (deviceTimeMs > _lastEventMs) _lastEventMs = deviceTimeMs;
    if (_current != SensorConnectionState.connected) return; // lost
    _events.add(
      JumpEvent(
        jumpId: _jumpId,
        type: type,
        deviceTimeMs: deviceTimeMs,
        receivedAt: _clock(),
      ),
    );
  }

  /// Simulates a BLE drop; events that occur meanwhile are lost.
  void simulateDisconnect() => _setState(SensorConnectionState.disconnected);

  void simulateReconnect() {
    if (!_wantConnected) return;
    _setState(SensorConnectionState.connected);
    _battery.add(_batteryLevel);
    _emitHealth();
  }

  /// Simulates an event from firmware speaking another protocol version
  /// (the app drops it and warns).
  void emitForeignProtocol([int protocol = 1]) {
    if (_current == SensorConnectionState.connected) _unsupported.add(protocol);
  }

  /// Reboots the sensor. Like the real one it starts over (device clock and
  /// jump ids from zero) and the app reconnects.
  void restart() {
    _epoch = _clock();
    _jumpId = 0;
    _takeoffMs = null;
    _lastLandingMs = null;
    _lastEventMs = 0;
    simulateReconnect();
  }

  void setBatteryLevel(int level) {
    _batteryLevel = level.clamp(0, 100);
    if (_current == SensorConnectionState.connected) {
      _battery.add(_batteryLevel);
    }
  }

  void _setState(SensorConnectionState s) {
    if (_current == s) return;
    _current = s;
    _state.add(s);
  }

  /// Only disconnects: the mock is a shared singleton that must survive
  /// session rebuilds. Use [close] to release the streams for good.
  @override
  Future<void> dispose() => disconnect();

  Future<void> close() async {
    await disconnect();
    await _events.close();
    await _buttonPresses.close();
    await _battery.close();
    await _health.close();
    await _unsupported.close();
    await _state.close();
  }
}

class MockSensorBackend implements SensorBackend {
  MockSensorBackend({MockSensor? sensor}) : sensor = sensor ?? MockSensor();

  final MockSensor sensor;

  @override
  Stream<List<DiscoveredSensor>> scan({
    Duration timeout = const Duration(seconds: 10),
  }) async* {
    await Future<void>.delayed(const Duration(milliseconds: 500));
    yield [DiscoveredSensor(id: sensor.id, name: 'OpenToF-Mock', rssi: -50)];
  }

  @override
  Future<void> stopScan() async {}

  @override
  Sensor open(String deviceId) => sensor;
}
