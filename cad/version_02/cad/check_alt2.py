"""Quick geometry check for out/alt2 (watertightness, collisions, grid)."""
from pathlib import Path
import sys
import numpy as np
import trimesh
from trimesh.proximity import closest_point

OUT = Path(__file__).resolve().parent.parent / "out" / "alt2"
CLIP_STL = Path(__file__).resolve().parent.parent / "Veriflite(1).stl"
CLIP_CENTERS_X = (-17.0, 17.0)
CLIP_HOLE_Z = (6.0, 34.0)
CLIP_MID_Z = 20.0
CLIP_CONTACT_Y = 19.0            # clips press directly on the lid back


def veriflite_clip(xc):
    """Reference Veriflite clip upright on the lid back, closed back toward Z=0."""
    m = trimesh.load(str(CLIP_STL))
    p1 = np.array([18.756, 40.667, 10.0])
    p2 = np.array([21.231, 12.777, 10.0])
    t = (p1[:2] - p2[:2]) / np.linalg.norm(p1[:2] - p2[:2])
    n = np.array([t[1], -t[0]])
    xmid = (t @ p1[:2] + t @ p2[:2]) / 2.0
    v = m.vertices
    xc_local = t[0] * v[:, 0] + t[1] * v[:, 1] - xmid
    y_rel = 1.301 - (n[0] * (v[:, 0] - p1[0]) + n[1] * (v[:, 1] - p1[1]))
    m.vertices = np.c_[xc + (v[:, 2] - 10.0),
                       CLIP_CONTACT_Y + y_rel,
                       CLIP_MID_Z - xc_local]
    return m


def box(x0, x1, y0, y1, z0, z1):
    m = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m


def inside(mesh, target, n=1200, tol=0.0, ignore=None):
    """Number of surface points inside target; with tol, surface contacts
    (distance <= tol, e.g. the snug guide lip) are not counted as hits.
    ignore=(x0,x1,y0,y1,z0,z1) excludes the area of a breakaway print strut."""
    p, _ = trimesh.sample.sample_surface(mesh, n)
    ins = target.contains(p)
    if ignore is not None:
        x0, x1, y0, y1, z0, z1 = ignore
        ins &= ~((p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) &
                 (p[:, 1] < y1) & (p[:, 2] > z0) & (p[:, 2] < z1))
    if tol > 0.0 and ins.any():
        _, d, _ = closest_point(target, p[ins])
        idx = np.where(ins)[0]
        ins[idx] = d > tol
    return int(ins.sum())


