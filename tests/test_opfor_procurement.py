from __future__ import annotations

from dataclasses import dataclass
import random
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import patch

from dcs.mapping import Point
from dcs.terrain import Caucasus

from game.config import RUNWAY_REPAIR_COST
from game.data.units import UnitClass
from game.game import Game
from game.procurement import ProcurementAi, _describe_tgo_type, _weighted_order
from game.theater import Player
from game.theater.theatergroup import SceneryUnit, TheaterUnit
from game.theater.theatergroundobject import SamGroundObject, TheaterGroundObject


def _fake_unit(
    price: int,
    alive: bool,
    pos: Point,
    *,
    repairable: bool = True,
    repair_ready_turn: int | None = None,
    name: str = "",
    display_name: str = "",
) -> SimpleNamespace:
    return SimpleNamespace(
        alive=alive,
        repairable=repairable,
        repair_ready_turn=repair_ready_turn,
        position=pos,
        name=name,
        unit_type=(
            SimpleNamespace(price=price, display_name=display_name or name)
            if price > 0
            else None
        ),
        revive=lambda _events: None,
    )


def _fake_tgo(
    name: str,
    category: str,
    pos: Point,
    units: list[SimpleNamespace],
    cp: Any,
    *,
    destroyed_on_turn: int | None = None,
    rebuild_ready_turn: int | None = None,
    sea_object: bool = False,
    is_naval_control_point: bool = False,
    purchasable: bool = True,
    is_iads: bool = False,
) -> Any:
    tgo = SimpleNamespace(
        name=name,
        category=category,
        position=pos,
        control_point=cp,
        destroyed_on_turn=destroyed_on_turn,
        rebuild_ready_turn=rebuild_ready_turn,
        sea_object=sea_object,
        is_naval_control_point=is_naval_control_point,
        purchasable=purchasable,
        is_iads=is_iads,
    )

    def _is_dead() -> bool:
        return sum(1 for u in units if u.alive) == 0

    def _dead_units() -> list[SimpleNamespace]:
        return [u for u in units if not u.alive]

    def _update_timer(turn: int, min_turns: int = 6, max_turns: int = 9) -> None:
        TheaterGroundObject.update_destruction_timer(
            cast(Any, proxy), turn, min_turns, max_turns
        )

    def _update_unit_timers(turn: int, min_turns: int = 3, max_turns: int = 6) -> None:
        TheaterGroundObject.update_unit_repair_timers(
            cast(Any, proxy), turn, min_turns, max_turns
        )

    tgo.units = units
    tgo.unit_count = len(units)
    tgo.groups = [SimpleNamespace(units=units)]
    tgo.invalidate_threat_poly = lambda: None
    tgo.update_destruction_timer = _update_timer
    tgo.update_unit_repair_timers = _update_unit_timers
    setattr(tgo, "__str__", lambda: category)

    class _Proxy:
        def __getattr__(self, item: str) -> Any:
            if item == "is_dead":
                return _is_dead()
            if item == "dead_units":
                return _dead_units()
            return getattr(tgo, item)

        def __setattr__(self, item: str, value: Any) -> None:
            setattr(tgo, item, value)

    proxy = _Proxy()
    return proxy


def _make_stub_game(
    turn: int,
    red_tgos: list[Any],
    red_squadrons: list[Any] | None = None,
) -> tuple[Game, list[str], list[list[Point]]]:
    terrain = Caucasus()
    messages: list[str] = []
    cleared: list[list[Point]] = []
    red_cp = SimpleNamespace(
        name="RED CP",
        position=Point(10000, 0, terrain),
        ground_objects=red_tgos,
        unclaimed_parking=lambda _p: 10,
    )
    blue_cp = SimpleNamespace(
        name="BLUE CP",
        position=Point(0, 0, terrain),
        ground_objects=[],
    )
    for tgo in red_tgos:
        tgo.control_point = red_cp

    theater = SimpleNamespace(
        controlpoints=[red_cp, blue_cp],
        enemy_points=lambda: [red_cp],
        player_points=lambda: [blue_cp],
        terrain=terrain,
    )
    air_wing = SimpleNamespace(
        squadrons=red_squadrons or [],
        iter_squadrons=lambda: iter(red_squadrons or []),
    )
    coalition = SimpleNamespace(procurement_requests=set())

    def _clear_near(positions: list[Point], radius_m: float = 25.0) -> int:
        pos_list = list(positions)
        cleared.append(pos_list)
        return len(pos_list)

    game = SimpleNamespace(
        turn=turn,
        theater=theater,
        settings=SimpleNamespace(
            auto_procurement_balance_red=50,
            frontline_reserves_factor_red=100,
            reserves_procurement_target_red=10,
            opfor_max_tgo_rebuilds_per_turn=2,
            opfor_max_tgo_unit_repairs_per_turn=3,
            opfor_tgo_repair_min_turns=3,
            opfor_tgo_repair_max_turns=6,
            opfor_tgo_rebuild_min_turns=6,
            opfor_tgo_rebuild_max_turns=9,
        ),
        air_wing_for=lambda _p: air_wing,
        coalition_for=lambda _p: coalition,
        threat_zone_for=lambda _p: SimpleNamespace(threatened=lambda _pt: False),
        message=lambda msg: messages.append(msg),
        clear_destroyed_units_near=_clear_near,
    )
    return cast(Game, game), messages, cleared


