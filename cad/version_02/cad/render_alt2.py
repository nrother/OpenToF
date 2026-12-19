"""Z-buffer preview renderer for Alternative 2 (badge/clamshell)."""
from pathlib import Path
import numpy as np
import trimesh
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "alt2"

C_BODY = (0.34, 0.43, 0.55)
C_LID = (0.49, 0.56, 0.65)
C_KNOB = (0.85, 0.38, 0.22)
C_CELL = (0.62, 0.70, 0.58)
C_BOARD = (0.10, 0.38, 0.30)
C_METAL = (0.72, 0.74, 0.78)
C_LED = (0.86, 0.25, 0.25)
C_SW = (0.20, 0.20, 0.22)
C_CHIP = (0.12, 0.12, 0.14)
C_USB = (0.72, 0.74, 0.78)
C_BP = (0.27, 0.38, 0.50)
C_CLIP = (0.23, 0.23, 0.25)
C_RET = (0.82, 0.50, 0.18)
CLIP_STL = ROOT / "Veriflite(1).stl"
CLIP_CENTERS_X = (-17.0, 17.0)
CLIP_MID_Z = 20.0
CLIP_CONTACT_Y = 19.0


def load(name):
    return trimesh.load(str(OUT / (name + ".stl")))


def merge(meshes):
    return trimesh.util.concatenate(meshes)


class Scene:
    def __init__(self):
        self.items = []

    def add(self, mesh, colour, edges=True):
        self.items.append((mesh, np.array(colour, float), edges))

    def bounds(self):
        b = np.array([m.bounds for m, _, _ in self.items])
        return b[:, 0].min(0), b[:, 1].max(0)

    def render(self, view, up=(0, 0, 1), size=(1100, 800), pad=0.06, bg=(1, 1, 1),
               light=None):
        v = np.asarray(view, float)
        v /= np.linalg.norm(v)
        up = np.asarray(up, float)
        if abs(np.dot(up, v)) > 0.99:
            up = np.array([0, 1, 0.0]) if abs(v[2]) > 0.9 else np.array([0, 0, 1.0])
        r = np.cross(up, v)
        r /= np.linalg.norm(r)
        u = np.cross(v, r)
        u /= np.linalg.norm(u)
        mn, mx = self.bounds()
        corners = np.array([[x, y, z] for x in (mn[0], mx[0]) for y in (mn[1], mx[1])
                            for z in (mn[2], mx[2])])
        Pc = np.stack([corners @ r, corners @ u], axis=1)
        mnc, mxc = Pc.min(0), Pc.max(0)
        W, H = size
        span = max((mxc[0] - mnc[0]) / W, (mxc[1] - mnc[1]) / H) * (1 + 2 * pad)
        mid = (mnc + mxc) / 2
        img = np.ones((H, W, 3), float) * np.array(bg, float)
        zb = np.full((H, W), -1e18)
        if light is None:
            light = v + 0.30 * u + 0.35 * r
        light = np.asarray(light, float)
        light /= np.linalg.norm(light)
        for mesh, col, edges in self.items:
            V = np.asarray(mesh.vertices)
            F = np.asarray(mesh.faces)
            N = np.asarray(mesh.face_normals)
            px = (V @ r - mid[0]) / span + W / 2
            py = H / 2 - (V @ u - mid[1]) / span
            pz = V @ v
            shade = 0.42 + 0.58 * np.clip(N @ light, 0, 1)
            vis = (N @ v) > 0.0005
            for fi in np.nonzero(vis)[0]:
                i0, i1, i2 = F[fi]
                x0, y0, x1, y1, x2, y2 = px[i0], py[i0], px[i1], py[i1], px[i2], py[i2]
                minx = max(int(np.floor(min(x0, x1, x2))), 0)
                maxx = min(int(np.ceil(max(x0, x1, x2))), W - 1)
                miny = max(int(np.floor(min(y0, y1, y2))), 0)
                maxy = min(int(np.ceil(max(y0, y1, y2))), H - 1)
                if maxx < minx or maxy < miny:
                    continue
                den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
                if abs(den) < 1e-10:
                    continue
                X = np.arange(minx, maxx + 1)[None, :] + 0.5
                Y = np.arange(miny, maxy + 1)[:, None] + 0.5
                w0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / den
                w1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / den
                w2 = 1 - w0 - w1
                mask = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
                if not mask.any():
                    continue
                zz = w0 * pz[i0] + w1 * pz[i1] + w2 * pz[i2]
                subz = zb[miny:maxy + 1, minx:maxx + 1]
                upd = mask & (zz > subz + 1e-7)
                if upd.any():
                    subz[upd] = zz[upd]
                    img[miny:maxy + 1, minx:maxx + 1][upd] = col * shade[fi]
            if edges:
                try:
                    ang = mesh.face_adjacency_angles
                    ea = np.asarray(mesh.face_adjacency_edges)
                    sel_e = ea[ang > np.radians(24.0)]
                except Exception:
                    sel_e = np.zeros((0, 2), int)
                for i0, i1 in sel_e:
                    x0, y0, z0 = px[i0], py[i0], pz[i0]
                    x1, y1, z1 = px[i1], py[i1], pz[i1]
                    L = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
                    if L > 4000:
                        continue
                    tt = np.linspace(0, 1, L)
                    xx = np.clip((x0 + (x1 - x0) * tt).astype(int), 0, W - 1)
                    yy = np.clip((y0 + (y1 - y0) * tt).astype(int), 0, H - 1)
                    zz = z0 + (z1 - z0) * tt
                    vis_l = zz > zb[yy, xx] - 0.25
                    if vis_l.any():
                        img[yy[vis_l], xx[vis_l]] *= 0.62
        return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


