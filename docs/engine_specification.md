# Crossplane Inline-Four 500 cc — Engineering Specification

A high-revving, oversquare 500 cc inline-four with a **crossplane crankshaft**
(crank pins phased at 90°), designed around the following targets:

| Target            | Value                 |
|-------------------|-----------------------|
| Displacement      | 500 cc, inline-4      |
| Peak power        | 110 hp (82 kW)        |
| Peak torque       | 65 Nm                 |
| Redline           | 18,000 rpm            |
| Crank type        | Crossplane (90°)      |

All numbers below are produced by `specs/engine_parameters.py`. Run
`python specs/engine_parameters.py` to regenerate them.

---

## 1. Bore / stroke selection

500 cc across four cylinders = **125 cc per cylinder**. To reach 18,000 rpm
safely the engine is strongly **oversquare**:

```
V_cyl = (π/4) · B² · S
B = 62.0 mm, S = 41.4 mm  →  V_cyl = 124.99 cc  →  ~500 cc total
```

| Parameter                | Value      |
|--------------------------|------------|
| Bore                     | 62.0 mm    |
| Stroke                   | 41.4 mm    |
| Bore/stroke ratio        | 1.50 (oversquare) |
| Displacement / cylinder  | 124.99 cc  |
| Total displacement       | 500.0 cc   |
| Compression ratio        | 13.0 : 1   |
| Clearance volume / cyl   | 10.42 cc   |

## 2. Cranktrain geometry

| Parameter                       | Value     |
|---------------------------------|-----------|
| Crank radius (throw)            | 20.70 mm  |
| Connecting rod length (c-c)     | 90.0 mm   |
| Rod ratio (n = L/r)             | 4.35      |
| Piston compression height       | 18.0 mm   |
| Deck height (crank CL → deck)   | 128.7 mm  |
| Cylinder pitch                  | 80.0 mm   |
| Block length                    | 282.0 mm  |
| Main bearings                   | 5         |
| Main journal Ø / crank pin Ø    | 32 / 30 mm|
| Piston pin Ø                    | 16 mm     |

A long rod ratio (4.35) was chosen deliberately: it lowers piston side-thrust
and friction, which matters at this engine's very high mean piston speed.

## 3. Crossplane crankshaft

A crossplane I4 phases its crank pins at **90°**, giving the characteristic
uneven firing of a "big-bang"-style four. Compared with a flat-plane (180°)
four it cancels secondary inertial torque (the "rocking" reactive torque),
which is why the layout is prized for traction and a distinctive sound.

| Cylinder | Crank-pin angle |
|----------|-----------------|
| 1        | 0°              |
| 2        | 90°             |
| 3        | 270°            |
| 4        | 180°            |

- **Firing order:** 1-3-2-4
- **Firing intervals:** 270° – 180° – 90° – 180°

## 4. Valvetrain

| Parameter            | Value                |
|----------------------|----------------------|
| Configuration        | DOHC, 4 valves/cyl   |
| Intake valve Ø       | 24 mm (≈0.40 × bore) |
| Exhaust valve Ø      | 20 mm (≈0.32 × bore) |
| Included valve angle | 22° (narrow pent-roof)|
| Camshafts            | 2                    |

## 5. Performance verification

| Check                         | Value         | Comment |
|-------------------------------|---------------|---------|
| Specific output               | 220 hp/L      | Race-class, achievable at 18k rpm |
| BMEP @ torque peak            | 16.3 bar      | Aggressive NA tune |
| Power @ torque peak (11,500)  | 78 kW / 105 hp| Consistent with 110 hp @ ~14k |
| Mean piston speed @ redline   | 24.8 m/s      | Race territory (≈ MotoGP/F1 range) |
| Mean piston speed @ power peak | 19.3 m/s     | Comfortable |

These confirm the targets are mutually consistent and physically plausible for
a purpose-built, high-rpm race-style unit.

## 6. Coordinate convention (used by the NX journals)

```
X  → crankshaft axis   (cylinders spaced along +X)
Z  → cylinder bore axis (pistons travel along +Z, "up")
Y  → front / back of the engine
```
The crank centreline sits at **Z = 0**; the deck face is at **Z = 128.7 mm**.

## 7. Modelling scope & next steps

The NX journals build a dimensionally correct, **parametric master / packaging
model**: block, crossplane crank, pistons, rods, head, and cams in their
assembled positions. It is the right foundation for detailing:

- Combustion-chamber and port geometry (CFD-grade surfaces)
- Oil galleries, water jacket, head-bolt bosses, fasteners
- Edge blends / fillets and draft for casting
- Splitting into individual part files + a true NX assembly with mates
- FEA/MBD of the crank and rods at 18,000 rpm
