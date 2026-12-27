from __future__ import annotations

import copy
import pickle
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QWidget
from dcs import Point
from dcs.terrain import Caucasus

from game import persistency
from game.ato.airtaaskingorder import AirTaskingOrder
from game.ato.flight import Flight
from game.ato.flightplans.custom import Builder as CustomBuilder
from game.ato.flightplans.planningerror import PlanningError
from game.ato.flightplans.rtb import Builder as RtbBuilder
from game.ato.flightstate.incombat import InCombat
from game.ato.flightstate.killed import Killed
from game.ato.flightstate.navigating import Navigating
from game.ato.flightstate.waitingforstart import WaitingForStart
from game.ato.flighttype import FlightType
from game.ato.flightwaypoint import FlightWaypoint
from game.ato.flightwaypointtype import FlightWaypointType
from game.ato.package import Package
from game.commander.missionproposals import ProposedFlight, ProposedMission
from game.commander.missionscheduler import MissionScheduler
from game.commander.packagefulfiller import PackageFulfiller
from game.commander.theaterstate import PersistentContext, TheaterState
from game.game import Game, PackageRebuildResult
from game.orderedset import OrderedSet
from game.profiling import MultiEventTracer
from game.server import EventStream
from game.settings.settings import AutoAtoBehavior
from game.sim.gameupdateevents import GameUpdateEvents
from game.sim.missionsimulation import MissionSimulation
from game.theater import OffMapSpawn, Player
from game.theater.controlpoint import PresetLocation
from game.theater.theatergroundobject import (
    BuildingGroundObject,
    MotorpoolGroundObject,
    SamGroundObject,
    ShipGroundObject,
    VehicleGroupGroundObject,
)
from game.utils import Heading, meters
from qt_ui.models import GameModel, SquadronModel
from qt_ui.widgets.ato import QAirTaskingOrderPanel
from qt_ui.windows.AirWingDialog import AirWingDialog
from qt_ui.windows.GameUpdateSignal import GameUpdateSignal
from qt_ui.windows.SquadronDialog import SquadronDialog
from qt_ui.windows.basemenu.airfield.QAircraftRecruitmentMenu import (
    QAircraftRecruitmentMenu,
)
from qt_ui.windows.groundobject import QGroundObjectMenu as menu_mod

SAVE_PATH = Path(
    r"C:\Users\ericw\Saved Games\DCS\Retribution\Saves\scenic_route_combined.retribution"
)
SAVED_GAMES_DIR = r"C:\Users\ericw\Saved Games\DCS"
DCS_INSTALL_DIR = r"D:\DCS World\DCS World"


def _load_real_save() -> Game:
    if not SAVE_PATH.exists():
        pytest.skip(f"Real save not found: {SAVE_PATH}")
    persistency.setup(SAVED_GAMES_DIR, True, 16880)
    game = persistency.load_game(str(SAVE_PATH))
    assert game is not None
    return game