def test_tgo_destruction_timer_random_6_to_9_and_legacy_setstate() -> None:
    obj = object.__new__(SamGroundObject)
    TheaterGroundObject.__setstate__(obj, {"groups": []})
    assert obj.destroyed_on_turn is None
    assert obj.rebuild_ready_turn is None

    terrain = Caucasus()
    u = _fake_unit(50, alive=False, pos=Point(0, 0, terrain))

    class _StubGroup:
        def __init__(self, units: list[SimpleNamespace]) -> None:
            self.units = units

        @property
        def unit_count(self) -> int:
            return len(self.units)

        @property
        def alive_units(self) -> int:
            return sum(1 for unit in self.units if unit.alive)

    obj.groups = [cast(Any, _StubGroup([u]))]

    with patch("random.randint", return_value=7):
        obj.update_destruction_timer(20)
    assert obj.destroyed_on_turn == 20
    assert obj.rebuild_ready_turn == 27

    # Subsequent turns do not push out the timer.
    with patch("random.randint", return_value=9):
        obj.update_destruction_timer(21)
    assert obj.rebuild_ready_turn == 27

    # Reviving clears the timer.
    u.alive = True
    obj.update_destruction_timer(28)
    assert obj.destroyed_on_turn is None
    assert obj.rebuild_ready_turn is None


def test_theater_unit_legacy_setstate_and_scenery_unit() -> None:
    unit = object.__new__(TheaterUnit)
    unit.__setstate__({"alive": False})
    assert unit.repair_ready_turn is None

    scenery = object.__new__(SceneryUnit)
    scenery.__setstate__({"alive": False})
    assert scenery.repair_ready_turn is None


def test_opfor_spending_priority_ground_then_air_then_destroyed_armor_then_aa() -> None:
    terrain = Caucasus()
    pos_dam_armor = Point(5000, 0, terrain)
    pos_dead_armor = Point(6000, 0, terrain)
    pos_dead_aa = Point(7000, 0, terrain)

    damaged_armor = _fake_tgo(
        "DAM_ARMOR",
        "armor",
        pos_dam_armor,
        [
            _fake_unit(20, alive=True, pos=pos_dam_armor),
            _fake_unit(20, alive=False, pos=pos_dam_armor, repair_ready_turn=20),
        ],
        None,
    )
    dead_armor = _fake_tgo(
        "SHOEBILL",
        "armor",
        pos_dead_armor,
        [_fake_unit(40, alive=False, pos=pos_dead_armor)],
        None,
        destroyed_on_turn=15,
        rebuild_ready_turn=20,
    )
    dead_aa = _fake_tgo(
        "HARAMBE",
        "aa",
        pos_dead_aa,
        [_fake_unit(50, alive=False, pos=pos_dead_aa)],
        None,
        destroyed_on_turn=15,
        rebuild_ready_turn=20,
    )
    sq_loc = SimpleNamespace(
        position=Point(10000, 0, terrain), unclaimed_parking=lambda _p: 5
    )

    class _StubSquadron:
        def __init__(self) -> None:
            self.aircraft = SimpleNamespace(
                price=30, helicopter=False, lha_capable=False
            )
            self.location = sq_loc
            self.owned_aircraft = 1
            self.max_size = 2
            self.pending_deliveries = 0
            self.pilot_limits_enabled = False
            self.expected_pilots_next_turn = 10

        @property
        def expected_size_next_turn(self) -> int:
            return self.owned_aircraft + self.pending_deliveries

        @staticmethod
        def has_aircraft_capacity_for(_n: int) -> bool:
            return True

    depleted_sq = _StubSquadron()

    game, _msgs, cleared = _make_stub_game(
        turn=20,
        red_tgos=[dead_aa, dead_armor, damaged_armor],
        red_squadrons=[depleted_sq],
    )
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, True)

    # Phase 1 (finish_turn): spend_tgo_budget reserves 30 for the depleted squadron,
    # repairs damaged armor (20), then rebuilds SHOEBILL armor (40), leaving HARAMBE (50).
    # Phase 2 (initialize_turn): spend_budget buys the 1 replacement aircraft (30),
    # leaving 5 and never mutating TGOs.
    with (
        patch("game.procurement.ParkingType.from_squadron", return_value=None),
        patch("game.procurement.random.random", return_value=0.5),
    ):
        after_tgo = ai.spend_tgo_budget(95)
        leftover = ai.spend_budget(after_tgo)

    assert after_tgo == 35
    assert leftover == 5
    assert all(u.alive for u in damaged_armor.units)
    assert depleted_sq.pending_deliveries == 1
    assert not dead_armor.is_dead
    assert dead_aa.is_dead  # Could not afford AA after armor
    assert len(cleared) == 2


