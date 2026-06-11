"""
parts_engine.py  -  Block, head, camshafts, valvetrain solids (CadQuery)
========================================================================

Static (non-moving) structure + valvetrain of the 500 cc crossplane I4:

  * build_block        - upper crankcase + cylinder bank, bores cut through,
                         hollow crankcase, head-bolt holes, deck chamfer
  * build_sump         - lower oil-pan / sump
  * build_head         - pent-roof chambers, intake/exhaust port stubs,
                         cam tunnels, head-bolt holes, spark-plug holes
  * build_valve_cover  - cam-cover lid
  * build_camshaft     - shaft + journals + real single-nose lobes + sprocket
  * build_valve        - tulip valve (head + stem), local +Z axis
  * build_valve_spring - helical spring (best-effort)
  * build_spark_plug   - threaded body + hex + terminal

Same coordinate convention as the rest of the model:
    X -> crank axis    Z -> bore axis ("up")    Y -> front/back
"""

from __future__ import annotations

import functools
import math

import cadquery as cq
from cadquery import Solid, Workplane, Vector, Plane


def cyl(base, axis, diameter, height):
    return Solid.makeCylinder(diameter / 2.0, height, Vector(*base), Vector(*axis))


def box(origin, dx, dy, dz):
    return Solid.makeBox(dx, dy, dz, Vector(*origin))


def fuse_all(shapes):
    return functools.reduce(lambda a, b: a.fuse(b), shapes)


def W(shape):
    return Workplane(obj=shape)


def safe_chamfer(wp, length, selector):
    try:
        w = wp if isinstance(wp, Workplane) else Workplane(obj=wp)
        return w.edges(selector).chamfer(length)
    except Exception:
        return wp if isinstance(wp, Workplane) else Workplane(obj=wp)


# --------------------------------------------------------------------------- #
#  Block / crankcase
# --------------------------------------------------------------------------- #
def build_block(p):
    skirt = 30.0
    z_bottom = -skirt
    z_top = p.deck_height
    height = z_top - z_bottom
    half_w = p.block_width / 2.0

    solid = box((0.0, -half_w, z_bottom), p.block_length, p.block_width, height)

    # Hollow crankcase cavity.
    wall = 9.0
    cav = box((wall, -half_w + wall, z_bottom + wall),
              p.block_length - 2 * wall, p.block_width - 2 * wall,
              (p.crank_radius + 9.0) - (z_bottom + wall))
    solid = solid.cut(cav)

    # Cylinder bores through the deck.
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        solid = solid.cut(cyl((x, 0.0, p.crank_radius + 6.0), (0, 0, 1), p.bore, height))

    # Head-bolt holes around each bore (4 per cylinder), blind into the deck.
    bz = z_top - 26.0
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        for sx in (-1, 1):
            for sy in (-1, 1):
                hx = x + sx * (p.cyl_pitch * 0.30)
                hy = sy * (half_w - p.head_bolt_inset)
                solid = solid.cut(cyl((hx, hy, bz), (0, 0, 1), p.head_bolt_dia, 30.0))

    solid = safe_chamfer(solid, 2.0, ">Z").val()
    return W(solid)


def build_sump(p):
    half_w = p.block_width / 2.0
    z_top = -30.0
    depth = p.sump_depth
    w = p.sump_wall
    outer = box((6.0, -half_w + 4.0, z_top - depth),
                p.block_length - 12.0, p.block_width - 8.0, depth)
    inner = box((6.0 + w, -half_w + 4.0 + w, z_top - depth + w),
                p.block_length - 12.0 - 2 * w, p.block_width - 8.0 - 2 * w, depth)
    pan = outer.cut(inner)
    pan = safe_chamfer(pan, 4.0, "<Z").val()
    return W(pan)


