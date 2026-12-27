from __future__ import annotations

from enum import Enum
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from game.dcs.aircrafttype import AircraftType
    from game.missiongenerator.missiondata import TankerInfo


class RefuelSystem(Enum):
    BOOM = "Boom"
    DROGUE = "Drogue"


# DCS unit type IDs for tankers by refueling delivery system.
_BOOM_TANKER_IDS: frozenset[str] = frozenset(
    {
        "KC-135",
        "KC_10_Extender",
    }
)

_DROGUE_TANKER_IDS: frozenset[str] = frozenset(
    {
        "KC135MPRS",
        "KC130",
        "KC130J",
        "KC_10_Extender_D",
        "IL-78M",
        "S-3B Tanker",
        "FA-18ET",
        "FA-18FT",
        "A6E",
    }
)

# DCS unit type IDs for receiver aircraft by refueling system.
_BOOM_RECEIVER_IDS: frozenset[str] = frozenset(
    {
        # F-16 family (including F-16V / F-16I / F-16D mods)
        "F-16C_50",
        "F-16C bl.50",
        "F-16C bl.52d",
        "F-16A",
        "F-16A MLU",
        "F-16I",
        "F-16D_50",
        "F-16D_50_NS",
        "F-16D_52",
        "F-16D_52_NS",
        "F-16D_Barak_30",
        "F-16D_Barak_40",
        # F-15 family (including F-15EX)
        "F-15C",
        "F-15E",
        "F-15ESE",
        "F-15EX",
        # Stealth / USAF fighters & attack
        "F-22A",
        "F-35A",
        "F_35A",
        "F-117A",
        "A-10A",
        "A-10C",
        "A-10C_2",
        "F-4E",
        "F-4E-45MC",
        "F-111C",
        # Heavy / USAF support
        "B-1B",
        "B-52H",
        "B_2A",
        "C-17A",
        "C-130J-30",
        "E-3A",
        "KC-135",
        "KC135MPRS",
        "KC_10_Extender",
        "KC_10_Extender_D",
    }
)

_DROGUE_RECEIVER_IDS: frozenset[str] = frozenset(
    {
        # USN / USMC tactical & support
        "FA-18C_hornet",
        "F/A-18A",
        "F/A-18C",
        "FA-18E",
        "FA-18F",
        "EA-18G",
        "FA-18ET",
        "FA-18FT",
        "F-14A",
        "F-14A-135-GR",
        "F-14A-135-GR-Early",
        "F-14B",
        "AV8BNA",
        "A-4E-C",
        "A6E",
        "S-3B",
        "S-3B Tanker",
        "E-2C",
        "E-2D",
        # European / NATO probe-and-drogue
        "M-2000C",
        "Mirage 2000-5",
        "Mirage-F1C-200",
        "Mirage-F1CT",
        "Mirage-F1CR",
        "Mirage-F1EQ",
        "Mirage-F1M-CE",
        "Mirage-F1M-EE",
        "Rafale_A_S",
        "Rafale_B",
        "Rafale_C",
        "Rafale_M",
        "Tornado_GR4",
        "Tornado_IDS",
        "Eurofighter",
        "JAS39Gripen",
        "JAS39Gripen_AG",
        # Eastern / PAC probe-and-drogue
        "JF-17",
        "Su-33",
        "Su-30SM",
        "Su-30SM-AG",
        "Su-30MKA",
        "Su-30MKI",
        "Su-30MKM",
        "Su-34",
        "Su-35S",
        "Su-35S-AG",
        "Su-24M",
        "Su-24MR",
        "MiG-31",
        "Tu-95MS",
        "Tu-160",
        "H-6J",
        "KJ-2000",
        "J-11A",
        "J-10A",
        "J-16",
        "J-20",
        # Probe-equipped helicopters
        "UH-60L",
        "MH-60R",
        "CH-53E",
    }
)


def tanker_refuel_system(aircraft: AircraftType) -> Optional[RefuelSystem]:
    """Return the refueling delivery system (Boom or Drogue) for a tanker type."""
    dcs_id = aircraft.dcs_unit_type.id
    if dcs_id in _BOOM_TANKER_IDS:
        return RefuelSystem.BOOM
    if dcs_id in _DROGUE_TANKER_IDS:
        return RefuelSystem.DROGUE

    lower = f"{dcs_id} {aircraft.variant_id}".lower()
    if any(
        tok in lower
        for tok in ("mprs", "drogue", "kc-130", "kc130", "s-3b", "il-78", "il78")
    ):
        return RefuelSystem.DROGUE
    if any(tok in lower for tok in ("boom", "kc-135", "kc135", "kc-10", "kc-46")):
        return RefuelSystem.BOOM
    return None


def receiver_refuel_system(aircraft: AircraftType) -> Optional[RefuelSystem]:
    """Return the refueling system required by a receiver aircraft, or None if unknown."""
    dcs_id = aircraft.dcs_unit_type.id
    if dcs_id in _BOOM_RECEIVER_IDS:
        return RefuelSystem.BOOM
    if dcs_id in _DROGUE_RECEIVER_IDS:
        return RefuelSystem.DROGUE

    lower = f"{dcs_id} {aircraft.variant_id}".lower()
    if any(tok in lower for tok in ("f-16", "f-15", "f-22", "a-10", "f-35a")):
        return RefuelSystem.BOOM
    if any(
        tok in lower
        for tok in (
            "f/a-18",
            "fa-18",
            "ea-18",
            "f-14",
            "av-8",
            "harrier",
            "mirage",
            "rafale",
            "gripen",
            "tornado",
            "eurofighter",
            "su-33",
            "su-30",
            "su-34",
            "su-35",
            "jf-17",
        )
    ):
        return RefuelSystem.DROGUE
    return None


def is_tanker_compatible(receiver: AircraftType, tanker: AircraftType) -> bool:
    """Return True if receiver can refuel from tanker (fail-open when unknown)."""
    rec_sys = receiver_refuel_system(receiver)
    tnk_sys = tanker_refuel_system(tanker)
    if rec_sys is None or tnk_sys is None:
        return True
    return rec_sys is tnk_sys


def is_tanker_info_compatible(receiver: AircraftType, tanker: TankerInfo) -> bool:
    """Return True if receiver can refuel from a TankerInfo entry."""
    rec_sys = receiver_refuel_system(receiver)
    tnk_sys = tanker.refuel_system
    if rec_sys is None or tnk_sys is None:
        return True
    return rec_sys is tnk_sys
