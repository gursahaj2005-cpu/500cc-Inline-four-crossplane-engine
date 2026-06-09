"""
build_crossplane_i4.py  -  Master Siemens NX (NXOpen) build journal
===================================================================

Generates a parametric, engineering-representative 3D solid model of a
500 cc crossplane inline-four engine and lays the major components out in
their correct assembled positions:

    * Cylinder block with four bores (water-jacket envelope)
    * Crossplane crankshaft (crank pins phased at 90 deg) with webs/counterweights
    * Four pistons at their true crossplane heights (crank @ 0 deg)
    * Four connecting rods (oriented big-end -> small-end)
    * Cylinder head with DOHC cam tunnels
    * Two camshafts

HOW TO RUN
----------
1. Open Siemens NX. File > New > Model, choose a MILLIMETRE template.
2. Edit BASE_DIR below if NX cannot locate this folder automatically.
3. File > Execute > NX Open... and select this file
   (or Tools > Journal > Edit, paste, and Play).

The script builds everything in the current work part. Colors are applied so
the components are easy to tell apart in the graphics window.

DESIGN STATUS
-------------
This is a parametric MASTER / packaging model: solid, dimensionally correct
to the spec in ../specs/engine_parameters.py, and a sound starting point for
detailing (combustion chambers, oil galleries, fillets, ports, fasteners).
It is intentionally free of fragile edge-blend selections so it runs cleanly
across NX versions. Refine from here.
"""

from __future__ import annotations

import math
import os
import sys

# --------------------------------------------------------------------------- #
#  Make sibling modules importable when launched from the Journal player.
#  Edit BASE_DIR to the absolute path of the project's root if auto-detect
#  fails in your NX environment.
# --------------------------------------------------------------------------- #
BASE_DIR = None  # e.g. r"C:\\Users\\you\\crossplane-i4-500"

def _bootstrap_paths():
    candidates = []
    if BASE_DIR:
        candidates.append(BASE_DIR)
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        candidates.append(here)                      # nx_journals/
        candidates.append(os.path.dirname(here))     # project root
    except NameError:
        pass
    for c in candidates:
        if c and c not in sys.path:
            sys.path.insert(0, c)
        specs = os.path.join(c, "specs") if c else None
        if specs and specs not in sys.path:
            sys.path.insert(0, specs)

_bootstrap_paths()

import NXOpen  # noqa: E402

import nx_common as nx  # noqa: E402
from engine_parameters import get_params  # noqa: E402


# --------------------------------------------------------------------------- #
#  NX color indices (default NX palette) for clear visual separation
# --------------------------------------------------------------------------- #
COLOR_BLOCK = 32     # grey
COLOR_HEAD = 36      # light grey
COLOR_CRANK = 186    # red
COLOR_PISTON = 6     # yellow
COLOR_ROD = 211      # blue
COLOR_CAM = 79       # green


# =========================================================================== #
#  Component builders
# =========================================================================== #
def build_cylinder_block(p):
    """Engine block: outer envelope from deck down past the crank axis, with
    four through bores. Origin of block centred on the crank axis in Y/Z."""
    nx.listing("  - cylinder block")
    half_w = p.block_width / 2.0
    skirt = 25.0                       # how far the block extends below crank CL
    height = p.deck_height + skirt     # crank axis sits at Z = 0
    origin = (0.0, -half_w, -skirt)
    block_feat = nx.create_block(origin, p.block_length, p.block_width, height)
    block_body = nx.body_of(block_feat)

    # Subtract the four cylinder bores (open at the deck, blind near the crank).
    bore_bottom_z = p.crank_radius + 6.0     # leave a little material near crank
    bore_height = (p.deck_height - bore_bottom_z) + 1.0
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        nx.create_cylinder(
            base=(x, 0.0, bore_bottom_z),
            axis=(0.0, 0.0, 1.0),
            diameter=p.bore,
            height=bore_height,
            boolean="subtract",
            target=block_body,
        )
    nx.set_color(block_body, COLOR_BLOCK)
    return block_body


