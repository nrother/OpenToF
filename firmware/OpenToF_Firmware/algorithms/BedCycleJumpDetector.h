// ============================================================================
// BedCycleJumpDetector -- causal "bed-cycle" jump detector (accel + gyro),
// final events only (protocol 3).
//
// Port of src/opentof_research/detectors/bed_cycle.py (BedCycleDetector), statement
// for statement; tests/test_firmware_host.py compiles this header on the host and
// checks it reproduces the Python reference event for event. Research write-up:
// experiments/batch4_mg24/ALGORITHM_RESEARCH.md.
//
// Idea: the IMU sits on the trampoline bed, and one bed contact has a fixed
// physical shape in the gravity-aligned ("vertical") acceleration a_v:
//   landing  -> very sharp onset of gyro/vibration energy (a_v dips to ~-4 g)
//   contact  -> positive push hump (+2..3 g)
//   takeoff  -> a_v crosses zero ~80 ms *before* takeoff and reaches a sharp
//               minimum just *after* it; then the bed rings freely at ~7.5 Hz.
// Takeoff comes from that *shape* (8 Hz low-passed a_v minimum: jitter vs. video
// ground truth std 13 ms), not from an energy drop.
//
// Events (all timestamps backdated to the physical event):
//   landing  ~80 ms after touch-down, timed at the onset found in a 60 ms ring buffer
//   takeoff  ~100-150 ms after takeoff (<= 200 ms), timed at the a_v minimum
// Landings are only reported after a reported takeoff (never one the firmware would
// drop).
//
// Batch-3 result (final events, leave-one-recording-out, frozen sync): F1 0.96,
// flight-time MAE 11 ms (p90 29 ms), landing MAE 7 ms, takeoff MAE 11 ms;
// STA/LTA on the same protocol: F1 0.92, flight MAE 28 ms. Not yet validated on
// batch 4.
//
// Sample rate: the low-pass and ring buffer are designed at runtime from the
// measured sample interval, so the real ~285 samples/s (with jitter) of the 833 Hz
// profile works; every other constant is in seconds.
// Cost per sample: 1 biquad, 4 expf, ~40 float ops, 1 sqrtf; one <=160-entry scan
// of the ring buffer per landing.
// ============================================================================
#pragma once

#include <math.h>
#include <stdint.h>

#include "../core/JumpDetector.h"

class BedCycleJumpDetector : public JumpDetector {
 public:
  const char* name() const override { return "BedCycle v2"; }


  void begin() override {
    _t = 0.0;
    _nSamples = 0;
    _dtSum = 0.0;
    _dtRef = 0.0f;
    _designed = false;
    _z1 = _z2 = 0.0f;
    _haveG = false;
    _gx = _gy = _gz = 0.0f;
    _gyr = 0.0f;
    _env = 0.0f;
    _haveNoise = false;
    _noise = 0.0f;
    _haveContactLevel = false;
    _contactLevel = 0.0f;
    _bufLen = 2;
    _bufHead = _bufCount = 0;
    _inContact = false;
    _tState = -1e9;
    _tLastOut = -1e9;
    _awaitingTakeoff = true;
    resetContact();
  }

