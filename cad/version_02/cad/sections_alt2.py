"""Cross-section drawings (validation) for Alternative 2 (badge)."""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_alt2 import load, cell_mesh, board_mesh, switch_mesh, led_mesh, screw_mesh, nut_mesh, OUT

BODY = load("body"); LID = load("lid"); KNOB = load("knopf")
BACKPLATE = load("backplate")
CELL = cell_mesh(); BOARD = board_mesh(); SW = switch_mesh(); LED = led_mesh()
SCREWS = [screw_mesh(-1), screw_mesh(1)]
NUTS = [nut_mesh(-1), nut_mesh(1)]

# USB body separated (rounded corners approximated by the plain box is fine here)
USB = trimesh.creation.box(extents=[8.94, 3.26, 2.86])
USB.apply_translation([0, 3.77, 1.43])

ITEMS = [
    ("body", BODY, "#37506e", 1.6),
    ("lid", LID, "#7b8fa6", 1.6),
    ("backplate", BACKPLATE, "#263b52", 1.4),
    ("knopf", KNOB, "#d85a32", 1.0),
    ("cell", CELL, "#7f9b78", 0.9),
    ("board", BOARD, "#1f6b50", 1.0),
    ("switch", SW, "#222222", 1.0),
    ("led", LED, "#d63838", 1.0),
    ("usb", USB, "#8a8f96", 1.0),
    ("screw", SCREWS[0], "#c0c6ce", 0.9),
    ("screw", SCREWS[1], "#c0c6ce", 0.9),
    ("nut", NUTS[0], "#a8afb8", 0.9),
    ("nut", NUTS[1], "#a8afb8", 0.9),
]

XS = [
    ("A  X = +17.0  (Zellwiege, YZ)", [1, 0, 0], 17.0),
    ("B  X = -16.1  (Tasterachse, YZ)", [1, 0, 0], -16.1),
    ("C  X = +16.1  (LED-Achse, YZ)", [1, 0, 0], 16.1),
    ("D  X = 0.0  (USB / Platine / Zelle, YZ)", [1, 0, 0], 0.0),
    ("E  Z = 20.0  (Schrauben X = +-35 mittig, XY)", [0, 0, 1], 20.0),
    ("F  Z = 31.3  (Zellachse, XY)", [0, 0, 1], 31.3),
]

fig, axs = plt.subplots(3, 2, figsize=(20, 19))
for ax, (title, normal, pos) in zip(axs.ravel(), XS):
    normal = np.array(normal, float)
    for name, mesh, col, lw in ITEMS:
        try:
            segs = trimesh.intersections.mesh_plane(mesh, plane_normal=normal, plane_origin=normal * pos)
        except Exception:
            segs = None
        if segs is None or len(segs) == 0:
            continue
        if normal[0] == 1:
            h, v = 1, 2
            hl, vl = "Y", "Z"
        else:
            h, v = 0, 1
            hl, vl = "X", "Y"
        for s in segs:
            ax.plot(s[:, h], s[:, v], color=col, lw=lw, solid_capstyle="round")
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=13)
    ax.set_xlabel(hl); ax.set_ylabel(vl)
    ax.grid(True, alpha=0.3)
    if normal[0] == 1:
        ax.set_xlim(-3, 22)
        ax.set_ylim(-2, 44)
    else:
        ax.set_xlim(-41, 41)
        ax.set_ylim(-2, 22)
plt.tight_layout()
plt.savefig(OUT / "preview_sections.png", dpi=120)
print("saved preview_sections.png")