def test_opfor_does_not_replace_destroyed_tgo_before_cooldown_expires() -> None:
    terrain = Caucasus()
    pos = Point(5000, 0, terrain)
    dead_aa = _fake_tgo(
        "HARAMBE",
        "aa",
        pos,
        [_fake_unit(50, alive=False, pos=pos)],
        None,
        destroyed_on_turn=18,
        rebuild_ready_turn=23,
    )
    game, _msgs, _cleared = _make_stub_game(turn=22, red_tgos=[dead_aa])
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, False, False)

    leftover = ai.spend_tgo_budget(500)
    assert leftover == 500
    assert dead_aa.is_dead

    game.turn = 23
    leftover = ai.spend_tgo_budget(500)
    assert leftover == 450
    assert not dead_aa.is_dead
    assert dead_aa.destroyed_on_turn is None
    assert dead_aa.rebuild_ready_turn is None


def test_opfor_frontline_budget_share_does_not_starve_air_wing() -> None:
    @dataclass(frozen=True)
    class _StubGroundUnit:
        price: int
        unit_class: UnitClass

    terrain = Caucasus()
    unit_type = _StubGroundUnit(price=20, unit_class=UnitClass.TANK)
    orders: list[dict[Any, int]] = []
    red_cp = SimpleNamespace(
        name="RED CP",
        position=Point(10000, 0, terrain),
        ground_objects=[],
        has_active_frontline=True,
        has_ground_unit_source=lambda _g: True,
        frontline_unit_count_limit=10,
        is_global=False,
        can_recruit_ground_units=lambda _g: True,
        allocated_ground_units=lambda _t: SimpleNamespace(
            total=0, total_value=0, all={}
        ),
        allocated_aircraft=lambda _p: SimpleNamespace(total_value=0),
        ground_unit_orders=SimpleNamespace(order=lambda d: orders.append(d)),
        unclaimed_parking=lambda _p: 5,
    )
    sq_loc = SimpleNamespace(
        position=Point(10000, 0, terrain), unclaimed_parking=lambda _p: 5
    )

    class _StubSquadron:
        def __init__(self) -> None:
            self.aircraft = SimpleNamespace(
                price=50, helicopter=False, lha_capable=False
            )
            self.location = sq_loc
            self.owned_aircraft = 0
            self.max_size = 2
            self.pending_deliveries = 0
            self.pilot_limits_enabled = False
            self.expected_pilots_next_turn = 10

        @property
        def expected_size_next_turn(self) -> int:
            return self.owned_aircraft + self.pending_deliveries

        @staticmethod
        def has_aircraft_capacity_for(_n: int) -> bool:
            return True

    sq = _StubSquadron()
    game, _msgs, _cleared = _make_stub_game(turn=5, red_tgos=[], red_squadrons=[sq])
    game_any = cast(Any, game)
    game_any.theater.controlpoints = [red_cp]
    game_any.theater.enemy_points = lambda: [red_cp]
    game_any.coalition_for(Player.RED).transfers = SimpleNamespace()
    faction = cast(
        Any,
        SimpleNamespace(
            frontline_units=[unit_type],
            artillery_units=[],
            all_aircrafts=[sq.aircraft],
            has_access_to_unit_class=lambda _c: False,
        ),
    )
    ai = ProcurementAi(game, Player.RED, faction, False, True, True)
    with (
        patch("game.procurement.ParkingType.from_squadron", return_value=None),
        patch.object(ai, "most_needed_unit_class", return_value=UnitClass.TANK),
    ):
        leftover = ai.spend_budget(100)

    # With 50/50 split on 100, frontline gets 50 (buys 2x20=40, returns 10 -> 60 left),
    # then air wing gets 60 (buys 1x50=50, leaving 10).
    assert sq.pending_deliveries == 1
    assert len(orders) == 2
    assert leftover == 10


def test_opfor_initialize_turn_spend_budget_never_mutates_tgos() -> None:
    terrain = Caucasus()
    pos = Point(5000, 0, terrain)
    dead_aa = _fake_tgo(
        "HARAMBE",
        "aa",
        pos,
        [_fake_unit(50, alive=False, pos=pos)],
        None,
        destroyed_on_turn=10,
        rebuild_ready_turn=15,
    )
    game, _msgs, cleared = _make_stub_game(turn=20, red_tgos=[dead_aa])
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, True)

    assert ai.spend_budget(500) == 500
    assert ai.spend_budget(500) == 500
    assert dead_aa.is_dead
    assert not cleared


