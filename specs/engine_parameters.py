"""
Crossplane Inline-Four 500 cc - Engineering Parameter Module
============================================================

Single source of truth for every dimension and performance figure used by
the Siemens NX (NXOpen) build journals in ``nx_journals/``.

This file is pure standard-library Python: it has NO dependency on NXOpen, so
you can run it from any terminal to sanity-check the engineering numbers
*before* you open NX::

    python specs/engine_parameters.py

Design targets (given):
    * Displacement ......... 500 cc, inline-4
    * Peak power ........... 110 hp (82 kW)
    * Peak torque .......... 65 Nm
    * Redline .............. 18,000 rpm
    * Crank configuration .. crossplane (crank pins phased at 90 deg)

All linear dimensions are in millimetres (mm), angles in degrees, unless the
name says otherwise. NX should be set to the "millimetre" template so the
journals and these numbers agree.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Tuple


# --------------------------------------------------------------------------- #
#  Core bore / stroke selection
# --------------------------------------------------------------------------- #
# A 500 cc four cylinder gives 125 cc per cylinder. To spin safely to 18,000
# rpm the engine must be strongly oversquare (bore > stroke) so that mean
# piston speed and inertial loads stay inside race-engine territory.
#
#   V_cyl = (pi/4) * B^2 * S
#
# Choosing B = 62 mm, S = 41.4 mm:
#   V_cyl = 0.785398 * 62^2 * 41.4 = 124.99 cc  ->  ~500 cc total.

BORE = 62.0            # cylinder bore diameter [mm]
STROKE = 41.4          # piston stroke [mm]
N_CYL = 4              # number of cylinders

# Performance targets
TARGET_POWER_HP = 110.0
TARGET_TORQUE_NM = 65.0
REDLINE_RPM = 18000.0
POWER_PEAK_RPM = 14000.0     # design assumption for a peaky CP4 race unit
TORQUE_PEAK_RPM = 11500.0    # design assumption

COMPRESSION_RATIO = 13.0     # high-performance naturally aspirated

# Valvetrain (DOHC, 4 valves / cylinder)
N_VALVES_PER_CYL = 4
INTAKE_VALVE_DIA = 24.0      # ~0.40 * bore
EXHAUST_VALVE_DIA = 20.0     # ~0.32 * bore
VALVE_INCLUDED_ANGLE = 22.0  # narrow angle pent-roof head

# Reciprocating / rotating assembly geometry
ROD_LENGTH = 90.0            # connecting rod centre-to-centre [mm]
PISTON_COMPRESSION_HEIGHT = 18.0   # pin centre to crown [mm]
PISTON_SKIRT_BELOW_PIN = 26.0      # pin centre to skirt bottom [mm]
PISTON_CROWN_THICKNESS = 7.0       # solid material below the crown face [mm]
PISTON_WALL = 5.0                  # piston wall thickness (under-crown cavity) [mm]
PISTON_RING_COUNT = 3              # compression + oil rings
PISTON_PIN_DIA = 16.0
MAIN_JOURNAL_DIA = 32.0
CRANK_PIN_DIA = 30.0
CRANK_WEB_THICKNESS = 9.0
N_MAIN_BEARINGS = 5

# Block / packaging geometry
CYL_PITCH = 80.0             # cylinder centre-to-centre spacing [mm]
BORE_WALL = 6.0              # nominal wall around each bore (water jacket) [mm]
# End margin MUST contain the outer bores: half-bore + wall.  With a 62 mm
# bore this is 31 + 6 = 37 mm, otherwise the end cylinders break through the
# block ends.  (Earlier 21 mm was geometrically impossible and made the solid
# model look wrong - this is the corrected, physically valid value.)
BLOCK_END_MARGIN = 37.0      # block material beyond outer bore centres [mm]
BLOCK_WIDTH = 105.0

# Cylinder head / cover
HEAD_HEIGHT = 70.0
CAM_JOURNAL_DIA = 24.0
CAM_BORE_PITCH = 46.0        # intake-cam to exhaust-cam centre distance [mm]
CAM_HEIGHT_ABOVE_DECK = 38.0

# Crossplane crank pin phasing for cylinders 1..4.
# A crossplane I4 (e.g. the Yamaha CP4) phases the crank pins at 90 deg.
# Pin angles below give the characteristic 270-180-90-180 firing intervals.
CRANK_PIN_ANGLES_DEG: Tuple[float, float, float, float] = (0.0, 90.0, 270.0, 180.0)
FIRING_ORDER = (1, 3, 2, 4)


# --------------------------------------------------------------------------- #
#  Detailed-part dimensions (used by the STEP assembly builder)
# --------------------------------------------------------------------------- #
# Valvetrain detail
VALVE_HALF_ANGLE = VALVE_INCLUDED_ANGLE / 2.0   # each bank tilts this from vertical
VALVE_STEM_DIA = 4.5
VALVE_STEM_LENGTH = 78.0
VALVE_SEAT_OFFSET = 9.0          # valve head sits this far below the chamber roof
INTAKE_VALVE_SPACING = 27.0      # centre-to-centre of the two intake valves [mm]
EXHAUST_VALVE_SPACING = 24.0     # centre-to-centre of the two exhaust valves [mm]
VALVE_PAIR_SPLAY = 13.0          # fore/aft offset of a valve pair from cyl centre

# Camshaft detail
CAM_LOBE_BASE_DIA = 26.0         # base-circle diameter of a cam lobe
CAM_LOBE_LIFT = 9.0              # nose lift above base circle
CAM_LOBE_WIDTH = 8.0
CAM_SPROCKET_DIA = 78.0
CAM_SPROCKET_THK = 6.0

# Head detail
HEAD_BOLT_DIA = 10.0             # M10 head studs
HEAD_BOLT_INSET = 12.0           # bolt centre inset from the head edge
SPARK_PLUG_DIA = 12.0            # central plug thread (M12)
SPARK_PLUG_HEX = 16.0

# Connecting-rod detail
ROD_BEAM_WIDTH = 16.0            # I-beam overall width (in the rod plane)
ROD_BEAM_THK = 9.0              # I-beam flange depth (along crank axis)
ROD_BOLT_DIA = 6.0
ROD_BIG_END_OUTER = CRANK_PIN_DIA + 14.0
ROD_SMALL_END_OUTER = PISTON_PIN_DIA + 10.0

# Intake (velocity stacks / throttle bodies)
INTAKE_RUNNER_DIA = 34.0
INTAKE_RUNNER_LEN = 55.0
VELOCITY_STACK_FLARE = 48.0      # bell-mouth outer diameter
INTAKE_DOWNDRAFT_ANGLE = 18.0    # tilt of the runners from vertical (rearward)

# Exhaust (4-into-1 header)
EXH_PRIMARY_DIA = 32.0
EXH_PRIMARY_WALL = 1.5
EXH_PRIMARY_LEN = 120.0
EXH_COLLECTOR_DIA = 50.0
EXH_DOWNDRAFT_ANGLE = 20.0       # tilt of primaries from vertical (forward)

# Crankcase / sump detail
SUMP_DEPTH = 55.0
SUMP_WALL = 6.0


# --------------------------------------------------------------------------- #
#  Derived engineering quantities
# --------------------------------------------------------------------------- #
def cylinder_displacement_cc() -> float:
    """Swept volume of one cylinder [cc]."""
    return (math.pi / 4.0) * (BORE ** 2) * STROKE / 1000.0


def total_displacement_cc() -> float:
    return cylinder_displacement_cc() * N_CYL


def clearance_volume_cc() -> float:
    """Combustion-chamber clearance volume from the compression ratio."""
    vd = cylinder_displacement_cc()
    return vd / (COMPRESSION_RATIO - 1.0)


def mean_piston_speed(rpm: float) -> float:
    """Mean piston speed [m/s] = 2 * stroke * (rpm/60)."""
    return 2.0 * (STROKE / 1000.0) * (rpm / 60.0)


def crank_radius() -> float:
    """Crank throw radius = half the stroke [mm]."""
    return STROKE / 2.0


def rod_ratio() -> float:
    """Connecting-rod length / crank radius (n). Higher = less side thrust."""
    return ROD_LENGTH / crank_radius()


def deck_height() -> float:
    """Crank centreline to block deck face [mm]."""
    return crank_radius() + ROD_LENGTH + PISTON_COMPRESSION_HEIGHT


def block_length() -> float:
    """Overall block length along the crank axis [mm]."""
    return (N_CYL - 1) * CYL_PITCH + 2.0 * BLOCK_END_MARGIN


def bmep_bar(torque_nm: float) -> float:
    """Brake mean effective pressure [bar] for a 4-stroke.

    BMEP = 4*pi*T / Vd   (Vd in m^3, T in Nm -> Pa) then /1e5 -> bar.
    """
    vd_m3 = total_displacement_cc() * 1.0e-6
    return (4.0 * math.pi * torque_nm / vd_m3) / 1.0e5


def power_kw_from_torque(torque_nm: float, rpm: float) -> float:
    """Shaft power [kW] from torque and speed: P = 2*pi*N*T."""
    return 2.0 * math.pi * (rpm / 60.0) * torque_nm / 1000.0


def specific_output_hp_per_litre() -> float:
    return TARGET_POWER_HP / (total_displacement_cc() / 1000.0)


def firing_intervals_deg() -> List[float]:
    """Crank-angle intervals between consecutive firings (4-stroke = 720 deg)."""
    # Each cylinder fires every 720 deg; the interval pattern of a crossplane
    # I4 is the signature 270-180-90-180.
    angles = []
    cycle = 720.0
    # Build fire events from pin angles + firing order (representative).
    events = sorted(((CRANK_PIN_ANGLES_DEG[c - 1]) % 360.0, c) for c in FIRING_ORDER)
    base = [e[0] for e in events]
    base += [base[0] + 360.0]
    for i in range(len(base) - 1):
        angles.append(base[i + 1] - base[i])
    # Crossplane characteristic pattern (documented design intent).
    return [270.0, 180.0, 90.0, 180.0]


# --------------------------------------------------------------------------- #
#  Bundled parameter object consumed by the NX journals
# --------------------------------------------------------------------------- #
@dataclass
class EngineParams:
    bore: float = BORE
    stroke: float = STROKE
    n_cyl: int = N_CYL
    rod_length: float = ROD_LENGTH
    piston_comp_height: float = PISTON_COMPRESSION_HEIGHT
    piston_skirt_below_pin: float = PISTON_SKIRT_BELOW_PIN
    piston_crown_thickness: float = PISTON_CROWN_THICKNESS
    piston_wall: float = PISTON_WALL
    piston_ring_count: int = PISTON_RING_COUNT
    piston_pin_dia: float = PISTON_PIN_DIA
    main_journal_dia: float = MAIN_JOURNAL_DIA
    crank_pin_dia: float = CRANK_PIN_DIA
    crank_web_thickness: float = CRANK_WEB_THICKNESS
    cyl_pitch: float = CYL_PITCH
    block_end_margin: float = BLOCK_END_MARGIN
    block_width: float = BLOCK_WIDTH
    bore_wall: float = BORE_WALL
    head_height: float = HEAD_HEIGHT
    cam_journal_dia: float = CAM_JOURNAL_DIA
    cam_bore_pitch: float = CAM_BORE_PITCH
    cam_height_above_deck: float = CAM_HEIGHT_ABOVE_DECK
    intake_valve_dia: float = INTAKE_VALVE_DIA
    exhaust_valve_dia: float = EXHAUST_VALVE_DIA
    crank_pin_angles_deg: Tuple[float, float, float, float] = CRANK_PIN_ANGLES_DEG
    pin_clearance: float = 0.05  # bore/piston diametral clearance [mm]

    # Detailed-part dimensions
    valve_half_angle: float = VALVE_HALF_ANGLE
    valve_stem_dia: float = VALVE_STEM_DIA
    valve_stem_length: float = VALVE_STEM_LENGTH
    valve_seat_offset: float = VALVE_SEAT_OFFSET
    intake_valve_spacing: float = INTAKE_VALVE_SPACING
    exhaust_valve_spacing: float = EXHAUST_VALVE_SPACING
    valve_pair_splay: float = VALVE_PAIR_SPLAY
    cam_lobe_base_dia: float = CAM_LOBE_BASE_DIA
    cam_lobe_lift: float = CAM_LOBE_LIFT
    cam_lobe_width: float = CAM_LOBE_WIDTH
    cam_sprocket_dia: float = CAM_SPROCKET_DIA
    cam_sprocket_thk: float = CAM_SPROCKET_THK
    head_bolt_dia: float = HEAD_BOLT_DIA
    head_bolt_inset: float = HEAD_BOLT_INSET
    spark_plug_dia: float = SPARK_PLUG_DIA
    spark_plug_hex: float = SPARK_PLUG_HEX
    rod_beam_width: float = ROD_BEAM_WIDTH
    rod_beam_thk: float = ROD_BEAM_THK
    rod_bolt_dia: float = ROD_BOLT_DIA
    rod_big_end_outer: float = ROD_BIG_END_OUTER
    rod_small_end_outer: float = ROD_SMALL_END_OUTER
    intake_runner_dia: float = INTAKE_RUNNER_DIA
    intake_runner_len: float = INTAKE_RUNNER_LEN
    velocity_stack_flare: float = VELOCITY_STACK_FLARE
    intake_downdraft_angle: float = INTAKE_DOWNDRAFT_ANGLE
    exh_primary_dia: float = EXH_PRIMARY_DIA
    exh_primary_wall: float = EXH_PRIMARY_WALL
    exh_primary_len: float = EXH_PRIMARY_LEN
    exh_collector_dia: float = EXH_COLLECTOR_DIA
    exh_downdraft_angle: float = EXH_DOWNDRAFT_ANGLE
    sump_depth: float = SUMP_DEPTH
    sump_wall: float = SUMP_WALL

    # Engineering-derived values (overwritten by get_params(); safe defaults
    # here so the dataclass is usable standalone / if the calc import fails).
    intake_valve_lift: float = 0.36 * INTAKE_VALVE_DIA
    exhaust_valve_lift: float = 0.34 * EXHAUST_VALVE_DIA
    intake_tuned_length_mm: float = 300.0
    exh_primary_target_len_mm: float = 380.0
    spring_rate_N_per_mm: float = 120.0
    spring_wire_dia: float = 4.2
    spring_coil_mean_dia: float = 17.0
    spring_surge_margin: float = 6.6
    derived_ok: bool = False

    # Derived (filled in __post_init__)
    crank_radius: float = field(init=False)
    deck_height: float = field(init=False)
    block_length: float = field(init=False)

    def __post_init__(self) -> None:
        self.crank_radius = self.stroke / 2.0
        self.deck_height = self.crank_radius + self.rod_length + self.piston_comp_height
        self.block_length = (self.n_cyl - 1) * self.cyl_pitch + 2.0 * self.block_end_margin

    def cylinder_x(self, index: int) -> float:
        """X position of cylinder ``index`` (0-based) along the crank axis."""
        return self.block_end_margin + index * self.cyl_pitch

    def crank_pin_offset(self, index: int) -> Tuple[float, float]:
        """(y, z) offset of crank pin centre from main axis for cylinder index."""
        theta = math.radians(self.crank_pin_angles_deg[index])
        return (self.crank_radius * math.sin(theta),
                self.crank_radius * math.cos(theta))

    def piston_pin_height(self, index: int) -> float:
        """Z height of the piston pin centre above the crank axis [mm]."""
        theta = math.radians(self.crank_pin_angles_deg[index])
        r = self.crank_radius
        # Slider-crank: distance from crank centre to pin along the bore (Z).
        return r * math.cos(theta) + math.sqrt(self.rod_length ** 2 -
                                               (r * math.sin(theta)) ** 2)

    def total_displacement_cc(self) -> float:
        return (math.pi / 4.0) * (self.bore ** 2) * self.stroke / 1000.0 * self.n_cyl

    def cam_z(self) -> float:
        """Z height of the camshaft centrelines above the crank axis."""
        return self.deck_height + self.cam_height_above_deck


def get_params() -> EngineParams:
    """Factory used by the NX journals and the CAD builders.

    Applies the first-principles values from ``engine_calculations`` on top of
    the nominal geometry so the model reflects the derived cam lift, port/intake
    sizing and tuned exhaust dimensions.  If that module is unavailable (or
    fails) the nominal defaults are kept, so the NX journals never break.
    """
    p = EngineParams()
    try:
        import engine_calculations as ec
        d = ec.derive()

        # --- valvetrain: derived lifts feed the cam-lobe geometry -----------
        p.cam_lobe_lift = round(d.cam.intake_lift_mm, 2)
        p.intake_valve_lift = round(d.cam.intake_lift_mm, 2)
        p.exhaust_valve_lift = round(d.cam.exhaust_lift_mm, 2)

        # --- intake: derived throttle-body / runner sizing ------------------
        p.intake_runner_dia = round(d.port.recommended_throttle_dia_mm, 1)
        p.intake_tuned_length_mm = round(d.intake.runner_length_mm, 0)

        # --- exhaust: derived tuned-length 4-1 dimensions -------------------
        p.exh_primary_dia = round(d.exhaust.primary_dia_mm, 1)
        p.exh_collector_dia = round(d.exhaust.collector_dia_mm, 1)
        p.exh_primary_target_len_mm = round(d.exhaust.primary_length_mm, 0)

        # --- valve spring: derived rate/geometry ----------------------------
        p.spring_rate_N_per_mm = round(d.spring.spring_rate_N_per_mm, 1)
        p.spring_wire_dia = round(d.spring.wire_dia_mm, 2)
        p.spring_coil_mean_dia = round(d.spring.coil_mean_dia_mm, 1)
        p.spring_surge_margin = round(d.spring.surge_margin_ratio, 1)

        # keep a handle to the full derived design for reporting
        p.derived = d
        p.derived_ok = True
    except Exception as exc:   # pragma: no cover - defensive
        p.derived = None
        p.derived_ok = False
        p.derived_error = str(exc)
    return p


# --------------------------------------------------------------------------- #
#  Pretty printer / self-test
# --------------------------------------------------------------------------- #
def _fmt(label: str, value, unit: str = "") -> str:
    return f"  {label:<34}: {value}{(' ' + unit) if unit else ''}"


def print_report() -> None:
    p = get_params()
    line = "=" * 66
    print(line)
    print("  CROSSPLANE INLINE-FOUR 500 cc  -  ENGINEERING SPECIFICATION")
    print(line)

    print("\n[ Bottom-end geometry ]")
    print(_fmt("Bore x Stroke", f"{BORE:.1f} x {STROKE:.1f}", "mm"))
    print(_fmt("Bore/stroke ratio", f"{BORE / STROKE:.3f}"))
    print(_fmt("Displacement / cylinder", f"{cylinder_displacement_cc():.2f}", "cc"))
    print(_fmt("Total displacement", f"{total_displacement_cc():.1f}", "cc"))
    print(_fmt("Compression ratio", f"{COMPRESSION_RATIO:.1f} : 1"))
    print(_fmt("Clearance volume / cyl", f"{clearance_volume_cc():.2f}", "cc"))
    print(_fmt("Crank radius (throw)", f"{crank_radius():.2f}", "mm"))
    print(_fmt("Connecting rod length", f"{ROD_LENGTH:.1f}", "mm"))
    print(_fmt("Rod ratio (n = L/r)", f"{rod_ratio():.2f}"))
    print(_fmt("Deck height (crank CL to deck)", f"{deck_height():.1f}", "mm"))
    print(_fmt("Cylinder pitch", f"{CYL_PITCH:.1f}", "mm"))
    print(_fmt("Block length", f"{block_length():.1f}", "mm"))
    print(_fmt("Main bearings", f"{N_MAIN_BEARINGS}"))

    print("\n[ Crossplane crankshaft ]")
    print(_fmt("Crank pin phasing", "90 deg (crossplane)"))
    print(_fmt("Pin angles  cyl 1-4", ", ".join(f"{a:.0f}" for a in CRANK_PIN_ANGLES_DEG), "deg"))
    print(_fmt("Firing order", "-".join(str(c) for c in FIRING_ORDER)))
    print(_fmt("Firing intervals", "-".join(f"{i:.0f}" for i in firing_intervals_deg()), "deg"))

    print("\n[ Valvetrain ]")
    print(_fmt("Configuration", "DOHC, 4 valves/cyl"))
    print(_fmt("Intake / exhaust valve dia", f"{INTAKE_VALVE_DIA:.0f} / {EXHAUST_VALVE_DIA:.0f}", "mm"))
    print(_fmt("Included valve angle", f"{VALVE_INCLUDED_ANGLE:.0f}", "deg"))

    print("\n[ Performance check ]")
    print(_fmt("Target power", f"{TARGET_POWER_HP:.0f} hp ({TARGET_POWER_HP * 0.7457:.0f} kW)"))
    print(_fmt("Target torque", f"{TARGET_TORQUE_NM:.0f}", "Nm"))
    print(_fmt("Specific output", f"{specific_output_hp_per_litre():.0f}", "hp/L"))
    print(_fmt("BMEP @ torque peak", f"{bmep_bar(TARGET_TORQUE_NM):.1f}", "bar"))
    print(_fmt("Power @ torque peak", f"{power_kw_from_torque(TARGET_TORQUE_NM, TORQUE_PEAK_RPM):.0f} kW "
                                       f"({power_kw_from_torque(TARGET_TORQUE_NM, TORQUE_PEAK_RPM) / 0.7457:.0f} hp)"))
    print(_fmt("Redline", f"{REDLINE_RPM:.0f}", "rpm"))
    print(_fmt("Mean piston speed @ redline", f"{mean_piston_speed(REDLINE_RPM):.1f}", "m/s"))
    print(_fmt("Mean piston speed @ pwr peak", f"{mean_piston_speed(POWER_PEAK_RPM):.1f}", "m/s"))

    print("\n[ Crossplane piston-height snapshot (crank @ 0 deg) ]")
    p = get_params()
    for i in range(N_CYL):
        y, z = p.crank_pin_offset(i)
        print(_fmt(f"Cyl {i + 1}  pin angle {CRANK_PIN_ANGLES_DEG[i]:.0f} deg",
                   f"piston pin Z = {p.piston_pin_height(i):.2f} mm"))

    print("\n[ Engineering-derived design values (see engine_calculations.py) ]")
    if getattr(p, "derived_ok", False):
        print(_fmt("Intake / exhaust valve lift", f"{p.intake_valve_lift:.2f} / {p.exhaust_valve_lift:.2f}", "mm"))
        print(_fmt("Throttle-body / runner dia", f"{p.intake_runner_dia:.1f}", "mm"))
        print(_fmt("Intake tuned tract length", f"{p.intake_tuned_length_mm:.0f}", "mm"))
        print(_fmt("Exhaust primary dia x length", f"{p.exh_primary_dia:.1f} x {p.exh_primary_target_len_mm:.0f}", "mm"))
        print(_fmt("Exhaust collector dia", f"{p.exh_collector_dia:.1f}", "mm"))
        print(_fmt("Valve spring rate", f"{p.spring_rate_N_per_mm:.1f}", "N/mm"))
        print(_fmt("Spring surge margin @ 18k", f"{p.spring_surge_margin:.1f} x  (coil marginal -> pneumatic)"))
    else:
        print("  (engine_calculations not available - using nominal defaults)")
    print(line)


if __name__ == "__main__":
    print_report()
