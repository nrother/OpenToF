// Standalone XIAO MG24 Sense diagnostic, Silicon Labs core 5.0.0, BLE (Arduino).
// Use the OpenToF button (PA05 to GND). No serial monitor is needed.
//
// Reset with USB connected. Wait for steady orange, unplug USB, then:
//   A: tap to sleep for a normal Serial.begin() on wake.
//   B: hold until orange goes out (2 s), release to sleep for the split test.
// Tap again to wake. Repeat from reset with USB connected for the other test.
//
// Orange groups announce the NEXT operation. Note the last group if it stops:
//   1 = drive TX high as GPIO only (B)
//   2 = also enable the RX pull-up (B)
//   3 = call Serial.begin() (A and B)
//   4 = Serial.begin() returned; then steady orange
// Long pulses mean a non-EM4 boot: 1 = pin reset, 2 = brownout, 3 = other
// (including power-on). Any retained stage follows as short pulses. If the
// test stops, press RESET to read it. A spontaneous boot is itself evidence.
// If USB recovers a stalled test, note whether it resumes or restarts.

#include <ArduinoLowPower.h>
#include "em_cmu.h"
#include "em_emu.h"
#include "em_gpio.h"

// Keep the trial choice and checkpoint across EM4, without writing flash.
// A power loss can erase the record; only accept tagged values.
constexpr uint32_t TAG = 0x55415200;
constexpr uint32_t NORMAL = TAG + 10;
constexpr uint32_t SPLIT = TAG + 11;

static void pulse(unsigned int ms) {
  digitalWrite(LED_BUILTIN, LED_BUILTIN_ACTIVE);
  delay(ms);
  digitalWrite(LED_BUILTIN, LED_BUILTIN_INACTIVE);
}

static void group(unsigned int count) {
  for (unsigned int i = 0; i < count; ++i) {
    pulse(100);
    delay(150);
  }
  delay(500);
}

static void checkpoint(unsigned int stage) {
  group(stage);
  BURAM->RET[31].REG = TAG + stage;
  __DSB();
}

void setup() {
  CMU_ClockEnable(cmuClock_BURAM, true);
  const uint32_t saved = BURAM->RET[31].REG;
  BURAM->RET[31].REG = 0;
  const uint32_t cause = get_system_reset_cause();
  const bool wake = (cause & EMU_RSTCAUSE_EM4) && !(cause & (EMU_RSTCAUSE_PIN | EMU_RSTCAUSE_POR));
  pinMode(PA5, INPUT_PULLUP);
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LED_BUILTIN_INACTIVE);

  if (!wake) {
    const uint32_t brownout = EMU_RSTCAUSE_DVDDBOD | EMU_RSTCAUSE_DVDDLEBOD |
                              EMU_RSTCAUSE_DECBOD | EMU_RSTCAUSE_AVDDBOD | EMU_RSTCAUSE_IOVDD0BOD;
    const int count = (cause & brownout) ? 2 : (cause & EMU_RSTCAUSE_PIN) ? 1 : 3;
    for (int i = 0; i < count; ++i) {
      pulse(800);
      delay(250);
    }
    delay(500);
    if (saved > TAG && saved <= TAG + 4) group(saved - TAG);
  } else {
    if (saved == SPLIT) {
      // Reproduce the two GPIO writes in sl_iostream_usart_init, without
      // creating an iostream, allocating DMA, or enabling USART0 yet.
      checkpoint(1);
      GPIO_PinModeSet(gpioPortA, 8, gpioModePushPull, 1);
      delay(500);
      checkpoint(2);
      GPIO_PinModeSet(gpioPortA, 9, gpioModeInputPull, 1);
      delay(500);
    }
    checkpoint(3);
  }
  Serial.begin(115200);
  if (wake) {
    BURAM->RET[31].REG = TAG + 4;
    group(4);
  }
  Serial.print("Reset cause (hex): ");
  Serial.println(cause, HEX);
  BURAM->RET[31].REG = 0;
  while (digitalRead(PA5) == LOW) delay(10);
  digitalWrite(LED_BUILTIN, LED_BUILTIN_ACTIVE);
}

void loop() {
  if (digitalRead(PA5) != LOW) return;
  const uint32_t start = millis();
  delay(30);
  if (digitalRead(PA5) != LOW) return;
  bool split = false;
  while (digitalRead(PA5) == LOW) {
    if (millis() - start >= 2000) {
      split = true;
      digitalWrite(LED_BUILTIN, LED_BUILTIN_INACTIVE);
    }
    delay(10);
  }
  digitalWrite(LED_BUILTIN, LED_BUILTIN_INACTIVE);
  Serial.end();
  delay(50);  // Let the button settle before arming active-low wake.
  BURAM->RET[31].REG = split ? SPLIT : NORMAL;
  GPIO_EM4WUExtIntConfig(gpioPortA, 5, 0, false, true);
  EMU_EM4Init_TypeDef em4 = EMU_EM4INIT_DEFAULT;
  em4.pinRetentionMode = emuPinRetentionEm4Exit;
  EMU_EM4Init(&em4);
  EMU_EnterEM4();
}
