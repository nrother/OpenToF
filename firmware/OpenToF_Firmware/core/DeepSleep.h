// Deep sleep (EM4) wakes directly from the active-low PA05 button (EM4WU0).
// Pin configuration resets on wake; the IMU is powered off during sleep.
// Including ArduinoLowPower.h also adds the core's escape hatch: holding DEEP_SLEEP_ESCAPE_PIN
// (D1) low during a reset keeps the device awake with the LED on, so it can be flashed.
#pragma once

#include <Arduino.h>
#include <ArduinoLowPower.h>  // escape hatch

#include "em_emu.h"
#include "em_gpio.h"
#include "../config/FirmwareConfig.h"

// True if this start is a wake-up from EM4. A reset-button press or power cycle while asleep
// is a normal start, so the device can always be woken by hand.
static bool wasWokenFromDeepSleep() {
  const uint32_t cause = get_system_reset_cause();
  return (cause & EMU_RSTCAUSE_EM4) && !(cause & (EMU_RSTCAUSE_PIN | EMU_RSTCAUSE_POR));
}

// Enters EM4 until the button wakes the MCU; RAM content is lost on wake.
static void deepSleepEnter() {
  GPIO_EM4WUExtIntConfig(gpioPortA, 5, 0, false, true);  // PA05 / EM4WU0, active low

  EMU_EM4Init_TypeDef em4Init = EMU_EM4INIT_DEFAULT;
  em4Init.pinRetentionMode = emuPinRetentionEm4Exit; // keep pad state (pull-ups) until end of EM4
  EMU_EM4Init(&em4Init);
  EMU_EnterEM4();
}
