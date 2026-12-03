// Demo source: simulated bouncing, no IMU involved (DEMO_MODE 1). Events are timestamped
// at the simulated physical event and delivered after a short detector-like delay.
#pragma once

#include <Arduino.h>

#include "../config/FirmwareConfig.h"
#include "Micros64.h"
#include "Transition.h"

class DemoSource : public TransitionSource {
 public:
  explicit DemoSource(TransitionListener& listener) : _listener(listener) {}

  const char* name() const override { return "Demo (simulated jumps)"; }

  void begin() {
    _state = ON_BED;
    _nextPhysicalUs = micros64() + (uint64_t)DEMO_START_DELAY_MS * 1000ULL;
    _jumpsInBurst = 0;
    _pending = false;
  }

  void poll() override {
    const uint64_t now = micros64();
    if (_pending) {
      if (now < _pendingDueUs) return;
      _listener.onTransition(_pendingType, _pendingTimeUs);
      _pending = false;
      return;
    }
    if (now >= _nextPhysicalUs) simulateNextPhysicalEvent();
  }

 private:
  enum State { IN_AIR, ON_BED };

  TransitionListener& _listener;
  State _state = ON_BED;
  uint64_t _nextPhysicalUs = 0;
  uint16_t _jumpsInBurst = 0;
  bool _pending = false;
  TransitionType _pendingType = TRANSITION_TAKEOFF;
  uint64_t _pendingTimeUs = 0;
  uint64_t _pendingDueUs = 0;

  static uint64_t ms(long v) { return (uint64_t)v * 1000ULL; }

  void report(TransitionType type, uint64_t at, uint64_t delayUs) {
    _pendingType = type;
    _pendingTimeUs = at;
    _pendingDueUs = at + delayUs;
    _pending = true;
  }

  void simulateNextPhysicalEvent() {
    const uint64_t at = _nextPhysicalUs;
    if (_state == ON_BED) {
      const uint64_t flightUs = ms(random(1000, 1600));
      report(TRANSITION_TAKEOFF, at, ms(random(80, 111)));
      _state = IN_AIR;
      _nextPhysicalUs = at + flightUs;
    } else {
      report(TRANSITION_LANDING, at, ms(random(30, 121)));
      _state = ON_BED;
      if (++_jumpsInBurst >= DEMO_BURST_JUMPS) {
        _jumpsInBurst = 0;
        _nextPhysicalUs = at + ms(DEMO_REST_MS);  // standing still
      } else {
        _nextPhysicalUs = at + ms(random(150, 250));  // bed contact
      }
    }
  }
};
