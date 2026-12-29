from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from PySide6.QtWidgets import QApplication

from dcs.mapping import Point
from dcs.terrain.persiangulf import PersianGulf
from game.commander.tasks.primitive.retreatstance import RetreatStance
from game.data.units import UnitClass
from game.dcs.groundunittype import GroundUnitType
from game.game import Game
from game.ground_forces.ai_ground_planner import (
    CombatGroup,
    CombatGroupRole,
    DISTANCE_FROM_FRONTLINE,
    GroundPlanner,
    deployable_armor,
    reserve_armor_for,
)
from game.ground_forces.combat_stance import CombatStance
from game.missiongenerator.flotgenerator import FlotGenerator
from game.theater import ControlPoint, Player
from game.utils import Heading
from qt_ui.windows.basemenu.ground_forces.QGroundForcesStrategySelector import (
    QGroundForcesStrategySelector,
)


def _unit(unit_class: UnitClass, variant_id: str, threat_range: int = 0) -> MagicMock:
    unit = MagicMock(spec=GroundUnitType)
    unit.unit_class = unit_class
    unit.variant_id = variant_id
    unit.display_name = variant_id
    unit.price = 10
    unit.dcs_unit_type = SimpleNamespace(threat_range=threat_range)
    return unit


def _cp(
    armor: dict[MagicMock, int],
    limit: int,
    has_enemy: bool = True,
    stance: CombatStance = CombatStance.DEFENSIVE,
) -> tuple[ControlPoint, Any]:
    own = Player.BLUE
    enemy_id = uuid4()
    enemy = SimpleNamespace(captured=Player.RED, id=enemy_id, name="FOB Kohnehshahr")
    base = SimpleNamespace(armor=armor, total_armor=sum(armor.values()))
    cp = cast(
        ControlPoint,
        SimpleNamespace(
            id=uuid4(),
            captured=own,
            connected_points=[enemy] if has_enemy else [],
            frontline_unit_count_limit=limit,
            has_frontline=has_enemy,
            base=base,
            name="FOB Seerik",
            stances={enemy_id: stance},
        ),
    )
    return cp, enemy


def test_armor_first_allocation_resists_artillery_bloat_and_dict_order() -> None:
    # Mirrors FOB Seerik's Turn 29 inventory: 32 artillery across 9 variants,
    # 3 recon across 2 variants, 2 ATGM across 2 variants, 16 MBTs, 2 IFVs
    # under a 15-unit cap (no ammo depot).
    m10 = _unit(UnitClass.ATGM, "[CH] M10 LT")
    tow = _unit(UnitClass.ATGM, "M1045 HMMWV (BGM-71 TOW)")
    matv = _unit(UnitClass.RECON, "APC MRAP M-ATV [CH]")
    lav = _unit(UnitClass.RECON, "LAV-25")
    art1 = _unit(UnitClass.ARTILLERY, "[CH] M777 LTH M982 Excalibur (MTVR)")
    art2 = _unit(UnitClass.ARTILLERY, "[CH] M777 LTH M982 Excalibur")
    art3 = _unit(UnitClass.ARTILLERY, "[CH] M270A1 MLRS (GMLRS)")
    art4 = _unit(UnitClass.ARTILLERY, "MLRS M142 HIMARS ATACMS HE [CH]")
    art5 = _unit(UnitClass.ARTILLERY, "M109A6 Paladin")
    art6 = _unit(UnitClass.ARTILLERY, "MLRS M142 HIMARS ATACMS CM [CH]")
    art7 = _unit(UnitClass.ARTILLERY, "MLRS M142 HIMARS GMLRS HE [CH]")
    art8 = _unit(UnitClass.ARTILLERY, "[CH] M270A1 MLRS (GLSDB)")
    art9 = _unit(UnitClass.ARTILLERY, "[CH] M777 LTH M795")
    m1a2 = _unit(UnitClass.TANK, "[CH] M1A2 SEPv3 MBT")
    m2a3 = _unit(UnitClass.IFV, "[CH] M2A3 IFV")

    artillery_first = {
        m10: 1,
        matv: 2,
        art1: 5,
        art2: 3,
        art3: 5,
        lav: 1,
        art4: 2,
        art5: 2,
        art6: 4,
        art7: 7,
        tow: 1,
        art8: 3,
        m1a2: 16,
        art9: 1,
        m2a3: 2,
    }
    reversed_order = dict(reversed(list(artillery_first.items())))

    cp_a, _ = _cp(artillery_first, limit=15)
    cp_b, _ = _cp(reversed_order, limit=15)

    dep_a = deployable_armor(cp_a)
    dep_b = deployable_armor(cp_b)

    # Identical deployed counts regardless of dict insertion order.
    assert dep_a == dep_b
    assert sum(dep_a.values()) == 15

    maneuver_total = sum(
        n
        for ut, n in dep_a.items()
        if ut.unit_class
        in {UnitClass.TANK, UnitClass.IFV, UnitClass.APC, UnitClass.ATGM}
    )
    screen_total = sum(
        n
        for ut, n in dep_a.items()
        if ut.unit_class in {UnitClass.SHORAD, UnitClass.AAA, UnitClass.RECON}
    )
    support_total = sum(
        n
        for ut, n in dep_a.items()
        if ut.unit_class in {UnitClass.ARTILLERY, UnitClass.LOGISTICS}
    )

    assert (maneuver_total, screen_total, support_total) == (11, 2, 2)
    assert dep_a[m1a2] == 9
    assert dep_a[m2a3] == 1
    assert dep_a[art7] == 1