def test_opfor_skips_naval_coastal_missile_and_non_repairable_units() -> None:
    terrain = Caucasus()
    pos = Point(5000, 0, terrain)
    ship = _fake_tgo(
        "DESTROYER",
        "ship",
        pos,
        [_fake_unit(50, alive=False, pos=pos)],
        None,
        sea_object=True,
        purchasable=True,
        destroyed_on_turn=1,
        rebuild_ready_turn=5,
    )
    coastal = _fake_tgo(
        "COASTAL",
        "coastal",
        pos,
        [_fake_unit(50, alive=False, pos=pos)],
        None,
        purchasable=False,
        destroyed_on_turn=1,
        rebuild_ready_turn=5,
    )
    missile = _fake_tgo(
        "SCUD",
        "missile",
        pos,
        [_fake_unit(50, alive=False, pos=pos)],
        None,
        purchasable=False,
        destroyed_on_turn=1,
        rebuild_ready_turn=5,
    )
    scenery = _fake_unit(0, alive=False, pos=pos, repairable=False)
    vehicle = _fake_unit(40, alive=False, pos=pos, repairable=True)
    armor = _fake_tgo(
        "MIXED_ARMOR",
        "armor",
        pos,
        [vehicle, scenery],
        None,
        destroyed_on_turn=1,
        rebuild_ready_turn=5,
    )

    game, _msgs, _cleared = _make_stub_game(
        turn=10, red_tgos=[ship, coastal, missile, armor]
    )
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, False)

    leftover = ai.spend_tgo_budget(500)
    assert leftover == 460
    assert ship.is_dead
    assert coastal.is_dead
    assert missile.is_dead
    assert vehicle.alive
    assert not scenery.alive


def test_clear_destroyed_units_near_scrubs_local_wrecks_only() -> None:
    terrain = Caucasus()
    obj = object.__new__(Game)
    obj._Game__destroyed_units = [  # type: ignore[attr-defined]
        {"type": "T-72B", "x": 100.0, "z": 200.0, "orientation": 0},
        {"type": "T-72B", "x": 110.0, "z": 200.0, "orientation": 0},
        {"type": "T-72B", "x": 150.0, "z": 200.0, "orientation": 0},
        {"type": "BAD_ENTRY"},
    ]

    removed = obj.clear_destroyed_units_near(
        [Point(100.0, 200.0, terrain)], radius_m=25.0
    )
    assert removed == 2
    remaining = obj.get_destroyed_units()
    assert len(remaining) == 2
    assert remaining[0]["x"] == 150.0
    assert remaining[1]["type"] == "BAD_ENTRY"


def test_blue_procurement_does_not_auto_replace_tgos() -> None:
    terrain = Caucasus()
    pos = Point(5000, 0, terrain)
    dead_aa = _fake_tgo(
        "BLUE_SAM",
        "aa",
        pos,
        [_fake_unit(50, alive=False, pos=pos)],
        None,
        destroyed_on_turn=10,
        rebuild_ready_turn=14,
    )
    game, _msgs, _cleared = _make_stub_game(turn=20, red_tgos=[dead_aa])
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.BLUE, faction, False, False, False)

    leftover = ai.spend_tgo_budget(500)
    assert leftover == 500
    assert dead_aa.is_dead


def test_partial_sa5_sr_kill_obeys_multi_turn_repair_cooldown() -> None:
    terrain = Caucasus()
    pos = Point(5000, 0, terrain)
    sr = _fake_unit(
        16,
        alive=False,
        pos=pos,
        name="SAM SA-5 S-200 ST-68U 'Tin Shield' SR",
    )
    tr = _fake_unit(
        18,
        alive=True,
        pos=pos,
        name="SAM SA-5 S-200 'Square Pair' TR",
    )
    ln = _fake_unit(
        12,
        alive=True,
        pos=pos,
        name="SAM SA-5 S-200 'Gammon' LN",
    )
    sa5 = _fake_tgo("NARWHAL", "aa", pos, [sr, tr, ln], None)
    game, messages, _cleared = _make_stub_game(turn=20, red_tgos=[sa5])
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, False)

    # First turn after SR kill: stamped with 3-6 turn wait, NOT repaired immediately.
    with patch("random.randint", return_value=4):
        leftover = ai.spend_tgo_budget(1000)
    assert leftover == 1000
    assert not sr.alive
    assert sr.repair_ready_turn == 24
    assert any("Pending: 1 unit repair(s) (next T24)" in m for m in messages)

    # Intermediate turn: SR stays dead; a newly killed TR gets its own full cooldown.
    tr.alive = False
    game.turn = 22
    with patch("random.randint", return_value=5):
        leftover = ai.spend_tgo_budget(1000)
    assert leftover == 1000
    assert not sr.alive
    assert not tr.alive
    assert sr.repair_ready_turn == 24
    assert tr.repair_ready_turn == 27

    # Turn 24: SR repairs with (SA-5) label and clears cooldown; TR still waits until T27.
    game.turn = 24
    leftover = ai.spend_tgo_budget(1000)
    assert leftover == 984
    assert sr.alive
    assert sr.repair_ready_turn is None
    assert not tr.alive
    assert tr.repair_ready_turn == 27
    assert any(
        "OPFOR repaired 1 unit(s) at NARWHAL (RED CP) (SA-5)" in m for m in messages
    )