def build_crankshaft(p):
    """Crossplane crank: main journals on the X axis, crank pins offset by the
    throw radius at 90 deg phasing, joined by web/counterweight discs."""
    nx.listing("  - crossplane crankshaft")
    web_dia = 2.0 * p.crank_radius + p.crank_pin_dia + 14.0
    nose = 30.0   # front stub
    tail = 40.0   # flywheel-side stub

    # Main shaft stub at the front (-X) end establishes the base body.
    base_feat = nx.create_cylinder(
        base=(-nose, 0.0, 0.0), axis=(1.0, 0.0, 0.0),
        diameter=p.main_journal_dia, height=nose)
    crank_body = nx.body_of(base_feat)

    def add(feature):
        nx.unite_bodies(crank_body, [nx.body_of(feature)])

    # Walk along the crank axis: [web][pin][web] per cylinder, with a main
    # journal between cylinders.
    x = 0.0
    main_len = 14.0
    for i in range(p.n_cyl):
        cx = p.cylinder_x(i)
        y, z = p.crank_pin_offset(i)
        # main journal leading up to this throw
        add(nx.create_cylinder(base=(x, 0.0, 0.0), axis=(1.0, 0.0, 0.0),
                               diameter=p.main_journal_dia, height=(cx - p.crank_web_thickness) - x))
        x = cx - p.crank_web_thickness
        # front web / counterweight (offset opposite the pin = counterweight)
        add(nx.create_cylinder(base=(x, -0.5 * y, -0.5 * z), axis=(1.0, 0.0, 0.0),
                               diameter=web_dia, height=p.crank_web_thickness))
        x += p.crank_web_thickness
        # crank pin (offset by throw)
        add(nx.create_cylinder(base=(x, y, z), axis=(1.0, 0.0, 0.0),
                               diameter=p.crank_pin_dia, height=2.0 * p.crank_web_thickness))
        x += 2.0 * p.crank_web_thickness
        # rear web / counterweight
        add(nx.create_cylinder(base=(x, -0.5 * y, -0.5 * z), axis=(1.0, 0.0, 0.0),
                               diameter=web_dia, height=p.crank_web_thickness))
        x += p.crank_web_thickness

    # Tail (flywheel) journal
    add(nx.create_cylinder(base=(x, 0.0, 0.0), axis=(1.0, 0.0, 0.0),
                           diameter=p.main_journal_dia, height=tail))
    nx.set_color(crank_body, COLOR_CRANK)
    return crank_body


def build_piston(p, index):
    """A piston modelled as a hollow-ish slug: skirt cylinder + crown, placed
    at its true crossplane height for crank angle 0 deg."""
    z_pin = p.piston_pin_height(index)
    x = p.cylinder_x(index)
    dia = p.bore - p.pin_clearance
    skirt_h = 30.0
    base_z = z_pin - skirt_h * 0.45            # pin roughly 45% up the skirt
    piston_feat = nx.create_cylinder(
        base=(x, 0.0, base_z), axis=(0.0, 0.0, 1.0),
        diameter=dia, height=skirt_h)
    body = nx.body_of(piston_feat)
    # pin bore through the skirt (X direction)
    nx.create_cylinder(
        base=(x - dia, 0.0, z_pin), axis=(1.0, 0.0, 0.0),
        diameter=p.piston_pin_dia, height=2.0 * dia,
        boolean="subtract", target=body)
    nx.set_color(body, COLOR_PISTON)
    return body, z_pin


def build_conrod(p, index, z_pin):
    """Connecting rod: big-end ring on the crank pin, small-end ring on the
    piston pin, joined by a cylindrical shank oriented along the rod line."""
    x = p.cylinder_x(index)
    y_pin, z_crankpin = p.crank_pin_offset(index)

    big_end = (x, y_pin, z_crankpin)
    small_end = (x, 0.0, z_pin)
    rod_vec = (small_end[0] - big_end[0],
               small_end[1] - big_end[1],
               small_end[2] - big_end[2])
    length = math.sqrt(sum(c * c for c in rod_vec))

    # Shank
    shank_feat = nx.create_cylinder(
        base=big_end, axis=rod_vec,
        diameter=p.crank_pin_dia * 0.55, height=length)
    body = nx.body_of(shank_feat)

    # Big-end ring (coaxial with crank, i.e. along X)
    be_w = 2.0 * p.crank_web_thickness
    nx.unite_bodies(body, [nx.body_of(nx.create_cylinder(
        base=(x - be_w / 2.0, y_pin, z_crankpin), axis=(1.0, 0.0, 0.0),
        diameter=p.crank_pin_dia + 12.0, height=be_w))])
    # bore through big end
    nx.create_cylinder(base=(x - be_w, y_pin, z_crankpin), axis=(1.0, 0.0, 0.0),
                       diameter=p.crank_pin_dia, height=2.0 * be_w,
                       boolean="subtract", target=body)

    # Small-end ring (around the piston pin, along X)
    se_w = p.piston_pin_dia + 6.0
    nx.unite_bodies(body, [nx.body_of(nx.create_cylinder(
        base=(x - se_w / 2.0, 0.0, z_pin), axis=(1.0, 0.0, 0.0),
        diameter=p.piston_pin_dia + 10.0, height=se_w))])
    nx.create_cylinder(base=(x - se_w, 0.0, z_pin), axis=(1.0, 0.0, 0.0),
                       diameter=p.piston_pin_dia, height=2.0 * se_w,
                       boolean="subtract", target=body)

    nx.set_color(body, COLOR_ROD)
    return body


