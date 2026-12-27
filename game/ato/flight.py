from __future__ import annotations

import random
import uuid
from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any, List, Optional, TYPE_CHECKING, Union

from dcs import Point
from dcs.planes import C_101CC, C_101EB, Su_33, FA_18C_hornet, C_130J_30

from game.dcs.aircrafttype import AircraftType
from game.theater import ControlPoint, MissionTarget
from pydcs_extensions.hercules.hercules import Hercules
from .flightmembers import FlightMembers
from .flightroster import FlightRoster
from .flightstate import FlightState, Navigating, Uninitialized
from .flightstate.killed import Killed
from .flighttype import FlightType
from .loadouts import Weapon
from ..radio.CallsignContainer import CallsignContainer
from ..radio.RadioFrequencyContainer import RadioFrequencyContainer
from ..radio.TacanContainer import TacanContainer
from ..radio.radios import RadioFrequency
from ..radio.tacan import TacanChannel
from ..sidc import (
    Entity,
    SidcDescribable,
    StandardIdentity,
    Status,
    SymbolSet,
)

if TYPE_CHECKING:
    from game.sim.gameupdateevents import GameUpdateEvents
    from game.sim.simulationresults import SimulationResults
    from game.squadrons import Squadron, Pilot
    from game.theater.player import Player
    from game.transfers import TransferOrder
    from game.data.weapons import WeaponType
    from game.utils import Distance
    from .flightmember import FlightMember
    from .flightplans.flightplan import FlightPlan
    from .flightwaypoint import FlightWaypoint
    from .package import Package
    from .starttype import StartType

F18_TGP_PYLON: int = 4


def _flight_clone_block_reason(flight: Flight) -> Optional[str]:
    """Return a user-facing reason if ``flight`` cannot be cloned safely."""
    squadron = flight.squadron
    if flight.departure.captured != flight.coalition.player:
        return f"Departure base {flight.departure.name} is no longer friendly."
    if not flight.departure.can_operate(flight.unit_type):
        return (
            f"{flight.departure.name} cannot operate {flight.unit_type.display_name}."
        )
    if squadron.untasked_aircraft < flight.count:
        return (
            f"{squadron.name} needs {flight.count} spare "
            f"{flight.unit_type.display_name} (only {squadron.untasked_aircraft} "
            "untasked)."
        )
    if not squadron.can_provide_pilots(flight.count):
        return (
            f"{squadron.name} needs {flight.count} available pilot(s) "
            f"(only {squadron.number_of_available_pilots} available)."
        )
    if flight.cargo is not None:
        return "Transport flights with assigned cargo cannot be cloned."
    return None


