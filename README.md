# Crossplane Inline-Four 500 cc — Engine Design (v1.0 Release)

A parametric, physics-derived 3D model of a **500 cc crossplane inline-four**
engine (110 hp · 65 Nm · 18,000 rpm). Buildable as native Siemens NX geometry,
and exported as a colored, named **STEP assembly** plus **per-part files**, IGES
and DXF.

**Design targets:** 500 cc · 110 hp · 65 Nm · 18,000 rpm redline · crossplane
(90°) crankshaft.

![Engine isometric preview](release/previews/engine_iso.svg)

## ▶ v1.0 design-release package — [`release/`](release/)

The headline deliverable is a versioned design-release package:

| Item | Path |
|------|------|
| Master colored assembly (STEP) | [`release/crossplane_i4_500_assembly.step`](release/crossplane_i4_500_assembly.step) |
| 58 individual part files (STEP) | [`release/parts/`](release/parts/) |
| Bill of materials (+ masses) | [`release/bom/bill_of_materials.md`](release/bom/bill_of_materials.md) |
| Preview views (iso/front/side/top) | [`release/previews/`](release/previews/) |
| Release manifest + checksums | [`release/RELEASE_MANIFEST.md`](release/RELEASE_MANIFEST.md) |
| Engineering derivations | [`docs/production_engineering_report.md`](docs/production_engineering_report.md) |
| GD&T & tolerance scheme | [`docs/gdt_tolerance_scheme.md`](docs/gdt_tolerance_scheme.md) |

Modelled dry mass of the solids: **≈26.8 kg**. Regenerate with
`python cad_export/release_build.py`.

> ### Maturity & honest scope (please read)
> This is a **dimensionally-correct, assembly-accurate, physics-derived design
> release** — **not a dyno-validated factory release.** The cam timing, port
> sizing, intake/exhaust tuning and valve-spring values are computed from first
> principles (`specs/engine_calculations.py`), **not measured on a dyno/flow
> bench**, and are not manufacturer proprietary data. A true factory release
> additionally needs full GD&T inspection/PPAP, casting draft & structural
> fillet detailing (e.g. crank journal-web fillets), and validation by
> FEA/CFD/combustion sim + physical dyno testing — see the report's §7. One
> concrete finding: a steel coil valve spring is surge-marginal at 18,000 rpm
> (≈6.6× vs. ~10× wanted), so the model uses **pneumatic valve springs**, as
> real ~18k engines do.


> **What this is:** a set of NXOpen *journal scripts* that, when run inside
> Siemens NX, generate the engine as native NX solid geometry — block,
> crossplane crankshaft, pistons, connecting rods, cylinder head and twin
> camshafts, laid out in their assembled positions and color-coded.
>
> **What this is not:** a pre-baked binary `.prt` file. NX `.prt` files are
> produced by NX itself; these scripts are how you generate one reproducibly
> and parametrically. Everything is driven from a single spec module, so
> changing a dimension and re-running rebuilds the whole engine.

---

## Repository layout

```
crossplane-i4-500/
├── README.md                       ← you are here
├── docs/
│   ├── engine_specification.md     ← full engineering spec + calculations
│   └── production_engineering_report.md  ← derivations + foundry-readiness gap list
├── specs/
│   ├── engine_parameters.py        ← single source of truth (pure Python)
│   └── engine_calculations.py      ← first-principles cam/port/intake/exhaust/spring derivations
├── nx_journals/
│   ├── nx_common.py                ← reusable NXOpen modeling helpers
│   └── build_crossplane_i4.py      ← MASTER journal: builds the whole engine
└── cad_export/
    ├── build_step_assembly.py      ← OEM-grade NAMED+COLORED assembly → STEP [best, for FreeCAD]
    ├── parts_cranktrain.py         ← crankshaft, pistons, connecting rods
    ├── parts_engine.py             ← block, sump, head, cams, valves, plugs
    ├── parts_intake_exhaust.py     ← velocity stacks + 4-into-1 exhaust
    ├── build_iges.py               ← simpler B-rep solids → IGES (.igs)
    ├── export_dxf.py               ← lightweight 3D DXF mesh export
    ├── requirements.txt            ← ezdxf, cadquery
    ├── crossplane_i4_500_assembly.step  ← OEM-grade assembly (FreeCAD/any CAD)
    ├── crossplane_i4_500.igs       ← solid model (IGES)
    └── crossplane_i4_500.dxf       ← mesh model (AutoCAD / viewers)
```

## Open in FreeCAD — OEM-grade STEP assembly (best)

The headline deliverable is a detailed, manufacturer-style assembly at
`cad_export/crossplane_i4_500_assembly.step`. STEP (AP214) carries the
**product tree, part names and per-part colors**, so FreeCAD shows it exactly
like a real OEM CAD model.

1. Open **FreeCAD → File → Open →** `crossplane_i4_500_assembly.step`.
   *(FreeCAD's STEP import keeps colors; the model tree lists every named part:
   `crankcase_block`, `crankshaft`, `piston_1..4`, `conrod_1..4`,
   `camshaft_intake/exhaust`, `valve_*`, `spring_*`, `spark_plug_*`,
   `velocity_stack_1..4`, `exhaust_header_4into1`.)*
2. Switch to an isometric view (`View → Standard Views → Axonometric`).
3. To look inside, hide `crankcase_block` / `cylinder_head` in the tree.

