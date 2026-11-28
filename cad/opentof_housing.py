"""OpenToF sensor housing with an integrated Veriflite-style trampoline clip.

Generates cad/OpenToF_Housing.FCStd plus printable STLs in cad/stl/. All dimensions are in mm and live
in the PARAMETERS block below: change them and re-run, don't edit the FCStd by hand.

Run headless (from the repo root):
    "C:\\Program Files\\FreeCAD 1.0\\bin\\freecadcmd.exe" cad/opentof_housing.py
or open it in the FreeCAD GUI via Macro > Macros... > Execute.

Coordinate system (body as printed, clip flat on the bed):
    x = 0      outer face of the clip's straight arm; +x = towards the housing / the floor when mounted
    +y         towards the clip's closed end (away from the trampoline); the USB-C port is on the +y end
    +z         print direction (up); the lid closes the +z side

Shape: a teardrop-shaped pod grows out of the straight arm. Seen from the top it has a rounded nose at the
trampoline end and tapers out to full depth (battery + board) towards the USB end. The board rides in the lid: it is pushed into the lid first and
lowered into the body together with it.
"""
import math
import os

import FreeCAD as App
import Mesh
import Part

V = App.Vector

# ---------------------------------------------------------------- PARAMETERS
# Clearances / walls
CLR = 0.3            # general fit clearance per side for parts dropped into pockets
WALL = 1.6           # walls all around the cavity (also between clip arm and cavity)
FLOOR = 1.6
LID_T = 2.5

# Rounding of the pod
R_TOP = 3.0          # lid's outer edge (printed face down; reaches 0.5 mm below the rim)
R_BOT = 2.0          # body's edge on the print bed
R_NOSE = 7.0         # top-view radius of the nose (trampoline end)
NOSE_EXTRA = 0.6     # nose corner sits this far outside the battery wall, so the taper clears the battery
R_RAMP = 30.0        # top-view radius where the taper meets the thick part
R_END_ARM = 7.0      # top-view radius at the USB end, clip side
R_END_OUT = 3.0      # top-view radius at the USB end, floor side

# Battery: FE602045 LiPo (docs/hardware/AKKU_SOLD333278_DB-EN.pdf), max dimensions
BAT_L, BAT_W, BAT_T = 45.5, 20.2, 6.1
BAT_TAB_SPACE = 6.0  # room at the USB end for the (bent) tabs, protection circuit and solder joints

# Seeed XIAO MG24 Sense (standard XIAO outline). Verify PCB_T / USB_OVERHANG with calipers.
PCB_L, PCB_W, PCB_T = 21.0, 17.8, 1.2
PCB_TOP_H = 3.3      # tallest part on the component side (the USB-C receptacle)
USB_OVERHANG = 1.2   # how far the USB-C receptacle sticks out past the PCB edge
USB_W, USB_H, USB_LEN = 8.94, 3.26, 7.35
WIRE_GAP = 1.6       # between battery and PCB underside (BAT pads + wires)
PCB_GROOVE_DEPTH = 0.8
PCB_END_CLR = 0.2    # PCB's USB edge to the inner end wall (the receptacle sits in the wall)

# USB-C opening: a notch in the end wall, open towards the lid; the lid's tongue closes it above the
# receptacle. Width along z, height along x, corner radius.
USB_HOLE = (9.8, 4.0, 1.0)

# LED: small through hole in the floor-facing (+x) wall right over the dual LED (D2).
# GUESS, not measured: position from the PCB's USB edge (along -y) and from the PCB's centre line (along z,
# + = towards the lid). Measure your board and correct this after the first print.
LED_FROM_USB_EDGE = 3.0
LED_FROM_CENTRE = 6.5
LED_HOLE_D = 2.5      # outside diameter
LED_HOLE_D_IN = 3.5   # inside diameter (cone, so the LED is visible from a wider angle)
LED_MEMBRANE = 0.0    # > 0 leaves a skin of this thickness on the outside instead of an open hole

# M2 screws from the lid side, hex nuts pushed into pockets from the bottom of the body
# (ISO 4762 / DIN 912 M2x20 + ISO 4032 / DIN 934 M2)
SCREW_CLEAR_D = 2.4
SCREW_LEN = 20.0
HEAD_D = 3.8 + 0.4              # counterbore diameter
HEAD_SINK = 1.5                 # counterbore depth in the lid
NUT_AF = 4.0 + 0.3              # across flats + clearance
NUT_H = 1.6
SCREW_TIP_BELOW_NUT = 0.5
BOSS_L = 6.6                    # length (along y) of the screw boss in front of the board

