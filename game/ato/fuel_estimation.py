from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from game.data.weapons import Weapon
from game.missiongenerator.aircraft.bingoestimator import BingoEstimator
from game.utils import KG_TO_LBS, LBS_TO_KG, mps

if TYPE_CHECKING:
    from game.ato.flight import Flight
    from game.ato.flightmember import FlightMember

# Approximate (empty_weight_kg, mtow_kg) lookup by DCS unit type id.
# Kept outside AircraftType so no pickled save schema changes are needed.
AIRCRAFT_WEIGHT_PROFILES_KG: dict[str, tuple[float, float]] = {
    "A-10A": (11321.0, 22680.0),
    "A-10C": (11321.0, 22680.0),
    "A-10C_2": (11321.0, 22680.0),
    "A-4E-C": (4750.0, 11113.0),
    "AH-64D_BLK_II": (5165.0, 10433.0),
    "AV8BNA": (6340.0, 14061.0),
    "EA-18G": (15011.0, 29964.0),
    "F-14A-135-GR": (18190.0, 33724.0),
    "F-14A-135-GR-Early": (18190.0, 33724.0),
    "F-14B": (18951.0, 33724.0),
    "F-15C": (12700.0, 30845.0),
    "F-15ESE": (14300.0, 36741.0),
    "F15EX": (14515.0, 36741.0),
    "F15EX_CFT": (15500.0, 36741.0),
    "F-16C_50": (8570.0, 19187.0),
    "F-22A": (19700.0, 38000.0),
    "F-4E-45MC": (13757.0, 28030.0),
    "FA-18C_hornet": (10433.0, 23541.0),
    "FA-18E": (14552.0, 29937.0),
    "FA-18F": (14552.0, 29937.0),
    "JF-17": (6586.0, 12700.0),
    "M-2000C": (7500.0, 17000.0),
}

_GAL_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:gal|gallon)", re.IGNORECASE)
_LIT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:l\b|liter|litre)", re.IGNORECASE)
_KG_FUEL_RE = re.compile(r"(\d+(?:\.\d+)?)\s*kg\s*fuel", re.IGNORECASE)
_TANK_NAME_KEYWORDS = (
    "fuel tank",
    "drop tank",
    "external-tank",
    "ptb",
    "fpu-8a",
    "fpu-12",
)


def _weapon_weight_kg(weapon: Optional[Weapon]) -> float:
    if weapon is None:
        return 0.0
    try:
        data = weapon.pydcs_data
        raw = data.get("weight", 0.0)
        weight = float(raw) if raw is not None else 0.0
        return max(0.0, weight)
    except (KeyError, TypeError, ValueError, AttributeError):
        return 0.0


def is_fuel_tank(weapon: Optional[Weapon]) -> bool:
    if weapon is None:
        return False
    name_lower = weapon.name.lower()
    if "(empty)" in name_lower:
        return False
    return any(kw in name_lower for kw in _TANK_NAME_KEYWORDS)


def estimate_external_fuel_kg(weapon: Optional[Weapon]) -> float:
    """Estimate fuel mass (kg) carried inside an external fuel tank store."""
    if weapon is None or not is_fuel_tank(weapon):
        return 0.0

    store_weight_kg = _weapon_weight_kg(weapon)
    name = weapon.name

    estimated: Optional[float] = None
    if (match := _KG_FUEL_RE.search(name)) is not None:
        estimated = float(match.group(1))
    elif (match := _GAL_RE.search(name)) is not None:
        # JP-8 / Jet-A density ~ 6.7 lbs/gal = 3.04 kg/gal
        estimated = float(match.group(1)) * 3.04
    elif (match := _LIT_RE.search(name)) is not None:
        estimated = float(match.group(1)) * 0.80

    if estimated is not None:
        if store_weight_kg > 0:
            return min(estimated, store_weight_kg * 0.90)
        return max(0.0, estimated)

    if store_weight_kg > 0:
        return store_weight_kg * 0.88
    return 0.0


@dataclass(frozen=True)
class PayloadFuelSummary:
    internal_fuel_kg: float
    max_internal_fuel_kg: float
    external_fuel_kg: float
    total_fuel_kg: float
    stores_weight_kg: float
    empty_weight_kg: Optional[float]
    mtow_kg: Optional[float]
    gross_weight_kg: Optional[float]
    is_overweight: bool
    overweight_kg: float
    has_fuel_profile: bool
    estimated_range_nm: Optional[float]
    estimated_combat_radius_nm: Optional[float]
    estimated_endurance_minutes: Optional[float]
    bingo_lbs: Optional[int]
    joker_lbs: Optional[int]
    is_fuel_short: bool

    @property
    def internal_fuel_lbs(self) -> float:
        return self.internal_fuel_kg * KG_TO_LBS

    @property
    def external_fuel_lbs(self) -> float:
        return self.external_fuel_kg * KG_TO_LBS

    @property
    def total_fuel_lbs(self) -> float:
        return self.total_fuel_kg * KG_TO_LBS

    @property
    def stores_weight_lbs(self) -> float:
        return self.stores_weight_kg * KG_TO_LBS

    @property
    def gross_weight_lbs(self) -> Optional[float]:
        return (
            None if self.gross_weight_kg is None else self.gross_weight_kg * KG_TO_LBS
        )

    @property
    def mtow_lbs(self) -> Optional[float]:
        return None if self.mtow_kg is None else self.mtow_kg * KG_TO_LBS

    @property
    def overweight_lbs(self) -> float:
        return self.overweight_kg * KG_TO_LBS


