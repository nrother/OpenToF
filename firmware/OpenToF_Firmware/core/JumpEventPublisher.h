// Assigns jump ids and drops (and logs) reports that break the takeoff/landing order.
#pragma once

#include <stdint.h>

#include "BleService.h"
#include "Logging.h"
#include "Transition.h"

static uint32_t usToMs(uint64_t us) { return (uint32_t)((us + 500) / 1000); }

class JumpEventPublisher {
 public:
  void handle(const Transition& t) {
    if (t.type == TRANSITION_TAKEOFF) {
      takeoff(t);
    } else {
      landing(t);
    }
  }

 private:
  bool _inJump = false;
  uint16_t _jumpId = 0;

  static void ignored(const char* why) { LOG(String("event ignored: ") + why); }

  void takeoff(const Transition& t) {
    if (_inJump) {
      ignored("takeoff while already airborne");
      return;
    }
    _jumpId++;
    _inJump = true;
    bleNotifyEvent(_jumpId, false, usToMs(t.timeUs));
    LOG(String("takeoff  jump=") + _jumpId + " t=" + usToMs(t.timeUs) + " ms");
  }

  void landing(const Transition& t) {
    if (!_inJump) {
      ignored("landing with no takeoff");
      return;
    }
    _inJump = false;
    bleNotifyEvent(_jumpId, true, usToMs(t.timeUs));
    LOG(String("landing  jump=") + _jumpId + " t=" + usToMs(t.timeUs) + " ms");
  }
};
