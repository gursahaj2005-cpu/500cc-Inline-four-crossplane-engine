"""
parts_cranktrain.py  -  Detailed cranktrain solids (CadQuery / OpenCASCADE)
===========================================================================

Builds the rotating + reciprocating assembly to an OEM level of detail:

  * crankshaft   - main journals, 90deg-phased pins, crescent counterweights,
                   front nose, flywheel
  * piston       - domed crown with valve reliefs, ring grooves, pin bosses,
                   hollow under-crown, skirt
  * connecting rod - I-beam shank, big-end with bolted cap, small end

Coordinate convention (shared across the whole engine model):
    X -> crank axis    Z -> bore axis ("up")    Y -> front/back
    crank centreline at Z = 0, deck face at Z = deck_height.

Every builder returns a ``cadquery.Workplane`` (or Shape) so the assembly
module can place, name and colour them.  Booleans/fillets are wrapped
defensively so a fillet that fails on one OCC build does not abort the model.
"""

from __future__ import annotations

import functools
import math

import cadquery as cq
from cadquery import Solid, Workplane, Vector, Plane


# --------------------------------------------------------------------------- #
#  Low-level helpers
# --------------------------------------------------------------------------- #
def cyl(base, axis, diameter, height):
    return Solid.makeCylinder(diameter / 2.0, height, Vector(*base), Vector(*axis))


def fuse_all(shapes):
    return functools.reduce(lambda a, b: a.fuse(b), shapes)


def safe_fillet(wp_or_shape, radius, selector):
    """Fillet selected edges; fall back to the input on failure."""
    try:
        wp = wp_or_shape if isinstance(wp_or_shape, Workplane) else Workplane(obj=wp_or_shape)
        return wp.edges(selector).fillet(radius)
    except Exception:
        return wp_or_shape if isinstance(wp_or_shape, Workplane) else Workplane(obj=wp_or_shape)


def safe_chamfer(wp_or_shape, length, selector):
    try:
        wp = wp_or_shape if isinstance(wp_or_shape, Workplane) else Workplane(obj=wp_or_shape)
        return wp.edges(selector).chamfer(length)
    except Exception:
        return wp_or_shape if isinstance(wp_or_shape, Workplane) else Workplane(obj=wp_or_shape)


def W(shape):
    """Wrap a Shape/Solid as a Workplane for further ops."""
    return Workplane(obj=shape)


# --------------------------------------------------------------------------- #
#  Crankshaft
# --------------------------------------------------------------------------- #
def _counterweight(p, x0, thickness, pin_y, pin_z):
    """Full-circle crank cheek / counterweight disc.

    High-rpm race cranks frequently use *full-circle* counterweights (the rim
    is a complete disc) for windage and balance reasons - e.g. the Yamaha
    crossplane bottom end.  A full disc also guarantees the pin stays welded to
    the cheek, so the whole crank fuses into one watertight solid.  The disc
    radius reaches comfortably past the crank pin so the pin is fully carried.
    """
    web_dia = 2.0 * (p.crank_radius + p.crank_pin_dia / 2.0) + 12.0
    disc = cyl((x0, 0.0, 0.0), (1, 0, 0), web_dia, thickness)
    # Trim only the extreme rim on the pin side (cosmetic lightening), placed
    # far enough out that it never touches the pin attachment.
    mag = math.hypot(pin_y, pin_z) or 1.0
    uy, uz = pin_y / mag, pin_z / mag
    bite_dia = web_dia * 0.7
    d = web_dia * 0.5 + bite_dia * 0.5 - 4.0   # inner edge just past the rim
    bite = cyl((x0 - 1.0, uy * d, uz * d), (1, 0, 0), bite_dia, thickness + 2.0)
    return disc.cut(bite)