  void onSample(const ImuData& s) override {
    const float dt = (_nSamples == 0) ? 0.0f : s.dt;   // first sample: nothing to integrate yet
    _t += (double)dt;
    const double t = _t;
    const bool warm = t >= (double)kWarmupS;

    // ---- design the low-pass (and ring buffer) from the measured sample interval ----
    if (_nSamples > 0) _dtSum += (double)dt;
    _nSamples++;
    if (!_designed && _nSamples > kDesignSamples) designFilter((float)(_dtSum / (double)(_nSamples - 1)));

    // ---- gravity-aligned vertical acceleration a_v (low-passed) ----
    if (!_haveG) { _gx = s.ax; _gy = s.ay; _gz = s.az; _haveG = true; }
    const float aG = 1.0f - expf(-dt / kGravityTauS);
    _gx += aG * (s.ax - _gx);
    _gy += aG * (s.ay - _gy);
    _gz += aG * (s.az - _gz);
    const float gNorm = sqrtf(_gx * _gx + _gy * _gy + _gz * _gz);
    const float aVraw = (s.ax * _gx + s.ay * _gy + s.az * _gz) / gNorm - gNorm;
    const float aV = _designed ? biquad(aVraw) : 0.0f;

    // ---- gyro level, decaying (ringing) envelope, onset ring buffer ----
    _gyr += (1.0f - expf(-dt / kGyroTauS)) * (s.gyroMagnitude() - _gyr);
    const float decayed = _env * expf(-dt / kRingTauS);
    _env = (_gyr > decayed) ? _gyr : decayed;
    const float envLag = (_bufCount > 0) ? at(0).env : _env;   // envelope ~60 ms ago
    push(t, _gyr, _env);

    if (!_inContact) {
      // flight noise level: learned only once the takeoff ringing has settled
      if (!_haveNoise) { _noise = _gyr; _haveNoise = true; }
      else if (t - _tLastOut > 0.3) _noise += (1.0f - expf(-dt / kNoiseTauS)) * (_gyr - _noise);

      float thr = kKNoise * _noise;
      if (_haveContactLevel && kKContact * _contactLevel > thr) thr = kKContact * _contactLevel;
      if (warm && _designed && _gyr > thr && _gyr > kKRing * envLag && t - _tLastOut >= kMinFlightS) {
        resetContact();
        _reportLanding = !_awaitingTakeoff;
        _awaitingTakeoff = true;
        _pendingOnset = true;
        _tPendingOnset = t;
        _landFinalDue = true;
        _tLandFinal = t + kLandPeakWinS;
        _inContact = true;
        _tState = t;
      }
    } else {
      if (_gyr > _contactGyroPeak) _contactGyroPeak = _gyr;

      // final landing: resolve the onset from the ring buffer, emit after the peak window
      if (_pendingOnset && t - _tPendingOnset >= 0.5 * kOnsetLookbackS) {
        const float onsetThr = kOnsetKNoise * _noise;
        double onset = _tPendingOnset;
        for (int i = 0; i < _bufCount; i++) {
          const Entry& e = at(i);
          if (e.t <= _tPendingOnset && e.gyr > onsetThr) { onset = e.t; break; }
        }
        _onset = onset;
        _haveOnset = true;
        _pendingOnset = false;
      }
      if (_landFinalDue && t >= _tLandFinal && _haveOnset) {
        if (_reportLanding) landing(toUs(_onset + kLandingRefineS, t, s.timeUs));
        _landFinalDue = false;
      }

      const double inContactFor = t - _tState;
      if (inContactFor > 0.05 && aV > _humpPeak) _humpPeak = aV;
      if (_prevAv >= 0.0f && aV < 0.0f) { _haveZero = true; _tZero = t; }
      else if (aV >= 0.0f) _haveZero = false;

      const bool humpOk = _humpPeak >= kHumpMinG && inContactFor >= kMinTakeoffAfterS;
      if (humpOk && !_crossed && _haveZero && _tZero - _tState >= kMinTakeoffAfterS &&
          aV < -kCrossRel * _humpPeak) {
        _crossed = true;
        _tCross = t;
        _vMin = aV;
        _tMin = t;
      }
      if (_crossed) {
        if (aV < _vMin) { _vMin = aV; _tMin = t; }
        else {
          const bool timeout = t - _tCross > kMaxRefineWaitS;
          if (aV > kReboundRel * _humpPeak || timeout) {
            const double tOut = _tMin + kTakeoffRefineS;
            _awaitingTakeoff = false;
            takeoff(toUs(tOut, t, s.timeUs));
            endContact(true, tOut, t);
          }
        }
      } else if (inContactFor > kMaxContactS) {
        endContact(false, 0.0, t);   // no clean hump/crossing: give up on this contact, report nothing
      }
      _prevAv = aV;
    }
  }

 private:
  // ---- detection constants (bed_cycle.py BedCycleParams defaults) ----
  static constexpr float kGravityTauS = 2.0f;
  static constexpr float kLowpassHz = 8.0f;        // a_v minimum is the most consistent takeoff marker at 8 Hz
  static constexpr float kGyroTauS = 0.01f;
  static constexpr float kNoiseTauS = 0.5f;
  static constexpr float kKNoise = 4.0f;           // landing: gyro > kKNoise * flight noise ...
  static constexpr float kKContact = 0.3f;         // ... and > kKContact * typical contact gyro peak ...
  static constexpr float kKRing = 2.5f;            // ... and > kKRing * decaying envelope ~60 ms ago
  static constexpr float kRingTauS = 0.15f;
  static constexpr float kContactLevelAlpha = 0.3f;
  static constexpr float kOnsetKNoise = 2.0f;
  static constexpr float kOnsetLookbackS = 0.06f;
  static constexpr float kLandPeakWinS = 0.08f;    // final landing emitted this long after detection
  static constexpr float kHumpMinG = 0.5f;
  static constexpr float kCrossRel = 0.2f;
  static constexpr float kMinTakeoffAfterS = 0.22f;   // contacts last 0.33-0.64 s; keep this loose (>=0.28 breaks)
  static constexpr float kReboundRel = 0.3f;
  static constexpr float kMaxRefineWaitS = 0.2f;   // keeps the final takeoff within the 200 ms deadline
  static constexpr float kMaxContactS = 0.8f;
  static constexpr float kMinFlightS = 0.15f;
  static constexpr float kWarmupS = 0.5f;
  static constexpr int kDesignSamples = 32;
  static constexpr int kBufMax = 160;
  // ---- timing constants, calibrated on both batch-3 recordings (calibrate_timing()).
  //      IN-vs-OUT differences are sync-independent; absolute values carry the
  //      video sync's error (~+-50 ms). Recalibrate on batch 4.
  static constexpr float kLandingRefineS = -0.0243f;  // added
  static constexpr float kTakeoffRefineS = -0.0404f;  // added

