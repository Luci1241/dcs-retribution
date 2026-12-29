from __future__ import annotations

import itertools
import logging
import math
from collections.abc import Callable, Iterable, Iterator
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from enum import Enum
from typing import Any, List, Optional, TYPE_CHECKING, Union, cast
from uuid import UUID

from dcs.countries import (
    Switzerland,
    USAFAggressors,
    UnitedNationsPeacekeepers,
    country_dict,
)
from dcs.country import Country
from dcs.mapping import Point
from dcs.task import CAP, CAS, PinpointStrike
from dcs.vehicles import AirDefence

from game.ato.closestairfields import ObjectiveDistanceCache
from game.ground_forces.ai_ground_planner import (
    GroundPlanner,
    deployable_armor,
    is_hostile_control_point,
)
from game.models.game_stats import GameStats
from game.plugins import LuaPluginManager
from game.utils import Distance
from pydcs_extensions.ch_aim174b import set_ch_aim174b_active
from . import naming, persistency
from .ato import Flight
from .ato.flighttype import FlightType
from .campaignloader import CampaignAirWingConfig
from .coalition import Coalition
from .db.gamedb import GameDb
from .dcs.countries import country_with_name
from .infos.information import Information
from .lasercodes.lasercoderegistry import LaserCodeRegistry
from .profiling import logged_duration
from .settings import Settings
from .spatialindex import LiveUnitIndex
from .theater import ConflictTheater, Player
from .theater.bullseye import Bullseye
from .theater.theatergroundobject import (
    EwrGroundObject,
    SamGroundObject,
    TheaterGroundObject,
)
from .theater.transitnetwork import TransitNetwork, TransitNetworkBuilder
from .timeofday import TimeOfDay
from .weather.conditions import Conditions

if TYPE_CHECKING:
    from .ato.airtaaskingorder import AirTaskingOrder
    from .ato.package import Package
    from .factions.faction import Faction
    from .ground_forces.combat_stance import CombatStance
    from .navmesh import NavMesh
    from .sim import GameUpdateEvents
    from .squadrons import AirWing
    from .theater import ControlPoint
    from .threatzones import ThreatZones

COMMISION_UNIT_VARIETY = 4
COMMISION_LIMITS_SCALE = 1.5
COMMISION_LIMITS_FACTORS = {
    PinpointStrike: 10,
    CAS: 5,
    CAP: 8,
    AirDefence: 8,
}

COMMISION_AMOUNTS_SCALE = 1.5
COMMISION_AMOUNTS_FACTORS = {
    PinpointStrike: 3,
    CAS: 1,
    CAP: 2,
    AirDefence: 0.8,
}

PLAYER_INTERCEPT_GLOBAL_PROBABILITY_BASE = 30
PLAYER_INTERCEPT_GLOBAL_PROBABILITY_LOG = 2
PLAYER_BASEATTACK_THRESHOLD = 0.4

# amount of strength player bases recover for the turn
PLAYER_BASE_STRENGTH_RECOVERY = 0.2

# amount of strength enemy bases recover for the turn
ENEMY_BASE_STRENGTH_RECOVERY = 0.05

# cost of AWACS for single operation
AWACS_BUDGET_COST = 4

# Bonus multiplier logarithm base
PLAYER_BUDGET_IMPORTANCE_LOG = 2


class TurnState(Enum):
    WIN = 0
    LOSS = 1
    CONTINUE = 2


@dataclass(frozen=True)
class PackageRebuildResult:
    player: Player
    cancelled_packages: int
    aborted_flights: int
    preserved_packages: int
    replanned_preserved_packages: int
    replanned_preserved_flights: int
    skipped_custom_flights: int
    skipped_active_flights: int
    planned_packages: int
    failed_preserved_packages: list[tuple[Package, str]]


