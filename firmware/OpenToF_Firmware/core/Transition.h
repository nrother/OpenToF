// A takeoff/landing event as reported by an algorithm, and the interface of anything that
// produces them (the real IMU pipeline in ImuSource.h, the simulator in DemoSource.h).
#pragma once

#include <stdint.h>

#include "HealthStatus.h"

enum TransitionType : uint8_t { TRANSITION_TAKEOFF, TRANSITION_LANDING };

struct Transition {
  TransitionType type;
  uint64_t timeUs;  // when it happened (device time)
};

class TransitionSource {
 public:
  virtual ~TransitionSource() {}
  // Returns true and fills `out` if a transition happened. Must not block.
  virtual bool poll(Transition& out) = 0;

  // Sources without a sample clock (demo) report the PLL as unavailable (this is the default value).
  virtual HealthStatus health() const { return HealthStatus{}; }

  // Algorithm name, published as the Device Information Software Revision string.
  virtual const char* name() const { return "unnamed"; }
};
