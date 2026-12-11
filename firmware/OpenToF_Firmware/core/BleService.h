// The BLE GATT server: jump service, battery service, device information service.
// UUIDs and payload layouts are described in config/BleUuids.h.
#pragma once

#include <ArduinoBLE.h>

#include "../config/BleUuids.h"
#include "../config/FirmwareConfig.h"
#include "DeviceName.h"
#include "Logging.h"
#include "Micros64.h"
#include "Transition.h"

// Longest string a Device Information characteristic can hold.
static const int DIS_STRING_MAX = 32;
#define DIS_CHECK(s) static_assert(sizeof(s) - 1 <= DIS_STRING_MAX, #s " is too long for BLE")
DIS_CHECK(FIRMWARE_VERSION);
DIS_CHECK(HARDWARE_REVISION);
DIS_CHECK(MANUFACTURER_NAME);
DIS_CHECK(MODEL_NUMBER);

// ---- Jump service ----
static BLEService jumpService(UUID_JUMP_SERVICE);
static const int EVENT_FIXED_BYTES = 8;
static BLECharacteristic eventChar(UUID_EVENT, BLENotify, EVENT_FIXED_BYTES, false);
static BLECharacteristic nameChar(UUID_NAME, BLERead | BLEWrite, NAME_MAX_BYTES, false);
static BLECharacteristic healthChar(UUID_HEALTH, BLERead | BLENotify, HEALTH_BYTES, false);
static BLECharacteristic buttonChar(UUID_BUTTON, BLENotify, 1, false);
static BLEDescriptor eventDescription(SIG_DESC_USER_DESCRIPTION, DESC_EVENT);
static BLEDescriptor nameDescription(SIG_DESC_USER_DESCRIPTION, DESC_NAME);
static BLEDescriptor healthDescription(SIG_DESC_USER_DESCRIPTION, DESC_HEALTH);
static BLEDescriptor buttonDescription(SIG_DESC_USER_DESCRIPTION, DESC_BUTTON);

// ---- Battery service ----
static BLEService batteryService(SIG_SVC_BATTERY);
static BLEUnsignedCharCharacteristic batteryLevelChar(SIG_CHR_BATTERY_LEVEL, BLERead | BLENotify);

// ---- Device information service ----
static BLEService deviceInfoService(SIG_SVC_DEVICE_INFORMATION);
static BLEStringCharacteristic manufacturerNameChar(SIG_CHR_MANUFACTURER_NAME, BLERead,
                                                    DIS_STRING_MAX);
static BLEStringCharacteristic modelNumberChar(SIG_CHR_MODEL_NUMBER, BLERead, DIS_STRING_MAX);
static BLEStringCharacteristic serialNumberChar(SIG_CHR_SERIAL_NUMBER, BLERead, DIS_STRING_MAX);
static BLEStringCharacteristic hardwareRevisionChar(SIG_CHR_HARDWARE_REVISION, BLERead,
                                                    DIS_STRING_MAX);
static BLEStringCharacteristic firmwareRevisionChar(SIG_CHR_FIRMWARE_REVISION, BLERead,
                                                    DIS_STRING_MAX);
static BLEStringCharacteristic softwareRevisionChar(SIG_CHR_SOFTWARE_REVISION, BLERead,
                                                    DIS_STRING_MAX);

static void putU32LE(uint8_t* p, uint32_t v) {
  p[0] = (uint8_t)v;
  p[1] = (uint8_t)(v >> 8);
  p[2] = (uint8_t)(v >> 16);
  p[3] = (uint8_t)(v >> 24);
}

// Sends one event notification. Dropped by the stack if nobody is subscribed
static void bleNotifyEvent(uint16_t jumpId, bool landing, uint32_t timeMs) {
  uint8_t payload[EVENT_FIXED_BYTES];
  payload[0] = PROTOCOL_VERSION;
  payload[1] = (uint8_t)jumpId;
  payload[2] = (uint8_t)(jumpId >> 8);
  payload[3] = landing ? 1 : 0;
  putU32LE(payload + 4, timeMs);
  eventChar.writeValue(payload, sizeof(payload));
}

// Sends one button notification: 0 = short press, 1 = long press.
static void bleNotifyButtonPress(bool longPress) {
  uint8_t payload = longPress ? 1 : 0;
  buttonChar.writeValue(&payload, sizeof(payload));
}

static void bleSetBatteryLevel(uint8_t percent) { batteryLevelChar.writeValue(percent); }

static void bleSetHealth(HealthStatus health) {
  // Use the extended clock so uptime does not reset when millis() wraps.
  health.uptimeSeconds = static_cast<uint32_t>(micros64() / 1000000ULL);
  uint8_t payload[HEALTH_BYTES];
  encodeHealth(health, payload);
  healthChar.writeValue(payload, sizeof(payload));
}

