from __future__ import annotations

import math
import random
import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Iterator, List, Optional, TYPE_CHECKING, Tuple, TypeVar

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
    from dcs.mapping import Point
    from game import Game
    from game.ato import FlightType
    from game.factions.faction import Faction
    from game.sim import GameUpdateEvents
    from game.squadrons import Squadron
    from game.theater.theatergroup import TheaterUnit

_T = TypeVar("_T")

TGO_CATEGORY_WEIGHTS: dict[str, float] = {
    "armor": 2.0,
    "aa": 1.0,
    "ewr": 0.5,
}
TGO_FRONTLINE_DISTANCE_SCALE_KM: float = 60.0
TGO_FRONTLINE_DISTANCE_POWER: float = 1.5
TGO_OVERDUE_WEIGHT_PER_TURN: float = 0.15
TGO_UNIT_PRICE_LOG_WEIGHT: float = 0.10
RESERVE_FRONTLINE_PENALTY_SCALE: float = 0.5
RESERVE_FRONTLINE_HALF_DIST_KM: float = 150.0


def _weighted_order(items: list[_T], weight_fn: Callable[[_T], float]) -> list[_T]:
    """Return items ordered by weighted random draw without replacement."""
    keyed: list[tuple[float, int, _T]] = []
    for idx, item in enumerate(items):
        weight = max(weight_fn(item), 1e-9)
        u = random.random()
        draw = -math.log(u if u > 0.0 else 1e-12) / weight
        keyed.append((draw, idx, item))
    keyed.sort(key=lambda entry: (entry[0], entry[1]))
    return [entry[2] for entry in keyed]


_AA_SYSTEM_PATTERN = re.compile(
    r"\b(SA-\d+[A-Z]?|S-\d{3}|HQ-\d+|Patriot|Hawk|Rapier|Roland|NASAMS|Pantsir|Tor|"
    r"Tunguska|Shilka|Gepard|KS-19|ZU-23|ZSU-23-4|Avenger|Chaparral|Crotale|Bofors)\b",
    re.IGNORECASE,
)
_UPPER_PREFIXES = ("sa-", "s-", "hq-", "ks-", "zu-", "zsu-")


