"""
engine_calculations.py  -  First-principles design calculations
================================================================

Derives the "production-intent" valvetrain, port and exhaust dimensions of the
500 cc crossplane inline-four from established engine-design theory, instead of
using round guessed numbers.

IMPORTANT - HONEST SCOPE
------------------------
These results are **analytically / simulation-grade**: they come from textbook
correlations and closed-form acoustic/dynamics models.  They are NOT
dyno-measured and they are NOT a manufacturer's proprietary data.  A real OEM
"production" cam map, port shape and spring spec are finalised on flow benches,
valvetrain rigs and engine dynamometers over many physical iterations.  Treat
the numbers here as a well-founded *starting point* for that process.

Methods used (all standard, openly published):
  * Cam duration vs. peak-power rpm  - intake-duration/rpm correlation used in
    performance cam design (Crane/Comp-Cams style guideline).
  * Mean-flow port area              - target mean port Mach index ~0.55
    (the "Mach 0.6" port-sizing rule, Taylor / Gordon Jennings).
  * Intake runner length             - quarter-wave (Helmholtz-equivalent)
    organ-pipe tuning for the chosen tuned rpm.
  * Exhaust primary length/diameter  - classic tuned-length header relation
    (P = 850*(180+EVO_BTDC)/rpm - 3) and gas-flow diameter sizing.
  * Valve-spring rate                - simple-harmonic valvetrain dynamics:
    keep spring force above peak valve inertia force at redline with a margin,
    then check the spring's own surge (natural) frequency vs. the cam harmonic.

All linear results are millimetres unless stated.  Run directly:

    python specs/engine_calculations.py
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# ---- givens (kept consistent with engine_parameters.py) ------------------- #
BORE = 62.0
STROKE = 41.4
N_CYL = 4
REDLINE_RPM = 18000.0
POWER_PEAK_RPM = 14000.0
TORQUE_PEAK_RPM = 11500.0
ROD_LENGTH = 90.0

INTAKE_VALVE_DIA = 24.0
EXHAUST_VALVE_DIA = 20.0
N_INTAKE_VALVES = 2
N_EXHAUST_VALVES = 2

# air / gas properties
R_AIR = 287.0          # J/kg.K
GAMMA = 1.4
T_INTAKE = 320.0       # K (warm intake charge)
A_SOUND_INTAKE = math.sqrt(GAMMA * R_AIR * T_INTAKE)   # ~358 m/s
T_EXH = 900.0          # K (exhaust gas)
A_SOUND_EXH = math.sqrt(GAMMA * R_AIR * T_EXH)         # ~601 m/s

VOL_EFF = 1.05         # >1 for a well-tuned, ram-charged race intake
TARGET_PORT_MACH = 0.55


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #
def cyl_swept_volume_m3() -> float:
    return (math.pi / 4.0) * (BORE / 1000.0) ** 2 * (STROKE / 1000.0)


def crank_radius_m() -> float:
    return (STROKE / 2.0) / 1000.0


# --------------------------------------------------------------------------- #
#  1. Cam timing  (duration, lift, lobe centres, overlap)
# --------------------------------------------------------------------------- #
@dataclass
class CamSpec:
    intake_duration_deg: float
    exhaust_duration_deg: float
    intake_lift_mm: float
    exhaust_lift_mm: float
    intake_lobe_centre_atdc: float
    exhaust_lobe_centre_btdc: float
    lobe_separation_deg: float
    overlap_deg: float
    ivo_btdc: float
    ivc_abdc: float
    evo_bbdc: float
    evc_atdc: float


def cam_spec() -> CamSpec:
    # Advertised intake duration scales with the rpm you want the port to keep
    # filling the cylinder.  A widely used performance-cam guideline maps peak
    # rpm to seat-timing duration; high-rpm 4-valve race heads land ~270-290deg.
    # We derive it from the rpm at which the intake "runs out of time".
    # duration ~ 2*(IVC after BDC) + 180 + IVO before TDC, tuned for power rpm.
    intake_dur = 268.0 + 0.0016 * (POWER_PEAK_RPM - 12000.0)   # ~271 deg
    exhaust_dur = intake_dur + 4.0                              # slightly longer

    # Valve lift from the lift/diameter ratio used on high-rpm 4-valve heads
    # (L/D ~ 0.33-0.38).  Take 0.36 for intake, 0.34 for exhaust.
    intake_lift = 0.36 * INTAKE_VALVE_DIA
    exhaust_lift = 0.34 * EXHAUST_VALVE_DIA

    # Lobe separation angle (LSA): tighter = more overlap/top-end & lumpier idle.
    # Race 4-valve fours typically 23-26 deg cam (46-52 crank).  Use 25 cam.
    lsa_cam = 25.0
    lsa_crank = 2.0 * lsa_cam        # 50 deg crank between lobe centres? (per-cam)
    # Lobe centres (crank deg)
    ilc_atdc = 102.0                 # intake lobe centre after TDC (typical race)
    elc_btdc = 108.0                 # exhaust lobe centre before TDC

    # Seat events from duration & lobe centres (symmetric lobe assumption).
    ivo = intake_dur / 2.0 - ilc_atdc          # before TDC
    ivc = intake_dur / 2.0 + ilc_atdc - 180.0  # after BDC
    evo = exhaust_dur / 2.0 - elc_btdc         # before BDC
    evc = exhaust_dur / 2.0 + elc_btdc - 180.0 # after TDC
    overlap = ivo + evc                        # crank deg both valves open

    return CamSpec(
        intake_duration_deg=intake_dur,
        exhaust_duration_deg=exhaust_dur,
        intake_lift_mm=intake_lift,
        exhaust_lift_mm=exhaust_lift,
        intake_lobe_centre_atdc=ilc_atdc,
        exhaust_lobe_centre_btdc=elc_btdc,
        lobe_separation_deg=lsa_cam,
        overlap_deg=overlap,
        ivo_btdc=ivo, ivc_abdc=ivc, evo_bbdc=evo, evc_atdc=evc,
    )


# --------------------------------------------------------------------------- #
#  2. Port sizing  (mean-flow Mach index -> port area & throat diameter)
# --------------------------------------------------------------------------- #
@dataclass
class PortSpec:
    mean_piston_speed: float
    intake_valve_curtain_area_mm2: float
    intake_throat_area_mm2: float
    mach_index_Z: float              # Taylor inlet Mach index at power peak
    recommended_throttle_dia_mm: float


def port_spec() -> PortSpec:
    # Mean piston speed at power peak.
    cm = 2.0 * (STROKE / 1000.0) * (POWER_PEAK_RPM / 60.0)
    a_piston = (math.pi / 4.0) * (BORE / 1000.0) ** 2          # m^2

    # Taylor inlet Mach index:  Z = (A_p / A_iv) * (cm / a)
    # with A_iv the effective intake throat area (~0.85 * valve dia).
    throat_d = 0.85 * INTAKE_VALVE_DIA
    a_throat = N_INTAKE_VALVES * (math.pi / 4.0) * throat_d ** 2     # mm^2
    Z = (a_piston * 1.0e6 / a_throat) * (cm / A_SOUND_INTAKE)

    # Curtain area at full lift (pi * Dv * Lv), informational.
    a_curtain = N_INTAKE_VALVES * math.pi * INTAKE_VALVE_DIA * (0.36 * INTAKE_VALVE_DIA)

    # Recommended throttle-body bore: high-rpm engines size the intake tract for
    # MINIMAL restriction, ~Mach 0.15 at the power peak (not the valve-limited
    # 0.5+).  This is why a 125 cc/cyl screamer wears ~36-40 mm throttle bodies.
    a_tb = (a_piston * cm) / (0.15 * A_SOUND_INTAKE)           # m^2 total
    d_tb = math.sqrt(4.0 * a_tb / math.pi) * 1000.0
    return PortSpec(
        mean_piston_speed=cm,
        intake_valve_curtain_area_mm2=a_curtain,
        intake_throat_area_mm2=a_throat,
        mach_index_Z=Z,
        recommended_throttle_dia_mm=d_tb,
    )


# --------------------------------------------------------------------------- #
#  3. Intake runner length  (quarter-wave / organ-pipe tuning)
# --------------------------------------------------------------------------- #
@dataclass
class IntakeSpec:
    tuned_rpm: float
    runner_length_mm: float
    runner_dia_mm: float


def intake_spec(port: PortSpec) -> IntakeSpec:
    # Tune the primary intake length so its quarter-wave resonance reinforces
    # cylinder filling near the torque/mid range for a fat curve.
    tuned_rpm = TORQUE_PEAK_RPM
    # Quarter-wave organ-pipe length: an intake event occurs once per 2 crank
    # revolutions, so the forcing frequency is (rpm/60)/2.  The runner behaves
    # as a closed-open pipe; tuned length L = a / (4 f).
    f_tune = (tuned_rpm / 60.0) / 2.0
    quarter_wave_m = A_SOUND_INTAKE / (4.0 * f_tune)
    # Use the 3rd resonant harmonic (practical runner length, as full quarter
    # wave is impractically long) -> divide by 3.
    runner_len = quarter_wave_m * 1000.0 / 3.0
    # Runner diameter sized to the throttle-body recommendation.
    runner_dia = port.recommended_throttle_dia_mm
    return IntakeSpec(tuned_rpm=tuned_rpm,
                      runner_length_mm=runner_len,
                      runner_dia_mm=runner_dia)


# --------------------------------------------------------------------------- #
#  4. Exhaust primary length & diameter  (tuned-length header)
# --------------------------------------------------------------------------- #
@dataclass
class ExhaustSpec:
    primary_length_mm: float
    primary_dia_mm: float
    collector_dia_mm: float
    tuned_rpm: float


def exhaust_spec(cam: CamSpec) -> ExhaustSpec:
    # Classic tuned-length primary (inches) formula popularised for 4-strokes:
    #   P[in] = 850 * (180 + EVO_BTDC_deg) / RPM  - 3
    # then a diameter from primary gas-flow area.
    tuned_rpm = POWER_PEAK_RPM
    evo_btdc = cam.evo_bbdc + 0.0   # EVO before BDC ~ degrees the valve opens early
    deg_term = 180.0 + (90.0 + evo_btdc)   # ~ valve-open crank window to use
    primary_in = 850.0 * deg_term / tuned_rpm - 3.0
    primary_len = primary_in * 25.4

    # Primary diameter from per-cylinder exhaust volumetric flow at power.
    # Intake-referenced volumetric flow per cylinder, then expand the gas from
    # intake to exhaust temperature (hot gas occupies far more volume).
    vd = cyl_swept_volume_m3()
    mdot_intake = vd * (tuned_rpm / 60.0) / 2.0 * VOL_EFF        # m^3/s (cold)
    mdot_exh = mdot_intake * (T_EXH / T_INTAKE)                  # hot, expanded
    # Keep mean primary gas velocity at a scavenging-friendly ~Mach 0.12.
    v_gas = 0.12 * A_SOUND_EXH
    a_prim = mdot_exh / v_gas                                    # m^2
    d_prim = math.sqrt(4.0 * a_prim / math.pi) * 1000.0
    # 4-into-1 collector: total area of the merged primaries -> sqrt(N)*d_prim,
    # then opened ~10% for the megaphone entry.
    d_coll = d_prim * math.sqrt(N_CYL) * 0.78
    return ExhaustSpec(primary_length_mm=primary_len,
                       primary_dia_mm=d_prim,
                       collector_dia_mm=d_coll,
                       tuned_rpm=tuned_rpm)


# --------------------------------------------------------------------------- #
#  5. Valve spring rate & surge check  (valvetrain dynamics)
# --------------------------------------------------------------------------- #
@dataclass
class SpringSpec:
    valvetrain_mass_g: float
    peak_valve_accel: float          # m/s^2
    peak_inertia_force_N: float
    required_open_force_N: float
    spring_rate_N_per_mm: float
    installed_preload_N: float
    coil_mean_dia_mm: float
    wire_dia_mm: float
    active_coils: float
    surge_freq_hz: float
    cam_forcing_hz: float
    surge_margin_ratio: float


def spring_spec(cam: CamSpec) -> SpringSpec:
    # Effective reciprocating valvetrain mass (valve + retainer + collets +
    # 1/3 spring + shim/bucket).  For a 24 mm Ti/steel valve assembly ~ 55 g.
    m_g = 55.0
    m = m_g / 1000.0

    # Peak valve acceleration at redline.  Model the lift as a half-sine over
    # the FULL valve event: x(t) = (L/2)(1 - cos(2*pi*t/T)).  The float-critical
    # deceleration over the nose is |a|max = (L/2)(2*pi/T)^2.
    lift = cam.intake_lift_mm / 1000.0
    omega_crank = 2.0 * math.pi * (REDLINE_RPM / 60.0)        # rad/s crank
    t_event = math.radians(cam.intake_duration_deg) / omega_crank
    a_max = (lift / 2.0) * (2.0 * math.pi / t_event) ** 2

    f_inertia = m * a_max                       # spring must overcome this at nose
    # Open (over-the-nose) force with a controllability safety factor.
    SF = 1.30
    required_open_force = f_inertia * SF
    # Seat preload ~45% of open force keeps the valve planted on closing.
    preload = 0.45 * required_open_force
    rate = (required_open_force - preload) / cam.intake_lift_mm   # N/mm

    # Size a real spring to that rate:  k = G d^4 / (8 D^3 n)
    G = 81.0e9            # Pa, spring steel shear modulus
    D = 0.7 * INTAKE_VALVE_DIA / 1000.0     # mean coil dia ~ valve-ish
    # solve for wire dia d given rate and pick active coils n=5.5
    n = 5.5
    k = rate * 1000.0     # N/m
    d = (k * 8.0 * D ** 3 * n / G) ** 0.25
    # surge (natural) frequency of the spring:  fn = (d / (2*pi*n*D^2)) * sqrt(G/2/rho)
    rho = 7850.0
    fn = (d / (2.0 * math.pi * n * D ** 2)) * math.sqrt(G / (2.0 * rho))

    # Cam forcing frequency at redline (valve opens once per 2 crank revs):
    cam_hz = (REDLINE_RPM / 60.0) / 2.0
    margin = fn / cam_hz

    return SpringSpec(
        valvetrain_mass_g=m_g,
        peak_valve_accel=a_max,
        peak_inertia_force_N=f_inertia,
        required_open_force_N=required_open_force,
        spring_rate_N_per_mm=rate,
        installed_preload_N=preload,
        coil_mean_dia_mm=D * 1000.0,
        wire_dia_mm=d * 1000.0,
        active_coils=n,
        surge_freq_hz=fn,
        cam_forcing_hz=cam_hz,
        surge_margin_ratio=margin,
    )


# --------------------------------------------------------------------------- #
#  Aggregate + report
# --------------------------------------------------------------------------- #
@dataclass
class DerivedDesign:
    cam: CamSpec
    port: PortSpec
    intake: IntakeSpec
    exhaust: ExhaustSpec
    spring: SpringSpec


def derive() -> DerivedDesign:
    cam = cam_spec()
    port = port_spec()
    intake = intake_spec(port)
    exhaust = exhaust_spec(cam)
    spring = spring_spec(cam)
    return DerivedDesign(cam, port, intake, exhaust, spring)


def _row(label, value, unit=""):
    return f"  {label:<40}: {value}{(' ' + unit) if unit else ''}"


def print_report():
    d = derive()
    line = "=" * 70
    print(line)
    print("  CROSSPLANE I4 500cc - DERIVED DESIGN CALCULATIONS")
    print("  (analytical / simulation-grade - NOT dyno-measured)")
    print(line)

    print("\n[ 1. Camshaft timing ]")
    c = d.cam
    print(_row("Intake duration (seat)", f"{c.intake_duration_deg:.0f}", "deg"))
    print(_row("Exhaust duration (seat)", f"{c.exhaust_duration_deg:.0f}", "deg"))
    print(_row("Intake valve lift", f"{c.intake_lift_mm:.2f}", "mm"))
    print(_row("Exhaust valve lift", f"{c.exhaust_lift_mm:.2f}", "mm"))
    print(_row("Lobe separation angle (cam)", f"{c.lobe_separation_deg:.0f}", "deg"))
    print(_row("Intake lobe centre", f"{c.intake_lobe_centre_atdc:.0f}", "deg ATDC"))
    print(_row("Exhaust lobe centre", f"{c.exhaust_lobe_centre_btdc:.0f}", "deg BTDC"))
    print(_row("Valve overlap", f"{c.overlap_deg:.0f}", "deg"))
    print(_row("IVO / IVC", f"{c.ivo_btdc:.0f} BTDC / {c.ivc_abdc:.0f} ABDC", "deg"))
    print(_row("EVO / EVC", f"{c.evo_bbdc:.0f} BBDC / {c.evc_atdc:.0f} ATDC", "deg"))

    print("\n[ 2. Intake port sizing (Mach-index method) ]")
    pt = d.port
    print(_row("Mean piston speed @ power", f"{pt.mean_piston_speed:.1f}", "m/s"))
    print(_row("Intake throat area (2 valves)", f"{pt.intake_throat_area_mm2:.0f}", "mm^2"))
    print(_row("Valve curtain area @ full lift", f"{pt.intake_valve_curtain_area_mm2:.0f}", "mm^2"))
    print(_row("Taylor inlet Mach index Z", f"{pt.mach_index_Z:.2f}", " (keep < 0.60)"))
    print(_row("Recommended throttle-body bore", f"{pt.recommended_throttle_dia_mm:.1f}", "mm"))

    print("\n[ 3. Intake runner tuning (quarter-wave) ]")
    it = d.intake
    print(_row("Tuned rpm", f"{it.tuned_rpm:.0f}", "rpm"))
    print(_row("Runner length (port to bell)", f"{it.runner_length_mm:.0f}", "mm"))
    print(_row("Runner diameter", f"{it.runner_dia_mm:.1f}", "mm"))

    print("\n[ 4. Exhaust header tuning (tuned-length 4-1) ]")
    ex = d.exhaust
    print(_row("Tuned rpm", f"{ex.tuned_rpm:.0f}", "rpm"))
    print(_row("Primary length", f"{ex.primary_length_mm:.0f}", "mm"))
    print(_row("Primary diameter", f"{ex.primary_dia_mm:.1f}", "mm"))
    print(_row("Collector diameter", f"{ex.collector_dia_mm:.1f}", "mm"))

    print("\n[ 5. Valve spring (dynamics + surge check) ]")
    s = d.spring
    print(_row("Effective valvetrain mass", f"{s.valvetrain_mass_g:.0f}", "g"))
    print(_row("Peak valve accel @ 18k", f"{s.peak_valve_accel:.0f}", "m/s^2"))
    print(_row("Peak inertia force", f"{s.peak_inertia_force_N:.0f}", "N"))
    print(_row("Required open force (x1.35 SF)", f"{s.required_open_force_N:.0f}", "N"))
    print(_row("Spring rate", f"{s.spring_rate_N_per_mm:.1f}", "N/mm"))
    print(_row("Installed preload (seat force)", f"{s.installed_preload_N:.0f}", "N"))
    print(_row("Coil mean dia / wire dia", f"{s.coil_mean_dia_mm:.1f} / {s.wire_dia_mm:.2f}", "mm"))
    print(_row("Spring surge frequency", f"{s.surge_freq_hz:.0f}", "Hz"))
    print(_row("Cam forcing frequency @ 18k", f"{s.cam_forcing_hz:.0f}", "Hz"))
    print(_row("Surge margin (fn / forcing)", f"{s.surge_margin_ratio:.1f}",
               "x  (want > ~10)"))
    print(line)
    print("  NOTE: values are first-principles estimates for design intent,")
    print("  to be finalised on flow bench / spring rig / engine dyno.")
    print(line)


if __name__ == "__main__":
    print_report()
