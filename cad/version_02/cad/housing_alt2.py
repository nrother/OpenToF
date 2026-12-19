"""
OpenToF rev2 -- Alternative 2 (badge / clamshell per sketch).

Front view (X horizontal, Z vertical):
  - 14500 cell across the top (axis X), contact walls left/right
  - XIAO MG24 Sense centred at the bottom (board in XZ, components facing front -Y)
  - TASTER 3301 bottom left, 5 mm LED bottom right
  - USB-C, button and LED are accessible through the bottom wall (Z = 0)
  - two M2x8 screws are inserted from the short sides (axis X, centred at
    Y = 9.5, Z = 20.0): body outer lug and lid inner lug
    sit in line on the screw axis, the nut sits in the lid lug.
    Mounting to the Veriflite clip follows later.

Frame: X = width (78.8), Y = depth (19.0, front 0 .. back 19), Z = height (41.5).
Front part (body) Y 0 .. 9.50; rear part / lid (lid) Y 9.55 .. 19.0.
The lid carries the counter-supports for the cell (2 saddles), contacts (2 webs),
board (U-bracket), button (pressure pad) and LED (pressure block).
"""

from pathlib import Path
import numpy as np
from build123d import *

# --------------------------------------------------------------------------- params
WX, H, T = 78.80, 41.50, 19.00  # +1.5 height for the correctly upright board
Y_SPLIT, GAP_Y = 9.50, 0.05
Y_LID0 = Y_SPLIT + GAP_Y            # 9.55
Y_MID = T / 2.0                     # 9.50
Y_FRONT_IN, Y_BACK_IN = 2.00, 17.00
Z_FLOOR, Z_CEIL = 2.00, H - 2.00    # 2.00, 39.50
WALL = 2.00
R_OUT, R_IN, CH_EDGE = 8.00, 6.00, 1.20  # top R8 outer / R6 inner; 2.0 wall all around (offset)
# Symmetric outline (X symmetry): full width at the top for cell/screw lugs, at the
# bottom narrowed to 48.0 (button/LED); direct trapezoid flank from the lower R6 corner to the
# R6 fillet at the screw guide (corner at Z 14.0, full width from Z ~16.65).
W_BOT, R_BOT, R_SH = 48.00, 6.00, 6.00
Z_SHU = 14.00  # upper corner of the trapezoid flank (rounded with R6)

# cell (14500 along X)
CELL_Y, CELL_Z = 9.50, 31.30  # +1.30: cell above the corrected board top edge (23.815)
CELL_R = 7.25  # groove 14.3 -> 0.10 clearance, 14.45 -> 0.025
SADDLE_X = (-17.00, 17.00)
SADDLE_W = 8.00
SADDLE_Z0, SADDLE_Z1 = CELL_Z - 8.50, CELL_Z + 6.30  # 22.80, 37.60 (1.25 below lip 38.85)
SADDLE_BRIDGE_Y1 = 7.55  # bridge to the upper housing wall, 0.95 mm before the lip tip

# Keystone 209/228 fins -> in the BODY together with cell, board, button and LED.
# Socket rotated 90 deg around the cell axis: the contact channel (11.82 deep) runs along Y
# and is pushed on from the lid/opening side (+Y); the 7.92 width lies along Z.
# Clear contact spacing 59.3 (0.5 mm narrower than 59.8, 0.25 mm inward per side):
# BOTH contacts take up space - the 228 button contact dome protrudes ~1.9 mm from
# the panel inner face into the bay, the 209 spring 2 .. 6 mm. For cells 52.0 .. 53.5:
# 59.3 - L - 1.9 = 5.4 .. 3.9 mm spring travel (within 2 .. 6 mm).
BAY_HALF, FIN_T, REAR = 29.65, 1.65, 6.35
X_FIN = BAY_HALF + FIN_T / 2.0  # 30.475; inner 29.65, outer 31.30, contact outer 37.65
CONTACT_Y = 9.50  # centre of cell axis (Y)
CON_DEPTH_Y, CON_WIDTH_Z = 11.82, 7.92
CON_Y0 = CONTACT_Y - CON_DEPTH_Y / 2  # 3.59: front contact edge (stop)
CON_Y1 = CONTACT_Y + CON_DEPTH_Y / 2  # 15.41: rear contact edge (insertion side)
CON_Z0 = CELL_Z - CON_WIDTH_Z / 2       # 27.34
CON_Z1 = CELL_Z + CON_WIDTH_Z / 2       # 35.26
# two thicker rail cylinders along Y at the upper/lower fin ends (axis Y, print vertical):
# Ø4.40 (R2.20, 2.67x fin thickness), inner clear gap 8.50 around the 7.92 +-0.13 clip width.
FIN_R = FIN_T / 2                   # 0.825
FIN_CYL_R = 2.20  # Ø4.40 (2.67x web thickness; forces from the trampoline clip)
FIN_CYL_Z_GAP = 0.29  # clearance contact width -> cylinder (inner spacing 8.50)
FIN_CYL_Z_BOT = CON_Z0 - FIN_CYL_Z_GAP - FIN_CYL_R   # 24.85 (Innenkante 27.05)
FIN_CYL_Z_TOP = CON_Z1 + FIN_CYL_Z_GAP + FIN_CYL_R   # 37.75 (Innenkante 35.55)
FIN_Z0 = FIN_CYL_Z_BOT - FIN_CYL_R  # 22.65
FIN_Z1 = FIN_CYL_Z_TOP + FIN_CYL_R  # 39.95 (0.45 above ceiling 39.50 -> round lid pocket)
LID_FIN_CLEAR = 0.30                # radial FDM clearance of round lid pockets around Ø4.4 rails (was 0.10 -> too tight)
FIN_CLEAR_R = FIN_CYL_R + LID_FIN_CLEAR   # 2.50: round pocket radius around upper/lower rail
FIN_Y0 = 1.95                       # merges the front wall
FIN_Y1 = 15.30                      # ends behind the contact clips (contact ends at Y 15.41)
CONTACT_Y1 = 15.41                  # trailing edge of Keystone 209/228 clips
CONTACT_OUT_X = X_FIN + FIN_T / 2.0 + REAR   # 36.90: outer edge of the contact rear leg (>=0.24 to inner wall)
LID_CONTACT_PAD_FRONT_Y = 15.38     # lid retaining pads press 0.03 mm onto the clip trailing edge

# board (XIAO MG24 Sense) in XZ: 17.78 wide (X) x 20.955 long/high (Z), USB out of the bottom
BRD_W, BRD_H, BRD_T = 17.78, 20.955, 1.60
BRD_X = BRD_W / 2.0                 # 8.89
BRD_Z0 = 2.86  # USB-C 2.86 overhang -> flush with front Z=0
BRD_Z1 = BRD_Z0 + BRD_H             # 23.815 (0.285 below cell bottom 24.10 at R7.15)
BRD_Y0 = 5.40  # board front face (components toward -Y); USB front at 2.14
BRD_Y1 = BRD_Y0 + BRD_T             # 7.00
USB_X, USB_Y_C, USB_W, USB_H = 9.40, 3.77, 9.40, 3.70   # +0.10 height only (width stays 9.40)

# wake button (axis Z, bottom wall)
BTN_X, BTN_Y = -16.10, 6.00  # same 16.10 spacing as LED; 0.30 mm clearance to web edge X -12.60
BTN_WALL_Z = 1.60  # shoulder for the cap (as in variant 1)
BTN_BODY_Z0, BTN_BODY_Z1 = 2.80, 7.30
BTN_POCKET = 6.15  # 6.0x6.0 body + 0.075 per side (no wobble)
BTN_POCKET_Y0 = BTN_Y - 3.00 - 0.10  # 2.90: front stop, 0.10 before the body edge
# PHAP3301: contacts on the two X sides (2x2), grid 6.50 in X x 4.50 in Y;
# side reliefs for the bent-out leads and thick backstop wall with slots.
BTN_PIN_X, BTN_PIN_Y = 3.25, 2.25
BTN_SIDE_RELIEF_X1 = 3.60  # 0.525 deep relief in the side walls (from X 3.075)
BTN_SIDE_RELIEF_Y0 = 3.30  # front pin (Y 3.75 - 0.35 - 0.10 clearance), open from +Y
BTN_SIDE_RELIEF_Z0 = BTN_BODY_Z1 - 1.20  # 6.10: open at the top, lower body area stays tight
BTN_BACKSTOP_HALF = 1.80  # 3.60 mm wide centre wall (9 mm was too wide for the leads)
BTN_BACKSTOP_Z1 = 13.00  # extended toward the cell: Z 7.30 .. 13.00 = 5.70 mm deep
KNOB_PROUD, KNOB_PIN, KNOB_FLANGE = 0.00, 2.45, 2.95   # 0.00: outer face flush with housing Z=0