# --------------------------------------------------------------------------- dummy components
def meshbox(x0, x1, y0, y1, z0, z1):
    m = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m


def cell_mesh():
    m = trimesh.creation.cylinder(radius=7.15, height=52.0, sections=64)
    m.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    m.apply_translation([0, 9.5, 31.30])
    return m


def board_mesh():
    # XIAO MG24 Sense: 17.78 mm wide (X) x 20.955 mm high (Z), USB at the bottom
    parts = [meshbox(-8.89, 8.89, 5.40, 7.00, 2.86, 23.815)]
    # USB-C body (2.86 overhang downwards, 3.26 thick toward the front, 8.94 wide)
    parts.append(meshbox(-4.47, 4.47, 2.14, 5.40, 0.00, 3.2))
    # a few component blocks on the front (-Y) side for orientation
    for x, z, w, h in [(-2.8, 14.0, 8.0, 7.0), (3.8, 19.0, 5.0, 4.5), (-2.8, 7.5, 3.5, 3.5)]:
        parts.append(meshbox(x - w / 2, x + w / 2, 4.15, 5.40, z - h / 2, z + h / 2))
    return merge(parts)


BTN_X, BTN_Y = -16.1, 6.0
LED_X, LED_Y = 16.1, 6.0


def switch_mesh():
    parts = [meshbox(BTN_X - 3.0, BTN_X + 3.0, BTN_Y - 3.0, BTN_Y + 3.0, 2.8, 7.3)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = trimesh.creation.cylinder(radius=0.3, height=3.45, sections=10)
            p.apply_translation([BTN_X + sx * 3.25, BTN_Y + sy * 2.25, 7.3 + 1.725])
            parts.append(p)
    return merge(parts)


def led_mesh():
    parts = []
    # Ø5.0 body, lens tip Z 0.50 (0.50 recessed), flange Ø5.9 at Z 8.20..9.20, base collar
    for r, z0, z1 in [(2.50, 0.50, 8.20), (2.95, 8.20, 9.20), (2.35, 9.20, 9.90)]:
        p = trimesh.creation.cylinder(radius=r, height=z1 - z0, sections=40)
        p.apply_translation([LED_X, LED_Y, (z0 + z1) / 2])
        parts.append(p)
    return merge(parts)


SIDE_SIGNS = (-1, 1)
LUG_Y, LUG_Z = 9.50, 20.00
WX_HALF = 39.40
def screw_mesh(sx):
    """M2x10 ISO 10642 countersunk screw from the short side; head top 0.40 mm recessed."""
    R = trimesh.transformations.rotation_matrix(-sx * np.pi / 2, [0, 1, 0])  # Z -> +-X inward
    xo = sx * WX_HALF
    head = trimesh.creation.cone(radius=1.90, height=1.90, sections=32)
    head.apply_transform(R)
    head.apply_translation([xo - sx * 0.40, LUG_Y, LUG_Z])   # cone base at recessed head top
    shank = trimesh.creation.cylinder(radius=1.0, height=10.0, sections=24)
    shank.apply_transform(R)
    shank.apply_translation([xo - sx * 0.40 - sx * 5.0, LUG_Y, LUG_Z])
    return merge([head, shank])


def veriflite_clip(xc):
    """Reference Veriflite clip upright directly on the lid back, closed back toward Z=0."""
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


def nut_mesh(sx):
    """M2 nut preview pressed into the inboard end of the lid lug (4.0 A/F, 1.6 thick)."""
    n = trimesh.creation.cylinder(radius=2.31, height=1.6, sections=6)
    n.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    n.apply_translation([sx * 32.00, LUG_Y, LUG_Z])
    return n


def label(im, text, xy=(12, 10), size=18):
    d = ImageDraw.Draw(im)
    d.text(xy, text, fill=(30, 30, 30))
    return im


def assembled_scene(with_parts=True, with_fasteners=True, with_mount=True):
    s = Scene()
    s.add(load("body"), C_BODY)
    s.add(load("lid"), C_LID)
    if with_mount:
        s.add(load("backplate"), C_BP)
    if with_parts:
        s.add(load("knopf"), C_KNOB)
        s.add(led_mesh(), C_LED)
    if with_fasteners:
        for sx in SIDE_SIGNS:
            s.add(screw_mesh(sx), C_METAL)
    return s


def backplate_scene(with_clips=True):
    """One-piece clamp frame (+ optionally two Veriflite clips), rear ISO view."""
    s = Scene()
    s.add(load("backplate"), C_BP)
    if with_clips:
        for xc in CLIP_CENTERS_X:
            s.add(veriflite_clip(xc), C_CLIP, edges=False)
    return s


def full_mount_scene():
    """Complete assembly including backplate, retainers and both Veriflite clips."""
    s = assembled_scene()
    for xc in CLIP_CENTERS_X:
        s.add(veriflite_clip(xc), C_CLIP, edges=False)
    return s


def open_scene(with_parts=True):
    s = Scene()
    s.add(load("body"), C_BODY)
    s.add(load("knopf"), C_KNOB)
    if with_parts:
        s.add(cell_mesh(), C_CELL)
        s.add(board_mesh(), C_BOARD)
        s.add(switch_mesh(), C_SW)
        s.add(led_mesh(), C_LED)
    return s


def lid_scene(with_nuts=True):
    s = Scene()
    s.add(load("lid"), C_LID)
    if with_nuts:
        for sx in SIDE_SIGNS:
            s.add(nut_mesh(sx), C_METAL, edges=False)
    return s


if __name__ == "__main__":
    import sys
    which = sys.argv[1] if len(sys.argv) > 1 else "all"

    def save(im, name):
        im.save(OUT / name)
        print("saved", name, im.size)

    if which in ("all", "assembly"):
        s = assembled_scene()
        # hero 1: front face (-Y) + bottom edge controls (-Z) + left short side (-X) with screw
        save(label(s.render((-0.95, -1.0, -0.55), up=(0, 0, 1), size=(1200, 850)),
                   "ISO vorn/unten/links: M2x10 Senkkopf in der kurzen Seite (Achse X), Steuerleiste unten"), "preview_iso_front.png")
        # front/right view with bottom edge and right short side
        save(label(s.render((0.95, -1.0, -0.55), up=(0, 0, 1), size=(1200, 850)),
                   "ISO vorn/unten/rechts: Schraube in der kurzen Seite, LED rechts, Taster links"), "preview_iso_front2.png")
        # hero 2: back face (+Y) + top (backplate without clips; see preview_backplate for clips)
        save(label(s.render((-0.85, 1.0, 0.60), up=(0, 0, 1), size=(1200, 850)),
                   "ISO hinten/oben: einteilige Klemm-Backplate (Clips siehe preview_backplate.png)"), "preview_iso_back.png")
        # front plan: body front with OpenToF wordmark
        save(label(s.render((0, -1, 0), up=(0, 0, 1), size=(1300, 760)),
                   "Vorderseite (-Y, Body): OpenToF-Schriftzug; Schrauben mittig in den kurzen Seiten"), "preview_front.png")
        # back plan (outside view, +Y)
        save(label(s.render((0, 1, 0), up=(0, 0, 1), size=(1300, 760)),
                   "Rueckseite (+Y): einteilige Klemm-Backplate (Deckel ohne Schriftzug)"), "preview_back.png")
        # short side views: screw centered in the side face (left = -X, right = +X)
        save(label(s.render((-1, 0, 0), up=(0, 0, 1), size=(650, 950)),
                   "Kurze Seite links (-X): M2x10 Senkkopf versenkt, Mitte Y=9,5 / Z=20,0"), "preview_side_left.png")
        save(label(s.render((1, 0, 0), up=(0, 0, 1), size=(650, 950)),
                   "Kurze Seite rechts (+X): M2x10 Senkkopf versenkt, Mitte Y=9,5 / Z=20,0"), "preview_side_right.png")
        # bottom edge: +X to the right, -Y up (front face toward top, back toward bottom)
        save(label(s.render((0, 0, -1), up=(0, -1, 0), size=(1400, 520)),
                   "Steuerleiste unten (-Z): Taster links, USB-C mittig, LED rechts (optional)"), "preview_bottom_edge.png")
    if which in ("all", "mount"):
        s = backplate_scene(with_clips=True)
        save(label(s.render((0.65, 1.0, 0.65), up=(0, 0, 1), size=(1300, 900)),
                   "Einteilige Klemm-Backplate + 2 Veriflite-Clips hochkant (direkt am Deckel, 34 mm Mittenabstand)"), "preview_backplate.png")
        s2 = backplate_scene(with_clips=False)
        save(label(s2.render((0.65, -1.0, 0.65), up=(0, 0, 1), size=(1300, 900)),
                   "Klemm-Backplate (1 Teil) von vorn: 4 Passstifte, Mittelsteg, 2 Senkkopf-Bohrungen (verdeckt)"), "preview_backplate_front.png")
        sm = full_mount_scene()
        save(label(sm.render((0.72, 1.0, 0.58), up=(0, 0, 1), size=(1400, 1000)),
                   "Komplett montiert: Clips direkt am Deckel, kompakte Klemm-Backplate mit verdeckten M2x10 am Deckel"), "preview_mount_iso.png")
        save(label(sm.render((1.0, 0.0, 0.0), up=(0, 0, 1), size=(1050, 950)),
                   "Seitenansicht (+X): Clip direkt am Deckel, geschlossene Rueckseite unten zu Taster/LED/USB-C; M2-Achse Y 9,5 / Z 20"), "preview_mount_side.png")
    if which in ("all", "open"):
        s = open_scene()
        save(label(s.render((0.65, 1.0, 0.95), up=(0, 0, 1), size=(1300, 850)),
                   "Vorderteil offen (Deckel ab, Blick von hinten): Zelle, Platine, Taster, LED"), "preview_open_body.png")
        s0 = open_scene(with_parts=False)
        save(label(s0.render((0.65, 1.0, 0.95), up=(0, 0, 1), size=(1300, 850)),
                   "Vorderteil leer: Buchten, Saeulen, Anschlag"), "preview_body_empty.png")
    if which in ("all", "lid"):
        s = lid_scene()
        save(label(s.render((0.50, -1.0, 0.65), up=(0, 0, 1), size=(1300, 900)),
                   "Deckel von innen (Blick nach +Y): Zellwiegen, 6 Board-Niederhalter (Ecken + Mitte), Taster-/LED-Polster, Mutternhalter"), "preview_lid_inside.png")
        save(label(s.render((0.65, 1.0, 0.85), up=(0, 0, 1), size=(1300, 900)),
                   "Deckel von aussen (+Y), ohne Schriftzug"), "preview_lid_outside.png")
