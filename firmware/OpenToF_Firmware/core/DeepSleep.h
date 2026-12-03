// Deep sleep (EM4) with wake-up on IMU motion or the button.
//
// The board does not connect the IMU's interrupt pins, so a timer (BURTC) wakes the
// MCU every SLEEP_POLL_INTERVAL_MS to check its latched wake-up flag in IMU mode. In
// button mode, the button is EM4WU0 and wakes the MCU directly; no timer is used.
//
// The IMU must stay powered in IMU mode to preserve the latched motion flag.
//   - EM4 is entered with pin retention "latch": every pad keeps the state during deep sleep,
//     so the IMU stays powered.
//   - After the reset the GPIO registers are back at their defaults while the pads are still
//     latched. deepSleepRestorePins() runs before main(). It restores the the pin configuration
//     again and only then releases the latch, so the pin never drops.
// In button mode the pull-up on the button need to stay enabled.
//   - EM4 is entered with pin retention "em4Exit": every pad keeps the state during deep sleep,
//     but is reset after wakeup.
// Including ArduinoLowPower.h also adds the core's escape hatch: holding DEEP_SLEEP_ESCAPE_PIN
// (D1) low during a reset keeps the device awake with the LED on, so it can be flashed.
#pragma once

#include <Arduino.h>
#include <ArduinoLowPower.h>  // BURTC interrupt handler + escape hatch

#include "em_burtc.h"
#include "em_cmu.h"
#include "em_emu.h"
#include "em_gpio.h"
#include "em_rmu.h"

#include "../config/FirmwareConfig.h"

#if !BUTTON_WAKEUP_ENABLED
// Runs just before main(): there is a stack, but sl_system_init() has not run yet, so only
// emlib works here (no Arduino API, no RTOS).
// Re-enable IMU power then unlatch the GPIOs.
static void __attribute__((constructor)) deepSleepRestorePins() {
  if (RMU_ResetCauseGet() & EMU_RSTCAUSE_EM4) {
    CMU_ClockEnable(cmuClock_GPIO, true);
    GPIO_PinModeSet(gpioPortD, 5, gpioModePushPull, 1);  // IMU_POWER_PIN (PD5) = output high
  }
  EMU_UnlatchPinRetention();
}
#endif

// True if this start is a wake-up from EM4. A reset-button press or power cycle while asleep
// is a normal start, so the device can always be woken by hand.
static bool wasWokenFromDeepSleep() {
  const uint32_t cause = get_system_reset_cause();
  return (cause & EMU_RSTCAUSE_EM4) && !(cause & (EMU_RSTCAUSE_PIN | EMU_RSTCAUSE_POR));
}

#if BUTTON_WAKEUP_ENABLED
// Enters EM4 with all pads hold until wakeup; does not return. RAM content is lost on wake.
static void deepSleepEnter() {
  GPIO_Port_TypeDef hw_port = getSilabsPortFromArduinoPin(BUTTON_PIN);
  uint32_t hw_pin = getSilabsPinFromArduinoPin(BUTTON_PIN);
  GPIO_EM4WUExtIntConfig(hw_port, hw_pin, 0, false, true);  // PA05 / EM4WU0, active low

  EMU_EM4Init_TypeDef em4Init = EMU_EM4INIT_DEFAULT;
  em4Init.pinRetentionMode = emuPinRetentionEm4Exit;
  EMU_EM4Init(&em4Init);
  EMU_EnterEM4();
}
#else
// Enters EM4 with all pads latched; does not return. The device restarts from the reset vector
// after SLEEP_POLL_INTERVAL_MS (RAM content is lost).
static void deepSleepEnter() {
  CMU_ClockSelectSet(cmuClock_EM4GRPACLK, cmuSelect_ULFRCO);  // 1 kHz: one tick = 1 ms
  CMU_ClockEnable(cmuClock_BURTC, true);
  CMU_ClockEnable(cmuClock_BURAM, true);

  BURTC_Init_TypeDef burtcInit = BURTC_INIT_DEFAULT;
  burtcInit.compare0Top = true;  // reset the counter when it reaches the compare value
  burtcInit.em4comp = true;      // compare match wakes from EM4 (causes a reset)
  BURTC_Init(&burtcInit);

  BURTC_CounterReset();
  BURTC_CompareSet(0, SLEEP_POLL_INTERVAL_MS);
  BURTC_IntEnable(BURTC_IEN_COMP);
  NVIC_EnableIRQ(BURTC_IRQn);
  BURTC_Enable(true);

  EMU_EM4Init_TypeDef em4Init = EMU_EM4INIT_DEFAULT;
  em4Init.pinRetentionMode = emuPinRetentionLatch;
  EMU_EM4Init(&em4Init);
  EMU_EnterEM4();
}
#endif
