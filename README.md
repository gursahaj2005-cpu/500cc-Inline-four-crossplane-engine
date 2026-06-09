# Crossplane Inline-Four 500 cc — Siemens NX Parametric Model

A professional, parametric 3D model of a **500 cc crossplane inline-four**
engine, built for **Siemens NX** via the NXOpen Python API.

**Design targets:** 500 cc · 110 hp · 65 Nm · 18,000 rpm redline · crossplane
(90°) crankshaft.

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
│   └── engine_specification.md     ← full engineering spec + calculations
├── specs/
│   └── engine_parameters.py        ← single source of truth (pure Python)
├── nx_journals/
│   ├── nx_common.py                ← reusable NXOpen modeling helpers
│   └── build_crossplane_i4.py      ← MASTER journal: builds the whole engine
└── cad_export/
    ├── export_dxf.py               ← generates a 3D DXF for AutoCAD (no NX needed)
    ├── requirements.txt            ← ezdxf
    └── crossplane_i4_500.dxf       ← ready-to-open 3D model (AutoCAD / viewers)
```

## View it in AutoCAD (3D DXF)

A ready-to-open 3D model is included at
`cad_export/crossplane_i4_500.dxf`. AutoCAD opens DXF directly:

1. **AutoCAD → Open →** `cad_export/crossplane_i4_500.dxf`
2. Type `ZOOM` → `E` (extents), then set a 3D view (e.g. `SE Isometric`) and a
   visual style like `Realistic` or `Shaded`.
3. Each component is on its own **layer** (BLOCK, HEAD, CRANK, PISTON, ROD,
   CAM). **Freeze** the BLOCK and HEAD layers to see the crankshaft, pistons
   and rods inside.
4. Want a `.dwg`? Once open, **Save As → AutoCAD Drawing (*.dwg)**.

To regenerate the DXF (e.g. after changing a dimension in
`specs/engine_parameters.py`):

```bash
pip install -r cad_export/requirements.txt
python cad_export/export_dxf.py
```

> **Note on formats:** a true binary `.dwg` can only be authored by AutoCAD or
> the ODA libraries, so this repo ships the open `.dxf` interchange format,
> which AutoCAD reads natively. The DXF carries the components as 3D `MESH`
> bodies (faceted solids) — ideal for viewing/inspection. The NX journals
> remain the route to fully parametric B-rep solids.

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