**What's modelled (56 colored solids):** cast crankcase with bores + hollow
case + head-bolt holes, oil sump, pent-roof cylinder head (chambers, intake &
exhaust port stubs, cam tunnels, spark wells), black cam cover, forged
crossplane crankshaft (full-circle counterweights + flywheel), 4 full pistons
(domed crown, valve reliefs, 3 ring grooves, pin bosses, hollow under-crown),
4 I-beam connecting rods, intake + exhaust **camshafts with true single-nose
lobe profiles**, **16 tulip valves** at the correct 22° included angle, 16
helical valve springs, 4 spark plugs, 4 velocity-stack throttle bodies, and a
**4-into-1 exhaust header with megaphone**.

Regenerate / re-tune from the single source of truth:

```bash
pip install -r cad_export/requirements.txt
python cad_export/build_step_assembly.py    # -> crossplane_i4_500_assembly.step
```

> **Why STEP for FreeCAD?** STEP is the gold-standard neutral solid+assembly
> format. It preserves true B-rep solids *and* the named/colored part tree
> (validated: 56 solids, 56 color styles, all part names present on read-back).
> FreeCAD imports it natively — no conversion needed.

---

## View it in AutoCAD — IGES solids

A ready-to-open **B-rep solid** model is included at
`cad_export/crossplane_i4_500.igs`. IGES is a neutral solid format that
AutoCAD and every major CAD package import directly:

1. **AutoCAD → Open** (or `IGESIMPORT`) → `cad_export/crossplane_i4_500.igs`.
2. `ZOOM` → `E`, set an **SE Isometric** view and a **Realistic/Shaded** style.
3. The model contains **13 true solids**: block (bores cut through), crossplane
   crankshaft + flywheel, cylinder head (chambers + cam tunnels), 4 full
   pistons (crown, ring grooves, pin bosses, hollow under-crown), 4 shaped
   connecting rods, and 2 camshafts.
4. Want the `.dwg` extension? **Save As → AutoCAD Drawing (*.dwg)**.

Regenerate after changing any dimension in `specs/engine_parameters.py`:

```bash
pip install -r cad_export/requirements.txt
python cad_export/build_iges.py     # -> crossplane_i4_500.igs (B-rep solids)
python cad_export/export_dxf.py     # -> crossplane_i4_500.dxf (mesh, layered)
```

> **Why IGES, not a native `.dwg`?** A binary `.dwg` can only be authored by
> AutoCAD/ODA libraries that aren't available in this environment. **IGES is a
> true solid-geometry interchange** that AutoCAD opens natively and converts to
> `.dwg` with one *Save As* — and unlike the DXF, it preserves real B-rep
> solids (validated: 13 solids / 13 shells on read-back), so the bores are
> actually cut and the pistons are full 3D parts.

## Lightweight DXF mesh (alternative)

`cad_export/crossplane_i4_500.dxf` is a faceted-mesh version with each part on
its own AutoCAD layer (BLOCK, HEAD, CRANK, PISTON, ROD, CAM). Freeze the BLOCK
and HEAD layers to look inside. Use this if you only need a quick visual.

## Quick start — verify the engineering (no NX needed)

```bash
python specs/engine_parameters.py
```

Prints the full spec sheet (displacement, BMEP, piston speed, crossplane
firing order, piston heights, …). Use this to sanity-check any dimension
changes before opening NX.

## Build the model in Siemens NX

1. Launch **Siemens NX** (the NXOpen Python journal API ships with NX).
2. **File → New → Model** and pick a **millimetre** template. Keep this part
   as the work part.
3. *(Optional)* If NX can't locate the project folder automatically, open
   `nx_journals/build_crossplane_i4.py` and set `BASE_DIR` near the top to the
   absolute path of this `crossplane-i4-500/` folder.
4. **File → Execute → NX Open…** and select
   `nx_journals/build_crossplane_i4.py`.
   *(Alternatively: Tools → Journal → Play, and select the file.)*
5. The script writes progress to the NX **Information / Listing** window and
   fits the view when finished.

You'll get a recognizable crossplane I4 with components colored for clarity:

| Component         | Color  |
|-------------------|--------|
| Cylinder block    | grey   |
| Cylinder head     | light grey |
| Crankshaft        | red    |
| Pistons           | yellow |
| Connecting rods   | blue   |
| Camshafts         | green  |

## How it's parametric

Every dimension lives in `specs/engine_parameters.py` (the `EngineParams`
dataclass). The master journal imports it and derives all geometry — cylinder
positions, crossplane crank-pin offsets, and true piston heights — from those
values:

```python
from engine_parameters import get_params
p = get_params()
p.cylinder_x(i)            # X of cylinder i along the crank axis
p.crank_pin_offset(i)      # (y, z) crank-pin offset at 90° phasing
p.piston_pin_height(i)     # piston pin Z via the slider-crank equation
```

Change a bore, stroke, rod length, or the crank-pin angles → re-run the
journal → the engine rebuilds to match.

## Design notes & limitations

- This is a **master / packaging-level** solid model: dimensionally correct
  and assembled, deliberately free of fragile edge-blend/fillet selections so
  it runs cleanly across NX versions. See
  [`docs/engine_specification.md`](docs/engine_specification.md) §7 for the
  detailing roadmap (combustion chambers, ports, oil galleries, fasteners,
  splitting into individual part files + a true NX assembly, FEA/MBD at 18k).
- The scripts target the documented NXOpen Python API. If your site uses an
  older/newer NX, a builder signature may differ slightly — the helpers in
  `nx_common.py` are the only place such tweaks are needed.
- The crossplane crank is modelled with main journals, offset pins at 90°
  phasing, and web/counterweight discs — the signature crossplane geometry —
  rather than a fully detailed forged profile.

## License / attribution

Engineering figures are derived from first principles in
`specs/engine_parameters.py`. Crossplane firing behaviour (270-180-90-180,
firing order 1-3-2-4) reflects the well-known characteristics of 90°-crank
inline-fours.