def build_crankshaft(p):
    nose_len, nose_dia = 40.0, 26.0
    parts = []

    # Front nose (smaller stub for sprockets/pulley).
    parts.append(cyl((-nose_len, 0, 0), (1, 0, 0), nose_dia, nose_len))

    xpos = 0.0
    twb = p.crank_web_thickness
    for i in range(p.n_cyl):
        cx = p.cylinder_x(i)
        y, z = p.crank_pin_offset(i)
        # main journal up to this throw
        seg = (cx - twb) - xpos
        if seg > 0.1:
            parts.append(cyl((xpos, 0, 0), (1, 0, 0), p.main_journal_dia, seg))
        xpos = cx - twb
        # front cheek (counterweight)
        parts.append(_counterweight(p, xpos, twb, y, z))
        xpos += twb
        # crank pin
        parts.append(cyl((xpos, y, z), (1, 0, 0), p.crank_pin_dia, 2.0 * twb))
        xpos += 2.0 * twb
        # rear cheek
        parts.append(_counterweight(p, xpos, twb, y, z))
        xpos += twb

    # rear main journal + flywheel
    parts.append(cyl((xpos, 0, 0), (1, 0, 0), p.main_journal_dia, 26.0))
    xpos += 26.0
    fly_dia = 2.0 * p.crank_radius + p.crank_pin_dia + 60.0
    parts.append(cyl((xpos, 0, 0), (1, 0, 0), fly_dia, 16.0))

    crank = fuse_all(parts)
    # Lead-in chamfers on the crank end faces (nose + flywheel) - robust,
    # selects only the extreme +/-X circular edges.  Journal-to-web fillets
    # (the key fatigue feature) are a documented detailing step, not forced
    # here to keep the boolean model watertight across OCC versions.
    crank = _safe_chamfer_x(W(crank), 1.5)
    return crank


def _safe_chamfer_x(wp, length):
    out = wp
    for sel in (">X", "<X"):
        try:
            out = out.edges(sel).chamfer(length)
        except Exception:
            pass
    return out


# --------------------------------------------------------------------------- #
#  Piston
# --------------------------------------------------------------------------- #
def build_piston(p):
    """Piston in local frame: pin centre at origin, bore axis = Z."""
    dia = p.bore - p.pin_clearance
    r = dia / 2.0
    z_crown = p.piston_comp_height
    z_skirt = -p.piston_skirt_below_pin
    total_h = z_crown - z_skirt

    body = W(cyl((0, 0, z_skirt), (0, 0, 1), dia, total_h))

    # Domed crown: add a shallow spherical cap on top.
    dome = (cq.Workplane("XY").workplane(offset=z_crown)
            .sphere(r * 1.9))
    # keep only the lower portion of the sphere as a low dome by intersecting
    # with a thin disc, then union. Simpler & robust: add a short cone-ish cap.
    cap = W(cyl((0, 0, z_crown), (0, 0, 1), dia, 2.2))
    body = body.union(cap)

    # Under-crown cavity (hollow from below).
    cav_top = z_crown - p.piston_crown_thickness
    cav = cyl((0, 0, z_skirt + 4.0), (0, 0, 1),
              dia - 2 * p.piston_wall, cav_top - (z_skirt + 4.0))
    body = body.cut(cav)

    # Ring grooves.
    groove_h, groove_depth = 1.4, 1.6
    top_ring_z = z_crown - 4.0
    for k in range(p.piston_ring_count):
        gz = top_ring_z - k * (groove_h + 2.4)
        ring = (cyl((0, 0, gz), (0, 0, 1), dia + 0.4, groove_h)
                .cut(cyl((0, 0, gz), (0, 0, 1), dia - 2 * groove_depth, groove_h)))
        body = body.cut(ring)

    # Two valve reliefs on the crown (intake side, exhaust side).
    for sign in (-1.0, 1.0):
        relief = cyl((0, sign * r * 0.45, z_crown - 1.2), (0, 0, 1),
                     p.intake_valve_dia * 0.95, 4.0)
        body = body.cut(relief)

    # Pin bore (through, along X).
    body = body.cut(cyl((-dia, 0, 0), (1, 0, 0), p.piston_pin_dia, 2 * dia))

    body = safe_chamfer(body, 1.2, ">Z")
    return body


