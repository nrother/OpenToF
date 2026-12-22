# XIAO MG24 Sense: UART backpowering and resets after USB removal

(AI write-up of the issue)

Investigated 2026-12-16–17 on a battery-powered OpenToF sensor with the Silicon Labs Arduino core 5.0.0,
**BLE (Arduino)** board configuration, 115200 baud and button wake-up on PA05.

**The sensor wakes from EM4, then resets.** After USB has been connected and removed, driving the MG24's
UART TX pin (PA08) high on wake was enough to reproduce an external pin reset, even without starting the
USART. Repeated resets make the sensor look as if it never woke up. Backpowering of the USB bridge is the
leading explanation; the current path and the source of the reset pulse have not been measured.

## Symptoms and recovery

The original reproduction was to put the sensor to sleep while charging, disconnect USB, then press the
OpenToF button to wake it. The red charge LED kept blinking after unplugging, and the sensor did not
become available over BLE. Pressing the board's RESET button or reconnecting USB restored operation.

Further tests showed that **USB need not be connected at sleep entry**. With serial debugging active,
connecting and then disconnecting USB while awake left the red LED dimly lit. Putting the sensor to sleep
in that state and waking it on battery also reproduced the failure. A battery-only start without the
intervening USB connection worked normally. Pressing RESET while the LED was dim cleared the glow, and it
stayed off after startup.

The red LED is driven by the charger, not by OpenToF. A dim glow with USB disconnected is **not** evidence
that the battery is charging. The orange user LED is the one used for diagnostics below.

## Firmware workaround

[OpenToF_Firmware.ino](../firmware/OpenToF_Firmware/OpenToF_Firmware.ino) addresses two different points
in the power cycle:

1. **Before sleep:** `sleepNow()` calls `Serial.end()` instead of `Serial.flush()`. This stopped the red LED
   from staying lit in sleep, but did not by itself fix wake-up. Adding a delay after shutdown did not help.
2. **On wake:** `setup()` skips `Serial.begin()` after EM4. This restored reliable wake-up in the reported
   tests. Serial logging remains unavailable until a normal reset or power cycle, even if USB is reconnected.
   Serial replay is unaffected because it disables deep sleep.

The workaround does not prevent the dim LED after unplugging USB while serial is active on a normal boot.
For battery operation without debug output, set `DEBUG_SERIAL` to `0` in
[FirmwareConfig.h](../firmware/OpenToF_Firmware/config/FirmwareConfig.h) and leave serial replay off.
Neither symptom was observed in that configuration.

### Why ending serial matters

[Button-mode EM4](../firmware/OpenToF_Firmware/core/DeepSleep.h) retains GPIO states during sleep and
releases them on wake. In core 5.0.0, `UARTClass::flush()` is empty. `UARTClass::end()` calls the XIAO's
`sl_serial_deinit()`, which shuts down the stream, clears USART routing and sets PA08 and PA09 to floating
inputs.

On startup, the compiled `sl_iostream_usart_init()` configures PA08 as push-pull high and PA09 as an input
with a pull-up before enabling USART0. No USB host handshake is involved. The diagnostic separates these
two GPIO operations from the rest of serial initialization.

## Reproduction and results

Upload [uart_wake_test.ino](../firmware/uart_wake_test/uart_wake_test.ino) using the
[firmware board settings](../firmware/README.md#setup). The sketch does not start BLE or the IMU. Leave
the battery connected and the serial monitor closed. Use the external PA05 button for sleep and wake,
not the onboard RESET button.

1. **Baseline:** Disconnect USB, press RESET and wait for steady orange. Tap PA05 to sleep.
2. **A — normal serial initialization:** Reset with USB connected, wait for steady orange, unplug USB,
   then tap PA05 to sleep.
3. **B — split GPIO test:** Start again with RESET and USB connected. Wait for steady orange, unplug USB,
   then hold PA05 until orange goes out (about two seconds) and release it to sleep.

For **each** trial, wait five seconds in sleep, tap PA05 to wake and watch both LEDs for ten seconds.
If the sensor keeps restarting, record the sequence before pressing RESET with USB still disconnected.

| Trial | Orange LED after wake | After manual RESET on battery |
|---|---|---|
| Baseline | 3 short → 4 short → steady | Not needed |
| A | 3 short → 1 long → 3 short → repeating long pulses | 1 long → steady |
| B | 1 short → 1 long → 1 short → repeating long pulses | 1 long → steady |

In A and B the red LED was dim after unplugging, off in sleep and off after the failed wake attempt.

**Reading the trace:** Short groups announce the next operation: 1 = drive TX high, 2 = add the RX
pull-up, 3 = call `Serial.begin()`. Four short pulses confirm that the call returned. A successful B run
would show 1 → 2 → 3 → 4 → steady.

On a non-EM4 boot the sketch reports the reset cause first: 1 long = reset pin, 2 long = a monitored
brownout flag, 3 long = other, including power-on. It then replays the checkpoint read and cleared from
`BURAM->RET[31]` at startup, if present. **The short group after a long pulse is a replay,
not another wake attempt.** Subsequent normal boots retry serial initialization without writing a new
wake checkpoint, explaining the repeating long pulses.

In B, the last saved checkpoint was 1. The sketch executed the following GPIO test and reset before
reaching the RX checkpoint:

```cpp
GPIO_PinModeSet(gpioPortA, 8, gpioModePushPull, 1);
delay(500);
```

This narrows the trigger to driving PA08 high under the tested conditions. Neither PA09's pull-up nor
USART initialization was required. The MG24 reported a reset-pin event, not a detected brownout. That
does not rule out a supply transient elsewhere on the board.

## Likely electrical mechanism

The [XIAO schematic](hardware/XIAO_MGM240S_KICAD_Prj.pdf) shows the following connections:

- **Page 4:** The battery can power the MG24 through the main regulator. The SAMD11 USB bridge has a
  separate supply, `D11_3V3`, from USB VBUS through U10 (SGM2040). VBUS also feeds the SGM40567 charger.
- **Page 5:** MG24 TX (PA08) connects directly to SAMD11 RX. The SAMD11 can pull the MG24 reset line
  low through Q3. The board's exposed 5 V pin is VIN, **not** raw USB VBUS.
- **Page 6:** The red half of D2 is fed from VBUS through R3 and controlled by the charger's
  `CHARGE_LED` output. The other half is the MG24 user LED on PA07.

With USB removed, a high PA08 may feed current into the unpowered SAMD11 through its RX input. Reverse
current through U10 could then explain the dim charge LED. If the partially powered bridge drives Q3,
the MG24 resets, releases PA08 and removes that source of current. On the next boot the firmware enables
TX again, potentially repeating the cycle. This fits the observed reset loop but does not yet explain
why prior USB power changes the outcome or why a manual reset clears it.

To confirm the mechanism, capture PA08 (TP9), MG24 RESET (TP4), `D11_3V3` (C32) and the gate of Q3
relative to GND (TP3) during test B. Compare with a battery-only start. A rise on the bridge supply
followed by Q3 turning on and RESET going low would support the proposed sequence. Measure VBUS at C31
separately to check the suspected reverse path. The LED and reset flags alone cannot identify that path.

An [independent XIAO MG24 report](https://forum.seeedstudio.com/t/xiao-mg24-deepsleep-wake-failure-after-serial-begin/291236)
describes similar USB-history-dependent wake failures and a dim LED with serial enabled. It corroborates
the symptoms, not the proposed circuit mechanism.