def test_opfor_per_turn_caps_for_unit_repairs_and_site_rebuilds() -> None:
    terrain = Caucasus()
    pos = Point(5000, 0, terrain)

    # 5 ready dead units across two living sites; cap = 3 unit repairs/turn.
    site_a = _fake_tgo(
        "SITE_A",
        "aa",
        pos,
        [
            _fake_unit(50, alive=True, pos=pos, name="SA-15 Tor"),
            _fake_unit(
                40, alive=False, pos=pos, repair_ready_turn=20, name="SA-15 Tor"
            ),
            _fake_unit(
                30, alive=False, pos=pos, repair_ready_turn=20, name="SA-15 Tor"
            ),
        ],
        None,
    )
    site_b = _fake_tgo(
        "SITE_B",
        "aa",
        Point(6000, 0, terrain),
        [
            _fake_unit(50, alive=True, pos=pos, name="SA-15 Tor"),
            _fake_unit(
                25, alive=False, pos=pos, repair_ready_turn=20, name="SA-15 Tor"
            ),
            _fake_unit(
                20, alive=False, pos=pos, repair_ready_turn=20, name="SA-15 Tor"
            ),
            _fake_unit(
                15, alive=False, pos=pos, repair_ready_turn=20, name="SA-15 Tor"
            ),
        ],
        None,
    )

    # 4 ready destroyed sites; cap = 2 full site rebuilds/turn.
    dead_sites = [
        _fake_tgo(
            f"DEAD_{i}",
            "aa",
            Point(7000 + i * 500, 0, terrain),
            [_fake_unit(10, alive=False, pos=pos, name="SA-11 Buk")],
            None,
            destroyed_on_turn=10,
            rebuild_ready_turn=20,
        )
        for i in range(4)
    ]

    game, messages, _cleared = _make_stub_game(
        turn=20, red_tgos=[site_a, site_b, *dead_sites]
    )
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, False)

    with patch("game.procurement.random.random", return_value=0.5):
        leftover = ai.spend_tgo_budget(5000)
    repaired_count = sum(1 for u in site_a.units + site_b.units if u.alive) - 2
    rebuilt_count = sum(1 for t in dead_sites if not t.is_dead)
    assert repaired_count == 3
    assert rebuilt_count == 2
    assert leftover == 5000 - (40 + 30 + 25) - (10 + 10)
    assert any("OPFOR rebuilt destroyed DEAD_0 (RED CP) (SA-11)" in m for m in messages)
    assert any(
        "Pending: 2 unit repair(s) (next T20), 2 site rebuild(s) (next T20)" in m
        for m in messages
    )


def test_opfor_prioritizes_armor_t72_over_closer_aa_under_caps_and_frontline_deficit() -> (
    None
):
    @dataclass(frozen=True)
    class _StubGroundUnit:
        price: int
        unit_class: UnitClass

    terrain = Caucasus()
    unit_type = _StubGroundUnit(price=40, unit_class=UnitClass.TANK)

    # Closer AA site (x=1000) vs farther armor site (x=9000): armor must still win.
    closer_aa = _fake_tgo(
        "CLOSE_AA",
        "aa",
        Point(1000, 0, terrain),
        [
            _fake_unit(50, alive=True, pos=Point(1000, 0, terrain), name="SA-15 Tor"),
            _fake_unit(
                50,
                alive=False,
                pos=Point(1000, 0, terrain),
                repair_ready_turn=20,
                name="SA-15 Tor",
            ),
        ],
        None,
    )
    far_armor = _fake_tgo(
        "FAR_T72",
        "armor",
        Point(9000, 0, terrain),
        [
            _fake_unit(20, alive=True, pos=Point(9000, 0, terrain), name="T-72B"),
            _fake_unit(
                20,
                alive=False,
                pos=Point(9000, 0, terrain),
                repair_ready_turn=20,
                name="T-72B",
            ),
        ],
        None,
    )

    game, _messages, _cleared = _make_stub_game(
        turn=20, red_tgos=[closer_aa, far_armor]
    )
    cast(Any, game).settings.opfor_max_tgo_unit_repairs_per_turn = 1
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, False)

    with patch("game.procurement.random.random", return_value=0.5):
        ai.spend_tgo_budget(500)
    assert all(u.alive for u in far_armor.units)
    assert len(closer_aa.dead_units) == 1

    # Full 100% frontline deficit protection: budget=120, deficit=120 -> 0 spent on AA repair.
    red_cp = cast(Any, game).theater.enemy_points()[0]
    red_cp.has_active_frontline = True
    red_cp.has_ground_unit_source = lambda _g: True
    red_cp.frontline_unit_count_limit = 3
    red_cp.allocated_ground_units = lambda _t: SimpleNamespace(
        total=0, total_value=0, all={}
    )
    red_cp.allocated_aircraft = lambda _p: SimpleNamespace(total_value=0)
    cast(Any, game).coalition_for(Player.RED).transfers = SimpleNamespace()
    faction_with_ground = cast(
        Any,
        SimpleNamespace(
            frontline_units=[unit_type], artillery_units=[], all_aircrafts=[]
        ),
    )
    ai_prot = ProcurementAi(game, Player.RED, faction_with_ground, False, True, False)
    assert ai_prot.spend_tgo_budget(120) == 120
    assert len(closer_aa.dead_units) == 1