# 5-mm RGB LED (axis Z, bottom wall) - recessed so the lens never projects past Z=0
LED_X, LED_Y = 16.10, 6.00  # same 16.10 spacing as button
LED_BODY_R, LED_FLANGE_R = 2.50, 2.95  # Ø5.0 body; flange Ø5.9 max (Kingbright)
LED_TOTAL_LEN, LED_FLANGE_T = 8.60, 1.00  # 8.6 total incl. 1.0 max flange
LED_FLANGE_FRONT_Z = 8.20  # flange front: lens sits 0.3..0.6 mm behind the outer face
LED_FLANGE_BACK_Z = LED_FLANGE_FRONT_Z + LED_FLANGE_T + 0.05  # 9.25: pocket with 0.05 clearance
LED_TOP_Z = LED_FLANGE_BACK_Z + 1.15  # 10.40: room for base/rear cavity
LED_BODY_CLEAR_R, LED_FLANGE_CLEAR_R = 2.65, 3.05  # 0.15 / 0.10 radial clearance in the open cradle
LED_BORE_R = LED_BODY_CLEAR_R  # Ø5.30 in the bottom wall: flush with the cradle, no step
LED_BLOCK_X0, LED_BLOCK_X1 = 10.85, LED_X + 3.65  # 10.85 .. 19.75, merged with the board rib
# lid rear shell mirrors the body groove so the lid also wraps the LED:
LED_SHELL_X0, LED_SHELL_X1 = LED_X - 3.70, LED_X + 3.65  # 12.40 .. 19.75 (0.10 next to the board rib)
LED_SHELL_FRONT_Y = LED_Y + 0.05    # 6.05: 0.05 face gap to the body block (ends Y 6.00)
LED_SHELL_BACK_Y = 10.50            # shell wall behind the flange (flange back Y 8.95)
LED_PAD_FRONT_Y = LED_Y + LED_FLANGE_R + 0.05  # 9.00: reference for the rib to the board hold-down

# closure with two M2x10 screws inserted from the SHORT SIDES (axis X)
LUG_Y, LUG_Z = 9.50, 20.00          # screw exactly centred in the guide (nut top 22.125 clears rail 22.65)
# Beefed-up, symmetric side screw guides: CIRCLE R3.30 around the screw axis
# (Y 9.50 / Z 20.00) -> Y 6.20 .. 12.80, Z 16.70 .. 23.30; constant 3.30 mm radius and
# 1.00 mm rim all around the countersunk head, screw dead centre, bottom at full-width.
LUG_HALF = 3.30
LUG_HALF_Y = LUG_HALF_Z = LUG_HALF
BODY_LUG_LEN = 3.60                 # outer lug on the body, from the side face inward
LID_LUG_LEN = 6.95                  # inner lug extended 2.35 mm inboard for the M2x10 stack
LUG_GAP = 0.05                      # clearance between body lug and lid lug along X
LUG_CLEAR = 0.15                    # relief clearance for the body lug in the lid
# side closure uses countersunk M2x8 ISO 10642 (same 90 deg head as backplate screws):
# 90 deg countersink, head sits SIDE_CSK_RECESS below the short side face (net protection).
SIDE_CSK_R = 1.90                    # M2 ISO 10642 head radius (dk 3.8)
SIDE_CSK_RECESS = 0.40               # head top 0.40 mm below the side face (was 0.85 cap recess)
SIDE_CSK_TOP_R = SIDE_CSK_R + SIDE_CSK_RECESS   # 2.30 at the side face (rim to lug arch R3.2 = 0.90)
SIDE_CSK_DEPTH = SIDE_CSK_TOP_R - 1.25          # 1.05: cone down to the 1.25 mm shank clearance
# all four screws are M2x10 ISO 10642; the extended lid lug carries the nut 2.35 mm
# deeper inboard: roof at X 30.45, nut spans X 28.85..30.45, M2x10 tip (X 29.00) ends
# 0.15 mm inside the nut - no extra sleeve or protruding thread into the cavity.
SIDE_CSK_SCREW_LEN = 10.0
HEX_AF, HEX_H = 4.25, 1.60  # M2 nut 4.0 A/F + 0.25 FDM clearance (4.16 was still too tight in print)
HEX_R = HEX_AF / np.sqrt(3.0)  # 2.454 circumradius -> 4.25 across flats
HEX_LEAD_AF = 4.45  # 0.25 deep lead-in at the opening (guides the nut into the pocket)
HEX_LEAD_R = HEX_LEAD_AF / np.sqrt(3.0)
HEX_DEPTH = 1.75  # pocket floor 0.15 behind the 1.6 thick nut (no jamming)

# perimeter guide lip on the lid, rooted in the base
RING_T = 0.65                        # radial thickness where the lip sits flush on the wall
RING_CLEAR = 0.40                    # radial clearance at the tip (was 0.20 -> bound/tight after FDM)
RING_Y_TIP = 8.50                    # engages 1.00 mm into the body (body split = 9.50)
RING_Y_BASE = 10.50                  # taper now ends 1.0 mm inside the lid: 0.20 clearance at the body seam
# (before: base 9.55 flushed to 0.01 at the seam and blocked full seating around the perimeter)
RING_Z_TOP_INNER = Z_CEIL - RING_T   # 38.85: lower face of the lip at the top wall
# gaps only in the protruding/body part (inside the lid the lip stays continuous):
RING_GAP_LUG_Z = (16.50, 23.50)      # each side wall; body lug spans Z 16.70 .. 23.30
RING_GAP_LUG_Y_END = 13.10           # body lug reaches into the lid half up to Y 12.80
RING_GAP_BTN_X = (-20.80, -11.40)    # bottom wall, button block at X -16.10
RING_GAP_LED_X = (12.85, 19.35)      # bottom wall, LED flange/cradle at X +16.10
RING_GAP_BOT_Y_END = Y_LID0 + 0.06   # 9.61: below that only (button/LED sit in the body)
# top wall: round (cylindrical, R2.30) relief around the Ø4,4 contact rail, not a box
RING_GAP_TOP_Y_END = FIN_Y1 + 0.10   # 15.40: fins reach into the lid half
# side walls: local relief for the Keystone rear legs (outer edge X 36.90)
RING_GAP_CONTACT_X = (WX / 2.0 - WALL - RING_T - 0.40, WX / 2.0 - WALL + 0.20)  # 36.35 .. 37.60
RING_GAP_CONTACT_Y_END = CONTACT_Y1 + 0.05   # 15.46: contacts reach into the lid half
RING_GAP_CONTACT_Z = (CON_Z0 - 0.35, CON_Z1 + 0.35)   # 26.99 .. 35.61

# logo on the BODY front face (Y = 0), centred on the vertical straight-sided section
LOGO_W, LOGO_CZ, LOGO_DEEP = 50.0, 24.40 + (H - 40.0) / 2.0, 0.40   # 25.15

# --------------------------------------------------------------------------- trampoline backplate (separate part)
# Provisional clip spacing reconstructed from the official Veriflite top plate
# (54 mm across two 20 mm clips -> 34 mm centre distance, 14 mm clear gap).
# Both clips are upright (profile length along Z), side by side along X, with the
# closed rounded back of each clip pointing down toward button/LED/USB-C (Z = 0).
CLIP_CENTERS_X = (-17.0, 17.0)      # symmetric about X = 0; spacing 34 mm
CLIP_CENTER_DIST = CLIP_CENTERS_X[1] - CLIP_CENTERS_X[0]
CLIP_WIDTH = 20.0
CLIP_HOLE_MID_Z = 20.0              # hole pair midpoint on the screw-axis height
CLIP_HOLE_SPACING = 28.0            # 28 mm vertical between the two holes (27.9996 exact)
CLIP_HOLE_Z = (CLIP_HOLE_MID_Z - CLIP_HOLE_SPACING / 2.0,
               CLIP_HOLE_MID_Z + CLIP_HOLE_SPACING / 2.0)   # 6.0 / 34.0