static void onNameWritten(BLEDevice central, BLECharacteristic characteristic) {
  (void)central;
  uint8_t buf[NAME_MAX_BYTES + 1];
  const int len = characteristic.valueLength();
  bool ok = len >= 1 && len <= NAME_MAX_BYTES;
  if (ok) {
    characteristic.readValue(buf, len);
    ok = setDeviceName(buf, (size_t)len);
  }
  if (ok) {
    BLE.setLocalName(deviceName);
    BLE.setDeviceName(deviceName);
    LOG(String("Name set to: ") + deviceName);
  } else {
    // ArduinoBLE cannot reject a write, so restore the previous value.
    nameChar.writeValue((const uint8_t*)deviceName, strlen(deviceName));
    LOG("Rejected invalid device name");
  }
}

static void onConnected(BLEDevice central) {
  (void)central;
  LOG("BLE connected");
}

static void onDisconnected(BLEDevice central) {
  (void)central;
  LOG("BLE disconnected");
}

// Starts the BLE stack and registers all services.
// `algorithm` (the active jump detector or the demo) is described by the Device Information
// Software Revision String (cut to DIS_STRING_MAX bytes). Returns false if the stack fails to start.
// Advertising starts with bleStartAdvertising().
static bool bleBegin(const TransitionSource& algorithm) {
  if (!BLE.begin()) return false;
  BLE.setLocalName(deviceName);
  BLE.setDeviceName(deviceName);
  BLE.setAppearance(BLE_APPEARANCE);
  BLE.setAdvertisedService(jumpService);  // only the jump service is advertised (app scan filter)
  BLE.setAdvertisingInterval(BLE_ADV_INTERVAL);
  BLE.setConnectionInterval(BLE_CONN_INTERVAL_MIN, BLE_CONN_INTERVAL_MAX);

  // Descriptors must be attached before the service is added.
  eventChar.addDescriptor(eventDescription);
  nameChar.addDescriptor(nameDescription);
  healthChar.addDescriptor(healthDescription);
  buttonChar.addDescriptor(buttonDescription);

  jumpService.addCharacteristic(eventChar);
  jumpService.addCharacteristic(nameChar);
  jumpService.addCharacteristic(healthChar);
  jumpService.addCharacteristic(buttonChar);

  batteryService.addCharacteristic(batteryLevelChar);

  deviceInfoService.addCharacteristic(manufacturerNameChar);
  deviceInfoService.addCharacteristic(modelNumberChar);
  deviceInfoService.addCharacteristic(serialNumberChar);
  deviceInfoService.addCharacteristic(hardwareRevisionChar);
  deviceInfoService.addCharacteristic(firmwareRevisionChar);
  deviceInfoService.addCharacteristic(softwareRevisionChar);

  BLE.addService(jumpService);
  BLE.addService(batteryService);
  BLE.addService(deviceInfoService);

  nameChar.writeValue((const uint8_t*)deviceName, strlen(deviceName));
  nameChar.setEventHandler(BLEWritten, onNameWritten);

  manufacturerNameChar.writeValue(MANUFACTURER_NAME);
  modelNumberChar.writeValue(MODEL_NUMBER);
  serialNumberChar.writeValue(BLE.address());  // BLE device address: unique per chip
  hardwareRevisionChar.writeValue(HARDWARE_REVISION);
  firmwareRevisionChar.writeValue(FIRMWARE_VERSION);
  softwareRevisionChar.writeValue(String(algorithm.name()).substring(0, DIS_STRING_MAX));

  BLE.setEventHandler(BLEConnected, onConnected);
  BLE.setEventHandler(BLEDisconnected, onDisconnected);
  return true;
}

static void bleStartAdvertising() {
  BLE.advertise();
  LOG(String("Advertising as ") + deviceName);
}

// True while an app is connected (as of the last blePoll()).
static bool bleIsConnected = false;
static bool bleConnected() { return bleIsConnected; }

// Stops advertising and shuts the BLE stack down (before deep sleep).
static void bleEnd() {
  BLE.stopAdvertise();
  if (BLE.connected()) {
    LOG("Disconnecting BLE before sleep");
    if (!BLE.disconnect()) LOG("BLE disconnect request failed");

    // Let the controller process the disconnect before its HCI transport is deinitialized.
    const uint32_t disconnectStartedMs = millis();
    while (millis() - disconnectStartedMs < 100) {
      BLE.poll();
      delay(1);
    }
  }
  BLE.end();
}

// Call every loop(): services the stack and resumes advertising after a disconnect so the
// app can reconnect.
static void blePoll() {
  BLE.poll();
  const bool connected = BLE.connected();
  if (bleIsConnected && !connected) BLE.advertise();
  bleIsConnected = connected;
}