def main():
    ok = True
    parts = {n: trimesh.load(str(OUT / (n + ".stl")))
             for n in ("body", "lid", "knopf", "backplate")}
    for n, m in parts.items():
        wt, nc = bool(m.is_watertight), len(m.split(only_watertight=False))
        print(f"{n:13s} watertight={wt} solids={nc} vol={m.volume:8.1f} mm3")
        ok &= wt and nc == 1
    body, lid, knob = parts["body"], parts["lid"], parts["knopf"]
    backplate = parts["backplate"]

    # Cell rests against the 228 button contact (+X, ~1.9 mm); the 209 spring pushes it
    # there. Contact spacing 59.3 -> +X end 27.75; at 52.0 mm centre X +1.75, at 53.5 mm +1.00.
    cells = []
    for length, xc in ((52.0, 1.75), (53.5, 1.00)):
        c = trimesh.creation.cylinder(radius=7.15, height=length, sections=64)
        c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
        c.apply_translation([xc, 9.5, 31.30])
        cells.append((length, c))
    # 0.01 mm smaller because the board intentionally rests on the support pads (Y=5.40);
    # XIAO MG24 Sense: 17.78 wide (X) x 20.955 high (Z), top edge 23.815
    board = box(-8.8795, 8.8795, 5.41, 6.99, 2.87, 23.805)
    usb_core = box(-4.0, 4.0, 2.20, 5.05, 0.0, 2.86)   # without the rounded corners
    # PHAP3301: 6x6 body in the tight pocket + 4 leads (0.30 x 0.70) on the X sides;
    # leads extend past the central backstop (Z up to ~10.9) into the open cavity
    switch = trimesh.util.concatenate(
        [box(-19.099, -13.101, 3.001, 8.999, 2.81, 7.295)] +
        [box(-16.1 + sx * 3.25 - 0.15, -16.1 + sx * 3.25 + 0.15,
             6.0 + sy * 2.25 - 0.35, 6.0 + sy * 2.25 + 0.35,
             7.31, 10.79)   # 0.01 above the 7.30 body top face (no coincident faces)
         for sx in (-1, 1) for sy in (-1, 1)])
    # LED: Ø5.0 body (lens tip recessed ~0.5 behind Z=0), Ø5.9 flange at Z 8.20..9.20,
    # base collar behind; 0.02 mm shrink so intentional surface contacts are not hits.
    led = trimesh.util.concatenate([
        trimesh.creation.cylinder(radius=2.48, height=7.65, sections=32).apply_translation([16.1, 6.0, 4.37]),
        trimesh.creation.cylinder(radius=2.93, height=0.96, sections=32).apply_translation([16.1, 6.0, 8.69]),
        trimesh.creation.cylinder(radius=2.30, height=0.70, sections=32).apply_translation([16.1, 6.0, 9.55]),
    ])
    checks = {f"cell{length:.1f}": c for length, c in cells}
    checks.update({
        "board": board, "usb": usb_core, "switch": switch, "led": led, "knopf": knob,
    })
    for name, m in checks.items():
        for tn, t in (("body", body), ("lid", lid)):
            # USB-Slot has an integrated 0.40 x 1.20 breakaway print fin (removed after print)
            ign = (-0.25, 0.25, 1.70, 5.85, 0.30, 1.70) if name == "usb" else None
            c = inside(m, t, ignore=ign)
            print(f"{name:9s} in {tn:4s}: {c:3d} / 1200" + (" (Drucksteg ignoriert)" if ign else ""))
            ok &= c == 0
    # D2/K1 front-wall access holes must stay clear behind the wall (no support pad in the sight line)
    for hx, hz, name in ((-6.24, 4.31, "D2"), (6.58, 4.09, "K1")):
        R = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
        hole = trimesh.creation.cylinder(radius=0.95, height=4.90, sections=24).apply_transform(R)
        hole.apply_translation([hx, 2.90, hz])   # Y 0.45 .. 5.35, r 0.95 inside Ø2.10 hole
        c = inside(hole, body, 800)
        print(f"hole {name} clear in body: {c} / 800")
        ok &= c == 0

    bp_lid, bp_body = inside(backplate, lid, tol=0.02), inside(backplate, body, tol=0.02)
    lid_body = inside(lid, body, tol=0.02)
    print(f"backplate in lid/body: {bp_lid}/{bp_body} (Grenzflaechen <=0,02 mm ignoriert)")
    print(f"lid    in body: {lid_body:3d} / 1200 (Grenzflaechen <=0,02 mm ignoriert)")
    ok &= bp_lid == 0 and bp_body == 0 and lid_body == 0

    # M2x10 ISO 10642 countersunk screws from the short sides (axis X) at Y=9.5, Z=20.00
    for sx in (-1, 1):
        xo = sx * 39.40
        R = trimesh.transformations.rotation_matrix(-sx * np.pi / 2, [0, 1, 0])
        # 90 deg head cone (top radius 1.88 instead of 1.90 -> 0.02 mm test clearance)
        head = trimesh.creation.cone(radius=1.88, height=1.88, sections=24).apply_transform(R)
        head.apply_translation([xo - sx * 0.40, 9.50, 20.00])   # top 0.40 mm recessed
        shank = trimesh.creation.cylinder(radius=0.98, height=9.98, sections=16).apply_transform(R)
        shank.apply_translation([xo - sx * 0.40 - sx * 4.99, 9.50, 20.00])  # tip 10 mm from head top
        sc = trimesh.util.concatenate([head, shank])
        cb, cl = inside(sc, body), inside(sc, lid)
        print(f"screw  in body/lid: {cb}/{cl}")
        ok &= cb == 0 and cl == 0

    # concealed M2x10 countersunk screws (axis Y) through the spine into the lid bosses
    for hz in (8.0, 18.0):
        R = trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])  # Z -> Y
        shank = trimesh.creation.cylinder(radius=1.0, height=10.0, sections=16).apply_transform(R)
        shank.apply_translation([0.0, (24.002 - 0.80) - 5.0, hz])   # head 0.80 mm recessed
        cb, cl, cbp = inside(shank, body, 500), inside(shank, lid, 500), inside(shank, backplate, 500)
        print(f"hidden screw Z={hz:.0f} in body/lid/backplate: {cb}/{cl}/{cbp}")
        ok &= cb == 0 and cl == 0 and cbp == 0

    # two Veriflite clips directly on the lid; one-piece clamp backplate with pins
    # (CLAMP_PRESS = 0.20 mm is intentional -> tolerance 0.25 mm; pins Ø6.55 without ribs)
    for i, xc in enumerate(CLIP_CENTERS_X):
        clip = veriflite_clip(xc)
        c_body = inside(clip, body, 800, tol=0.02)
        c_lid = inside(clip, lid, 800, tol=0.02)
        c_bp = inside(clip, backplate, 1000, tol=0.25)
        c_bp_rev = inside(backplate, clip, 1000, tol=0.25)
        print(f"clip {i} in body/lid/backplate(press): "
              f"{c_body}/{c_lid}/{c_bp} (rev {c_bp_rev})")
        ok &= c_body == 0 and c_lid == 0 and c_bp == 0 and c_bp_rev == 0
    print("Pruefung", "OK" if ok else "FEHLER")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