def test_describe_tgo_type_ignores_parenthetical_sa_hints() -> None:
    terrain = Caucasus()
    pos = Point(0, 0, terrain)
    tgo_ks19 = _fake_tgo(
        "GOSHAWK",
        "aa",
        pos,
        [
            _fake_unit(14, alive=True, pos=pos, name="SAM P19 'Flat Face' SR (SA-2/3)"),
            _fake_unit(10, alive=True, pos=pos, name="AAA KS-19 100mm"),
        ],
        None,
    )
    assert _describe_tgo_type(tgo_ks19) == "KS-19"

    tgo_sa11 = _fake_tgo(
        "HARAMBE",
        "aa",
        pos,
        [_fake_unit(30, alive=True, pos=pos, name="SAM SA-11 Buk TEL")],
        None,
    )
    assert _describe_tgo_type(tgo_sa11) == "SA-11"

    tgo_ewr = _fake_tgo("WATCHER", "ewr", pos, [], None)
    assert _describe_tgo_type(tgo_ewr) == "EWR"


def test_opfor_prefers_active_frontline_over_closer_isolated_blue_cp() -> None:
    terrain = Caucasus()
    front_aa = _fake_tgo(
        "FRONT_AA",
        "aa",
        Point(90_000, 0, terrain),
        [
            _fake_unit(50, alive=True, pos=Point(90_000, 0, terrain), name="SA-15 Tor"),
            _fake_unit(
                50,
                alive=False,
                pos=Point(90_000, 0, terrain),
                repair_ready_turn=20,
                name="SA-15 Tor",
            ),
        ],
        None,
    )
    rear_aa = _fake_tgo(
        "REAR_AA",
        "aa",
        Point(280_000, 0, terrain),
        [
            _fake_unit(
                50, alive=True, pos=Point(280_000, 0, terrain), name="SA-15 Tor"
            ),
            _fake_unit(
                50,
                alive=False,
                pos=Point(280_000, 0, terrain),
                repair_ready_turn=20,
                name="SA-15 Tor",
            ),
        ],
        None,
    )
    game, _messages, _cleared = _make_stub_game(turn=20, red_tgos=[rear_aa, front_aa])
    game_any = cast(Any, game)
    game_any.settings.opfor_max_tgo_unit_repairs_per_turn = 1
    isolated_blue_cp = SimpleNamespace(
        name="ISLAND CP",
        position=Point(300_000, 0, terrain),
        ground_objects=[],
    )
    game_any.theater.player_points = lambda: [isolated_blue_cp]
    game_any.theater.conflicts = lambda: [
        SimpleNamespace(position=Point(80_000, 0, terrain))
    ]

    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, False)

    with patch("game.procurement.random.random", return_value=0.5):
        ai.spend_tgo_budget(500)
    assert all(u.alive for u in front_aa.units)
    assert len(rear_aa.dead_units) == 1

    # When no active frontlines exist, fall back to closest opposing CP (ISLAND CP).
    front_aa.units[1].alive = False
    front_aa.units[1].repair_ready_turn = 20
    game_any.theater.conflicts = lambda: []
    with patch("game.procurement.random.random", return_value=0.5):
        ai.spend_tgo_budget(500)
    assert all(u.alive for u in rear_aa.units)
    assert len(front_aa.dead_units) == 1


def test_opfor_frontline_aa_outweighs_deep_rear_armor() -> None:
    terrain = Caucasus()
    front_aa = _fake_tgo(
        "FRONT_AA",
        "aa",
        Point(10_000, 0, terrain),
        [
            _fake_unit(50, alive=True, pos=Point(10_000, 0, terrain), name="SA-15 Tor"),
            _fake_unit(
                50,
                alive=False,
                pos=Point(10_000, 0, terrain),
                repair_ready_turn=20,
                name="SA-15 Tor",
            ),
        ],
        None,
    )
    rear_armor = _fake_tgo(
        "REAR_ARMOR",
        "armor",
        Point(250_000, 0, terrain),
        [
            _fake_unit(20, alive=True, pos=Point(250_000, 0, terrain), name="T-72B"),
            _fake_unit(
                20,
                alive=False,
                pos=Point(250_000, 0, terrain),
                repair_ready_turn=20,
                name="T-72B",
            ),
        ],
        None,
    )
    game, _messages, _cleared = _make_stub_game(
        turn=20, red_tgos=[rear_armor, front_aa]
    )
    game_any = cast(Any, game)
    game_any.settings.opfor_max_tgo_unit_repairs_per_turn = 1
    game_any.theater.conflicts = lambda: [
        SimpleNamespace(position=Point(0, 0, terrain))
    ]
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, False)

    with patch("game.procurement.random.random", return_value=0.5):
        ai.spend_tgo_budget(500)
    assert all(u.alive for u in front_aa.units)
    assert len(rear_armor.dead_units) == 1


