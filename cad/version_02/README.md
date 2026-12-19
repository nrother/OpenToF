# OpenToF rev2 — Housing Alternative 2 (Beta Test)

> **AI notice:** The contents (code, models and documentation) are AI-generated.

> **Beta test:** This housing has not yet been fully tested. Before use, please
> check the [open points](#open-points).

Flat badge/clamshell housing for the OpenToF rev2 sensor, parametrically
modelled with [build123d](https://github.com/gumyr/build123d).

![Fully assembled](out/alt2/preview_mount_iso.png)

**Outer dimensions:** 78.8 × 41.5 × 19.0 mm (W × H × D) · **Weight:** approx. 37 g without screws and clips

## Design

- **Body and lid** (0.05 mm gap) are held together by two M2×10 countersunk
  screws from the short sides.
- **All components and cables sit in the body** (cell, contacts, board,
  button, LED). The lid only carries the retaining features and closes the
  housing.
- **Clamp backplate** (1 printed part) presses two Veriflite clips against the
  back of the lid and is screwed to the lid with two concealed M2×10 screws.
  Clip spacing: 34 mm (preliminary).
- **Controls on the bottom:** USB-C in the centre, button on the left, optional
  5 mm LED on the right.
- **Reset button on the board:** accessible from the front through a dedicated
  hole and can be pressed with a piece of 1.75 mm filament.
- **Wordmark** on the front of the body.

## Previews

**Body empty**

![Body empty](out/alt2/preview_body_empty.png)

**Body with components**

![Body with components](out/alt2/preview_open_body.png)

## Files

| Path | Contents |
|---|---|
| `cad/housing_alt2.py` | parametric model |
| `cad/check_alt2.py` | geometry check (watertightness, collisions) |
| `cad/render_alt2.py`, `cad/sections_alt2.py` | preview renderer and cross-sections |
| `out/alt2/*.stl`, `*.step` | `body`, `lid`, `knopf`, `backplate` in installed position |
| `out/alt2/print/*.stl` | the same parts, oriented for printing |
| `out/alt2/preview_*.png` | previews and cross-sections |

The reference STL for the Veriflite clip is not included:
[Printables – Veriflite Trampoline Clip](https://www.printables.com/model/637716-veriflite-trampoline-clip).

The OpenToF wordmark logo is not included either. To engrave the wordmark,
place it in the project folder as `OpenToF_Wordmark_logo.png`; otherwise the
model is generated without it.

Regenerate (from the project folder):

```bash
python cad/housing_alt2.py   # models + print files
python cad/render_alt2.py    # previews
python cad/check_alt2.py     # geometry check
```

Requires: `build123d`, `numpy`, `trimesh`, `Pillow`, `contourpy`, `matplotlib`.
For `render_alt2.py` and `check_alt2.py`, also place the clip reference STL
from Printables in the project folder as `Veriflite(1).stl`.

## Bill of materials

| Qty | Part |
|---|---|
| 4 × | M2×10 ISO 10642 countersunk screw, A2 |
| 4 × | M2 ISO 4032 nut (captive in the lid) |
| 1 × | Seeed XIAO MG24 Sense |
| 1 × | Keeppower P1450C3 14500 (protected, 50.5–53.5 mm) |
| 2 × | Keystone 209 and 228 battery contacts |
| 1 × | PHAP3301 button + cap `knopf.stl` |
| 2 × | [Veriflite clip](https://www.printables.com/model/637716-veriflite-trampoline-clip) |
| optional | 5 mm LED Kingbright L-154A4SURKQBDZGW |

## Printing

PETG, 0.2 mm layer height, 4 perimeters, **no supports**. The files in
`out/alt2/print/` are already oriented correctly:

- **Body:** front face on the bed. After printing, cut and remove the support
  strut in the USB slot at the top and bottom.
  → [`body_print.stl`](out/alt2/print/body_print.stl)
- **Lid:** back face on the bed.
  → [`lid_print.stl`](out/alt2/print/lid_print.stl)
- **Cap:** flange on the bed.
  → [`knopf_print.stl`](out/alt2/print/knopf_print.stl)
- **Backplate:** rear face of the frame on the bed.
  → [`backplate_print.stl`](out/alt2/print/backplate_print.stl)

## Assembly

1. Insert the four nuts from the inside into the pockets in the lid.
2. Fit and wire the cell, contacts, board, button and LED in the body.
3. Put on the lid and close it with the two side screws.
4. Insert the clips into the backplate and screw the backplate on from behind.

## Open points

- Verify the 34 mm clip spacing on the trampoline (if necessary, adjust
  `CLIP_CENTERS_X` in `cad/housing_alt2.py`).
- Re-verify the fit of the button, contacts, LED and USB-C on the printed part.
- Long-term test in daily use, in particular the stability of the backplate
  (continuous load from the clamping force of the clips, settling behaviour and
  screw retention).

## Credits

- Veriflite clip profile: [Printables – Veriflite Trampoline Clip](https://www.printables.com/model/637716-veriflite-trampoline-clip) (not part of this repo, please download it there)
- More previews: `preview_lid_inside.png`, `preview_backplate.png`,
  `preview_sections.png`
