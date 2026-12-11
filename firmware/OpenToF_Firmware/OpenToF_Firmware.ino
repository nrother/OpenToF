/*
 * OpenToF sensor firmware
 * Board: Seeed XIAO MG24 Sense (EFR32MG24, onboard LSM6DS3TR-C IMU)
 *
 * Arduino IDE setup
 *   Boards manager URL : https://siliconlabs.github.io/arduino/package_arduinosilabs_index.json
 *   Board package      : "Silicon Labs" -> board "XIAO MG24 Sense"
 *   Tools > Protocol stack : "BLE (Arduino)"        (NOT "BLE (Silabs)")
 *   Libraries          : ArduinoBLE, "Seeed Arduino LSM6DS3" (>= 2.0.8)
 */

// Built-in jump detector.
#include "algorithms/TofNetJumpDetector.h"
typedef TofNetJumpDetector ActiveJumpDetector;

#include "config/FirmwareConfig.h"
#include "core/BatteryMonitor.h"
#include "core/BleService.h"
#include "core/DeepSleep.h"
#include "core/DemoSource.h"
#include "core/DeviceName.h"
#include "core/ImuSource.h"
#include "core/JumpEventPublisher.h"
#include "core/Logging.h"
#include "core/SerialReplaySource.h"

static ActiveJumpDetector detector;
static JumpEventPublisher publisher;
static ImuSource imuSource(detector, publisher);
#if DEMO_MODE
static DemoSource demoSource(publisher);
#endif
#if SERIAL_REPLAY_MODE
static SerialReplaySource serialReplaySource(detector, publisher);
#endif
static TransitionSource* source = nullptr;
static BatteryMonitor battery;

static void fatalBlink(const char* message) {
  LOG(message);
  while (true) {  // fast blink forever
    digitalWrite(LED_BUILTIN, LED_BUILTIN_ACTIVE);
    delay(100);
    digitalWrite(LED_BUILTIN, LED_BUILTIN_INACTIVE);
    delay(100);
  }
}

// Blinks the LED `times` times (`ms` on, `ms` off) and leaves it off.
static void blinkLed(int times, int ms) {
  for (int i = 0; i < times; i++) {
    digitalWrite(LED_BUILTIN, LED_BUILTIN_ACTIVE);
    delay(ms);
    digitalWrite(LED_BUILTIN, LED_BUILTIN_INACTIVE);
    delay(ms);
  }
}

// Update the LED: steady on while an app is connected, slow blinking while waiting
// for connection. Must be called once per loop()
static void updateStatusLed() {
  static bool wasOn = false;
  const bool on = bleConnected() ||
                  millis() % (LED_WAITING_ON_MS + LED_WAITING_OFF_MS) < LED_WAITING_ON_MS;
  if (on == wasOn) return;
  wasOn = on;
  digitalWrite(LED_BUILTIN, on ? LED_BUILTIN_ACTIVE : LED_BUILTIN_INACTIVE);
}

#if DEEP_SLEEP_ACTIVE
// Goes to deep sleep now; a connected app is disconnected first. Returns if IMU wake setup fails.
static void sleepNow() {
#if !BUTTON_WAKEUP_ENABLED
  if (!imuSource.armWakeOnMotion()) {
    // Without a working wake-up source the device would sleep forever: stay awake instead.
    if (!imuSource.begin()) fatalBlink("IMU wake-up setup failed");
    return;
  }
#endif
  bleEnd();
  blinkLed(6, 150);  // going to sleep now

  // Every pad keeps its current state during sleep (see DeepSleep.h).
  digitalWrite(LED_BUILTIN, LED_BUILTIN_INACTIVE);
  digitalWrite(BATTERY_ENABLE_ADC_PIN, LOW);
  digitalWrite(RF_SWITCH_POWER_PIN, LOW);
#if BUTTON_WAKEUP_ENABLED
  // turn the IMU off when the wakeup source is the button
  digitalWrite(IMU_POWER_PIN, LOW);
#endif
#if DEBUG_SERIAL
  Serial.flush();
#endif

#if BUTTON_WAKEUP_ENABLED
  // The button is the active-low EM4 wake source; entering EM4 while it is held
  // would immediately wake the MCU again. Wait for the user to release the button.
  while (digitalRead(BUTTON_PIN) == LOW) delay(10);
#endif

  deepSleepEnter();
}
#endif

