# Production Engineering Report — Crossplane Inline-Four 500 cc

**Status: analytical / simulation-grade design intent — NOT dyno-validated.**

This report documents how the valvetrain, port, intake and exhaust dimensions
in the 3D model were derived from first-principles engine theory (see
`specs/engine_calculations.py`, which regenerates every number here). It also
states plainly what still separates this model from a real OEM
*foundry-ready, dyno-validated* production release.

> ### Read this first — honest scope
> Every performance-related number below is computed from **textbook
> correlations and closed-form physics**, not from running a physical engine.
> "Dyno-validated", "flow-bench-validated" and "rig-validated" values can only
> come from building and testing real hardware, which has not been done. These
> figures are a defensible **engineering starting point** — the same kind of
> first-cut numbers an OEM would put into a concept model *before* the months
> of physical testing that finalise a production engine. They are not, and are
> not claimed to be, Yamaha/Kawasaki/Honda proprietary data.

---

## 1. Design targets (given)

| Target        | Value                         |
|---------------|-------------------------------|
| Displacement  | 500 cc, inline-4, crossplane  |
| Peak power    | 110 hp (82 kW)                |
| Peak torque   | 65 Nm                         |
| Redline       | 18,000 rpm                    |
| Bore × stroke | 62.0 × 41.4 mm (B/S = 1.50)   |

---

## 2. Camshaft timing

**Method.** Seat duration is scaled from the rpm at which the intake port stops
filling the cylinder (performance-cam duration/rpm guideline). Valve lift is set
from the lift/diameter ratio used on high-rpm four-valve heads (L/D ≈ 0.34–0.36).
Seat events follow from duration and the chosen lobe centres assuming a
symmetric lobe.

| Quantity                     | Value        |
|------------------------------|--------------|
| Intake duration (seat)       | 271°         |
| Exhaust duration (seat)      | 275°         |
| Intake valve lift            | 8.64 mm      |
| Exhaust valve lift           | 6.80 mm      |
| Lobe separation angle (cam)  | 25°          |
| Intake lobe centre           | 102° ATDC    |
| Exhaust lobe centre          | 108° BTDC    |
| Valve overlap                | 99°          |
| IVO / IVC                    | 34° BTDC / 58° ABDC |
| EVO / EVC                    | 30° BBDC / 66° ATDC |

The 8.64 mm intake lift drives the cam-lobe geometry in the model
(`cam_lobe_lift`). The lobe profile in CAD uses a smooth single-nose cosine
displacement — a realistic *shape*, not a measured polydyne race-cam map.

**To validate for production:** flow-bench the head across the full lift curve,
optimise the lobe with valvetrain-dynamics software (e.g. polydyne/spline
profiles), and confirm on the dyno.

---

## 3. Intake port sizing (Mach-index method)

**Method.** Taylor inlet Mach index `Z = (A_piston / A_valve_throat) · (c̄ₘ / a)`,
where `c̄ₘ` is mean piston speed at the power peak and `a` is the speed of sound
in the warm intake charge. Good designs keep `Z < 0.60` at peak power.

| Quantity                         | Value      |
|----------------------------------|------------|
| Mean piston speed @ power        | 19.3 m/s   |
| Intake throat area (2 valves)    | 654 mm²    |
| Valve curtain area @ full lift   | 1303 mm²   |
| **Taylor inlet Mach index Z**    | **0.25** (target < 0.60) |
| Recommended throttle-body bore   | 37.2 mm    |

`Z = 0.25` shows the twin 24 mm intake valves are generously sized for airflow
at 18,000 rpm — appropriate for a screamer. The throttle body is sized for
minimal restriction (~Mach 0.15 at power), giving ~37 mm, which is why such
engines wear large throttle bodies.

**To validate for production:** CFD + steady flow-bench `Cd` vs. lift, then
transient single-cylinder testing.

---

## 4. Intake runner tuning (quarter-wave)

**Method.** Closed-open organ-pipe resonance `L = a / (4·f)`, with the intake
forcing frequency `f = (rpm/60)/2` at the tuned rpm, taking the practical 3rd
harmonic.

| Quantity              | Value     |
|-----------------------|-----------|
| Tuned rpm             | 11,500    |
| Tuned tract length    | 312 mm    |
| Runner / throttle dia | 37.2 mm   |

The 312 mm is the **total effective intake-tract length** (valve → bell-mouth),
which in a real engine is distributed across the port, runner, throttle body
and airbox Helmholtz volume — it is *not* a 312 mm straight stack. The CAD model
shows representative velocity stacks; the tuned length is documented for the
intake-system design.