def _cruise_speed_kts(flight: Flight) -> float:
    patrol_speed = flight.unit_type.patrol_speed
    if patrol_speed is not None and patrol_speed.knots > 0:
        return float(patrol_speed.knots)

    try:
        fp_speed = getattr(flight.flight_plan, "best_flight_formation_speed", None)
        if fp_speed is not None and fp_speed.knots > 0:
            return float(fp_speed.knots)
    except Exception:
        pass

    max_speed_kph = getattr(flight.unit_type.dcs_unit_type, "max_speed", 0.0) or 0.0
    if max_speed_kph > 0:
        return float(mps(max_speed_kph / 3.6).knots) * 0.65
    return 0.0


def compute_payload_fuel_summary(
    flight: Flight, member: FlightMember
) -> PayloadFuelSummary:
    """Compute live fuel, weight, MTOW, range, endurance, and bingo estimates."""
    unit_type = flight.unit_type
    dcs_unit = unit_type.dcs_unit_type

    max_internal_fuel_kg = max(0.0, float(getattr(dcs_unit, "fuel_max", 0.0) or 0.0))
    internal_fuel_kg = max(0.0, float(getattr(flight, "fuel", 0.0) or 0.0))

    external_fuel_kg = 0.0
    stores_weight_kg = 0.0
    pylons = getattr(getattr(member, "loadout", None), "pylons", {}) or {}
    for weapon in pylons.values():
        if weapon is None:
            continue
        stores_weight_kg += _weapon_weight_kg(weapon)
        external_fuel_kg += estimate_external_fuel_kg(weapon)

    total_fuel_kg = internal_fuel_kg + external_fuel_kg
    total_fuel_lbs = total_fuel_kg * KG_TO_LBS

    weights = AIRCRAFT_WEIGHT_PROFILES_KG.get(dcs_unit.id)
    if weights is not None:
        empty_weight_kg, mtow_kg = weights
        # Note: external fuel tank `weight` in pydcs already includes shell + fuel.
        gross_val = empty_weight_kg + internal_fuel_kg + stores_weight_kg
        gross_weight_kg: Optional[float] = gross_val
        overweight_kg = max(0.0, gross_val - mtow_kg)
        is_overweight = overweight_kg > 0.5
    else:
        empty_weight_kg = None
        mtow_kg = None
        gross_weight_kg = None
        overweight_kg = 0.0
        is_overweight = False

    fc = unit_type.fuel_consumption
    has_fuel_profile = fc is not None
    estimated_range_nm: Optional[float] = None
    estimated_combat_radius_nm: Optional[float] = None
    estimated_endurance_minutes: Optional[float] = None

    if fc is not None:
        usable_lbs = max(0.0, total_fuel_lbs - fc.taxi - fc.min_safe)
        if fc.cruise > 0:
            estimated_range_nm = usable_lbs / fc.cruise
            speed_kts = _cruise_speed_kts(flight)
            if speed_kts > 0:
                estimated_endurance_minutes = (estimated_range_nm / speed_kts) * 60.0
        combined_ppm = fc.cruise + fc.combat
        if combined_ppm > 0:
            estimated_combat_radius_nm = usable_lbs / combined_ppm

    bingo_lbs: Optional[int] = None
    joker_lbs: Optional[int] = None
    try:
        waypoints = flight.flight_plan.waypoints
        if waypoints:
            estimator = BingoEstimator(
                fuel_consumption=fc,
                arrival=flight.arrival.position,
                divert=flight.divert.position if flight.divert is not None else None,
                waypoints=waypoints,
            )
            bingo_lbs = estimator.estimate_bingo()
            joker_lbs = estimator.estimate_joker()
    except Exception:
        bingo_lbs = None
        joker_lbs = None

    is_fuel_short = bingo_lbs is not None and total_fuel_lbs < bingo_lbs

    return PayloadFuelSummary(
        internal_fuel_kg=internal_fuel_kg,
        max_internal_fuel_kg=max_internal_fuel_kg,
        external_fuel_kg=external_fuel_kg,
        total_fuel_kg=total_fuel_kg,
        stores_weight_kg=stores_weight_kg,
        empty_weight_kg=empty_weight_kg,
        mtow_kg=mtow_kg,
        gross_weight_kg=gross_weight_kg,
        is_overweight=is_overweight,
        overweight_kg=overweight_kg,
        has_fuel_profile=has_fuel_profile,
        estimated_range_nm=estimated_range_nm,
        estimated_combat_radius_nm=estimated_combat_radius_nm,
        estimated_endurance_minutes=estimated_endurance_minutes,
        bingo_lbs=bingo_lbs,
        joker_lbs=joker_lbs,
        is_fuel_short=is_fuel_short,
    )


def format_fuel_mass(kg_value: float, use_lbs: bool) -> str:
    if use_lbs:
        return f"{round(kg_value * KG_TO_LBS):,} lbs"
    return f"{round(kg_value):,} kg"


def format_endurance(minutes: Optional[float]) -> str:
    if minutes is None or minutes < 0:
        return "N/A"
    total_min = int(round(minutes))
    hours, mins = divmod(total_min, 60)
    if hours > 0:
        return f"{hours}h {mins:02d}m"
    return f"{mins}m"


def lbs_to_kg_value(lbs: float) -> float:
    return lbs * LBS_TO_KG
