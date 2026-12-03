// Assigns jump ids and drops (and logs) reports that break the takeoff/landing order.
#pragma once

#include <stdint.h>

#include "BleService.h"
#include "Logging.h"
#include "Transition.h"

static uint32_t usToMs(uint64_t us) { return (uint32_t)((us + 500) / 1000); }

class JumpEventPublisher : public TransitionListener {
 public:
  void onTransition(TransitionType type, uint64_t timeUs) override {
    _activity = true;
    if (type == TRANSITION_TAKEOFF) {
      takeoff(timeUs);
    } else {
      landing(timeUs);
    }
  }

  bool takeActivity() {
    const bool activity = _activity;
    _activity = false;
    return activity;
  }

 private:
  bool _activity = false;
  bool _inJump = false;
  uint16_t _jumpId = 0;

  static void ignored(const char* why) { LOG(String("event ignored: ") + why); }

  void takeoff(uint64_t timeUs) {
    if (_inJump) {
      ignored("takeoff while already airborne");
      return;
    }
    _jumpId++;
    _inJump = true;
    bleNotifyEvent(_jumpId, false, usToMs(timeUs));
    LOG(String("takeoff  jump=") + _jumpId + " t=" + usToMs(timeUs) + " ms");
  }

  void landing(uint64_t timeUs) {
    if (!_inJump) {
      ignored("landing with no takeoff");
      return;
    }
    _inJump = false;
    bleNotifyEvent(_jumpId, true, usToMs(timeUs));
    LOG(String("landing  jump=") + _jumpId + " t=" + usToMs(timeUs) + " ms");
  }
};
