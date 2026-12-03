# Writing a detection algorithm

An algorithm is a class derived from `JumpDetector` (`firmware/OpenToF_Firmware/core/JumpDetector.h`); start from
an existing algorithm. `onSample()` gets every IMU sample (acceleration in g, rotation rate in deg/s,
timestamp in µs). It reports with:

| Call | Meaning |
|---|---|
| `takeoff(timeUs)` / `landing(timeUs)` | Report one takeoff or landing timestamp |

- `timeUs` is when it physically happened on the sample clock: backdate it if you notice late, or put it slightly
  ahead for a predicted takeoff. The firmware sends each event once, with its timestamp only.
- Optional override: `name()` (shown as the Device Information Software Revision string).
- `onSample()` runs a few hundred times per second: no `delay()`, no serial printing.

How to select and build an algorithm is in [`firmware/README.md`](../firmware/README.md).

Rules of the game
 - Report events in order: takeoff, landing, takeoff, landing, ...
   (A landing without an earlier takeoff, and a takeoff while already airborne, are
    ignored and logged by the firmware, so it is fine to start "in the middle".)
 - Flight time = landing time - takeoff time; contact time = takeoff time - previous landing.
   The precision of those times is the precision of the timestamps you pass in.
 - onSample() runs 416 times per second. Keep it fast: no delay(), no
   Serial printing, no long loops. Plain float maths is fine.
 - Keep any state (filters, timers, flags) in the private members below.
 - See what the data looks like first: set IMU_SERIAL_LOG 1 in FirmwareConfig.h and watch the
   Serial Monitor / Serial Plotter while someone bounces.