# GD&T & Tolerance Scheme — Crossplane I4 500 cc (Design Release v1.0)

This document defines the datum reference frames and the tolerance/fit scheme
that a production drawing set would carry. The release STEP files contain the
**nominal solid geometry**; the tolerances below are the manufacturing intent
to be applied as PMI/annotations on the 2-D drawings or 3-D PMI views.

> **Honest note:** these are conventional, engineering-sound tolerances for an
> engine of this class. They are *design intent*, not values verified by a
> production-part inspection (CMM/PPAP) or a tolerance-stack/Monte-Carlo study.

---

## 1. Primary datum reference frames

| Assembly datum | Definition | Used for |
|----------------|------------|----------|
| **A** | Crankshaft main-bearing axis (5 mains, common axis) | rotating-assembly concentricity |
| **B** | Cylinder-block deck face (head mating plane) | deck height, squareness |
| **C** | Front main-bearing face (thrust face) | axial location along crank axis |
| **D** | Cam-tunnel axis (per cam) | cam-to-crank centre distance |

---

## 2. Bottom-end fits (ISO 286)

| Feature | Nominal | Fit / tolerance | Rationale |
|---------|--------:|-----------------|-----------|
| Main journal Ø | 32.0 mm | h6 shaft / bearing crush in P7 housing | hydrodynamic main bearing |
| Crank-pin Ø | 30.0 mm | h6 | rod big-end bearing |
| Cylinder bore Ø | 62.0 mm | H6 (+0.000/+0.019), hone | piston running clearance |
| Piston OD (skirt) | 61.95 mm | so that bore−piston = 0.045–0.060 mm | thermal expansion clearance |
| Piston-pin bore | 16.0 mm | G6 in piston / pin n6 (interference at rod) | floating pin |
| Deck height | 128.70 mm | ±0.03 mm, ⟂ 0.02 to A | squish/CR control |
| Main-bore concentricity | — | Ø0.01 mm to A | bearing alignment |

**Crank journal-to-web fillets:** R1.5–R2.0 mm, rolled/induction-hardened —
the dominant high-cycle-fatigue feature at 18,000 rpm. (Modelled with end-face
chamfers only; the structural fillet is a required detailing/FEA step.)

---

## 3. Cylinder head & valvetrain

| Feature | Nominal | Tolerance | Notes |
|---------|--------:|-----------|-------|
| Valve seat angle | 45° (3-angle) | ±0.25° | seat concentricity Ø0.025 to guide |
| Valve guide bore Ø | 4.5 mm | H7, ⟂ to seat | stem clearance 0.02–0.04 mm |
| Cam journal Ø | 24.0 mm | h6 / housing H6 | |
| Cam-to-crank centre | 166.70 mm | ±0.05 mm | cam-drive geometry |
| Combustion-chamber volume | 10.42 cc | ±0.15 cc (cc'd) | CR uniformity cyl-to-cyl |
| Deck flatness | — | 0.02 mm | gasket sealing |

---

## 4. Derived valvetrain set-points (from `engine_calculations.py`)

| Parameter | Value | Tolerance (build) |
|-----------|------:|-------------------|
| Intake valve lift | 8.64 mm | ±0.05 mm |
| Exhaust valve lift | 6.80 mm | ±0.05 mm |
| Intake duration @ 1 mm | 271° | ±2° |
| Cam timing (IVO/IVC) | 34° BTDC / 58° ABDC | ±1° (vernier-adjustable) |
| Lobe centres (IN/EX) | 102° ATDC / 108° BTDC | ±1° |
| Pneumatic spring pressure | set to ≥ seat 870 N equiv. | ±5% reservoir |

Valvetrain uses **pneumatic valve springs** (coil springs are surge-marginal at
18,000 rpm — 6.6× vs. ~10× target; see `production_engineering_report.md`).

---

## 5. Intake / exhaust set-points

| Parameter | Value | Tolerance |
|-----------|------:|-----------|
| Throttle-body bore | 37.2 mm | H8 |
| Intake tuned tract length | 312 mm (distributed) | ±5 mm |
| Exhaust primary Ø × length | 27.6 × 386 mm | Ø ±0.3 / L ±5 mm |
| Exhaust collector Ø | 43.0 mm | ±0.5 mm |

---

## 6. General tolerance defaults (ISO 2768-mK unless noted)

| Range | Linear | Angular |
|-------|--------|---------|
| 0.5–6 mm | ±0.1 | ±1° |
| 6–30 mm | ±0.2 | ±0.5° |
| 30–120 mm | ±0.3 | ±20′ |
| 120–400 mm | ±0.5 | ±10′ |

Surface finish: bearing journals Ra ≤ 0.2 µm; bores Ra ≤ 0.4 µm (plateau hone);
deck/gasket faces Ra ≤ 1.6 µm; general machined Ra ≤ 3.2 µm; as-cast per
casting standard.

---

## 7. Materials & heat treatment (see BOM)

| Component | Material | Treatment |
|-----------|----------|-----------|
| Crankcase / head / sump | A356-T6 cast aluminium | T6 age |
| Cam cover | AZ91 magnesium | — |
| Crankshaft | Forged 4340 | nitride, journal induction-harden |
| Connecting rods | Forged 4340 (or Ti-6Al-4V) | shot-peen, fracture-split cap |
| Pistons | Forged 2618 aluminium | hard-anodised crown |
| Intake valves | 21-4N stainless | — |
| Exhaust valves | Inconel 751 | stellite seat face |
| Camshafts | Chilled iron / billet steel | hardened lobes |

*All callouts are conventional class-appropriate selections, to be confirmed by
FEA, fatigue testing and supplier qualification.*
