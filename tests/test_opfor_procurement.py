from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import patch

from dcs.mapping import Point
from dcs.terrain import Caucasus

from game.game import Game
from game.procurement import ProcurementAi
from game.theater import Player
from game.theater.theatergroundobject import SamGroundObject, TheaterGroundObject


def _fake_unit(
    price: int, alive: bool, pos: Point, *, repairable: bool = True
) -> SimpleNamespace:
    return SimpleNamespace(
        alive=alive,
        repairable=repairable,
        position=pos,
        unit_type=SimpleNamespace(price=price) if price > 0 else None,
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
) -> Any:
    tgo = SimpleNamespace(
        name=name,
        category=category,
        position=pos,
        control_point=cp,
        destroyed_on_turn=destroyed_on_turn,
        rebuild_ready_turn=rebuild_ready_turn,
    )

    def _is_dead() -> bool:
        return sum(1 for u in units if u.alive) == 0

    def _dead_units() -> list[SimpleNamespace]:
        return [u for u in units if not u.alive]

    def _update_timer(turn: int) -> None:
        if _is_dead() and len(units) > 0:
            if tgo.destroyed_on_turn is None:
                import random

                tgo.destroyed_on_turn = turn
                tgo.rebuild_ready_turn = turn + random.randint(4, 6)
        else:
            tgo.destroyed_on_turn = None
            tgo.rebuild_ready_turn = None

    tgo.units = units
    tgo.unit_count = len(units)
    tgo.groups = [SimpleNamespace(units=units)]
    tgo.invalidate_threat_poly = lambda: None
    tgo.update_destruction_timer = _update_timer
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

    return _Proxy()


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
        air_wing_for=lambda _p: air_wing,
        coalition_for=lambda _p: coalition,
        threat_zone_for=lambda _p: SimpleNamespace(threatened=lambda _pt: False),
        message=lambda msg: messages.append(msg),
        clear_destroyed_units_near=_clear_near,
    )
    return cast(Game, game), messages, cleared


def test_tgo_destruction_timer_random_4_to_6_and_legacy_setstate() -> None:
    obj = object.__new__(SamGroundObject)
    TheaterGroundObject.__setstate__(obj, {"groups": []})
    assert obj.destroyed_on_turn is None
    assert obj.rebuild_ready_turn is None

    terrain = Caucasus()
    dummy_cp = SimpleNamespace(name="CP")
    u = _fake_unit(50, alive=False, pos=Point(0, 0, terrain))
    tgo = _fake_tgo("HARAMBE", "aa", Point(0, 0, terrain), [u], dummy_cp)

    with patch("random.randint", return_value=5):
        tgo.update_destruction_timer(20)
    assert tgo.destroyed_on_turn == 20
    assert tgo.rebuild_ready_turn == 25

    # Subsequent turns do not push out the timer.
    with patch("random.randint", return_value=6):
        tgo.update_destruction_timer(21)
    assert tgo.rebuild_ready_turn == 25

    # Reviving clears the timer.
    u.alive = True
    tgo.update_destruction_timer(26)
    assert tgo.destroyed_on_turn is None
    assert tgo.rebuild_ready_turn is None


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
            _fake_unit(20, alive=False, pos=pos_dam_armor),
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

    # Budget = 95:
    #   20 -> repair damaged armor unit
    #   30 -> buy 1 replacement aircraft
    #   40 -> rebuild destroyed SHOEBILL armor (leaves 5, not enough for HARAMBE=50)
    with patch("game.procurement.ParkingType.from_squadron", return_value=None):
        leftover = ai.spend_budget(95)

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

    leftover = ai.spend_budget(500)
    assert leftover == 500
    assert dead_aa.is_dead

    game.turn = 23
    leftover = ai.spend_budget(500)
    assert leftover == 450
    assert not dead_aa.is_dead
    assert dead_aa.destroyed_on_turn is None
    assert dead_aa.rebuild_ready_turn is None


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

    leftover = ai.spend_budget(500)
    assert leftover == 500
    assert dead_aa.is_dead