# Clip
CLIP_H = None                   # extrusion height; None = full pod height incl. lid (Veriflite mount: 20)
LID_ARM_CLR = 0.2               # gap between the lid and the clip arm (the clip reaches up past the rim)
LOOP_RELIEF = 0.6               # gap between pod and clip loop so the hinge can still flex
LOOP_RELIEF_START = 46.6        # y from where the pod no longer touches the arm (loop starts at y=48.6)
BOX_Y0 = 0.3                    # pod starts just above the lead-in flare (flare fillet starts at y=0)
FUSE_OVERLAP = 0.5

# Lid
LID_LIP_H = 1.5
LID_LIP_W = 1.0
LID_LIP_CLR = 0.25
GUIDE_LEN_Z = 8.0               # card guide that holds the PCB's far edge
GUIDE_LIP = 0.6                 # how far the card guide reaches over the PCB's component side
FORK_LEN_Y = 8.0
FORK_T = 1.0
FORK_CLR = 0.1                  # snug, so the board stays in the lid while it is put on
HOLD_CLR = 0.2

# Veriflite clip profile, taken from cad/Veriflite.stl (section at z=3), rotated by -5.1 deg so the
# straight arm's outer face lies on x=0 (y 0..48.6). Closed CCW polygon.
CLIP_PROFILE = [
    (-10.843, 50.963), (-10.422, 51.350), (-9.953, 51.678), (-9.446, 51.944),
    (-8.881, 52.149), (-8.161, 52.293), (-7.589, 52.320), (-7.019, 52.273),
    (-6.459, 52.152), (-5.920, 51.960), (-5.410, 51.699), (-4.791, 51.253),
    (-4.383, 50.852), (-4.030, 50.401), (-3.739, 49.909), (-3.514, 49.382),
    (-3.359, 48.831), (-3.264, 47.883), (-3.376, 46.937), (-3.610, 46.211),
    (-4.579, 43.913), (-4.316, 39.277), (-2.603, 39.276), (-2.622, -0.672),
    (-2.583, -1.295), (-2.467, -1.908), (-2.276, -2.502), (-2.012, -3.067),
    (-1.555, -3.762), (-1.140, -4.228), (2.879, -8.207), (3.942, -8.278),
    (4.233, -8.194), (4.517, -7.997), (4.717, -7.716), (4.809, -7.383),
    (4.709, -6.358), (1.462, -3.143), (0.922, -2.511), (0.577, -1.959),
    (0.254, -1.222), (0.048, -0.416), (0.0, 0.204), (0.0, 48.638),
    (-0.197, 49.790), (-0.552, 50.865), (-0.993, 51.761), (-1.662, 52.739),
    (-2.441, 53.575), (-3.217, 54.203), (-4.067, 54.726), (-5.141, 55.193),
    (-6.260, 55.489), (-7.416, 55.614), (-8.580, 55.563), (-9.561, 55.381),
    (-10.511, 55.072), (-11.543, 54.569), (-12.513, 53.899), (-13.246, 53.221),
    (-13.885, 52.454), (-14.419, 51.611), (-14.840, 50.706), (-15.140, 49.754),
    (-16.596, 31.485), (-16.659, 29.886), (-16.643, 29.086), (-16.525, 27.595),
    (-16.258, 25.910), (-15.877, 24.356), (-5.254, -7.673), (-5.140, -7.908),
    (-4.970, -8.105), (-4.754, -8.251), (-4.508, -8.337), (-4.119, -8.341),
    (-3.795, -8.218), (-3.505, -7.959), (-3.336, -7.608), (-3.215, -4.654),
    (-3.253, -4.063), (-3.360, -3.481), (-12.025, 22.651), (-12.473, 24.210),
    (-12.650, 25.002), (-12.906, 26.603), (-12.985, 27.411), (-13.045, 29.031),
    (-12.602, 39.383), (-10.995, 45.045), (-11.456, 45.689), (-11.839, 46.530),
    (-12.020, 47.300), (-12.054, 48.224), (-11.935, 48.978), (-11.689, 49.699),
    (-11.321, 50.368),
]