CLIP_HOLE_D = 6.75
CLIP_ARM_T = 2.602
CLIP_HOLE_OFF = 1.301               # outer arm face -> hole centre along Y
CLIP_RELIEF_Z0 = 39.00              # lid back top relief for the clips' folded top lip (H 41.5)
CLIP_RELIEF_SLOPE = 0.55            # recess depth in Y per mm above Z0 (0.55 -> 1.375 at H)
CLIP_RELIEF_X_MARGIN = 0.20         # extra width beside the 20 mm clip footprint
# One-piece clamp frame ("Backplate"): clips press directly against the lid back
# (Y = 19); the frame sits behind the clip arms and carries integral locating pins
# through the two Ø6.75 holes per clip. Side tabs reach the existing M2 screw axes.
CLAMP_PRESS = 0.20                  # firm axial preload of the clip arm against the lid back (was 0.10)
CLAMP_T = 2.60                      # beefier frame thickness (was 2.0)
CLAMP_Y0 = T + CLIP_ARM_T - CLAMP_PRESS   # front clamp face (Y = 21.402); seats 0.20 into clip arm
CLAMP_Y1 = CLAMP_Y0 + CLAMP_T             # rear face / print bed (Y = 24.002)
# central spacer bridges the clip height (2.602) but leaves 0.40 mm (two 0.2 mm print
# layers) to the lid when the clamp bars press the clips -> spine front actual Y 19.40;
# total thickness from rear 4.802 (rear 24.002 -> front 19.200 model)
CLAMP_SPINE_LID_GAP = 0.40
CLAMP_SPINE_T = CLAMP_T + CLIP_ARM_T - CLAMP_SPINE_LID_GAP   # 4.802
CLAMP_PIN_R = 3.25                  # Ø6.50 locating pin -> 0.125 mm radial clearance in Ø6.75 clip hole (6.55 was just barely too thick)
LID_PIN_SOCKET_R = 3.40             # Ø6.80 socket in lid back (0.125 mm radial clearance to pin)
LID_PIN_SOCKET_DEPTH = 1.40         # bridge-safe, enough wall left behind the socket
CLAMP_PIN_Y0 = T - LID_PIN_SOCKET_DEPTH + 0.05 + 0.50   # 18.15: 0.50 mm shorter (tip still 0.65 in socket after press)
CLAMP_SPINE_GAP = 0.50              # spine front shortened 0.50 from lid (Y 19.50 instead of 19.00)
LID_PIN_BOSS_R = 4.80               # inner reinforcement bosses around the four sockets
LID_PIN_BOSS_FRONT_Y = 14.60        # bosses reach 2.4 mm forward from the inner back wall
CLAMP_BAR_HX = 5.50                 # vertical bar around each clip's hole pair
CLAMP_BAR_Z0, CLAMP_BAR_Z1 = CLIP_HOLE_MID_Z - 18.0, CLIP_HOLE_MID_Z + 17.5   # 2 .. 37.5
CLAMP_BAR_R = 3.50                  # corner radius of the holders inside the clips
CLAMP_BAR_EDGE_R = 0.50             # soft edge radius front/rear
CLAMP_PIN_TIP_R = CLAMP_PIN_R - 0.50   # lead-in radius at pin tip (45 deg over 0.5 mm)
CLAMP_PIN_TIP_L = 0.50
CLAMP_BRIDGE_Z = (13.50, 26.50)     # crossbar between the two clip bars / central spine
CLAMP_BRIDGE_X = CLIP_CENTERS_X[1] + CLAMP_BAR_HX   # 22.5: stays inside clip outline
CLAMP_BRIDGE_R = 3.00               # rounded corners of the crossbar in XZ
CLAMP_SPINE_HX = 6.00               # central spine in 14 mm gap between clips (1 mm clearance)
# Backplate is fixed to the lid by 2 hidden M2x10 countersunk screws in the central
# spine; captive M2 nuts sit in two bosses integrated into the lid inner back wall.
M2_BP_SCREW_Z = (8.0, 18.0)
M2_CLEAR_R = 1.25                   # Ø2.5 clearance (0.25 mm radial for FDM)
M2_CSK_R = 1.90
M2_CSK_RECESS = 0.80                # countersunk M2x10 heads sit 0.80 mm below the rear face
LID_BOSS_R = 3.50                   # robust wall around the 4.03 AF nut pocket
LID_BOSS_FRONT_Y = 14.20            # boss extends 2.8 mm forward from lid inner back wall
LID_NUT_POCKET_ROOF = LID_BOSS_FRONT_Y + HEX_DEPTH   # 15.85: hex pocket depth 1.65 from boss front

STR2 = None


