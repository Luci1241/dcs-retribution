from __future__ import annotations

from typing import TYPE_CHECKING

from game.ato import FlightType
from game.data.weapons import WeaponType

if TYPE_CHECKING:
    from game.ato.flight import Flight
    from game.ato.flightmember import FlightMember

OFFENSIVE_SPJ_FLIGHT_TYPES = frozenset(
    {
        FlightType.SEAD,
        FlightType.SEAD_ESCORT,
        FlightType.SEAD_SWEEP,
        FlightType.DEAD,
    }
)


def _has_ngj_pod(member: FlightMember) -> bool:
    loadout = getattr(member, "loadout", None)
    pylons = getattr(loadout, "pylons", None)
    if not isinstance(pylons, dict):
        return False
    for weapon in pylons.values():
        if weapon is None:
            continue
        clsid = str(getattr(weapon, "clsid", "") or "")
        name = str(getattr(weapon, "name", "") or "")
        if "249" in clsid or "249" in name:
            return True
    return False


def member_ew_capabilities(
    flight: Flight,
    member: FlightMember,
    ecm_required: bool,
) -> tuple[bool, bool, str]:
    """Return (can_defensive, can_offensive, pod_profile) for a flight member."""
    has_off_pod = bool(member.loadout.has_weapon_of_type(WeaponType.OFFENSIVE_JAMMER))
    has_off_builtin = bool(flight.squadron.aircraft.has_built_in_jamming)
    has_def_pod = bool(member.loadout.has_weapon_of_type(WeaponType.JAMMER))
    has_def_builtin = bool(flight.squadron.aircraft.has_built_in_ecm)
    has_any_ew = has_def_pod or has_def_builtin or has_off_pod or has_off_builtin

    can_defensive = (not ecm_required) or has_any_ew
    can_offensive = (
        (not ecm_required)
        or has_off_pod
        or has_off_builtin
        or (has_any_ew and flight.flight_type in OFFENSIVE_SPJ_FLIGHT_TYPES)
    )

    if has_off_pod and _has_ngj_pod(member):
        pod_profile = "NGJ"
    elif has_off_pod or has_off_builtin:
        pod_profile = "ALQ-99"
    else:
        pod_profile = "SPJ"

    return can_defensive, can_offensive, pod_profile