# ---------------------------------------------------------------- DERIVED LAYOUT (global coordinates)
# x: arm wall | battery | wire gap | PCB | components | wall
X_BAT0 = WALL
X_BAT1 = X_BAT0 + BAT_T + 2 * CLR
X_PCB0 = X_BAT1 + WIRE_GAP
X_PCB1 = X_PCB0 + PCB_T
X_CAV1 = X_PCB1 + PCB_TOP_H + 0.4             # inner face of the floor-facing wall at the board
X_THIN = X_BAT1 + WALL                        # pod depth needed where only the battery is inside
X_THICK = X_CAV1 + WALL                       # pod depth at the board

# z: floor | cavity | lid
BOX_Z = FLOOR + BAT_W + 2 * CLR               # rim = lid underside
TOP_Z = BOX_Z + LID_T
CLIP_Z = TOP_Z if CLIP_H is None else CLIP_H
Z_PCB0 = FLOOR - PCB_GROOVE_DEPTH             # PCB bottom edge sits in a floor groove
Z_PCB1 = Z_PCB0 + PCB_W
Z_USB = (Z_PCB0 + Z_PCB1) / 2                 # receptacle centre

# screws: head in a counterbore in the lid, nut pushed into a hex pocket from the bottom
Z_HEAD = TOP_Z - HEAD_SINK
Z_NUT_TOP = Z_HEAD - SCREW_LEN + NUT_H + SCREW_TIP_BELOW_NUT
NUT_R = NUT_AF / math.sqrt(3)                 # hex corner radius

# y: nose with screw 1 | battery | tab space | end wall
Y_S1 = BOX_Y0 + 6.2
Y_BAT0 = Y_S1 + NUT_R + 0.8                   # battery slot start
Y_BAT1 = Y_BAT0 + BAT_L + 2 * CLR
Y_CAV1 = Y_BAT1 + BAT_TAB_SPACE               # inner face of the USB end wall
Y_END = Y_CAV1 + WALL
Y_PCB1 = Y_CAV1 - PCB_END_CLR                 # receptacle front sits inside the end wall
Y_PCB0 = Y_PCB1 - PCB_L
Y_BOSS1 = Y_PCB0 - 1.6                        # screw boss in front of the board (leaves room for the card guide)
Y_BOSS0 = Y_BOSS1 - BOSS_L
Y_RAMP1 = Y_BOSS0 - 4.0                       # taper reaches full depth here (outline corner)

SCREWS = [  # (x, y, hex rotation): screw 1 in the nose, screw 2 in the boss in front of the board
    ((X_BAT0 + X_BAT1) / 2, Y_S1, 0),
    # as central in the boss as possible while the head stays on the flat part of the lid
    (min((X_BAT1 + CLR + X_CAV1) / 2, X_THICK - R_TOP - HEAD_D / 2 - 0.1), (Y_BOSS0 + Y_BOSS1) / 2, 90),
]

OUTLINE = [  # top view of the pod, corners with radii (CCW); the clip arm side is x = 0
    ((0.0, BOX_Y0), 0.0),
    ((X_THIN + NOSE_EXTRA, BOX_Y0), R_NOSE),
    ((X_THICK, Y_RAMP1), R_RAMP),
    ((X_THICK, Y_END), R_END_OUT),
    ((0.0, Y_END), R_END_ARM),
]


def box(x0, y0, z0, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, V(x0, y0, z0))


def box2(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def rounded_wire(corners):
    """Closed wire through corner points, each corner rounded with its radius (0 = sharp)."""
    n = len(corners)
    pts = [V(x, y, 0) for (x, y), _ in corners]
    arcs = []  # per corner: (start, end, arc edge or None)
    for i in range(n):
        p, r = pts[i], corners[i][1]
        d1 = p - pts[i - 1]
        d1.normalize()
        d2 = pts[(i + 1) % n] - p
        d2.normalize()
        if r <= 0:
            arcs.append((p, p, None))
            continue
        phi = math.acos(max(-1.0, min(1.0, -d1.dot(d2))))  # interior angle
        t = r / math.tan(phi / 2)
        t1, t2 = p - d1 * t, p + d2 * t
        bis = d2 - d1
        bis.normalize()
        centre = p + bis * (r / math.sin(phi / 2))
        mid = centre - bis * r
        arcs.append((t1, t2, Part.Arc(t1, mid, t2).toShape()))
    edges = []
    for i in range(n):
        _, end, arc = arcs[i]
        if arc is not None:
            edges.append(arc)
        start_next = arcs[(i + 1) % n][0]
        if (start_next - end).Length > 1e-6:
            edges.append(Part.makeLine(end, start_next))
    return Part.Wire(Part.__sortEdges__(edges))


def hex_prism(cx, cy, z0, z1, rot_deg):
    pts = [V(cx + NUT_R * math.cos(math.radians(rot_deg + 60 * k)),
             cy + NUT_R * math.sin(math.radians(rot_deg + 60 * k)), z0) for k in range(6)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, z1 - z0))