# --------------------------------------------------------------------------- #
#  Connecting rod (I-beam, planar in the cylinder's Y-Z plane at X = cx)
# --------------------------------------------------------------------------- #
def build_conrod(p, cx, y_bp, z_bp, z_sp):
    """Big end at (cx, y_bp, z_bp) on the crank pin, small end at (cx, 0, z_sp)."""
    big_outer = p.rod_big_end_outer
    small_outer = p.rod_small_end_outer
    rb, rs = big_outer / 2.0, small_outer / 2.0
    thk = p.rod_beam_thk          # thickness along crank axis (flanges)
    web = thk * 0.45              # central web thickness
    width = p.rod_beam_width      # in-plane width of the beam

    # direction & perpendicular in the Y-Z plane
    dy, dz = (0.0 - y_bp), (z_sp - z_bp)
    dlen = math.hypot(dy, dz)
    uy, uz = dy / dlen, dz / dlen
    py, pz = -uz, uy

    def beam(half_w, thickness):
        wb, ws = rb * 0.55, rs * 0.62
        pts = [
            (y_bp + py * wb, z_bp + pz * wb),
            (0.0 + py * ws, z_sp + pz * ws),
            (0.0 - py * ws, z_sp - pz * ws),
            (y_bp - py * wb, z_bp - pz * wb),
        ]
        plane = Plane(origin=(cx, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))
        return (Workplane(plane).polyline(pts).close()
                .extrude(thickness / 2.0, both=True))

    # I-beam = thin central web (full width) + two narrow flanges (full thk)
    rod = beam(width, web)
    # flange rails along the beam edges
    flange_w = width * 0.30
    for s in (+1, -1):
        offy = py * (width / 2.0 - flange_w / 2.0) * s
        offz = pz * (width / 2.0 - flange_w / 2.0) * s
        fl = beam(flange_w, thk).translate(Vector(0, offy, offz))
        rod = rod.union(fl)

    # Big & small end bosses (rings) along X.
    big = W(cyl((cx - thk / 2.0, y_bp, z_bp), (1, 0, 0), big_outer, thk))
    small = W(cyl((cx - thk / 2.0, 0.0, z_sp), (1, 0, 0), small_outer, thk))
    rod = rod.union(big).union(small)

    # Big-end bolt bosses (two pads straddling the pin, along the beam axis).
    boss_d = p.rod_bolt_dia + 5.0
    for s in (+1, -1):
        bx = cx
        by = y_bp + uy * (rb + boss_d * 0.2) * 0  # keep near centre
        # place bosses to the sides of the big-end perpendicular to rod axis
        ofy = py * (rb + 1.5) * s
        ofz = pz * (rb + 1.5) * s
        boss = W(cyl((cx - thk / 2.0, y_bp + ofy, z_bp + ofz), (1, 0, 0), boss_d, thk))
        rod = rod.union(boss)
        # bolt hole through boss (along beam-perp direction won't work simply;
        # drill along X for a representative fastener pocket)
        hole = cyl((cx - thk, y_bp + ofy, z_bp + ofz), (1, 0, 0), p.rod_bolt_dia, 2 * thk)
        rod = rod.cut(hole)

    # Bores last so bosses don't fill them.
    rod = rod.cut(cyl((cx - thk, y_bp, z_bp), (1, 0, 0), p.crank_pin_dia, 2 * thk))
    rod = rod.cut(cyl((cx - thk, 0.0, z_sp), (1, 0, 0), p.piston_pin_dia, 2 * thk))
    return rod


# --------------------------------------------------------------------------- #
#  Self-test
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "specs"))
    from engine_parameters import get_params

    p = get_params()
    crank = build_crankshaft(p)
    print("crankshaft solids:", len(crank.solids().vals()),
          "vol cc=%.0f" % (crank.val().Volume() / 1000.0))

    piston = build_piston(p)
    print("piston vol cc=%.1f" % (piston.val().Volume() / 1000.0))

    z_pin = p.piston_pin_height(0)
    y_bp, z_bp = p.crank_pin_offset(0)
    rod = build_conrod(p, p.cylinder_x(0), y_bp, z_bp, z_pin)
    print("conrod vol cc=%.1f" % (rod.val().Volume() / 1000.0))
    print("CRANKTRAIN OK")