def _make_stub_sam_env(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    monkeypatch.setitem(menu_mod.EVENT_ICONS, "capture", QIcon())
    monkeypatch.setitem(menu_mod.ICONS, "heading", QPixmap(1, 1))
    monkeypatch.setitem(menu_mod.ICONS, "blue-sam", QPixmap(1, 1))

    class _StubBudgetBox(QWidget):
        def __init__(self, _game: Any) -> None:
            super().__init__()

        def setGame(self, _game: Any) -> None:
            pass

    monkeypatch.setattr(menu_mod, "QBudgetBox", _StubBudgetBox)

    update_game_calls: list[Any] = []
    update_budget_calls: list[Any] = []
    dirty_signal_calls: list[bool] = []
    init_turn_calls: list[Any] = []
    threat_calls: list[Any] = []
    cleared_positions: list[Any] = []

    signal_stub = SimpleNamespace(
        updateGame=lambda g: update_game_calls.append(g),
        updateBudget=lambda g: update_budget_calls.append(g),
        notifyPackagesRebuildDirtyChanged=lambda: dirty_signal_calls.append(True),
    )
    monkeypatch.setattr(menu_mod.GameUpdateSignal, "get_instance", lambda: signal_stub)

    terrain = Caucasus()
    blue_coalition = SimpleNamespace(player=Player.BLUE, budget=200)
    red_coalition = SimpleNamespace(player=Player.RED, budget=200)

    cp = OffMapSpawn(
        name="Home",
        position=Point(0, 0, terrain),
        theater=cast(Any, None),
        starts_blue=Player.BLUE,
    )
    cp._coalition = cast(Any, blue_coalition)
    loc = PresetLocation(name="SAM", position=Point(0, 0, terrain), heading=Heading(0))
    sam_tgo = SamGroundObject(name="SAM-1", location=loc, control_point=cp, task=None)

    blue_pkg = SimpleNamespace(target=SimpleNamespace(name="Enemy Base"), flights=[])
    red_pkg = SimpleNamespace(target=sam_tgo, flights=[])
    blue_ato = SimpleNamespace(packages=[blue_pkg])
    red_ato = SimpleNamespace(packages=[red_pkg])

    units = [
        SimpleNamespace(
            alive=False,
            repairable=True,
            is_static=False,
            display_name=f"SA-10 LN {i}",
            unit_name=f"SA-10 LN {i}",
            position=Point(i * 10, 0, terrain),
            unit_type=SimpleNamespace(price=20),
        )
        for i in range(11)
    ]
    sam_tgo.groups = [cast(Any, SimpleNamespace(units=units))]

    def _clear_near(pos: Any, radius_m: float = 15.0) -> int:
        cleared_positions.append((pos, radius_m))
        return 0

    game_stub = SimpleNamespace(
        blue=blue_coalition,
        red=red_coalition,
        settings=SimpleNamespace(enable_enemy_buy_sell=False),
        theater=SimpleNamespace(
            iads_network=SimpleNamespace(update_tgo=lambda _tgo, _ev: None),
            heading_to_conflict_from=lambda _pos: Heading(90),
        ),
        ato_for=lambda player: blue_ato if player.is_blue else red_ato,
        initialize_turn=lambda *a, **kw: init_turn_calls.append((a, kw)),
        compute_threat_zones=lambda ev: threat_calls.append(ev),
        clear_destroyed_units_near=_clear_near,
    )

    dirty_players: set[Player] = set()

    def _set_dirty(dirty: bool, player: Player | None = None) -> None:
        targets = {Player.BLUE, Player.RED} if player is None else {player}
        if dirty:
            dirty_players.update(targets)
        else:
            dirty_players.difference_update(targets)

    gm = SimpleNamespace(
        game=game_stub,
        is_ownfor=True,
        set_packages_rebuild_dirty=_set_dirty,
        is_packages_rebuild_dirty=lambda p: p in dirty_players,
    )
    return {
        "app": app,
        "sam_tgo": sam_tgo,
        "cp": cp,
        "units": units,
        "blue_coalition": blue_coalition,
        "blue_ato": blue_ato,
        "red_ato": red_ato,
        "blue_pkg": blue_pkg,
        "red_pkg": red_pkg,
        "game_stub": game_stub,
        "gm": gm,
        "dirty_players": dirty_players,
        "update_game_calls": update_game_calls,
        "update_budget_calls": update_budget_calls,
        "init_turn_calls": init_turn_calls,
        "threat_calls": threat_calls,
        "cleared_positions": cleared_positions,
    }


def test_repairing_ten_units_at_targeted_sam_preserves_packages_and_marks_dirty(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    env = _make_stub_sam_env(monkeypatch)
    EventStream.drain()
    sam_tgo = env["sam_tgo"]
    invalidate_calls: list[bool] = []
    orig_invalidate = sam_tgo.invalidate_threat_poly

    def _track_invalidate() -> None:
        invalidate_calls.append(True)
        orig_invalidate()

    monkeypatch.setattr(sam_tgo, "invalidate_threat_poly", _track_invalidate)

    parent = QWidget()
    menu = menu_mod.QGroundObjectMenu(parent, sam_tgo, env["cp"], cast(Any, env["gm"]))

    for unit in env["units"][:10]:
        menu.repair_unit(unit, 20)

    assert all(u.alive for u in env["units"][:10])
    assert env["units"][10].alive is False
    assert env["blue_coalition"].budget == 0
    assert env["init_turn_calls"] == []
    assert env["threat_calls"] == []
    assert env["update_game_calls"] == []
    assert len(env["update_budget_calls"]) == 10
    assert len(invalidate_calls) == 10
    assert env["blue_ato"].packages == [env["blue_pkg"]]
    assert env["red_ato"].packages == [env["red_pkg"]]
    assert env["dirty_players"] == {Player.BLUE, Player.RED}

    # 11th repair is unaffordable and must be a clean no-op.
    menu.repair_unit(env["units"][10], 20)
    assert env["units"][10].alive is False
    assert env["blue_coalition"].budget == 0
    assert len(env["update_budget_calls"]) == 10
    assert len(invalidate_calls) == 10

    menu.close()
    parent.close()
    EventStream.drain()
    assert "AttributeError" not in capsys.readouterr().err


def test_sell_all_and_buy_group_preserve_packages_and_mark_dirty(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    env = _make_stub_sam_env(monkeypatch)
    EventStream.drain()
    for u in env["units"][:2]:
        u.alive = True
    parent = QWidget()
    menu = menu_mod.QGroundObjectMenu(
        parent, env["sam_tgo"], env["cp"], cast(Any, env["gm"])
    )

    menu.sell_all()
    assert env["init_turn_calls"] == []
    assert env["threat_calls"] == []
    assert env["update_game_calls"] == []
    assert env["blue_ato"].packages == [env["blue_pkg"]]
    assert env["red_ato"].packages == [env["red_pkg"]]
    assert env["dirty_players"] == {Player.BLUE, Player.RED}

    env["dirty_players"].clear()

    class _AcceptedBuyDialog:
        def __init__(self, *_args: Any) -> None:
            pass

        def exec_(self) -> bool:
            return True

    monkeypatch.setattr(menu_mod, "QGroundObjectBuyMenu", _AcceptedBuyDialog)
    menu.buy_group()
    assert env["init_turn_calls"] == []
    assert env["threat_calls"] == []
    assert env["blue_ato"].packages == [env["blue_pkg"]]
    assert env["red_ato"].packages == [env["red_pkg"]]
    assert env["dirty_players"] == {Player.BLUE, Player.RED}

    menu.close()
    parent.close()
    EventStream.drain()
    assert "AttributeError" not in capsys.readouterr().err


class _HashableObj:
    def __init__(self, **kwargs: Any) -> None:
        self.__dict__.update(kwargs)


def _make_fake_flight(
    flight_type: FlightType,
    plan_log: list[str],
    name: str,
    *,
    client_count: int = 0,
    waiting: bool = True,
    cancelable: bool = True,
    in_flight: bool = False,
    killed: bool = False,
    custom: bool = False,
    rtb: bool = False,
    destination: Any = None,
    cargo: Any = None,
    fail_with: Exception | None = None,
    new_startup: datetime | None = None,
) -> Any:
    if custom:
        builder: Any = object.__new__(CustomBuilder)
        builder._flight_plan = f"old-{name}"
    elif rtb:
        builder = object.__new__(RtbBuilder)
        builder._flight_plan = f"old-{name}"
    else:
        builder = SimpleNamespace(_flight_plan=f"old-{name}")

    state: Any
    if killed:
        state = object.__new__(Killed)
    elif in_flight:
        state = object.__new__(Navigating)
    elif waiting:
        state = object.__new__(WaitingForStart)
        state.start_time = datetime(2026, 1, 1, 10, 0, 0)
    else:
        state = SimpleNamespace(
            is_waiting_for_start=False,
            cancelable=cancelable,
            alive=True,
            reinitialize=lambda _now: None,
        )

    startup_val = new_startup or datetime(2026, 1, 1, 10, 15, 0)
    aborted_log: list[str] = []
    reinit_log: list[datetime] = []
    flight: Any = _HashableObj(
        id=uuid4(),
        flight_type=flight_type,
        client_count=client_count,
        squadron=SimpleNamespace(destination=destination),
        cargo=cargo,
        _flight_plan_builder=builder,
        state=state,
        flight_plan=SimpleNamespace(startup_time=lambda: startup_val),
        alive=not killed,
        aborted_log=aborted_log,
        reinit_log=reinit_log,
    )
    if waiting:
        state.flight = flight

    def _recreate(dump_debug_info: bool = False) -> None:
        assert dump_debug_info is False
        plan_log.append(name)
        if fail_with is not None:
            raise fail_with
        flight._flight_plan_builder._flight_plan = f"new-{name}"

    def _abort() -> None:
        aborted_log.append(name)
        rtb_builder: Any = object.__new__(RtbBuilder)
        rtb_builder._flight_plan = f"rtb-{name}"
        flight._flight_plan_builder = rtb_builder

    flight.recreate_flight_plan = _recreate
    flight.abort = _abort
    if not waiting and not in_flight and not killed:
        flight.state.reinitialize = lambda now: reinit_log.append(now)
    return flight


def _make_fake_package(
    flights: list[Any],
    *,
    primary: Any | None = None,
    auto_asap: bool = False,
    tot: datetime | None = None,
    name: str = "Target",
    friendly: bool = False,
) -> Any:
    pkg: Any = _HashableObj(
        flights=flights,
        primary_flight=primary,
        primary_task=primary.flight_type if primary is not None else None,
        waypoints="old-waypoints",
        time_over_target=tot or datetime(2026, 1, 1, 11, 0, 0),
        auto_asap=auto_asap,
        package_description="Strike",
        target=SimpleNamespace(name=name, is_friendly=lambda _player: friendly),
        has_players=any(f.client_count > 0 for f in flights),
    )

    def _remove_flight(fl: Any) -> None:
        pkg.flights.remove(fl)

    pkg.remove_flight = _remove_flight
    pkg.set_tot_asap = lambda now: setattr(
        pkg, "time_over_target", now + timedelta(minutes=45)
    )
    return pkg


def test_game_ato_rebuild_dirty_setstate_and_pickle_roundtrip() -> None:
    g = Game.__new__(Game)
    state: dict[str, Any] = {"theater": SimpleNamespace(conflicts=lambda: [])}
    g.on_load = lambda game_still_initializing=False: None  # type: ignore[method-assign]
    g.__setstate__(state)
    assert g.ato_rebuild_dirty == set()
    assert g.is_ato_rebuild_dirty(Player.BLUE) is False
    assert g.is_ato_rebuild_dirty(Player.RED) is False
    assert g.is_ato_rebuild_dirty(Player.NEUTRAL) is False

    # Neutral ignored
    assert g.set_ato_rebuild_dirty(True, Player.NEUTRAL) is False
    assert g.ato_rebuild_dirty == set()

    assert g.set_ato_rebuild_dirty(True) is True
    assert g.is_ato_rebuild_dirty(Player.BLUE) is True
    assert g.is_ato_rebuild_dirty(Player.RED) is True
    assert g.set_ato_rebuild_dirty(True) is False
    assert g.set_ato_rebuild_dirty(False, Player.BLUE) is True
    assert g.is_ato_rebuild_dirty(Player.BLUE) is False
    assert g.is_ato_rebuild_dirty(Player.RED) is True

    # Pickle round-trip preserves dirty state
    roundtripped = pickle.loads(pickle.dumps(g.ato_rebuild_dirty))
    assert roundtripped == {Player.RED}


def test_rebuild_packages_unit_preservation_abort_rollback_and_isolation() -> None:
    plan_log: list[str] = []
    sim_now = datetime(2026, 1, 1, 10, 0, 0)
    fixed_tot = datetime(2026, 1, 1, 12, 30, 0)

    # Preserved player package: standard waiting flights + custom + rtb + active
    strike = _make_fake_flight(FlightType.STRIKE, plan_log, "p-strike", client_count=1)
    sead = _make_fake_flight(FlightType.SEAD, plan_log, "p-sead")
    tarcap = _make_fake_flight(FlightType.TARCAP, plan_log, "p-tarcap")
    refuel = _make_fake_flight(FlightType.REFUELING, plan_log, "p-refuel")
    escort = _make_fake_flight(FlightType.ESCORT, plan_log, "p-escort")
    custom = _make_fake_flight(
        FlightType.STRIKE, plan_log, "p-custom", client_count=1, custom=True
    )
    rtb = _make_fake_flight(FlightType.STRIKE, plan_log, "p-rtb", rtb=True)
    player_pkg = _make_fake_package(
        [escort, tarcap, custom, rtb, refuel, sead, strike],
        primary=strike,
        auto_asap=True,
        tot=fixed_tot,
        name="Alpha",
    )

    # Preserved failing package -> rolls back atomically
    ok_f = _make_fake_flight(
        FlightType.STRIKE, plan_log, "fail-primary", client_count=1
    )
    bad_f = _make_fake_flight(
        FlightType.ESCORT,
        plan_log,
        "fail-escort",
        fail_with=PlanningError("blocked"),
    )
    fail_pkg = _make_fake_package(
        [ok_f, bad_f], primary=ok_f, auto_asap=False, tot=fixed_tot, name="Bravo"
    )

    # Preserved flipped-friendly target package
    flipped_f = _make_fake_flight(
        FlightType.STRIKE, plan_log, "flipped", client_count=1
    )
    flipped_pkg = _make_fake_package(
        [flipped_f], primary=flipped_f, tot=fixed_tot, name="Captured", friendly=True
    )

    # Preserved FERRY & cargo TRANSPORT packages
    ferry_f = _make_fake_flight(
        FlightType.FERRY, plan_log, "ferry", destination=SimpleNamespace(name="Dest")
    )
    ferry_pkg = _make_fake_package([ferry_f], primary=ferry_f, name="Dest")
    cargo_f = _make_fake_flight(
        FlightType.TRANSPORT, plan_log, "cargo", cargo=SimpleNamespace(id="order1")
    )
    cargo_pkg = _make_fake_package([cargo_f], primary=cargo_f, name="Dropoff")

    # Pure-AI cancelable package -> removed completely + deleted_flights emitted
    ai_cancel_f = _make_fake_flight(FlightType.BAI, plan_log, "ai-cancel")
    ai_cancel_pkg = _make_fake_package([ai_cancel_f], primary=ai_cancel_f, name="BAI")

    # Pure-AI mixed cancelable + in-flight + in-combat + abort-fail + killed
    ai_wait_f = _make_fake_flight(FlightType.DEAD, plan_log, "ai-wait")
    ai_air_f = _make_fake_flight(
        FlightType.DEAD, plan_log, "ai-air", waiting=False, in_flight=True
    )
    ai_combat_f = _make_fake_flight(
        FlightType.DEAD, plan_log, "ai-combat", waiting=False, in_flight=True
    )
    ai_combat_f.state = object.__new__(InCombat)
    ai_abort_fail_f = _make_fake_flight(
        FlightType.DEAD, plan_log, "ai-abort-fail", waiting=False, in_flight=True
    )

    def _fail_abort() -> None:
        raise PlanningError("no rtb navmesh path")

    ai_abort_fail_f.abort = _fail_abort
    ai_killed_f = _make_fake_flight(
        FlightType.DEAD, plan_log, "ai-killed", waiting=False, killed=True
    )
    ai_mixed_pkg = _make_fake_package(
        [ai_wait_f, ai_air_f, ai_combat_f, ai_abort_fail_f, ai_killed_f],
        primary=ai_wait_f,
        name="MixedAI",
    )

    # Pure-AI package with a CustomBuilder route MUST be preserved intact.
    ai_custom_f = _make_fake_flight(
        FlightType.STRIKE, plan_log, "ai-custom", client_count=0, custom=True
    )
    ai_custom_pkg = _make_fake_package(
        [ai_custom_f], primary=ai_custom_f, name="ManualAI"
    )

    # Escorted friendly-target AEWC package MUST be rerouted, NOT falsely skipped.
    aewc_f = _make_fake_flight(FlightType.AEWC, plan_log, "p-aewc", client_count=1)
    aewc_escort_f = _make_fake_flight(FlightType.ESCORT, plan_log, "p-aewc-esc")
    aewc_pkg = _make_fake_package(
        [aewc_f, aewc_escort_f],
        primary=aewc_f,
        tot=fixed_tot,
        name="FriendlyHub",
        friendly=True,
    )

    # Red package MUST remain completely untouched
    red_f = _make_fake_flight(FlightType.SEAD, plan_log, "red-sead")
    red_pkg = _make_fake_package([red_f], primary=red_f, name="RedTarget")

    blue_ato = AirTaskingOrder()
    blue_ato.packages = cast(
        Any,
        [
            player_pkg,
            fail_pkg,
            flipped_pkg,
            ferry_pkg,
            cargo_pkg,
            ai_custom_pkg,
            aewc_pkg,
            ai_cancel_pkg,
            ai_mixed_pkg,
        ],
    )
    red_ato = AirTaskingOrder()
    red_ato.packages = cast(Any, [red_pkg])

    new_ai_flight = _make_fake_flight(
        FlightType.BARCAP, plan_log, "new-barcap", waiting=False
    )
    new_ai_pkg = _make_fake_package([new_ai_flight], primary=new_ai_flight, name="CAP")

    plan_calls: list[dict[str, Any]] = []
    blue_coalition = SimpleNamespace(
        player=Player.BLUE,
        ato=blue_ato,
        procurement_requests=OrderedSet(["req-keep"]),
        _enemy_cp_buffer_cache={"stale": 1},
    )

    def _plan_missions(now: datetime, **kwargs: Any) -> None:
        plan_calls.append({"now": now, **kwargs})
        # Mutate procurement_requests during planning to verify restoration.
        blue_coalition.procurement_requests.add("req-temp")
        blue_ato.add_package(cast(Any, new_ai_pkg))

    blue_coalition.plan_missions = _plan_missions
    red_coalition = SimpleNamespace(
        player=Player.RED,
        ato=red_ato,
        procurement_requests=OrderedSet(),
        _enemy_cp_buffer_cache={"stale": 2},
    )

    tgo_invalidated: list[bool] = []
    iads_refreshed: list[bool] = []
    threat_calls = 0
    unculled_calls = 0

    conn_id = uuid4()
    game = Game.__new__(Game)
    game.ato_rebuild_dirty = {Player.BLUE, Player.RED}
    cast(Any, game).blue = blue_coalition
    cast(Any, game).red = red_coalition
    cast(Any, game).conditions = SimpleNamespace(start_time=sim_now)

    def _refresh_iads(_gos: Any, ev: GameUpdateEvents) -> None:
        ev.deleted_iads_connections.add(conn_id)
        iads_refreshed.append(True)

    cast(Any, game).theater = SimpleNamespace(
        ground_objects=[
            SimpleNamespace(invalidate_threat_poly=lambda: tgo_invalidated.append(True))
        ],
        iads_network=SimpleNamespace(refresh=_refresh_iads),
        control_points_for=lambda p: [SimpleNamespace(name="Airbase", captured=p)],
    )
    cast(Any, game).compute_threat_zones = lambda _ev: _inc_threat()
    cast(Any, game).compute_unculled_zones = lambda _ev: _inc_unculled()

    def _inc_threat() -> None:
        nonlocal threat_calls
        threat_calls += 1

    def _inc_unculled() -> None:
        nonlocal unculled_calls
        unculled_calls += 1

    events = GameUpdateEvents()
    res = game.rebuild_packages(
        events, player=Player.BLUE, now=sim_now, sim_started=True
    )

    assert isinstance(res, PackageRebuildResult)
    assert res.player is Player.BLUE
    assert res.cancelled_packages == 1
    assert res.aborted_flights == 1
    assert res.preserved_packages == 8
    assert res.replanned_preserved_packages == 4  # player, ferry, cargo, aewc
    assert res.planned_packages == 1
    assert len(res.failed_preserved_packages) == 2
    assert ai_custom_pkg in blue_ato.packages
    assert ai_custom_f._flight_plan_builder._flight_plan == "old-ai-custom"
    assert aewc_f._flight_plan_builder._flight_plan == "new-p-aewc"
    assert aewc_escort_f._flight_plan_builder._flight_plan == "new-p-aewc-esc"
    assert ai_combat_f.aborted_log == []
    assert ai_combat_f in ai_mixed_pkg.flights
    assert ai_abort_fail_f in ai_mixed_pkg.flights
    assert tgo_invalidated == [True]
    assert iads_refreshed == [True]
    assert conn_id in events.deleted_iads_connections
    assert threat_calls == 1
    assert unculled_calls == 1
    assert blue_coalition._enemy_cp_buffer_cache == {}
    assert red_coalition._enemy_cp_buffer_cache == {}

    # Priority order on player_pkg; TOT strictly preserved even with auto_asap=True!
    assert plan_log[:5] == ["p-strike", "p-sead", "p-tarcap", "p-refuel", "p-escort"]
    assert player_pkg.time_over_target == fixed_tot
    assert custom._flight_plan_builder._flight_plan == "old-p-custom"
    assert rtb._flight_plan_builder._flight_plan == "old-p-rtb"

    # Failed package rolled back atomically
    assert ok_f._flight_plan_builder._flight_plan == "old-fail-primary"
    assert bad_f._flight_plan_builder._flight_plan == "old-fail-escort"
    assert fail_pkg.waypoints == "old-waypoints"
    assert fail_pkg.time_over_target == fixed_tot

    # Pure-AI cancelable deleted; mixed AI wait deleted & in-flight aborted & killed kept
    assert ai_cancel_pkg not in blue_ato.packages
    assert ai_cancel_f.id in events.deleted_flights
    assert ai_wait_f.id in events.deleted_flights
    assert ai_air_f.aborted_log == ["ai-air"]
    assert ai_air_f in events.updated_flights
    assert ai_killed_f in ai_mixed_pkg.flights
    assert ai_killed_f.aborted_log == []

    # Preserved flags passed to planner, procurement_requests restored, sim_started reinit called
    assert len(plan_calls) == 1
    assert plan_calls[0]["preserve_front_line_stances"] is True
    assert plan_calls[0]["ignore_auto_ato_disabled"] is True
    assert list(blue_coalition.procurement_requests) == ["req-keep"]
    assert new_ai_flight.reinit_log == [sim_now]
    assert new_ai_flight in events.new_flights

    # Dirty flags: ONLY Blue cleared; Red still dirty and Red ATO untouched
    assert game.is_ato_rebuild_dirty(Player.BLUE) is False
    assert game.is_ato_rebuild_dirty(Player.RED) is True
    assert red_ato.packages == [red_pkg]
    assert red_f._flight_plan_builder._flight_plan == "old-red-sead"


def test_account_for_existing_packages_and_scheduler_edge_cases() -> None:
    cp_home = _HashableObj(is_fleet=True, name="CVN")
    cp_shore = _HashableObj(is_fleet=False, name="ShoreAB")
    cp_enemy = _HashableObj(is_fleet=False, name="EnemyAB")
    sam_tgo = object.__new__(SamGroundObject)
    ship_tgo = object.__new__(ShipGroundObject)
    bldg_tgo = object.__new__(BuildingGroundObject)
    mp_tgo = object.__new__(MotorpoolGroundObject)
    vg_tgo = object.__new__(VehicleGroupGroundObject)
    vg_tgo.control_point = cast(Any, cp_enemy)

    def _mk_fl(
        ft: FlightType,
        count: int = 2,
        *,
        alive: bool = True,
        arrival: Any = cp_home,
    ) -> Any:
        return SimpleNamespace(
            alive=alive,
            state=SimpleNamespace(),
            departure=cp_home,
            arrival=arrival,
            is_helo=False,
            flight_type=ft,
            count=count,
            _flight_plan_builder=SimpleNamespace(),
        )

    fl_dead = _mk_fl(FlightType.STRIKE, count=4, alive=False)
    fl_dead_sam = _mk_fl(FlightType.DEAD, count=2, alive=False)
    fl_escort = _mk_fl(FlightType.ESCORT, count=2)
    fl_ferry_shore = _mk_fl(FlightType.FERRY, count=2, arrival=cp_shore)

    state = TheaterState(
        context=PersistentContext(
            game_db=cast(Any, None),
            coalition=cast(Any, None),
            theater=cast(Any, None),
            turn=1,
            now=datetime(2026, 1, 1, 10, 0, 0),
            settings=cast(Any, SimpleNamespace(aircraft_per_recovery_tanker=6)),
            tracer=MultiEventTracer(),
            ignore_auto_ato_disabled=True,
        ),
        barcaps_needed=cast(Any, {cp_home: 0}),
        active_front_lines=[],
        front_line_stances={},
        vulnerable_front_lines=[],
        aewc_targets=[cast(Any, cp_home)],
        refueling_targets=[cast(Any, cp_home)],
        recovery_targets=cast(Any, {cp_home: 0}),
        enemy_air_defenses=[sam_tgo],
        threatening_air_defenses=[sam_tgo, ship_tgo],
        detecting_air_defenses=[sam_tgo, ship_tgo],
        enemy_convoys=[],
        enemy_shipping=[],
        enemy_ships=[ship_tgo],
        enemy_battle_positions=cast(
            Any, {cp_enemy: SimpleNamespace(eliminate=lambda t: None)}
        ),
        oca_targets=[cast(Any, cp_enemy)],
        strike_targets=[bldg_tgo],
        motorpool_targets={mp_tgo: 4},
        enemy_barcaps=[],
        threat_zones=None,
        vulnerable_control_points=[],
        control_point_priority_queue=[cast(Any, cp_enemy)],
        priority_cp=cast(Any, cp_enemy),
    )
    cast(Any, state).has_battle_position = lambda t: t is vg_tgo
    eliminated_bp: list[Any] = []
    cast(Any, state).eliminate_battle_position = lambda t: eliminated_bp.append(t)

    # Dead primary DEAD + live ESCORT must NOT eliminate sam_tgo!
    pkgs = [
        SimpleNamespace(
            flights=[fl_dead_sam, fl_escort],
            primary_task=FlightType.DEAD,
            target=sam_tgo,
        ),
        SimpleNamespace(
            flights=[_mk_fl(FlightType.ANTISHIP, 2), _mk_fl(FlightType.ESCORT, 2)],
            primary_task=FlightType.ANTISHIP,
            target=ship_tgo,
        ),
        SimpleNamespace(
            flights=[_mk_fl(FlightType.STRIKE, 2)],
            primary_task=FlightType.STRIKE,
            target=bldg_tgo,
        ),
        SimpleNamespace(
            flights=[_mk_fl(FlightType.BAI, 2)],
            primary_task=FlightType.BAI,
            target=mp_tgo,
        ),
        SimpleNamespace(
            flights=[_mk_fl(FlightType.BAI, 2)],
            primary_task=FlightType.BAI,
            target=vg_tgo,
        ),
        SimpleNamespace(
            flights=[_mk_fl(FlightType.AEWC, 1)],
            primary_task=FlightType.AEWC,
            target=cp_home,
        ),
        SimpleNamespace(
            flights=[_mk_fl(FlightType.REFUELING, 1)],
            primary_task=FlightType.REFUELING,
            target=cp_home,
        ),
        # One-way carrier -> shore ferry must NOT inflate recovery_targets
        SimpleNamespace(
            flights=[fl_ferry_shore],
            primary_task=FlightType.FERRY,
            target=cp_shore,
        ),
        # Dead-only package must be ignored completely
        SimpleNamespace(
            flights=[fl_dead], primary_task=FlightType.STRIKE, target=bldg_tgo
        ),
    ]
    state.account_for_existing_packages(cast(Any, pkgs))

    assert sam_tgo in state.enemy_air_defenses
    assert ship_tgo not in state.enemy_ships
    assert bldg_tgo not in state.strike_targets
    assert mp_tgo not in state.motorpool_targets
    assert eliminated_bp == [vg_tgo]
    assert state.aewc_targets == []
    assert state.refueling_targets == []
    # Recovery demand counts EVERY returning flight (2 + 4 + 2 + 2 + 2 + 1 + 1 = 14)
    # and excludes dead flights and the one-way shore ferry.
    assert state.recovery_targets[cast(Any, cp_home)] == 14
    assert state.barcaps_needed[cast(Any, cp_home)] == 0

    # MissionScheduler: preserved RECOVERY/dead/shore-ferry do not pollute carrier_etas
    now = datetime(2026, 1, 1, 10, 0, 0)
    preserved_tot = datetime(2026, 1, 1, 14, 0, 0)
    fl_tanker = _mk_fl(FlightType.RECOVERY, 1)
    fl_tanker.flight_plan = SimpleNamespace(landing_time=now + timedelta(hours=3))
    preserved_rec: Any = _HashableObj(
        primary_task=FlightType.RECOVERY,
        target=cp_home,
        flights=[fl_tanker],
        auto_asap=False,
        time_over_target=preserved_tot,
    )
    fl_shore = _mk_fl(FlightType.FERRY, 2, arrival=cp_shore)
    fl_shore.flight_plan = SimpleNamespace(landing_time=now + timedelta(hours=2))
    preserved_ferry: Any = _HashableObj(
        primary_task=FlightType.FERRY,
        target=cp_shore,
        flights=[fl_shore],
        auto_asap=False,
        time_over_target=preserved_tot,
    )
    preserved_dead_cap: Any = _HashableObj(
        primary_task=FlightType.BARCAP,
        target=cp_home,
        flights=[_mk_fl(FlightType.BARCAP, 2, alive=False)],
        auto_asap=False,
        time_over_target=preserved_tot,
    )
    recovery_pkg: Any = _HashableObj(
        primary_task=FlightType.RECOVERY,
        target=cp_home,
        flights=[],
        auto_asap=False,
        time_over_target=datetime.min,
    )
    recovery_pkg.set_tot_asap = lambda t: setattr(recovery_pkg, "time_over_target", t)
    ato = AirTaskingOrder()
    ato.packages = cast(
        Any, [preserved_rec, preserved_ferry, preserved_dead_cap, recovery_pkg]
    )
    coalition = SimpleNamespace(
        ato=ato,
        game=SimpleNamespace(
            settings=SimpleNamespace(
                desired_tanker_on_station_time=timedelta(minutes=60)
            )
        ),
    )
    MissionScheduler(cast(Any, coalition), timedelta(minutes=0)).schedule_missions(
        now,
        preserved_packages=cast(
            Any, {preserved_rec, preserved_ferry, preserved_dead_cap}
        ),
    )
    assert preserved_rec.time_over_target == preserved_tot
    assert preserved_dead_cap.time_over_target == preserved_tot
    # No valid returning carrier flights -> unmatched RECOVERY gets ASAP (now)
    assert recovery_pkg.time_over_target == now


def test_package_fulfiller_scrubs_and_releases_on_planning_error() -> None:
    released: list[bool] = []
    fake_flight = SimpleNamespace(
        flight_type=FlightType.STRIKE,
        flight_plan=SimpleNamespace(waypoints=[]),
        recreate_flight_plan=lambda: (_ for _ in ()).throw(PlanningError("no route")),
    )
    fake_builder: Any = SimpleNamespace(
        package=SimpleNamespace(flights=[fake_flight], primary_flight=fake_flight),
        release_planned_aircraft=lambda: released.append(True),
    )
    fake_builder.build = lambda: fake_builder.package

    coalition = SimpleNamespace(
        player=Player.BLUE,
        ato=AirTaskingOrder(),
        air_wing=SimpleNamespace(can_auto_plan=lambda _t: True),
        doctrine=None,
        opponent=SimpleNamespace(threat_zone=None),
        laser_code_registry=None,
    )
    fulfiller = PackageFulfiller(
        cast(Any, coalition),
        cast(Any, None),
        cast(Any, None),
        cast(
            Any,
            SimpleNamespace(
                auto_ato_player_missions_asap=False, default_start_type=None
            ),
        ),
    )

    import game.commander.packagefulfiller as pf_mod

    orig_builder: Any = pf_mod.PackageBuilder
    orig_cache: Any = pf_mod.ObjectiveDistanceCache.get_closest_airfields
    try:
        cast(Any, pf_mod).PackageBuilder = lambda *_a, **_kw: fake_builder
        cast(Any, pf_mod.ObjectiveDistanceCache).get_closest_airfields = staticmethod(
            lambda _loc: None
        )
        fake_builder.plan_flight = lambda _f, _ir: True
        mission = ProposedMission(
            location=cast(Any, SimpleNamespace(name="Target")),
            flights=[ProposedFlight(FlightType.STRIKE, 2)],
            asap=False,
        )
        out = fulfiller.plan_mission(mission, 1, datetime.now(), MultiEventTracer())
        assert out is None
        assert released == [True]
    finally:
        cast(Any, pf_mod).PackageBuilder = orig_builder
        cast(Any, pf_mod.ObjectiveDistanceCache).get_closest_airfields = orig_cache


def test_ato_panel_rebuild_button_per_coalition_events_and_airwing_sync(
    capsys: pytest.CaptureFixture[str],
) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    EventStream.drain()

    if GameUpdateSignal.get_instance() is None:
        GameUpdateSignal()
    signal = GameUpdateSignal.get_instance()

    blue_old_id = uuid4()
    blue_new_id = uuid4()
    red_old_id = uuid4()
    red_new_id = uuid4()

    blue_pkg = _HashableObj(
        package_description="Strike",
        target=SimpleNamespace(name="Blue Target"),
        custom_name="",
        flights=[
            SimpleNamespace(
                id=blue_old_id,
                count=2,
                unit_type=SimpleNamespace(display_name="F-16C"),
                flight_type=FlightType.STRIKE,
                departure=SimpleNamespace(name="Base"),
                arrival=SimpleNamespace(name="Base"),
                roster=SimpleNamespace(members=[], max_size=2, player_count=1),
                client_count=1,
                missing_pilots=0,
                frequency=None,
                tacan=None,
                state=SimpleNamespace(description="Waiting"),
            )
        ],
        has_players=True,
        time_over_target=datetime(2026, 1, 1, 12, 0, 0),
        frequency=None,
    )
    red_pkg = _HashableObj(
        package_description="SEAD",
        target=SimpleNamespace(name="Red Target"),
        custom_name="",
        flights=[],
        has_players=False,
        time_over_target=datetime(2026, 1, 1, 11, 0, 0),
        frequency=None,
    )
    blue_ato = AirTaskingOrder()
    blue_ato.packages = [cast(Any, blue_pkg)]
    red_ato = AirTaskingOrder()
    red_ato.packages = [cast(Any, red_pkg)]

    dirty_set: set[Player] = set()
    rebuild_calls: list[tuple[Player, bool]] = []
    ato_changed_emits: list[bool] = []
    signal.ato_changed.connect(lambda: ato_changed_emits.append(True))

    def _rebuild(
        events: GameUpdateEvents,
        player: Player,
        now: Any = None,
        progress_callback: Any = None,
        *,
        sim_started: bool = False,
    ) -> PackageRebuildResult:
        rebuild_calls.append((player, sim_started))
        if player.is_blue:
            events.deleted_flights.add(blue_old_id)
            events.new_flights.add(cast(Any, _HashableObj(id=blue_new_id)))
        else:
            events.deleted_flights.add(red_old_id)
            events.new_flights.add(cast(Any, _HashableObj(id=red_new_id)))
        dirty_set.discard(player)
        if progress_callback is not None:
            progress_callback("Done", 5, 5)
        return PackageRebuildResult(player, 1, 0, 1, 0, 0, 0, 0, 1, [])

    def _set_dirty(dirty: bool, player: Player | None = None) -> bool:
        targets = {Player.BLUE, Player.RED} if player is None else {player}
        before = set(dirty_set)
        if dirty:
            dirty_set.update(targets)
        else:
            dirty_set.difference_update(targets)
        return dirty_set != before

    game_stub = SimpleNamespace(
        blue=SimpleNamespace(ato=blue_ato),
        red=SimpleNamespace(ato=red_ato),
        settings=SimpleNamespace(enable_enemy_buy_sell=False),
        theater=SimpleNamespace(control_points_for=lambda _p: [], terrain=Caucasus()),
        rebuild_packages=_rebuild,
        is_ato_rebuild_dirty=lambda p: p in dirty_set,
        set_ato_rebuild_dirty=_set_dirty,
        ato_has_clients=lambda: True,
        compute_unculled_zones=lambda _ev: None,
    )
    sim_stub = SimpleNamespace(_has_clients=False)
    # Also verify EventStream.put_nowait runs strictly inside paused_sim()
    pause_state = {"active": False}
    events_while_paused: list[tuple[bool, GameUpdateEvents]] = []
    orig_put_nowait = EventStream.put_nowait

    def _null_cm_tracked() -> Any:
        from contextlib import contextmanager

        @contextmanager
        def _cm() -> Any:
            pause_state["active"] = True
            try:
                yield
            finally:
                pause_state["active"] = False

        return _cm()

    def _spy_put_nowait(ev: GameUpdateEvents) -> None:
        events_while_paused.append((pause_state["active"], ev))
        orig_put_nowait(ev)

    sim_controller = SimpleNamespace(
        sim_update=MagicMock(),
        game_loop=SimpleNamespace(
            sim=sim_stub,
            started=True,
            current_time_in_sim=datetime(2026, 1, 1, 10, 0, 0),
            paused_sim=_null_cm_tracked,
        ),
        started=False,
        current_time_in_sim_if_game_loaded=datetime(2026, 1, 1, 10, 0, 0),
        paused_sim=_null_cm_tracked,
    )
    gm = GameModel(cast(Any, game_stub), cast(Any, sim_controller))
    gm.transfer_model.sync_game_and_visibility = lambda: None  # type: ignore[method-assign]
    gm.squadron_transfer_model.sync_game_and_visibility = lambda: None  # type: ignore[method-assign]

    panel = QAirTaskingOrderPanel(gm)
    btn = panel.package_panel.rebuild_packages_button
    assert btn.isEnabled() is True
    assert btn.text() == "Rebuild Blue Packages"
    assert btn.property("style") == ""
    assert "rebuild" in btn.toolTip().lower()

    # Track replace_from_game receives explicit booleans (never Player enum!).
    replace_args: list[tuple[str, bool]] = []
    orig_blue_replace = gm.ato_model.replace_from_game
    orig_red_replace = gm.red_ato_model.replace_from_game

    def _track_blue_replace(player: bool) -> None:
        replace_args.append(("blue", player))
        orig_blue_replace(player)

    def _track_red_replace(player: bool) -> None:
        replace_args.append(("red", player))
        orig_red_replace(player)

    gm.ato_model.replace_from_game = _track_blue_replace  # type: ignore[method-assign]
    gm.red_ato_model.replace_from_game = _track_red_replace  # type: ignore[method-assign]

    # Mark both factions dirty.
    gm.set_packages_rebuild_dirty(True)
    assert btn.text() == "Rebuild Blue Packages (Pending)"
    assert btn.property("style") == "btn-warning"

    # Clicking while viewing Blue rebuilds ONLY Blue and clears ONLY Blue.
    panel.package_panel.search_input.setText("Blue")
    EventStream.drain()
    cast(Any, EventStream).put_nowait = staticmethod(_spy_put_nowait)
    try:
        btn.click()
    finally:
        cast(Any, EventStream).put_nowait = orig_put_nowait
    flight_mutation_events = [
        (paused, ev)
        for paused, ev in events_while_paused
        if ev.deleted_flights or ev.new_flights or ev.updated_flights
    ]
    assert flight_mutation_events and all(
        paused for paused, _ev in flight_mutation_events
    )
    assert rebuild_calls == [(Player.BLUE, True)]
    assert gm.is_packages_rebuild_dirty(Player.BLUE) is False
    assert gm.is_packages_rebuild_dirty(Player.RED) is True
    assert btn.text() == "Rebuild Blue Packages"
    assert btn.property("style") == ""
    assert panel.package_panel.search_input.text() == "Blue"
    assert replace_args[-1] == ("blue", True)
    assert type(replace_args[-1][1]) is bool
    assert sim_stub._has_clients is True
    assert len(ato_changed_emits) == 1

    # Verify EventStream carries deleted_flights + deselected_flight + new_flights.
    drained: list[GameUpdateEvents] = []
    while not EventStream._queue.empty():
        drained.append(EventStream._queue.get_nowait())
    assert any(
        blue_old_id in ev.deleted_flights and ev.deselected_flight for ev in drained
    )

    # Toggle to Red ATO: button reflects Red's still-pending state.
    panel.red_ato_checkbox.setChecked(True)
    assert btn.text() == "Rebuild Red Packages (Pending)"
    assert btn.property("style") == "btn-warning"

    btn.click()
    assert rebuild_calls == [(Player.BLUE, True), (Player.RED, True)]
    assert gm.is_packages_rebuild_dirty(Player.RED) is False
    assert btn.text() == "Rebuild Red Packages"
    assert btn.property("style") == ""
    assert replace_args[-1] == ("red", False)
    assert type(replace_args[-1][1]) is bool
    assert gm.red_ato_model.ato is red_ato

    # GameModel.set() reflects the loaded game's persisted dirty state (does NOT wipe it!).
    dirty_set.clear()
    dirty_set.add(Player.RED)
    gm.set(cast(Any, game_stub))
    assert gm.is_packages_rebuild_dirty(Player.BLUE) is False
    assert gm.is_packages_rebuild_dirty(Player.RED) is True
    assert btn.text() == "Rebuild Red Packages (Pending)"
    assert btn.property("style") == "btn-warning"

    panel.deleteLater()
    app.processEvents()
    EventStream.drain()
    assert "AttributeError" not in capsys.readouterr().err


class _null_cm:
    def __enter__(self) -> None:
        return None

    def __exit__(self, *_args: Any) -> None:
        return None


def test_real_save_rebuild_player_preserve_repeat_invariants_and_miz(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from PySide6.QtWidgets import QMessageBox
    from dcs.payloads import PayloadDirectories
    from dcs.planes import F_16C_50, FA_18C_hornet
    from dcs.unittype import FlyingType
    from pydcs_extensions.ch_aim174b import (
        is_ch_aim174b_active,
        set_ch_aim174b_active,
    )
    from pydcs_extensions import eject_f16v_pobit, inject_f16v_pobit
    from pydcs_extensions.f15ex.f15ex import F15EX, F15EX_CFT
    from pydcs_extensions.f16v_pobit import is_f16v_pobit_active

    monkeypatch.setattr(
        QMessageBox, "warning", lambda *_a, **_kw: QMessageBox.StandardButton.Ok
    )

    prev_cache = cast(Any, FlyingType)._payload_cache
    prev_fallback = PayloadDirectories.fallback
    prev_preferred = PayloadDirectories.preferred
    prev_payloads = {t: t.payloads for t in (F_16C_50, FA_18C_hornet, F15EX, F15EX_CFT)}
    prev_aim174b = is_ch_aim174b_active()
    prev_pobit = is_f16v_pobit_active()
    try:
        PayloadDirectories.set_fallback(Path("resources/customized_payloads"))
        cast(Any, FlyingType)._payload_cache = None
        for t in prev_payloads:
            t.payloads = None
        _run_real_save_rebuild_test(tmp_path, capsys)
    finally:
        set_ch_aim174b_active(prev_aim174b)
        if is_f16v_pobit_active() != prev_pobit:
            if prev_pobit:
                inject_f16v_pobit()
            else:
                eject_f16v_pobit()
        PayloadDirectories.fallback = prev_fallback
        PayloadDirectories.preferred = prev_preferred
        cast(Any, FlyingType)._payload_cache = prev_cache
        for t, p in prev_payloads.items():
            t.payloads = p


def _run_real_save_rebuild_test(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from qt_ui import liberation_theme, uiconstants

    app = QApplication.instance() or QApplication([])
    assert app is not None
    liberation_theme.set_theme_index(0)
    uiconstants.load_icons()
    uiconstants.load_event_icons()
    game = _load_real_save()

    # Legacy save load check: simulated missing ato_rebuild_dirty initializes cleanly.
    raw_state = dict(game.__dict__)
    raw_state.pop("ato_rebuild_dirty", None)
    game.__setstate__(raw_state)
    assert game.ato_rebuild_dirty == set()

    # AutoAtoBehavior.Disabled still rebuilds when explicitly requested.
    game.settings.auto_ato_behavior = AutoAtoBehavior.Disabled

    # Ensure there is a Blue player package (with a CustomBuilder flight)
    # and verify Clear AI -> Rebuild Blue repopulates from scratch first.
    game.blue.ato.clear()
    blue_res0 = game.rebuild_packages(GameUpdateEvents(), Player.BLUE)
    assert blue_res0.planned_packages > 0
    assert len(game.blue.ato.packages) > 0

    # Snapshot Red ATO before Blue rebuilds.
    red_pkgs_before = list(game.red.ato.packages)
    red_flights_before = [f.id for p in game.red.ato.packages for f in p.flights]

    # Clear existing AI packages without calling air_wing.reset() (which ignores
    # negative pending_deliveries), then craft a preserved player package.
    game.blue.ato.clear()
    sq = next(
        s
        for s in game.blue.air_wing.iter_squadrons()
        if s.untasked_aircraft >= 1
        and s.available_pilots
        and len(s.available_pilots) == len({id(p) for p in s.available_pilots})
    )
    enemy_cp = next(iter(game.theater.control_points_for(Player.RED)))
    target_tgo = next(
        (t for t in enemy_cp.ground_objects if not t.is_dead),
        enemy_cp,
    )
    player_pilot = next((p for p in sq.available_pilots if p.player), None)
    if player_pilot is None:
        player_pilot = sq.available_pilots[0]
        player_pilot.player = True

    player_pkg = Package(target_tgo, game.db.flights, auto_asap=False)
    custom_flight = Flight(
        player_pkg,
        sq,
        1,
        FlightType.STRIKE,
        sq.location.required_aircraft_start_type or game.settings.default_start_type,
        divert=None,
    )
    if custom_flight.roster.pilot_at(0) is not player_pilot:
        custom_flight.set_pilot(0, player_pilot)
    custom_wpt = FlightWaypoint(
        "USER_CUSTOM_IP",
        FlightWaypointType.NAV,
        Point(
            target_tgo.position.x + 10000,
            target_tgo.position.y + 10000,
            game.theater.terrain,
        ),
        meters(5000),
        "BARO",
    )
    player_pkg.add_flight(custom_flight)
    custom_flight._flight_plan_builder = CustomBuilder(custom_flight, [custom_wpt])
    custom_flight.recreate_flight_plan()
    custom_tot = game.conditions.start_time + timedelta(hours=1, minutes=17)
    player_pkg.time_over_target = custom_tot
    game.blue.ato.add_package(player_pkg)
    orig_custom_wpts = [
        (w.name, w.position.x, w.position.y, w.alt.meters)
        for w in custom_flight.flight_plan.waypoints
    ]
    orig_player_pilot = custom_flight.roster.pilot_at(0)

    # Also test a synthetic negative pending sale on a Blue squadron with 0
    # existing pending deliveries to verify rebuild_packages preserves it.
    sale_sq = next(
        (
            s
            for s in game.blue.air_wing.iter_squadrons()
            if s is not sq and s.pending_deliveries == 0 and s.untasked_aircraft >= 1
        ),
        None,
    )
    if sale_sq is not None:
        sale_sq.untasked_aircraft -= 1
        sale_sq.pending_deliveries -= 1

    def _snapshot_total_ac(player: Player) -> dict[Any, int]:
        coalition = game.coalition_for(player)
        ato_flights = [f for p in coalition.ato.packages for f in p.flights]
        return {
            s.id: s.untasked_aircraft
            + sum(f.count for f in ato_flights if f.squadron == s)
            for s in coalition.air_wing.iter_squadrons()
        }

    def _snapshot_pilot_state(
        player: Player,
    ) -> tuple[dict[Any, int], dict[Any, set[int]], set[Any]]:
        coalition = game.coalition_for(player)
        ato_flights = [f for p in coalition.ato.packages for f in p.flights]
        counts: dict[Any, int] = {}
        pilot_sets: dict[Any, set[int]] = {}
        clean_sqs: set[Any] = set()
        for s in coalition.air_wing.iter_squadrons():
            assigned_ids = [
                id(p)
                for f in ato_flights
                if f.squadron == s
                for p in f.roster.iter_pilots()
                if p is not None
            ]
            avail_ids = [id(p) for p in s.available_pilots]
            counts[s.id] = len(avail_ids) + len(assigned_ids)
            pilot_sets[s.id] = set(avail_ids) | set(assigned_ids)
            if (
                len(avail_ids) == len(set(avail_ids))
                and len(assigned_ids) == len(set(assigned_ids))
                and set(avail_ids).isdisjoint(assigned_ids)
            ):
                clean_sqs.add(s.id)
        return counts, pilot_sets, clean_sqs

    baseline_blue_ac = _snapshot_total_ac(Player.BLUE)
    baseline_red_ac = _snapshot_total_ac(Player.RED)
    baseline_blue_pilots, baseline_blue_pilot_sets, clean_blue_pilot_sqs = (
        _snapshot_pilot_state(Player.BLUE)
    )
    baseline_red_pilots, baseline_red_pilot_sets, clean_red_pilot_sqs = (
        _snapshot_pilot_state(Player.RED)
    )
    assert clean_blue_pilot_sqs and clean_red_pilot_sqs

    # Capture start-of-turn invariants BEFORE 3x Blue + 3x Red rebuilds.
    blue_budget_0 = game.blue.budget
    red_budget_0 = game.red.budget
    turn_0 = game.turn
    conditions_0 = copy.deepcopy(game.conditions)
    history_0 = copy.deepcopy(game.debriefing_history)
    blue_pending_0 = {
        s.id: s.pending_deliveries for s in game.blue.air_wing.iter_squadrons()
    }
    red_pending_0 = {
        s.id: s.pending_deliveries for s in game.red.air_wing.iter_squadrons()
    }
    ground_orders_0 = {
        cp.id: dict(cp.ground_unit_orders.units) for cp in game.theater.controlpoints
    }
    stances_0 = {cp.id: dict(cp.stances) for cp in game.theater.controlpoints}
    blue_proc_reqs_0 = list(game.blue.procurement_requests)
    red_proc_reqs_0 = list(game.red.procurement_requests)

    # Mark both dirty via game API, rebuild Blue 3x (first clears only Blue!).
    game.set_ato_rebuild_dirty(True)
    for i in range(3):
        ev = GameUpdateEvents()
        res_b = game.rebuild_packages(ev, Player.BLUE)
        assert res_b.planned_packages > 0
        assert game.is_ato_rebuild_dirty(Player.BLUE) is False
        if i == 0:
            assert game.is_ato_rebuild_dirty(Player.RED) is True
            assert ev.threat_zones_updated
            assert ev.navmesh_updates
            # Red ATO strictly untouched by Blue rebuild.
            assert list(game.red.ato.packages) == red_pkgs_before
            assert [
                f.id for p in game.red.ato.packages for f in p.flights
            ] == red_flights_before

        # Preserved player package & CustomBuilder route survived verbatim.
        assert player_pkg in game.blue.ato.packages
        assert player_pkg.time_over_target == custom_tot
        assert custom_flight.roster.pilot_at(0) is orig_player_pilot
        assert [
            (w.name, w.position.x, w.position.y, w.alt.meters)
            for w in custom_flight.flight_plan.waypoints
        ] == orig_custom_wpts

        # No newly planned AI package blindly double-stacks on the player's target.
        assert not any(
            pkg is not player_pkg and pkg.target == target_tgo
            for pkg in game.blue.ato.packages
        )

        # Airframe, pilot, and flight_db invariants (0 leaks, 0 double-allocations).
        _assert_coalition_invariants(
            game,
            Player.BLUE,
            baseline_blue_ac,
            baseline_blue_pilots,
            baseline_blue_pilot_sets,
            clean_blue_pilot_sqs,
        )
        assert orig_player_pilot not in sq.available_pilots
        if sale_sq is not None:
            sale_assigned = sum(
                f.count
                for p in game.blue.ato.packages
                for f in p.flights
                if f.squadron == sale_sq
            )
            assert sale_sq.untasked_aircraft + sale_assigned == (
                sale_sq.owned_aircraft - 1
            )

    # Rebuild Red 3x in a row and check invariants.
    for _ in range(3):
        ev = GameUpdateEvents()
        res_r = game.rebuild_packages(ev, Player.RED)
        assert res_r.planned_packages > 0
        assert game.is_ato_rebuild_dirty(Player.RED) is False
        _assert_coalition_invariants(
            game,
            Player.RED,
            baseline_red_ac,
            baseline_red_pilots,
            baseline_red_pilot_sets,
            clean_red_pilot_sqs,
        )

    # Verify zero start-of-turn side effects.
    assert game.blue.budget == blue_budget_0
    assert game.red.budget == red_budget_0
    assert game.turn == turn_0
    assert game.conditions.start_time == conditions_0.start_time
    assert game.conditions.weather.clouds == conditions_0.weather.clouds
    assert game.debriefing_history == history_0
    assert {
        s.id: s.pending_deliveries for s in game.blue.air_wing.iter_squadrons()
    } == blue_pending_0
    assert {
        s.id: s.pending_deliveries for s in game.red.air_wing.iter_squadrons()
    } == red_pending_0
    assert {
        cp.id: dict(cp.ground_unit_orders.units) for cp in game.theater.controlpoints
    } == ground_orders_0
    assert {cp.id: dict(cp.stances) for cp in game.theater.controlpoints} == stances_0
    assert list(game.blue.procurement_requests) == blue_proc_reqs_0
    assert list(game.red.procurement_requests) == red_proc_reqs_0

    # Verify AirWingDialog reacts to ato_changed signal cleanly.
    if GameUpdateSignal.get_instance() is None:
        GameUpdateSignal()
    sim_ctrl = SimpleNamespace(
        sim_update=MagicMock(),
        game_loop=None,
        started=False,
        current_time_in_sim_if_game_loaded=game.conditions.start_time,
    )
    gm = GameModel(game, cast(Any, sim_ctrl))
    aw_dlg = AirWingDialog(gm, None)
    aw_refresh = MagicMock()
    aw_dlg.tabs.inventory_view.update_table = aw_refresh  # type: ignore[method-assign]
    GameUpdateSignal.get_instance().atoChanged()
    assert aw_refresh.call_count == 1

    # Air Wing inline transaction dirty marking: next-turn buy stays clean;
    # cancelling a pending sale (restoring untasked_aircraft) marks ONLY Blue dirty.
    buy_sq = next(
        s for s in game.blue.air_wing.iter_squadrons() if s.pending_deliveries == 0
    )
    buy_sq.coalition.budget = max(buy_sq.coalition.budget, buy_sq.aircraft.price * 4)
    game.set_ato_rebuild_dirty(False)
    aw_dlg.tabs.ownfor_tab.perform_inline_transaction(buy_sq, is_buy=True, max_amount=1)
    assert game.is_ato_rebuild_dirty(Player.BLUE) is False
    assert game.is_ato_rebuild_dirty(Player.RED) is False

    if sale_sq is not None and sale_sq.pending_deliveries < 0:
        sale_sq.coalition.budget = max(
            sale_sq.coalition.budget, sale_sq.aircraft.price * 4
        )
        game.set_ato_rebuild_dirty(False)
        aw_dlg.tabs.ownfor_tab.perform_inline_transaction(
            sale_sq, is_buy=True, max_amount=1
        )
        assert game.is_ato_rebuild_dirty(Player.BLUE) is True
        assert game.is_ato_rebuild_dirty(Player.RED) is False
        # Re-establish a pending sale so SquadronDialog.buy_aircraft() is tested too.
        if sale_sq.untasked_aircraft >= 1:
            sale_sq.untasked_aircraft -= 1
            sale_sq.pending_deliveries -= 1
    aw_dlg.close()

    from game.purchaseadapter import AircraftPurchaseAdapter

    # Air Wing recruitment dirty marking: buying a next-turn delivery does NOT mark dirty;
    # cancelling a pending sale (restoring untasked_aircraft) DOES mark only that coalition dirty.
    game.set_ato_rebuild_dirty(False)
    adapter = AircraftPurchaseAdapter(coalition=game.blue)
    recruit_sq = next(
        s
        for s in game.blue.air_wing.iter_squadrons()
        if s is not sale_sq
        and s.pending_deliveries == 0
        and adapter.cannot_buy_reason(s) is None
    )
    recruit_sq.coalition.budget = max(
        recruit_sq.coalition.budget, recruit_sq.aircraft.price * 2
    )
    recruit_menu = QAircraftRecruitmentMenu(recruit_sq.location, gm)
    recruit_menu.buy(recruit_sq, 1)
    assert game.is_ato_rebuild_dirty(Player.BLUE) is False
    assert game.is_ato_rebuild_dirty(Player.RED) is False
    recruit_menu.close()

    if sale_sq is not None and sale_sq.pending_deliveries < 0:
        game.set_ato_rebuild_dirty(False)
        sale_sq.coalition.budget = max(
            sale_sq.coalition.budget, sale_sq.aircraft.price * 2
        )
        sq_dlg = SquadronDialog(
            gm.ato_model,
            SquadronModel(sale_sq),
            game.theater,
            cast(Any, sim_ctrl),
            None,
        )
        sq_dlg.buy_aircraft()
        assert game.is_ato_rebuild_dirty(Player.BLUE) is True
        assert game.is_ato_rebuild_dirty(Player.RED) is False
        sq_dlg.close()

    # SquadronDialog task toggle dirty marking when untasked crewed aircraft exist.
    game.set_ato_rebuild_dirty(False)
    idle_sq = next(
        s for s in game.blue.air_wing.iter_squadrons() if s.untasked_crewed_aircraft > 0
    )
    sq_dlg2 = SquadronDialog(
        gm.ato_model,
        SquadronModel(idle_sq),
        game.theater,
        cast(Any, sim_ctrl),
        None,
    )
    sq_dlg2._on_auto_assignable_task_toggled(FlightType.STRIKE, True)
    assert game.is_ato_rebuild_dirty(Player.BLUE) is True
    assert game.is_ato_rebuild_dirty(Player.RED) is False
    sq_dlg2.close()

    # Headless .miz generation smoke test after Blue + Red rebuild.
    sim = MissionSimulation(game)
    sim.begin_simulation()
    miz_path = tmp_path / "rebuild_smoke.miz"
    sim.generate_miz(miz_path)
    assert miz_path.exists() and miz_path.stat().st_size > 0
    miz_path.unlink()

    app.processEvents()
    EventStream.drain()
    assert "AttributeError" not in capsys.readouterr().err


def _assert_coalition_invariants(
    game: Game,
    player: Player,
    baseline_total_ac: dict[Any, int],
    baseline_pilot_counts: dict[Any, int],
    baseline_pilot_sets: dict[Any, set[int]],
    clean_pilot_squadrons: set[Any],
) -> None:
    coalition = game.coalition_for(player)
    ato_flights = [f for p in coalition.ato.packages for f in p.flights]
    ato_flight_ids = {f.id for f in ato_flights}

    # Every ATO flight is in game.db.flights and no duplicate IDs exist.
    assert len(ato_flight_ids) == len(ato_flights)
    for f in ato_flights:
        assert f.id in game.db.flights.objects

    # Zero double-allocated pilots and zero leaked airframes/pilots.
    for sq in coalition.air_wing.iter_squadrons():
        assigned_flights = [f for f in ato_flights if f.squadron == sq]
        assigned_ac = sum(f.count for f in assigned_flights)
        expected_total_ac = baseline_total_ac[sq.id]
        assert sq.untasked_aircraft >= 0
        assert (
            sq.untasked_aircraft + assigned_ac == expected_total_ac
        ), f"Airframe leak in {sq}: untasked={sq.untasked_aircraft} assigned={assigned_ac} expected={expected_total_ac}"

        assigned_pilots = [
            p for f in assigned_flights for p in f.roster.iter_pilots() if p is not None
        ]
        avail_pilot_ids = [id(p) for p in sq.available_pilots]
        assigned_pilot_ids = [id(p) for p in assigned_pilots]
        assert len(avail_pilot_ids) + len(assigned_pilot_ids) == (
            baseline_pilot_counts[sq.id]
        ), f"Pilot leak in {sq}"
        union_pilot_ids = set(avail_pilot_ids) | set(assigned_pilot_ids)
        assert union_pilot_ids == baseline_pilot_sets[sq.id]
        if sq.id in clean_pilot_squadrons:
            assert len(avail_pilot_ids) == len(set(avail_pilot_ids))
            assert len(assigned_pilot_ids) == len(set(assigned_pilot_ids))
            assert set(avail_pilot_ids).isdisjoint(assigned_pilot_ids)
            active_pilot_ids = {id(p) for p in sq.active_pilots}
            assert union_pilot_ids <= active_pilot_ids

    # No orphaned flights in game.db.flights belonging to this coalition.
    for f in game.db.flights.objects.values():
        if f.coalition is coalition:
            assert f.id in ato_flight_ids


def test_iads_network_refresh_emits_deleted_and_updated_nodes() -> None:
    from game.theater.iadsnetwork.iadsnetwork import IadsNetwork, IadsNetworkNode

    old_conn_id = uuid4()
    old_node = IadsNetworkNode(cast(Any, SimpleNamespace(group_name="OLD-SAM")))
    old_node.connections[old_conn_id] = cast(Any, SimpleNamespace(group_name="OLD-PWR"))
    new_node = IadsNetworkNode(cast(Any, SimpleNamespace(group_name="NEW-SAM")))

    net = IadsNetwork(advanced=False, iads_data=[])
    net.nodes = [old_node]
    net.ground_objects = {"old": cast(Any, SimpleNamespace(original_name="old"))}

    def _fake_init(_gos: Any) -> None:
        net.nodes.append(new_node)

    cast(Any, net).initialize_network = _fake_init
    events = GameUpdateEvents()
    net.refresh(iter(()), events)

    assert old_conn_id in events.deleted_iads_connections
    assert events.updated_supply_routes is False
    assert net.nodes == [new_node]
    assert new_node in events.updated_iads
    assert "old" not in net.ground_objects


def test_flight_abort_is_atomic_on_planning_error() -> None:
    from game.ato.flightplans.rtb import RtbFlightPlan

    orig_builder = object()
    fl: Any = object.__new__(Flight)
    fl._flight_plan_builder = orig_builder
    fl.set_state = MagicMock()

    orig_bt = RtbFlightPlan.builder_type

    class _BoomBuilder:
        def __init__(self, _flight: Any) -> None:
            pass

        def get_or_build(self) -> Any:
            raise PlanningError("outside navmesh")

    cast(Any, RtbFlightPlan).builder_type = staticmethod(lambda: _BoomBuilder)
    try:
        with pytest.raises(PlanningError):
            fl.abort()
        assert fl._flight_plan_builder is orig_builder
        fl.set_state.assert_not_called()
    finally:
        cast(Any, RtbFlightPlan).builder_type = orig_bt


def test_squadron_dialog_toggle_ai_dirty_guard() -> None:
    dirty_calls: list[Player] = []

    def _run_case(
        player: Player,
        behavior: AutoAtoBehavior,
        *,
        available: bool,
        untasked_ac: int,
        pilot_limits_enabled: bool = True,
    ) -> list[Player]:
        dirty_calls.clear()
        pilot = SimpleNamespace(player=True)
        sq = SimpleNamespace(
            player=player,
            available_pilots=[pilot] if available else [],
            untasked_aircraft=untasked_ac,
            untasked_crewed_aircraft=untasked_ac,
            pilot_limits_enabled=pilot_limits_enabled,
            settings=SimpleNamespace(auto_ato_behavior=behavior),
        )
        sq_model = SimpleNamespace(
            pilot_at_index=lambda _idx: pilot,
            toggle_ai_state=lambda _idx: setattr(pilot, "player", not pilot.player),
        )
        fake_self: Any = SimpleNamespace(
            pilot_list=SimpleNamespace(
                currentIndex=lambda: SimpleNamespace(isValid=lambda: True)
            ),
            squadron=sq,
            squadron_model=sq_model,
            _mark_ato_dirty=lambda: dirty_calls.append(player),
            squadron_changed=MagicMock(),
        )
        SquadronDialog.toggle_ai(fake_self)
        return list(dirty_calls)

    # Red squadron, unavailable pilot, or non-Never mode must NOT mark dirty.
    assert (
        _run_case(Player.RED, AutoAtoBehavior.Never, available=True, untasked_ac=2)
        == []
    )
    assert (
        _run_case(Player.BLUE, AutoAtoBehavior.Never, available=False, untasked_ac=2)
        == []
    )
    assert (
        _run_case(Player.BLUE, AutoAtoBehavior.Default, available=True, untasked_ac=2)
        == []
    )
    # Blue + available + Never or Disabled + untasked aircraft > 0 + pilot_limits_enabled MUST mark Blue dirty.
    assert _run_case(
        Player.BLUE, AutoAtoBehavior.Never, available=True, untasked_ac=2
    ) == [Player.BLUE]
    assert _run_case(
        Player.BLUE, AutoAtoBehavior.Disabled, available=True, untasked_ac=2
    ) == [Player.BLUE]
    # Unlimited pilots already recruit new AI pilots -> must NOT mark dirty.
    assert (
        _run_case(
            Player.BLUE,
            AutoAtoBehavior.Disabled,
            available=True,
            untasked_ac=2,
            pilot_limits_enabled=False,
        )
        == []
    )


def test_pr8_review_regressions_rebuild_scheduler_and_waypoints() -> None:
    from dcs.condition import TimeAfter
    from game.ato.flightstate.completed import Completed
    from game.missiongenerator.aircraft.waypoints.waypointgenerator import (
        WaypointGenerator,
    )

    sim_now = datetime(2026, 1, 1, 10, 0, 0)
    fixed_tot = datetime(2026, 1, 1, 11, 0, 0)
    plan_log: list[str] = []

    # Finding #1: Preserved offensive package with waypoints=None & friendly target
    # MUST be skipped cleanly (no AssertionError from FormationAttackBuilder).
    flipped_no_wp_f = _make_fake_flight(
        FlightType.STRIKE, plan_log, "flip-no-wp", client_count=1
    )
    flipped_no_wp_pkg = _make_fake_package(
        [flipped_no_wp_f],
        primary=flipped_no_wp_f,
        tot=fixed_tot,
        name="CapturedNoWp",
        friendly=True,
    )
    flipped_no_wp_pkg.waypoints = None

    # Finding #2: Rerouted WaitingForStart flight whose startup falls before sim_now
    # MUST be clamped to sim_now (never negative start delay).
    past_start_f = _make_fake_flight(
        FlightType.STRIKE, plan_log, "past-start", client_count=1
    )
    past_start_f.flight_plan = SimpleNamespace(
        startup_time=lambda: sim_now - timedelta(minutes=15)
    )
    past_start_pkg = _make_fake_package(
        [past_start_f], primary=past_start_f, tot=fixed_tot, name="DetourTarget"
    )

    # Finding #7: Escorted friendly-target AEWC clears package.waypoints on every
    # rebuild when all_waiting, so EscortBuilder regenerates clean waypoints.
    aewc_f = _make_fake_flight(FlightType.AEWC, plan_log, "aewc-r2", client_count=1)
    escort_f = _make_fake_flight(FlightType.ESCORT, plan_log, "esc-r2")
    aewc_seen_wps: list[Any] = []
    orig_escort_recreate = escort_f.recreate_flight_plan

    def _escort_recreate(dump_debug_info: bool = False) -> None:
        aewc_seen_wps.append(aewc_pkg.waypoints)
        orig_escort_recreate(dump_debug_info=dump_debug_info)
        aewc_pkg.waypoints = "stale-aewc-wps"

    escort_f.recreate_flight_plan = _escort_recreate
    aewc_pkg = _make_fake_package(
        [aewc_f, escort_f],
        primary=aewc_f,
        tot=fixed_tot,
        name="FriendlyOrbit",
        friendly=True,
    )
    aewc_pkg.waypoints = "previous-rebuild-wps"

    # Pass 2 Finding #1: Mixed InFlight friendly-target AEWC + waiting ESCORT
    # MUST still clear package.waypoints so EscortBuilder keeps non_formation_escort=True.
    aewc_inflight_f = _make_fake_flight(
        FlightType.AEWC,
        plan_log,
        "aewc-air",
        client_count=1,
        waiting=False,
        in_flight=True,
    )
    aewc_wait_esc_f = _make_fake_flight(FlightType.ESCORT, plan_log, "esc-wait")
    aewc_inflight_seen_wps: list[Any] = []
    orig_wait_esc_recreate = aewc_wait_esc_f.recreate_flight_plan

    def _wait_esc_recreate(dump_debug_info: bool = False) -> None:
        aewc_inflight_seen_wps.append(aewc_inflight_pkg.waypoints)
        orig_wait_esc_recreate(dump_debug_info=dump_debug_info)

    aewc_wait_esc_f.recreate_flight_plan = _wait_esc_recreate
    aewc_inflight_pkg = _make_fake_package(
        [aewc_inflight_f, aewc_wait_esc_f],
        primary=aewc_inflight_f,
        tot=fixed_tot,
        name="FriendlyOrbitMixed",
        friendly=True,
    )
    aewc_inflight_pkg.waypoints = "stale-mixed-aewc-wps"

    blue_ato = AirTaskingOrder()
    blue_ato.packages = cast(
        Any, [flipped_no_wp_pkg, past_start_pkg, aewc_pkg, aewc_inflight_pkg]
    )
    red_ato = AirTaskingOrder()
    blue_coalition = SimpleNamespace(
        player=Player.BLUE,
        ato=blue_ato,
        procurement_requests=OrderedSet(),
        _enemy_cp_buffer_cache={},
        plan_missions=lambda _now, **_kw: None,
    )
    red_coalition = SimpleNamespace(
        player=Player.RED,
        ato=red_ato,
        procurement_requests=OrderedSet(),
        _enemy_cp_buffer_cache={},
    )
    g = Game.__new__(Game)
    g.ato_rebuild_dirty = {Player.BLUE}
    cast(Any, g).blue = blue_coalition
    cast(Any, g).red = red_coalition
    cast(Any, g).conditions = SimpleNamespace(start_time=sim_now)
    cast(Any, g).theater = SimpleNamespace(
        ground_objects=[],
        iads_network=SimpleNamespace(refresh=lambda _gos, _ev: None),
        control_points_for=lambda p: [SimpleNamespace(name="AB", captured=p)],
    )
    cast(Any, g).compute_threat_zones = lambda _ev: None
    cast(Any, g).compute_unculled_zones = lambda _ev: None

    res = g.rebuild_packages(GameUpdateEvents(), player=Player.BLUE, now=sim_now)
    assert len(res.failed_preserved_packages) == 1
    assert res.failed_preserved_packages[0][0] is flipped_no_wp_pkg
    assert past_start_f.state.start_time == sim_now
    assert aewc_seen_wps == [None]
    assert aewc_inflight_seen_wps == [None]

    # WaypointGenerator.set_takeoff_time() must clamp negative remaining time to 0s.
    from game.ato.starttype import StartType

    wpt = SimpleNamespace(tot=None)
    gen_fl = SimpleNamespace(
        state=WaitingForStart(
            cast(Any, None),
            cast(Any, None),
            sim_now - timedelta(minutes=15),
        ),
        start_type=StartType.COLD,
        client_count=0,
        flight_plan=SimpleNamespace(takeoff_time=lambda: sim_now),
        departure=SimpleNamespace(is_fleet=False, dcs_airport=None),
        squadron=SimpleNamespace(coalition=SimpleNamespace(coalition_id=1)),
    )
    group = SimpleNamespace(
        id=1,
        uncontrolled=False,
        late_activation=False,
        tasks=[],
        add_trigger_action=lambda _t: None,
    )
    triggers: list[Any] = []
    mission = SimpleNamespace(triggerrules=SimpleNamespace(triggers=triggers))
    wg: Any = object.__new__(WaypointGenerator)
    wg.flight = gen_fl
    wg.time = sim_now
    wg.group = group
    wg.mission = mission
    wg.should_delay_flight = lambda: True
    wg.should_activate_late = lambda: True
    assert wg.set_takeoff_time(wpt) == timedelta()
    assert triggers and any(
        isinstance(c, TimeAfter) and c.seconds == 0 for c in triggers[0].rules
    )

    # Findings #3, #4, #5, #6: Completed exclusion, arrival-carrier keying,
    # preserved RECOVERY ETA reservation, and active_flights mission_departure_time.
    cvn1 = _HashableObj(is_fleet=True, name="CVN-71")
    cvn2 = _HashableObj(is_fleet=True, name="CVN-73")
    cp_enemy = _HashableObj(is_fleet=False, name="EnemyAB")
    bldg = object.__new__(BuildingGroundObject)

    def _mk_carrier_fl(
        ft: FlightType,
        count: int,
        dep: Any,
        arr: Any,
        *,
        state: Any = None,
        alive: bool = True,
        dep_time: datetime | None = None,
        land_time: datetime | None = None,
        rtb: bool = False,
    ) -> Any:
        builder = object.__new__(RtbBuilder) if rtb else SimpleNamespace()
        st = state if state is not None else SimpleNamespace()
        return SimpleNamespace(
            alive=alive,
            state=st,
            departure=dep,
            arrival=arr,
            is_helo=False,
            flight_type=ft,
            count=count,
            _flight_plan_builder=builder,
            flight_plan=SimpleNamespace(
                mission_departure_time=dep_time or sim_now,
                landing_time=land_time or (sim_now + timedelta(minutes=70)),
            ),
        )

    completed_state = object.__new__(Completed)
    state = TheaterState(
        context=PersistentContext(
            game_db=cast(Any, None),
            coalition=cast(Any, None),
            theater=cast(Any, None),
            turn=1,
            now=sim_now,
            settings=cast(Any, SimpleNamespace(aircraft_per_recovery_tanker=8)),
            tracer=MultiEventTracer(),
            ignore_auto_ato_disabled=True,
        ),
        barcaps_needed=cast(Any, {cvn1: 0, cvn2: 0}),
        active_front_lines=[],
        front_line_stances={},
        vulnerable_front_lines=[],
        aewc_targets=[],
        refueling_targets=[],
        recovery_targets=cast(Any, {cvn1: 0, cvn2: 0}),
        enemy_air_defenses=[],
        threatening_air_defenses=[],
        detecting_air_defenses=[],
        enemy_convoys=[],
        enemy_shipping=[],
        enemy_ships=[],
        enemy_battle_positions={},
        oca_targets=[],
        strike_targets=[bldg],
        motorpool_targets={},
        enemy_barcaps=[],
        threat_zones=None,
        vulnerable_control_points=[],
        control_point_priority_queue=[cast(Any, cp_enemy)],
        priority_cp=cast(Any, cp_enemy),
    )
    ferry_cvn1_to_cvn2 = _mk_carrier_fl(FlightType.FERRY, 4, cvn1, cvn2)
    completed_strike = _mk_carrier_fl(
        FlightType.STRIKE, 2, cvn1, cvn1, state=completed_state
    )
    state.account_for_existing_packages(
        cast(
            Any,
            [
                SimpleNamespace(
                    flights=[ferry_cvn1_to_cvn2],
                    primary_task=FlightType.FERRY,
                    target=cvn2,
                ),
                SimpleNamespace(
                    flights=[completed_strike],
                    primary_task=FlightType.STRIKE,
                    target=bldg,
                ),
            ],
        )
    )
    # Completed strike must NOT suppress bldg or inflate recovery_targets;
    # CVN-71 -> CVN-73 ferry MUST credit CVN-73, NOT CVN-71!
    assert bldg in state.strike_targets
    assert state.recovery_targets[cast(Any, cvn1)] == 0
    assert state.recovery_targets[cast(Any, cvn2)] == 4

    # Preserved RECOVERY tanker reserves wave 1 (11:00) so new RECOVERY gets wave 2 (12:30).
    wave1 = datetime(2026, 1, 1, 11, 0, 0)
    wave2 = datetime(2026, 1, 1, 12, 30, 0)
    pres_rec = _HashableObj(
        primary_task=FlightType.RECOVERY,
        target=cvn1,
        flights=[_mk_carrier_fl(FlightType.RECOVERY, 1, cvn1, cvn1)],
        auto_asap=False,
        time_over_target=wave1,
    )
    w1_f1 = _mk_carrier_fl(
        FlightType.STRIKE, 4, cvn1, cvn1, land_time=wave1 + timedelta(minutes=10)
    )
    w1_f2 = _mk_carrier_fl(
        FlightType.STRIKE, 4, cvn1, cvn1, land_time=wave1 + timedelta(minutes=12)
    )
    w2_f1 = _mk_carrier_fl(
        FlightType.STRIKE, 4, cvn1, cvn1, land_time=wave2 + timedelta(minutes=10)
    )
    w2_f2 = _mk_carrier_fl(
        FlightType.STRIKE, 4, cvn1, cvn1, land_time=wave2 + timedelta(minutes=12)
    )
    # Completed carrier flight must NOT add a phantom ETA.
    done_f = _mk_carrier_fl(
        FlightType.STRIKE,
        4,
        cvn1,
        cvn1,
        state=completed_state,
        land_time=datetime(2026, 1, 1, 15, 0, 0),
    )
    # Carrier-to-carrier ferry adds ETA to CVN-73 (arrival), NOT CVN-71.
    ferry_eta = datetime(2026, 1, 1, 13, 0, 0)
    ferry_pkg = _HashableObj(
        primary_task=FlightType.FERRY,
        target=cvn2,
        flights=[
            _mk_carrier_fl(
                FlightType.FERRY,
                4,
                cvn1,
                cvn2,
                land_time=ferry_eta + timedelta(minutes=10),
            )
        ],
        auto_asap=False,
        time_over_target=sim_now,
    )
    # Preserved BARCAP with active flight ending at 11:00 and RTB flight ending at 13:00
    # must seed previous_cap_end_time with 11:00 (NOT 13:00).
    live_cap = _mk_carrier_fl(FlightType.BARCAP, 2, cp_enemy, cp_enemy, dep_time=wave1)
    rtb_cap = _mk_carrier_fl(
        FlightType.BARCAP,
        2,
        cp_enemy,
        cp_enemy,
        dep_time=datetime(2026, 1, 1, 13, 0, 0),
        rtb=True,
    )
    pres_cap = _HashableObj(
        primary_task=FlightType.BARCAP,
        target=cp_enemy,
        flights=[live_cap, rtb_cap],
        auto_asap=False,
        time_over_target=sim_now,
    )
    cast(Any, pres_cap).mission_departure_time_for = Package.mission_departure_time_for
    pres_waves = _HashableObj(
        primary_task=FlightType.STRIKE,
        target=cp_enemy,
        flights=[w1_f1, w1_f2, w2_f1, w2_f2, done_f],
        auto_asap=False,
        time_over_target=sim_now,
    )
    new_rec_cvn1: Any = _HashableObj(
        primary_task=FlightType.RECOVERY,
        target=cvn1,
        flights=[],
        auto_asap=False,
        time_over_target=datetime.min,
    )
    new_rec_cvn1.set_tot_asap = lambda t: setattr(new_rec_cvn1, "time_over_target", t)
    new_rec_cvn2: Any = _HashableObj(
        primary_task=FlightType.RECOVERY,
        target=cvn2,
        flights=[],
        auto_asap=False,
        time_over_target=datetime.min,
    )
    new_rec_cvn2.set_tot_asap = lambda t: setattr(new_rec_cvn2, "time_over_target", t)
    new_cap: Any = _HashableObj(
        primary_task=FlightType.BARCAP,
        target=cp_enemy,
        flights=[],
        auto_asap=False,
        time_over_target=datetime.min,
    )
    new_cap.mission_departure_time = datetime(2026, 1, 1, 12, 0, 0)
    ato = AirTaskingOrder()
    ato.packages = cast(
        Any,
        [
            pres_rec,
            pres_waves,
            ferry_pkg,
            pres_cap,
            new_rec_cvn1,
            new_rec_cvn2,
            new_cap,
        ],
    )
    coalition = SimpleNamespace(
        ato=ato,
        game=SimpleNamespace(
            settings=SimpleNamespace(
                desired_tanker_on_station_time=timedelta(minutes=60)
            )
        ),
    )
    import game.commander.missionscheduler as ms_mod

    orig_tot = ms_mod.TotEstimator
    try:
        cast(Any, ms_mod).TotEstimator = lambda _p: SimpleNamespace(
            earliest_tot=lambda _now: sim_now + timedelta(minutes=20)
        )
        MissionScheduler(cast(Any, coalition), timedelta(minutes=0)).schedule_missions(
            sim_now,
            preserved_packages=cast(Any, {pres_rec, pres_waves, ferry_pkg, pres_cap}),
        )
    finally:
        cast(Any, ms_mod).TotEstimator = orig_tot
    assert new_rec_cvn1.time_over_target == wave2
    assert new_rec_cvn2.time_over_target == ferry_eta
    assert new_cap.time_over_target == wave1

    # Pass 2 Finding #2: Preserved RECOVERY tanker at 10:30 (duration=30m) MUST NOT
    # swallow an earlier uncovered carrier wave arriving at 10:05 before takeoff.
    early_wave = datetime(2026, 1, 1, 10, 5, 0)
    pres_later_rec = _HashableObj(
        primary_task=FlightType.RECOVERY,
        target=cvn1,
        flights=[_mk_carrier_fl(FlightType.RECOVERY, 1, cvn1, cvn1)],
        auto_asap=False,
        time_over_target=datetime(2026, 1, 1, 10, 30, 0),
    )
    early_and_late = _HashableObj(
        primary_task=FlightType.STRIKE,
        target=cp_enemy,
        flights=[
            _mk_carrier_fl(
                FlightType.STRIKE,
                4,
                cvn1,
                cvn1,
                land_time=early_wave + timedelta(minutes=10),
            ),
            _mk_carrier_fl(
                FlightType.STRIKE,
                4,
                cvn1,
                cvn1,
                land_time=wave2 + timedelta(minutes=10),
            ),
        ],
        auto_asap=False,
        time_over_target=sim_now,
    )
    new_rec_early: Any = _HashableObj(
        primary_task=FlightType.RECOVERY,
        target=cvn1,
        flights=[],
        auto_asap=False,
        time_over_target=datetime.min,
    )
    new_rec_early.set_tot_asap = lambda t: setattr(new_rec_early, "time_over_target", t)
    ato_early = AirTaskingOrder()
    ato_early.packages = cast(Any, [pres_later_rec, early_and_late, new_rec_early])
    coalition_early = SimpleNamespace(
        ato=ato_early,
        game=SimpleNamespace(
            settings=SimpleNamespace(
                desired_tanker_on_station_time=timedelta(minutes=60)
            )
        ),
    )
    try:
        cast(Any, ms_mod).TotEstimator = lambda _p: SimpleNamespace(
            earliest_tot=lambda _now: sim_now + timedelta(minutes=20)
        )
        MissionScheduler(
            cast(Any, coalition_early), timedelta(minutes=0)
        ).schedule_missions(
            sim_now,
            preserved_packages=cast(Any, {pres_later_rec, early_and_late}),
        )
    finally:
        cast(Any, ms_mod).TotEstimator = orig_tot
    assert new_rec_early.time_over_target == early_wave

    # Finding #11 & Pass 2 Finding #4: enable_transfer_cheat marks owning coalition
    # dirty only when location actually changed and untasked_crewed_aircraft > 0.
    cheat_dirty: list[Player] = []
    for crewed, moves, expected_dirty in (
        (0, True, []),
        (2, False, []),
        (2, True, [Player.BLUE]),
    ):
        cheat_dirty.clear()
        old_base = SimpleNamespace(name="OldBase")
        dest = SimpleNamespace(name="NewBase")
        sq_obj = SimpleNamespace(
            player=Player.BLUE,
            location=old_base,
            untasked_aircraft=crewed,
            untasked_crewed_aircraft=crewed,
            coalition=None,
            relocate_to=lambda _d: None,
        )

        def _do_relocate(d: Any, _sq: Any = sq_obj, _moves: bool = moves) -> None:
            if _moves:
                _sq.location = d

        fake_dlg: Any = SimpleNamespace(
            transfer_destination=SimpleNamespace(itemData=lambda _idx: dest),
            squadron=sq_obj,
            ato_model=SimpleNamespace(
                game=SimpleNamespace(
                    settings=SimpleNamespace(enable_transfer_cheat=True)
                ),
                game_model=None,
                replace_from_game=lambda player: None,
            ),
            sim_controller=None,
            _instant_relocate=_do_relocate,
            _mark_ato_dirty=lambda: cheat_dirty.append(Player.BLUE),
            squadron_changed=MagicMock(),
        )
        SquadronDialog.on_destination_changed(fake_dlg, 0)
        assert cheat_dirty == expected_dirty


def test_package_fulfiller_real_builder_rolls_back_main_and_escort_failures() -> None:
    from game.commander.missionproposals import EscortType
    from game.db.database import Database
    from game.lasercodes import LaserCodeRegistry
    from game.settings.settings import DefaultPlayerLaserCode

    for fail_on_escort in (False, True):
        flight_db: Database[Flight] = Database()
        laser_reg = LaserCodeRegistry()
        available_pilots = [
            SimpleNamespace(name=f"P{i}", player=True) for i in range(4)
        ]
        sq_state = {"untasked": 4, "claimed": 0}
        sq_settings = SimpleNamespace(auto_ato_behavior=AutoAtoBehavior.Default)

        def _claim_inventory(n: int) -> None:
            sq_state["claimed"] += n
            sq_state["untasked"] -= n

        fake_sq = SimpleNamespace(
            player=Player.BLUE,
            location=SimpleNamespace(
                name="Base",
                required_aircraft_start_type=None,
                position=SimpleNamespace(distance_to_point=lambda _p: 1000.0),
            ),
            aircraft=SimpleNamespace(
                max_group_size=2,
                flyable=True,
                helicopter=False,
                livery_set=SimpleNamespace(),
            ),
            coalition=SimpleNamespace(
                game=SimpleNamespace(
                    settings=SimpleNamespace(
                        default_start_type_client=None,
                        default_player_laser_code=DefaultPlayerLaserCode.ALLOCATE_OWN,
                        default_flight_member_fuel=1.0,
                        player_pilot_laser_code_allocation=True,
                    )
                )
            ),
            settings=sq_settings,
            available_pilots=available_pilots,
            untasked_aircraft=4,
            pilot_limits_enabled=True,
            current_livery=None,
            max_size=4,
            claim_available_pilot=lambda: available_pilots.pop(),
            return_pilots=lambda pilots: available_pilots.extend(pilots),
            claim_inventory=_claim_inventory,
        )
        # Use Squadron.release_flight_aircraft semantics via untasked count tracking.
        fake_sq.number_of_pilots_including_unassigned = len(available_pilots)

        class _FakeFlight:
            def __init__(
                self,
                package: Package,
                squadron: Any,
                count: int,
                flight_type: FlightType,
                start_type: Any,
                divert: Any = None,
            ) -> None:
                self.id = uuid4()
                self.package = package
                self.squadron = squadron
                self.count = count
                self.flight_type = flight_type
                self.start_type = start_type
                self.divert = divert
                self.cargo = None
                self.is_helo = False
                self.departure = squadron.location
                self.flight_plan = SimpleNamespace(waypoints=[])
                self.roster = SimpleNamespace(player_count=0)
                self.pilots = [squadron.claim_available_pilot() for _ in range(count)]
                squadron.claim_inventory(count)
                self._members: list[Any] = []
                for p in self.pilots:
                    m = SimpleNamespace(
                        pilot=p,
                        tgp_laser_code=None,
                        weapon_laser_code=None,
                        assign_tgp_laser_code=lambda c, _m=None: None,
                        release_tgp_laser_code=lambda: None,
                    )
                    self._members.append(m)

            def iter_members(self) -> list[Any]:
                return self._members

            def recreate_flight_plan(self) -> None:
                if fail_on_escort:
                    if self.flight_type is FlightType.ESCORT:
                        raise PlanningError("escort route failed")
                    self.flight_plan.waypoints = ["ok"]
                else:
                    raise PlanningError("main route failed")

            def return_pilots_and_aircraft(self) -> None:
                self.squadron.return_pilots(self.pilots)
                self.squadron.claim_inventory(-self.count)
                for m in self._members:
                    m.release_tgp_laser_code()

        import game.commander.packagebuilder as pb_mod
        import game.commander.packagefulfiller as pf_mod

        orig_pb_flight = pb_mod.Flight
        orig_pb_apply_laser = pb_mod.apply_default_player_laser_code
        orig_cache = pf_mod.ObjectiveDistanceCache.get_closest_airfields
        allocated_codes: list[Any] = []
        released_codes: list[Any] = []
        try:
            cast(Any, pb_mod).Flight = _FakeFlight

            def _apply_laser(member: Any, _settings: Any, _reg: Any) -> None:
                code = laser_reg.alloc_laser_code()
                allocated_codes.append(code.code)
                member.tgp_laser_code = code

                def _rel(c: Any = code) -> None:
                    released_codes.append(c.code)
                    c.release()

                member.release_tgp_laser_code = _rel

            cast(Any, pb_mod).apply_default_player_laser_code = _apply_laser
            cast(Any, pf_mod.ObjectiveDistanceCache).get_closest_airfields = (
                staticmethod(
                    lambda _loc: SimpleNamespace(
                        operational_airfields_within=lambda _d: []
                    )
                )
            )
            coalition = SimpleNamespace(
                player=Player.BLUE,
                ato=AirTaskingOrder(),
                air_wing=SimpleNamespace(
                    can_auto_plan=lambda _t: True,
                    best_squadron_for=lambda *_a, **_kw: fake_sq,
                ),
                doctrine=SimpleNamespace(
                    sead_escort_distance=None,
                    cap_escort_distance=None,
                ),
                opponent=SimpleNamespace(threat_zone=None),
                laser_code_registry=laser_reg,
            )
            fulfiller = PackageFulfiller(
                cast(Any, coalition),
                cast(Any, None),
                flight_db,
                cast(
                    Any,
                    SimpleNamespace(
                        auto_ato_player_missions_asap=False,
                        default_start_type=None,
                        restrict_weapons_by_date=False,
                    ),
                ),
            )
            cast(Any, fulfiller).check_needed_escorts = lambda _b: {
                EscortType.AirToAir: fail_on_escort,
                EscortType.Sead: False,
            }
            cast(Any, fulfiller).can_plan_escort = lambda _t: True
            mission = ProposedMission(
                location=cast(Any, SimpleNamespace(name="Target")),
                flights=[
                    ProposedFlight(FlightType.STRIKE, 2),
                    ProposedFlight(FlightType.ESCORT, 2, EscortType.AirToAir),
                ],
                asap=False,
            )
            out = fulfiller.plan_mission(mission, 1, datetime.now(), MultiEventTracer())
            assert out is None
            assert len(flight_db.objects) == 0
            assert sq_state["claimed"] == 0
            assert sq_state["untasked"] == 4
            assert len(available_pilots) == 4
            expected_codes = 4 if fail_on_escort else 2
            assert len(allocated_codes) == expected_codes
            assert sorted(released_codes) == sorted(allocated_codes)
        finally:
            cast(Any, pb_mod).Flight = orig_pb_flight
            cast(Any, pb_mod).apply_default_player_laser_code = orig_pb_apply_laser
            cast(Any, pf_mod.ObjectiveDistanceCache).get_closest_airfields = orig_cache