def rounded_rect_prism(cx, cz, w_z, h_x, r, y0, depth):
    """Rounded rectangle in the x-z plane (centre cx/cz), extruded along +y from y0."""
    r = min(r, w_z / 2 - 1e-3, h_x / 2 - 1e-3)
    core = box(cx - h_x / 2 + r, y0, cz - w_z / 2, h_x - 2 * r, depth, w_z)
    core = core.fuse(box(cx - h_x / 2, y0, cz - w_z / 2 + r, h_x, depth, w_z - 2 * r))
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = Part.makeCylinder(r, depth, V(cx + sx * (h_x / 2 - r), y0, cz + sz * (w_z / 2 - r)), V(0, 1, 0))
            core = core.fuse(c)
    return core.removeSplitter()


def edges_at_z(shape, z):
    return [e for e in shape.Edges if all(abs(v.Point.z - z) < 1e-6 for v in e.Vertexes)]


def make_pod():
    """Outer shape of body + lid together, with rounded top and bottom edges."""
    face = Part.Face(OUTLINE_WIRE)
    pod = face.extrude(V(0, 0, TOP_Z))
    pod = pod.makeFillet(R_BOT, edges_at_z(pod, 0.0))
    pod = pod.makeFillet(R_TOP, edges_at_z(pod, TOP_Z))
    return pod


def cavity_face():
    return Part.Face(OUTLINE_WIRE).makeOffset2D(-WALL)


def make_clip():
    pts = [V(x, y, 0) for x, y in CLIP_PROFILE]
    wire = Part.makePolygon(pts + [pts[0]])
    return Part.Face(wire).extrude(V(0, 0, CLIP_Z))


def usb_notch():
    """Notch in the end wall: rounded at the bottom, open towards the lid."""
    ucx = X_PCB1 + USB_H / 2
    y0, depth = Y_CAV1 - 0.5, WALL + 2
    lower = rounded_rect_prism(ucx, Z_USB, USB_HOLE[0], USB_HOLE[1], USB_HOLE[2], y0, depth)
    upper = box2(ucx - USB_HOLE[1] / 2, max(ucx + USB_HOLE[1] / 2, X_CAV1), y0, y0 + depth, Z_USB, BOX_Z + 1)
    return lower.fuse(upper).removeSplitter()


def make_body(pod):
    big = 200
    body = pod.common(box2(-big, big, -big, big, -1, BOX_Z))
    # the fillets would leave a groove where the pod meets the arm: fill it, and overlap into the arm
    body = body.fuse(box2(-FUSE_OVERLAP, WALL, BOX_Y0, LOOP_RELIEF_START, 0, BOX_Z))
    # keep the clip loop free: from LOOP_RELIEF_START on the pod stays LOOP_RELIEF away from the arm
    body = body.cut(box2(-1, LOOP_RELIEF, LOOP_RELIEF_START, big, -1, BOX_Z + 1))
    body = body.fuse(make_clip())

    # cavity follows the outline; the nose in front of the battery stays solid (screw 1)
    cav = cavity_face().extrude(V(0, 0, BOX_Z + 1 - FLOOR))
    cav.translate(V(0, 0, FLOOR))
    cav = cav.cut(box2(-big, big, -big, Y_BAT0, -big, big))
    body = body.cut(cav)

    # screw boss in front of the board, merged into the floor-facing wall
    body = body.fuse(box2(X_BAT1 + CLR, X_CAV1 + 0.5, Y_BOSS0, Y_BOSS1, FLOOR - 0.1, BOX_Z))

    # screw holes + hex nut pockets open to the bottom
    for sx, sy, rot in SCREWS:
        body = body.cut(Part.makeCylinder(SCREW_CLEAR_D / 2, BOX_Z + 2, V(sx, sy, -1), V(0, 0, 1)))
        body = body.cut(hex_prism(sx, sy, -1, Z_NUT_TOP, rot))

    # PCB floor groove
    body = body.cut(box2(X_PCB0 - HOLD_CLR, X_PCB1 + HOLD_CLR, Y_PCB0 - HOLD_CLR, Y_CAV1,
                         Z_PCB0 - 0.3, FLOOR + 0.1))

    body = body.cut(usb_notch())

    # LED hole (cone) in the floor-facing wall
    y_led = Y_PCB1 - LED_FROM_USB_EDGE
    z_led = Z_USB + LED_FROM_CENTRE
    x_out = X_THICK - LED_MEMBRANE
    body = body.cut(Part.makeCone(LED_HOLE_D_IN / 2, LED_HOLE_D / 2, x_out - X_CAV1 + 0.5,
                                  V(X_CAV1 - 0.5, y_led, z_led), V(1, 0, 0)))
    if LED_MEMBRANE <= 0:
        body = body.cut(Part.makeCylinder(LED_HOLE_D / 2, 3, V(X_THICK - 1, y_led, z_led), V(1, 0, 0)))

    return body.removeSplitter()