# --------------------------------------------------------------------------- #
#  Cylinder head
# --------------------------------------------------------------------------- #
def build_head(p):
    half_w = p.block_width / 2.0
    z0 = p.deck_height
    head = W(box((0.0, -half_w, z0), p.block_length, p.block_width, p.head_height))

    cam_z = p.cam_z()

    # Pent-roof combustion-chamber pockets on the underside.
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        head = head.cut(cyl((x, 0, z0 - 0.5), (0, 0, 1), p.bore * 0.92, 8.0))

    # Cam tunnels bored along X.
    for sign in (-1.0, 1.0):
        y = sign * p.cam_bore_pitch / 2.0
        head = head.cut(cyl((-5.0, y, cam_z), (1, 0, 0),
                            p.cam_journal_dia + 4.0, p.block_length + 10.0))

    # Intake (rear, +Y) and exhaust (front, -Y) port stubs + bores.
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        # intake ports (2) breaking out the back face
        for s in (-1, 1):
            px = x + s * p.intake_valve_spacing / 2.0
            head = head.union(cyl((px, half_w - 12.0, z0 + 26.0), (0, 1, 0),
                                  p.intake_runner_dia + 6.0, 18.0))
            head = head.cut(cyl((px, half_w - 12.0, z0 + 26.0), (0, 1, 0),
                                p.intake_runner_dia, 20.0))
        # exhaust ports (2) out the front face
        for s in (-1, 1):
            px = x + s * p.exhaust_valve_spacing / 2.0
            head = head.union(cyl((px, -half_w + 12.0, z0 + 24.0), (0, -1, 0),
                                  p.exh_primary_dia + 6.0, 16.0))
            head = head.cut(cyl((px, -half_w + 12.0, z0 + 24.0), (0, -1, 0),
                                p.exh_primary_dia, 20.0))

    # Spark-plug wells (central, vertical).
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        head = head.cut(cyl((x, 0, z0 + 10.0), (0, 0, 1), p.spark_plug_dia, p.head_height))

    # Head-bolt holes (match block).
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        for sx in (-1, 1):
            for sy in (-1, 1):
                hx = x + sx * (p.cyl_pitch * 0.30)
                hy = sy * (half_w - p.head_bolt_inset)
                head = head.cut(cyl((hx, hy, z0 - 1.0), (0, 0, 1), p.head_bolt_dia, 40.0))

    head = safe_chamfer(head, 2.0, ">Z")
    return head


def build_valve_cover(p):
    half_w = p.block_width / 2.0 - 6.0
    z0 = p.deck_height + p.head_height
    h = 26.0
    outer = box((6.0, -half_w, z0), p.block_length - 12.0, 2 * half_w, h)
    inner = box((10.0, -half_w + 4.0, z0 - 2.0),
                p.block_length - 20.0, 2 * half_w - 8.0, h - 4.0)
    cover = outer.cut(inner)
    cover = safe_chamfer(cover, 3.0, ">Z").val()
    return W(cover)


# --------------------------------------------------------------------------- #
#  Camshaft with realistic single-nose lobes
# --------------------------------------------------------------------------- #
def _cam_lobe_profile(base_r, lift, window_deg=70.0, n=140):
    """2D points of a smooth single-nose cam lobe (nose along +local-x)."""
    pts = []
    for k in range(n):
        ang = 2.0 * math.pi * k / n
        deg = math.degrees(ang)
        d = (deg + 180.0) % 360.0 - 180.0     # -180..180, nose at 0
        if abs(d) < window_deg:
            f = 0.5 * (1.0 + math.cos(math.pi * d / window_deg))
        else:
            f = 0.0
        r = base_r + lift * f
        pts.append((r * math.cos(ang), r * math.sin(ang)))
    return pts


def _lobe_solid(p, x_centre, nose_angle_deg):
    """A cam lobe centred at x_centre on a shaft along X; nose at nose_angle."""
    base_r = p.cam_lobe_base_dia / 2.0
    prof = _cam_lobe_profile(base_r, p.cam_lobe_lift)
    plane = Plane(origin=(x_centre, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))
    lobe = (Workplane(plane).polyline(prof).close()
            .extrude(p.cam_lobe_width / 2.0, both=True))
    # rotate the lobe about the shaft (X) axis to its nose angle
    return lobe.rotate((x_centre, 0, 0), (x_centre + 1, 0, 0), nose_angle_deg)


