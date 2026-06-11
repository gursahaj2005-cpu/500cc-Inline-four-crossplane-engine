"""
parts_intake_exhaust.py  -  Intake stacks + 4-into-1 exhaust (CadQuery)
=======================================================================

The visual signature of a high-revving Japanese inline-four:

  * build_velocity_stack(p)  - throttle-body runner + bell-mouth (local +Z,
                               base at origin, hollow). One per cylinder; the
                               assembly tilts it to the intake downdraft angle
                               and seats it on the head intake face.
  * build_exhaust_header(p)  - full 4-into-1 header in WORLD coordinates: four
                               hollow primary pipes sweeping from the exhaust
                               face down and forward into a single collector +
                               megaphone.

Coordinate convention:
    X -> crank axis    Z -> bore axis ("up")    Y -> front/back
    Intake exits the +Y (rear) face, exhaust the -Y (front) face.
"""

from __future__ import annotations

import functools
import math

from cadquery import Solid, Workplane, Vector


def cyl(base, axis, diameter, height):
    return Solid.makeCylinder(diameter / 2.0, height, Vector(*base), Vector(*axis))


def cone(base, axis, d1, d2, height):
    return Solid.makeCone(d1 / 2.0, d2 / 2.0, height, Vector(*base), Vector(*axis))


def fuse_all(shapes):
    return functools.reduce(lambda a, b: a.fuse(b), shapes)


def W(shape):
    return Workplane(obj=shape)


# --------------------------------------------------------------------------- #
#  Intake velocity stack / throttle body (local frame, +Z, base at origin)
# --------------------------------------------------------------------------- #
def build_velocity_stack(p):
    rd = p.intake_runner_dia
    wall = 2.5
    run_len = p.intake_runner_len
    flare_len = 16.0
    flare_d = p.velocity_stack_flare

    # Throttle-body runner (hollow tube).
    runner = cyl((0, 0, 0), (0, 0, 1), rd + 2 * wall, run_len)
    runner = runner.cut(cyl((0, 0, -1.0), (0, 0, 1), rd, run_len + 2.0))

    # A throttle-body flange ring near the base.
    flange = cyl((0, 0, 4.0), (0, 0, 1), rd + 2 * wall + 12.0, 6.0)
    flange = flange.cut(cyl((0, 0, 3.0), (0, 0, 1), rd, 8.0))

    # Bell-mouth flare (outer cone) + bored inner so it reads as a trumpet.
    bell_outer = cone((0, 0, run_len), (0, 0, 1), rd + 2 * wall, flare_d, flare_len)
    bell_inner = cone((0, 0, run_len - 0.5), (0, 0, 1), rd, flare_d - 2 * wall, flare_len + 1.0)
    bell = bell_outer.cut(bell_inner)

    stack = fuse_all([runner, flange, bell])
    return W(stack)


# --------------------------------------------------------------------------- #
#  4-into-1 exhaust header (world coordinates)
# --------------------------------------------------------------------------- #
def _hollow_pipe(p_start, p_end, outer_d, wall):
    """Straight hollow pipe between two world points."""
    sx, sy, sz = p_start
    ex, ey, ez = p_end
    vec = (ex - sx, ey - sy, ez - sz)
    length = math.sqrt(sum(c * c for c in vec))
    outer = cyl(p_start, vec, outer_d, length)
    inner = cyl((sx, sy, sz), vec, outer_d - 2 * wall, length)
    # extend inner a touch beyond both ends so the bore is open
    return outer.cut(inner)


def build_exhaust_header(p):
    half_w = p.block_width / 2.0
    z0 = p.deck_height
    od = p.exh_primary_dia
    wall = p.exh_primary_wall

    # Common collector entry point in front of and below the engine.
    cx_mid = (p.cylinder_x(0) + p.cylinder_x(p.n_cyl - 1)) / 2.0
    collector_in = (cx_mid, -half_w - 95.0, z0 - 40.0)

    pipes = []
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        port = (x, -half_w + 2.0, z0 + 24.0)
        # bend: first a short stub straight out (-Y), then a run to the collector
        knee = (x, -half_w - 30.0, z0 + 8.0)
        pipes.append(_hollow_pipe(port, knee, od, wall))
        pipes.append(_hollow_pipe(knee, collector_in, od, wall))

    header = fuse_all(pipes)

    # Collector: merge into one larger pipe, then a megaphone tail.
    coll_dir = (0.0, -1.0, -0.25)
    coll_len = 70.0
    cmag = math.sqrt(coll_dir[1] ** 2 + coll_dir[2] ** 2)
    coll_axis = (0.0, coll_dir[1] / cmag, coll_dir[2] / cmag)
    collector = _hollow_pipe(
        collector_in,
        (collector_in[0],
         collector_in[1] + coll_axis[1] * coll_len,
         collector_in[2] + coll_axis[2] * coll_len),
        p.exh_collector_dia, wall)
    header = header.fuse(collector)

    # Megaphone (cone) at the very end.
    tail_base = (collector_in[0],
                 collector_in[1] + coll_axis[1] * coll_len,
                 collector_in[2] + coll_axis[2] * coll_len)
    mega = cone(tail_base, coll_axis, p.exh_collector_dia, p.exh_collector_dia + 26.0, 40.0)
    mega_in = cone((tail_base[0],
                    tail_base[1] + coll_axis[1] * -0.5,
                    tail_base[2] + coll_axis[2] * -0.5),
                   coll_axis, p.exh_collector_dia - 2 * wall,
                   p.exh_collector_dia + 26.0 - 2 * wall, 41.0)
    mega = mega.cut(mega_in)
    header = header.fuse(mega)

    return W(header)


# --------------------------------------------------------------------------- #
#  Self-test
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "specs"))
    from engine_parameters import get_params

    p = get_params()
    stack = build_velocity_stack(p)
    print("velocity_stack solids=%d vol=%.1f cc" %
          (len(stack.solids().vals()), stack.val().Volume() / 1000.0))
    header = build_exhaust_header(p)
    print("exhaust_header solids=%d vol=%.1f cc" %
          (len(header.solids().vals()), header.val().Volume() / 1000.0))
    print("INTAKE/EXHAUST OK")
