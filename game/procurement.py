from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Iterator, List, Optional, TYPE_CHECKING, Tuple

from game.config import RUNWAY_REPAIR_COST
from game.data.units import UnitClass
from game.dcs.groundunittype import GroundUnitType
from game.theater import ControlPoint, MissionTarget, ParkingType, Player
from game.theater.theatergroundobject import (
    BuildingGroundObject,
    MotorpoolGroundObject,
    TheaterGroundObject,
)

if TYPE_CHECKING:
    from game import Game
    from game.ato import FlightType
    from game.factions.faction import Faction
    from game.sim import GameUpdateEvents
    from game.squadrons import Squadron
    from game.theater.theatergroup import TheaterUnit

TGO_REPLACEMENT_PRIORITY: dict[str, int] = {
    "armor": 0,
    "aa": 1,
    "ewr": 2,
}


@dataclass(frozen=True)
class AircraftProcurementRequest:
    near: MissionTarget
    task_capability: FlightType
    number: int
    heli: bool = False

    def __str__(self) -> str:
        task = self.task_capability.value
        target = self.near.name
        return f"{self.number} ship {task} near {target} (heli={self.heli})"


class ProcurementAi:
    def __init__(
        self,
        game: Game,
        owner: Player,
        faction: Faction,
        manage_runways: bool,
        manage_front_line: bool,
        manage_aircraft: bool,
        events: Optional[GameUpdateEvents] = None,
    ) -> None:
        self.game = game
        self.is_player = owner
        self.air_wing = game.air_wing_for(owner)
        self.faction = faction
        self.manage_runways = manage_runways
        self.manage_front_line = manage_front_line
        self.manage_aircraft = manage_aircraft
        self.events = events
        self.tgos_modified = False
        self.threat_zones = self.game.threat_zone_for(self.is_player.opponent)

    def calculate_ground_unit_budget_share(self) -> float:
        armor_investment = 0
        aircraft_investment = 0

        # faction has no ground units
        if (
            len(self.faction.artillery_units) == 0
            and len(self.faction.frontline_units) == 0
        ):
            return 0

        # faction has no planes or no squadrons
        if len(self.faction.all_aircrafts) == 0 or len(self.air_wing.squadrons) == 0:
            return 1

        parking_type = ParkingType(
            fixed_wing=True, fixed_wing_stol=True, rotary_wing=True
        )

        for cp in self.owned_points:
            cp_ground_units = cp.allocated_ground_units(
                self.game.coalition_for(self.is_player).transfers
            )
            armor_investment += cp_ground_units.total_value
            cp_aircraft = cp.allocated_aircraft(parking_type)
            aircraft_investment += cp_aircraft.total_value

        balance = (
            self.game.settings.auto_procurement_balance
            if self.is_player.is_blue
            else self.game.settings.auto_procurement_balance_red
        )
        air = balance / 100.0
        ground = 1 - air
        weighted_investment = aircraft_investment * air + armor_investment * ground
        if weighted_investment == 0:
            # Turn 0 or all units were destroyed.
            return balance / 100.0

        # the more planes we have, the more ground units we want and vice versa
        ground_unit_share = aircraft_investment * air / weighted_investment
        if ground_unit_share > 1.0:
            raise ValueError

        return ground_unit_share

    def spend_budget(self, budget: float) -> float:
        if self.is_player.is_blue:
            if self.manage_runways:
                budget = self.repair_runways(budget)
            if self.manage_front_line:
                armor_budget = budget * self.calculate_ground_unit_budget_share()
                budget -= armor_budget
                budget += self.reinforce_front_line(armor_budget)
            if self.manage_aircraft:
                budget = self.purchase_aircraft(budget)
            return budget

        # OPFOR refundable planning order (runs inside re-entrant initialize_turn;
        # irreversible TGO repairs/rebuilds run once per turn in spend_tgo_budget
        # during Game.finish_turn before threat-zone and ATO generation):
        # 1. Runway repairs
        # 2. Ground force share (frontline/reserve reinforcements)
        # 3. Air wing losses (procurement requests + proactive squadron refills)
        # 4. Leftover budget back to frontline/reserve ground forces
        if self.manage_runways:
            budget = self.repair_runways(budget)
        if self.manage_front_line:
            armor_budget = budget * self.calculate_ground_unit_budget_share()
            budget -= armor_budget
            budget += self.reinforce_front_line(armor_budget)
        if self.manage_aircraft:
            budget = self.purchase_aircraft(budget)
            budget = self.replenish_air_wing(budget)
        if self.manage_front_line and budget > 0:
            budget = self.reinforce_front_line(budget)
        return budget

    def _min_ground_unit_price(self) -> float:
        prices = [
            u.price
            for u in (
                set(self.faction.frontline_units) | set(self.faction.artillery_units)
            )
            if u.price > 0
        ]
        return float(min(prices)) if prices else 0.0

    def _estimate_frontline_deficit(self) -> float:
        if not self.manage_front_line:
            return 0.0
        min_price = self._min_ground_unit_price()
        if min_price <= 0:
            return 0.0
        transfers = self.game.coalition_for(self.is_player).transfers
        deficit_units = 0.0
        reserves_factor = (
            self.game.settings.frontline_reserves_factor
            if self.is_player.is_blue
            else self.game.settings.frontline_reserves_factor_red
        )
        fr_factor = reserves_factor / 100.0
        reserve_target = (
            self.game.settings.reserves_procurement_target
            if self.is_player.is_blue
            else self.game.settings.reserves_procurement_target_red
        )
        for cp in self.owned_points:
            if cp.has_active_frontline and cp.has_ground_unit_source(self.game):
                purchase_target = cp.frontline_unit_count_limit * fr_factor
                allocated = cp.allocated_ground_units(transfers)
                if allocated.total < purchase_target:
                    deficit_units += purchase_target - allocated.total
            elif not cp.is_global and cp.can_recruit_ground_units(self.game):
                allocated = cp.allocated_ground_units(transfers)
                if allocated.total < reserve_target:
                    deficit_units += reserve_target - allocated.total
        return deficit_units * min_price

    def _estimate_air_wing_deficit(self) -> float:
        if not self.manage_aircraft:
            return 0.0
        total = 0.0
        for sq in self.air_wing.iter_squadrons():
            if sq.aircraft.price <= 0:
                continue
            deficit = sq.max_size - sq.expected_size_next_turn
            if deficit <= 0:
                continue
            parking_type = ParkingType().from_squadron(sq)
            cap = min(deficit, sq.location.unclaimed_parking(parking_type))
            if sq.pilot_limits_enabled:
                pilot_room = sq.expected_pilots_next_turn - sq.expected_size_next_turn
                cap = min(cap, pilot_room)
            if cap > 0:
                total += sq.aircraft.price * cap
        return total

    def spend_tgo_budget(self, budget: float) -> float:
        """Apply irreversible OPFOR TGO repairs and rebuilds once per turn.

        Must run during Game.finish_turn before threat-zone and ATO generation so
        both coalitions plan against revived SAM/EWR/armor sites and mid-turn
        initialize_turn re-entries never double-spend.
        """
        if self.is_player.is_blue or self.game.turn <= 0:
            return budget

        runway_reserve = (
            RUNWAY_REPAIR_COST
            * sum(1 for cp in self.owned_points if cp.runway_can_be_repaired)
            if self.manage_runways
            else 0.0
        )
        ground_share = self.calculate_ground_unit_budget_share()
        air_deficit = self._estimate_air_wing_deficit()
        frontline_deficit = self._estimate_frontline_deficit()
        avail = max(0.0, budget - runway_reserve)

        protected_air = min(air_deficit, avail * (1.0 - ground_share))
        protected_frontline = min(frontline_deficit, avail * ground_share * 0.5)

        if self.manage_front_line:
            repair_cap = max(0.0, avail - protected_air - protected_frontline)
            spent = repair_cap - self.replenish_damaged_tgos(repair_cap)
            budget -= spent

        # Always stamp destruction timers before selecting sites ready to rebuild.
        avail_after_repairs = max(0.0, budget - runway_reserve)
        rebuild_cap = max(
            0.0,
            avail_after_repairs
            - min(frontline_deficit, avail * ground_share)
            - min(air_deficit, avail),
        )
        spent = rebuild_cap - self.replace_destroyed_tgos(rebuild_cap)
        budget -= spent
        return budget

    @staticmethod
    def _is_replaceable_tgo(tgo: TheaterGroundObject) -> bool:
        if isinstance(tgo, (MotorpoolGroundObject, BuildingGroundObject)):
            return False
        if tgo.sea_object or tgo.is_naval_control_point or not tgo.purchasable:
            return False
        if tgo.category not in TGO_REPLACEMENT_PRIORITY:
            return False
        return any(
            u.repairable and u.unit_type is not None and u.unit_type.price > 0
            for u in tgo.units
        )

    def _closest_opposing_cp_distance(self, tgo: TheaterGroundObject) -> float:
        opposing = (
            self.game.theater.enemy_points()
            if self.is_player.is_blue
            else self.game.theater.player_points()
        )
        if not opposing:
            return 0.0
        return min(tgo.position.distance_to_point(cp.position) for cp in opposing)

    def _tgo_priority_key(self, tgo: TheaterGroundObject) -> tuple[int, float]:
        return (
            TGO_REPLACEMENT_PRIORITY.get(tgo.category, 99),
            self._closest_opposing_cp_distance(tgo),
        )

    def _revive_unit(self, tgo: TheaterGroundObject, unit: TheaterUnit) -> None:
        tgo.invalidate_threat_poly()
        if self.events is not None:
            unit.revive(self.events)
            return
        unit.alive = True
        if tgo.is_iads:
            cp = getattr(tgo, "control_point", None)
            coalition = getattr(cp, "coalition", None)
            game = getattr(coalition, "game", None)
            theater = getattr(game, "theater", None)
            iads = getattr(theater, "iads_network", None)
            if iads is not None:
                from game.sim import GameUpdateEvents

                iads.update_tgo(tgo, GameUpdateEvents())

    def replenish_damaged_tgos(self, budget: float) -> float:
        """Repair individual dead units in living damaged OPFOR TGOs."""
        damaged = [
            tgo
            for cp in self.owned_points
            for tgo in cp.ground_objects
            if self._is_replaceable_tgo(tgo) and not tgo.is_dead and tgo.dead_units
        ]
        damaged.sort(key=self._tgo_priority_key)

        for tgo in damaged:
            dead_repairable = sorted(
                (
                    u
                    for u in tgo.dead_units
                    if u.repairable
                    and u.unit_type is not None
                    and u.unit_type.price > 0
                ),
                key=lambda u: u.unit_type.price if u.unit_type is not None else 0,
                reverse=True,
            )
            repaired_count = 0
            for unit in dead_repairable:
                if unit.unit_type is None:
                    continue
                price = unit.unit_type.price
                if price > budget:
                    continue
                budget -= price
                self.game.clear_destroyed_units_near([unit.position])
                self._revive_unit(tgo, unit)
                self.tgos_modified = True
                repaired_count += 1
            if repaired_count > 0:
                self.game.message(
                    f"OPFOR replenished {repaired_count} unit(s) at {tgo.name} "
                    f"({tgo.control_point.name})"
                )
        return budget

    def replenish_air_wing(self, budget: float) -> float:
        """Proactively buy replacement aircraft round-robin for depleted squadrons."""
        opposing = (
            self.game.theater.enemy_points()
            if self.is_player.is_blue
            else self.game.theater.player_points()
        )

        def squadron_sort_key(sq: Squadron) -> tuple[bool, float]:
            threatened = bool(self.threat_zones.threatened(sq.location.position))
            dist = (
                min(
                    sq.location.position.distance_to_point(cp.position)
                    for cp in opposing
                )
                if opposing
                else 0.0
            )
            return (threatened, dist)

        squadrons = sorted(
            (
                sq
                for sq in self.air_wing.iter_squadrons()
                if sq.aircraft.price > 0 and sq.expected_size_next_turn < sq.max_size
            ),
            key=squadron_sort_key,
        )
        if not squadrons:
            return budget

        made_purchase = True
        while made_purchase and budget > 0:
            made_purchase = False
            for sq in squadrons:
                price = sq.aircraft.price
                if price > budget:
                    continue
                if sq.expected_size_next_turn >= sq.max_size:
                    continue
                if not sq.has_aircraft_capacity_for(1):
                    continue
                parking_type = ParkingType().from_squadron(sq)
                if sq.location.unclaimed_parking(parking_type) < 1:
                    continue
                if (
                    sq.pilot_limits_enabled
                    and sq.expected_size_next_turn + 1 > sq.expected_pilots_next_turn
                ):
                    continue
                sq.pending_deliveries += 1
                budget -= price
                made_purchase = True

        return budget

    def replace_destroyed_tgos(self, budget: float) -> float:
        """Replace fully destroyed OPFOR TGOs after a 4-6 random turn cooldown."""
        all_replaceable = [
            tgo
            for cp in self.owned_points
            for tgo in cp.ground_objects
            if self._is_replaceable_tgo(tgo)
        ]
        # Stamp any dead TGOs (including ones from mid-campaign saves) with a
        # staggered 4-6 turn delay before selecting those ready to rebuild.
        for tgo in all_replaceable:
            tgo.update_destruction_timer(self.game.turn)

        ready = [
            tgo
            for tgo in all_replaceable
            if tgo.is_dead
            and tgo.rebuild_ready_turn is not None
            and self.game.turn >= tgo.rebuild_ready_turn
        ]
        ready.sort(key=self._tgo_priority_key)

        for tgo in ready:
            repairable_units = [
                u
                for u in tgo.units
                if u.repairable and u.unit_type is not None and u.unit_type.price > 0
            ]
            cost = sum(
                u.unit_type.price for u in repairable_units if u.unit_type is not None
            )
            if cost <= 0 or cost > budget:
                continue
            budget -= cost
            self.game.clear_destroyed_units_near([u.position for u in repairable_units])
            for unit in repairable_units:
                self._revive_unit(tgo, unit)
            tgo.invalidate_threat_poly()
            tgo.destroyed_on_turn = None
            tgo.rebuild_ready_turn = None
            self.tgos_modified = True
            self.game.message(
                f"OPFOR replaced destroyed {tgo} ({tgo.name}) at "
                f"{tgo.control_point.name}"
            )
        return budget

    def repair_runways(self, budget: float) -> float:
        for control_point in self.owned_points:
            if budget < RUNWAY_REPAIR_COST:
                break
            if control_point.runway_can_be_repaired:
                control_point.begin_runway_repair()
                budget -= RUNWAY_REPAIR_COST
                if self.is_player.is_blue:
                    self.game.message(
                        "We have begun repairing the runway at " f"{control_point}"
                    )
                else:
                    self.game.message(
                        "OPFOR has begun repairing the runway at " f"{control_point}"
                    )
        return budget

    def affordable_ground_unit_of_class(
        self, budget: float, unit_class: UnitClass
    ) -> Optional[GroundUnitType]:
        faction_units = set(self.faction.frontline_units) | set(
            self.faction.artillery_units
        )
        of_class = {u for u in faction_units if u.unit_class is unit_class}

        # faction has no access to needed unit type, take a random unit
        if not of_class:
            of_class = faction_units

        affordable_units = [u for u in of_class if u.price <= budget]
        if not affordable_units:
            return None
        return random.choice(affordable_units)

    def reinforce_front_line(self, budget: float) -> float:
        if not self.faction.frontline_units and not self.faction.artillery_units:
            return budget

        # TODO: Attempt to transfer from reserves.

        while budget > 0:
            cp = self.ground_reinforcement_candidate()
            if cp is None:
                break

            most_needed_type = self.most_needed_unit_class(cp)
            unit = self.affordable_ground_unit_of_class(budget, most_needed_type)
            if unit is None:
                # Can't afford any more units.
                break

            budget -= unit.price
            cp.ground_unit_orders.order({unit: 1})

        return budget

    def most_needed_unit_class(self, cp: ControlPoint) -> UnitClass:
        worst_balanced: Optional[UnitClass] = None
        worst_fulfillment = math.inf
        for unit_class in UnitClass:
            if not self.faction.has_access_to_unit_class(unit_class):
                continue

            current_ratio = self.cost_ratio_of_ground_unit(cp, unit_class)
            desired_ratio = (
                self.faction.doctrine.ground_unit_procurement_ratios.for_unit_class(
                    unit_class
                )
            )
            if not desired_ratio:
                continue
            if current_ratio >= desired_ratio:
                continue
            fulfillment = current_ratio / desired_ratio
            if fulfillment < worst_fulfillment:
                worst_fulfillment = fulfillment
                worst_balanced = unit_class
        if worst_balanced is None:
            return UnitClass.TANK
        return worst_balanced

    @staticmethod
    def fulfill_aircraft_request(
        squadrons: list[Squadron], quantity: int, budget: float
    ) -> Tuple[float, bool]:
        for squadron in squadrons:
            price = squadron.aircraft.price * quantity
            # Final check to make sure the number of aircraft won't exceed the number of available pilots
            # after fulfilling this aircraft request.
            if (
                squadron.pilot_limits_enabled
                and squadron.expected_size_next_turn + quantity
                > squadron.expected_pilots_next_turn
            ):
                continue
            if price > budget:
                continue

            squadron.pending_deliveries += quantity
            budget -= price
            return budget, True
        return budget, False

    def purchase_aircraft(self, budget: float) -> float:
        for request in self.game.coalition_for(self.is_player).procurement_requests:
            squadrons = list(self.best_squadrons_for(request))
            if not squadrons:
                # No airbases in range of this request. Skip it.
                continue
            budget, fulfilled = self.fulfill_aircraft_request(
                squadrons, request.number, budget
            )
        return budget

    @property
    def owned_points(self) -> List[ControlPoint]:
        if self.is_player.is_blue:
            return self.game.theater.player_points()
        else:
            return self.game.theater.enemy_points()

    def best_squadrons_for(
        self, request: AircraftProcurementRequest
    ) -> Iterator[Squadron]:
        threatened = []
        for squadron in self.air_wing.best_squadrons_for(
            request.near,
            request.task_capability,
            request.number,
            request.heli,
            this_turn=False,
        ):
            parking_type = ParkingType().from_squadron(squadron)

            if not squadron.can_provide_pilots(request.number):
                continue
            if squadron.location.unclaimed_parking(parking_type) < request.number:
                continue
            if not squadron.has_aircraft_capacity_for(request.number):
                continue
            if self.threat_zones.threatened(squadron.location.position):
                threatened.append(squadron)
                continue
            yield squadron
        yield from threatened

    def ground_reinforcement_candidate(self) -> Optional[ControlPoint]:
        worst_supply = math.inf
        understaffed: Optional[ControlPoint] = None

        # Prefer to buy front line units at active front lines that are not
        # already overloaded.
        for cp in self.owned_points:
            if not cp.has_active_frontline:
                continue

            if not cp.has_ground_unit_source(self.game):
                # No source of ground units, so can't buy anything.
                continue

            reserves_factor = (
                self.game.settings.frontline_reserves_factor
                if self.is_player.is_blue
                else self.game.settings.frontline_reserves_factor_red
            )
            fr_factor = reserves_factor / 100.0
            purchase_target = cp.frontline_unit_count_limit * fr_factor
            allocated = cp.allocated_ground_units(
                self.game.coalition_for(self.is_player).transfers
            )
            if allocated.total >= purchase_target:
                # Control point is already sufficiently defended.
                continue
            if allocated.total < worst_supply:
                worst_supply = allocated.total
                understaffed = cp

        if understaffed is not None:
            return understaffed

        # Otherwise buy reserves, but don't exceed the amount defined in the settings.
        # These units do not exist in the world until the CP becomes
        # connected to an active front line, at which point all these units
        # will suddenly appear at the gates of the newly captured CP.
        #
        # To avoid sudden overwhelming numbers of units we avoid buying
        # many.
        #
        # Also, do not bother buying units at bases that will never connect
        # to a front line.
        for cp in self.owned_points:
            if cp.is_global:
                continue
            if not cp.can_recruit_ground_units(self.game):
                continue

            allocated = cp.allocated_ground_units(
                self.game.coalition_for(self.is_player).transfers
            )
            target = (
                self.game.settings.reserves_procurement_target
                if self.is_player.is_blue
                else self.game.settings.reserves_procurement_target_red
            )
            if allocated.total >= target:
                continue

            if allocated.total < worst_supply:
                worst_supply = allocated.total
                understaffed = cp

        return understaffed

    def cost_ratio_of_ground_unit(
        self, control_point: ControlPoint, unit_class: UnitClass
    ) -> float:
        allocations = control_point.allocated_ground_units(
            self.game.coalition_for(self.is_player).transfers
        )
        class_cost = 0
        total_cost = 0
        for unit_type, count in allocations.all.items():
            cost = unit_type.price * count
            total_cost += cost
            if unit_type.unit_class is unit_class:
                class_cost += cost
        if not total_cost:
            return 0
        return class_cost / total_cost
