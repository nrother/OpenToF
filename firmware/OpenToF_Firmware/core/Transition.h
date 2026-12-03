// A takeoff/landing event as reported by an algorithm, and the interface of anything that
// produces them (the real IMU pipeline in ImuSource.h, the simulator in DemoSource.h).
#pragma once

#include <stdint.h>

#include "HealthStatus.h"

enum TransitionType : uint8_t { TRANSITION_TAKEOFF, TRANSITION_LANDING };

class TransitionListener {
 public:
  virtual ~TransitionListener() {}
  virtual void onTransition(TransitionType type, uint64_t timeUs) = 0;
};

class TransitionSource {
 public:
  virtual ~TransitionSource() {}
  // Processes the currently available input.
  virtual void poll() = 0;

  // Sources without a sample clock (demo) report the PLL as unavailable (this is the default value).
  virtual HealthStatus health() const { return HealthStatus{}; }

  // Algorithm name, published as the Device Information Software Revision string.
  virtual const char* name() const { return "unnamed"; }
};
