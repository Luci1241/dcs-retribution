from __future__ import annotations

import dataclasses
import itertools
import math
from collections.abc import Iterable, Iterator
from dataclasses import InitVar, dataclass, field
from datetime import datetime
from typing import Optional, TYPE_CHECKING, Union, Dict

from game.ato.flighttype import FlightType
from game.commander.battlepositions import BattlePositions
from game.commander.objectivefinder import ObjectiveFinder
from game.db import GameDb
from game.ground_forces.combat_stance import CombatStance
from game.htn import WorldState
from game.profiling import MultiEventTracer
from game.settings import Settings
from game.theater import (
    ConflictTheater,
    ControlPoint,
    FrontLine,
    MissionTarget,
    Player,
)
from game.theater.theatergroundobject import (
    BuildingGroundObject,
    IadsGroundObject,
    MotorpoolGroundObject,
    NavalGroundObject,
    TheaterGroundObject,
    VehicleGroupGroundObject,
)
from game.threatzones import ThreatZones
from game.utils import Distance

if TYPE_CHECKING:
    from game import Game
    from game.ato.package import Package
    from game.coalition import Coalition
    from game.dcs.aircrafttype import AircraftType
    from game.transfers import Convoy, CargoShip


@dataclass(frozen=True)
class PersistentContext:
    game_db: GameDb
    coalition: Coalition
    theater: ConflictTheater
    turn: int
    now: datetime
    settings: Settings
    tracer: MultiEventTracer
    ignore_auto_ato_disabled: bool = False