def test_backfill_uses_artillery_only_when_maneuver_and_screen_are_short() -> None:
    tank = _unit(UnitClass.TANK, "M1A2")
    arty = _unit(UnitClass.ARTILLERY, "M270")
    cp, _ = _cp({tank: 5, arty: 30}, limit=15)

    deployed = deployable_armor(cp)
    assert deployed == {tank: 5, arty: 10}
    assert reserve_armor_for(cp) == {arty: 20}


def test_under_cap_and_zero_count_entries() -> None:
    tank = _unit(UnitClass.TANK, "M1A2")
    empty_ifv = _unit(UnitClass.IFV, "M2A3")
    arty = _unit(UnitClass.ARTILLERY, "M109")
    cp, _ = _cp({tank: 4, empty_ifv: 0, arty: 6}, limit=15)

    assert deployable_armor(cp) == {tank: 4, arty: 6}
    assert reserve_armor_for(cp) == {}


def test_ground_planner_rear_cp_does_not_infinite_loop() -> None:
    tank = _unit(UnitClass.TANK, "M1A2")
    cp, _ = _cp({tank: 6}, limit=15, has_enemy=False)
    planner = GroundPlanner(cp, cast(Any, SimpleNamespace()))
    planner.plan_groundwar()
    assert len(planner.reserve) == 1
    assert planner.reserve[0].size == 6