def build_cylinder_head(p):
    """Cylinder head sitting on the deck, with two DOHC cam tunnels bored
    through along the crank axis."""
    nx.listing("  - cylinder head")
    half_w = p.block_width / 2.0
    z0 = p.deck_height
    head_feat = nx.create_block((0.0, -half_w, z0),
                                p.block_length, p.block_width, p.head_height)
    body = nx.body_of(head_feat)

    cam_z = z0 + p.cam_height_above_deck
    for sign in (-1.0, 1.0):
        y = sign * p.cam_bore_pitch / 2.0
        nx.create_cylinder(base=(-5.0, y, cam_z), axis=(1.0, 0.0, 0.0),
                           diameter=p.cam_journal_dia + 4.0,
                           height=p.block_length + 10.0,
                           boolean="subtract", target=body)
    # combustion-chamber reliefs on the underside (one per cylinder)
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        nx.create_cylinder(base=(x, 0.0, z0 - 0.5), axis=(0.0, 0.0, 1.0),
                           diameter=p.bore * 0.92, height=8.0,
                           boolean="subtract", target=body)
    nx.set_color(body, COLOR_HEAD)
    return body


def build_camshafts(p):
    """Two camshafts (intake + exhaust) running along the crank axis, each with
    representative lobes over every cylinder."""
    nx.listing("  - camshafts (DOHC)")
    z0 = p.deck_height
    cam_z = z0 + p.cam_height_above_deck
    bodies = []
    for sign in (-1.0, 1.0):
        y = sign * p.cam_bore_pitch / 2.0
        shaft_feat = nx.create_cylinder(
            base=(-5.0, y, cam_z), axis=(1.0, 0.0, 0.0),
            diameter=p.cam_journal_dia, height=p.block_length + 10.0)
        body = nx.body_of(shaft_feat)
        # lobes: slightly larger eccentric discs over each cylinder pair
        for i in range(p.n_cyl):
            x = p.cylinder_x(i)
            for dx in (-12.0, 12.0):
                nx.unite_bodies(body, [nx.body_of(nx.create_cylinder(
                    base=(x + dx, y, cam_z + 2.0), axis=(1.0, 0.0, 0.0),
                    diameter=p.cam_journal_dia + 6.0, height=7.0))])
        nx.set_color(body, COLOR_CAM)
        bodies.append(body)
    return bodies


# =========================================================================== #
#  Orchestrator
# =========================================================================== #
def main():
    p = get_params()
    mark = nx.set_undo_mark("Build crossplane I4 500cc")

    nx.listing("=" * 60)
    nx.listing(" Building crossplane inline-four 500 cc")
    nx.listing("   bore x stroke : %.1f x %.1f mm" % (p.bore, p.stroke))
    nx.listing("   deck height   : %.1f mm" % p.deck_height)
    nx.listing("   block length  : %.1f mm" % p.block_length)
    nx.listing("   crank pins    : %s deg (crossplane)" %
               ", ".join("%.0f" % a for a in p.crank_pin_angles_deg))
    nx.listing("=" * 60)

    build_cylinder_block(p)
    build_crankshaft(p)
    nx.listing("  - pistons + connecting rods")
    for i in range(p.n_cyl):
        _, z_pin = build_piston(p, i)
        build_conrod(p, i, z_pin)
    build_cylinder_head(p)
    build_camshafts(p)

    work = nx.work_part()
    try:
        work.ModelingViews.WorkView.Fit()
    except Exception:
        pass

    nx.listing("Done. Crossplane I4 model built in the current work part.")
    nx.session().SetUndoMarkName(mark, "Crossplane I4 500cc")


if __name__ == "__main__":
    main()