**To validate for production:** 1-D gas-dynamics simulation (e.g. GT-POWER /
Ricardo WAVE) and dyno airbox/runner sweeps.

---

## 5. Exhaust header (tuned-length 4-into-1)

**Method.** Classic tuned primary length `P[in] = 850·(deg)/rpm − 3`. Primary
diameter from per-cylinder exhaust volumetric flow with the gas expanded from
intake to exhaust temperature (≈ 320 K → 900 K), held near Mach 0.12 mean for
scavenging. Collector area ≈ sum of primary areas.

| Quantity            | Value      |
|---------------------|------------|
| Tuned rpm           | 14,000     |
| Primary length      | 386 mm     |
| Primary diameter    | 27.6 mm    |
| Collector diameter  | 43.0 mm    |

These dimensions drive the 4-into-1 header geometry in the model
(`exh_primary_dia`, `exh_collector_dia`).

**To validate for production:** 1-D wave simulation tuned to the cam overlap,
then dyno back-to-back of primary length/diameter and collector volume.

---

## 6. Valve spring dynamics — and a key finding

**Method.** Model the valve lift as a half-sine over the full event; the
float-critical nose deceleration is `|a|max = (L/2)(2π/T)²` at redline. The
spring must exceed the valve inertia force `F = m·a` with a safety factor; the
spring's own surge (natural) frequency is checked against the cam forcing
frequency.

| Quantity                          | Value        |
|-----------------------------------|--------------|
| Effective valvetrain mass         | 55 g         |
| Peak valve acceleration @ 18k     | 27,000 m/s² (~2,750 g) |
| Peak inertia force                | 1,488 N      |
| Required open force (×1.30 SF)    | 1,934 N      |
| Spring rate                       | 123 N/mm     |
| Installed seat preload            | 870 N        |
| Coil mean dia / wire dia          | 16.8 / 4.2 mm |
| Spring surge frequency            | 983 Hz       |
| Cam forcing frequency @ 18k       | 150 Hz       |
| **Surge margin (fn / forcing)**   | **6.6×**     |

> ### Engineering finding
> A steel coil spring sized for this engine reaches only a **6.6× surge
> margin** at 18,000 rpm, below the ~10× rule of thumb for avoiding spring
> surge/valve loft. **This is exactly why production engines that genuinely
> spin to ~18,000 rpm (MotoGP-class) use pneumatic (air) valve springs rather
> than coil springs.** A production version of this engine should adopt a
> pneumatic valve-spring system or a desmodromic valvetrain. The CAD model
> shows representative coil springs for visualisation.

**To validate for production:** spring-rig surge testing, Spintron valvetrain
testing to redline, and high-speed valve-motion measurement.

---

## 7. What still separates this from a foundry-ready OEM model

This model is dimensionally correct, fully assembled, and now carries
engineering-derived valvetrain/port/intake/exhaust values. To become a genuine
**foundry-ready, dyno-validated production release** it still needs:

**Validation (requires physical hardware / simulation suites):**
- Engine **dyno** confirmation of the 110 hp / 65 Nm / 18k targets and the
  full power/torque curves.
- **Flow bench** + **CFD** for port `Cd`, tumble/swirl and combustion-chamber
  shape; combustion (KIVA/CONVERGE) for the 13:1 chamber.
- **FEA**: crankshaft & rod fatigue at 18k, block/head thermal-structural,
  head-gasket sealing, bearing EHD.
- **Valvetrain dynamics** (Spintron) — see §6 (pneumatic spring decision).

**Detailing / manufacturing (CAD work):**
- Full **GD&T** with tolerances, datums and surface finishes on every part.
- **Casting draft** angles, core prints, parting lines, machining stock
  allowances; **fillet radii** per casting/fatigue rules (notably the
  crank journal-to-web fillets — currently only end-face chamfers are applied).
- Material & heat-treat callouts (e.g. forged 4340 crank, sintered rods,
  cast A356-T6 cases) and weight/balance targets.
- Oil galleries, water-jacket CFD-shaped passages, fastener torque specs,
  gaskets, seals, sensors, and the cam-drive (chain/gear) system.
- Split into individually toleranced part files within a managed PDM assembly.

**Bottom line:** the model is an honest, physics-based concept/master model —
not a substitute for the test-cell-validated data that defines a real
production engine.

---

*All figures regenerate via `python specs/engine_calculations.py`. Formulas are
standard, openly published engine-design relations (Taylor inlet Mach index;
quarter-wave intake tuning; tuned-length header relation; simple-harmonic
valvetrain dynamics and spring surge).*
