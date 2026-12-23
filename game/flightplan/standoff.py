"""Weapon-engagement-zone standoff helpers for ingress and SEAD search placement."""

from __future__ import annotations

import dataclasses
from typing import Iterator, Optional, TYPE_CHECKING

from dcs.mapping import Point

from game.ato.flightstate.completed import Completed
from game.ato.flighttype import FlightType
from game.data.weapons import Weapon, WeaponType
from game.utils import Distance, meters, nautical_miles

if TYPE_CHECKING:
    from game.ato.flight import Flight
    from game.ato.loadouts import Loadout
    from game.ato.package import Package
    from game.data.doctrine import Doctrine

_NON_ATTACK_TASKS = frozenset(
    {
        FlightType.BARCAP,
        FlightType.TARCAP,
        FlightType.ESCORT,
        FlightType.SWEEP,
        FlightType.INTERCEPTION,
        FlightType.AEWC,
        FlightType.REFUELING,
        FlightType.TRANSPORT,
        FlightType.FERRY,
        FlightType.AIR_ASSAULT,
        FlightType.RECOVERY,
        FlightType.PRETENSE_CARGO,
    }
)

_CRUISE_MISSILE_KEYWORDS = (
    "agm-158",
    "jassm",
    "lrasm",
    "agm-84e",
    "agm-84h",
    "agm-84k",
    "slam",
    "storm shadow",
    "scalp",
    "taurus",
    "kh-101",
    "kh-59",
    "kh-65",
)

_GLIDE_PGM_KEYWORDS = (
    "gbu-53",
    "sdb ii",
    "sdbii",
    "gbu-39",
    "gbu-62",
    "ljdam-er",
    "agm-154",
    "jsow",
)


def _iter_flight_weapons(flight: Flight) -> Iterator[Weapon]:
    """Yield every equipped Weapon across all members of ``flight``."""
    for member in flight.iter_members():
        loadout = member.loadout
        if loadout is None or not loadout.pylons:
            continue
        for weapon in loadout.pylons.values():
            if weapon is not None:
                yield weapon


def weapon_standoff_range(weapon: Weapon) -> Optional[Distance]:
    """Return practical high-altitude DCS standoff release distance for A-G stores.

    Long-range cruise missiles (>100 nm real range) are intentionally capped at 65 nm
    so package HOLD/JOIN/INGRESS geometry and TOT sync stay healthy on smaller maps.
    """
    try:
        name = weapon.name
    except KeyError:
        return None

    clsid = weapon.clsid.casefold()
    name_cf = name.casefold()
    if clsid.startswith("herc_ammo_") or name_cf.startswith("ammo "):
        return None

    text = f"{name_cf} {clsid}"

    if "{pobit_f16v_siaw}" in text or "siaw" in text or "agm-88j" in text:
        return nautical_miles(75)
    if "agm-88e" in text or "agm-88f" in text or "aargm" in text:
        return nautical_miles(60)
    if weapon.weapon_group.type is WeaponType.ARM:
        if "agm-122" in text or "sidearm" in text:
            return nautical_miles(10)
        if "agm-45" in text or "shrike" in text or "kh-25" in text:
            return nautical_miles(20)
        if "agm-78" in text:
            return nautical_miles(30)
        if (
            "agm-88" in text
            or "kh-31" in text
            or "kh-58" in text
            or "alarm" in text
            or "martel" in text
        ):
            return nautical_miles(45)
        return None

    if any(kw in text for kw in _CRUISE_MISSILE_KEYWORDS):
        return nautical_miles(65)

    if any(kw in text for kw in _GLIDE_PGM_KEYWORDS):
        return nautical_miles(35)

    return None


def is_standoff_eligible(flight_type: FlightType, is_helo: bool = False) -> bool:
    """Return True if a flight of this task/type can use ingress standoff."""
    return not is_helo and flight_type not in _NON_ATTACK_TASKS


def loadout_standoff_range(
    loadout: Optional[Loadout], flight_type: FlightType, is_helo: bool = False
) -> Optional[Distance]:
    """Return max standoff range across a single loadout for an attack flight."""
    if loadout is None or not loadout.pylons:
        return None
    if not is_standoff_eligible(flight_type, is_helo):
        return None
    best: Optional[Distance] = None
    for weapon in loadout.pylons.values():
        if weapon is None:
            continue
        rng = weapon_standoff_range(weapon)
        if rng is not None and (best is None or rng > best):
            best = rng
    return best