  struct Entry { double t; float gyr; float env; };

  // 2nd-order Butterworth low-pass (bilinear, prewarped == scipy butter(2, fc)), DF2T
  void designFilter(float dtAvg) {
    const float fs = 1.0f / dtAvg;
    const float k = tanf(3.14159265358979f * kLowpassHz / fs);
    const float k2 = k * k;
    const float sq2 = 1.41421356237f;
    const float norm = 1.0f / (1.0f + sq2 * k + k2);
    _b0 = k2 * norm;
    _b1 = 2.0f * _b0;
    _b2 = _b0;
    _a1 = 2.0f * (k2 - 1.0f) * norm;
    _a2 = (1.0f - sq2 * k + k2) * norm;
    _z1 = _z2 = 0.0f;
    _dtRef = dtAvg;
    const int n = (int)(kOnsetLookbackS / dtAvg) + 1;
    _bufLen = n < 2 ? 2 : (n > kBufMax ? kBufMax : n);
    _bufHead = _bufCount = 0;
    _designed = true;
  }
  float biquad(float x) {
    const float y = _b0 * x + _z1;
    _z1 = _b1 * x - _a1 * y + _z2;
    _z2 = _b2 * x - _a2 * y;
    return y;
  }

  // ring buffer, oldest at index 0
  void push(double t, float gyr, float env) {
    const int idx = (_bufHead + _bufCount) % _bufLen;
    _buf[idx] = Entry{t, gyr, env};
    if (_bufCount < _bufLen) _bufCount++;
    else _bufHead = (_bufHead + 1) % _bufLen;
  }
  const Entry& at(int i) const { return _buf[(_bufHead + i) % _bufLen]; }

  void resetContact() {
    _humpPeak = 0.0f;
    _crossed = false;
    _haveZero = false;
    _tZero = 0.0;
    _vMin = 1e30f;
    _tMin = 0.0;
    _tCross = 0.0;
    _contactGyroPeak = 0.0f;
    _prevAv = 0.0f;
    _pendingOnset = false;
    _haveOnset = false;
    _onset = 0.0;
    _landFinalDue = false;
    _reportLanding = true;
  }

  void endContact(bool refined, double tOut, double tNow) {
    if (!_haveContactLevel) { _contactLevel = _contactGyroPeak; _haveContactLevel = true; }
    else _contactLevel += kContactLevelAlpha * (_contactGyroPeak - _contactLevel);
    _inContact = false;
    _tState = tNow;
    _tLastOut = refined ? tOut : tNow;
  }

  // Detector time tEvent -> microseconds on the s.timeUs clock, by difference to
  // the current sample (tNow <-> nowUs); tEvent may lie in the future.
  static uint64_t toUs(double tEvent, double tNow, uint64_t nowUs) {
    const double deltaUs = (tNow - tEvent) * 1e6;
    if (deltaUs >= 0.0) {
      const uint64_t d = (uint64_t)(deltaUs + 0.5);
      return (d < nowUs) ? nowUs - d : 0;
    }
    return nowUs + (uint64_t)(-deltaUs + 0.5);
  }

  // ---- state ----
  double _t = 0.0, _dtSum = 0.0;
  int _nSamples = 0;
  float _dtRef = 0.0f;
  bool _designed = false;
  float _b0 = 0, _b1 = 0, _b2 = 0, _a1 = 0, _a2 = 0, _z1 = 0, _z2 = 0;
  bool _haveG = false;
  float _gx = 0, _gy = 0, _gz = 0;
  float _gyr = 0, _env = 0;
  bool _haveNoise = false;
  float _noise = 0;
  bool _haveContactLevel = false;
  float _contactLevel = 0;
  Entry _buf[kBufMax];
  int _bufLen = 2, _bufHead = 0, _bufCount = 0;
  bool _inContact = false, _awaitingTakeoff = true;
  double _tState = -1e9, _tLastOut = -1e9;
  // per contact
  float _humpPeak = 0;
  bool _crossed = false, _haveZero = false;
  double _tZero = 0.0, _tMin = 0.0, _tCross = 0.0;
  float _vMin = 1e30f, _contactGyroPeak = 0, _prevAv = 0;
  bool _pendingOnset = false, _haveOnset = false, _landFinalDue = false;
  double _tPendingOnset = 0.0, _onset = 0.0, _tLandFinal = 0.0;
  bool _reportLanding = true;
};