def _describe_tgo_type(tgo: TheaterGroundObject) -> str:
    """Return a concise human-readable system label for Info Panel messages."""
    if tgo.category == "ewr":
        return "EWR"

    ranked_units = sorted(
        (u for u in tgo.units if u.unit_type is not None),
        key=lambda u: u.unit_type.price if u.unit_type is not None else 0,
        reverse=True,
    )

    if tgo.category == "armor":
        for unit in ranked_units:
            label = str(
                getattr(unit.unit_type, "display_name", None)
                or getattr(unit, "name", "")
                or ""
            ).strip()
            if label:
                return label
        return "Armor"

    if tgo.category == "aa":
        for unit in ranked_units:
            raw = str(
                getattr(unit.unit_type, "display_name", None)
                or getattr(unit, "name", "")
                or ""
            )
            cleaned = re.sub(r"\([^)]*\)", "", raw)
            match = _AA_SYSTEM_PATTERN.search(cleaned)
            if match:
                token = match.group(1)
                if token.lower().startswith(_UPPER_PREFIXES):
                    return token.upper()
                return token
        for group in getattr(tgo, "groups", ()):
            gname = str(getattr(group, "name", "") or "")
            m = re.search(r"\((SAM|SHORAD|AAA)\)", gname, re.IGNORECASE)
            if m:
                return m.group(1).upper()
        return "AA"

    return tgo.category.upper()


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

    def _opfor_max_rebuilds(self) -> int:
        return int(getattr(self.game.settings, "opfor_max_tgo_rebuilds_per_turn", 2))

    def _opfor_max_unit_repairs(self) -> int:
        return int(
            getattr(self.game.settings, "opfor_max_tgo_unit_repairs_per_turn", 3)
        )

    def _opfor_repair_turn_bounds(self) -> tuple[int, int]:
        min_t = int(getattr(self.game.settings, "opfor_tgo_repair_min_turns", 3))
        max_t = int(getattr(self.game.settings, "opfor_tgo_repair_max_turns", 6))
        return min(min_t, max_t), max(min_t, max_t)

    def _opfor_rebuild_turn_bounds(self) -> tuple[int, int]:
        min_t = int(getattr(self.game.settings, "opfor_tgo_rebuild_min_turns", 6))
        max_t = int(getattr(self.game.settings, "opfor_tgo_rebuild_max_turns", 9))
        return min(min_t, max_t), max(min_t, max_t)

    def _all_replaceable_tgos(self) -> list[TheaterGroundObject]:
        return [
            tgo
            for cp in self.owned_points
            for tgo in cp.ground_objects
            if self._is_replaceable_tgo(tgo)
        ]

    def spend_tgo_budget(self, budget: float) -> float:
        """Apply irreversible OPFOR TGO repairs and rebuilds once per turn.

        Must run during Game.finish_turn before threat-zone and ATO generation so
        both coalitions plan against revived SAM/EWR/armor sites and mid-turn
        initialize_turn re-entries never double-spend.
        """
        if self.is_player.is_blue or self.game.turn <= 0:
            return budget

        initial_budget = budget
        repaired_units_total = 0
        rebuilt_sites_total = 0

        repair_min, repair_max = self._opfor_repair_turn_bounds()
        rebuild_min, rebuild_max = self._opfor_rebuild_turn_bounds()
        all_replaceable = self._all_replaceable_tgos()
        for tgo in all_replaceable:
            tgo.update_unit_repair_timers(self.game.turn, repair_min, repair_max)
            tgo.update_destruction_timer(self.game.turn, rebuild_min, rebuild_max)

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

        # Protect 100% of frontline ground deficit before AA/EWR TGO spending.
        protected_frontline = min(frontline_deficit, avail)
        avail_after_frontline = max(0.0, avail - protected_frontline)
        protected_air = min(air_deficit, avail_after_frontline * (1.0 - ground_share))

        if self.manage_front_line:
            repair_cap = max(0.0, avail_after_frontline - protected_air)
            rem, repaired_units_total = self._replenish_damaged_tgos_counted(
                repair_cap, all_replaceable
            )
            budget -= repair_cap - rem

        # Stamp was already applied above; rebuild ready destroyed sites.
        avail_after_repairs = max(0.0, budget - runway_reserve)
        rebuild_cap = max(
            0.0,
            avail_after_repairs
            - min(frontline_deficit, avail_after_repairs)
            - min(air_deficit, avail_after_repairs),
        )
        rem, rebuilt_sites_total = self._replace_destroyed_tgos_counted(
            rebuild_cap, all_replaceable
        )
        budget -= rebuild_cap - rem

        tgo_spent = initial_budget - budget
        pending_units = 0
        next_repair: Optional[int] = None
        pending_sites = 0
        next_rebuild: Optional[int] = None
        for tgo in all_replaceable:
            if tgo.is_dead:
                if tgo.rebuild_ready_turn is not None:
                    pending_sites += 1
                    if next_rebuild is None or tgo.rebuild_ready_turn < next_rebuild:
                        next_rebuild = tgo.rebuild_ready_turn
            else:
                for unit in tgo.dead_units:
                    if not unit.repairable:
                        continue
                    r_turn = getattr(unit, "repair_ready_turn", None)
                    if r_turn is not None:
                        pending_units += 1
                        if next_repair is None or r_turn < next_repair:
                            next_repair = r_turn

        if tgo_spent > 0 or pending_units > 0 or pending_sites > 0:
            rep_note = f" (next T{next_repair})" if next_repair is not None else ""
            reb_note = f" (next T{next_rebuild})" if next_rebuild is not None else ""
            self.game.message(
                f"OPFOR TGO summary: spent ${tgo_spent:.0f}M "
                f"(repaired {repaired_units_total} unit(s), rebuilt "
                f"{rebuilt_sites_total} site(s)) | Budget: ${budget:.0f}M | "
                f"Pending: {pending_units} unit repair(s){rep_note}, "
                f"{pending_sites} site rebuild(s){reb_note}"
            )
        return budget

    @staticmethod
    def _is_replaceable_tgo(tgo: TheaterGroundObject) -> bool:
        if isinstance(tgo, (MotorpoolGroundObject, BuildingGroundObject)):
            return False
        if tgo.sea_object or tgo.is_naval_control_point or not tgo.purchasable:
            return False
        if tgo.category not in TGO_CATEGORY_WEIGHTS:
            return False
        return any(
            u.repairable and u.unit_type is not None and u.unit_type.price > 0
            for u in tgo.units
        )

    def _frontline_reference_points(self) -> list[Point]:
        """Return active frontline positions, falling back to opposing CPs."""
        conflicts_fn = getattr(self.game.theater, "conflicts", None)
        if callable(conflicts_fn):
            frontline_positions = [fl.position for fl in conflicts_fn()]
            if frontline_positions:
                return frontline_positions
        opposing = (
            self.game.theater.enemy_points()
            if self.is_player.is_blue
            else self.game.theater.player_points()
        )
        return [cp.position for cp in opposing]

    @staticmethod
    def _distance_to_frontline(pos: Point, refs: list[Point]) -> float:
        if not refs:
            return 0.0
        return min(pos.distance_to_point(ref) for ref in refs)

    def _tgo_selection_weight(
        self,
        tgo: TheaterGroundObject,
        dist_m: float,
        ready_turn: Optional[int],
        unit_price: float = 0.0,
    ) -> float:
        cat_weight = TGO_CATEGORY_WEIGHTS.get(tgo.category, 0.25)
        dist_km = max(0.0, dist_m / 1000.0)
        dist_weight = 1.0 / (
            1.0
            + (dist_km / TGO_FRONTLINE_DISTANCE_SCALE_KM)
            ** TGO_FRONTLINE_DISTANCE_POWER
        )
        overdue_turns = (
            max(0, self.game.turn - ready_turn) if ready_turn is not None else 0
        )
        overdue_factor = 1.0 + TGO_OVERDUE_WEIGHT_PER_TURN * overdue_turns
        price_factor = (
            1.0 + TGO_UNIT_PRICE_LOG_WEIGHT * math.log1p(max(0.0, unit_price))
            if unit_price > 0.0
            else 1.0
        )
        return cat_weight * dist_weight * overdue_factor * price_factor

    @staticmethod
    def _reserve_priority_score(total: int, target: int, dist_m: float) -> float:
        fill_ratio = total / target
        dist_km = max(0.0, dist_m / 1000.0)
        dist_penalty = RESERVE_FRONTLINE_PENALTY_SCALE * (
            dist_km / (dist_km + RESERVE_FRONTLINE_HALF_DIST_KM)
        )
        return fill_ratio + dist_penalty

    def _revive_unit(self, tgo: TheaterGroundObject, unit: TheaterUnit) -> None:
        unit.repair_ready_turn = None
        tgo.invalidate_threat_poly()
        if self.events is not None:
            unit.revive(self.events)
            unit.repair_ready_turn = None
            return
        unit.alive = True
        unit.repair_ready_turn = None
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
        all_replaceable = self._all_replaceable_tgos()
        repair_min, repair_max = self._opfor_repair_turn_bounds()
        for tgo in all_replaceable:
            tgo.update_unit_repair_timers(self.game.turn, repair_min, repair_max)
        remaining, _repaired = self._replenish_damaged_tgos_counted(
            budget, all_replaceable
        )
        return remaining

    def _replenish_damaged_tgos_counted(
        self, budget: float, all_replaceable: list[TheaterGroundObject]
    ) -> tuple[float, int]:
        """Repair eligible dead units in living damaged OPFOR TGOs with caps & priority."""
        refs = self._frontline_reference_points()
        tgo_dist_m: dict[int, float] = {}
        candidates: list[tuple[TheaterGroundObject, TheaterUnit]] = []
        for tgo in all_replaceable:
            if tgo.is_dead:
                continue
            for unit in tgo.dead_units:
                if (
                    not unit.repairable
                    or unit.unit_type is None
                    or unit.unit_type.price <= 0
                ):
                    continue
                ready_turn = getattr(unit, "repair_ready_turn", None)
                if ready_turn is not None and self.game.turn >= ready_turn:
                    tgo_id = id(tgo)
                    if tgo_id not in tgo_dist_m:
                        tgo_dist_m[tgo_id] = self._distance_to_frontline(
                            tgo.position, refs
                        )
                    candidates.append((tgo, unit))

        ordered = _weighted_order(
            candidates,
            lambda item: self._tgo_selection_weight(
                item[0],
                tgo_dist_m[id(item[0])],
                getattr(item[1], "repair_ready_turn", None),
                (
                    float(item[1].unit_type.price)
                    if item[1].unit_type is not None
                    else 0.0
                ),
            ),
        )

        max_repairs = self._opfor_max_unit_repairs()
        repaired_total = 0
        repaired_per_tgo: dict[TheaterGroundObject, int] = {}

        for tgo, unit in ordered:
            if max_repairs > 0 and repaired_total >= max_repairs:
                break
            if unit.unit_type is None:
                continue
            price = unit.unit_type.price
            if price > budget:
                continue
            budget -= price
            self.game.clear_destroyed_units_near([unit.position])
            self._revive_unit(tgo, unit)
            self.tgos_modified = True
            repaired_total += 1
            repaired_per_tgo[tgo] = repaired_per_tgo.get(tgo, 0) + 1

        for tgo, count in repaired_per_tgo.items():
            self.game.message(
                f"OPFOR repaired {count} unit(s) at {tgo.name} "
                f"({tgo.control_point.name}) ({_describe_tgo_type(tgo)})"
            )
        return budget, repaired_total

    def replenish_air_wing(self, budget: float) -> float:
        """Proactively buy replacement aircraft round-robin for depleted squadrons."""
        refs = self._frontline_reference_points()

        def squadron_sort_key(sq: Squadron) -> tuple[bool, float]:
            threatened = bool(self.threat_zones.threatened(sq.location.position))
            dist = self._distance_to_frontline(sq.location.position, refs)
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
        """Replace fully destroyed OPFOR TGOs after a random turn cooldown."""
        all_replaceable = self._all_replaceable_tgos()
        rebuild_min, rebuild_max = self._opfor_rebuild_turn_bounds()
        for tgo in all_replaceable:
            tgo.update_destruction_timer(self.game.turn, rebuild_min, rebuild_max)
        remaining, _rebuilt = self._replace_destroyed_tgos_counted(
            budget, all_replaceable
        )
        return remaining

    def _replace_destroyed_tgos_counted(
        self, budget: float, all_replaceable: list[TheaterGroundObject]
    ) -> tuple[float, int]:
        """Rebuild ready destroyed OPFOR TGOs respecting priority and per-turn cap."""
        ready = [
            tgo
            for tgo in all_replaceable
            if tgo.is_dead
            and tgo.rebuild_ready_turn is not None
            and self.game.turn >= tgo.rebuild_ready_turn
        ]
        refs = self._frontline_reference_points()
        tgo_dist_m = {
            id(tgo): self._distance_to_frontline(tgo.position, refs) for tgo in ready
        }
        ordered = _weighted_order(
            ready,
            lambda tgo: self._tgo_selection_weight(
                tgo,
                tgo_dist_m[id(tgo)],
                tgo.rebuild_ready_turn,
            ),
        )

        max_rebuilds = self._opfor_max_rebuilds()
        rebuilt_total = 0

        for tgo in ordered:
            if max_rebuilds > 0 and rebuilt_total >= max_rebuilds:
                break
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
            rebuilt_total += 1
            self.game.message(
                f"OPFOR rebuilt destroyed {tgo.name} ({tgo.control_point.name}) "
                f"({_describe_tgo_type(tgo)})"
            )
        return budget, rebuilt_total

    def repair_runways(self, budget: float) -> float:
        control_points = self.owned_points
        if not self.is_player.is_blue:
            refs = self._frontline_reference_points()
            control_points = sorted(
                control_points,
                key=lambda cp: self._distance_to_frontline(cp.position, refs),
            )
        for control_point in control_points:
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
        if budget <= 0 or (
            not self.faction.frontline_units and not self.faction.artillery_units
        ):
            return budget

        # TODO: Attempt to transfer from reserves.
        faction_units = list(
            set(self.faction.frontline_units) | set(self.faction.artillery_units)
        )
        units_by_class: dict[UnitClass, list[GroundUnitType]] = defaultdict(list)
        for u in faction_units:
            units_by_class[u.unit_class].append(u)

        accessible_classes: list[tuple[UnitClass, float]] = []
        for unit_class in UnitClass:
            if not self.faction.has_access_to_unit_class(unit_class):
                continue
            desired_ratio = (
                self.faction.doctrine.ground_unit_procurement_ratios.for_unit_class(
                    unit_class
                )
            )
            if desired_ratio:
                accessible_classes.append((unit_class, desired_ratio))

        transfers = self.game.coalition_for(self.is_player).transfers
        owned = self.owned_points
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

        frontline_cps: list[tuple[ControlPoint, float]] = []
        reserve_cps: list[ControlPoint] = []
        for cp in owned:
            if cp.has_active_frontline and cp.has_ground_unit_source(self.game):
                frontline_cps.append((cp, cp.frontline_unit_count_limit * fr_factor))
            if not cp.is_global and cp.can_recruit_ground_units(self.game):
                reserve_cps.append(cp)

        if not frontline_cps and not reserve_cps:
            return budget

        reserve_dist_m: dict[int, float] = {}
        if not self.is_player.is_blue and reserve_cps:
            refs = self._frontline_reference_points()
            reserve_dist_m = {
                id(cp): self._distance_to_frontline(cp.position, refs)
                for cp in reserve_cps
            }

        allocated_total: dict[int, int] = {}
        total_cost: dict[int, float] = {}
        class_costs: dict[int, dict[UnitClass, float]] = {}
        for cp in (cp for cp, _ in frontline_cps):
            cp_id = id(cp)
            alloc = cp.allocated_ground_units(transfers)
            allocated_total[cp_id] = alloc.total
            costs: dict[UnitClass, float] = defaultdict(float)
            cp_total = 0.0
            for unit_type, count in alloc.all.items():
                cost = unit_type.price * count
                cp_total += cost
                costs[unit_type.unit_class] += cost
            total_cost[cp_id] = cp_total
            class_costs[cp_id] = costs
        for cp in reserve_cps:
            cp_id = id(cp)
            if cp_id in allocated_total:
                continue
            alloc = cp.allocated_ground_units(transfers)
            allocated_total[cp_id] = alloc.total
            costs = defaultdict(float)
            cp_total = 0.0
            for unit_type, count in alloc.all.items():
                cost = unit_type.price * count
                cp_total += cost
                costs[unit_type.unit_class] += cost
            total_cost[cp_id] = cp_total
            class_costs[cp_id] = costs

        while budget > 0:
            understaffed: Optional[ControlPoint] = None
            worst_supply = math.inf
            for cp, purchase_target in frontline_cps:
                total = allocated_total[id(cp)]
                if total >= purchase_target:
                    continue
                if total < worst_supply:
                    worst_supply = total
                    understaffed = cp

            if understaffed is None:
                if self.is_player.is_blue:
                    for cp in reserve_cps:
                        total = allocated_total[id(cp)]
                        if total >= reserve_target:
                            continue
                        if total < worst_supply:
                            worst_supply = total
                            understaffed = cp
                else:
                    worst_score = math.inf
                    for cp in reserve_cps:
                        cp_id = id(cp)
                        total = allocated_total[cp_id]
                        if total >= reserve_target:
                            continue
                        score = self._reserve_priority_score(
                            total, reserve_target, reserve_dist_m[cp_id]
                        )
                        if score < worst_score:
                            worst_score = score
                            understaffed = cp

            if understaffed is None:
                break

            understaffed_id = id(understaffed)
            worst_balanced: Optional[UnitClass] = None
            worst_fulfillment = math.inf
            cp_total_cost = total_cost[understaffed_id]
            cp_class_costs = class_costs[understaffed_id]
            for unit_class, desired_ratio in accessible_classes:
                current_ratio = (
                    cp_class_costs[unit_class] / cp_total_cost if cp_total_cost else 0.0
                )
                if current_ratio >= desired_ratio:
                    continue
                fulfillment = current_ratio / desired_ratio
                if fulfillment < worst_fulfillment:
                    worst_fulfillment = fulfillment
                    worst_balanced = unit_class
            most_needed_type = (
                worst_balanced if worst_balanced is not None else UnitClass.TANK
            )

            of_class = units_by_class.get(most_needed_type) or faction_units
            affordable_units = [u for u in of_class if u.price <= budget]
            if not affordable_units:
                # Can't afford any more units.
                break
            unit = random.choice(affordable_units)

            budget -= unit.price
            understaffed.ground_unit_orders.order({unit: 1})
            allocated_total[understaffed_id] += 1
            total_cost[understaffed_id] += unit.price
            cp_class_costs[unit.unit_class] += unit.price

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
        refs = self._frontline_reference_points() if not self.is_player.is_blue else []
        worst_score = math.inf
        target = (
            self.game.settings.reserves_procurement_target
            if self.is_player.is_blue
            else self.game.settings.reserves_procurement_target_red
        )
        for cp in self.owned_points:
            if cp.is_global:
                continue
            if not cp.can_recruit_ground_units(self.game):
                continue

            allocated = cp.allocated_ground_units(
                self.game.coalition_for(self.is_player).transfers
            )
            if allocated.total >= target:
                continue

            if self.is_player.is_blue:
                if allocated.total < worst_supply:
                    worst_supply = allocated.total
                    understaffed = cp
            else:
                score = self._reserve_priority_score(
                    allocated.total,
                    target,
                    self._distance_to_frontline(cp.position, refs),
                )
                if score < worst_score:
                    worst_score = score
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