def test_opfor_weighted_selection_favors_frontline_without_locking_out_rear() -> None:
    terrain = Caucasus()
    front_aa = _fake_tgo(
        "FRONT_AA",
        "aa",
        Point(10_000, 0, terrain),
        [_fake_unit(50, alive=False, pos=Point(10_000, 0, terrain))],
        None,
    )
    rear_aa = _fake_tgo(
        "REAR_AA",
        "aa",
        Point(250_000, 0, terrain),
        [_fake_unit(50, alive=False, pos=Point(250_000, 0, terrain))],
        None,
    )
    game, _messages, _cleared = _make_stub_game(turn=20, red_tgos=[rear_aa, front_aa])
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, False)

    rng = random.Random(12345)
    weights = {
        front_aa: ai._tgo_selection_weight(front_aa, 10_000.0, 20),
        rear_aa: ai._tgo_selection_weight(rear_aa, 250_000.0, 20),
    }
    front_first = 0
    draws = 500
    with patch("game.procurement.random.random", side_effect=rng.random):
        for _ in range(draws):
            ordered = _weighted_order([rear_aa, front_aa], lambda t: weights[t])
            if ordered[0] is front_aa:
                front_first += 1

    share = front_first / draws
    assert 0.75 < share < 0.97


def test_opfor_overdue_turns_increase_tgo_weight() -> None:
    terrain = Caucasus()
    pos = Point(50_000, 0, terrain)
    fresh_aa = _fake_tgo(
        "FRESH_AA",
        "aa",
        pos,
        [
            _fake_unit(50, alive=True, pos=pos, name="SA-15 Tor"),
            _fake_unit(
                50, alive=False, pos=pos, repair_ready_turn=20, name="SA-15 Tor"
            ),
        ],
        None,
    )
    overdue_aa = _fake_tgo(
        "OVERDUE_AA",
        "aa",
        pos,
        [
            _fake_unit(50, alive=True, pos=pos, name="SA-15 Tor"),
            _fake_unit(
                50, alive=False, pos=pos, repair_ready_turn=14, name="SA-15 Tor"
            ),
        ],
        None,
    )
    game, _messages, _cleared = _make_stub_game(
        turn=20, red_tgos=[fresh_aa, overdue_aa]
    )
    game_any = cast(Any, game)
    game_any.settings.opfor_max_tgo_unit_repairs_per_turn = 1
    game_any.theater.conflicts = lambda: [
        SimpleNamespace(position=Point(0, 0, terrain))
    ]
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))
    ai = ProcurementAi(game, Player.RED, faction, False, True, False)

    with patch("game.procurement.random.random", return_value=0.5):
        ai.spend_tgo_budget(500)
    assert all(u.alive for u in overdue_aa.units)
    assert len(fresh_aa.dead_units) == 1


