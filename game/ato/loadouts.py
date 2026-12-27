from __future__ import annotations

import copy
import datetime
import logging
from collections.abc import Iterable
from typing import Iterator, Optional, TYPE_CHECKING, Type, Dict, Any

from dcs.planes import FA_18C_hornet, F_16C_50
from dcs.unittype import FlyingType

from game.ato.flighttype import FlightType
from game.data.weapons import Pylon, Weapon, WeaponType
from game.dcs.aircrafttype import AircraftType
from game.factions.faction import Faction
from game.persistency import prefer_liberation_payloads
from pydcs_extensions.ch_aim174b import (
    CH_AIM174B_CHEEK_CLSID,
    CH_AIM174B_DISALLOWED_CHEEK_STATIONS,
    is_ch_aim174b_active,
)
from pydcs_extensions.f16v_pobit import POBIT_WEAPON_CLSIDS, is_f16v_pobit_active

if TYPE_CHECKING:
    from .flight import Flight
    from game.theater import MissionTarget


class Loadout:
    def __init__(
        self,
        name: str,
        pylons: Dict[int, Optional[Weapon]],
        date: Optional[datetime.date],
        is_custom: bool = False,
        pylon_settings: Optional[Dict[int, Dict[str, Any]]] = None,
    ) -> None:
        self.name = name
        # We clear unused pylon entries on initialization, but UI actions can still
        # cause a pylon to be emptied, so make the optional type explicit.
        self.pylons: Dict[int, Optional[Weapon]] = {
            k: v for k, v in pylons.items() if v is not None
        }
        self.date = date
        self.is_custom = is_custom
        # Store weapon settings per pylon (pylon_number -> settings_dict)
        self.pylon_settings: Dict[int, Dict[str, Any]] = pylon_settings or {}

    def __setstate__(self, state: Dict[str, Any]) -> None:
        """Handle loading from old save files that don't have pylon_settings."""
        # Ensure pylon_settings exists for backwards compatibility
        if "pylon_settings" not in state:
            state["pylon_settings"] = {}
        # Drop weapons that no longer exist (e.g. removed by a mod update), since
        # they can't be equipped.
        pylons = state.get("pylons", {})
        for number, weapon in list(pylons.items()):
            if weapon is not None and not weapon.is_known:
                logging.warning(
                    f"Removing unknown weapon {weapon.clsid} from pylon {number} of "
                    f"loadout {state.get('name')}"
                )
                del pylons[number]
                state["pylon_settings"].pop(number, None)
        self.__dict__.update(state)

    def derive_custom(self, name: str) -> Loadout:
        return Loadout(
            name,
            self.pylons,
            self.date,
            is_custom=True,
            pylon_settings=self.pylon_settings.copy(),
        )

    def clone(self) -> Loadout:
        return Loadout(
            self.name,
            dict(self.pylons),
            copy.deepcopy(self.date),
            self.is_custom,
            copy.deepcopy(self.pylon_settings),
        )

    def has_weapon_of_type(self, weapon_type: WeaponType) -> bool:
        for weapon in self.pylons.values():
            if weapon is not None and weapon.weapon_group.type is weapon_type:
                return True
        return False

    @staticmethod
    def _fallback_for(
        weapon: Weapon,
        pylon: Pylon,
        date: datetime.date,
        faction: Faction,
        skip_types: Optional[Iterable[WeaponType]] = None,
    ) -> Optional[Weapon]:
        if skip_types is None:
            skip_types = set()
        for fallback in weapon.fallbacks:
            if not pylon.can_equip(fallback):
                continue
            if not fallback.available_on(date, faction):
                continue
            if fallback.weapon_group.type in skip_types:
                continue
            return fallback
        return None

    def degrade_for_date(
        self,
        unit_type: AircraftType,
        date: datetime.date,
        faction: Faction,
        target: Optional["MissionTarget"] = None,
    ) -> Loadout:
        if self.date is not None and self.date <= date:
            return Loadout(
                self.name,
                self.pylons,
                self.date,
                self.is_custom,
                pylon_settings=self.pylon_settings.copy(),
            )

        new_pylons = dict(self.pylons)
        new_settings = self.pylon_settings.copy()
        for pylon_number, weapon in self.pylons.items():
            if weapon is None:
                del new_pylons[pylon_number]
                new_settings.pop(pylon_number, None)
                continue
            if not weapon.available_on(date, faction):
                pylon = Pylon.for_aircraft(unit_type, pylon_number)
                fallback = self._fallback_for(weapon, pylon, date, faction)
                if fallback is None:
                    del new_pylons[pylon_number]
                    new_settings.pop(pylon_number, None)
                else:
                    new_pylons[pylon_number] = fallback
                    new_settings.pop(pylon_number, None)
        loadout = Loadout(
            self.name,
            new_pylons,
            date,
            self.is_custom,
            pylon_settings=new_settings,
        )
        # If this is not a custom loadout, we should replace any LGBs with iron bombs if
        # the loadout lost its TGP.
        #
        # If the loadout was chosen explicitly by the user, assume they know what
        # they're doing. They may be coordinating buddy-lase.
        if not loadout.is_custom:
            loadout.replace_lgbs_if_no_tgp(unit_type, date, faction)

        # Apply target-based weapon settings to the degraded loadout if a target is provided
        if target is not None:
            loadout.apply_target_overrides(target)

        return loadout

    def replace_lgbs_if_no_tgp(
        self, unit_type: AircraftType, date: datetime.date, faction: Faction
    ) -> None:
        if self.has_weapon_of_type(WeaponType.TGP):
            return

        if unit_type.has_built_in_target_pod:
            return

        new_pylons = dict(self.pylons)
        for pylon_number, weapon in self.pylons.items():
            if weapon is not None and weapon.weapon_group.type is WeaponType.LGB:
                pylon = Pylon.for_aircraft(unit_type, pylon_number)
                fallback = self._fallback_for(
                    weapon, pylon, date, faction, skip_types={WeaponType.LGB}
                )
                if fallback is None:
                    del new_pylons[pylon_number]
                    self.pylon_settings.pop(pylon_number, None)
                else:
                    new_pylons[pylon_number] = fallback
                    self.pylon_settings.pop(pylon_number, None)
        self.pylons = new_pylons

    def apply_target_overrides(self, target: "MissionTarget") -> None:
        """Apply target-based weapon setting overrides to this loadout.

        This applies weapon-specific settings defined in the weapon YAML files
        for the given target type to all weapons in this loadout.
        """
        # Convert loadout to pydcs payload format for reuse of adjust_payload_for_target
        payload = [
            (pylon_num, {"clsid": weapon.clsid, "settings": {}})
            for pylon_num, weapon in self.pylons.items()
            if weapon is not None
        ]

        # Use the existing method to apply target-based settings
        adjusted_payload = self.adjust_payload_for_target(payload, target)

        # Extract the updated settings and apply them to our loadout
        for pylon_number, pylon_data in adjusted_payload:
            if "settings" in pylon_data and pylon_data["settings"]:
                self.pylon_settings[pylon_number] = pylon_data["settings"]

    @classmethod
    def iter_for(cls, flight: Flight) -> Iterator[Loadout]:
        return cls.iter_for_aircraft(flight.unit_type)

    @classmethod
    def iter_for_aircraft(cls, aircraft: AircraftType) -> Iterator[Loadout]:
        # Dict of payload ID (numeric) to:
        #
        # {
        #   "name": The name the user set in the ME
        #   "pylons": List (as a dict) of dicts of:
        #       {"CLSID": class ID, "num": pylon number}
        #   "tasks": List (as a dict) of task IDs the payload is used by.
        # }
        payloads = aircraft.dcs_unit_type.load_payloads()
        for payload in payloads.values():
            if (
                aircraft.dcs_unit_type is FA_18C_hornet
                and not is_ch_aim174b_active()
                and payload["name"].endswith(" (AIM-174B)")
            ):
                continue
            if (
                aircraft.dcs_unit_type is F_16C_50
                and not is_f16v_pobit_active()
                and payload["name"].endswith((" (PoBit)", " (PoBit AI)"))
            ):
                continue
            if not cls.valid_payload(payload["pylons"], aircraft.dcs_unit_type):
                msg = f'Incompatible loadout for {aircraft} skipped: {payload["name"]}'
                logging.warning(msg)
                continue
            name = payload["name"]
            pylons = payload["pylons"]
            try:
                yield Loadout(
                    name,
                    {p["num"]: Weapon.with_clsid(p["CLSID"]) for p in pylons.values()},
                    date=None,
                    pylon_settings={
                        p["num"]: p.get("settings", {}) for p in pylons.values()
                    },
                )
            except KeyError:
                # invalid loadout
                continue

    @staticmethod
    def valid_payload(
        pylons: Dict[int, Dict[str, Any]],
        dcs_unit_type: Optional[Type[FlyingType]] = None,
    ) -> bool:
        pobit_active = is_f16v_pobit_active()
        aim174b_active = is_ch_aim174b_active()
        for key, p in pylons.items():
            # An empty pylon is a pylon carrying nothing, not an unknown store.
            # Treating it as invalid threw away whole payloads: the Tornado IDS
            # "STRIKE" fit leaves stations 5-8 free, so the aircraft was planned
            # with no loadout at all rather than with its GBU-16s.
            clsid = p["CLSID"]
            if not clsid:
                continue
            weapon = Weapon.with_clsid(clsid)
            if weapon is None:
                return False
            if not pobit_active and clsid in POBIT_WEAPON_CLSIDS:
                return False
            if dcs_unit_type is not None:
                p_num = p.get("num", key)
                if (
                    dcs_unit_type is FA_18C_hornet
                    and aim174b_active
                    and clsid == CH_AIM174B_CHEEK_CLSID
                    and p_num in CH_AIM174B_DISALLOWED_CHEEK_STATIONS
                ):
                    return False
                pylon_ok = p_num in dcs_unit_type.pylons and Pylon.for_dcs_type(
                    dcs_unit_type, p_num
                ).can_equip(weapon)
                if not pylon_ok:
                    if dcs_unit_type.__module__.startswith("dcs."):
                        return False
                    logging.debug(
                        "Modded aircraft %s pylon %s does not list store %s; keeping payload",
                        dcs_unit_type.id,
                        p_num,
                        clsid,
                    )
        return True

    @classmethod
    def default_loadout_names_for(
        cls,
        task: FlightType,
        dcs_unit_type: Optional[Type[FlyingType]] = None,
        *,
        for_player: bool = True,
    ) -> Iterator[str]:
        # This is a list of mappings from the FlightType of a Flight to the type of
        # payload defined in the resources/payloads/UNIT_TYPE.lua file. A Flight has no
        # concept of a PyDCS task, so COMMON_OVERRIDE cannot be used here. This is used
        # in the payload editor, for setting the default loadout of an object. The left
        # element is the FlightType name, and the right element is a tuple containing
        # what is used in the lua file. Some aircraft differ from the standard loadout
        # names, so those have been included here too. The priority goes from first to
        # last - the first element in the tuple will be tried first, then the second,
        # etc.
        loadout_names = {
            t: (
                [f"Liberation {t.value}", f"Retribution {t.value}"]
                if prefer_liberation_payloads()
                else [f"Retribution {t.value}", f"Liberation {t.value}"]
            )
            for t in FlightType
        }
        legacy_names = {
            FlightType.TARCAP: (
                "CAP HEAVY",
                "CAP",
                "Retribution BARCAP",
                "Liberation BARCAP",
            ),
            FlightType.BARCAP: (
                "CAP HEAVY",
                "CAP",
                "Retribution TARCAP",
                "Liberation TARCAP",
            ),
            FlightType.CAS: ("CAS MAVERICK F", "CAS"),
            FlightType.STRIKE: ("STRIKE",),
            FlightType.ANTISHIP: ("ANTISHIP",),
            FlightType.DEAD: ("DEAD",),
            FlightType.SEAD: ("SEAD",),
            FlightType.BAI: ("BAI",),
            FlightType.OCA_RUNWAY: ("RUNWAY_ATTACK", "RUNWAY_STRIKE"),
            FlightType.OCA_AIRCRAFT: ("OCA",),
        }
        for flight_type, names in legacy_names.items():
            loadout_names[flight_type].extend(names)
        # A SEAD escort typically does not need a different loadout than a regular
        # SEAD flight, so fall back to SEAD if needed.
        loadout_names[FlightType.SEAD_ESCORT].extend(loadout_names[FlightType.SEAD])
        loadout_names[FlightType.SEAD_SWEEP].extend(
            loadout_names[FlightType.SEAD_ESCORT]
        )
        # Sweep and escort can fall back to TARCAP.
        loadout_names[FlightType.ESCORT].extend(loadout_names[FlightType.TARCAP])
        loadout_names[FlightType.SWEEP].extend(loadout_names[FlightType.TARCAP])
        # Intercept can fall back to BARCAP.
        loadout_names[FlightType.INTERCEPTION].extend(loadout_names[FlightType.BARCAP])
        # OCA/Aircraft falls back to BAI, which falls back to CAS.
        loadout_names[FlightType.BAI].extend(loadout_names[FlightType.CAS])
        loadout_names[FlightType.ARMED_RECON].extend(loadout_names[FlightType.CAS])
        loadout_names[FlightType.OCA_AIRCRAFT].extend(loadout_names[FlightType.BAI])
        # DEAD also falls back to BAI.
        loadout_names[FlightType.DEAD].extend(loadout_names[FlightType.BAI])
        # OCA/Runway falls back to Strike
        loadout_names[FlightType.OCA_RUNWAY].extend(loadout_names[FlightType.STRIKE])
        candidate_names = list(loadout_names[task])
        if dcs_unit_type is F_16C_50 and is_f16v_pobit_active():
            for n in candidate_names:
                if not n.startswith("Retribution "):
                    continue
                if not for_player:
                    yield f"{n} (PoBit AI)"
                yield f"{n} (PoBit)"
        if dcs_unit_type is FA_18C_hornet and is_ch_aim174b_active():
            yield from (
                f"{n} (AIM-174B)"
                for n in candidate_names
                if n.startswith("Retribution ")
            )
        yield from candidate_names

    @classmethod
    def default_for(
        cls, flight: Flight, *, for_player: Optional[bool] = None
    ) -> Loadout:
        if for_player is None:
            roster = getattr(flight, "roster", None)
            for_player = bool(roster is not None and roster.player_count > 0)
        return cls.default_for_task_and_aircraft(
            flight.flight_type,
            flight.unit_type.dcs_unit_type,
            flight.package.target,
            for_player=for_player,
        )

    @classmethod
    def default_for_task_and_aircraft(
        cls,
        task: FlightType,
        dcs_unit_type: Type[FlyingType],
        target: Optional[MissionTarget] = None,
        *,
        for_player: bool = True,
    ) -> Loadout:
        # Iterate through each possible payload type for a given aircraft.
        # Some aircraft have custom loadouts that in aren't the standard set.
        for name in cls.default_loadout_names_for(
            task, dcs_unit_type, for_player=for_player
        ):
            # This operation is cached, but must be called before load_by_name will
            # work.
            dcs_unit_type.load_payloads()
            payload = dcs_unit_type.loadout_by_name(name)
            if payload is not None:
                if target:
                    payload = cls.adjust_payload_for_target(payload, target)
                pylons = {i: {"CLSID": d["clsid"], "num": i} for i, d in payload}
                if not cls.valid_payload(pylons, dcs_unit_type):
                    aircraft = dcs_unit_type.id
                    msg = f"Incompatible loadout for {aircraft} skipped: {name}"
                    logging.warning(msg)
                    continue
                return Loadout(
                    name,
                    {i: Weapon.with_clsid(d["clsid"]) for i, d in payload},
                    date=None,
                    pylon_settings={i: d.get("settings", {}) for i, d in payload},
                )

        # TODO: Try group.load_task_default_loadout(loadout_for_task)
        return cls.empty_loadout()

    @classmethod
    def empty_loadout(cls) -> Loadout:
        return Loadout("Empty", {}, date=None)

    @classmethod
    def adjust_payload_for_target(cls, payload: Any, target: MissionTarget) -> Any:
        """
        Apply target-based weapon settings overrides to a raw pydcs payload.

        This checks each weapon in the payload for target-specific settings overrides
        defined in the weapon YAML files and applies them.

        Args:
            payload: Raw pydcs payload (dict-like with pylon data containing clsid and settings)
            target: The mission target containing type information

        Returns:
            The payload with adjusted weapon settings, or the original if no adjustments apply
        """
        if not target:
            return payload

        from game.theater import TheaterGroundObject
        from game.transfers import Convoy

        target_ids: list[Any] = []
        seen_ids: set[Any] = set()
        unit: Any
        if isinstance(target, Convoy):
            for unit in target.units:
                if unit.dcs_unit_type and unit.dcs_unit_type.id:
                    uid = unit.dcs_unit_type.id
                    if uid not in seen_ids:
                        seen_ids.add(uid)
                        target_ids.append(uid)
        elif isinstance(target, TheaterGroundObject):
            for unit in target.units:
                if unit.type and unit.type.id:
                    uid = unit.type.id
                    if uid not in seen_ids:
                        seen_ids.add(uid)
                        target_ids.append(uid)

        if not target_ids:
            return payload

        targets = tuple(target_ids)
        overrides: dict[int, Any] = {}
        for pylon_number, pylon_data in payload:
            clsid = pylon_data.get("clsid")
            if not clsid:
                continue
            weapon = Weapon.with_clsid(clsid)
            if weapon is None:
                continue
            target_overrides = weapon.get_target_overrides(targets)
            if target_overrides:
                overrides[pylon_number] = target_overrides

        if not overrides:
            return payload

        adjusted_payload = copy.deepcopy(payload)
        for pylon_number, pylon_data in adjusted_payload:
            if pylon_number in overrides:
                pylon_data["settings"] = overrides[pylon_number]

        return adjusted_payload