static void pollButton() {
  static bool rawPressed = false;
  static bool pressed = false;
  static uint32_t rawChangedMs = 0;
  static uint32_t pressedAtMs = 0;

  const uint32_t now = millis();
  const bool nextRawPressed = digitalRead(BUTTON_PIN) == LOW;
  if (nextRawPressed != rawPressed) {
    rawPressed = nextRawPressed;
    rawChangedMs = now;
  }
  if (rawPressed != pressed && now - rawChangedMs >= BUTTON_DEBOUNCE_MS) {
    // there was a real change
    pressed = rawPressed;
    if (pressed) {
      pressedAtMs = now;
    } else {
      // button was released
      const uint32_t heldMs = rawChangedMs - pressedAtMs;
      const bool longPress = heldMs >= BUTTON_SHORT_PRESS_MAX_MS;
      LOG(longPress ? "Long button press" : "Short button press");
      bleNotifyButtonPress(longPress);
    }
  }

#if DEEP_SLEEP_ACTIVE
  if (pressed && now - pressedAtMs > BUTTON_SLEEP_HOLD_MS) {
    LOG("Button held, going to deep sleep");
    sleepNow();
    return; // will not be reached
  }
#endif
}

#if DEEP_SLEEP_ACTIVE
// Go to deep sleep after SLEEP_AFTER_IDLE_MS without a BLE connection and without
// a takeoff/landing (`activity = true`). Must be called once per loop().
static void sleepWhenIdleOrAsked(bool activity) {
  static uint32_t lastActiveMs = 0;
  if (activity || bleConnected()) lastActiveMs = millis();

  if (millis() - lastActiveMs >= SLEEP_AFTER_IDLE_MS) {
    LOG("Idle, going to deep sleep");
  } else {
    return;
  }
  sleepNow();
  lastActiveMs = millis();  // still awake (sleep failed): try again after a full idle time
}
#endif

void setup() {
#if DEEP_SLEEP_ACTIVE
  // In IMU wake mode: only ask the IMU for motion and sleep again if there was none.
  // This should be as fast as possible to save power
  const bool wokenFromDeepSleep = wasWokenFromDeepSleep();
#if !BUTTON_WAKEUP_ENABLED
  if (wokenFromDeepSleep && !imuSource.motionSinceSleep()) deepSleepEnter();
#endif
#endif

#if DEBUG_SERIAL || SERIAL_REPLAY_MODE
  Serial.begin(SERIAL_BAUD);
#endif
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LED_BUILTIN_INACTIVE);
  LOG(String("OpenToF firmware ") + FIRMWARE_VERSION + " (hardware " + HARDWARE_REVISION + ")");
#if DEEP_SLEEP_ACTIVE
  if (wokenFromDeepSleep) {
    LOG("Woke up from deep sleep");
    blinkLed(3, 80);
  }
#endif

  // Antenna switch: select the onboard antenna, activate switch
  pinMode(RF_SWITCH_PIN, OUTPUT);
  digitalWrite(RF_SWITCH_PIN, LOW);
  pinMode(RF_SWITCH_POWER_PIN, OUTPUT);
  digitalWrite(RF_SWITCH_POWER_PIN, HIGH);

#if SERIAL_REPLAY_MODE
  source = &serialReplaySource;
#elif DEMO_MODE
  source = &demoSource;
#else
  source = &imuSource;
#endif
  LOG(String("Algorithm: ") + source->name());

  augmentDefaultDeviceName();
  loadDeviceName();

  if (!bleBegin(*source)) fatalBlink("BLE init failed");

  if (battery.update(true)) bleSetBatteryLevel(battery.percent());

#if DEMO_MODE
  LOG("DEMO MODE: simulated jumps, IMU not used");
  demoSource.begin();
#elif SERIAL_REPLAY_MODE
  LOG("SERIAL REPLAY MODE: waiting for IMU samples on Serial");
  serialReplaySource.begin();
#else
  if (!imuSource.begin()) fatalBlink("IMU init failed");
#endif

  bleSetHealth(source->health());
  bleStartAdvertising();
}

void loop() {
  blePoll();
  pollButton();

  source->poll();
  const bool activity = publisher.takeActivity();

  if (battery.update(false)) bleSetBatteryLevel(battery.percent());

  static uint32_t lastHealthMs = 0;
  const uint32_t now = millis();
  if (now - lastHealthMs >= HEALTH_INTERVAL_MS) {
    bleSetHealth(source->health());
    lastHealthMs = now;
  }

  updateStatusLed();

#if DEEP_SLEEP_ACTIVE
  sleepWhenIdleOrAsked(activity);
#endif
}
