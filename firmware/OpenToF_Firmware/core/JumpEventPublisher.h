// Turns the algorithm's takeoff/landing reports into BLE events: assigns jump ids and enforces
// that takeoffs and landings alternate. A takeoff while in the air or a landing while on the
// bed is dropped (and logged). Every event is final.
#pragma once

#include <stdint.h>

#include "BleService.h"
#include "Logging.h"
#include "Transition.h"

static uint32_t usToMs(uint64_t us) { return (uint32_t)((us + 500) / 1000); }

class JumpEventPublisher {
 public:
  void handle(const Transition& t) {
    const bool isLanding = t.type == TRANSITION_LANDING;
    if (isLanding != _inAir) {
      LOG(isLanding ? "event ignored: landing while on the bed"
                    : "event ignored: takeoff while in the air");
      return;
    }
    if (isLanding) {
      _inAir = false;
    } else {
      _inAir = true;
      _jumpId++;  // the first jump gets id 1
    }
    const uint32_t ms = usToMs(t.timeUs);
    bleNotifyEvent(_jumpId, isLanding, ms);
    LOG(String(isLanding ? "landing  " : "takeoff  ") + "jump=" + _jumpId + " t=" + ms + " ms");
  }

 private:
  bool _inAir = false;
  uint16_t _jumpId = 0;
};