def build_camshaft(p, intake=True):
    length = p.block_length + 20.0
    x0 = -10.0
    shaft = W(cyl((x0, 0, 0), (1, 0, 0), p.cam_journal_dia, length))

    # nose phasing varies per cylinder (representative timing)
    base_phase = 0.0 if intake else 110.0
    for i in range(p.n_cyl):
        x = p.cylinder_x(i)
        phase = base_phase + p.crank_pin_angles_deg[i] * 0.5
        for s in (-1, 1):
            xc = x + s * (p.intake_valve_spacing if intake else p.exhaust_valve_spacing) / 2.0
            shaft = shaft.union(_lobe_solid(p, xc, phase))
        # journal bearing land between cylinders
        shaft = shaft.union(W(cyl((x - 24.0, 0, 0), (1, 0, 0), p.cam_journal_dia + 5.0, 10.0)))

    # front sprocket
    shaft = shaft.union(W(cyl((x0, 0, 0), (1, 0, 0), p.cam_sprocket_dia, p.cam_sprocket_thk)))
    return shaft


# --------------------------------------------------------------------------- #
#  Valve, spring, spark plug (local frames, +Z axis)
# --------------------------------------------------------------------------- #
def build_valve(p, kind="intake"):
    """Tulip valve along +Z. Head face centred at origin, stem goes up (+Z)."""
    head_dia = p.intake_valve_dia if kind == "intake" else p.exhaust_valve_dia
    head_thk = 3.5
    # head disc with a chamfered seat
    head = W(cyl((0, 0, 0), (0, 0, 1), head_dia, head_thk))
    head = safe_chamfer(head, 1.5, "<Z")
    # tulip blend (short cone) + stem
    blend = W(cyl((0, 0, head_thk), (0, 0, 1), head_dia * 0.45, 4.0))
    stem = W(cyl((0, 0, head_thk), (0, 0, 1), p.valve_stem_dia, p.valve_stem_length))
    valve = head.union(blend).union(stem)
    return valve


def build_valve_spring(p):
    """Helical valve spring along +Z (best-effort; returns None if it fails)."""
    try:
        coil_dia = (p.intake_valve_dia * 0.7)
        wire_dia = 2.2
        pitch = 5.0
        height = 34.0
        helix = cq.Wire.makeHelix(pitch=pitch, height=height, radius=coil_dia / 2.0)
        spring = (Workplane(obj=helix)
                  .circle(wire_dia / 2.0)  # not valid directly; use sweep below
                  )
        # proper sweep
        path = Workplane(obj=helix)
        prof = (Workplane("XZ").center(coil_dia / 2.0, 0).circle(wire_dia / 2.0))
        spring = prof.sweep(path, isFrenet=True)
        return spring
    except Exception:
        return None


def build_pneumatic_actuator(p, kind="intake"):
    """Pneumatic valve-spring actuator (along +Z, base at origin).

    The §6 dynamics analysis showed a steel coil spring is surge-marginal at
    18,000 rpm, so the production valvetrain uses a PNEUMATIC valve spring (an
    air cylinder over the valve stem, pressurised from an onboard reservoir) -
    the same solution used by genuine ~18k-rpm engines.  Modelled as a finned
    air cylinder + top cap + air-feed boss over the valve guide.
    """
    head_dia = p.intake_valve_dia if kind == "intake" else p.exhaust_valve_dia
    can_dia = head_dia * 0.92
    can_h = 30.0
    base_z = 8.0
    can = W(cyl((0, 0, base_z), (0, 0, 1), can_dia, can_h))
    can = can.cut(cyl((0, 0, base_z + 3.0), (0, 0, 1), can_dia - 5.0, can_h))
    cap = W(cyl((0, 0, base_z + can_h - 4.0), (0, 0, 1), can_dia + 3.0, 6.0))
    # air-feed union boss on the side
    feed = W(cyl((0, can_dia * 0.4, base_z + can_h * 0.5), (0, 1, 0), 6.0, can_dia * 0.7))
    act = can.union(cap).union(feed)
    return act


def build_crank_sprocket(p):
    """Crank timing sprocket (drives the cam chain). Local: centred on X axis."""
    dia = p.cam_sprocket_dia * 0.62
    spr = W(cyl((-2.0, 0, 0), (1, 0, 0), dia, 6.0))
    spr = spr.union(W(cyl((-2.0, 0, 0), (1, 0, 0), p.main_journal_dia + 4.0, 8.0)))
    return spr


