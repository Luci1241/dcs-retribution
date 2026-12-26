from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QWidget
from dcs import Point
from dcs.terrain import Caucasus

from game.ato.airtaaskingorder import AirTaskingOrder
from game.ato.flightplans.custom import Builder as CustomBuilder
from game.ato.flightplans.planningerror import PlanningError
from game.ato.flightplans.rtb import Builder as RtbBuilder
from game.ato.flightstate.waitingforstart import WaitingForStart
from game.ato.flighttype import FlightType
from game.game import Game, PackageRecalcResult
from game.server import EventStream
from game.sim.gameupdateevents import GameUpdateEvents
from game.theater import OffMapSpawn, Player
from game.theater.controlpoint import PresetLocation
from game.theater.theatergroundobject import SamGroundObject
from game.utils import Heading
from qt_ui.models import GameModel
from qt_ui.widgets.ato import QAirTaskingOrderPanel
from qt_ui.windows.GameUpdateSignal import GameUpdateSignal
from qt_ui.windows.groundobject import QGroundObjectMenu as menu_mod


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
        notifyPackagesRecalcDirtyChanged=lambda: dirty_signal_calls.append(True),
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
        set_packages_recalc_dirty=_set_dirty,
        is_packages_recalc_dirty=lambda p: p in dirty_players,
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


