# OpenToF BLE protocol (version 3)
- All multi-byte values are **little-endian**.
- The 128-bit UUIDs spell `open-ToF` and differ only in the fourth group (`6f70656e-546f-4600-XXXX-000000000000`).
- The sensor advertises the Jump service; the app scans for that UUID.
- The protocol version (`proto`) is in every event.

## Services

### Jump service `6f70656e-546f-4600-0001-000000000000`

| Characteristic | UUID | Properties | Content |
|---|---|---|---|
| Event | `6f70656e-546f-4600-0005-000000000000` | Notify | One takeoff/landing event, see below |
| Device name | `6f70656e-546f-4600-0004-000000000000` | Read/Write | UTF-8, 1–20 bytes, stored in flash; default `OpenToF` |
| Health | `6f70656e-546f-4600-000b-000000000000` | Read/Notify | PLL status, frequency and uptime, extensible layout below |

- UUIDs `0002`/`0003` (protocol 0) and `0007`–`0009` (Fields, Reasons, Confidence kind; protocol 2) are retired
  and not reused.
- An invalid name write is silently ignored by the firmware.
- Every custom characteristic has a *Characteristic User Description* descriptor (`0x2901`) with a description.

### Standard services (Bluetooth SIG UUIDs)

| Service | Characteristic | UUID | Value |
|---|---|---|---|
| Battery `180F` | Battery Level | `2A19` | uint8 0–100 %, Read/Notify |
| Device Information `180A` | Manufacturer Name | `2A29` | `OpenToF` |
| | Model Number | `2A24` | `OpenToF Sensor` |
| | Serial Number | `2A25` | BLE device address |
| | Hardware Revision | `2A27` | `HARDWARE_REVISION` (currently `0.1`) |
| | Firmware Revision | `2A26` | `FIRMWARE_VERSION`, e.g. `0.6.0` |
| | Software Revision | `2A28` | Name of the active detection algorithm (≤ 32 bytes) |
| Generic Access `1800` | Appearance | `2A01` | `0x0540` (Generic Sensor) |

There is no charging state: the board's charger only drives the red LED and the MCU can't read it.

## Health layout

Information about device health.

| Bytes | Field | Type | Meaning |
|---|---|---|---|
| 0 | `health_version` | u8 | Health layout version (1), independent of the event protocol version |
| 1 | `flags` | u8 | Bit 0: PLL available; bit 1: PLL locked; remaining bits reserved (currently zero) |
| 2–5 | `pll_frequency_millihz` | u32 | PLL sample frequency in 0.001 Hz, rounded to the nearest mHz |
| 6–9 | `uptime_seconds` | u32 | Whole seconds since boot |

While acquiring, the frequency is the initial estimate (416 Hz).
Demo mode has no PLL; both flags and frequency are zero. When bit 0 is clear, clients should treat PLL values as unavailable.

## Event layout

8 bytes:

| Bytes | Field | Type | Meaning |
|---|---|---|---|
| 0 | `proto` | u8 | Protocol version (3) |
| 1–2 | `jump_id` | u16 | +1 per new jump (wraps); takeoff and landing of a jump share it |
| 3 | `kind` | u8 | bit 0: 0 = takeoff, 1 = landing; bits 1–7 reserved (zero) |
| 4–7 | `t_ms` | u32 | Time of the event in ms since the sensor started |

## Event rules

- Every event is final: there are no provisional estimates, corrections or retractions.
- Takeoffs and landings alternate. A takeoff starts a new jump id; the landing that follows carries the same id. The
  firmware drops (and logs) detector reports that break this order.
- A jump id that skips ahead means events were lost (e.g. while disconnected). An id far behind the last one, or an
  event time lower than the last one, means the sensor restarted.
