"""
nx_common.py - Reusable NXOpen modeling helpers
================================================

A small, defensive wrapper library over the most common NXOpen feature
builders so the engine build journals stay readable. Every helper:

  * uses only documented NXOpen Python API patterns,
  * always destroys its builder in a ``finally`` block (no leaked builders),
  * returns the created ``Feature`` so callers can grab bodies/edges.

IMPORTANT
---------
This module is meant to be run *inside Siemens NX* (File > Execute > NX Open,
or the Journal player). It will raise ImportError if executed by a plain
CPython interpreter that has no NXOpen bindings - that is expected.

Coordinate convention used throughout the engine model:
    X  -> crankshaft axis (cylinders are spaced along +X)
    Z  -> cylinder bore axis (pistons travel along +Z, "up")
    Y  -> front/back of the engine
Units: millimetres. Use a metric (mm) part template in NX.
"""

from __future__ import annotations

import math

import NXOpen
import NXOpen.Features
import NXOpen.GeometricUtilities


# --------------------------------------------------------------------------- #
#  Session / part access
# --------------------------------------------------------------------------- #
def session() -> "NXOpen.Session":
    return NXOpen.Session.GetSession()


def work_part() -> "NXOpen.Part":
    part = session().Parts.Work
    if part is None:
        raise RuntimeError(
            "No work part is open. Create/open a new METRIC (mm) part in NX "
            "before running this journal: File > New > Model (millimetres)."
        )
    return part


def listing(msg: str) -> None:
    """Write a line to the NX Information / listing window and flush."""
    lw = session().ListingWindow
    if not lw.IsOpen:
        lw.Open()
    lw.WriteLine(msg)


def set_undo_mark(name: str):
    return session().SetUndoMark(NXOpen.Session.MarkVisibility.Visible, name)


# --------------------------------------------------------------------------- #
#  Primitive: block
# --------------------------------------------------------------------------- #
def create_block(origin, dx, dy, dz, boolean=None, target=None):
    """Create an axis-aligned block.

    origin : (x, y, z) lower corner
    dx,dy,dz : edge lengths along X, Y, Z
    boolean : None | "unite" | "subtract" | "intersect"
    target : NXOpen.Body required when boolean is not None
    """
    wp = work_part()
    builder = wp.Features.CreateBlockFeatureBuilder(NXOpen.Features.Feature.Null)
    try:
        builder.Type = NXOpen.Features.BlockFeatureBuilder.Types.OriginAndEdgeLengths
        pt = NXOpen.Point3d(float(origin[0]), float(origin[1]), float(origin[2]))
        builder.SetOriginAndLengths(pt, str(dx), str(dy), str(dz))
        _apply_boolean(builder.BooleanOption, boolean, target)
        feature = builder.CommitFeature()
    finally:
        builder.Destroy()
    return feature


# --------------------------------------------------------------------------- #
#  Primitive: cylinder (arbitrary axis)
# --------------------------------------------------------------------------- #
def create_cylinder(base, axis, diameter, height, boolean=None, target=None):
    """Create a cylinder with an arbitrary base point and axis direction.

    base   : (x, y, z) centre of the bottom circular face
    axis   : (i, j, k) direction the cylinder extrudes along (need not be unit)
    diameter, height : in mm
    boolean / target : see create_block
    """
    wp = work_part()
    builder = wp.Features.CreateCylinderBuilder(NXOpen.Features.Feature.Null)
    try:
        builder.Type = NXOpen.Features.CylinderBuilder.Types.AxisDiameterAndHeight
        origin = NXOpen.Point3d(float(base[0]), float(base[1]), float(base[2]))
        vec = NXOpen.Vector3d(float(axis[0]), float(axis[1]), float(axis[2]))
        direction = wp.Directions.CreateDirection(
            origin, vec, NXOpen.SmartObject.UpdateOption.WithinModeling)
        pt = wp.Points.CreatePoint(origin)
        axis_obj = wp.Axes.CreateAxis(
            pt, direction, NXOpen.SmartObject.UpdateOption.WithinModeling)
        builder.Axis = axis_obj
        builder.Diameter.RightHandSide = str(diameter)
        builder.Height.RightHandSide = str(height)
        _apply_boolean(builder.BooleanOption, boolean, target)
        feature = builder.CommitFeature()
    finally:
        builder.Destroy()
    return feature


# --------------------------------------------------------------------------- #
#  Boolean helper shared by the primitive builders
# --------------------------------------------------------------------------- #
def _apply_boolean(boolean_option, boolean, target):
    bt = NXOpen.GeometricUtilities.BooleanOperation.BooleanType
    if boolean is None:
        boolean_option.Type = bt.Create
        return
    if target is None:
        raise ValueError("A boolean operation requires a 'target' body.")
    mapping = {"unite": bt.Unite, "subtract": bt.Subtract, "intersect": bt.Intersect}
    key = boolean.lower()
    if key not in mapping:
        raise ValueError("boolean must be one of: unite, subtract, intersect")
    boolean_option.Type = mapping[key]
    boolean_option.SetTargetBodies([target])


# --------------------------------------------------------------------------- #
#  Body utilities
# --------------------------------------------------------------------------- #
def body_of(feature) -> "NXOpen.Body":
    """Return the first solid body created by a feature."""
    bodies = feature.GetBodies()
    if not bodies:
        raise RuntimeError("Feature produced no bodies: " + str(feature))
    return bodies[0]


def set_color(obj, color_index: int) -> None:
    """Set an NX color index (0-255) on a body/feature and redisplay it."""
    try:
        obj.Color = int(color_index)
        obj.RedisplayObject()
    except Exception:
        # Non-fatal: coloring is cosmetic.
        pass


def unite_bodies(target: "NXOpen.Body", tools):
    """Unite a list of tool bodies into a target body via a Boolean feature."""
    wp = work_part()
    builder = wp.Features.CreateBooleanBuilderUsingCollector(
        NXOpen.Features.BooleanFeature.Null)
    try:
        builder.Operation = NXOpen.Features.Feature.BooleanType.Unite
        builder.Target = target
        rules = []
        for t in tools:
            rules.append(wp.ScRuleFactory.CreateRuleBodyDumb([t]))
        builder.ToolBodyCollector.ReplaceRules(rules, False)
        feature = builder.Commit()
    finally:
        builder.Destroy()
    return feature


# --------------------------------------------------------------------------- #
#  Geometry math helpers (no NX dependency)
# --------------------------------------------------------------------------- #
def unit_vector(vec):
    mag = math.sqrt(sum(c * c for c in vec))
    if mag == 0.0:
        return (0.0, 0.0, 1.0)
    return tuple(c / mag for c in vec)