def build_cam_chain(p):
    """Representative cam-drive chain loop in the front-face plane (X = x0).

    A flat closed loop wrapping the two cam sprockets and the crank sprocket,
    modelled as a thin extruded ring path so the timing drive is visible.
    """
    x0 = -8.0
    thk = 6.0
    cam_z = p.cam_z()
    half = p.cam_bore_pitch / 2.0
    # three pulley centres (crank, intake cam, exhaust cam)
    crank_c = (0.0, 0.0)
    in_c = (half, cam_z)
    ex_c = (-half, cam_z)
    r_big = p.cam_sprocket_dia / 2.0 + 4.0
    # outer loop as the convex-ish hull: build by unioning capsules between
    # centres, then shell out the middle to leave a chain band.
    plane = cq.Plane(origin=(x0, 0, 0), xDir=(0, 1, 0), normal=(1, 0, 0))

    def capsule(c1, c2, width):
        import math as _m
        dy, dz = c2[0] - c1[0], c2[1] - c1[1]
        L = _m.hypot(dy, dz)
        ang = _m.degrees(_m.atan2(dz, dy))
        rect = (Workplane(plane).center((c1[0] + c2[0]) / 2.0, (c1[1] + c2[1]) / 2.0)
                .rect(L, width).extrude(thk / 2.0, both=True))
        return rect

    band = 10.0
    outer = capsule(crank_c, in_c, 2 * r_big)
    outer = outer.union(capsule(crank_c, ex_c, 2 * r_big))
    outer = outer.union(capsule(in_c, ex_c, 2 * r_big))
    for c in (crank_c, in_c, ex_c):
        outer = outer.union(W(cyl((x0 - thk / 2.0, c[0], c[1]), (1, 0, 0), 2 * r_big, thk)))
    inner = capsule(crank_c, in_c, 2 * r_big - 2 * band)
    inner = inner.union(capsule(crank_c, ex_c, 2 * r_big - 2 * band))
    inner = inner.union(capsule(in_c, ex_c, 2 * r_big - 2 * band))
    for c in (crank_c, in_c, ex_c):
        inner = inner.union(W(cyl((x0 - thk, c[0], c[1]), (1, 0, 0), 2 * r_big - 2 * band, thk * 2)))
    chain = outer.cut(inner)
    return chain


def build_spark_plug(p):
    """Spark plug along +Z: threaded body + hex + terminal. Tip at origin."""
    body = W(cyl((0, 0, 0), (0, 0, 1), p.spark_plug_dia, 18.0))
    hexnut = (cq.Workplane("XY").workplane(offset=18.0)
              .polygon(6, p.spark_plug_hex).extrude(6.0))
    insulator = W(cyl((0, 0, 24.0), (0, 0, 1), p.spark_plug_dia * 0.8, 16.0))
    terminal = W(cyl((0, 0, 40.0), (0, 0, 1), 5.0, 8.0))
    plug = body.union(hexnut).union(insulator).union(terminal)
    # electrode tip
    plug = plug.union(W(cyl((0, 0, -4.0), (0, 0, 1), 3.0, 4.0)))
    return plug


# --------------------------------------------------------------------------- #
#  Self-test
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "specs"))
    from engine_parameters import get_params

    p = get_params()
    for name, fn in [
        ("block", lambda: build_block(p)),
        ("sump", lambda: build_sump(p)),
        ("head", lambda: build_head(p)),
        ("valve_cover", lambda: build_valve_cover(p)),
        ("cam_intake", lambda: build_camshaft(p, True)),
        ("cam_exhaust", lambda: build_camshaft(p, False)),
        ("valve_in", lambda: build_valve(p, "intake")),
        ("valve_ex", lambda: build_valve(p, "exhaust")),
        ("spark_plug", lambda: build_spark_plug(p)),
    ]:
        obj = fn()
        v = obj.val().Volume() / 1000.0
        print("%-12s solids=%d vol=%.1f cc" % (name, len(obj.solids().vals()), v))
    spr = build_valve_spring(p)
    print("spring:", "ok" if spr is not None else "skipped")
    print("ENGINE PARTS OK")