class Flight(
    SidcDescribable, RadioFrequencyContainer, TacanContainer, CallsignContainer
):
    def __init__(
        self,
        package: Package,
        squadron: Squadron,
        count: int,
        flight_type: FlightType,
        start_type: StartType,
        divert: Optional[ControlPoint],
        custom_name: Optional[str] = None,
        cargo: Optional[TransferOrder] = None,
        roster: Optional[FlightRoster] = None,
        frequency: Optional[RadioFrequency] = None,
        channel: Optional[TacanChannel] = None,
        callsign_tcn: Optional[str] = None,
        claim_inv: bool = True,
        ingress_standoff: Optional[Distance] = None,
        idle: bool = False,
    ) -> None:
        self.id = uuid.uuid4()
        self.package = package
        self.coalition = squadron.coalition
        self.squadron = squadron
        self.flight_type = flight_type
        if claim_inv:
            self.squadron.claim_inventory(count)
        if roster is None:
            self.roster = FlightMembers(
                self, initial_size=count, skip_default_loadout=idle
            )
        else:
            self.roster = FlightMembers.from_roster(self, roster)
        self.divert = divert

        self.start_type = start_type
        self.custom_name = custom_name
        self.ingress_standoff: Optional[Distance] = ingress_standoff
        self.group_id: int = 0

        self.frequency = frequency
        self.radio_presets: dict[Union[str, int], list[RadioFrequency]] = {}
        if self.unit_type.dcs_unit_type.tacan:
            self.tacan = channel
            self.tcn_name = callsign_tcn

        self.initialize_fuel()
        self.use_same_loadout_for_all_members = True
        self.use_same_livery_for_all_members = True

        # Only used by transport missions.
        self.cargo = cargo

        # Flight properties that can be set in the mission editor. This is used for
        # things like HMD selection, ripple quantity, etc. Any values set here will take
        # the place of the defaults defined by DCS.
        #
        # This is a part of the Flight rather than the Loadout because DCS does not
        # associate these choices with the loadout, and we don't want to reset these
        # options when players switch loadouts.
        self.props: dict[str, Any] = {}

        # Used for simulating the travel to first contact.
        self.state: FlightState = Uninitialized(self, squadron.settings)

        # Will be replaced with a more appropriate FlightPlan later, but start with a
        # cheaply constructed one since adding more flights to the package may affect
        # the optimal layout. Idle aircraft defer builder creation unless accessed.
        if idle:
            self._flight_plan_builder: Any = None
        else:
            from .flightplans.flightplanbuildertypes import FlightPlanBuilderTypes

            self._flight_plan_builder = FlightPlanBuilderTypes.for_flight(self)(self)

        is_f18 = self.squadron.aircraft.dcs_unit_type.id == FA_18C_hornet.id
        on_land = not self.squadron.location.is_fleet
        if (
            not idle
            and on_land
            and is_f18
            and self.coalition.game.settings.atflir_autoswap
        ):
            for fm in self.roster.members:
                fm.loadout.pylons[F18_TGP_PYLON] = Weapon.with_clsid(
                    str(
                        FA_18C_hornet.Pylon4.AN_AAQ_28_LITENING___Targeting_Pod[1][
                            "clsid"
                        ]
                    )
                )

        # altitude offset for planes
        offset_factor = self.coalition.game.settings.max_plane_altitude_offset
        offset_factor = random.randint(0, offset_factor)
        self.plane_altitude_offset = 1000 * offset_factor * random.choice([-1, 1])

    @property
    def available_callsigns(self) -> List[str]:
        callsigns = set()
        dcs_unit = self.squadron.aircraft.dcs_unit_type
        category = dcs_unit.category
        category = "Air" if category == "Interceptor" else category
        for name in self.squadron.coalition.faction.country.callsign[category]:
            callsigns.add(name)
        if hasattr(dcs_unit, "callnames"):
            country_name = self.squadron.coalition.faction.country.name
            for c in dcs_unit.callnames:
                if "Combined Joint Task Forces" in country_name or c == country_name:
                    for name in dcs_unit.callnames[c]:
                        callsigns.add(name)
        return sorted(callsigns)

    @property
    def flight_plan(self) -> FlightPlan[Any]:
        if self._flight_plan_builder is None:
            from .flightplans.flightplanbuildertypes import FlightPlanBuilderTypes

            self._flight_plan_builder = FlightPlanBuilderTypes.for_flight(self)(self)
        return self._flight_plan_builder.get_or_build()

    def degrade_to_custom_flight_plan(self) -> None:
        from .flightplans.custom import Builder as CustomBuilder

        self._flight_plan_builder = CustomBuilder(self, self.flight_plan.waypoints[1:])
        self.recreate_flight_plan()

    def __getstate__(self) -> dict[str, Any]:
        state = self.__dict__.copy()
        # Avoid persisting the flight state since that's not (currently) used outside
        # mission generation. This is a bit of a hack for the moment and in the future
        # we will need to persist the flight state, but for now keep it out of save
        # compat (it also contains a generator that cannot be pickled).
        del state["state"]
        return state

    def __setstate__(self, state: dict[str, Any]) -> None:
        state["state"] = Uninitialized(self, state["squadron"].settings)
        if "use_same_loadout_for_all_members" not in state:
            state["use_same_loadout_for_all_members"] = True
        state.setdefault("ingress_standoff", None)
        state.setdefault("radio_presets", {})
        self.__dict__.update(state)
        if isinstance(self.roster, FlightRoster):
            self.roster = FlightMembers.from_roster(self, self.roster)

    def effective_radio_presets(self) -> dict[Union[str, int], list[RadioFrequency]]:
        """Return squadron radio presets merged with any per-flight preset overrides."""
        merged: dict[Union[str, int], list[RadioFrequency]] = {}
        sq_presets = getattr(self.squadron, "radio_presets", None)
        if isinstance(sq_presets, dict):
            for k, v in sq_presets.items():
                if v:
                    merged[k] = list(v)
        fl_presets = getattr(self, "radio_presets", None)
        if isinstance(fl_presets, dict):
            for k, v in fl_presets.items():
                if v:
                    merged[k] = list(v)
                else:
                    merged.pop(k, None)
        return merged

    @property
    def blue(self) -> Player:
        return self.squadron.player

    @property
    def standard_identity(self) -> StandardIdentity:
        if self.blue.is_blue:
            return StandardIdentity.FRIEND
        elif self.blue.is_red:
            return StandardIdentity.HOSTILE_FAKER
        else:
            return StandardIdentity.UNKNOWN

    @property
    def sidc_status(self) -> Status:
        return Status.PRESENT if self.alive else Status.PRESENT_DESTROYED

    @property
    def symbol_set_and_entity(self) -> tuple[SymbolSet, Entity]:
        return SymbolSet.AIR, self.flight_type.entity_type

    @property
    def departure(self) -> ControlPoint:
        return self.squadron.location

    @property
    def arrival(self) -> ControlPoint:
        return self.squadron.arrival

    @property
    def count(self) -> int:
        return self.roster.max_size

    @property
    def client_count(self) -> int:
        return self.roster.player_count

    @property
    def unit_type(self) -> AircraftType:
        return self.squadron.aircraft

    @property
    def is_lha(self) -> bool:
        return self.unit_type.lha_capable

    @property
    def is_helo(self) -> bool:
        return self.unit_type.helicopter

    @property
    def is_hercules(self) -> bool:
        if self.unit_type == AircraftType.named("C-130J-30"):
            return True
        return self.unit_type == AircraftType.named("C-130J-30 Super Hercules")

    @property
    def points(self) -> List[FlightWaypoint]:
        return self.flight_plan.waypoints[1:]

    @property
    def custom_targets(self) -> List[MissionTarget]:
        return [
            MissionTarget(wpt.name, wpt.position)
            for wpt in self.flight_plan.layout.custom_waypoints
        ]

    def position(self) -> Point:
        return self.state.estimate_position()

    def resize(self, new_size: int) -> None:
        self.squadron.claim_inventory(new_size - self.count)
        self.roster.resize(new_size)

    def set_pilot(self, index: int, pilot: Optional[Pilot]) -> None:
        self.roster.set_pilot(index, pilot)

    @property
    def missing_pilots(self) -> int:
        return self.roster.missing_pilots

    def iter_members(self) -> Iterator[FlightMember]:
        yield from self.roster.members

    def set_flight_type(self, var: FlightType) -> None:
        self.flight_type = var

        # Update _flight_plan_builder so that the builder class remains relevant
        # to the flight type
        from .flightplans.flightplanbuildertypes import FlightPlanBuilderTypes

        self._flight_plan_builder = FlightPlanBuilderTypes.for_flight(self)(self)

    def return_pilots_and_aircraft(self) -> None:
        self.roster.clear()
        self.squadron.claim_inventory(-self.count)

    def initialize_fuel(self) -> None:
        unit_type = self.unit_type.dcs_unit_type
        self.fuel = unit_type.fuel_max
        # Special cases where we want less fuel for takeoff
        if unit_type == Su_33:
            if self.flight_type.is_air_to_air:
                self.fuel = Su_33.fuel_max / 2.2
            else:
                self.fuel = Su_33.fuel_max * 0.8
        elif unit_type in {C_101EB, C_101CC}:
            self.fuel = unit_type.fuel_max * 0.5
        elif unit_type in {Hercules, C_130J_30}:
            self.fuel = unit_type.fuel_max * 0.75

    def any_member_has_weapon_of_type(self, weapon_type: WeaponType) -> bool:
        return any(
            m.loadout.has_weapon_of_type(weapon_type) for m in self.iter_members()
        )

    def __repr__(self) -> str:
        return self.__str__()

    def __str__(self) -> str:
        string = f"[{self.flight_type}] {self.count} x {self.unit_type} - {self.start_type.value}"
        if self.custom_name:
            return f"{self.custom_name} - {string}"
        return string

    def abort(self) -> None:
        from .flightplans.rtb import RtbFlightPlan

        new_builder = RtbFlightPlan.builder_type()(self)
        plan = new_builder.get_or_build()
        self._flight_plan_builder = new_builder

        self.set_state(
            Navigating(
                self,
                self.squadron.settings,
                plan.abort_index,
                has_aborted=True,
            )
        )

    def set_state(self, state: FlightState) -> None:
        self.state = state

    def on_game_tick(
        self, events: GameUpdateEvents, time: datetime, duration: timedelta
    ) -> None:
        self.state.on_game_tick(events, time, duration)

    def should_halt_sim(self) -> bool:
        return self.state.should_halt_sim()

    @property
    def alive(self) -> bool:
        return self.state.alive

    def kill(self, results: SimulationResults, events: GameUpdateEvents) -> None:
        # This is a bit messy while we're in transition from turn-based to turnless
        # because we want the simulation to have minimal impact on the save game while
        # turns exist so that loading a game is essentially a way to reset the
        # simulation to the start of the turn. As such, we don't actually want to mark
        # pilots killed or reduce squadron aircraft availability, but we do still need
        # the UI to reflect that aircraft were lost and avoid generating those flights
        # when the mission is generated.
        #
        # For now we do this by logging the kill in the SimulationResults, which is
        # similar to the Debriefing. We also set the flight's state to Killed, which
        # will prevent it from being spawned in the mission and updates the SIDC.
        # This does leave an opportunity for players to cheat since the UI won't stop
        # them from cancelling a dead flight, returning the aircraft to the pool. Not a
        # big deal for now.
        # TODO: Support partial kills.
        self.set_state(
            Killed(self.state.estimate_position(), self, self.squadron.settings)
        )
        events.update_flight(self)
        for pilot in self.roster.iter_pilots():
            if pilot is not None:
                results.kill_pilot(self, pilot)

    def recreate_flight_plan(self, dump_debug_info: bool = False) -> None:
        if self._flight_plan_builder is None:
            from .flightplans.flightplanbuildertypes import FlightPlanBuilderTypes

            self._flight_plan_builder = FlightPlanBuilderTypes.for_flight(self)(self)
        self._flight_plan_builder.regenerate(dump_debug_info)

    @staticmethod
    def clone_block_reason(flight: Flight) -> Optional[str]:
        """Return a user-facing reason if ``flight`` cannot be cloned safely."""
        return _flight_clone_block_reason(flight)

    @staticmethod
    def clone_flight(
        flight: Flight, target_package: Optional[Package] = None
    ) -> Flight:
        from copy import deepcopy

        reason = _flight_clone_block_reason(flight)
        if reason is not None:
            raise ValueError(reason)

        pkg = target_package if target_package is not None else flight.package
        start_type = flight.departure.required_aircraft_start_type or flight.start_type
        custom_name = f"{flight.custom_name} (Copy)" if flight.custom_name else None
        ingress_standoff = deepcopy(getattr(flight, "ingress_standoff", None))

        clone = Flight(
            pkg,
            flight.squadron,
            flight.count,
            flight.flight_type,
            start_type,
            flight.divert,
            custom_name=custom_name,
            ingress_standoff=ingress_standoff,
        )
        try:
            # Never duplicate unique player pilot slots onto a cloned flight when AI
            # pilots are available in the squadron pool.
            source_pilot_ids = {
                id(p) for p in flight.roster.iter_pilots() if p is not None
            }
            for idx, member in enumerate(clone.roster.members):
                pilot = member.pilot
                if pilot is None:
                    continue
                if id(pilot) in source_pilot_ids or (
                    pilot.player and flight.roster.player_count > 0
                ):
                    ai_candidate = next(
                        (
                            p
                            for p in clone.squadron.available_pilots
                            if not p.player and id(p) not in source_pilot_ids
                        ),
                        None,
                    )
                    if ai_candidate is not None:
                        clone.roster.set_pilot(idx, ai_candidate)
                    elif pilot.player and flight.roster.player_count > 0:
                        # No AI pilot available — clear player flag on slot instead
                        # of silently duplicating a single-player slot.
                        clone.roster.set_pilot(idx, None)

            clone.fuel = flight.fuel
            clone.use_same_loadout_for_all_members = (
                flight.use_same_loadout_for_all_members
            )
            clone.use_same_livery_for_all_members = (
                flight.use_same_livery_for_all_members
            )
            clone.props = deepcopy(flight.props)
            clone.radio_presets = deepcopy(getattr(flight, "radio_presets", {}))

            for src_member, dst_member in zip(
                flight.roster.members, clone.roster.members
            ):
                dst_member.loadout = deepcopy(src_member.loadout)
                dst_member.use_custom_loadout = src_member.use_custom_loadout
                dst_member.livery = src_member.livery
                dst_member.use_livery_set = src_member.use_livery_set
                dst_member.properties = deepcopy(src_member.properties)

            # Deep-copy the source flight plan directly without triggering a premature
            # regenerate() before the clone is attached to its target package.
            from game.ato.flightplans.custom import Builder as CustomBuilder

            src_plan = flight.flight_plan
            if src_plan is not None and getattr(src_plan, "layout", None) is not None:
                cloned_layout = deepcopy(src_plan.layout)
                cloned_plan = type(src_plan)(clone, cloned_layout)
                cloned_plan.tot_offset = src_plan.tot_offset
                if isinstance(flight._flight_plan_builder, CustomBuilder):
                    clone._flight_plan_builder = CustomBuilder(
                        clone, list(cloned_layout.custom_waypoints)
                    )
                clone._flight_plan_builder._flight_plan = cloned_plan
        except Exception:
            clone.return_pilots_and_aircraft()
            raise
        return clone