def make_lid(pod):
    """Lid in assembled position (sits on the rim at z = BOX_Z), carrying the board."""
    big = 200
    lid = pod.common(box2(-big, big, -big, big, BOX_Z, big))
    if CLIP_Z > BOX_Z:
        # the clip arm reaches up next to the lid: square edge there instead of a groove, and a small gap
        lid = lid.fuse(box2(0, WALL, BOX_Y0, LOOP_RELIEF_START, BOX_Z, TOP_Z))
        lid = lid.cut(box2(-1, LID_ARM_CLR, -big, big, BOX_Z - 1, big))

    # locating lip just inside the cavity wall, where the battery and the boss leave room
    c = LID_LIP_CLR
    ring = Part.Face(OUTLINE_WIRE).makeOffset2D(-(WALL + c)).cut(
        Part.Face(OUTLINE_WIRE).makeOffset2D(-(WALL + c + LID_LIP_W)))
    ring = ring.extrude(V(0, 0, LID_LIP_H))
    ring.translate(V(0, 0, BOX_Z - LID_LIP_H))
    for keep_out in (box2(-big, X_BAT1 + CLR, -big, big, -big, big),          # battery
                     box2(-big, big, -big, Y_BAT0 + c, -big, big),            # nose
                     box2(X_BAT1, big, Y_BOSS0 - c, Y_BOSS1 + c, -big, big)):  # boss
        ring = ring.cut(keep_out)
    lid = lid.fuse(ring)

    # tongue closing the USB notch above the receptacle, following the outer shape
    ucx = X_PCB1 + USB_H / 2
    tongue = box2(ucx - USB_HOLE[1] / 2 + HOLD_CLR, X_CAV1 - HOLD_CLR, Y_CAV1, Y_END + 1,
                  Z_USB + USB_HOLE[0] / 2, BOX_Z + 0.01)
    lid = lid.fuse(tongue.common(pod))

    # card guide holding the PCB's far edge
    g = box2(X_PCB0 - HOLD_CLR - 0.8, X_PCB1 + HOLD_CLR + GUIDE_LIP, Y_PCB0 - HOLD_CLR - 1.0, Y_PCB0 + 1.0,
             Z_PCB1 - GUIDE_LEN_Z, BOX_Z + 0.01)
    g = g.cut(box2(X_PCB0 - HOLD_CLR, X_PCB1 + HOLD_CLR, Y_PCB0 - HOLD_CLR, Y_PCB0 + 2,
                   Z_PCB1 - GUIDE_LEN_Z - 1, Z_PCB1 + 0.1))
    lid = lid.fuse(g)

    # fork gripping the PCB's top edge (snug, keeps the board in the lid while it is put on)
    fy0 = (Y_PCB0 + Y_PCB1) / 2 - FORK_LEN_Y / 2 - 2.0
    f = box2(X_PCB0 - FORK_CLR - FORK_T, X_PCB1 + FORK_CLR + FORK_T, fy0, fy0 + FORK_LEN_Y,
             Z_PCB1 - 1.0, BOX_Z + 0.01)
    f = f.cut(box2(X_PCB0 - FORK_CLR, X_PCB1 + FORK_CLR, fy0 - 1, fy0 + FORK_LEN_Y + 1, Z_PCB1 - 2, Z_PCB1 + 0.1))
    f = f.cut(box2(X_PCB1 + FORK_CLR, X_PCB1 + 2 * FORK_T, fy0 - 1, fy0 + FORK_LEN_Y + 1,
                   Z_PCB1 - 2, Z_PCB1 - 0.5))   # shorter on the component side
    lid = lid.fuse(f)

    for sx, sy, _ in SCREWS:
        lid = lid.cut(Part.makeCylinder(SCREW_CLEAR_D / 2, LID_T + 2, V(sx, sy, BOX_Z - 1), V(0, 0, 1)))
        lid = lid.cut(Part.makeCylinder(HEAD_D / 2, HEAD_SINK + 1, V(sx, sy, Z_HEAD), V(0, 0, 1)))
    return lid.removeSplitter()