def flight_standoff_range(flight: Flight) -> Optional[Distance]:
    """Return max standoff range across a fixed-wing attack flight's loaded stores."""
    if not is_standoff_eligible(flight.flight_type, flight.is_helo):
        return None
    best: Optional[Distance] = None
    for weapon in _iter_flight_weapons(flight):
        rng = weapon_standoff_range(weapon)
        if rng is not None and (best is None or rng > best):
            best = rng
    return best


def flight_arm_standoff_range(flight: Flight) -> Optional[Distance]:
    """Return max standoff range across ARM weapons loaded on a fixed-wing attack flight."""
    if not is_standoff_eligible(flight.flight_type, flight.is_helo):
        return None
    best: Optional[Distance] = None
    for weapon in _iter_flight_weapons(flight):
        if weapon.weapon_group.type is not WeaponType.ARM:
            continue
        rng = weapon_standoff_range(weapon)
        if rng is not None and (best is None or rng > best):
            best = rng
    return best


def _is_flight_active_for_standoff(flight: Flight) -> bool:
    if not getattr(flight, "alive", True):
        return False
    state = getattr(flight, "state", None)
    if state is None:
        return True
    if getattr(state, "has_aborted", False):
        return False
    return not isinstance(state, Completed)


def package_standoff_setting(package: Package) -> tuple[Optional[Distance], bool]:
    """Return ``(distance, is_explicit)`` for the package's ingress standoff.

    Explicit user overrides on eligible active attack flights take precedence even
    in mixed packages (tightest override wins when multiple flights specify one).
    Otherwise falls back to auto weapon standoff when all active attack flights
    carry standoff stores.
    """
    explicit_overrides: list[Distance] = []
    for flight in package.flights:
        if not _is_flight_active_for_standoff(flight):
            continue
        if not is_standoff_eligible(flight.flight_type, flight.is_helo):
            continue
        override = getattr(flight, "ingress_standoff", None)
        if override is not None and override.meters > 0:
            explicit_overrides.append(override)
    if explicit_overrides:
        return min(explicit_overrides), True

    ranges: list[Distance] = []
    for flight in package.flights:
        if not _is_flight_active_for_standoff(flight):
            continue
        if flight.flight_type in _NON_ATTACK_TASKS:
            continue
        rng = flight_standoff_range(flight)
        if rng is None:
            return None, False
        ranges.append(rng)
    if not ranges:
        return None, False
    return min(ranges), False


def package_standoff_distance(package: Package) -> Optional[Distance]:
    """Return the package ingress standoff distance if all attack flights are standoff."""
    return package_standoff_setting(package)[0]


def effective_ingress_doctrine(
    package: Package, origin: Point, doctrine: Doctrine
) -> Doctrine:
    """Expand or override IP min/max ingress distances for standoff packages safely."""
    desired, is_explicit = package_standoff_setting(package)
    if desired is None:
        return doctrine

    home_to_target = meters(origin.distance_to_point(package.target.position))
    if is_explicit:
        max_allowed = min(
            meters(home_to_target.meters - nautical_miles(15).meters),
            meters(home_to_target.meters * 0.75),
        )
        if max_allowed < nautical_miles(10):
            return doctrine
        max_dist = max(nautical_miles(10), min(desired, max_allowed))
        min_dist = max(
            nautical_miles(5),
            min(
                meters(max_dist.meters - nautical_miles(5).meters),
                meters(max_dist.meters * 0.85),
            ),
        )
        return dataclasses.replace(
            doctrine,
            min_ingress_distance=min_dist,
            max_ingress_distance=max_dist,
        )

    if home_to_target <= nautical_miles(60):
        return doctrine

    strike_targets = getattr(package.target, "strike_targets", ())
    target_threat = max((u.threat_range for u in strike_targets), default=meters(0))

    max_dist = min(desired, meters(home_to_target.meters * 0.55))
    if (
        max_dist <= doctrine.max_ingress_distance
        and target_threat + nautical_miles(10) <= doctrine.min_ingress_distance
    ):
        return doctrine

    min_dist = min(
        meters(max_dist.meters - nautical_miles(5).meters),
        max(
            doctrine.min_ingress_distance,
            meters(target_threat.meters + nautical_miles(10).meters),
            meters(max_dist.meters * 0.75),
        ),
    )
    if min_dist < doctrine.min_ingress_distance:
        return doctrine
    if max_dist < meters(min_dist.meters + nautical_miles(5).meters):
        return doctrine

    return dataclasses.replace(
        doctrine,
        min_ingress_distance=min_dist,
        max_ingress_distance=max_dist,
    )