def test_opfor_air_wing_and_runways_and_reserves_prioritize_active_frontline_blue_unchanged() -> (
    None
):
    @dataclass(frozen=True)
    class _StubGroundUnit:
        price: int
        unit_class: UnitClass

    terrain = Caucasus()
    front_pos = Point(0, 0, terrain)
    isolated_blue_pos = Point(300_000, 0, terrain)

    # 1. Runway repairs: OPFOR picks closer to active frontline; Blue keeps owned_points order.
    def _make_runway_cp(name: str, x: float) -> Any:
        state = {"repaired": False}

        def _begin_repair() -> None:
            state["repaired"] = True

        return SimpleNamespace(
            name=name,
            position=Point(x, 0, terrain),
            runway_can_be_repaired=True,
            begin_runway_repair=_begin_repair,
            state=state,
            ground_objects=[],
        )

    rear_rwy_red = _make_runway_cp("REAR_RWY", 280_000)
    front_rwy_red = _make_runway_cp("FRONT_RWY", 50_000)
    rear_rwy_blue = _make_runway_cp("BLUE_REAR_RWY", 280_000)
    front_rwy_blue = _make_runway_cp("BLUE_FRONT_RWY", 50_000)

    game, _msgs, _cleared = _make_stub_game(turn=10, red_tgos=[])
    game_any = cast(Any, game)
    game_any.theater.conflicts = lambda: [SimpleNamespace(position=front_pos)]
    game_any.theater.enemy_points = lambda: [rear_rwy_red, front_rwy_red]
    game_any.theater.player_points = lambda: [rear_rwy_blue, front_rwy_blue]
    faction = cast(Any, SimpleNamespace(frontline_units=[], artillery_units=[]))

    ai_red_rwy = ProcurementAi(game, Player.RED, faction, True, False, False)
    assert ai_red_rwy.repair_runways(RUNWAY_REPAIR_COST) == 0
    assert front_rwy_red.state["repaired"]
    assert not rear_rwy_red.state["repaired"]

    ai_blue_rwy = ProcurementAi(game, Player.BLUE, faction, True, False, False)
    assert ai_blue_rwy.repair_runways(RUNWAY_REPAIR_COST) == 0
    assert rear_rwy_blue.state["repaired"]
    assert not front_rwy_blue.state["repaired"]

    # 2. Air wing refills: OPFOR refills squadron closer to active frontline ahead of one near isolated Blue CP.
    class _StubSq:
        def __init__(self, x: float) -> None:
            self.aircraft = SimpleNamespace(
                price=50, helicopter=False, lha_capable=False
            )
            self.location = SimpleNamespace(
                position=Point(x, 0, terrain), unclaimed_parking=lambda _p: 5
            )
            self.owned_aircraft = 0
            self.max_size = 2
            self.pending_deliveries = 0
            self.pilot_limits_enabled = False
            self.expected_pilots_next_turn = 10

        @property
        def expected_size_next_turn(self) -> int:
            return self.owned_aircraft + self.pending_deliveries

        @staticmethod
        def has_aircraft_capacity_for(_n: int) -> bool:
            return True

    sq_rear = _StubSq(280_000)
    sq_front = _StubSq(50_000)
    game_any.theater.player_points = lambda: [
        SimpleNamespace(position=isolated_blue_pos, ground_objects=[])
    ]
    game_any.air_wing_for = lambda _p: SimpleNamespace(
        squadrons=[sq_rear, sq_front],
        iter_squadrons=lambda: iter([sq_rear, sq_front]),
    )
    ai_red_air = ProcurementAi(game, Player.RED, faction, False, False, True)
    with patch("game.procurement.ParkingType.from_squadron", return_value=None):
        assert ai_red_air.replenish_air_wing(50) == 0
    assert sq_front.pending_deliveries == 1
    assert sq_rear.pending_deliveries == 0

    # 3. Reserve ground CPs: OPFOR prefers closer reserve initially, then balances rear reserve too.
    unit_type = _StubGroundUnit(price=10, unit_class=UnitClass.TANK)

    def _make_reserve_cp(name: str, x: float) -> Any:
        orders: list[dict[Any, int]] = []
        return SimpleNamespace(
            name=name,
            position=Point(x, 0, terrain),
            ground_objects=[],
            has_active_frontline=False,
            has_ground_unit_source=lambda _g: False,
            frontline_unit_count_limit=10,
            is_global=False,
            can_recruit_ground_units=lambda _g: True,
            allocated_ground_units=lambda _t: SimpleNamespace(
                total=0, total_value=0, all={}
            ),
            ground_unit_orders=SimpleNamespace(order=lambda d: orders.append(d)),
            orders=orders,
        )

    red_res_rear = _make_reserve_cp("RED_RES_REAR", 300_000)
    red_res_front = _make_reserve_cp("RED_RES_FRONT", 50_000)
    blue_res_rear = _make_reserve_cp("BLUE_RES_REAR", 300_000)
    blue_res_front = _make_reserve_cp("BLUE_RES_FRONT", 50_000)

    game_any.settings.frontline_reserves_factor = 100
    game_any.settings.frontline_reserves_factor_red = 100
    game_any.settings.reserves_procurement_target_red = 10
    game_any.settings.reserves_procurement_target = 10
    game_any.theater.enemy_points = lambda: [red_res_rear, red_res_front]
    game_any.theater.player_points = lambda: [blue_res_rear, blue_res_front]
    game_any.coalition_for(Player.RED).transfers = SimpleNamespace()
    game_any.coalition_for = lambda _p: SimpleNamespace(
        procurement_requests=set(), transfers=SimpleNamespace()
    )
    ground_faction = cast(
        Any,
        SimpleNamespace(
            frontline_units=[unit_type],
            artillery_units=[],
            all_aircrafts=[],
            has_access_to_unit_class=lambda _c: False,
        ),
    )

    ai_red_res = ProcurementAi(game, Player.RED, ground_faction, False, True, False)
    assert ai_red_res.reinforce_front_line(10) == 0
    assert len(red_res_front.orders) == 1
    assert len(red_res_rear.orders) == 0

    # With budget for 6 units, closer reserve builds a lead and rear reserve still gets units.
    red_res_front.orders.clear()
    red_res_rear.orders.clear()
    assert ai_red_res.reinforce_front_line(60) == 0
    assert len(red_res_front.orders) > len(red_res_rear.orders) > 0

    # Blue keeps strict lowest-total ordering (first listed tie wins).
    ai_blue_res = ProcurementAi(game, Player.BLUE, ground_faction, False, True, False)
    assert ai_blue_res.reinforce_front_line(10) == 0
    assert len(blue_res_rear.orders) == 1
    assert len(blue_res_front.orders) == 0