def test_ground_planner_and_reserve_stay_in_exact_lockstep(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tank = _unit(UnitClass.TANK, "M1A2")
    ifv = _unit(UnitClass.IFV, "M2A3")
    recon = _unit(UnitClass.RECON, "LAV-25")
    shorad = _unit(UnitClass.SHORAD, "Avenger")
    arty_a = _unit(UnitClass.ARTILLERY, "HIMARS")
    arty_b = _unit(UnitClass.ARTILLERY, "M777")
    armor = {tank: 12, ifv: 6, recon: 3, shorad: 2, arty_a: 15, arty_b: 10}
    cp, enemy = _cp(armor, limit=15, stance=CombatStance.AGGRESSIVE)
    planner = GroundPlanner(cp, cast(Any, SimpleNamespace()))
    monkeypatch.setattr(
        "game.ground_forces.ai_ground_planner.random.choice", lambda seq: seq[0]
    )

    planner.plan_groundwar()

    planned: dict[GroundUnitType, int] = {}
    for group in planner.units_per_cp[enemy.id]:
        planned[group.unit_type] = planned.get(group.unit_type, 0) + group.size
    reserve = reserve_armor_for(cp)

    assert sum(planned.values()) == 15
    for ut, total in armor.items():
        assert planned.get(ut, 0) + reserve.get(ut, 0) == total


def test_manual_stance_override_lifecycle_and_legacy_setstate() -> None:
    tank = _unit(UnitClass.TANK, "M1A2")
    cp, enemy = _cp({tank: 10}, limit=15, stance=CombatStance.RETREAT)

    game = Game.__new__(Game)
    game.ground_planners = {}
    game.frontline_stance_overrides = set()

    # Setting a manual stance immediately updates cp.stances, records the
    # override, and rebuilds ground_planners for cp.
    game.set_frontline_stance_override(cp, enemy, CombatStance.AGGRESSIVE)
    assert cp.stances[enemy.id] == CombatStance.AGGRESSIVE
    assert game.has_frontline_stance_override(cp, enemy) is True
    assert cp.id in game.ground_planners
    assert sum(g.size for g in game.ground_planners[cp.id].units_per_cp[enemy.id]) == 10

    # FrontLineStanceTask respects the current-turn override even when
    # automate_front_line_stance is True.
    fl = SimpleNamespace(
        control_point_friendly_to=lambda _p: cp,
        control_point_hostile_to=lambda _p: enemy,
    )
    task = RetreatStance(cast(Any, fl), Player.BLUE)
    state = cast(
        Any,
        SimpleNamespace(
            context=SimpleNamespace(
                coalition=SimpleNamespace(player=Player.BLUE, game=game),
                settings=SimpleNamespace(automate_front_line_stance=True),
            )
        ),
    )
    assert task.management_allowed(state) is False

    # Clearing on base capture removes only overrides involving that CP.
    other_cp, other_enemy = _cp({tank: 4}, limit=15, stance=CombatStance.DEFENSIVE)
    game.set_frontline_stance_override(other_cp, other_enemy, CombatStance.ELIMINATION)
    game.clear_frontline_stance_overrides_for(cp)
    assert game.has_frontline_stance_override(cp, enemy) is False
    assert game.has_frontline_stance_override(other_cp, other_enemy) is True

    # Clearing at turn end resets remaining overrides for next turn.
    game.clear_frontline_stance_overrides()
    assert game.has_frontline_stance_override(other_cp, other_enemy) is False
    assert task.management_allowed(state) is True

    # Legacy saves lacking frontline_stance_overrides default cleanly in __setstate__.
    legacy_game = Game.__new__(Game)
    legacy_game.on_load = lambda game_still_initializing=False: None  # type: ignore[method-assign]
    legacy_game.__setstate__({"laser_code_registry": object()})
    assert legacy_game.frontline_stance_overrides == set()


def test_neutral_cp_neighbors_stay_in_lockstep() -> None:
    tank = _unit(UnitClass.TANK, "M1A2")
    neutral_cp = SimpleNamespace(captured=Player.NEUTRAL, id=uuid4(), name="Neutral CP")
    red_cp = SimpleNamespace(captured=Player.RED, id=uuid4(), name="Red CP")

    # Blue connected ONLY to Neutral: 0 deployed, full pool stays in reserve.
    blue_vs_neutral = cast(
        ControlPoint,
        SimpleNamespace(
            id=uuid4(),
            captured=Player.BLUE,
            connected_points=[neutral_cp],
            frontline_unit_count_limit=15,
            has_frontline=False,
            base=SimpleNamespace(armor={tank: 10}, total_armor=10),
            name="Blue CP",
            stances={},
        ),
    )
    assert reserve_armor_for(blue_vs_neutral) == {tank: 10}
    gp_bn = GroundPlanner(blue_vs_neutral, cast(Any, SimpleNamespace()))
    assert gp_bn.connected_enemy_cp == []

    # Blue connected to both Red and Neutral: only Red receives combat groups.
    blue_vs_both = cast(
        ControlPoint,
        SimpleNamespace(
            id=uuid4(),
            captured=Player.BLUE,
            connected_points=[red_cp, neutral_cp],
            frontline_unit_count_limit=15,
            has_frontline=True,
            base=SimpleNamespace(armor={tank: 10}, total_armor=10),
            name="Blue CP",
            stances={red_cp.id: CombatStance.AGGRESSIVE},
        ),
    )
    gp_both = GroundPlanner(blue_vs_both, cast(Any, SimpleNamespace()))
    gp_both.plan_groundwar()
    assert gp_both.connected_enemy_cp == [red_cp]
    assert neutral_cp.id not in gp_both.units_per_cp
    assert sum(g.size for g in gp_both.units_per_cp[red_cp.id]) == 10
    assert reserve_armor_for(blue_vs_both) == {}

    # Neutral CP connected to Blue: never deploys to a front.
    neutral_with_armor = cast(
        ControlPoint,
        SimpleNamespace(
            id=uuid4(),
            captured=Player.NEUTRAL,
            connected_points=[blue_vs_neutral],
            frontline_unit_count_limit=15,
            has_frontline=False,
            base=SimpleNamespace(armor={tank: 6}, total_armor=6),
            name="Neutral CP",
            stances={},
        ),
    )
    assert reserve_armor_for(neutral_with_armor) == {tank: 6}
    assert (
        GroundPlanner(
            neutral_with_armor, cast(Any, SimpleNamespace())
        ).connected_enemy_cp
        == []
    )


def test_exact_integer_tiebreak_in_select_proportional() -> None:
    # Regression for IEEE-754 float flip: 28*30/150 - 5 == 0.5999999999999996 < 0.6.
    # Both u0 (count 28) and u4 (count 3) have exact remainder 3/5; larger pool u0 must win.
    counts = [28, 30, 13, 21, 3, 1, 9, 30, 15]
    units = [_unit(UnitClass.TANK, f"U{i}") for i in range(len(counts))]
    armor = dict(zip(units, counts))
    cp, _ = _cp(armor, limit=30)
    dep = deployable_armor(cp)
    assert sum(dep.values()) == 30
    assert dep[units[0]] == 6  # 5 + 1 from exact tie-break over units[4]
    assert dep.get(units[4], 0) == 0


def test_finish_turn_and_capture_clear_overrides_end_to_end() -> None:
    from game.sim import GameUpdateEvents

    tank = _unit(UnitClass.TANK, "M1A2")
    cp, enemy = _cp({tank: 6}, limit=15, stance=CombatStance.RETREAT)
    game = Game.__new__(Game)
    game.turn = 1
    game.informations = []
    game.ground_planners = {}
    game.frontline_stance_overrides = set()
    game.blue = cast(Any, SimpleNamespace(end_turn=lambda _e: None))
    game.red = cast(
        Any,
        SimpleNamespace(
            end_turn=lambda _e: None, process_tgo_procurement=lambda _e: None
        ),
    )
    game.theater = cast(
        Any,
        SimpleNamespace(controlpoints=[], ground_objects=[], player_points=lambda: []),
    )
    cast(Any, game).generate_conditions = lambda: None

    game.set_frontline_stance_override(cp, enemy, CombatStance.AGGRESSIVE)
    assert game.has_frontline_stance_override(cp, enemy) is True

    with patch("game.theater.shipmovement.move_and_reparent_ships"):
        game.finish_turn(GameUpdateEvents(), skipped=True)
    assert game.has_frontline_stance_override(cp, enemy) is False

    # ControlPoint.capture() clears overrides involving the captured CP.
    game.set_frontline_stance_override(cp, enemy, CombatStance.AGGRESSIVE)

    class _CaptureStub:
        def __init__(self, cp_id: Any) -> None:
            self.id = cp_id
            self.coalition = SimpleNamespace()
            self._coalition = self.coalition
            self.ground_unit_orders = SimpleNamespace(refund_all=lambda _c: None)
            self.base = SimpleNamespace(set_strength_to_minimum=lambda: None)
            self.connected_objectives: list[Any] = []

        def retreat_ground_units(self, _g: Any) -> None:
            pass

        def retreat_air_units(self, _g: Any) -> None:
            pass

        def release_parking_slots(self) -> None:
            pass

        def depopulate_uncapturable_tgos(self) -> None:
            pass

        def _clear_front_lines(self, _e: Any) -> None:
            pass

        def _create_missing_front_lines(self, _r: Any, _e: Any) -> None:
            pass

    fake_cp = _CaptureStub(cp.id)
    cast(Any, game).coalition_for = lambda _p: SimpleNamespace()
    game.laser_code_registry = cast(Any, SimpleNamespace())
    ControlPoint.capture(cast(Any, fake_cp), game, GameUpdateEvents(), Player.RED)
    assert game.has_frontline_stance_override(cp, enemy) is False


def test_strategy_selector_triggers_override_and_refresh_blocks_signals(
    capsys: pytest.CaptureFixture[str],
) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None

    tank = _unit(UnitClass.TANK, "M1A2")
    cp, enemy = _cp({tank: 8}, limit=15, stance=CombatStance.RETREAT)
    game = Game.__new__(Game)
    game.ground_planners = {}
    game.frontline_stance_overrides = set()

    replan_calls = 0
    orig_replan = game.replan_ground_planners

    def _counting_replan(*cps: ControlPoint) -> None:
        nonlocal replan_calls
        replan_calls += 1
        orig_replan(*cps)

    game.replan_ground_planners = _counting_replan  # type: ignore[method-assign]

    selector = QGroundForcesStrategySelector(cp, enemy, game)
    try:
        assert selector.currentData() == CombatStance.RETREAT
        assert game.has_frontline_stance_override(cp, enemy) is False

        # Programmatic refresh from CP must NOT register a manual override.
        cp.stances[enemy.id] = CombatStance.DEFENSIVE
        selector.refresh_from_cp()
        assert selector.currentData() == CombatStance.DEFENSIVE
        assert game.has_frontline_stance_override(cp, enemy) is False
        assert replan_calls == 0

        # Clicking the already-selected stance via `activated` locks override;
        # since no GroundPlanner exists yet on `game`, it initializes it once.
        def_idx = selector.currentIndex()
        cast(Any, selector).activated.emit(def_idx)
        assert game.has_frontline_stance_override(cp, enemy) is True
        assert replan_calls == 1

        # Re-locking an already-synced stance after clearing override records
        # the override without re-randomizing the matching GroundPlanner.
        game.clear_frontline_stance_overrides()
        cast(Any, selector).activated.emit(def_idx)
        assert game.has_frontline_stance_override(cp, enemy) is True
        assert replan_calls == 1

        # Selecting AGGRESSIVE sets the override and rebuilds GroundPlanner once
        # even if Qt emits activated immediately after currentIndexChanged.
        agg_idx = next(
            i
            for i in range(selector.count())
            if selector.itemData(i) == CombatStance.AGGRESSIVE
        )
        selector.setCurrentIndex(agg_idx)
        cast(Any, selector).activated.emit(agg_idx)
        assert cp.stances[enemy.id] == CombatStance.AGGRESSIVE
        assert game.has_frontline_stance_override(cp, enemy) is True
        assert replan_calls == 2
        assert cp.id in game.ground_planners
        assert "AttributeError" not in capsys.readouterr().err
    finally:
        selector.deleteLater()


def test_flot_artillery_standoff_keeps_medium_range_sph_behind_tank_line() -> None:
    m109 = CombatGroup(
        CombatGroupRole.ARTILLERY,
        _unit(UnitClass.ARTILLERY, "M109A6 Paladin", threat_range=22000),
        2,
    )
    gvozdika = CombatGroup(
        CombatGroupRole.ARTILLERY,
        _unit(UnitClass.ARTILLERY, "2S1 Gvozdika", threat_range=15000),
        2,
    )
    m270 = CombatGroup(
        CombatGroupRole.ARTILLERY,
        _unit(UnitClass.ARTILLERY, "M270A1", threat_range=90000),
        1,
    )
    mortar = CombatGroup(
        CombatGroupRole.ARTILLERY,
        _unit(UnitClass.ARTILLERY, "Short Mortar", threat_range=6000),
        1,
    )

    tank_min, tank_max = DISTANCE_FROM_FRONTLINE[CombatGroupRole.TANK]
    art_min, art_max = DISTANCE_FROM_FRONTLINE[CombatGroupRole.ARTILLERY]

    for _ in range(25):
        d_m109 = FlotGenerator.get_artilery_group_distance_from_frontline(m109)
        assert 12500 <= d_m109 <= 14500

        d_2s1 = FlotGenerator.get_artilery_group_distance_from_frontline(gvozdika)
        assert 5500 <= d_2s1 <= 7500

        d_m270 = FlotGenerator.get_artilery_group_distance_from_frontline(m270)
        assert art_min <= d_m270 <= art_max

        d_mortar = FlotGenerator.get_artilery_group_distance_from_frontline(mortar)
        assert tank_min <= d_mortar <= tank_max


def test_flot_plan_action_for_groups_tasks_recon_under_aggressive() -> None:
    terrain = PersianGulf()
    start_pos = Point(74000, 80000, terrain)
    to_cp_pos = Point(87386, 71722, terrain)

    class FakePoint:
        def __init__(self, position: Point) -> None:
            self.position = position
            self.tasks: list[Any] = []

        def add_task(self, task: Any) -> None:
            self.tasks.append(task)

    class FakeVehicleGroup:
        def __init__(self, position: Point, unit_count: int = 1) -> None:
            self.id = 42
            self.position = position
            self.points = [FakePoint(position)]
            self.units = [SimpleNamespace(heading=0) for _ in range(unit_count)]
            self.tasks: list[Any] = []
            self.manualHeading = False

        def add_waypoint(self, pos: Point, _action: Any = None) -> FakePoint:
            pt = FakePoint(pos)
            self.points.append(pt)
            return pt

        def add_trigger_action(self, task: Any) -> None:
            self.tasks.append(task)

    theater = SimpleNamespace(
        is_on_land=lambda _p: True,
        nearest_land_pos=lambda p: p,
    )
    game = SimpleNamespace(
        settings=SimpleNamespace(perf_moving_units=True, perf_artillery=True),
        ato_for=lambda _p: SimpleNamespace(packages=[]),
    )
    gen = FlotGenerator.__new__(FlotGenerator)
    gen.game = cast(Any, game)
    gen.conflict = cast(Any, SimpleNamespace(theater=theater))
    gen.mission = cast(
        Any,
        SimpleNamespace(start_time=0, triggerrules=SimpleNamespace(triggers=[])),
    )
    gen.wpt_pointaction = cast(Any, None)

    dcs_group = FakeVehicleGroup(start_pos, unit_count=2)
    recon_group = CombatGroup(
        CombatGroupRole.RECON, _unit(UnitClass.RECON, "LAV-25"), 2
    )
    from_cp = cast(Any, SimpleNamespace(position=Point(38949, 84271, terrain)))
    to_cp = cast(
        Any,
        SimpleNamespace(
            position=to_cp_pos,
            coalition=SimpleNamespace(player=Player.RED),
        ),
    )

    gen.plan_action_for_groups(
        CombatStance.AGGRESSIVE,
        [(cast(Any, dcs_group), recon_group)],
        [],
        Heading.from_degrees(5),
        from_cp,
        to_cp,
    )

    # Expect spawn + reform/hold + aggressive advance + morale retreat waypoint.
    assert len(dcs_group.points) == 4
    assert dcs_group.points[2].position.x > start_pos.x
    assert len(gen.mission.triggerrules.triggers) == 1

    # DEFENSIVE holds at reform waypoint and adds morale retreat without advance.
    def_group = FakeVehicleGroup(start_pos, unit_count=2)
    gen.plan_action_for_groups(
        CombatStance.DEFENSIVE,
        [(cast(Any, def_group), recon_group)],
        [],
        Heading.from_degrees(5),
        from_cp,
        to_cp,
    )
    assert len(def_group.points) == 3

    # RETREAT adds reform + 20 km south retreat + reposition facing enemy.
    ret_group = FakeVehicleGroup(start_pos, unit_count=1)
    gen.plan_action_for_groups(
        CombatStance.RETREAT,
        [(cast(Any, ret_group), recon_group)],
        [],
        Heading.from_degrees(5),
        from_cp,
        to_cp,
    )
    assert len(ret_group.points) == 4
    assert ret_group.points[2].position.x < start_pos.x

    # BREAKTHROUGH and ELIMINATION also task RECON to advance north.
    for stance in (CombatStance.BREAKTHROUGH, CombatStance.ELIMINATION):
        adv_group = FakeVehicleGroup(start_pos, unit_count=2)
        gen.plan_action_for_groups(
            stance,
            [(cast(Any, adv_group), recon_group)],
            [],
            Heading.from_degrees(5),
            from_cp,
            to_cp,
        )
        assert len(adv_group.points) == 4
        assert adv_group.points[2].position.x > start_pos.x


def test_on_load_upgrades_legacy_neutral_key_planner_and_is_idempotent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import itertools

    from dcs.vehicles import Armor
    from game import naming
    from game.theater.presetlocation import PresetLocation
    from game.theater.theatergroundobject import MotorpoolGroundObject

    monkeypatch.setattr(naming, "namegen", naming.namegen)

    tank = next(GroundUnitType.for_dcs_type(Armor.M_1_Abrams))
    red_cp = SimpleNamespace(captured=Player.RED, id=uuid4(), name="Red CP")
    neutral_cp = SimpleNamespace(captured=Player.NEUTRAL, id=uuid4(), name="Neutral CP")
    blue_cp = cast(
        ControlPoint,
        SimpleNamespace(
            id=uuid4(),
            captured=Player.BLUE,
            connected_points=[red_cp, neutral_cp],
            frontline_unit_count_limit=15,
            has_frontline=True,
            base=SimpleNamespace(armor={tank: 20}, total_armor=20),
            name="Blue CP",
            stances={red_cp.id: CombatStance.AGGRESSIVE},
            ground_objects=[],
        ),
    )
    motorpool = MotorpoolGroundObject(
        "Blue CP Motorpool 0",
        PresetLocation(
            "pool",
            Point(0.0, 0.0, PersianGulf()),
            Heading.from_degrees(0),
        ),
        blue_cp,
        None,
    )
    blue_cp.ground_objects.append(motorpool)

    # Simulate a pre-PR-#23 pickled GroundPlanner that allocated 5 of 15 deployed
    # tanks to the neutral neighbor (total sum still equals 15, but keys are stale).
    legacy_gp = SimpleNamespace(
        connected_enemy_cp=[red_cp, neutral_cp],
        units_per_cp={
            red_cp.id: [CombatGroup(CombatGroupRole.TANK, tank, 10)],
            neutral_cp.id: [CombatGroup(CombatGroupRole.TANK, tank, 5)],
        },
    )
    group_ids = itertools.count(1)
    unit_ids = itertools.count(1)
    game = Game.__new__(Game)
    game.ground_planners = {blue_cp.id: cast(Any, legacy_gp)}
    game.frontline_stance_overrides = set()
    game.theater = cast(Any, SimpleNamespace(controlpoints=[blue_cp]))
    game.settings = cast(
        Any, SimpleNamespace(motorpool_spawn_cap=10, motorpool_enabled=True)
    )
    game.name_generator = naming.namegen
    cast(Any, game).next_group_id = lambda: next(group_ids)
    cast(Any, game).next_unit_id = lambda: next(unit_ids)
    game.blue = cast(
        Any,
        SimpleNamespace(
            faction=SimpleNamespace(
                apply_mod_settings=lambda: None,
                mod_settings=SimpleNamespace(ch_aim174b=False),
            )
        ),
    )
    game.red = cast(
        Any,
        SimpleNamespace(
            faction=SimpleNamespace(
                apply_mod_settings=lambda: None,
                mod_settings=SimpleNamespace(ch_aim174b=False),
            )
        ),
    )
    cast(Any, game).compute_unculled_zones = lambda _e: None
    cast(Any, game).compute_threat_zones = lambda _e: None

    assert game._ground_planner_matches_deployable(blue_cp) is False
    assert motorpool.unit_count == 0

    with (
        patch("game.game.LuaPluginManager.load_settings"),
        patch("game.game.ObjectiveDistanceCache.set_theater"),
        patch("game.game.set_ch_aim174b_active"),
    ):
        game.on_load(game_still_initializing=False)
        upgraded_gp = game.ground_planners[blue_cp.id]
        assert naming.namegen is not None
        assert upgraded_gp.connected_enemy_cp == [red_cp]
        assert set(upgraded_gp.units_per_cp.keys()) == {red_cp.id}
        assert sum(g.size for g in upgraded_gp.units_per_cp[red_cp.id]) == 15
        # Reserve = 20 - 15 = 5 tanks reconciled into the MotorpoolGroundObject.
        assert motorpool.unit_count == 5
        assert game._ground_planner_matches_deployable(blue_cp) is True

        # Second load is idempotent and keeps the exact planner instance.
        game.on_load(game_still_initializing=False)
        assert game.ground_planners[blue_cp.id] is upgraded_gp
        assert motorpool.unit_count == 5


def test_pending_transfers_refresh_origin_ground_planner() -> None:
    from datetime import datetime
    from game.sim import GameUpdateEvents
    from game.theater.base import Base
    from game.transfers import PendingTransfers, TransferOrder

    tank = _unit(UnitClass.TANK, "M1A2")
    arty = _unit(UnitClass.ARTILLERY, "M270")
    red_cp = SimpleNamespace(captured=Player.RED, id=uuid4(), name="Red CP")
    base = Base()
    base.armor = {tank: 2, arty: 10}
    origin = cast(
        ControlPoint,
        SimpleNamespace(
            id=uuid4(),
            captured=Player.BLUE,
            connected_points=[red_cp],
            frontline_unit_count_limit=15,
            has_frontline=True,
            base=base,
            name="Origin CP",
            stances={red_cp.id: CombatStance.DEFENSIVE},
            ground_objects=[],
        ),
    )
    dest = cast(
        ControlPoint,
        SimpleNamespace(
            id=uuid4(),
            captured=Player.BLUE,
            connected_points=[],
            frontline_unit_count_limit=15,
            has_frontline=False,
            base=Base(),
            name="Dest CP",
            stances={},
            ground_objects=[],
        ),
    )
    game = Game.__new__(Game)
    game.ground_planners = {}
    game.replan_ground_planners(origin)
    assert (
        sum(g.size for g in game.ground_planners[origin.id].units_per_cp[red_cp.id])
        == 12
    )

    pt = PendingTransfers.__new__(PendingTransfers)
    pt.game = game
    pt.player = Player.BLUE
    pt.pending_transfers = []
    cast(Any, pt).arrange_transport = lambda *_a, **_k: None

    order = TransferOrder(origin, dest, {arty: 4}, player=Player.BLUE)
    pt.new_transfer(order, datetime(2026, 1, 1), GameUpdateEvents())
    assert (
        sum(g.size for g in game.ground_planners[origin.id].units_per_cp[red_cp.id])
        == 8
    )

    pt.cancel_transfer(order, GameUpdateEvents())
    assert (
        sum(g.size for g in game.ground_planners[origin.id].units_per_cp[red_cp.id])
        == 12
    )


def test_disband_uncompletable_transfers_refreshes_ground_planners() -> None:
    from game.sim import GameUpdateEvents
    from game.theater.base import Base
    from game.transfers import PendingTransfers, TransferOrder

    tank = _unit(UnitClass.TANK, "M1A2")
    red_cp = SimpleNamespace(captured=Player.RED, id=uuid4(), name="Red CP")

    def _cp_with_base(name: str, friendly: bool, tanks: int) -> ControlPoint:
        base = Base()
        if tanks:
            base.armor = {tank: tanks}
        return cast(
            ControlPoint,
            SimpleNamespace(
                id=uuid4(),
                captured=Player.BLUE if friendly else Player.RED,
                connected_points=[red_cp] if friendly else [],
                frontline_unit_count_limit=15,
                has_frontline=friendly,
                base=base,
                name=name,
                stances={red_cp.id: CombatStance.DEFENSIVE} if friendly else {},
                ground_objects=[],
                is_friendly=lambda p, f=friendly: f and p == Player.BLUE,
            ),
        )

    origin = _cp_with_base("Origin", friendly=True, tanks=3)
    escape = _cp_with_base("Escape", friendly=True, tanks=2)
    dest = _cp_with_base("Dest", friendly=True, tanks=0)

    game = Game.__new__(Game)
    game.ground_planners = {}
    game.replan_ground_planners(origin, escape)
    assert (
        sum(g.size for g in game.ground_planners[origin.id].units_per_cp[red_cp.id])
        == 3
    )
    assert (
        sum(g.size for g in game.ground_planners[escape.id].units_per_cp[red_cp.id])
        == 2
    )

    pt = PendingTransfers.__new__(PendingTransfers)
    pt.game = game
    pt.player = Player.BLUE
    cast(Any, pt).network_for = lambda _cp: SimpleNamespace(
        has_path_between=lambda _a, _b: False
    )

    # Case 1: origin still friendly but route cut -> disbanded back into origin.
    order_origin = TransferOrder(origin, dest, {tank: 4}, player=Player.BLUE)
    pt.pending_transfers = [order_origin]
    pt.disband_uncompletable_transfers(GameUpdateEvents())
    assert pt.pending_transfers == []
    assert origin.base.armor[tank] == 7
    assert (
        sum(g.size for g in game.ground_planners[origin.id].units_per_cp[red_cp.id])
        == 7
    )

    # Case 2: origin captured -> disbanded to escape route CP and replans escape.
    captured_origin = _cp_with_base("Captured Origin", friendly=False, tanks=0)
    order_escape = TransferOrder(captured_origin, dest, {tank: 5}, player=Player.BLUE)
    cast(Any, order_escape).find_escape_route = lambda: escape
    pt.pending_transfers = [order_escape]
    pt.disband_uncompletable_transfers(GameUpdateEvents())
    assert pt.pending_transfers == []
    assert escape.base.armor[tank] == 7
    assert (
        sum(g.size for g in game.ground_planners[escape.id].units_per_cp[red_cp.id])
        == 7
    )
