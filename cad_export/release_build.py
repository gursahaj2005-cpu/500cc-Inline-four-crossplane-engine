"""
release_build.py  -  Production release package builder
=======================================================

Produces the v1.0 "design-release" deliverables an OEM CAD team would hand off:

    release/
      crossplane_i4_500_assembly.step     master coloured assembly
      parts/<part>.step                   individual part files (PDM-style)
      bom/bill_of_materials.csv            BOM with material + mass
      bom/bill_of_materials.md            human-readable BOM
      previews/*.svg                       front / side / top / iso views
      RELEASE_MANIFEST.md                  what's in the release + checksums

Run:
    python cad_export/release_build.py            (full)
    python cad_export/release_build.py --no-svg   (skip slow preview render)

HONEST NOTE: this is a design-release package (geometry + engineering intent),
NOT a dyno-validated factory release.  Masses are computed from modelled solid
volume x nominal material density - they are estimates of the modelled parts,
not certified component weights.
"""

from __future__ import annotations

import csv
import hashlib
import os
import sys
import datetime

import cadquery as cq
from cadquery import exporters

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
for _p in (_HERE, _ROOT, os.path.join(_ROOT, "specs")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from engine_parameters import get_params           # noqa: E402
import build_step_assembly as bsa                   # noqa: E402

REL = os.path.join(_ROOT, "release")


# material: (name, density g/cc) keyed by substring of the part name
MATERIALS = [
    ("crankcase", ("Cast aluminium A356-T6", 2.70)),
    ("cylinder_head", ("Cast aluminium A356-T6", 2.70)),
    ("cam_cover", ("Magnesium AZ91", 1.81)),
    ("oil_sump", ("Cast aluminium A356-T6", 2.70)),
    ("crankshaft", ("Forged steel 4340", 7.85)),
    ("crank_timing_sprocket", ("Steel 4140", 7.85)),
    ("piston", ("Forged aluminium 2618", 2.78)),
    ("conrod", ("Forged steel 4340", 7.85)),
    ("camshaft", ("Chilled-iron / steel", 7.70)),
    ("cam_chain", ("Steel roller chain", 7.85)),
    ("valve_intake", ("Stainless 21-4N", 7.80)),
    ("valve_exhaust", ("Inconel 751", 8.25)),
    ("pneumatic", ("Aluminium 7075 actuator", 2.81)),
    ("spark_plug", ("Steel + ceramic", 6.00)),
    ("velocity_stack", ("Aluminium 6061", 2.70)),
    ("exhaust_header", ("Stainless 304", 7.90)),
]


def material_for(name: str):
    for key, mat in MATERIALS:
        if name.startswith(key):
            return mat
    return ("Steel (generic)", 7.85)


def _ensure(path):
    os.makedirs(path, exist_ok=True)
    return path


def _sha256(path, n=12):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


def collect_parts(asm):
    """Return list of (name, shape) for every leaf part in the assembly."""
    parts = []
    for name, obj in asm.traverse():
        if obj.obj is None:
            continue
        shape = obj.obj.val() if hasattr(obj.obj, "val") else obj.obj
        try:
            if shape.Volume() <= 0:
                continue
        except Exception:
            continue
        parts.append((name, shape))
    return parts


def export_parts(parts):
    pdir = _ensure(os.path.join(REL, "parts"))
    written = []
    for name, shape in parts:
        path = os.path.join(pdir, "%s.step" % name)
        exporters.export(shape, path, exportType="STEP")
        written.append((name, path))
    return written


def build_bom(parts):
    bdir = _ensure(os.path.join(REL, "bom"))
    # group by base part name (strip trailing _<n>/_L/_R indices)
    rows = []
    grouped = {}
    for name, shape in parts:
        base = name
        for suf in ("_L", "_R"):
            if base.endswith(suf):
                base = base[: -len(suf)]
        # strip trailing _<digit(s)>
        parts_split = base.rsplit("_", 1)
        if len(parts_split) == 2 and parts_split[1].isdigit():
            base = parts_split[0]
        vol_cc = shape.Volume() / 1000.0
        grouped.setdefault(base, {"qty": 0, "vol_cc": 0.0})
        grouped[base]["qty"] += 1
        grouped[base]["vol_cc"] += vol_cc

    total_mass = 0.0
    for base in sorted(grouped):
        mat, dens = material_for(base)
        vol = grouped[base]["vol_cc"]
        qty = grouped[base]["qty"]
        mass = vol * dens                       # g (sum over qty)
        total_mass += mass
        rows.append({
            "part": base,
            "qty": qty,
            "material": mat,
            "density_g_cc": "%.2f" % dens,
            "volume_cc_total": "%.1f" % vol,
            "mass_g_total": "%.0f" % mass,
            "mass_g_each": "%.0f" % (mass / qty),
        })

    csv_path = os.path.join(bdir, "bill_of_materials.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    md_path = os.path.join(bdir, "bill_of_materials.md")
    with open(md_path, "w") as f:
        f.write("# Bill of Materials - Crossplane I4 500 cc (modelled solids)\n\n")
        f.write("> Masses = modelled solid volume x nominal material density. "
                "Estimates of the modelled parts, **not** certified weights, "
                "and excluding oil, coolant, fasteners not modelled, and "
                "gaskets/seals.\n\n")
        f.write("| Part | Qty | Material | Density (g/cc) | Volume total (cc) | Mass each (g) | Mass total (g) |\n")
        f.write("|------|----:|----------|---------------:|------------------:|--------------:|---------------:|\n")
        for r in rows:
            f.write("| %s | %s | %s | %s | %s | %s | %s |\n" % (
                r["part"], r["qty"], r["material"], r["density_g_cc"],
                r["volume_cc_total"], r["mass_g_each"], r["mass_g_total"]))
        f.write("\n**Total modelled dry mass: %.2f kg**\n" % (total_mass / 1000.0))
    return csv_path, md_path, total_mass, rows


def export_previews(asm):
    vdir = _ensure(os.path.join(REL, "previews"))
    comp = asm.toCompound()
    views = {
        "iso": (1, -1, 1),
        "front": (0, -1, 0),
        "side": (1, 0, 0),
        "top": (0, 0, 1),
    }
    out = []
    for vname, d in views.items():
        path = os.path.join(vdir, "engine_%s.svg" % vname)
        exporters.export(comp, path, exportType="SVG",
                         opt={"projectionDir": d, "showAxes": False,
                              "showHidden": False,
                              "strokeWidth": 0.5, "width": 1100, "height": 800})
        out.append(path)
    return out


def main():
    do_svg = "--no-svg" not in sys.argv
    _ensure(REL)
    p = get_params()
    print("Building assembly for release...")
    asm = bsa.build_engine_assembly(p, include_springs=False)

    master = os.path.join(REL, "crossplane_i4_500_assembly.step")
    try:
        asm.export(master)
    except AttributeError:
        asm.save(master)
    print("  master STEP   :", os.path.relpath(master, _ROOT))

    parts = collect_parts(asm)
    written = export_parts(parts)
    print("  part files    : %d (release/parts/*.step)" % len(written))

    csv_path, md_path, total_mass, rows = build_bom(parts)
    print("  BOM           : %d line items, modelled dry mass %.2f kg"
          % (len(rows), total_mass / 1000.0))

    previews = []
    if do_svg:
        print("  rendering preview SVGs (hidden-line; can take a minute)...")
        try:
            previews = export_previews(asm)
            print("  previews      : %d views" % len(previews))
        except Exception as exc:
            print("  previews      : SKIPPED (%s)" % exc)

    # manifest
    man = os.path.join(REL, "RELEASE_MANIFEST.md")
    with open(man, "w") as f:
        f.write("# Crossplane I4 500 cc - Design Release v1.0\n\n")
        f.write("Generated: %s\n\n" % datetime.date.today().isoformat())
        f.write("**Scope:** physics-derived, dimensionally-correct design-release "
                "package. NOT dyno-validated; see "
                "`docs/production_engineering_report.md`.\n\n")
        f.write("## Targets\n")
        f.write("- 500 cc inline-4, crossplane (90deg) crank\n")
        f.write("- 110 hp / 65 Nm / 18,000 rpm redline\n")
        f.write("- Bore x stroke 62.0 x 41.4 mm, 13:1 CR\n\n")
        f.write("## Contents\n")
        f.write("- `crossplane_i4_500_assembly.step` - master coloured assembly (%d parts)\n"
                % len(parts))
        f.write("- `parts/` - %d individual STEP part files\n" % len(written))
        f.write("- `bom/bill_of_materials.{csv,md}` - BOM, modelled dry mass %.2f kg\n"
                % (total_mass / 1000.0))
        if previews:
            f.write("- `previews/` - %d SVG views (iso/front/side/top)\n" % len(previews))
        f.write("\n## Part files (name - sha256[:12])\n\n")
        for name, path in sorted(written):
            f.write("- `%s.step`  `%s`\n" % (name, _sha256(path)))
    print("  manifest      :", os.path.relpath(man, _ROOT))
    print("\nRelease package written to: %s" % os.path.relpath(REL, _ROOT))


if __name__ == "__main__":
    main()
