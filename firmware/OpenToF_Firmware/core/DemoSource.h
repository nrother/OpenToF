// Demo source: simulated bouncing, no IMU involved (DEMO_MODE 1). Events are timestamped
// at the simulated physical event and delivered after a short detector-like delay.
#pragma once

#include <Arduino.h>

#include "../config/FirmwareConfig.h"
#include "Micros64.h"
#include "Transition.h"

class DemoSource : public TransitionSource {
 public:
  const char* name() const override { return "Demo (simulated jumps)"; }

  void begin() {
    _state = ON_BED;
    _nextPhysicalUs = micros64() + (uint64_t)DEMO_START_DELAY_MS * 1000ULL;
    _jumpsInBurst = 0;
    _count = 0;
    _head = 0;
  }

  bool poll(Transition& out) override {
    const uint64_t now = micros64();
    if (_count == 0 && now >= _nextPhysicalUs) simulateNextPhysicalEvent();
    if (_count == 0 || now < _queue[_head].dueUs) return false;
    out = _queue[_head].t;
    _head = (_head + 1) % QUEUE_SIZE;
    _count--;
    return true;
  }

 private:
  enum State { IN_AIR, ON_BED };
  struct Pending {
    uint64_t dueUs;  // when to hand it out
    Transition t;
  };
  static const int QUEUE_SIZE = 8;

  State _state = ON_BED;
  uint64_t _nextPhysicalUs = 0;
  uint16_t _jumpsInBurst = 0;
  Pending _queue[QUEUE_SIZE];
  int _head = 0;
  int _count = 0;

  // Queued in due-time order: every physical event's reports are due before the next one.
  void enqueue(uint64_t dueUs, TransitionType type, uint64_t timeUs) {
    if (_count >= QUEUE_SIZE) return;
    Pending& p = _queue[(_head + _count) % QUEUE_SIZE];
    p.dueUs = dueUs;
    p.t.type = type;
    p.t.timeUs = timeUs;
    _count++;
  }

  static uint64_t ms(long v) { return (uint64_t)v * 1000ULL; }

  void report(TransitionType type, uint64_t at, uint64_t delayUs) {
    enqueue(at + delayUs, type, at);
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