def make_dummies():
    bat = box(X_BAT0 + CLR, Y_BAT0 + CLR, FLOOR + CLR, BAT_T, BAT_L, BAT_W)
    pcb = box(X_PCB0, Y_PCB0, Z_PCB0, PCB_T, PCB_L, PCB_W)
    usb = box(X_PCB1, Y_PCB1 + USB_OVERHANG - USB_LEN, Z_USB - USB_W / 2, USB_H, USB_LEN, USB_W)
    return bat, pcb, usb


OUTLINE_WIRE = rounded_wire(OUTLINE)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    stl_dir = os.path.join(here, "stl")
    os.makedirs(stl_dir, exist_ok=True)

    pod = make_pod()
    body = make_body(pod)
    lid = make_lid(pod)
    bat, pcb, usb = make_dummies()
    board = pcb.fuse(usb)

    for name, shape in (("body", body), ("lid", lid)):
        if not shape.isValid():
            raise RuntimeError(f"{name} shape is invalid")
        if len(shape.Solids) != 1:
            raise RuntimeError(f"{name} has {len(shape.Solids)} solids, expected 1")
    if body.common(lid).Volume > 1e-3:
        raise RuntimeError(f"lid intersects body: {body.common(lid).Volume:.3f} mm^3")
    for name, part in (("battery", bat), ("board", board)):
        for other_name, other in (("body", body), ("lid", lid)):
            v = part.common(other).Volume
            if v > 1e-3:
                raise RuntimeError(f"{name} intersects {other_name}: {v:.3f} mm^3")
    # assembly: the battery and the board (with the lid) go in straight down from above
    for name, parts in (("battery", [bat]), ("board", [pcb, usb])):
        swept = Part.makeCompound([box2(p.BoundBox.XMin, p.BoundBox.XMax, p.BoundBox.YMin, p.BoundBox.YMax,
                                        p.BoundBox.ZMin, p.BoundBox.ZMax + 40) for p in parts])
        v = swept.common(body).Volume
        if v > 1e-3:
            raise RuntimeError(f"{name} can't be inserted from the top: {v:.3f} mm^3 in the way")

    doc = App.newDocument("OpenToF_Housing")
    for name, shape, color in (("Body", body, (0.9, 0.5, 0.1)), ("Lid", lid, (0.2, 0.5, 0.9)),
                               ("Battery_ref", bat, (0.3, 0.3, 0.3)), ("XIAO_ref", board, (0.1, 0.6, 0.2))):
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = shape
        if App.GuiUp:
            obj.ViewObject.ShapeColor = color
    doc.recompute()
    doc.saveAs(os.path.join(here, "OpenToF_Housing.FCStd"))

    def export(shape, filename):
        mesh = Mesh.Mesh()
        mesh.addFacets(shape.tessellate(0.02))
        mesh.write(os.path.join(stl_dir, filename))

    export(body, "OpenToF_Housing_Body.stl")
    # lid printed upside down: flip and put on the bed
    lid_print = lid.copy()
    lid_print.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    lid_print.translate(V(0, 0, -lid_print.BoundBox.ZMin))
    export(lid_print, "OpenToF_Housing_Lid.stl")

    bb = body.BoundBox
    print(f"body bbox: {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm, vol {body.Volume:.0f} mm^3")
    print(f"pod: {X_THIN:.1f}..{X_THICK:.1f} x {Y_END - BOX_Y0:.1f} x {TOP_Z:.1f} mm incl. lid")
    print(f"lid vol {lid.Volume:.0f} mm^3; screws: {len(SCREWS)}x M2x{SCREW_LEN:.0f}, nut pocket depth {Z_NUT_TOP:.1f}")
    print("OK")


main()
