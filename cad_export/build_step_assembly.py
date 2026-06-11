"""
build_step_assembly.py  -  OEM-grade engine assembly + STEP export for FreeCAD
==============================================================================

Assembles every detailed component (cranktrain + block/head/valvetrain +
intake/exhaust) into a single named, COLOURED ``cadquery.Assembly`` and writes
a STEP file:

    cad_export/crossplane_i4_500_assembly.step

STEP carries the product structure (the part tree), names and colours, so when
you open it in FreeCAD you get a proper assembly tree of individually coloured
parts - exactly like a manufacturer's CAD model.

Run:
    pip install -r cad_export/requirements.txt
    python cad_export/build_step_assembly.py

Coordinate convention:
    X -> crank axis    Z -> bore axis ("up")    Y -> front/back
    crank centreline Z = 0, deck face Z = deck_height.
"""

from __future__ import annotations

import math
import os
import sys

import cadquery as cq
from cadquery import Vector

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
for _p in (_HERE, _ROOT, os.path.join(_ROOT, "specs")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from engine_parameters import get_params  # noqa: E402
import parts_cranktrain as ct             # noqa: E402
import parts_engine as pe                 # noqa: E402
import parts_intake_exhaust as ie         # noqa: E402


# --------------------------------------------------------------------------- #
#  Realistic material colours (r, g, b) 0..1
# --------------------------------------------------------------------------- #
C = {
    "crankcase": cq.Color(0.62, 0.63, 0.66),   # cast aluminium
    "sump":      cq.Color(0.40, 0.41, 0.44),   # dark alloy
    "head":      cq.Color(0.68, 0.69, 0.72),   # machined aluminium
    "cover":     cq.Color(0.18, 0.18, 0.20),   # black anodised cam cover
    "crank":     cq.Color(0.55, 0.56, 0.60),   # forged steel
    "piston":    cq.Color(0.82, 0.83, 0.85),   # forged alloy
    "rod":       cq.Color(0.50, 0.51, 0.55),   # steel
    "cam":       cq.Color(0.45, 0.46, 0.50),   # hardened steel
    "valve":     cq.Color(0.75, 0.76, 0.78),   # stainless
    "spring":    cq.Color(0.80, 0.70, 0.20),   # spring steel (gold tint)
    "plug":      cq.Color(0.85, 0.85, 0.88),   # plated body
    "intake":    cq.Color(0.10, 0.10, 0.11),   # black trumpets
    "exhaust":   cq.Color(0.74, 0.76, 0.78),   # stainless/titanium
    "pneumatic": cq.Color(0.30, 0.45, 0.70),   # blue air actuators
    "chain":     cq.Color(0.35, 0.35, 0.38),   # cam chain
}


def _rotate_about_x(wp, deg):
    """Rotate a Workplane about the global X axis through the origin."""
    return wp.rotate((0, 0, 0), (1, 0, 0), deg)


def build_engine_assembly(p, include_springs=True):
    asm = cq.Assembly(name="Crossplane_I4_500")

    # ---- static structure -------------------------------------------------
    asm.add(pe.build_block(p), name="crankcase_block", color=C["crankcase"])
    asm.add(pe.build_sump(p), name="oil_sump", color=C["sump"])
    asm.add(pe.build_head(p), name="cylinder_head", color=C["head"])
    asm.add(pe.build_valve_cover(p), name="cam_cover", color=C["cover"])

    # ---- crankshaft -------------------------------------------------------
    asm.add(ct.build_crankshaft(p), name="crankshaft", color=C["crank"])

    # ---- pistons + connecting rods ---------------------------------------
    piston_master = ct.build_piston(p)
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        z_pin = p.piston_pin_height(i)
        y_bp, z_bp = p.crank_pin_offset(i)
        asm.add(piston_master.translate(Vector(x, 0.0, z_pin)),
                name="piston_%d" % (i + 1), color=C["piston"])
        asm.add(ct.build_conrod(p, x, y_bp, z_bp, z_pin),
                name="conrod_%d" % (i + 1), color=C["rod"])

    # ---- camshafts (translate from build axis to head tunnels) -----------
    cam_z = p.cam_z()
    half_pitch = p.cam_bore_pitch / 2.0
    asm.add(pe.build_camshaft(p, intake=True).translate(Vector(0, half_pitch, cam_z)),
            name="camshaft_intake", color=C["cam"])
    asm.add(pe.build_camshaft(p, intake=False).translate(Vector(0, -half_pitch, cam_z)),
            name="camshaft_exhaust", color=C["cam"])

    # ---- valvetrain: valves + PNEUMATIC valve springs --------------------
    # Production valvetrain uses pneumatic valve springs (the dynamics analysis
    # in docs/production_engineering_report.md shows a steel coil spring is
    # surge-marginal at 18,000 rpm).  Coil springs can still be generated for
    # visualisation via include_springs=True.
    a = p.valve_half_angle
    valve_in = pe.build_valve(p, "intake")
    valve_ex = pe.build_valve(p, "exhaust")
    act_in = pe.build_pneumatic_actuator(p, "intake")
    act_ex = pe.build_pneumatic_actuator(p, "exhaust")
    spring_master = pe.build_valve_spring(p) if include_springs else None
    z_seat = p.deck_height + 6.0
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        # intake pair (rear, +Y), exhaust pair (front, -Y)
        for s in (-1, 1):
            tag = "L" if s < 0 else "R"
            xi = x + s * p.intake_valve_spacing / 2.0
            v = _rotate_about_x(valve_in, -a).translate(Vector(xi, 8.0, z_seat))
            asm.add(v, name="valve_intake_%d_%s" % (i + 1, tag), color=C["valve"])
            ai = _rotate_about_x(act_in, -a).translate(Vector(xi, 8.0, z_seat))
            asm.add(ai, name="pneumatic_intake_%d_%s" % (i + 1, tag), color=C["pneumatic"])

            xe = x + s * p.exhaust_valve_spacing / 2.0
            v = _rotate_about_x(valve_ex, a).translate(Vector(xe, -8.0, z_seat))
            asm.add(v, name="valve_exhaust_%d_%s" % (i + 1, tag), color=C["valve"])
            ae = _rotate_about_x(act_ex, a).translate(Vector(xe, -8.0, z_seat))
            asm.add(ae, name="pneumatic_exhaust_%d_%s" % (i + 1, tag), color=C["pneumatic"])

            if spring_master is not None:
                asm.add(spring_master.translate(Vector(xi, 8.0, z_seat + 18.0)),
                        name="spring_in_%d_%s" % (i + 1, tag), color=C["spring"])
                asm.add(spring_master.translate(Vector(xe, -8.0, z_seat + 18.0)),
                        name="spring_ex_%d_%s" % (i + 1, tag), color=C["spring"])

    # ---- spark plugs ------------------------------------------------------
    plug = pe.build_spark_plug(p)
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        asm.add(plug.translate(Vector(x, 0.0, p.deck_height + 12.0)),
                name="spark_plug_%d" % (i + 1), color=C["plug"])

    # ---- cam drive: crank sprocket + cam chain ---------------------------
    asm.add(pe.build_crank_sprocket(p).translate(Vector(-6.0, 0, 0)),
            name="crank_timing_sprocket", color=C["cam"])
    asm.add(pe.build_cam_chain(p), name="cam_chain", color=C["chain"])

    # ---- intake velocity stacks (on top of head, tilted back) ------------
    stack = ie.build_velocity_stack(p)
    z_top = p.deck_height + p.head_height
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        s = _rotate_about_x(stack, -p.intake_downdraft_angle).translate(
            Vector(x, 22.0, z_top))
        asm.add(s, name="velocity_stack_%d" % (i + 1), color=C["intake"])

    # ---- 4-into-1 exhaust header -----------------------------------------
    asm.add(ie.build_exhaust_header(p), name="exhaust_header_4into1",
            color=C["exhaust"])

    return asm


def main(include_springs=False):
    p = get_params()
    print("Assembling OEM-grade crossplane I4 (this can take a minute)...")
    asm = build_engine_assembly(p, include_springs=include_springs)

    n_parts = len(list(asm.traverse()))
    out = os.path.join(_HERE, "crossplane_i4_500_assembly.step")
    try:
        asm.export(out)          # CadQuery >= 2.4 preferred API
    except AttributeError:
        asm.save(out)            # fallback for older CadQuery

    print("\nWrote %s" % out)
    print("  assembly nodes : %d" % n_parts)
    print("  displacement   : %.0f cc" % p.total_displacement_cc())
    print("  block length   : %.1f mm" % p.block_length)
    print("  deck height    : %.1f mm" % p.deck_height)
    print("  file size      : %.1f KB" % (os.path.getsize(out) / 1024.0))
    return out


if __name__ == "__main__":
    main()
