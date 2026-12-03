# OpenToF housing (CAD)

Sensor housing for the XIAO MG24 Sense + FE602045 LiPo, with a trampoline clip copied from the Veriflite
mount (`Veriflite.stl`, reference only).

`Veriflite.stl` is not in the repository (third-party model, git-ignored). Get it from
[Printables: Veriflite trampoline clip](https://www.printables.com/model/637716-veriflite-trampoline-clip) and save it
as `cad/Veriflite.stl` if you want to re-measure the clip; `opentof_housing.py` only uses the profile already copied
into it.

- `opentof_housing.py` — **the source of truth.** Parametric FreeCAD script; all dimensions are in its
  `PARAMETERS` block. Re-run it after changing anything:
  `"C:\Program Files\FreeCAD 1.0\bin\freecadcmd.exe" cad/opentof_housing.py` (from the repo root), or run it
  as a macro in the FreeCAD GUI. It checks that the lid, battery and board don't intersect the body and
  that the battery and the board can be put in straight from the top.
- `OpenToF_Housing.FCStd` — generated: body, lid, and battery/board reference dummies (don't print those).
- `stl/OpenToF_Housing_Body.stl`, `stl/OpenToF_Housing_Lid.stl` — generated, already in print orientation.

## Shape and orientation
The clip's straight arm carries a teardrop-shaped pod: rounded nose at the trampoline end, tapering out to full
depth at the USB end (only the battery sits in the thin part; the board sits on top of the battery in the thick
part). Mounted, the open (flared) end of the clip grips the trampoline, the closed end points away from it, the
pod hangs underneath with the board parallel to the arm, USB-C towards the closed end and the component/LED side
facing the floor (same as the taped test setup).

Size: 9.9–16.4 mm (thin to thick) × 63 mm × 24.9 mm including the lid.

## Print
- Body: as exported (clip flat on the bed, lid side up), no supports. PETG preferred for the clip (springs
  better than PLA). 100 % infill or ≥ 4 perimeters in the clip.
- Lid: as exported (outer side down, board holders pointing up), no supports. Its outer edge is rounded with
  3 mm (`R_TOP`); if the first layers droop there, lower `R_TOP`.
- Default clearances are 0.3 mm per side; tune `CLR` / `NUT_AF` for your printer. `FORK_CLR` (0.1 mm) is
  deliberately snug so the board stays in the lid.

## Parts (per sensor)
- 2 × M2×20 socket head screw, ISO 4762 / DIN 912, A2 stainless
- 2 × M2 hex nut, ISO 4032 / DIN 934 (4 mm across flats, 1.6 mm high)

## Assembly
The board rides in the lid: it is clipped into the lid first and goes into the body together with it.
1. Solder the battery to the board's BAT pads (leave a few cm of wire).
2. Drop the battery into the body: on its long edge, against the clip side, tabs towards the USB end.
3. Hold the lid upside down and push the board into it, component side towards the open side of the lid
   (away from the battery), USB-C towards the lid's tongue. The board's far edge goes into the card guide,
   its top edge into the fork.
4. Flip the lid over and lower it straight onto the body: the USB-C receptacle drops into the notch in the end
   wall, the tongue closes the notch above it, the board's bottom edge goes into the floor groove. Tuck the
   battery wires into the space at the USB end.
5. Push the two nuts into the hex pockets on the bottom of the body until they stop, hold them with a finger
   and screw the M2×20 screws in from the lid side.

## Reference data (collected 2026-09-24)

### Battery — FE602045 LiPo (`docs/hardware/AKKU_SOLD333278_DB-EN.pdf`, drawing on page 5)
Some PDF tools report this file as password-protected; `pypdf` reads it without a password.
- Cell: length L1 45 ±0.5 (max 45.5), width W1 20 ±0.2 (max 20.2), thickness T max 6.1 mm.
- Two tabs on one short side: width 2 mm, length 10 ±1 mm, tab spacing (centre to centre) 10 ±1.5 mm;
  top seal 2.4–3.8 mm (included in L1). The user confirmed these dimensions match the pack in use.
- 500 mAh, 3.7 V nominal, charge cut-off 4.25 V, standard charge 250 mA (the XIAO charges at 200 mA).

### Board — Seeed XIAO MG24 Sense
No mechanical drawing in `docs/hardware/` (the KiCad PDF is schematics only), and none found online.
- PCB 21 × 17.8 mm (standard XIAO outline). **Assumed, not measured:** PCB thickness 1.2 mm, tallest
  part 3.3 mm (the USB-C receptacle, ~8.94 × 3.26 mm), receptacle sticks out ~1.2 mm past the PCB edge.
- From the schematic: one button (K1, reset), a red/yellow dual LED (D2: charge LED + user LED), chip
  antenna + U.FL option, IMU LSM6DS3TR-C at I2C 0x6A. The battery goes to the BAT pads (charger SGM40567).

### Veriflite mount (`Veriflite.stl`), as measured from the mesh
- Bounding box 24.9 × 63.5 × 20.0 mm; a 2D hairpin profile extruded 20 mm (Z in the STL).
- One arm is straight (outer face flat, ~48.5 mm long, tilted 5.1° in the STL's frame, ~2.6 mm thick);
  the other arm is angled and ~3.5 mm thick. The closed end is a loop (outer R ≈ 7.6 mm) with a
  keyhole-shaped stress relief (R ≈ 4.2 mm).
- The gap narrows from ~12 mm near the loop to a **~1 mm pinch** about 3–4 mm from the open end,
  then opens into a flared lead-in (the straight arm bends outwards ~5 mm). So the clip snaps over
  something and holds it behind the pinch, rather than clamping it.
- Veriflite-specific features in the straight arm, **not copied**: a Ø7 mm hole ~13 mm from the open
  end, and a Ø~3.6 mm hole with a ~1.5 mm deep recess (16 mm tall) ~40 mm from the open end, probably
  where their sensor attaches.
- The profile in `opentof_housing.py` (`CLIP_PROFILE`) is the STL section at z = 3, simplified to 0.025 mm
  tolerance and rotated by −5.1° so the straight arm's outer face is x = 0 (y 0…48.6). The loop starts
  at y = 48.6, the pinch is at y ≈ −3, and the flare ends at y ≈ −8.3.

## Design decisions
- **Mounting orientation** (confirmed by the user, same as the taped test setup): the board lies parallel
  to the straight arm, USB-C towards the closed end (away from the trampoline), LED/component side facing
  the floor. Flipping the board would also be fine; the detection algorithm's axes would then need updating.
- **One piece:** clip and pod are printed together. The pod is 22.4 mm + 2.5 mm lid; the clip is as tall as
  the whole pod (24.9 mm instead of the Veriflite's 20 mm, 2026-11-08), so it looks balanced from the side. The lid
  has a square edge and 0.2 mm clearance (`LID_ARM_CLR`) where it meets the clip arm. `CLIP_H = 20` restores the
  original height.
- **Print orientation drives the layout:** the clip must print flat (its loop is the spring and would be
  loaded across layer lines otherwise), so the pod opens towards +z and the lid is on the side. The battery
  and board are therefore put in edge-first from the top.
- **Teardrop pod, board in the lid, nuts from the bottom, LED hole** (2026-11-07): see "Housing" in
  `docs/DECISIONS.md`.
- **No heat-set inserts** (user preference: too small and error-prone at this size). M2 screws go into
  hex nuts, so the threads are steel on steel and the case can be opened repeatedly.
  M2 was chosen by the user; the screws and nuts are standard in Europe.
- The cavity follows the outer shape with a constant 1.6 mm wall; the nose in front of the battery is solid
  and holds screw 1, a boss in front of the board holds screw 2.
- The pod is fused to the straight arm only up to y = 46.6 and leaves a 0.6 mm gap from there on, so the
  loop (the hinge) can still flex. It adds a bit of stiffness to the straight arm, as the Veriflite
  sensor's own attachment does.
- The battery fills the cavity up to the rim on the clip side, so the lid's locating lip only runs where
  there is room: along the floor-facing wall in the thick part and along the USB end wall.

## Open questions
- **Extra screw at the open end to lock the clip** (user idea, not implemented yet): a screw straight
  across the opening would block what the clip grips. Still to decide: clamp the arm tips together just
  past the pinch, or add a gate at a height where nothing passes through. This needs to know what exactly
  the clip grips on the trampoline.

## Things to verify on the first print
- `PCB_T`, `USB_OVERHANG`: the USB-C plug must seat fully. The receptacle front sits 0.6 mm inside the
  outer face of the end wall, and there is no recess for the plug's overmold any more.
- `LED_FROM_USB_EDGE`, `LED_FROM_CENTRE`: **guessed** (3 mm from the USB edge, 6.5 mm off the centre line
  towards the lid). Measure the dual LED (D2) on the board and correct them. If the sign is wrong, the hole
  is on the other side of the receptacle. The hole is open (`LED_MEMBRANE = 0`); seal it with a drop of
  clear glue if dust or sweat gets in, or set `LED_MEMBRANE` to e.g. 0.4 mm.
- Board in the lid: the fork (`FORK_CLR`) should hold the board while the lid is put on. If it is too loose
  or too tight, adjust `FORK_CLR`.
- Lid hold at the USB end: there is no screw there; the tongue in the notch and the stiff lid hold it. If the
  lid lifts there, a third screw would need room next to the board.
- Wall between screw 2's nut pocket and the battery bay is only ~0.45 mm over its lowest 4 mm.
- Clip grip: the profile is the Veriflite one 1:1, but 24.9 mm tall instead of 20 mm, so it grips about 25 %
  harder (stiffness grows with the height); the housing also stiffens the straight arm somewhat. If it is too
  hard to put on, set `CLIP_H` lower (20 = Veriflite).