def test_repairing_ten_units_at_targeted_sam_preserves_packages_and_defers_recalc(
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


class _HashableFlight:
    def __init__(self, **kwargs: Any) -> None:
        self.__dict__.update(kwargs)


def _make_fake_flight(
    flight_type: FlightType,
    plan_log: list[str],
    name: str,
    *,
    waiting: bool = True,
    custom: bool = False,
    rtb: bool = False,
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
    if waiting:
        state = object.__new__(WaitingForStart)
        state.start_time = datetime(2026, 1, 1, 10, 0, 0)
    else:
        state = SimpleNamespace(is_waiting_for_start=False)

    startup_val = new_startup or datetime(2026, 1, 1, 10, 15, 0)
    flight: Any = _HashableFlight(
        flight_type=flight_type,
        _flight_plan_builder=builder,
        state=state,
        flight_plan=SimpleNamespace(startup_time=lambda: startup_val),
    )

    def _recreate(dump_debug_info: bool = False) -> None:
        assert dump_debug_info is False
        plan_log.append(name)
        if fail_with is not None:
            raise fail_with
        flight._flight_plan_builder._flight_plan = f"new-{name}"

    flight.recreate_flight_plan = _recreate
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
    pkg = SimpleNamespace(
        flights=flights,
        primary_flight=primary,
        waypoints="old-waypoints",
        time_over_target=tot or datetime(2026, 1, 1, 11, 0, 0),
        auto_asap=auto_asap,
        package_description="Strike",
        target=SimpleNamespace(name=name, is_friendly=lambda _player: friendly),
        all_flights_waiting_for_start=lambda: all(
            f.state.is_waiting_for_start for f in flights
        ),
    )
    pkg.set_tot_asap = lambda now: setattr(
        pkg, "time_over_target", now + timedelta(minutes=45)
    )
    return pkg


def test_recalculate_packages_per_faction_order_skip_tot_and_rollback() -> None:
    plan_log: list[str] = []
    sim_now = datetime(2026, 1, 1, 10, 0, 0)

    # Blue package 1: verifies primary -> other -> TARCAP/REFUELING -> ESCORT order
    strike = _make_fake_flight(FlightType.STRIKE, plan_log, "blue-strike")
    sead = _make_fake_flight(FlightType.SEAD, plan_log, "blue-sead")
    tarcap = _make_fake_flight(FlightType.TARCAP, plan_log, "blue-tarcap")
    refuel = _make_fake_flight(FlightType.REFUELING, plan_log, "blue-refuel")
    escort = _make_fake_flight(FlightType.ESCORT, plan_log, "blue-escort")
    custom = _make_fake_flight(FlightType.STRIKE, plan_log, "blue-custom", custom=True)
    rtb = _make_fake_flight(FlightType.STRIKE, plan_log, "blue-rtb", rtb=True)
    active = _make_fake_flight(FlightType.DEAD, plan_log, "blue-active", waiting=False)
    blue_pkg_main = _make_fake_package(
        [escort, tarcap, custom, rtb, active, refuel, sead, strike],
        primary=strike,
        auto_asap=True,
        name="Alpha",
    )

    # Blue package 2: fails on second flight -> must roll back entire package
    ok_f = _make_fake_flight(FlightType.STRIKE, plan_log, "blue-fail-primary")
    bad_f = _make_fake_flight(
        FlightType.ESCORT,
        plan_log,
        "blue-fail-escort",
        fail_with=PlanningError("no route"),
    )
    manual_tot = datetime(2026, 1, 1, 12, 30, 0)
    blue_pkg_fail = _make_fake_package(
        [ok_f, bad_f],
        primary=ok_f,
        auto_asap=False,
        tot=manual_tot,
        name="Bravo",
    )

    # Blue package 3: manual TOT preserved, auto_asap=False, all waiting
    manual_f = _make_fake_flight(
        FlightType.BAI,
        plan_log,
        "blue-manual",
        new_startup=datetime(2026, 1, 1, 10, 42, 0),
    )
    blue_pkg_manual = _make_fake_package(
        [manual_f],
        primary=manual_f,
        auto_asap=False,
        tot=manual_tot,
        name="Charlie",
    )

    # Red package: MUST remain untouched when recalculating Blue
    red_f = _make_fake_flight(FlightType.SEAD, plan_log, "red-sead")
    red_pkg = _make_fake_package([red_f], primary=red_f, auto_asap=False, name="Sam")

    blue_ato = SimpleNamespace(packages=[blue_pkg_main, blue_pkg_fail, blue_pkg_manual])
    red_ato = SimpleNamespace(packages=[red_pkg])

    threat_calls = 0
    unculled_calls = 0
    game = Game.__new__(Game)
    cast(Any, game).conditions = SimpleNamespace(start_time=sim_now)
    cast(Any, game).ato_for = lambda p: blue_ato if p.is_blue else red_ato

    def _compute_tz(_ev: Any) -> None:
        nonlocal threat_calls
        threat_calls += 1

    def _compute_uc(_ev: Any) -> None:
        nonlocal unculled_calls
        unculled_calls += 1

    cast(Any, game).compute_threat_zones = _compute_tz
    cast(Any, game).compute_unculled_zones = _compute_uc

    events = GameUpdateEvents()
    res = game.recalculate_packages(events, player=Player.BLUE, now=sim_now)

    assert isinstance(res, PackageRecalcResult)
    assert res.player is Player.BLUE
    assert threat_calls == 1
    assert unculled_calls == 1
    assert res.replanned_packages == 2
    assert res.replanned_flights == 6
    assert res.skipped_custom_flights == 1
    assert res.skipped_active_flights == 2
    assert len(res.failed_packages) == 1
    assert res.failed_packages[0][0] is blue_pkg_fail

    # Strict ordering on blue_pkg_main
    assert plan_log[:5] == [
        "blue-strike",
        "blue-sead",
        "blue-tarcap",
        "blue-refuel",
        "blue-escort",
    ]
    # Custom, RTB, active untouched
    assert custom._flight_plan_builder._flight_plan == "old-blue-custom"
    assert rtb._flight_plan_builder._flight_plan == "old-blue-rtb"
    assert active._flight_plan_builder._flight_plan == "old-blue-active"
    # Red package completely untouched
    assert "red-sead" not in plan_log
    assert red_f._flight_plan_builder._flight_plan == "old-red-sead"
    assert red_pkg.waypoints == "old-waypoints"
    # Failing package rolled back atomically
    assert blue_pkg_fail.waypoints == "old-waypoints"
    assert blue_pkg_fail.time_over_target == manual_tot
    assert ok_f._flight_plan_builder._flight_plan == "old-blue-fail-primary"
    assert bad_f._flight_plan_builder._flight_plan == "old-blue-fail-escort"
    assert ok_f.state.start_time == datetime(2026, 1, 1, 10, 0, 0)
    # Manual package TOT preserved, WaitingForStart start_time synced
    assert blue_pkg_manual.waypoints is None
    assert blue_pkg_manual.time_over_target == manual_tot
    assert manual_f.state.start_time == datetime(2026, 1, 1, 10, 42, 0)
    # All packages still present
    assert len(blue_ato.packages) == 3
    assert len(red_ato.packages) == 1
    # auto_asap NOT triggered on blue_pkg_main because it had an active flight
    assert blue_pkg_main.time_over_target == datetime(2026, 1, 1, 11, 0, 0)
    # Now recalculate RED and confirm ONLY Red runs
    plan_log.clear()
    res_red = game.recalculate_packages(events, player=Player.RED, now=sim_now)
    assert res_red.player is Player.RED
    assert res_red.replanned_packages == 1
    assert plan_log == ["red-sead"]
    assert red_f._flight_plan_builder._flight_plan == "new-red-sead"


def test_recalculate_packages_handles_flipped_friendly_target_and_mixed_custom_asap() -> (
    None
):
    plan_log: list[str] = []
    sim_now = datetime(2026, 1, 1, 10, 0, 0)
    orig_tot = datetime(2026, 1, 1, 11, 30, 0)

    # Offensive package whose target flipped friendly mid-turn: must preserve waypoints
    # and report as skipped/failed instead of crashing with AssertionError.
    flipped_f = _make_fake_flight(FlightType.STRIKE, plan_log, "flipped-strike")
    flipped_pkg = _make_fake_package(
        [flipped_f],
        primary=flipped_f,
        auto_asap=True,
        tot=orig_tot,
        name="Captured Base",
        friendly=True,
    )

    # Mixed package with waiting CustomBuilder flight + waiting normal flight and auto_asap=True:
    # must NOT shift package TOT out from under the skipped custom flight.
    custom_f = _make_fake_flight(
        FlightType.STRIKE, plan_log, "mixed-custom", waiting=True, custom=True
    )
    escort_f = _make_fake_flight(
        FlightType.ESCORT, plan_log, "mixed-escort", waiting=True
    )
    mixed_pkg = _make_fake_package(
        [custom_f, escort_f],
        primary=custom_f,
        auto_asap=True,
        tot=orig_tot,
        name="Mixed Target",
    )

    blue_ato = SimpleNamespace(packages=[flipped_pkg, mixed_pkg])
    red_ato = SimpleNamespace(packages=[])
    game = Game.__new__(Game)
    cast(Any, game).conditions = SimpleNamespace(start_time=sim_now)
    cast(Any, game).ato_for = lambda p: blue_ato if p.is_blue else red_ato
    cast(Any, game).compute_threat_zones = lambda _ev: None
    cast(Any, game).compute_unculled_zones = lambda _ev: None

    res = game.recalculate_packages(GameUpdateEvents(), player=Player.BLUE, now=sim_now)

    assert len(res.failed_packages) == 1
    assert res.failed_packages[0][0] is flipped_pkg
    assert flipped_pkg.waypoints == "old-waypoints"
    assert flipped_f._flight_plan_builder._flight_plan == "old-flipped-strike"
    assert "flipped-strike" not in plan_log

    assert res.replanned_packages == 1
    assert res.skipped_custom_flights == 1
    assert mixed_pkg.waypoints == "old-waypoints"
    assert mixed_pkg.time_over_target == orig_tot
    assert custom_f.state.start_time == datetime(2026, 1, 1, 10, 0, 0)
    assert escort_f._flight_plan_builder._flight_plan == "new-mixed-escort"


def test_ato_panel_recalculate_button_is_per_faction_and_preserves_state(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    EventStream.drain()

    if GameUpdateSignal.get_instance() is None:
        GameUpdateSignal()

    blue_pkg = _HashableFlight(
        package_description="Strike",
        target=SimpleNamespace(name="Blue Target"),
        custom_name="",
        flights=[],
        has_players=True,
        time_over_target=datetime(2026, 1, 1, 12, 0, 0),
        frequency=None,
    )
    red_pkg = _HashableFlight(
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

    recalc_calls: list[Player] = []

    def _recalc(
        events: Any,
        player: Player,
        now: Any = None,
        progress_callback: Any = None,
    ) -> PackageRecalcResult:
        recalc_calls.append(player)
        if progress_callback is not None:
            progress_callback("Done", 1, 1)
        return PackageRecalcResult(player, 1, 0, 0, 0, [])

    game_stub = SimpleNamespace(
        blue=SimpleNamespace(ato=blue_ato),
        red=SimpleNamespace(ato=red_ato),
        settings=SimpleNamespace(enable_enemy_buy_sell=False),
        theater=SimpleNamespace(control_points_for=lambda _p: [], terrain=Caucasus()),
        recalculate_packages=_recalc,
        compute_unculled_zones=lambda _ev: None,
    )
    sim_controller = SimpleNamespace(
        sim_update=MagicMock(),
        game_loop=None,
        current_time_in_sim_if_game_loaded=datetime(2026, 1, 1, 10, 0, 0),
    )
    gm = GameModel(cast(Any, game_stub), cast(Any, sim_controller))
    gm.transfer_model.sync_game_and_visibility = lambda: None  # type: ignore[method-assign]

    panel = QAirTaskingOrderPanel(gm)
    btn = panel.package_panel.recalculate_packages_button
    assert btn.isEnabled() is True
    assert btn.text() == "Recalculate Blue Packages"
    assert btn.property("style") == ""

    # Mark both factions dirty.
    gm.set_packages_recalc_dirty(True)
    assert btn.text() == "Recalculate Blue Packages (Pending)"
    assert btn.property("style") == "btn-warning"

    # Clicking while viewing Blue recalculates ONLY Blue and clears ONLY Blue.
    panel.package_panel.search_input.setText("Blue")
    btn.click()
    assert recalc_calls == [Player.BLUE]
    assert gm.is_packages_recalc_dirty(Player.BLUE) is False
    assert gm.is_packages_recalc_dirty(Player.RED) is True
    assert btn.text() == "Recalculate Blue Packages"
    assert btn.property("style") == ""
    assert blue_ato.packages == [blue_pkg]
    assert red_ato.packages == [red_pkg]
    assert panel.package_panel.search_input.text() == "Blue"

    # Toggle to Red ATO: button reflects Red's still-pending state.
    panel.red_ato_checkbox.setChecked(True)
    assert btn.text() == "Recalculate Red Packages (Pending)"
    assert btn.property("style") == "btn-warning"

    btn.click()
    assert recalc_calls == [Player.BLUE, Player.RED]
    assert gm.is_packages_recalc_dirty(Player.RED) is False
    assert btn.text() == "Recalculate Red Packages"
    assert btn.property("style") == ""
    assert blue_ato.packages == [blue_pkg]
    assert red_ato.packages == [red_pkg]

    # GameModel.set() clears both dirty flags.
    gm.set_packages_recalc_dirty(True)
    assert gm.is_packages_recalc_dirty(Player.BLUE) is True
    assert gm.is_packages_recalc_dirty(Player.RED) is True
    gm.set(cast(Any, game_stub))
    assert gm.is_packages_recalc_dirty(Player.BLUE) is False
    assert gm.is_packages_recalc_dirty(Player.RED) is False

    panel.deleteLater()
    app.processEvents()
    EventStream.drain()
    assert "AttributeError" not in capsys.readouterr().err