class Game:
    scenery_clear_zones: List[Point]

    def __init__(
        self,
        player_faction: Faction,
        enemy_faction: Faction,
        theater: ConflictTheater,
        air_wing_config: CampaignAirWingConfig,
        start_date: datetime,
        start_time: time | None,
        settings: Settings,
        player_budget: float,
        enemy_budget: float,
        campaign_name: Optional[str] = None,
    ) -> None:
        self.settings = settings
        self.theater = theater
        self.campaign_name = campaign_name
        self.turn = 0
        # NB: This is the *start* date. It is never updated.
        self.date = date(start_date.year, start_date.month, start_date.day)
        self.game_stats = GameStats()
        self.notes = ""
        self.ground_planners: dict[UUID, GroundPlanner] = {}
        self.informations: list[Information] = []
        self.message("Game Start", "-" * 40)
        # Culling Zones are for areas around points of interest that contain things we may not wish to cull.
        self.__culling_zones: List[Point] = []
        self.__destroyed_units: list[dict[str, Union[float, str]]] = []
        self.savepath = ""
        self.current_unit_id = 0
        self.current_group_id = 0
        self.name_generator = naming.namegen
        self.laser_code_registry = LaserCodeRegistry()

        self.db = GameDb()

        if start_time is None:
            self.time_of_day_offset_for_start_time = list(TimeOfDay).index(
                TimeOfDay.Day
            )
        else:
            self.time_of_day_offset_for_start_time = list(TimeOfDay).index(
                self.theater.daytime_map.best_guess_time_of_day_at(start_time)
            )
        self.conditions = self.generate_conditions(forced_time=start_time)

        self.sanitize_sides(player_faction, enemy_faction)
        self.blue = Coalition(self, player_faction, player_budget, player=Player.BLUE)
        self.red = Coalition(self, enemy_faction, enemy_budget, player=Player.RED)
        neutral_faction = deepcopy(player_faction)
        neutral_faction.country = self.neutral_country
        self.neutral = Coalition(self, neutral_faction, 0, player=Player.NEUTRAL)
        self.blue.set_opponent(self.red)
        self.red.set_opponent(self.blue)

        for control_point in self.theater.controlpoints:
            control_point.finish_init(self)

        self.blue.configure_default_air_wing(air_wing_config)
        self.red.configure_default_air_wing(air_wing_config)

        # Side, control point, mission type
        self.pretense_ground_supply: dict[int, dict[str, List[str]]] = {1: {}, 2: {}}
        self.pretense_ground_assault: dict[int, dict[str, List[str]]] = {1: {}, 2: {}}
        self.pretense_air: dict[int, dict[str, dict[FlightType, List[str]]]] = {
            1: {},
            2: {},
        }
        self.pretense_air_groups: dict[str, Flight] = {}
        self.pretense_carrier_zones: List[str] = []
        self.debriefing_history: list[Any] = []
        self.ato_rebuild_dirty: set[Player] = set()
        self.frontline_stance_overrides: set[tuple[UUID, UUID]] = set()

        self.on_load(game_still_initializing=True)

    def __setstate__(self, state: dict[str, Any]) -> None:
        self.__dict__.update(state)
        # Heal carcass lists bloated by old saves. Guarded like laser_code_registry
        # below: __destroyed_units postdates the oldest saves, so a pre-2020 save
        # arrives without it and must not AttributeError here.
        if hasattr(self, "_Game__destroyed_units"):
            self._dedup_destroyed_units()
        if not hasattr(self, "laser_code_registry"):
            self.laser_code_registry = LaserCodeRegistry()
            for front_line in self.theater.conflicts():
                front_line.laser_code = self.laser_code_registry.alloc_laser_code()
        if not hasattr(self, "debriefing_history"):
            self.debriefing_history = []
        if not hasattr(self, "ato_rebuild_dirty"):
            self.ato_rebuild_dirty = set()
        if not hasattr(self, "frontline_stance_overrides"):
            self.frontline_stance_overrides = set()
        # Regenerate any state that was not persisted.
        self.on_load()

    @property
    def coalitions(self) -> Iterator[Coalition]:
        yield self.blue
        yield self.red

    def point_in_world(self, x: float, y: float) -> Point:
        return Point(x, y, self.theater.terrain)

    def ato_for(self, player: Player) -> AirTaskingOrder:
        return self.coalition_for(player).ato

    def transit_network_for(self, player: Player) -> TransitNetwork:
        return self.coalition_for(player).transit_network

    def generate_conditions(self, forced_time: time | None = None) -> Conditions:
        return Conditions.generate(
            self.theater,
            self.current_day,
            self.current_turn_time_of_day,
            self.settings,
            forced_time=forced_time,
        )

    @staticmethod
    def sanitize_sides(player_faction: Faction, enemy_faction: Faction) -> None:
        """
        Make sure the opposing factions are using different countries
        :return:
        """
        # TODO: This should just be rejected and sent back to the user to fix.
        # This isn't always something that the original faction can support.
        if player_faction.country == enemy_faction.country:
            if player_faction.country.name == "USA":
                enemy_faction.country = country_with_name("USAF Aggressors")
            elif player_faction.country.name == "Russia":
                enemy_faction.country = country_with_name("USSR")
            else:
                enemy_faction.country = country_with_name("Russia")

    def faction_for(self, player: Player) -> Faction:
        return self.coalition_for(player).faction

    def air_wing_for(self, player: Player) -> AirWing:
        return self.coalition_for(player).air_wing

    def repropagate_qra_reserves(self, old_ownfor: int, old_opfor: int) -> None:
        """Re-apply changed QRA-reserve defaults to existing squadrons.

        Called when the OWNFOR/OPFOR QRA defaults are edited mid-campaign. The
        ``old_*`` values are the defaults before the change; the new values are
        read from the current settings. OWNFOR maps to the blue wing, OPFOR to red.
        """
        blue_changed = self.blue.air_wing.repropagate_qra_reserve(
            old_ownfor, self.settings.ownfor_default_qra_reserve
        )
        red_changed = self.red.air_wing.repropagate_qra_reserve(
            old_opfor, self.settings.opfor_default_qra_reserve
        )
        if hasattr(self, "set_ato_rebuild_dirty"):
            if blue_changed:
                self.set_ato_rebuild_dirty(True, Player.BLUE)
            if red_changed:
                self.set_ato_rebuild_dirty(True, Player.RED)

    @property
    def neutral_country(self) -> Country:
        """Return the best fitting country to use for the neutral coalition.

        Returns the first candidate whose id is not already claimed by a
        belligerent. The in-use set spans every squadron's own country (#627
        per-squadron countries), not just the two faction primaries, so a CJTF
        side that fields e.g. a Swiss or UN squadron does not also hand that
        nation to the neutral coalition -- which would place one country on two
        coalitions (an unloadable .miz) and misfile neutral statics / break DCS
        capture triggers keyed on neutral membership. Membership is tested by id,
        which is pydcs's own equality key for ``Country`` (``Country.__eq__`` and
        ``__hash__`` are by ``id``).
        """
        ids_in_use = {self.red.faction.country.id, self.blue.faction.country.id}
        for coalition in (self.blue, self.red):
            for squadron in coalition.air_wing.iter_squadrons():
                ids_in_use.add(squadron.country.id)
        for candidate in (UnitedNationsPeacekeepers, Switzerland, USAFAggressors):
            if candidate.id not in ids_in_use:
                return candidate()
        # Every preferred neutral is claimed by a belligerent (e.g. a USAF
        # Aggressors red faction against a blue CJTF fielding UN and Swiss
        # squadrons). Returning a claimed country would place one nation on two
        # coalitions -- the unloadable .miz this property exists to prevent -- so
        # scan the full pydcs country list for any unclaimed nation instead.
        for country_id in sorted(country_dict):
            if country_id not in ids_in_use:
                return country_dict[country_id]()
        raise RuntimeError(
            "No neutral country available: every pydcs country is claimed by a "
            "belligerent"
        )

    def coalition_for(self, player: Player) -> Coalition:
        if player.is_neutral:
            return self.neutral
        elif player.is_blue:
            return self.blue
        else:
            return self.red

    def adjust_budget(self, amount: float, player: Player) -> None:
        self.coalition_for(player).adjust_budget(amount)

    def on_load(self, game_still_initializing: bool = False) -> None:
        from .sim import GameUpdateEvents

        if not hasattr(self, "name_generator"):
            self.name_generator = naming.namegen
        # Hack: Replace the global name generator state with the state from the save
        # game.
        #
        # We need to persist this state so that names generated after game load don't
        # conflict with those generated before exit.
        naming.namegen = self.name_generator
        LuaPluginManager.load_settings(self.settings)
        ObjectiveDistanceCache.set_theater(self.theater)
        self.compute_unculled_zones(GameUpdateEvents())
        # Apply mod settings again so mod properties get injected again,
        # in case mods like CJS F/A-18E/F/G or IDF F-16I are selected by the player
        set_ch_aim174b_active(False)
        self.blue.faction.apply_mod_settings()
        self.red.faction.apply_mod_settings()
        set_ch_aim174b_active(
            any(
                bool(getattr(c.faction.mod_settings, "ch_aim174b", False))
                for c in (self.blue, self.red)
            )
        )
        if not game_still_initializing:
            # We don't need to push events that happen during load. The UI will fully
            # reset when we're done.
            self.compute_threat_zones(GameUpdateEvents())
            stale_cps = [
                cp
                for cp in self.theater.controlpoints
                if (
                    getattr(cp, "has_frontline", False)
                    and not Game._ground_planner_matches_deployable(self, cp)
                )
                or (
                    not getattr(cp, "has_frontline", False)
                    and cp.id in getattr(self, "ground_planners", {})
                )
            ]
            if stale_cps:
                Game.replan_ground_planners(self, *stale_cps)
                Game.refresh_motorpools(self, *stale_cps, events=GameUpdateEvents())

    @staticmethod
    def _report_progress(
        progress_callback: Optional[Callable[[str, int, int], None]],
        message: str,
        step: int,
        total: int,
    ) -> None:
        if progress_callback is not None:
            progress_callback(message, step, total)

    def finish_turn(
        self,
        events: GameUpdateEvents,
        skipped: bool = False,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        _step_offset: int = 0,
        _total_steps: int = 5,
    ) -> None:
        """Finalizes the current turn and advances to the next turn.

        This handles the turn-end portion of passing a turn. Initialization of the next
        turn is handled by `initialize_turn`. These are separate processes because while
        turns may be initialized more than once under some circumstances (see the
        documentation for `initialize_turn`), `finish_turn` performs the work that
        should be guaranteed to happen only once per turn:

        * Turn counter increment.
        * Delivering units ordered the previous turn.
        * Transfer progress.
        * Squadron replenishment.
        * Income distribution.
        * Base strength (front line position) adjustment.
        * Weather/time-of-day generation.

        Some actions (like transit network assembly) will happen both here and in
        `initialize_turn`. We need the network to be up to date so we can account for
        base captures when processing the transfers that occurred last turn, but we also
        need it to be up to date in the case of a re-initialization in `initialize_turn`
        (such as to account for a cheat base capture) so that orders are only placed
        where a supply route exists to the destination. This is a relatively cheap
        operation so duplicating the effort is not a problem.

        Args:
            skipped: True if the turn was skipped.
            progress_callback: Optional callback receiving ``(message, step, total)``.
        """
        self.message("End of turn #" + str(self.turn), "-" * 40)
        self.turn += 1
        Game.clear_frontline_stance_overrides(self)

        # The coalition-specific turn finalization *must* happen before unit deliveries,
        # since the coalition-specific finalization handles transit network updates and
        # transfer processing. If in the other order, units may be delivered to captured
        # bases, and freshly delivered units will spawn one leg through their journey.
        self._report_progress(
            progress_callback,
            "Finalizing coalition turns...",
            _step_offset,
            _total_steps,
        )
        self.blue.end_turn(events)
        self.red.end_turn(events)

        self._report_progress(
            progress_callback,
            "Processing control points and ground orders...",
            _step_offset + 1,
            _total_steps,
        )
        for control_point in self.theater.controlpoints:
            control_point.process_turn(self, events)

        # Movable ship TGOs snap to their destination and re-parent to the
        # nearest friendly CP. Runs after captures are committed (process_results
        # precedes pass_turn -> finish_turn), so re-parenting sees post-capture
        # ownership.
        self._report_progress(
            progress_callback,
            "Moving ships and updating destruction timers...",
            _step_offset + 2,
            _total_steps,
        )
        from game.theater.shipmovement import move_and_reparent_ships

        move_and_reparent_ships(self.theater.controlpoints)

        for tgo in self.theater.ground_objects:
            tgo.update_destruction_timer(self.turn)

        # Apply irreversible OPFOR TGO repairs/rebuilds once per turn before
        # initialize_turn computes threat zones and plans either coalition's ATO.
        self._report_progress(
            progress_callback,
            "Running OPFOR TGO repairs and rebuilds...",
            _step_offset + 3,
            _total_steps,
        )
        self.red.process_tgo_procurement(events)

        self._report_progress(
            progress_callback,
            "Updating front lines and weather conditions...",
            _step_offset + 4,
            _total_steps,
        )
        if not skipped:
            for cp in self.theater.player_points():
                for front_line in cp.front_lines.values():
                    front_line.update_position()
                    events.update_front_line(front_line)
                cp.base.affect_strength(+PLAYER_BASE_STRENGTH_RECOVERY)

        # We don't actually advance time or change the conditions between turn 0 and
        # turn 1.
        if self.turn > 1:
            self.conditions = self.generate_conditions()

    def begin_turn_0(self, squadrons_start_full: bool) -> None:
        """Initialization for the first turn of the game."""
        from .sim import GameUpdateEvents

        # Build the IADS Network
        with logged_duration("Generate IADS Network"):
            self.theater.iads_network.initialize_network(self.theater.ground_objects)

        for control_point in self.theater.controlpoints:
            control_point.initialize_turn_0(self.laser_code_registry)
            for tgo in control_point.connected_objectives:
                self.db.tgos.add(tgo.id, tgo)

        # Correct the heading of specifc TGOs, can only be done after init turn 0
        for tgo in self.theater.ground_objects:
            # If heading is 0 then we change the orientation to head towards the
            # closest conflict. Heading of 0 means that the campaign designer wants
            # to determine the heading automatically by liberation. Values other
            # than 0 mean it is custom defined.
            if tgo.should_head_to_conflict and tgo.heading.degrees == 0:
                # Calculate the heading to conflict
                heading = self.theater.heading_to_conflict_from(tgo.position)
                # Rotate the whole TGO with the new heading
                tgo.rotate(heading or tgo.heading)

        self.blue.preinit_turn_0(squadrons_start_full)
        self.red.preinit_turn_0(squadrons_start_full)
        # TODO: Check for overfull bases.
        # We don't need to actually stream events for turn zero because we haven't given
        # *any* state to the UI yet, so it will need to do a full draw once we do.
        self.initialize_turn(
            GameUpdateEvents(), squadrons_start_full=squadrons_start_full
        )

    def pass_turn(
        self,
        no_action: bool = False,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
    ) -> None:
        """Ends the current turn and initializes the new turn.

        Called both when skipping a turn or by ending the turn as the result of combat.

        Args:
            no_action: True if the turn was skipped.
            progress_callback: Optional callback receiving ``(message, step, total)``.
        """
        from .server import EventStream
        from .sim import GameUpdateEvents

        events = GameUpdateEvents()
        total_steps = 10

        logging.info("Pass turn")
        with logged_duration("Turn finalization"):
            self.finish_turn(
                events,
                no_action,
                progress_callback=progress_callback,
                _step_offset=0,
                _total_steps=total_steps,
            )

        with logged_duration("Turn initialization"):
            self.initialize_turn(
                events,
                progress_callback=progress_callback,
                _step_offset=5,
                _total_steps=total_steps,
            )

        self._report_progress(
            progress_callback, "Autosaving campaign...", 9, total_steps
        )
        EventStream.put_nowait(events)

        # Autosave progress
        persistency.autosave(self)
        self._report_progress(progress_callback, "Turn ready.", 10, total_steps)

    def check_win_loss(self) -> TurnState:
        if not self.theater.player_points(state_check=True):
            return TurnState.LOSS

        if not self.theater.enemy_points(state_check=True):
            return TurnState.WIN

        return TurnState.CONTINUE

    def set_bullseye(self) -> None:
        player_cp, enemy_cp = self.theater.closest_opposing_control_points()
        self.blue.bullseye = Bullseye(enemy_cp.position)
        self.red.bullseye = Bullseye(player_cp.position)

    def initialize_turn(
        self,
        events: GameUpdateEvents,
        for_red: bool = True,
        for_blue: bool = True,
        squadrons_start_full: bool = False,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        _step_offset: int = 0,
        _total_steps: int = 4,
    ) -> None:
        """Performs turn initialization for the specified players.

        Turn initialization performs all of the beginning-of-turn actions. *End-of-turn*
        processing happens in `pass_turn` (despite the name, it's called both for
        skipping the turn and ending the turn after combat).

        Special care needs to be taken here because initialization can occur more than
        once per turn. A number of events can require re-initializing a turn:

        * Cheat capture. Bases changing hands invalidates many missions in both ATOs,
          purchase orders, threat zones, transit networks, etc. Practically speaking,
          after a base capture the turn needs to be treated as fully new. The game might
          even be over after a capture.
        * Cheat front line position. CAS missions are no longer in the correct location,
          and the ground planner may also need changes.
        * Selling/buying units at TGOs. Selling a TGO might leave missions in the ATO
          with invalid targets. Buying a new SAM (or even replacing some units in a SAM)
          potentially changes the threat zone and may alter mission priorities and
          flight planning.

        Most of the work is delegated to initialize_turn_for, which handles the
        coalition-specific turn initialization. In some cases only one coalition will be
        (re-) initialized. This is the case when buying or selling TGO units, since we
        don't want to force the player to redo all their planning just because they
        repaired a SAM, but should replan opfor when that happens. On the other hand,
        base captures are significant enough (and likely enough to be the first thing
        the player does in a turn) that we replan blue as well. Front lines are less
        impactful but also likely to be early, so they also cause a blue replan.

        Args:
            events: Game update event container for turn initialization.
            for_red: True if opfor should be re-initialized.
            for_blue: True if the player coalition should be re-initialized.
            squadrons_start_full: True if generator setting was checked.
        """
        # Check for win or loss condition FIRST!
        turn_state = self.check_win_loss()
        if turn_state in (TurnState.LOSS, TurnState.WIN):
            return self.process_win_loss(turn_state)

        # Update bullseye positions for blue & red
        self.set_bullseye()

        # Update statistics
        self.game_stats.update(self)

        # Plan flights & combat for next turn
        self._report_progress(
            progress_callback,
            "Rebuilding threat zones and navmesh...",
            _step_offset,
            _total_steps,
        )
        with logged_duration("Threat zone computation"):
            self.compute_threat_zones(events)

        # Plan Coalition specific turn
        # Reconcile motorpool projections with the current reserve before either
        # coalition plans, so both sides snapshot up-to-date strike targets. This
        # publishes the reconciled TGOs even when no browser is connected because
        # the event batch is emitted by the caller.
        self.refresh_motorpools(*self.theater.controlpoints, events=events)

        self._report_progress(
            progress_callback,
            "Planning Blue coalition ATO and procurement...",
            _step_offset + 1,
            _total_steps,
        )
        if for_blue:
            self.blue.initialize_turn(self.turn == 0 and squadrons_start_full, events)
            if hasattr(self, "set_ato_rebuild_dirty"):
                self.set_ato_rebuild_dirty(False, Player.BLUE)
        self._report_progress(
            progress_callback,
            "Planning Red coalition ATO and procurement...",
            _step_offset + 2,
            _total_steps,
        )
        if for_red:
            self.red.initialize_turn(self.turn == 0 and squadrons_start_full, events)
            if hasattr(self, "set_ato_rebuild_dirty"):
                self.set_ato_rebuild_dirty(False, Player.RED)

        # Plan GroundWar
        self._report_progress(
            progress_callback,
            "Planning ground war and culling zones...",
            _step_offset + 3,
            _total_steps,
        )
        self.ground_planners = {}
        Game.replan_ground_planners(self, *self.theater.controlpoints)

        # Update cull zones
        with logged_duration("Computing culling positions"):
            self.compute_unculled_zones(events)

        events.begin_new_turn()

    def refresh_motorpools(
        self,
        *control_points: ControlPoint,
        events: GameUpdateEvents,
        replan_opposing_coalition: bool = False,
    ) -> bool:
        """Reconciles motorpool projections on the game thread and marks the
        affected TGOs for publication.

        API payload building never reconciles, so this must be called at every
        genuine mid-turn entry point that changes a control point's reserve or
        pending orders. Publishing the event batch remains the caller's job.

        Args:
            control_points: The control points whose motorpools changed.
            events: Event batch to mark the reconciled TGOs in.
            replan_opposing_coalition: True for mid-turn armor changes that may
                have invalidated an enemy strike package. Replans only the
                coalition opposing the affected control points, and only when
                its ATO currently packages a mission against one of their
                motorpools. A replan clears and rebuilds the entire ATO, so the
                player's ATO is never replanned here; end-of-turn changes must
                not replan because only part of the theater has processed.

        Returns:
            True if an opposing coalition's ATO was replanned, so UI models
            holding that ATO must be reset.
        """
        from game.missiongenerator.motorpoolpopulator import MotorpoolPopulator
        from game.theater.theatergroundobject import MotorpoolGroundObject

        points = [cp for cp in control_points if cp.captured is not Player.NEUTRAL]
        if not points:
            return False
        MotorpoolPopulator(self).populate_control_points(points)
        events.update_motorpools_at(*points)
        if not replan_opposing_coalition:
            return False

        replanned = False
        for point in points:
            opponent = point.captured.opponent
            # Blue is always the player coalition, and a replan rebuilds the
            # whole ATO, so the player's planning is never reset by a transfer
            # or reserve change.
            if opponent.is_blue:
                continue
            if not any(
                isinstance(package.target, MotorpoolGroundObject)
                and package.target.control_point is point
                for package in self.ato_for(opponent).packages
            ):
                continue
            self.initialize_turn(
                events, for_red=opponent.is_red, for_blue=opponent.is_blue
            )
            replanned = True
        return replanned

    def message(self, title: str, text: str = "") -> None:
        self.informations.append(Information(title, text, turn=self.turn))

    @property
    def current_turn_time_of_day(self) -> TimeOfDay:
        tod_turn = max(0, self.turn - 1) + self.time_of_day_offset_for_start_time
        return list(TimeOfDay)[tod_turn % 4]

    @property
    def current_day(self) -> date:
        return self.date + timedelta(days=self.turn // 4)

    def next_unit_id(self) -> int:
        """
        Next unit id for pre-generated units
        """
        self.current_unit_id += 1
        return self.current_unit_id

    def next_group_id(self) -> int:
        """
        Next unit id for pre-generated units
        """
        self.current_group_id += 1
        return self.current_group_id

    def compute_transit_network_for(self, player: Player) -> TransitNetwork:
        return TransitNetworkBuilder(self.theater, player).build()

    def compute_threat_zones(self, events: GameUpdateEvents) -> None:
        self.blue.compute_threat_zones(events)
        self.red.compute_threat_zones(events)
        self.blue.compute_nav_meshes(events)
        self.red.compute_nav_meshes(events)

    def _ground_planner_matches_deployable(self, cp: ControlPoint) -> bool:
        gp = getattr(self, "ground_planners", {}).get(cp.id)
        if gp is None:
            return False
        expected_enemy_ids = {
            other.id
            for other in cp.connected_points
            if is_hostile_control_point(cp, other)
        }
        if set(gp.units_per_cp.keys()) != expected_enemy_ids:
            return False
        if {
            other.id for other in getattr(gp, "connected_enemy_cp", ())
        } != expected_enemy_ids:
            return False
        planned: dict[Any, int] = {}
        for groups in gp.units_per_cp.values():
            for group in groups:
                planned[group.unit_type] = planned.get(group.unit_type, 0) + group.size
        return planned == deployable_armor(cp)

    def replan_ground_planners(self, *control_points: ControlPoint) -> None:
        if not hasattr(self, "ground_planners"):
            self.ground_planners = {}
        for cp in control_points:
            if getattr(cp, "has_frontline", False):
                gplanner = GroundPlanner(cp, self)
                gplanner.plan_groundwar()
                self.ground_planners[cp.id] = gplanner
            else:
                self.ground_planners.pop(cp.id, None)

    def set_frontline_stance_override(
        self, cp: ControlPoint, enemy_cp: ControlPoint, stance: CombatStance
    ) -> None:
        stance_changed = cp.stances.get(enemy_cp.id) != stance
        cp.stances[enemy_cp.id] = stance
        overrides = getattr(self, "frontline_stance_overrides", None)
        if overrides is None:
            overrides = set()
            self.frontline_stance_overrides = overrides
        overrides.add((cp.id, enemy_cp.id))
        if stance_changed or not Game._ground_planner_matches_deployable(self, cp):
            self.replan_ground_planners(cp)

    def has_frontline_stance_override(
        self, cp: ControlPoint, enemy_cp: ControlPoint
    ) -> bool:
        overrides = getattr(self, "frontline_stance_overrides", None)
        return bool(overrides and (cp.id, enemy_cp.id) in overrides)

    def clear_frontline_stance_overrides(self) -> None:
        overrides = getattr(self, "frontline_stance_overrides", None)
        if overrides is not None:
            overrides.clear()

    def clear_frontline_stance_overrides_for(self, cp: ControlPoint) -> None:
        overrides = getattr(self, "frontline_stance_overrides", None)
        if overrides:
            self.frontline_stance_overrides = {
                pair for pair in overrides if cp.id not in pair
            }

    def is_ato_rebuild_dirty(self, player: Player) -> bool:
        if player.is_neutral:
            return False
        dirty: Optional[set[Player]] = getattr(self, "ato_rebuild_dirty", None)
        return bool(dirty and player in dirty)

    def set_ato_rebuild_dirty(
        self, dirty: bool, player: Optional[Player] = None
    ) -> bool:
        if player is not None and player.is_neutral:
            return False
        if not hasattr(self, "ato_rebuild_dirty"):
            self.ato_rebuild_dirty = set()
        targets = {Player.BLUE, Player.RED} if player is None else {player}
        before = set(self.ato_rebuild_dirty)
        if dirty:
            self.ato_rebuild_dirty.update(targets)
        else:
            self.ato_rebuild_dirty.difference_update(targets)
        return self.ato_rebuild_dirty != before

    def rebuild_packages(
        self,
        events: GameUpdateEvents,
        player: Player,
        now: Optional[datetime] = None,
        progress_callback: Optional[Callable[[str, int, int], None]] = None,
        *,
        sim_started: bool = False,
    ) -> PackageRebuildResult:
        """Refresh threat/IADS/navmesh state and rebuild AI packages for one side.

        Never calls ``initialize_turn()`` and never modifies the opposing ATO.
        Player-slotted packages, pending relocation FERRY packages, and cargo
        TRANSPORT packages are preserved intact; custom flight plans and
        non-waiting flights are never overwritten.
        """
        if player.is_neutral:
            raise ValueError("Cannot rebuild packages for neutral coalition")

        from .ato.flightplans.custom import Builder as CustomBuilder
        from .ato.flightplans.planningerror import PlanningError
        from .ato.flightplans.rtb import Builder as RtbBuilder
        from .ato.flightstate.completed import Completed
        from .ato.flightstate.inflight import InFlight
        from .ato.flightstate.waitingforstart import WaitingForStart
        from .orderedset import OrderedSet
        from .theater import OffMapSpawn

        coalition = self.coalition_for(player)
        sim_now = now if now is not None else self.conditions.start_time
        side_label = "Blue" if player.is_blue else "Red"
        total_steps = 5

        self._report_progress(
            progress_callback,
            "Refreshing threat zones, IADS network, and navmeshes...",
            0,
            total_steps,
        )
        theater = getattr(self, "theater", None)
        if theater is not None:
            for tgo in getattr(theater, "ground_objects", ()):
                tgo.invalidate_threat_poly()
        for side_coalition in (getattr(self, "blue", None), getattr(self, "red", None)):
            if side_coalition is not None and hasattr(
                side_coalition, "_enemy_cp_buffer_cache"
            ):
                setattr(side_coalition, "_enemy_cp_buffer_cache", {})
        if theater is not None:
            iads = getattr(theater, "iads_network", None)
            if iads is not None and hasattr(iads, "refresh"):
                iads.refresh(theater.ground_objects, events)
        with logged_duration("Threat zone computation"):
            self.compute_threat_zones(events)

        def _should_preserve_package(pkg: Package) -> bool:
            if pkg.has_players:
                return True
            return any(
                isinstance(f._flight_plan_builder, CustomBuilder)
                or (
                    f.flight_type is FlightType.FERRY
                    and f.squadron.destination is not None
                )
                or (f.flight_type is FlightType.TRANSPORT and f.cargo is not None)
                for f in pkg.flights
            )

        self._report_progress(
            progress_callback,
            f"Removing pure-AI {side_label} packages...",
            1,
            total_steps,
        )
        cancelled_packages = 0
        aborted_flights = 0
        preserved_packages: list[Package] = []
        for pkg in list(coalition.ato.packages):
            if _should_preserve_package(pkg):
                preserved_packages.append(pkg)
                continue
            if all(f.state.cancelable for f in pkg.flights):
                events.delete_flights_in_package(pkg)
                coalition.ato.remove_package(pkg)
                cancelled_packages += 1
            else:
                for flight in list(pkg.flights):
                    if flight.state.cancelable:
                        events.delete_flight(flight)
                        pkg.remove_flight(flight)
                    elif (
                        isinstance(flight.state, InFlight)
                        and not flight.state.in_combat
                        and not isinstance(flight._flight_plan_builder, RtbBuilder)
                    ):
                        try:
                            flight.abort()
                        except PlanningError as ex:
                            logging.warning(
                                "Could not abort airborne %s flight %s (%s); keeping it",
                                side_label,
                                flight,
                                ex,
                            )
                            continue
                        aborted_flights += 1
                        events.update_flight(flight)
                if not pkg.flights:
                    coalition.ato.remove_package(pkg)
                    cancelled_packages += 1
                else:
                    preserved_packages.append(pkg)

        self._report_progress(
            progress_callback,
            f"Refreshing routes for preserved {side_label} packages...",
            2,
            total_steps,
        )
        replanned_preserved_packages = 0
        replanned_preserved_flights = 0
        skipped_custom_flights = 0
        skipped_active_flights = 0
        failed_preserved_packages: list[tuple[Package, str]] = []

        for package in preserved_packages:
            to_replan: list[Flight] = []
            for flight in package.flights:
                if isinstance(flight._flight_plan_builder, CustomBuilder):
                    skipped_custom_flights += 1
                    continue
                if isinstance(flight._flight_plan_builder, RtbBuilder):
                    skipped_active_flights += 1
                    continue
                if not flight.state.is_waiting_for_start:
                    skipped_active_flights += 1
                    continue
                to_replan.append(flight)

            if not to_replan:
                continue

            old_waypoints = package.waypoints
            old_tot = package.time_over_target
            old_flights = [
                (
                    f,
                    f._flight_plan_builder,
                    (
                        f._flight_plan_builder._flight_plan
                        if f._flight_plan_builder is not None
                        else None
                    ),
                    (
                        f.state.start_time
                        if isinstance(f.state, WaitingForStart)
                        else None
                    ),
                )
                for f in to_replan
            ]
            has_active_standard_flight = any(
                f not in to_replan
                and f.alive
                and not isinstance(f.state, Completed)
                and not isinstance(f._flight_plan_builder, (CustomBuilder, RtbBuilder))
                for f in package.flights
            )
            target_is_friendly = package.target.is_friendly(player)
            support_or_defensive_tasks = {
                FlightType.BARCAP,
                FlightType.AEWC,
                FlightType.REFUELING,
                FlightType.RECOVERY,
                FlightType.FERRY,
                FlightType.TRANSPORT,
            }
            if (
                target_is_friendly
                and package.primary_task not in support_or_defensive_tasks
            ):
                logging.warning(
                    "Skipping %s package %s (%s): target is now friendly",
                    side_label,
                    package.package_description,
                    package.target.name,
                )
                failed_preserved_packages.append((package, "target is now friendly"))
                continue

            primary = package.primary_flight

            def _plan_priority(flight: Flight) -> int:
                if flight is primary:
                    return 0
                if flight.flight_type in {FlightType.ESCORT, FlightType.SEAD_ESCORT}:
                    return 3
                if flight.flight_type in {FlightType.TARCAP, FlightType.REFUELING}:
                    return 2
                return 1

            def _restore_snapshot() -> None:
                package.waypoints = old_waypoints
                package.time_over_target = old_tot
                for f, builder, plan, start_time in old_flights:
                    f._flight_plan_builder = builder
                    if builder is not None:
                        builder._flight_plan = plan
                    if start_time is not None and isinstance(f.state, WaitingForStart):
                        f.state.start_time = start_time

            plan_order = sorted(to_replan, key=_plan_priority)
            try:
                if not has_active_standard_flight or (
                    target_is_friendly
                    and package.primary_task in support_or_defensive_tasks
                ):
                    package.waypoints = None
                for flight in plan_order:
                    flight.recreate_flight_plan(dump_debug_info=False)
                for flight in plan_order:
                    if isinstance(flight.state, WaitingForStart):
                        new_startup = flight.flight_plan.startup_time()
                        if new_startup < sim_now:
                            logging.warning(
                                "Rerouted %s flight %s startup (%s) fell before %s; clamping to now",
                                side_label,
                                flight,
                                new_startup,
                                sim_now,
                            )
                            new_startup = sim_now
                        flight.state.start_time = new_startup
            except (PlanningError, RuntimeError) as ex:
                _restore_snapshot()
                logging.warning(
                    "Could not reroute preserved %s package %s (%s): %s",
                    side_label,
                    package.package_description,
                    package.target.name,
                    ex,
                )
                failed_preserved_packages.append((package, str(ex)))
                continue
            except Exception:
                _restore_snapshot()
                raise

            for flight in plan_order:
                events.update_flight(flight)
            replanned_preserved_packages += 1
            replanned_preserved_flights += len(plan_order)

        self._report_progress(
            progress_callback,
            f"Planning new {side_label} AI packages...",
            3,
            total_steps,
        )
        preserved_set = set(coalition.ato.packages)
        has_onmap_cp = True
        if theater is not None:
            has_onmap_cp = any(
                not isinstance(cp, OffMapSpawn)
                for cp in theater.control_points_for(player)
            )
        if not has_onmap_cp:
            logging.warning(
                "Skipping %s AI mission planning: no on-map friendly control points",
                side_label,
            )
        else:
            saved_requests = OrderedSet(coalition.procurement_requests)
            try:
                coalition.plan_missions(
                    sim_now,
                    preserved_packages=preserved_set,
                    preserve_front_line_stances=True,
                    ignore_auto_ato_disabled=True,
                )
            finally:
                coalition.procurement_requests = saved_requests

        new_packages = [
            pkg for pkg in coalition.ato.packages if pkg not in preserved_set
        ]
        for pkg in new_packages:
            for flight in pkg.flights:
                if sim_started:
                    flight.state.reinitialize(sim_now)
                events.new_flight(flight)

        self._report_progress(
            progress_callback,
            "Updating culling zones...",
            4,
            total_steps,
        )
        with logged_duration("Computing culling positions"):
            self.compute_unculled_zones(events)
        self.set_ato_rebuild_dirty(False, player)

        self._report_progress(
            progress_callback,
            f"{side_label} packages rebuilt.",
            total_steps,
            total_steps,
        )
        return PackageRebuildResult(
            player=player,
            cancelled_packages=cancelled_packages,
            aborted_flights=aborted_flights,
            preserved_packages=len(preserved_set),
            replanned_preserved_packages=replanned_preserved_packages,
            replanned_preserved_flights=replanned_preserved_flights,
            skipped_custom_flights=skipped_custom_flights,
            skipped_active_flights=skipped_active_flights,
            planned_packages=len(new_packages),
            failed_preserved_packages=failed_preserved_packages,
        )

    def threat_zone_for(self, player: Player) -> ThreatZones:
        return self.coalition_for(player).threat_zone

    def navmesh_for(self, player: Player) -> NavMesh:
        return self.coalition_for(player).nav_mesh

    def compute_unculled_zones(self, events: GameUpdateEvents) -> None:
        """
        Compute the current conflict position(s) used for culling calculation
        """
        from game.missiongenerator.frontlineconflictdescription import (
            FrontLineConflictDescription,
        )

        zones = []

        # By default, use the existing frontline conflict position
        for front_line in self.theater.conflicts():
            position = FrontLineConflictDescription.frontline_position(
                front_line, self.theater, self.settings
            )
            zones.append(position[0])
            zones.append(front_line.blue_cp.position)
            zones.append(front_line.red_cp.position)

        for cp in self.theater.controlpoints:
            # If do_not_cull_carrier is enabled, add carriers as culling point
            if self.settings.perf_do_not_cull_carrier:
                if cp.is_carrier or cp.is_lha:
                    zones.append(cp.position)

        # If there is no conflict take the center point between the two nearest opposing bases
        if len(zones) == 0:
            cpoint = None
            min_distance = math.inf
            for cp in self.theater.player_points():
                for cp2 in self.theater.enemy_points():
                    d = cp.position.distance_to_point(cp2.position)
                    if d < min_distance:
                        min_distance = d
                        cpoint = cp.position.midpoint(cp2.position)
                        zones.append(cp.position)
                        zones.append(cp2.position)
                        break
                if cpoint is not None:
                    break
            if cpoint is not None:
                zones.append(cpoint)

        packages = itertools.chain(self.blue.ato.packages, self.red.ato.packages)
        for package in packages:
            if package.primary_task in [
                FlightType.BARCAP,
                FlightType.TRANSPORT,
                FlightType.AEWC,
                FlightType.REFUELING,
                FlightType.RECOVERY,
            ]:
                # BARCAPs will be planned at most locations on smaller theaters,
                # rendering culling fairly useless. BARCAP packages don't really
                # need the ground detail since they're defensive. SAMs nearby
                # are only interesting if there are enemies in the area, and if
                # there are they won't be culled because of the enemy's mission.

                # Don't create culling exclusion zones around FlightType.TRANSPORT,
                # FlightType.AEWC & FlightType.REFUELING mission targets.
                continue
            zones.append(package.target.position)

        self.__culling_zones = zones
        events.update_unculled_zones(zones)

    @staticmethod
    def _carcass_key(data: dict[str, Union[float, str]]) -> tuple[str, int, int]:
        # (type, x, z) quantized to 1 m identifies one carcass. Statics that
        # Retribution respawns ALIVE each mission (FARP fuel/ammo depots,
        # motorpool Garage_A) fire a fresh S_EVENT_DEAD at the same deterministic
        # spot every time they are bombed; keying on this collapses them to a
        # single wreck. Type is in the key so adjacent different-type statics
        # (FARP fuel vs ammo) never merge; 1 m rounding absorbs Lua->JSON float
        # jitter (distinct same-type statics are always spaced well over a metre).
        # Precondition: data must carry "x" and "z" (raises KeyError otherwise).
        # For entries of unknown provenance use _safe_carcass_key instead.
        return (
            str(data.get("type", "")),
            round(cast(float, data["x"])),
            round(cast(float, data["z"])),
        )

    @staticmethod
    def _safe_carcass_key(
        data: dict[str, Union[float, str]],
    ) -> tuple[str, int, int] | None:
        # None for an unkeyable legacy entry (missing/garbled coords). Callers
        # treat None as "no match", so such entries are never merged nor crash
        # the dedup scan — matching _dedup's keep-them-untouched behaviour.
        # OverflowError: round(±inf); ValueError: round(nan); KeyError: no x/z;
        # TypeError: non-float coord.
        try:
            return Game._carcass_key(data)
        except (KeyError, TypeError, ValueError, OverflowError):
            return None

    def __getstate__(self) -> dict[str, Any]:
        state = self.__dict__.copy()
        state.pop("_carcass_keys", None)
        return state

    def _get_carcass_keys(self) -> set[tuple[str, int, int]]:
        keys: Optional[set[tuple[str, int, int]]] = getattr(self, "_carcass_keys", None)
        if keys is None:
            keys = set()
            for d in self.__destroyed_units:
                k = self._safe_carcass_key(d)
                if k is not None:
                    keys.add(k)
            self._carcass_keys: Optional[set[tuple[str, int, int]]] = keys
        return keys

    def add_destroyed_units(self, data: dict[str, Union[float, str]]) -> None:
        pos = Point(
            cast(float, data["x"]), cast(float, data["z"]), self.theater.terrain
        )
        if not self.theater.is_on_land(pos):
            return
        # Bound to one carcass per (type, cell): a respawned-alive static bombed
        # every mission would otherwise stack a new hidden wreck each turn.
        # _safe_carcass_key throughout so a garbled coord (missing/inf/nan) never
        # crashes turn commit; an unkeyable entry (key None) can't be deduped, so
        # it's just recorded — mirroring _dedup's keep-them-untouched behaviour.
        key = self._safe_carcass_key(data)
        if key is not None:
            keys = self._get_carcass_keys()
            if key in keys:
                return
            keys.add(key)
        self.__destroyed_units.append(data)

    def get_destroyed_units(self) -> list[dict[str, Union[float, str]]]:
        return self.__destroyed_units

    def _dedup_destroyed_units(self) -> None:
        # Heal saves written before the insert-path dedup existed: collapse
        # stacked carcasses to one per (type, cell). First occurrence wins,
        # order preserved.
        seen: set[tuple[str, int, int]] = set()
        deduped: list[dict[str, Union[float, str]]] = []
        for d in self.__destroyed_units:
            key = self._safe_carcass_key(d)
            if key is None:
                deduped.append(d)  # unkeyable legacy entry: keep it, never dedup
                continue
            if key not in seen:
                seen.add(key)
                deduped.append(d)
        self.__destroyed_units = deduped
        self._carcass_keys = seen

    def clear_destroyed_units_near(
        self, positions: Iterable[Point], radius_m: float = 25.0
    ) -> int:
        """Drop recorded carcasses within ``radius_m`` of any position in ``positions``."""
        targets = [(float(p.x), float(p.y)) for p in positions]
        if not targets:
            return 0
        radius_sq = radius_m * radius_m
        kept: list[dict[str, Union[float, str]]] = []
        removed = 0
        for d in self.__destroyed_units:
            try:
                cx = float(cast(float, d["x"]))
                cz = float(cast(float, d["z"]))
            except (KeyError, TypeError, ValueError):
                kept.append(d)
                continue
            if any((cx - tx) ** 2 + (cz - tz) ** 2 <= radius_sq for tx, tz in targets):
                removed += 1
            else:
                kept.append(d)
        self.__destroyed_units = kept
        if removed:
            self._carcass_keys = None
        return removed

    def prune_destroyed_units(self, index: LiveUnitIndex) -> None:
        # Drop any carcass a live unit now occupies: once something alive stands at
        # a cell, its old wreck-history there is stale (the list is cosmetic-only).
        # Deleting (vs keeping-hidden) avoids two-husk stacking when a site is
        # rebuilt as a different type and re-killed. Garbled-coord entries can't be
        # matched, so they're kept — consistent with _safe_carcass_key.
        kept: list[dict[str, Union[float, str]]] = []
        for d in self.__destroyed_units:
            try:
                x = cast(float, d["x"])
                z = cast(float, d["z"])
                occupied = index.occupied(float(x), float(z))
            except (KeyError, TypeError, ValueError):
                # Missing x/z (KeyError) or a non-numeric coord (TypeError/
                # ValueError) -> unmatchable, keep the entry. Non-finite coords
                # don't reach here: LiveUnitIndex.occupied is total over floats.
                kept.append(d)
                continue
            if not occupied:
                kept.append(d)
        if len(kept) != len(self.__destroyed_units):
            self._carcass_keys = None
        self.__destroyed_units = kept

    def position_culled(self, pos: Point) -> bool:
        """
        Check if unit can be generated at given position depending on culling performance settings
        :param pos: Position you are tryng to spawn stuff at
        :return: True if units can not be added at given position
        """
        if not self.settings.perf_culling:
            return False
        for z in self.__culling_zones:
            if z.distance_to_point(pos) < self.settings.perf_culling_distance * 1000:
                return False
        return True

    def iads_considerate_culling(self, tgo: TheaterGroundObject) -> bool:
        if not self.settings.perf_do_not_cull_threatening_iads:
            return self.position_culled(tgo.position)
        else:
            if self.settings.perf_culling:
                if isinstance(tgo, EwrGroundObject):
                    max_detection_range = tgo.max_detection_range().meters
                    for z in self.__culling_zones:
                        seperation = z.distance_to_point(tgo.position)
                        # Don't cull EWR if in detection range.
                        if seperation < max_detection_range:
                            return False
                if isinstance(tgo, SamGroundObject):
                    max_threat_range = tgo.max_threat_range().meters
                    for z in self.__culling_zones:
                        seperation = z.distance_to_point(tgo.position)
                        # Create a 12nm buffer around nearby SAMs.
                        respect_bubble = (
                            max_threat_range + Distance.from_nautical_miles(12).meters
                        )
                        if seperation < respect_bubble:
                            return False
            return self.position_culled(tgo.position)

    def get_culling_zones(self) -> list[Point]:
        """
        Check culling points
        :return: List of culling zones
        """
        return self.__culling_zones

    def process_win_loss(self, turn_state: TurnState) -> None:
        if turn_state is TurnState.WIN:
            self.message(
                "Congratulations, you are victorious! Start a new campaign to continue."
            )
        elif turn_state is TurnState.LOSS:
            self.message("Game Over, you lose. Start a new campaign to continue.")

    def ato_has_clients(self) -> bool:
        for package in self.blue.ato.packages:
            for flight in package.flights:
                if flight.client_count > 0:
                    return True
        return False