@dataclass
class TheaterState(WorldState["TheaterState"]):
    context: PersistentContext
    barcaps_needed: dict[ControlPoint, int]
    active_front_lines: list[FrontLine]
    front_line_stances: dict[FrontLine, Optional[CombatStance]]
    vulnerable_front_lines: list[FrontLine]
    aewc_targets: list[MissionTarget]
    refueling_targets: list[MissionTarget]
    recovery_targets: dict[ControlPoint, int]
    enemy_air_defenses: list[IadsGroundObject]
    threatening_air_defenses: list[Union[IadsGroundObject, NavalGroundObject]]
    detecting_air_defenses: list[Union[IadsGroundObject, NavalGroundObject]]
    enemy_convoys: list[Convoy]
    enemy_shipping: list[CargoShip]
    enemy_ships: list[NavalGroundObject]
    enemy_battle_positions: dict[ControlPoint, BattlePositions]
    oca_targets: list[ControlPoint]
    strike_targets: list[TheaterGroundObject]
    motorpool_targets: dict[MotorpoolGroundObject, int]
    enemy_barcaps: list[ControlPoint]
    threat_zones: InitVar[Optional[ThreatZones]]
    vulnerable_control_points: list[ControlPoint]
    control_point_priority_queue: list[ControlPoint]
    priority_cp: Optional[ControlPoint]
    _threat_zones: Optional[ThreatZones] = field(init=False, default=None)
    _tgo_ranges: dict[
        Union[IadsGroundObject, NavalGroundObject], tuple[Distance, Distance]
    ] = field(default_factory=dict)
    _threatening_set: set[Union[IadsGroundObject, NavalGroundObject]] = field(
        default_factory=set
    )
    _detecting_set: set[Union[IadsGroundObject, NavalGroundObject]] = field(
        default_factory=set
    )
    refueling_types: dict[MissionTarget, list[AircraftType]] = field(
        default_factory=dict
    )

    def __post_init__(self, threat_zones: Optional[ThreatZones]) -> None:
        self._threat_zones = threat_zones
        if not self._threatening_set and self.threatening_air_defenses:
            self._threatening_set = set(self.threatening_air_defenses)
        if not self._detecting_set and self.detecting_air_defenses:
            self._detecting_set = set(self.detecting_air_defenses)

    def _get_threat_zones(self) -> ThreatZones:
        if self._threat_zones is None:
            self._threat_zones = ThreatZones.for_threats(
                self.context.theater,
                self.context.coalition.opponent.doctrine,
                barcap_locations=self.enemy_barcaps,
                air_defenses=itertools.chain(self.enemy_air_defenses, self.enemy_ships),
            )
        return self._threat_zones

    def _set_threat_zones(self, value: Optional[ThreatZones]) -> None:
        self._threat_zones = value

    def _rebuild_threat_zones(self) -> None:
        """Invalidates the theater's threat zones so they rebuild lazily on read."""
        self._threat_zones = None

    def add_detecting_air_defense(
        self, target: Union[IadsGroundObject, NavalGroundObject]
    ) -> None:
        if target not in self._detecting_set:
            self._detecting_set.add(target)
            self.detecting_air_defenses.append(target)

    def add_threatening_air_defense(
        self, target: Union[IadsGroundObject, NavalGroundObject]
    ) -> None:
        if target not in self._threatening_set:
            self._threatening_set.add(target)
            self.threatening_air_defenses.append(target)

    def eliminate_air_defense(self, target: IadsGroundObject) -> None:
        if target in self._threatening_set:
            self._threatening_set.discard(target)
            self.threatening_air_defenses.remove(target)
        if target in self._detecting_set:
            self._detecting_set.discard(target)
            self.detecting_air_defenses.remove(target)
        self.enemy_air_defenses.remove(target)
        self._rebuild_threat_zones()

    def eliminate_ship(self, target: NavalGroundObject) -> None:
        if target in self._threatening_set:
            self._threatening_set.discard(target)
            self.threatening_air_defenses.remove(target)
        if target in self._detecting_set:
            self._detecting_set.discard(target)
            self.detecting_air_defenses.remove(target)
        self.enemy_ships.remove(target)
        self._rebuild_threat_zones()

    def has_battle_position(self, target: VehicleGroupGroundObject) -> bool:
        return target in self.enemy_battle_positions[target.control_point]

    def eliminate_battle_position(self, target: VehicleGroupGroundObject) -> None:
        self.enemy_battle_positions[target.control_point].eliminate(target)

    def ammo_dumps_at(
        self, control_point: ControlPoint
    ) -> Iterator[BuildingGroundObject]:
        for target in self.strike_targets:
            if target.control_point != control_point:
                continue
            if target.is_ammo_depot:
                assert isinstance(target, BuildingGroundObject)
                yield target

    def account_for_existing_packages(self, packages: Iterable[Package]) -> None:
        """Subtract preserved packages' coverage and add carrier recovery demand."""
        from game.ato.flightplans.rtb import Builder as RtbBuilder
        from game.ato.flightstate.completed import Completed
        from game.ato.package import Package as PackageCls
        from game.commander.tasks.primitive.recovery import MARGIN
        from game.transfers import CargoShip, Convoy

        for package in packages:
            active_flights = [
                f
                for f in package.flights
                if f.alive
                and not isinstance(f.state, Completed)
                and not isinstance(f._flight_plan_builder, RtbBuilder)
            ]
            if not active_flights:
                continue

            for flight in active_flights:
                if (
                    flight.arrival.is_fleet
                    and not flight.is_helo
                    and flight.flight_type is not FlightType.RECOVERY
                    and flight.arrival in self.recovery_targets
                ):
                    self.recovery_targets[flight.arrival] += flight.count

            task = PackageCls.primary_task_for(active_flights)
            target = package.target

            if (
                task is FlightType.BARCAP
                and isinstance(target, ControlPoint)
                and target in self.barcaps_needed
            ):
                self.barcaps_needed[target] = max(0, self.barcaps_needed[target] - 1)

            if (
                any(f.flight_type is FlightType.AEWC for f in active_flights)
                and target in self.aewc_targets
            ):
                self.aewc_targets.remove(target)

            if task is FlightType.REFUELING and target in self.refueling_targets:
                remaining_types = self.refueling_types.get(target)
                if remaining_types is not None:
                    covered_ids = {
                        f.unit_type.variant_id
                        for f in active_flights
                        if f.flight_type is FlightType.REFUELING
                    }
                    remaining_types[:] = [
                        ac for ac in remaining_types if ac.variant_id not in covered_ids
                    ]
                    if not remaining_types:
                        self.refueling_targets.remove(target)
                else:
                    self.refueling_targets.remove(target)

            if (
                task is FlightType.RECOVERY
                and isinstance(target, ControlPoint)
                and target in self.recovery_targets
            ):
                self.recovery_targets[target] -= (
                    self.context.settings.aircraft_per_recovery_tanker + MARGIN
                )

            if (
                isinstance(target, IadsGroundObject)
                and target in self.enemy_air_defenses
                and task
                in {
                    FlightType.DEAD,
                    FlightType.SEAD,
                    FlightType.SEAD_SWEEP,
                    FlightType.STRIKE,
                    FlightType.BAI,
                }
            ):
                self.eliminate_air_defense(target)

            if (
                isinstance(target, NavalGroundObject)
                and target in self.enemy_ships
                and task
                in {
                    FlightType.ANTISHIP,
                    FlightType.DEAD,
                    FlightType.SEAD,
                    FlightType.STRIKE,
                    FlightType.BAI,
                }
            ):
                self.eliminate_ship(target)

            if (
                isinstance(target, TheaterGroundObject)
                and target in self.strike_targets
                and task
                in {
                    FlightType.STRIKE,
                    FlightType.BAI,
                    FlightType.DEAD,
                    FlightType.ARMED_RECON,
                }
            ):
                self.strike_targets.remove(target)

            if (
                isinstance(target, MotorpoolGroundObject)
                and target in self.motorpool_targets
                and task
                in {
                    FlightType.BAI,
                    FlightType.STRIKE,
                    FlightType.ARMED_RECON,
                }
            ):
                del self.motorpool_targets[target]

            if (
                isinstance(target, ControlPoint)
                and target in self.oca_targets
                and task
                in {
                    FlightType.OCA_RUNWAY,
                    FlightType.OCA_AIRCRAFT,
                    FlightType.STRIKE,
                }
            ):
                self.oca_targets.remove(target)

            if (
                isinstance(target, FrontLine)
                and target in self.vulnerable_front_lines
                and task is FlightType.CAS
            ):
                self.vulnerable_front_lines.remove(target)

            if (
                isinstance(target, VehicleGroupGroundObject)
                and target.control_point in self.enemy_battle_positions
                and self.has_battle_position(target)
                and task
                in {
                    FlightType.BAI,
                    FlightType.STRIKE,
                    FlightType.CAS,
                    FlightType.DEAD,
                }
            ):
                self.eliminate_battle_position(target)

            if (
                isinstance(target, ControlPoint)
                and target in self.vulnerable_control_points
                and task is FlightType.AIR_ASSAULT
            ):
                self.vulnerable_control_points.remove(target)

            if (
                isinstance(target, ControlPoint)
                and target in self.control_point_priority_queue
                and task is FlightType.ARMED_RECON
            ):
                self.control_point_priority_queue.remove(target)
                self.priority_cp = (
                    self.control_point_priority_queue[0]
                    if self.control_point_priority_queue
                    else None
                )

            if (
                isinstance(target, Convoy)
                and target in self.enemy_convoys
                and task in {FlightType.BAI, FlightType.CAS, FlightType.STRIKE}
            ):
                self.enemy_convoys.remove(target)

            if (
                isinstance(target, CargoShip)
                and target in self.enemy_shipping
                and task in {FlightType.ANTISHIP, FlightType.STRIKE}
            ):
                self.enemy_shipping.remove(target)

    def clone(self) -> TheaterState:
        # Do not use copy.deepcopy. Copying every TGO, control point, etc is absurdly
        # expensive.
        return TheaterState(
            context=self.context,
            barcaps_needed=dict(self.barcaps_needed),
            active_front_lines=list(self.active_front_lines),
            front_line_stances=dict(self.front_line_stances),
            vulnerable_front_lines=list(self.vulnerable_front_lines),
            aewc_targets=list(self.aewc_targets),
            refueling_targets=list(self.refueling_targets),
            recovery_targets=dict(self.recovery_targets),
            enemy_air_defenses=list(self.enemy_air_defenses),
            enemy_convoys=list(self.enemy_convoys),
            enemy_shipping=list(self.enemy_shipping),
            enemy_ships=list(self.enemy_ships),
            enemy_battle_positions={
                cp: dataclasses.replace(g)
                for cp, g in self.enemy_battle_positions.items()
            },
            oca_targets=list(self.oca_targets),
            strike_targets=list(self.strike_targets),
            motorpool_targets=dict(self.motorpool_targets),
            enemy_barcaps=list(self.enemy_barcaps),
            threat_zones=self._threat_zones,
            # Persistent properties are not copied. These are a way for failed subtasks
            # to communicate requirements to other tasks. For example, the task to
            # attack enemy battle_positions might fail because the target area has IADS
            # protection. In that case, the preconditions of PlanBai would fail, but
            # would add the IADS that prevented it from being planned to the list of
            # IADS threats so that DegradeIads will consider it a threat later.
            threatening_air_defenses=self.threatening_air_defenses,
            detecting_air_defenses=self.detecting_air_defenses,
            vulnerable_control_points=self.vulnerable_control_points,
            control_point_priority_queue=self.control_point_priority_queue,
            priority_cp=self.priority_cp,
            _tgo_ranges=self._tgo_ranges,
            _threatening_set=self._threatening_set,
            _detecting_set=self._detecting_set,
            refueling_types={k: list(v) for k, v in self.refueling_types.items()},
        )

    @classmethod
    def from_game(
        cls,
        game: Game,
        player: Player,
        now: datetime,
        tracer: MultiEventTracer,
        *,
        ignore_auto_ato_disabled: bool = False,
    ) -> TheaterState:
        coalition = game.coalition_for(player)
        finder = ObjectiveFinder(game, player)
        ordered_capturable_points = finder.prioritized_points()
        air_assault_capturable_points = finder.air_assault_targets()

        context = PersistentContext(
            game.db,
            coalition,
            game.theater,
            game.turn,
            now,
            game.settings,
            tracer,
            ignore_auto_ato_disabled=ignore_auto_ato_disabled,
        )

        # Plan enough rounds of CAP that the target has coverage over the expected
        # mission duration.
        mission_duration = game.settings.desired_player_mission_duration.total_seconds()
        barcap_duration = game.settings.desired_barcap_mission_duration.total_seconds()
        barcap_rounds = math.ceil(mission_duration / barcap_duration)

        battle_postitions: Dict[ControlPoint, BattlePositions] = {
            cp: BattlePositions.for_control_point(cp)
            for cp in air_assault_capturable_points
        }

        vulnerable_control_points = [
            cp
            for cp, bp in battle_postitions.items()
            if not bp.blocking_capture or cp.is_fleet
        ]

        aewc_targets = [cp for cp in finder.friendly_control_points() if cp.is_carrier]
        aewc_targets.append(finder.farthest_friendly_control_point())

        enemy_air_defenses = list(finder.enemy_air_defenses())
        enemy_ships = list(finder.enemy_ships())
        all_iads: Iterator[Union[IadsGroundObject, NavalGroundObject]] = (
            itertools.chain(enemy_air_defenses, enemy_ships)
        )
        tgo_ranges: dict[
            Union[IadsGroundObject, NavalGroundObject], tuple[Distance, Distance]
        ] = {
            tgo: (tgo.max_detection_range(), tgo.max_threat_range()) for tgo in all_iads
        }

        refuel_target = finder.closest_friendly_control_point()
        theater_tanker_types = cls._theater_tanker_types(coalition)

        return TheaterState(
            context=context,
            barcaps_needed={
                cp: 2 * barcap_rounds if cp.is_fleet else barcap_rounds
                for cp in finder.vulnerable_control_points()
            },
            active_front_lines=list(finder.front_lines()),
            front_line_stances={f: None for f in finder.front_lines()},
            vulnerable_front_lines=list(finder.front_lines()),
            aewc_targets=list(aewc_targets),
            refueling_targets=[refuel_target],
            recovery_targets={cp: 0 for cp in finder.friendly_naval_control_points()},
            enemy_air_defenses=enemy_air_defenses,
            threatening_air_defenses=[],
            detecting_air_defenses=[],
            enemy_convoys=list(finder.convoys()),
            enemy_shipping=list(finder.cargo_ships()),
            enemy_ships=enemy_ships,
            enemy_battle_positions=battle_postitions,
            oca_targets=list(
                finder.oca_targets(
                    min_aircraft=game.settings.oca_target_autoplanner_min_aircraft_count
                )
            ),
            strike_targets=list(finder.strike_targets()),
            motorpool_targets=finder.motorpool_targets(),
            enemy_barcaps=list(game.theater.control_points_for(player.opponent)),
            threat_zones=game.threat_zone_for(player.opponent),
            vulnerable_control_points=vulnerable_control_points,
            control_point_priority_queue=ordered_capturable_points,
            priority_cp=(
                ordered_capturable_points[0] if ordered_capturable_points else None
            ),
            _tgo_ranges=tgo_ranges,
            refueling_types=(
                {refuel_target: theater_tanker_types} if theater_tanker_types else {}
            ),
        )

    @staticmethod
    def _theater_tanker_types(coalition: Coalition) -> list[AircraftType]:
        """Return unique theater-tanker AircraftTypes ordered by refueling priority.

        Carrier-only recovery tankers (task priority 0 for Refueling, e.g. S-3B)
        are left to RecoverySupport when dedicated theater tankers exist, and
        only used as fallback if no dedicated theater tankers are available.
        """
        seen: dict[str, AircraftType] = {}
        for sq in coalition.air_wing.auto_assignable_for_task(FlightType.REFUELING):
            ac = sq.aircraft
            if ac.variant_id not in seen:
                seen[ac.variant_id] = ac
        if not seen:
            return []

        dedicated = [
            ac
            for ac in seen.values()
            if ac.task_priorities.get(FlightType.REFUELING, 0) > 0
        ]
        chosen = dedicated if dedicated else list(seen.values())
        return sorted(
            chosen,
            key=lambda ac: (
                -ac.task_priorities.get(FlightType.REFUELING, 0),
                ac.variant_id,
            ),
        )


# Attach lazy property after @dataclass so InitVar stays intact in __init__.
TheaterState.threat_zones = property(  # type: ignore[attr-defined]
    TheaterState._get_threat_zones,
    TheaterState._set_threat_zones,
)