# --------------------------------------------------------------------------- helpers
def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(
        abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def prism_y(face, y0, y1):
    """2D face in the XZ plane (global X,Z) extruded along +Y from y0."""
    return Pos(0, y0, 0) * extrude(face, amount=y1 - y0, dir=(0, 1, 0))


def prism_xy(face, z0, z1):
    """2D face in the XY plane extruded along +Z from z0."""
    return Pos(0, 0, z0) * extrude(face, amount=z1 - z0)


def rx_prism(face, y0, y1):
    """Face on Plane.XY extruded along +Y (for XZ features? kept explicit)."""
    return Pos(0, y0, 0) * extrude(face, amount=y1 - y0, dir=(0, 1, 0))


def cyl_y(r, y0, y1, x, z):
    return Pos(x, min(y0, y1), z) * Rot(X=-90) * Cylinder(
        r, abs(y1 - y0), align=(Align.CENTER, Align.CENTER, Align.MIN))


def cyl_x(r, x0, x1, y, z):
    return Pos(min(x0, x1), y, z) * Rot(Y=90) * Cylinder(
        r, abs(x1 - x0), align=(Align.CENTER, Align.CENTER, Align.MIN))


def cyl_z(r, z0, z1, x, y):
    return Pos(x, y, min(z0, z1)) * Cylinder(
        r, abs(z1 - z0), align=(Align.CENTER, Align.CENTER, Align.MIN))


def hex_x(y0, z0, x0, x1, r=HEX_R):
    """Hex prism, axis X, from x0 to x1, centred at (y0, z0)."""
    f = Plane.YZ * Pos(y0, z0) * RegularPolygon(r, 6)
    return Pos(min(x0, x1), 0, 0) * extrude(f, amount=abs(x1 - x0), dir=(1, 0, 0))


def hex_y(y0, y1, x, z, r=HEX_R):
    f = Plane.XZ * Pos(x, z) * RegularPolygon(r, 6)
    return Pos(0, min(y0, y1), 0) * extrude(f, amount=abs(y1 - y0), dir=(0, 1, 0))


def cone_z(r0, r1, z0, h, x, y):
    return Pos(x, y, z0) * Cone(r0, r1, h, align=(Align.CENTER, Align.CENTER, Align.MIN))


def cone_y(r0, r1, y0, h, x, z):
    """Cone along +Y; radius r0 at y0, r1 at y0+h."""
    return Pos(x, y0, z) * Rot(X=-90) * Cone(
        r0, r1, h, align=(Align.CENTER, Align.CENTER, Align.MIN))


def cone_x(r0, r1, x0, h, y, z):
    """Cone along +X; radius r0 at x0, r1 at x0+h."""
    return Pos(x0, y, z) * Rot(Y=90) * Cone(
        r0, r1, h, align=(Align.CENTER, Align.CENTER, Align.MIN))


def face_xz(pts=None, cx=0.0, cz=0.0, w=None, h=None, r=None):
    if pts is not None:
        return Plane.XZ * make_face(Polyline(*pts, close=True))
    return Plane.XZ * Pos(cx, cz) * RectangleRounded(w, h, r)


def prism_xz_pts(pts, y0, y1):
    return prism_y(Plane.XZ * make_face(Polyline(*pts, close=True)), y0, y1)


def prism_yz_pts(pts, x0, x1):
    """Polygon in YZ (global Y, Z) extruded along +X from x0."""
    f = Plane.YZ * make_face(Polyline(*pts, close=True))
    return Pos(x0, 0, 0) * extrude(f, amount=x1 - x0, dir=(1, 0, 0))


# --------------------------------------------------------------------------- outer silhouettes
def _silhouette_face():
    """Symmetric trapezoid/shield outline in XZ: flat bottom (half 24.0), from the
    lower R6 corners (button/LED) directly diagonally up to Z 14.0, there an R6
    fillet into the vertical side (full width from Z ~16.65), R8 at the top."""
    hb, ht = W_BOT / 2, WX / 2
    pts = [(-hb, 0), (hb, 0), (ht, Z_SHU), (ht, H), (-ht, H), (-ht, Z_SHU)]
    f = Plane.XZ * make_face(Polyline(*pts, close=True))

    def verts(xs, zs):
        return [v for v in f.vertices()
                if any(abs(v.X - x) < 1e-4 and abs(v.Z - z) < 1e-4
                       for x, z in zip(xs, zs))]

    for xs, zs, r in (
            ((-ht, ht), (H, H), R_OUT),  # upper corners R8
            ((-ht, ht), (Z_SHU, Z_SHU), R_SH),  # shoulder corners at the screw guide R6
            ((-hb, hb), (0, 0), R_BOT)):  # lower corners R6 (button/LED)
        f = fillet(verts(xs, zs), radius=r)
    return f


outer_face = _silhouette_face()
inner_face = offset(outer_face, -WALL)  # constant 2.0 wall thickness everywhere

# --------------------------------------------------------------------------- BODY (front shell)
body = prism_y(outer_face, 0.0, Y_SPLIT)
# chamfer the perimeter of the front face (Y = 0)
front_edges = [e for e in body.edges() if abs(e.center().Y) < 1e-6]
body = chamfer(front_edges, length=CH_EDGE)
body -= prism_y(inner_face, Y_FRONT_IN, Y_SPLIT + 0.10)

# --- board mounts in the body: only four small corner pads/tabs leave the whole
# --- side edges and the back centre open for LED, button and battery wires ----------
BRD_TAB = 2.40                       # height (Z) of bottom/top/mid pads
# Hold the board only on its outer 0.84 mm edge strips (X 8.05 .. 8.89): the previous
# 2.29 mm overlap reached into the centre and collided with the heatspreader/shield.
BRD_PAD_X0, BRD_PAD_X1 = 8.05, 9.35  # under the 17.78 mm wide board side margins
BRD_BOT_PAD_X0 = 8.05                # bottom pad also well outside D2/K1 access holes (edges 7.58 / -7.24)
BOARD_HOLE_D = 2.10                  # front-wall D2 status LED / K1 reset access holes (+0.10, was 2.00)
BRD_GUIDE_X0, BRD_GUIDE_X1 = 9.15, 12.45  # 3.30 mm thick, 0.26 mm clearance per side (was 0.11 -> too tight)
BRD_GUIDE_Y1 = 7.00  # ends at the board rear; below it the lid pad passes by
BRD_SUPPORT_Y1 = BRD_Y0 - 0.05  # 5.35: front stop 0.05 mm before the board front face
BRD_LID_FRONT_Y = BRD_Y1 + 0.15  # 7.15: lid hold-down 0.15 mm behind the board rear
BRD_MID_Z0, BRD_MID_Z1 = 10.55, 12.95   # middle support on both sides (beefier holder)
BRD_LID_PAD_X1 = 11.35               # 8.05 .. 11.35: 0.84 on board edge, 2.46 mm outward support (was 10.30)
for sx in (-1, 1):
    xa, xb = sorted((sx * BRD_PAD_X0, sx * BRD_PAD_X1))
    xba, xbb = sorted((sx * BRD_BOT_PAD_X0, sx * BRD_PAD_X1))
    for z0, z1 in ((BRD_Z0, BRD_Z0 + BRD_TAB), (BRD_MID_Z0, BRD_MID_Z1),
                   (BRD_Z1 - BRD_TAB, BRD_Z1)):
        # front support pad (0.05 clearance to PCB front at 5.40) + outer guide rib;
        # the bottom pad is narrowed outward so it does not cover the D2/K1 holes
        if z0 == BRD_Z0:
            body += box(xba, xbb, 1.95, BRD_SUPPORT_Y1, z0, z1)
        else:
            body += box(xa, xb, 1.95, BRD_SUPPORT_Y1, z0, z1)
        body += box(*sorted((sx * BRD_GUIDE_X0, sx * BRD_GUIDE_X1)), 1.95, BRD_GUIDE_Y1, z0, z1)
    # positive +Z stop against slipping toward the cell, now full 3.30 mm wide and
    # as deep as the side guides (Y 1.95..7.00): X 8.05..11.35 merges 2.20 mm into
    # the guide rib (X 9.15..12.45). The front block starts on pad+guide (Z 23.715),
    # the lip over the board edge at Z 23.90 (0.085 air). Top is raised to Z 26.20
    # (~side-guide height above the board) and then cut with the cell cylinder
    # R7.25 + 0.20 clearance around the battery axis: the rounded top follows the
    # cell like the battery saddles.
    _sxa, _sxb = sorted((sx * BRD_PAD_X0, sx * 11.35))
    body += box(_sxa, _sxb, 1.95, BRD_SUPPORT_Y1, BRD_Z1 - 0.10, 26.20)
    body += box(_sxa, _sxb, BRD_SUPPORT_Y1, 7.00, BRD_Z1 + 0.085, 26.20)
    body -= cyl_x(CELL_R + 0.20, _sxa, _sxb, CELL_Y, CELL_Z)
    # no top hook: the cell sits directly above the corrected board top edge (Z 23.815)
    # bottom stop below the PCB bottom edge, beside the USB-C body
    body += box(*sorted((sx * 4.95, sx * BRD_GUIDE_X0)), 1.95, 6.10, 1.75, BRD_Z0 - 0.02)

# --- cell saddles in the body (front half-rings, open toward +Y) ------------------
for xs in SADDLE_X:
    body += box(xs - SADDLE_W / 2, xs + SADDLE_W / 2, 1.95, Y_SPLIT,
                SADDLE_Z0, SADDLE_Z1)
    # upper bridge on the front-wall side (Y <= 7.55): fills the gap to the top wall
    # (Z 39.5) without touching the lid guide lip, which only starts at Y = 8.0.
    body += box(xs - SADDLE_W / 2, xs + SADDLE_W / 2, 1.95, SADDLE_BRIDGE_Y1,
                SADDLE_Z1 - 0.05, Z_CEIL + 0.05)
# (cylinders along X are cut below with a helper)

# --------------------------------------------------------------------------- LID (back shell)
lid = prism_y(outer_face, Y_LID0, T)
back_edges = [e for e in lid.edges() if abs(e.center().Y - T) < 1e-6]
lid = chamfer(back_edges, length=CH_EDGE)
lid -= prism_y(inner_face, Y_SPLIT + 0.05, Y_BACK_IN)

# cut the cell saddles now (body ends at 37.60, well below the lid guide lip 38.85)
for xs in SADDLE_X:
    body -= cyl_x(CELL_R, xs - SADDLE_W / 2 - 0.2, xs + SADDLE_W / 2 + 0.2, CELL_Y, CELL_Z)

# --- lid: cell saddles (back half-rings, up to the lid top wall) ------------------
for xs in SADDLE_X:
    lid += box(xs - SADDLE_W / 2, xs + SADDLE_W / 2, Y_LID0, Y_BACK_IN + 0.05,
               SADDLE_Z0, Z_CEIL)
    lid -= cyl_x(CELL_R, xs - SADDLE_W / 2 - 0.2, xs + SADDLE_W / 2 + 0.2, CELL_Y, CELL_Z)

# --------------------------------------------------------------------------- contact fins in the BODY
# Everything electrical/mechanical now sits in the body: cell, both contacts, board,
# button and LED. The fins grow from the body's front wall (Y 1.95) up to Y 14.25 and
# protrude into the empty lid half; the lid only closes and retains (no fins/contacts).
for sx in (-1, 1):
    xf = sx * X_FIN
    xa, xb = xf - FIN_T / 2, xf + FIN_T / 2
    # front stop block: wall (Y 1.95) to contact front edge (Y 3.59), full fin height;
    # the contact is pushed on from +Y and stops here with its leading edge.
    body += box(xf - 1.80, xf + 1.80, FIN_Y0, CON_Y0, FIN_Z0, FIN_Z1)
    # thin contact web (1.65 thick), constant X-Z dumbbell profile along Y
    body += box(xa, xb, FIN_Y0, FIN_Y1, FIN_CYL_Z_BOT, FIN_CYL_Z_TOP)
    # two thicker end rails/cylinders (Ø3.50 = 2.12x fin thickness), axis Y (print vertical)
    for zc in (FIN_CYL_Z_BOT, FIN_CYL_Z_TOP):
        body += cyl_y(FIN_CYL_R, FIN_Y0, FIN_Y1, xf, zc)

# --------------------------------------------------------------------------- side-screw lugs (axis X), arch profile
# Both lugs are arch-shaped as seen along the screw axis (Y-Z plane): straight sides from
# the base wall, ending in a semicircle R3.2 around the screw axis. In print direction
# (body +Y, lid -Y) that is a straight wall that narrows to a dome -> no supports.
_NARC = 25
_zlo, _zhi = LUG_Z - LUG_HALF_Z, LUG_Z + LUG_HALF_Z   # 16.70 .. 23.30
_arc_body = [(LUG_Y + LUG_HALF_Y * np.cos(a), LUG_Z + LUG_HALF_Z * np.sin(a))
             for a in np.linspace(-np.pi / 2, np.pi / 2, _NARC)]
_pts_body = [(1.95, _zlo)] + _arc_body + [(1.95, _zhi)]
_arc_lid = [(LUG_Y + LUG_HALF_Y * np.cos(a), LUG_Z + LUG_HALF_Z * np.sin(a))
            for a in np.linspace(np.pi / 2, 3 * np.pi / 2, _NARC)]
_pts_lid = [(Y_BACK_IN + 0.05, _zhi)] + _arc_lid + [(Y_BACK_IN + 0.05, _zlo)]
_RPY, _RPZ = LUG_HALF_Y + LUG_CLEAR, LUG_HALF_Z + LUG_CLEAR
_arc_pocket = [(LUG_Y + _RPY * np.cos(a), LUG_Z + _RPZ * np.sin(a))
               for a in np.linspace(-np.pi / 2, np.pi / 2, _NARC)]
_pts_pocket = [(Y_SPLIT - 0.10, LUG_Z - _RPZ)] + _arc_pocket + [(Y_SPLIT - 0.10, LUG_Z + _RPZ)]

for sx in (-1, 1):
    xo = sx * WX / 2.0                       # outer short-side face
    x_bi = xo - sx * BODY_LUG_LEN            # inner face of the body lug
    # BODY: arch-shaped screw guide, merged with the front wall (base at Y 1.95)
    body += prism_yz_pts(_pts_body, min(xo, x_bi), max(xo, x_bi))
    # 90 deg countersink for M2x10 ISO 10642 (wide at the outer side face, narrowing inward)
    _ext = 0.20
    if sx > 0:
        body -= cone_x(1.25, SIDE_CSK_TOP_R + _ext,
                       xo - SIDE_CSK_DEPTH, SIDE_CSK_DEPTH + _ext, LUG_Y, LUG_Z)
    else:
        body -= cone_x(SIDE_CSK_TOP_R + _ext, 1.25,
                       xo - _ext, SIDE_CSK_DEPTH + _ext, LUG_Y, LUG_Z)
    body -= cyl_x(1.25, xo + sx * 0.20, x_bi - sx * 0.15, LUG_Y, LUG_Z)

    # LID: arch-shaped nut holder (base at the back wall, dome toward -Y)
    x_lo = x_bi - sx * LUG_GAP               # outboard face of the lid lug
    x_li = x_lo - sx * LID_LUG_LEN           # inboard face (toward housing centre)
    lid += prism_yz_pts(_pts_lid, min(x_lo, x_li), max(x_lo, x_li))

    # LID: fill the gap between nut holder and inner end wall completely ...
    xw = sx * (WX / 2.0 - WALL)
    lid += box(*sorted((xw + sx * 0.05, x_lo - sx * 0.05)), Y_SPLIT,
               Y_BACK_IN + 0.05, _zlo, _zhi)
    # ... except the arch-shaped pocket (body arch + 0.15 mm clearance) that receives
    # the body lug when the lid closes.
    lid -= prism_yz_pts(_pts_pocket, min(xo + sx * LUG_CLEAR, x_lo),
                        max(xo + sx * LUG_CLEAR, x_lo))

    # nut pocket at the inboard end, opening toward the cavity; clearance hole toward the body lug
    x_nut = x_li + sx * HEX_DEPTH            # pocket roof (nut seats here under screw tension)
    lid -= cyl_x(1.25, x_lo + sx * 0.10, x_nut - sx * 0.10, LUG_Y, LUG_Z)
    lid -= hex_x(LUG_Y, LUG_Z, x_li - sx * 0.10, x_nut)
    lid -= hex_x(LUG_Y, LUG_Z, x_li - sx * 0.10, x_li + sx * 0.25, r=HEX_LEAD_R)

# --------------------------------------------------------------------------- lid retaining pads for battery contact clips
# The Keystone clips end at Y 15.41 on the outer rear legs (X |31.55 ... 37.90|,
# Z 27.34 ... 35.26). These lid pads reach forward and hold them against the front stop.
# Because the legs now reach X 37.90 (inside the 37.4 wall), both body and lid side
# walls get a local relief pocket to X 38.10 (leaves >= 1.0 mm outer wall at the top corner).
CONTACT_WALL_POCKET_X0 = WX / 2.0 - WALL - 0.40        # 37.00: opens from the cavity
CONTACT_WALL_POCKET_X1 = 38.10                         # fixed local wall relief (0.45 behind the 37.65 leg)
CONTACT_POCKET_Y0 = CON_Y0 - 0.20                      # 3.39 in body
CONTACT_POCKET_Y1 = CONTACT_Y1 + 0.10                  # 15.51 in lid (pad starts 15.38)
for sx in (-1, 1):
    xa, xb = sorted((sx * (X_FIN + FIN_T / 2.0), sx * CONTACT_OUT_X))
    _wx0, _wx1 = sorted((sx * CONTACT_WALL_POCKET_X0, sx * CONTACT_WALL_POCKET_X1))
    body -= box(_wx0, _wx1, CONTACT_POCKET_Y0, Y_SPLIT + 0.10,
                CON_Z0 - 0.35, CON_Z1 + 0.35)
    lid -= box(_wx0, _wx1, Y_SPLIT - 0.10, CONTACT_POCKET_Y1,
               CON_Z0 - 0.35, CON_Z1 + 0.35)
    lid += box(xa, xb, LID_CONTACT_PAD_FRONT_Y, Y_BACK_IN + 0.05,
               CON_Z0, CON_Z1)

# --------------------------------------------------------------------------- perimeter guide lip
# Closed inner ring around the whole cavity, rooted at the lid's back wall (Y = T, print bed)
# and reaching 1.50 mm into the body. One continuous taper: 0.20 mm clear at the tip (Y 8.0)
# down to 0 at Y 9.55; from there flush/merged with wall and back wall up to the print bed.
inner_core = offset(inner_face, -RING_T)
ring_flush = inner_face - inner_core
# Loft the full contour (outer edge tapered 0.20 -> 0.0 into the wall), then subtract the
# offset inner core; avoids lofting two hollow rings with differing offset edge splits.
ring_tip_outer = offset(inner_face, -RING_CLEAR)
ring_outer = loft([Pos(0, RING_Y_TIP, 0) * ring_tip_outer,
                   Pos(0, RING_Y_BASE, 0) * inner_face], ruled=True)
ring = ring_outer - prism_y(inner_core, RING_Y_TIP - 0.10, T + 0.10)
ring += prism_y(ring_flush, RING_Y_BASE - 0.02, T)

# gaps only in the part that enters the body; inside the lid the lip stays continuous
for sx in (-1, 1):
    ring -= box(*sorted((sx * 35.90, sx * 38.60)), RING_Y_TIP - 0.30, RING_GAP_LUG_Y_END,
                RING_GAP_LUG_Z[0], RING_GAP_LUG_Z[1])
for gx0, gx1 in (RING_GAP_BTN_X, RING_GAP_LED_X):
    ring -= box(gx0, gx1, RING_Y_TIP - 0.30, RING_GAP_BOT_Y_END, 1.00, 3.60)
for sx in (-1, 1):
    # round scallop matching the Ø4,4 rail cylinder (axis Y at X_FIN / FIN_CYL_Z_TOP)
    ring -= cyl_y(FIN_CLEAR_R, RING_Y_TIP - 0.30, RING_GAP_TOP_Y_END,
                  sx * X_FIN, FIN_CYL_Z_TOP)
    ring -= box(*sorted((sx * RING_GAP_CONTACT_X[0], sx * RING_GAP_CONTACT_X[1])),
                RING_Y_TIP - 0.30, RING_GAP_CONTACT_Y_END,
                RING_GAP_CONTACT_Z[0], RING_GAP_CONTACT_Z[1])
lid += ring

# top-back relief wedges under the two clips: their folded top lips slope forward
# starting at Z ~39.2; without relief they would enter the taller lid back (H 41.5).
_rel_z1 = H + 0.20
_rel_y1 = T + 0.20 - CLIP_RELIEF_SLOPE * (_rel_z1 - CLIP_RELIEF_Z0)
_rel_pts = [(T + 0.20, CLIP_RELIEF_Z0), (T + 0.20, _rel_z1), (_rel_y1, _rel_z1)]
for _xc in CLIP_CENTERS_X:
    _xa = _xc - CLIP_WIDTH / 2.0 - CLIP_RELIEF_X_MARGIN
    _xb = _xc + CLIP_WIDTH / 2.0 + CLIP_RELIEF_X_MARGIN
    lid -= prism_yz_pts(_rel_pts, _xa, _xb)

# --------------------------------------------------------------------------- lid: 6 hold-down pads
# Corner pads + a middle pad on each side make the holder stiffer; the side edges stay
# open in two windows (Z 5.26 .. 10.55 and 12.95 .. 18.24), the back centre and top
# centre stay open for soldering and routing LED / button / battery wires.
for sx in (-1, 1):
    xa, xb = sorted((sx * BRD_PAD_X0, sx * BRD_LID_PAD_X1))
    for z0, z1 in ((BRD_Z0, BRD_Z0 + BRD_TAB), (BRD_MID_Z0, BRD_MID_Z1),
                   (BRD_Z1 - BRD_TAB, BRD_Z1)):
        lid += box(xa, xb, BRD_LID_FRONT_Y, Y_BACK_IN + 0.05, z0, z1)

# --------------------------------------------------------------------------- wake button holder (body) + lid pad
# U-channel open toward +Y (back) and +Z (top); prints as vertical walls.
# Tight body pocket 6.15 x 6.15 (front stop Y 2.90, side faces X +-3.075); the lid pad
# closes the back 0.05 behind the body. Upper side walls get lead reliefs so the four
# sideways-bent pins pass freely (switch inserted from +Y).
body += box(BTN_X - 4.50, BTN_X + 4.50, 1.95, Y_SPLIT, BTN_WALL_Z, BTN_BODY_Z1)
body -= box(BTN_X - BTN_POCKET / 2, BTN_X + BTN_POCKET / 2,
            BTN_POCKET_Y0, Y_SPLIT + 0.20, BTN_WALL_Z, BTN_BODY_Z1 + 0.10)
for sx in (-1, 1):
    body -= box(*sorted((BTN_X + sx * BTN_POCKET / 2, BTN_X + sx * BTN_SIDE_RELIEF_X1)),
                BTN_SIDE_RELIEF_Y0, Y_SPLIT + 0.20,
                BTN_SIDE_RELIEF_Z0, BTN_BODY_Z1 + 0.10)
# central backstop wall (X BTN_X +-1.80 = 3.60 wide) so the four leads at X +-3.25
# pass freely on both sides (no slots needed); instead ~5.70 mm long toward the battery
# (Z 7.30 .. 13.00): about as stiff as the wide wall, with plenty of lead clearance.
body += box(BTN_X - BTN_BACKSTOP_HALF, BTN_X + BTN_BACKSTOP_HALF,
            1.95, Y_SPLIT, BTN_BODY_Z1, BTN_BACKSTOP_Z1)

# bottom wall: cap bore + outer 45-deg countersink
body -= cyl_z(KNOB_PIN + 0.25, -0.10, BTN_WALL_Z + 0.10, BTN_X, BTN_Y)
body -= cone_z(KNOB_PIN + 0.85, KNOB_PIN + 0.25, -0.10, 0.70, BTN_X, BTN_Y)

# lid pad: closes the back of the tight button pocket, 0.05 behind the switch body but
# with 0.15 mm radial play inside the pocket and 0.22 mm clear of the backstop/block
# top (before: only 0.02 mm in Z and 0.05 mm in X -> bound on the switch side).
BTN_LID_PAD_HALF = BTN_POCKET / 2.0 - 0.15     # 2.925 (pad width 5.85)
lid += box(BTN_X - BTN_LID_PAD_HALF, BTN_X + BTN_LID_PAD_HALF,
           9.05, Y_BACK_IN + 0.05, 1.85, BTN_BODY_Z1 - 0.22)

# --------------------------------------------------------------------------- LED holder (body) + lid pad
# Open half-groove cradle in the body, open toward +Y (lid side), so the LED is just
# dropped in - no ring to press through. Stepped along Z: body groove, wider flange
# pocket between two shoulders (axial stop), then clearance behind the flange.
# Wall bore Ø5.30 equals the cradle channel (R2.65), so there is no step at the wall.
body += box(LED_BLOCK_X0, LED_BLOCK_X1, 1.95, LED_Y, Z_FLOOR, LED_TOP_Z)
body -= cyl_z(LED_BODY_CLEAR_R, Z_FLOOR - 0.10, LED_FLANGE_FRONT_Z, LED_X, LED_Y)
body -= cyl_z(LED_FLANGE_CLEAR_R, LED_FLANGE_FRONT_Z, LED_FLANGE_BACK_Z, LED_X, LED_Y)
body -= cyl_z(LED_BODY_CLEAR_R, LED_FLANGE_BACK_Z, LED_TOP_Z + 0.10, LED_X, LED_Y)
body -= cyl_z(LED_BORE_R, -0.10, Z_FLOOR + 0.10, LED_X, LED_Y)

# --------------------------------------------------------------------------- board status LED + reset access
# Two Ø2 through-holes in the front wall (Y 0..2), aligned with the onboard
# D2 status LED and K1 reset button near the USB end of the XIAO MG24 Sense.
# KiCad board coords (USB down, component side to front): D2 X -6.24 / Z 4.16,
# K1 X +6.58 / Z 3.94; both holes shifted 0.15 mm up (+Z), away from the bottom edge.
BOARD_HOLE_SHIFT_Z = 0.15
BOARD_LED_X, BOARD_LED_Z = -6.24, 4.16 + BOARD_HOLE_SHIFT_Z   # Z 4.31
BOARD_RST_X, BOARD_RST_Z = 6.58, 3.94 + BOARD_HOLE_SHIFT_Z    # Z 4.09
for _hx, _hz in ((BOARD_LED_X, BOARD_LED_Z), (BOARD_RST_X, BOARD_RST_Z)):
    body -= cyl_y(BOARD_HOLE_D / 2.0, -0.20, Y_FRONT_IN + 0.20, _hx, _hz)
# lid rear shell: complementary stepped half-shell around the rear half of the LED.
# Same groove profile as the body (R2.65 body channel, R3.05 flange pocket with both
# Z shoulders) -> when the lid closes, body + lid fully enclose the LED radially and
# capture the flange axially. Shell is open toward -Y and prints as an open trough.
lid += box(LED_SHELL_X0, LED_SHELL_X1, LED_SHELL_FRONT_Y, LED_SHELL_BACK_Y,
           Z_FLOOR, LED_TOP_Z)
lid -= cyl_z(LED_BODY_CLEAR_R, Z_FLOOR - 0.10, LED_FLANGE_FRONT_Z, LED_X, LED_Y)
lid -= cyl_z(LED_FLANGE_CLEAR_R, LED_FLANGE_FRONT_Z, LED_FLANGE_BACK_Z, LED_X, LED_Y)
lid -= cyl_z(LED_BODY_CLEAR_R, LED_FLANGE_BACK_Z, LED_TOP_Z + 0.10, LED_X, LED_Y)
# support block behind the shell (Y 10.50 .. 17.05) ties it to the lid back wall
lid += box(LED_BLOCK_X0, LED_BLOCK_X1, LED_SHELL_BACK_Y, Y_BACK_IN + 0.05,
           Z_FLOOR, LED_TOP_Z)
# lid bridge: closes the gap between support block and the lower right board hold-down pad
lid += box(BRD_LID_PAD_X1 - 0.15, LED_BLOCK_X0 + 0.10, LED_PAD_FRONT_Y, Y_BACK_IN + 0.05,
           BRD_Z0, BRD_Z0 + BRD_TAB)

# --------------------------------------------------------------------------- USB-C slot in the bottom wall
usb_face = Plane.XY * Pos(0, USB_Y_C) * RectangleRounded(USB_W, USB_H, 1.2)
body -= prism_xy(usb_face, -0.50, Z_FLOOR + 0.20)
# Integrated breakaway print support: without it the 9.4 mm slot roof prints as a
# bridge in body orientation and sags down into the USB opening. This thin fin
# (0.40 wide x 1.20 deep, recessed 0.40 from both wall faces) grows vertically from
# the lower edge during the print and carries the roof at mid-span; cut it out at the
# top/bottom 0.20 mm overlap after printing and pull it off.
USB_SLOT_SUPPORT_W = 0.40
USB_SLOT_SUPPORT_D = 1.20
USB_SLOT_SUPPORT_Z0 = (WALL - USB_SLOT_SUPPORT_D) / 2.0   # 0.40
body += box(-USB_SLOT_SUPPORT_W / 2.0, USB_SLOT_SUPPORT_W / 2.0,
            USB_Y_C - USB_H / 2.0 - 0.20, USB_Y_C + USB_H / 2.0 + 0.20,
            USB_SLOT_SUPPORT_Z0, USB_SLOT_SUPPORT_Z0 + USB_SLOT_SUPPORT_D)

# --------------------------------------------------------------------------- wordmark on the body front face
_LOGO_PATH = Path(__file__).resolve().parent.parent / "OpenToF_Wordmark_logo.png"


def _logo_faces():
    import contourpy
    from PIL import Image
    _im = Image.open(_LOGO_PATH)
    _m = (np.array(_im)[:, :, 3] > 128).astype(float)
    _ys, _xs = np.nonzero(_m)
    _x0, _x1, _y0, _y1 = _xs.min(), _xs.max(), _ys.min(), _ys.max()
    _s = LOGO_W / (_x1 - _x0 + 1)
    _cx, _cy = (_x0 + _x1) / 2, (_y0 + _y1) / 2

    def _dp(P, tol):
        keep = np.zeros(len(P), bool)
        keep[0] = keep[-1] = True
        st = [(0, len(P) - 1)]
        while st:
            i, j = st.pop()
            if j - i < 2:
                continue
            A, B = P[i], P[j]
            ab = B - A
            d = np.abs(ab[0] * (P[i + 1:j] - A)[:, 1] - ab[1] * (P[i + 1:j] - A)[:, 0]) / (
                np.linalg.norm(ab) + 1e-12)
            k = int(np.argmax(d))
            if d[k] > tol:
                m = i + 1 + k
                keep[m] = True
                st += [(i, m), (m, j)]
        return P[keep]

    def _poly(r):
        r = np.asarray(r)
        if np.linalg.norm(r[0] - r[-1]) < 1e-9:
            r = r[:-1]
        far = int(np.argmax(np.linalg.norm(r - r[0], axis=1)))
        a1 = _dp(r[:far + 1], 0.35)
        a2 = _dp(np.vstack([r[far:], r[:1]]), 0.35)
        q = np.vstack([a1[:-1], a2[:-1]])
        if len(q) < 3:
            return None
        # Front view (-Y): +X is to the right, image x stays unmirrored
        return Plane.XZ * make_face(Polyline(
            *[((v[0] - _cx) * _s, -(v[1] - _cy) * _s + LOGO_CZ) for v in q], close=True).edges())

    _gen = contourpy.contour_generator(z=_m, fill_type="OuterCode")
    _faces = []
    for _p, _c in zip(*_gen.filled(0.5, 1.0)):
        _idx = np.where(_c == 1)[0]
        _rings = [_p[i:_idx[k + 1] if k + 1 < len(_idx) else len(_p)]
                  for k, i in enumerate(_idx)]
        _f = _poly(_rings[0])
        if _f is None:
            continue
        for _h in _rings[1:]:
            _g = _poly(_h)
            if _g is not None:
                _f = _f - _g
        _faces.append(_f)
    return _faces


_logo = None
if _LOGO_PATH.exists():
    for _f in _logo_faces():
        _e = prism_y(_f, -0.10, LOGO_DEEP)
        _logo = _e if _logo is None else _logo + _e
    body -= _logo

# knob cap (Tasterkappe)
# flat outer face at Z = 0 (coplanar with the housing bottom, nothing protrudes);
# pin Z 0..1.60 through the bottom wall, flange Z 1.60..2.50 bearing on the shoulder
knob = cyl_z(KNOB_PIN, -KNOB_PROUD, BTN_WALL_Z, BTN_X, BTN_Y)
knob += cyl_z(KNOB_FLANGE, BTN_WALL_Z, BTN_WALL_Z + 0.60, BTN_X, BTN_Y)
knob += cone_z(KNOB_FLANGE, KNOB_FLANGE - 0.30, BTN_WALL_Z + 0.60, 0.30, BTN_X, BTN_Y)

# --------------------------------------------------------------------------- trampoline clamp frame (one part)
# One-piece "Backplate" behind both clips. The clips touch the lid back directly
# (Y = 19); the frame bars press their arm faces (CLAMP_PRESS = 0.20 mm) and integral
# Ø6.64 pins locate in the Ø6.75 clip holes. Printed with the rear face on the bed.
_bw = 2.0 * CLAMP_BAR_HX
_bh = CLAMP_BAR_Z1 - CLAMP_BAR_Z0
_bz = 0.5 * (CLAMP_BAR_Z0 + CLAMP_BAR_Z1)
# frame footprint: two holder bars + crossbar (CLAMP_T = 2.60 thick)
_frame_2d = (Pos(CLIP_CENTERS_X[0], _bz) * RectangleRounded(_bw, _bh, CLAMP_BAR_R)
             + Pos(CLIP_CENTERS_X[1], _bz) * RectangleRounded(_bw, _bh, CLAMP_BAR_R)
             + Pos(0.0, 0.5 * (CLAMP_BRIDGE_Z[0] + CLAMP_BRIDGE_Z[1]))
             * RectangleRounded(2.0 * CLAMP_BRIDGE_X,
                               CLAMP_BRIDGE_Z[1] - CLAMP_BRIDGE_Z[0],
                               CLAMP_BRIDGE_R))
backplate = prism_y(Plane.XZ * _frame_2d, CLAMP_Y0, CLAMP_Y1)
_be = [e for e in backplate.edges()
       if abs(e.bounding_box().max.Y - e.bounding_box().min.Y) < 1e-4
       and (abs(e.center().Y - CLAMP_Y0) < 1e-4
            or abs(e.center().Y - CLAMP_Y1) < 1e-4)]
if _be:
    backplate = fillet(_be, radius=CLAMP_BAR_EDGE_R)

# central spine between the clips: CLAMP_SPINE_T = 2.50, i.e. 0.10 mm thinner than the
# clip arm (2.602) and 0.10 behind the clamp-bar front face -> it stays clear of the lid
# (actual gap 0.10 behind the clip outer face) and the bars press the clips properly.
_spine_2d = Pos(0.0, _bz) * RectangleRounded(2.0 * CLAMP_SPINE_HX, _bh, CLAMP_BAR_R)
_spine_y0 = CLAMP_Y1 - CLAMP_SPINE_T          # 21.502 (front face)
_spine = prism_y(Plane.XZ * _spine_2d, _spine_y0, CLAMP_Y1)
_se = [e for e in _spine.edges()
       if abs(e.bounding_box().max.Y - e.bounding_box().min.Y) < 1e-4
       and (abs(e.center().Y - _spine_y0) < 1e-4
            or abs(e.center().Y - CLAMP_Y1) < 1e-4)]
if _se:
    _spine = fillet(_se, radius=CLAMP_BAR_EDGE_R)
backplate += _spine

# locating pins through the clip holes (rounded lead-in nose, no separate retainers)
for _xc in CLIP_CENTERS_X:
    for _hz in CLIP_HOLE_Z:
        _ys = CLAMP_PIN_Y0 + CLAMP_PIN_TIP_L
        backplate += cyl_y(CLAMP_PIN_R, _ys - 0.10, CLAMP_Y0 + 0.12, _xc, _hz)
        backplate += cone_y(CLAMP_PIN_TIP_R, CLAMP_PIN_R,
                            CLAMP_PIN_Y0, CLAMP_PIN_TIP_L, _xc, _hz)
        # inner reinforcement boss on the lid back wall + locating socket
        lid += cyl_y(LID_PIN_BOSS_R, LID_PIN_BOSS_FRONT_Y, Y_BACK_IN + 0.05,
                     _xc, _hz)
        lid -= cyl_y(LID_PIN_SOCKET_R, T - LID_PIN_SOCKET_DEPTH, T + 0.20,
                     _xc, _hz)
# trim the new bosses to the battery cell envelope so the cell keeps its clearance
lid -= cyl_x(CELL_R, -23.0, 23.0, CELL_Y, CELL_Z)

# two hidden M2x10 countersunk screws through the central spine into lid nuts;
# head seats 0.80 mm below the rear face so nothing rubs on the trampoline net
_csk_r_top = M2_CSK_R + M2_CSK_RECESS
_csk_dep = _csk_r_top - M2_CLEAR_R
for _bz in M2_BP_SCREW_Z:
    backplate -= cyl_y(M2_CLEAR_R, T - 0.10, CLAMP_Y1 + 0.20, 0.0, _bz)
    backplate -= cone_y(M2_CLEAR_R, _csk_r_top, CLAMP_Y1 - _csk_dep, _csk_dep,
                        0.0, _bz)

# integrated lid bosses + captive M2 nut pockets on the inside of the back wall
for _bz in M2_BP_SCREW_Z:
    lid += cyl_y(LID_BOSS_R, LID_BOSS_FRONT_Y, Y_BACK_IN + 0.05, 0.0, _bz)
    lid -= hex_y(LID_BOSS_FRONT_Y - 0.10, LID_NUT_POCKET_ROOF, 0.0, _bz,
                 r=HEX_R)
    lid -= hex_y(LID_BOSS_FRONT_Y - 0.10, LID_BOSS_FRONT_Y + 0.25, 0.0, _bz,
                 r=HEX_LEAD_R)
    lid -= cyl_y(M2_CLEAR_R, LID_NUT_POCKET_ROOF - 0.10, T + 0.20, 0.0, _bz)

# --------------------------------------------------------------------------- round lid clearance for Ø4,4 contact rails
# The rails protrude into the lid half (Y up to 15.30). Both recesses are cylindrical
# (R2.30 = rail R2.20 + 0.10) around the rail axes, matching their round shape:
# upper: round pocket into the lid top wall up to Z 40.05 (1.45 outer wall remains);
# lower: round relief at the inner lower corner of the lid screw lug.
for sx in (-1, 1):
    lid -= cyl_y(FIN_CLEAR_R, Y_SPLIT - 0.10, FIN_Y1 + 0.10,
                 sx * X_FIN, FIN_CYL_Z_TOP)
    lid -= cyl_y(FIN_CLEAR_R, 0.0, FIN_Y1 + 0.20,
                 sx * X_FIN, FIN_CYL_Z_BOT)

# --------------------------------------------------------------------------- export
out = Path(__file__).resolve().parent.parent / "out" / "alt2"
out.mkdir(parents=True, exist_ok=True)
print_dir = out / "print"
print_dir.mkdir(exist_ok=True)

parts = {"body": body, "lid": lid, "knopf": knob, "backplate": backplate}

for name, obj in parts.items():
    export_stl(obj, str(out / (name + ".stl")))
    export_step(obj, str(out / (name + ".step")))
    bb = obj.bounding_box()
    print("%-13s bbox X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f  vol %.1f mm3" % (
        name, bb.min.X, bb.max.X, bb.min.Y, bb.max.Y, bb.min.Z, bb.max.Z, obj.volume))

# --------------------------------------------------------------------------- print files
# OCP tessellation of the filleted lug corners leaves 4 zero-area sliver triangles per
# shell; strip them so the STL meshes are watertight single solids.
import trimesh
for _name in ("body", "lid", "backplate"):
    _p = out / (_name + ".stl")
    _m = trimesh.load(str(_p))
    _m.merge_vertices()
    _m.update_faces(_m.nondegenerate_faces())
    _m.remove_unreferenced_vertices()
    if not _m.is_watertight:
        print("WARNUNG: %s.stl nicht wasserdicht" % _name)
    _m.export(str(_p))

# body: front face (Y=0) on the bed -> installed +Y becomes print +Z
from trimesh.transformations import rotation_matrix

b = trimesh.load(str(out / "body.stl"))
M = rotation_matrix(np.pi / 2, [1, 0, 0])          # Y -> Z, Z -> -Y
b.apply_transform(M)
b.apply_translation([0, 0, -b.bounds[0][2]])
b.export(print_dir / "body_print.stl")

# lid: back face (Y=19) on the bed -> installed -Y becomes print +Z
l = trimesh.load(str(out / "lid.stl"))
M = rotation_matrix(-np.pi / 2, [1, 0, 0])         # Y -> -Z, Z -> Y
l.apply_transform(M)
l.apply_translation([0, 0, -l.bounds[0][2]])
l.export(print_dir / "lid_print.stl")

# knob: flange bottom on the bed, pin up (installed -Z -> print +Z)
k = trimesh.load(str(out / "knopf.stl"))
M = rotation_matrix(np.pi, [1, 0, 0])              # Z -> -Z
k.apply_transform(M)
k.apply_translation([0, 0, -k.bounds[0][2]])
k.export(print_dir / "knopf_print.stl")

# backplate: rear clip face on the bed (Y = 23 -> print Z = 0), side tabs up
bp = trimesh.load(str(out / "backplate.stl"))
M = rotation_matrix(-np.pi / 2, [1, 0, 0])         # Y -> -Z, Z -> Y
bp.apply_transform(M)
bp.apply_translation([0, 0, -bp.bounds[0][2]])
bp.export(print_dir / "backplate_print.stl")

for name, obj in parts.items():
    print("mass %-13s %.1f g" % (name, obj.volume * 1.27 / 1000.0))
_total = (body.volume + lid.volume + knob.volume + backplate.volume) * 1.27 / 1000.0
print("TOTAL body+lid+knopf+backplate (1 Teil) %.1f g" % _total)
print("Schrauben: 2x M2x10 Senkkopf ISO10642 (kurze Seiten, Achse X) fuer Body+Deckel, "
      "2x M2x10 Senkkopf (verdeckt) fuer Backplate an Deckel; Achse Y = %.2f, Z = %.2f" % (
          LUG_Y, LUG_Z))
