"""
export_dxf.py  -  Generate a 3D DXF of the crossplane I4 for AutoCAD
====================================================================

Unlike the NXOpen journals in ``nx_journals/`` (which only run *inside*
Siemens NX), this script runs in plain CPython and writes a real 3D DXF file
using the ``ezdxf`` library. AutoCAD opens DXF directly (File > Open); to get a
``.dwg`` simply use *Save As > AutoCAD Drawing (*.dwg)* once it is open.

The geometry is generated from the SAME single source of truth
(``specs/engine_parameters.py``) and laid out with the identical coordinate
convention as the NX model:

    X -> crankshaft axis   Z -> bore axis ("up")   Y -> front/back

Every component is placed on its own AutoCAD layer with a distinct color, so in
AutoCAD you can freeze the BLOCK / HEAD layers to look at the crankshaft,
pistons and connecting rods inside.

Run:
    python cad_export/export_dxf.py
Output:
    cad_export/crossplane_i4_500.dxf
"""

from __future__ import annotations

import math
import os
import sys

import ezdxf
from ezdxf.render import MeshBuilder, MeshTransformer
from ezdxf.math import Matrix44, Vec3

# Make specs/ importable regardless of where we are launched from.
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
for _p in (_ROOT, os.path.join(_ROOT, "specs")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from engine_parameters import get_params  # noqa: E402


# --------------------------------------------------------------------------- #
#  Layers: name -> AutoCAD Color Index (ACI)
# --------------------------------------------------------------------------- #
LAYERS = {
    "BLOCK": 8,    # dark grey
    "HEAD": 9,     # light grey
    "CRANK": 1,    # red
    "PISTON": 2,   # yellow
    "ROD": 5,      # blue
    "CAM": 3,      # green
}

TESS = 48  # circle tessellation segments (higher = smoother)


# --------------------------------------------------------------------------- #
#  Geometry helpers (return MeshTransformer instances)
# --------------------------------------------------------------------------- #
def _rotation_to(src, dst) -> Matrix44:
    """Rotation matrix that maps unit vector ``src`` onto unit vector ``dst``."""
    s = Vec3(src).normalize()
    d = Vec3(dst).normalize()
    cross = s.cross(d)
    mag = cross.magnitude
    if mag < 1e-9:
        if s.dot(d) > 0:
            return Matrix44()  # already aligned
        # anti-parallel: rotate 180 deg about any perpendicular axis
        perp = Vec3(1, 0, 0) if abs(s.x) < 0.9 else Vec3(0, 1, 0)
        axis = s.cross(perp).normalize()
        return Matrix44.axis_rotate(axis, math.pi)
    angle = math.acos(max(-1.0, min(1.0, s.dot(d))))
    return Matrix44.axis_rotate(cross.normalize(), angle)


def make_box(origin, dx, dy, dz) -> MeshTransformer:
    """Axis-aligned box with its min corner at ``origin``."""
    x, y, z = origin
    v = [
        (x, y, z), (x + dx, y, z), (x + dx, y + dy, z), (x, y + dy, z),
        (x, y, z + dz), (x + dx, y, z + dz), (x + dx, y + dy, z + dz), (x, y + dy, z + dz),
    ]
    mb = MeshBuilder()
    mb.add_mesh(vertices=v, faces=[
        (0, 1, 2, 3),  # bottom
        (4, 5, 6, 7),  # top
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ])
    return MeshTransformer.from_builder(mb)


def make_cylinder(base, axis, diameter, height, count=TESS) -> MeshTransformer:
    """Cylinder from ``base`` extending ``height`` along ``axis``."""
    r = diameter / 2.0
    n = max(8, int(count))
    bottom = []
    top = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        bottom.append((r * math.cos(a), r * math.sin(a), 0.0))
        top.append((r * math.cos(a), r * math.sin(a), height))
    verts = bottom + top
    faces = []
    for i in range(n):
        j = (i + 1) % n
        # side quad
        faces.append((i, j, n + j, n + i))
    # caps as n-gons
    faces.append(tuple(range(n - 1, -1, -1)))           # bottom (reversed)
    faces.append(tuple(range(n, 2 * n)))                # top
    mb = MeshBuilder()
    mb.add_mesh(vertices=verts, faces=faces)
    mt = MeshTransformer.from_builder(mb)
    mt.transform(_rotation_to((0, 0, 1), axis))
    mt.transform(Matrix44.translate(float(base[0]), float(base[1]), float(base[2])))
    return mt


# --------------------------------------------------------------------------- #
#  Component builders (mirror nx_journals/build_crossplane_i4.py layout)
# --------------------------------------------------------------------------- #
def add_mesh(msp, mesh: MeshTransformer, layer: str) -> None:
    mesh.render_mesh(msp, dxfattribs={"layer": layer})


def build_block(msp, p) -> None:
    half_w = p.block_width / 2.0
    skirt = 25.0
    height = p.deck_height + skirt
    add_mesh(msp, make_box((0.0, -half_w, -skirt), p.block_length, p.block_width, height),
             "BLOCK")


def build_crank(msp, p) -> None:
    web_dia = 2.0 * p.crank_radius + p.crank_pin_dia + 14.0
    nose, tail = 30.0, 40.0
    add_mesh(msp, make_cylinder((-nose, 0.0, 0.0), (1, 0, 0), p.main_journal_dia, nose), "CRANK")
    x = 0.0
    for i in range(p.n_cyl):
        cx = p.cylinder_x(i)
        y, z = p.crank_pin_offset(i)
        add_mesh(msp, make_cylinder((x, 0.0, 0.0), (1, 0, 0), p.main_journal_dia,
                                    (cx - p.crank_web_thickness) - x), "CRANK")
        x = cx - p.crank_web_thickness
        add_mesh(msp, make_cylinder((x, -0.5 * y, -0.5 * z), (1, 0, 0), web_dia,
                                    p.crank_web_thickness), "CRANK")
        x += p.crank_web_thickness
        add_mesh(msp, make_cylinder((x, y, z), (1, 0, 0), p.crank_pin_dia,
                                    2.0 * p.crank_web_thickness), "CRANK")
        x += 2.0 * p.crank_web_thickness
        add_mesh(msp, make_cylinder((x, -0.5 * y, -0.5 * z), (1, 0, 0), web_dia,
                                    p.crank_web_thickness), "CRANK")
        x += p.crank_web_thickness
    add_mesh(msp, make_cylinder((x, 0.0, 0.0), (1, 0, 0), p.main_journal_dia, tail), "CRANK")


def build_piston(msp, p, i) -> float:
    z_pin = p.piston_pin_height(i)
    x = p.cylinder_x(i)
    dia = p.bore - p.pin_clearance
    skirt_h = 30.0
    base_z = z_pin - skirt_h * 0.45
    add_mesh(msp, make_cylinder((x, 0.0, base_z), (0, 0, 1), dia, skirt_h), "PISTON")
    return z_pin


def build_conrod(msp, p, i, z_pin) -> None:
    x = p.cylinder_x(i)
    y_pin, z_crankpin = p.crank_pin_offset(i)
    big_end = (x, y_pin, z_crankpin)
    rod_vec = (0.0, -y_pin, z_pin - z_crankpin)
    length = math.sqrt(sum(c * c for c in rod_vec))
    add_mesh(msp, make_cylinder(big_end, rod_vec, p.crank_pin_dia * 0.55, length), "ROD")
    be_w = 2.0 * p.crank_web_thickness
    add_mesh(msp, make_cylinder((x - be_w / 2.0, y_pin, z_crankpin), (1, 0, 0),
                                p.crank_pin_dia + 12.0, be_w), "ROD")
    se_w = p.piston_pin_dia + 6.0
    add_mesh(msp, make_cylinder((x - se_w / 2.0, 0.0, z_pin), (1, 0, 0),
                                p.piston_pin_dia + 10.0, se_w), "ROD")


def build_head(msp, p) -> None:
    half_w = p.block_width / 2.0
    z0 = p.deck_height
    add_mesh(msp, make_box((0.0, -half_w, z0), p.block_length, p.block_width, p.head_height),
             "HEAD")


def build_cams(msp, p) -> None:
    z0 = p.deck_height
    cam_z = z0 + p.cam_height_above_deck
    for sign in (-1.0, 1.0):
        y = sign * p.cam_bore_pitch / 2.0
        add_mesh(msp, make_cylinder((-5.0, y, cam_z), (1, 0, 0), p.cam_journal_dia,
                                    p.block_length + 10.0), "CAM")
        for i in range(p.n_cyl):
            x = p.cylinder_x(i)
            for dx in (-12.0, 12.0):
                add_mesh(msp, make_cylinder((x + dx, y, cam_z + 2.0), (1, 0, 0),
                                            p.cam_journal_dia + 6.0, 7.0), "CAM")


# --------------------------------------------------------------------------- #
#  Orchestrator
# --------------------------------------------------------------------------- #
def main() -> str:
    p = get_params()
    doc = ezdxf.new("R2018")  # modern DXF; opens in AutoCAD 2018+ and viewers
    doc.units = ezdxf.units.MM
    for name, aci in LAYERS.items():
        doc.layers.add(name, color=aci)
    msp = doc.modelspace()

    build_block(msp, p)
    build_crank(msp, p)
    for i in range(p.n_cyl):
        z_pin = build_piston(msp, p, i)
        build_conrod(msp, p, i, z_pin)
    build_head(msp, p)
    build_cams(msp, p)

    out = os.path.join(_HERE, "crossplane_i4_500.dxf")
    doc.saveas(out)

    n_meshes = len(msp.query("MESH"))
    print("Wrote %s" % out)
    print("  meshes        : %d" % n_meshes)
    print("  layers        : %s" % ", ".join(LAYERS))
    print("  block length  : %.1f mm" % p.block_length)
    print("  deck height   : %.1f mm" % p.deck_height)
    print("  bore x stroke : %.1f x %.1f mm" % (p.bore, p.stroke))
    return out


if __name__ == "__main__":
    main()
