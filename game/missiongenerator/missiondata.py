from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, TYPE_CHECKING

from dcs.flyingunit import FlyingUnit
from dcs.mapping import Point
from dcs.unitgroup import ShipGroup

from game.dcs.aircrafttype import AircraftType
from game.dcs.groundunittype import GroundUnitType
from game.missiongenerator.aircraft.flightdata import FlightData
from game.missiongenerator.interceptluadata import InterceptEntry
from game.runways import RunwayData

if TYPE_CHECKING:
    from game.ato.refueling import RefuelSystem
    from game.radio.radios import RadioFrequency
    from game.radio.tacan import TacanChannel
    from game.theater.player import Player
    from game.utils import Distance
    from uuid import UUID


@dataclass
class GroupInfo:
    group_name: str
    callsign: str
    freq: RadioFrequency
    blue: Player


@dataclass
class UnitInfo(GroupInfo):
    unit_name: str


@dataclass
class AwacsInfo(GroupInfo):
    """AWACS information for the kneeboard."""

    depature_location: Optional[str]
    start_time: datetime
    end_time: datetime
    unit: FlyingUnit  # reference to be used as L16 donor


@dataclass
class TankerInfo(GroupInfo):
    """Tanker information for the kneeboard."""

    variant: str
    tacan: Optional[TacanChannel]
    start_time: datetime
    end_time: datetime
    refuel_system: Optional[RefuelSystem] = None
    is_recovery: bool = False
    package_id: Optional[int] = None


@dataclass
class CarrierInfo(UnitInfo):
    """Carrier information."""

    tacan: TacanChannel
    icls_channel: int | None
    link4_freq: RadioFrequency | None
    ship_group: ShipGroup


@dataclass
class JtacInfo(UnitInfo):
    """JTAC information."""

    region: str
    code: str
    frontline_segment: tuple[Point, Point] | None = None
    freq_vhf: RadioFrequency | None = None


@dataclass
class EscortInfo:
    """Escort leash information."""

    escort_group_id: int
    escorted_group_id: int
    engagement_range_meters: int


@dataclass
class CargoInfo:
    """Cargo information."""

    unit_type: str = field(default_factory=str)
    spawn_zone: str = field(default_factory=str)
    amount: int = field(default=1)


@dataclass
class LogisticsInfo:
    """Logistics information."""

    pilot_names: list[str]
    transport: AircraftType
    blue: Player

    logistic_unit: str = field(default_factory=str)
    pickup_zone: str = field(default_factory=str)
    drop_off_zone: str = field(default_factory=str)
    target_zone: str = field(default_factory=str)
    cargo: list[CargoInfo] = field(default_factory=list)
    preload: bool = field(default=False)


@dataclass
class FrontlineUnitGroupsInfo:
    group_name: str
    unit_type: GroundUnitType


@dataclass
class MissionData:
    awacs: list[AwacsInfo] = field(default_factory=list)
    runways: list[RunwayData] = field(default_factory=list)
    carriers: list[CarrierInfo] = field(default_factory=list)
    flights: list[FlightData] = field(default_factory=list)
    packages: dict[int, list[FlightData]] = field(default_factory=dict)
    tankers: list[TankerInfo] = field(default_factory=list)
    flight_tankers: dict[str, TankerInfo] = field(default_factory=dict)
    jtacs: list[JtacInfo] = field(default_factory=list)
    logistics: list[LogisticsInfo] = field(default_factory=list)
    escorts: list[EscortInfo] = field(default_factory=list)
    cp_stack: dict[UUID, Distance] = field(default_factory=dict)
    fixed_wing_departure_stack: dict[UUID, Distance] = field(default_factory=dict)
    player_frontline_groups: list[FrontlineUnitGroupsInfo] = field(default_factory=list)
    enemy_frontline_groups: list[FrontlineUnitGroupsInfo] = field(default_factory=list)
    intercept_entries: list[InterceptEntry] = field(default_factory=list)

    def bind_flight_tanker(self, group_name: str, tanker: TankerInfo) -> None:
        self.flight_tankers[group_name] = tanker

    def bind_compatible_tankers_for_flights(self) -> None:
        from game.ato.flighttype import FlightType

        for flight in self.flights:
            if not flight.group_name or flight.flight_type in {
                FlightType.REFUELING,
                FlightType.RECOVERY,
            }:
                continue
            compatible = self.compatible_tankers_for(
                flight.aircraft_type, flight.friendly
            )
            if not compatible:
                continue
            pkg_id = id(flight.package)
            chosen = next((t for t in compatible if t.package_id == pkg_id), None)
            if chosen is None:
                chosen = next(
                    (t for t in compatible if not t.is_recovery), compatible[0]
                )
            self.bind_flight_tanker(flight.group_name, chosen)

    def compatible_tankers_for(
        self, aircraft: AircraftType, coalition: Player
    ) -> list[TankerInfo]:
        from game.ato.refueling import is_tanker_info_compatible

        return [
            tanker
            for tanker in self.tankers
            if tanker.blue == coalition and is_tanker_info_compatible(aircraft, tanker)
        ]

    def tanker_for_group(self, group_name: str) -> Optional[TankerInfo]:
        for tanker in self.tankers:
            if tanker.group_name == group_name:
                return tanker
        return self.flight_tankers.get(group_name)
