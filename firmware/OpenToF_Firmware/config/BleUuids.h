// All BLE UUIDs and the protocol description of this firmware. Must match
// lib/data/ble/ble_protocol.dart in the app. All multi-byte values are little-endian.
#pragma once

#include <stdint.h>

// ============================================================================
// OpenToF custom protocol, version 3 (PROTOCOL_VERSION)
// ============================================================================
// see ../docs/PROTOCOL.md for details

#define PROTOCOL_VERSION 3

#define UUID_JUMP_SERVICE "6f70656e-546f-4600-0001-000000000000"
#define UUID_NAME "6f70656e-546f-4600-0004-000000000000"
#define UUID_EVENT "6f70656e-546f-4600-0005-000000000000"
#define UUID_HEALTH "6f70656e-546f-4600-000b-000000000000"
#define UUID_BUTTON "6f70656e-546f-4600-000c-000000000000"

// Payload values for UUID_BUTTON (one byte per gesture).
enum class ButtonGesture : uint8_t {
  ShortPress = 0,
  LongPress = 1,
  DoubleClick = 2,
  TripleClick = 3,
};

// Human-readable descriptions of the custom characteristics. They are sent as GATT
// "Characteristic User Description" descriptors (0x2901).
// A service cannot carry a description, the standard characteristics are well-known.
#define SIG_DESC_USER_DESCRIPTION "2901"
#define DESC_EVENT "Detected events"
#define DESC_NAME "Device name"
#define DESC_HEALTH "Device health"
#define DESC_BUTTON "Button press"

// ============================================================================
// Bluetooth SIG assigned 16-bit UUIDs (Assigned Numbers)
// ============================================================================

// ---- Used by this firmware -------------------------------------------------

// Battery Service 0x180F
#define SIG_SVC_BATTERY "180F"
#define SIG_CHR_BATTERY_LEVEL "2A19"  // Read/Notify, uint8 0..100 %

// Device Information Service 0x180A (all Read, UTF-8 strings)
#define SIG_SVC_DEVICE_INFORMATION "180A"
#define SIG_CHR_MANUFACTURER_NAME "2A29"
#define SIG_CHR_MODEL_NUMBER "2A24"
#define SIG_CHR_SERIAL_NUMBER "2A25"
#define SIG_CHR_HARDWARE_REVISION "2A27"
#define SIG_CHR_FIRMWARE_REVISION "2A26"
#define SIG_CHR_SOFTWARE_REVISION "2A28"  // name of the active jump-detection algorithm
