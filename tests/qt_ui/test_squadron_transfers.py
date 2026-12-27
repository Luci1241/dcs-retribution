from __future__ import annotations

import uuid
from contextlib import nullcontext
from datetime import datetime
from types import SimpleNamespace
from typing import Any, Optional, cast
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtWidgets import QApplication

from game.ato.airtaaskingorder import AirTaskingOrder
from game.ato.flightplans.custom import CustomFlightPlan
from game.ato.flighttype import FlightType
from game.ato.flightwaypointtype import FlightWaypointType
from game.settings import Settings
from game.sim.gameupdateevents import GameUpdateEvents
from game.squadrons.squadron import Squadron
from game.theater.player import Player
from qt_ui.models import (
    AtoModel,
    GameModel,
    PackageModel,
    SquadronTransferModel,
    TransferModel,
)
from qt_ui.windows.PendingTransfersDialog import (
    PendingTransfersDialog,
    SquadronTransferDelegate,
)


@pytest.fixture(scope="module")
def app() -> QApplication:
    existing = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing
    return QApplication([])


class _FakePoint:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y


class _FakeCp:
    def __init__(
        self,
        name: str,
        x: float,
        y: float,
        player: Player = Player.BLUE,
        parking: int = 20,
    ) -> None:
        self.name = name
        self.position = _FakePoint(x, y)
        self.captured = player
        self._parking = parking

    def unclaimed_parking(self, _parking_type: Any) -> int:
        return self._parking

    def can_operate(self, _aircraft: Any) -> bool:
        return True

    def is_friendly(self, player: Player) -> bool:
        return self.captured == player

    def __str__(self) -> str:
        return self.name


class _FakeWaypoint:
    def __init__(
        self,
        waypoint_type: FlightWaypointType,
        control_point: Optional[_FakeCp] = None,
        name: str = "LANDING",
        description: str = "Land",
        pretty_name: str = "Land",
    ) -> None:
        self.waypoint_type = waypoint_type
        self.control_point = control_point
        self.name = name
        self.alt = 0.0
        self.alt_type = "RADIO"
        self.description = description
        self.pretty_name = pretty_name
        self.position = (
            _FakePoint(control_point.position.x, control_point.position.y)
            if control_point is not None
            else _FakePoint(0.0, 0.0)
        )


class _FakeFlight:
    def __init__(
        self,
        squadron: Any,
        flight_type: FlightType,
        package: Any,
        *,
        cancelable: bool = True,
        is_custom: bool = False,
    ) -> None:
        self.id = uuid.uuid4()
        self.squadron = squadron
        self.flight_type = flight_type
        self.package = package
        self.frequency = None
        self.tacan = None
        self.state = SimpleNamespace(
            cancelable=cancelable,
            description="Waiting",
            is_waiting_for_start=False,
        )
        self.recreated = 0
        self.landing_wpt = _FakeWaypoint(
            FlightWaypointType.LANDING_POINT, squadron.arrival
        )
        if is_custom:
            fp = CustomFlightPlan.__new__(CustomFlightPlan)
            departure = _FakeWaypoint(FlightWaypointType.TAKEOFF, squadron.location)
            layout = SimpleNamespace(
                departure=departure,
                custom_waypoints=[self.landing_wpt],
                iter_waypoints=lambda: iter([departure, self.landing_wpt]),
            )
            cast(Any, fp).layout = layout
            self.flight_plan: Any = fp
        else:
            self.flight_plan = SimpleNamespace(waypoints=[self.landing_wpt])

    @property
    def departure(self) -> _FakeCp:
        return self.squadron.location

    @property
    def arrival(self) -> _FakeCp:
        return self.squadron.arrival

    def recreate_flight_plan(self) -> None:
        self.recreated += 1
        self.landing_wpt.control_point = self.squadron.arrival
        self.landing_wpt.position = _FakePoint(
            self.squadron.arrival.position.x,
            self.squadron.arrival.position.y,
        )

    def abort(self) -> None:
        self.aborted = True


class _FakePackage:
    def __init__(self, target: _FakeCp, flights: Optional[list[_FakeFlight]] = None):
        self.target = target
        self.flights: list[_FakeFlight] = list(flights or [])
        self.frequency = None
        self.package_description = "TEST"
        self.auto_asap = True

    @property
    def has_players(self) -> bool:
        return False

    def add_flight(self, flight: _FakeFlight) -> None:
        flight.package = self
        self.flights.append(flight)

    def remove_flight(self, flight: _FakeFlight) -> None:
        if flight in self.flights:
            self.flights.remove(flight)

    def set_tot_asap(self, _now: Any) -> None:
        pass


class _FakeSquadron:
    def __init__(
        self,
        name: str,
        location: _FakeCp,
        destination: Optional[_FakeCp],
        ato: AirTaskingOrder,
        player: Player = Player.BLUE,
        owned: int = 4,
    ) -> None:
        self.name = name
        self.nickname: Optional[str] = None
        self.location = location
        self.destination = destination
        self.player = player
        self.owned_aircraft = owned
        self.pending_deliveries = 0
        self.expected_size_next_turn = owned
        self.aircraft = SimpleNamespace(
            display_name="F-16CM Block 50",
            dcs_id="F-16C_50",
            helicopter=False,
            lha_capable=False,
            flyable=True,
        )
        self.settings = SimpleNamespace(ground_start_ai_planes=False)
        self.coalition = SimpleNamespace(
            ato=ato, game=SimpleNamespace(settings=self.settings)
        )
        self.replan_calls = 0

    def __str__(self) -> str:
        return self.name

    @property
    def arrival(self) -> _FakeCp:
        return self.location if self.destination is None else self.destination

    def can_cancel_relocation(self) -> Optional[str]:
        return Squadron.can_cancel_relocation(cast(Any, self))

    def has_ferry_flights(self) -> bool:
        return Squadron.has_ferry_flights(cast(Any, self))

    def has_non_cancelable_flights(self) -> bool:
        return Squadron.has_non_cancelable_flights(cast(Any, self))

    def cancel_ferry_flights(self) -> None:
        Squadron.cancel_ferry_flights(cast(Any, self))

    def replan_active_flights(self) -> list[Any]:
        return Squadron.replan_active_flights(cast(Any, self))

    def cancel_relocation(self) -> None:
        Squadron.cancel_relocation(cast(Any, self))
        self.replan_calls += 1


class _FakeSimController:
    def __init__(self) -> None:
        self.sim_update = _FakeSignal()
        self.game_loop = None
        self.current_time_in_sim = datetime(2026, 1, 1, 12, 0)

    def paused_sim(self) -> Any:
        return nullcontext()


class _FakeSignal:
    def __init__(self) -> None:
        self._slots: list[Any] = []

    def connect(self, slot: Any) -> None:
        self._slots.append(slot)

    def disconnect(self, slot: Any) -> None:
        if slot in self._slots:
            self._slots.remove(slot)

    def emit(self, *args: Any) -> None:
        for slot in list(self._slots):
            slot(*args)


def _make_world(
    *,
    enemy_buy_sell: bool = False,
    home_parking: int = 20,
    dest_parking: int = 20,
) -> tuple[Any, Any, _FakeCp, _FakeCp, AirTaskingOrder, AirTaskingOrder]:
    home = _FakeCp("Al Dhafra AFB", 0.0, 0.0, Player.BLUE, parking=home_parking)
    dest = _FakeCp("Kish Intl", 100.0, 200.0, Player.BLUE, parking=dest_parking)
    blue_ato = AirTaskingOrder()
    red_ato = AirTaskingOrder()
    blue_squadrons: list[_FakeSquadron] = []
    red_squadrons: list[_FakeSquadron] = []
    blue_air_wing = SimpleNamespace(iter_squadrons=lambda: iter(blue_squadrons), size=0)
    red_air_wing = SimpleNamespace(iter_squadrons=lambda: iter(red_squadrons), size=0)
    blue_coalition = SimpleNamespace(
        ato=blue_ato,
        air_wing=blue_air_wing,
        transfers=SimpleNamespace(pending_transfers=[]),
    )
    red_coalition = SimpleNamespace(
        ato=red_ato,
        air_wing=red_air_wing,
        transfers=SimpleNamespace(pending_transfers=[]),
    )
    settings = Settings()
    settings.enable_enemy_buy_sell = enemy_buy_sell

    def coalition_for(player: Player) -> Any:
        return blue_coalition if player.is_blue else red_coalition

    def air_wing_for(player: Player) -> Any:
        return blue_air_wing if player.is_blue else red_air_wing

    game = SimpleNamespace(
        settings=settings,
        blue=blue_coalition,
        red=red_coalition,
        coalition_for=coalition_for,
        air_wing_for=air_wing_for,
        compute_unculled_zones=lambda _events: None,
        blue_squadrons=blue_squadrons,
        red_squadrons=red_squadrons,
    )
    blue_coalition.game = game
    red_coalition.game = game
    sim = _FakeSimController()
    gm = SimpleNamespace(
        game=game,
        sim_controller=sim,
        release_freq=MagicMock(),
        release_tacan=MagicMock(),
    )
    gm.ato_model = AtoModel(cast(Any, gm), blue_ato)
    gm.red_ato_model = AtoModel(cast(Any, gm), red_ato)
    gm.ato_model_for = lambda p: gm.ato_model if p.is_blue else gm.red_ato_model
    gm.squadron_transfer_model = SquadronTransferModel(cast(Any, gm))
    gm.transfer_model = TransferModel(cast(Any, gm))
    return game, gm, home, dest, blue_ato, red_ato


def test_cancel_ferry_flights_keeps_unrelated_empty_package() -> None:
    game, _gm, home, dest, blue_ato, _red_ato = _make_world()
    sq = _FakeSquadron("77th FS", home, dest, blue_ato)
    unrelated_empty = _FakePackage(home, flights=[])
    ferry_pkg = _FakePackage(dest)
    ferry_flight = _FakeFlight(sq, FlightType.FERRY, ferry_pkg)
    ferry_pkg.add_flight(ferry_flight)
    blue_ato.add_package(cast(Any, unrelated_empty))
    blue_ato.add_package(cast(Any, ferry_pkg))

    sq.cancel_ferry_flights()

    assert unrelated_empty in blue_ato.packages
    assert ferry_pkg not in blue_ato.packages


def test_replan_active_flights_updates_standard_and_custom_skips_airborne(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "game.ato.flightplans.waypointbuilder.WaypointBuilder",
        lambda _fl: SimpleNamespace(
            land=lambda cp: _FakeWaypoint(FlightWaypointType.LANDING_POINT, cp)
        ),
    )
    game, _gm, home, dest, blue_ato, _red_ato = _make_world()
    sq = _FakeSquadron("77th FS", home, dest, blue_ato)
    combat_pkg = _FakePackage(dest)
    std_flight = _FakeFlight(sq, FlightType.DEAD, combat_pkg, cancelable=True)
    custom_flight = _FakeFlight(
        sq, FlightType.STRIKE, combat_pkg, cancelable=True, is_custom=True
    )
    airborne_flight = _FakeFlight(sq, FlightType.BARCAP, combat_pkg, cancelable=False)
    combat_pkg.add_flight(std_flight)
    combat_pkg.add_flight(custom_flight)
    combat_pkg.add_flight(airborne_flight)
    blue_ato.add_package(cast(Any, combat_pkg))

    sq.destination = None
    updated = sq.replan_active_flights()

    assert std_flight in updated
    assert custom_flight in updated
    assert airborne_flight not in updated
    assert std_flight.recreated == 1
    assert std_flight.landing_wpt.control_point is home
    assert custom_flight.recreated == 1
    assert custom_flight.landing_wpt.control_point is home
    assert airborne_flight.recreated == 0
    assert airborne_flight.landing_wpt.control_point is dest


def test_package_model_cancel_last_ferry_flight_cancels_relocation() -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world()
    sq = _FakeSquadron("77th FS", home, dest, blue_ato)
    game.blue_squadrons.append(sq)
    ferry_pkg = _FakePackage(dest)
    ferry1 = _FakeFlight(sq, FlightType.FERRY, ferry_pkg)
    ferry2 = _FakeFlight(sq, FlightType.FERRY, ferry_pkg)
    ferry_pkg.add_flight(ferry1)
    ferry_pkg.add_flight(ferry2)
    blue_ato.add_package(cast(Any, ferry_pkg))

    pkg_model = PackageModel(cast(Any, ferry_pkg), cast(Any, gm))
    pkg_model.cancel_or_abort_flight(cast(Any, ferry1))
    assert sq.destination is dest  # ferry2 still exists

    pkg_model.cancel_or_abort_flight(cast(Any, ferry2))
    assert sq.destination is None


def test_ato_model_cancel_ferry_package_and_blocked_parking() -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=0)
    sq = _FakeSquadron("77th FS", home, dest, blue_ato, owned=4)
    game.blue_squadrons.append(sq)
    ferry_pkg = _FakePackage(dest)
    ferry = _FakeFlight(sq, FlightType.FERRY, ferry_pkg)
    ferry_pkg.add_flight(ferry)
    blue_ato.add_package(cast(Any, ferry_pkg))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    gm.ato_model.cancel_or_abort_package(cast(Any, ferry_pkg))
    assert len(errors) == 1
    assert "Not enough parking" in errors[0]
    assert ferry_pkg in blue_ato.packages
    assert sq.destination is dest

    home._parking = 10
    gm.ato_model.cancel_or_abort_package(cast(Any, ferry_pkg))
    assert ferry_pkg not in blue_ato.packages
    assert sq.destination is None


def test_clear_all_cancels_orphan_relocation_and_replans_dead_flight() -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    sq = _FakeSquadron("77th FS", home, dest, blue_ato, owned=4)
    game.blue_squadrons.append(sq)
    dead_pkg = _FakePackage(dest)
    dead_flight = _FakeFlight(sq, FlightType.DEAD, dead_pkg, cancelable=True)
    dead_pkg.add_flight(dead_flight)
    blue_ato.add_package(cast(Any, dead_pkg))

    # No FERRY package remains, only a pending relocation order (matches Turn 26 save).
    gm.ato_model.cancel_or_abort_packages([], cancel_pending_relocations=True)
    assert sq.destination is None
    assert dead_flight.recreated == 1
    assert dead_flight.landing_wpt.control_point is home


def test_airborne_flight_blocks_relocation_cancel_on_all_paths() -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    sq = _FakeSquadron("77th FS", home, dest, blue_ato, owned=4)
    game.blue_squadrons.append(sq)

    combat_pkg = _FakePackage(dest)
    airborne = _FakeFlight(sq, FlightType.BARCAP, combat_pkg, cancelable=False)
    combat_pkg.add_flight(airborne)
    blue_ato.add_package(cast(Any, combat_pkg))

    ferry_pkg = _FakePackage(dest)
    ferry = _FakeFlight(sq, FlightType.FERRY, ferry_pkg, cancelable=True)
    ferry_pkg.add_flight(ferry)
    blue_ato.add_package(cast(Any, ferry_pkg))

    ato_errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(ato_errors.append)
    transfer_errors: list[str] = []
    gm.squadron_transfer_model.cancel_failed.connect(transfer_errors.append)

    pkg_model = PackageModel(cast(Any, ferry_pkg), cast(Any, gm))
    pkg_model.cancel_or_abort_flight(cast(Any, ferry))
    assert sq.destination is dest
    assert ferry in ferry_pkg.flights
    assert len(ato_errors) == 1

    gm.ato_model.cancel_or_abort_package(cast(Any, ferry_pkg))
    assert sq.destination is dest
    assert ferry_pkg in blue_ato.packages
    assert len(ato_errors) == 2

    assert gm.squadron_transfer_model.cancel_transfer(cast(Any, sq)) is False
    assert sq.destination is dest
    assert len(transfer_errors) == 1


def test_clear_all_deletes_cancelable_ferry_when_other_ferry_is_airborne() -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=0)
    sq = _FakeSquadron("77th FS", home, dest, blue_ato, owned=4)
    game.blue_squadrons.append(sq)

    pkg_cancelable = _FakePackage(dest)
    pkg_cancelable.add_flight(
        _FakeFlight(sq, FlightType.FERRY, pkg_cancelable, cancelable=True)
    )
    pkg_airborne = _FakePackage(dest)
    pkg_airborne.add_flight(
        _FakeFlight(sq, FlightType.FERRY, pkg_airborne, cancelable=False)
    )
    blue_ato.add_package(cast(Any, pkg_cancelable))
    blue_ato.add_package(cast(Any, pkg_airborne))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    gm.ato_model.cancel_or_abort_packages(
        [cast(Any, pkg_cancelable), cast(Any, pkg_airborne)],
        cancel_pending_relocations=True,
    )
    assert pkg_cancelable not in blue_ato.packages
    assert sq.destination is dest  # airborne ferry still exists
    assert errors == []


def test_clear_all_multi_squadron_pure_ferry_respects_parking() -> None:
    home_full = _FakeCp("Full Base", 0.0, 0.0, Player.BLUE, parking=0)
    home_ok = _FakeCp("Open Base", 10.0, 0.0, Player.BLUE, parking=20)
    game, gm, _home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    sq_full = _FakeSquadron("Sq Full", home_full, dest, blue_ato, owned=4)
    sq_ok = _FakeSquadron("Sq Ok", home_ok, dest, blue_ato, owned=4)
    game.blue_squadrons.extend([sq_full, sq_ok])

    multi_pkg = _FakePackage(dest)
    multi_pkg.add_flight(_FakeFlight(sq_full, FlightType.FERRY, multi_pkg))
    multi_pkg.add_flight(_FakeFlight(sq_ok, FlightType.FERRY, multi_pkg))
    blue_ato.add_package(cast(Any, multi_pkg))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    gm.ato_model.cancel_or_abort_packages([cast(Any, multi_pkg)])
    assert multi_pkg in blue_ato.packages
    assert sq_full.destination is dest
    assert sq_ok.destination is dest
    assert len(errors) == 1
    assert "Not enough parking" in errors[0]


def test_clear_all_fixed_point_cancels_when_parking_freed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=0)
    sq1 = _FakeSquadron("Sq1", home, dest, blue_ato, owned=4)
    sq2 = _FakeSquadron("Sq2", home, dest, blue_ato, owned=4)
    game.blue_squadrons.extend([sq1, sq2])

    pkg1 = _FakePackage(dest)
    pkg1.add_flight(_FakeFlight(sq1, FlightType.FERRY, pkg1))
    pkg2 = _FakePackage(dest)
    pkg2.add_flight(_FakeFlight(sq2, FlightType.FERRY, pkg2))
    blue_ato.add_package(cast(Any, pkg1))
    blue_ato.add_package(cast(Any, pkg2))

    # Sq1 is allowed, and cancelling Sq1 frees parking for Sq2.
    def _sq1_can_cancel(self: _FakeSquadron) -> Optional[str]:
        return None

    def _sq1_cancel(self: _FakeSquadron) -> None:
        self.destination = None
        self.cancel_ferry_flights()
        home._parking = 10

    monkeypatch.setattr(sq1, "can_cancel_relocation", lambda: _sq1_can_cancel(sq1))
    monkeypatch.setattr(sq1, "cancel_relocation", lambda: _sq1_cancel(sq1))

    gm.ato_model.cancel_or_abort_packages(
        [cast(Any, pkg1), cast(Any, pkg2)], cancel_pending_relocations=True
    )
    assert sq1.destination is None
    assert sq2.destination is None
    assert not blue_ato.packages


def test_squadron_transfer_model_visibility_and_dialog(
    app: QApplication, capsys: pytest.CaptureFixture[str]
) -> None:
    game, gm, home, dest, blue_ato, red_ato = _make_world(enemy_buy_sell=False)
    blue_sq = _FakeSquadron("77th FS", home, dest, blue_ato, Player.BLUE)
    red_sq = _FakeSquadron("Red 1", home, dest, red_ato, Player.RED)
    game.blue_squadrons.append(blue_sq)
    game.red_squadrons.append(red_sq)
    gm.squadron_transfer_model.sync_game_and_visibility()

    assert gm.squadron_transfer_model.rowCount() == 1
    assert (
        gm.squadron_transfer_model.squadron_at_index(
            gm.squadron_transfer_model.index(0, 0)
        )
        is blue_sq
    )

    auth_errors: list[str] = []
    gm.squadron_transfer_model.authorization_failed.connect(auth_errors.append)
    assert gm.squadron_transfer_model.cancel_transfer(cast(Any, red_sq)) is False
    assert len(auth_errors) == 1

    delegate = SquadronTransferDelegate(gm.squadron_transfer_model)
    idx0 = gm.squadron_transfer_model.index(0, 0)
    assert "77th FS" in delegate.text_for(idx0, 0, 0)
    assert "Al Dhafra AFB to Kish Intl" in delegate.text_for(idx0, 1, 0)
    assert "No ferry flight" in delegate.text_for(idx0, 1, 1)

    game.settings.enable_enemy_buy_sell = True
    gm.squadron_transfer_model.sync_game_and_visibility()
    assert gm.squadron_transfer_model.rowCount() == 2

    dlg = PendingTransfersDialog(cast(Any, gm))
    assert dlg.squadron_transfer_list.model().rowCount() == 2
    assert dlg.cancel_squadron_button.isEnabled()
    dlg.close()

    # After close, emitting signals must not invoke disconnected slots or raise.
    gm.squadron_transfer_model.refresh()
    gm.squadron_transfer_model.authorization_failed.emit("should be ignored")
    gm.squadron_transfer_model.cancel_failed.emit("should be ignored")
    err_out = capsys.readouterr().err
    assert "AttributeError" not in err_out
    assert "RuntimeError" not in err_out


class _SharedOriginCp(_FakeCp):
    """Control point whose unclaimed parking reflects live squadron destinations."""

    def __init__(self, name: str, total_parking: int) -> None:
        super().__init__(name, 0.0, 0.0, Player.BLUE, parking=total_parking)
        self.total_parking = total_parking
        self.squadrons: list[_FakeSquadron] = []

    def unclaimed_parking(self, _parking_type: Any) -> int:
        used = sum(sq.owned_aircraft for sq in self.squadrons if sq.destination is None)
        return self.total_parking - used


def test_shared_origin_parking_contention_never_orphans_relocation() -> None:
    origin = _SharedOriginCp("Shared Base", total_parking=6)
    game, gm, _home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    sq1 = _FakeSquadron("Sq1", origin, dest, blue_ato, owned=4)
    sq2 = _FakeSquadron("Sq2", origin, dest, blue_ato, owned=4)
    origin.squadrons.extend([sq1, sq2])
    game.blue_squadrons.extend([sq1, sq2])

    # Scenario A: two separate pure-FERRY packages sharing origin (6 slots, 4+4 needed)
    pkg1 = _FakePackage(dest)
    pkg1.add_flight(_FakeFlight(sq1, FlightType.FERRY, pkg1))
    pkg2 = _FakePackage(dest)
    pkg2.add_flight(_FakeFlight(sq2, FlightType.FERRY, pkg2))
    blue_ato.add_package(cast(Any, pkg1))
    blue_ato.add_package(cast(Any, pkg2))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    gm.ato_model.cancel_or_abort_packages(
        [cast(Any, pkg1), cast(Any, pkg2)], cancel_pending_relocations=True
    )
    # Exactly one cancels; the other keeps BOTH its destination and its FERRY package.
    assert sq1.destination is None
    assert pkg1 not in blue_ato.packages
    assert sq2.destination is dest
    assert pkg2 in blue_ato.packages
    assert len(errors) == 1

    # Scenario B: single multi-squadron pure-FERRY package sharing origin
    sq1.destination = dest
    blue_ato.clear()
    errors.clear()
    multi = _FakePackage(dest)
    multi.add_flight(_FakeFlight(sq1, FlightType.FERRY, multi))
    multi.add_flight(_FakeFlight(sq2, FlightType.FERRY, multi))
    blue_ato.add_package(cast(Any, multi))

    gm.ato_model.cancel_or_abort_package(cast(Any, multi))
    assert multi in blue_ato.packages
    assert sq1.destination is dest
    assert sq2.destination is dest
    assert len(errors) == 1


def test_mixed_ferry_package_never_orphans_relocation() -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=0)
    sq = _FakeSquadron("77th FS", home, dest, blue_ato, owned=4)
    game.blue_squadrons.append(sq)

    mixed = _FakePackage(dest)
    ferry = _FakeFlight(sq, FlightType.FERRY, mixed, cancelable=True)
    aewc = _FakeFlight(sq, FlightType.AEWC, mixed, cancelable=True)
    mixed.add_flight(ferry)
    mixed.add_flight(aewc)
    blue_ato.add_package(cast(Any, mixed))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    gm.ato_model.cancel_or_abort_package(cast(Any, mixed))
    assert sq.destination is dest
    assert ferry in mixed.flights
    assert aewc not in mixed.flights
    assert mixed in blue_ato.packages
    assert len(errors) == 1

    # Same invariant via bulk cancel_or_abort_packages
    errors.clear()
    aewc2 = _FakeFlight(sq, FlightType.AEWC, mixed, cancelable=True)
    mixed.add_flight(aewc2)
    gm.ato_model.cancel_or_abort_packages([cast(Any, mixed)])
    assert sq.destination is dest
    assert ferry in mixed.flights
    assert aewc2 not in mixed.flights
    assert mixed in blue_ato.packages
    assert len(errors) == 1


def test_plan_relocation_blocked_by_non_cancelable_flight() -> None:
    game, _gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    new_dest = _FakeCp("Bandar Abbas", 200.0, 200.0, Player.BLUE, parking=20)
    sq = _FakeSquadron("77th FS", home, dest, blue_ato, owned=4)
    ferry_pkg = _FakePackage(dest)
    airborne = _FakeFlight(sq, FlightType.FERRY, ferry_pkg, cancelable=False)
    ferry_pkg.add_flight(airborne)
    blue_ato.add_package(cast(Any, ferry_pkg))

    with pytest.raises(RuntimeError, match="already airborne"):
        Squadron.plan_relocation(cast(Any, sq), cast(Any, new_dest), datetime.now())

    # cancel_ferry_flights also refuses to remove non-cancelable flights
    sq.cancel_ferry_flights()
    assert airborne in ferry_pkg.flights


def test_squadron_transfer_model_comms_release_blue_only() -> None:
    game, gm, home, dest, blue_ato, red_ato = _make_world(enemy_buy_sell=True)
    blue_sq = _FakeSquadron("77th FS", home, dest, blue_ato, Player.BLUE)
    red_sq = _FakeSquadron("Red 1", home, dest, red_ato, Player.RED)
    game.blue_squadrons.append(blue_sq)
    game.red_squadrons.append(red_sq)

    b_pkg = _FakePackage(dest)
    b_pkg.frequency = cast(Any, "B_PKG_FREQ")
    b_fl = _FakeFlight(blue_sq, FlightType.FERRY, b_pkg)
    b_fl.frequency = cast(Any, "B_FL_FREQ")
    b_fl.tacan = cast(Any, "B_TCN")
    b_pkg.add_flight(b_fl)
    blue_ato.add_package(cast(Any, b_pkg))

    r_pkg = _FakePackage(dest)
    r_pkg.frequency = cast(Any, "R_PKG_FREQ")
    r_fl = _FakeFlight(red_sq, FlightType.FERRY, r_pkg)
    r_fl.frequency = cast(Any, "R_FL_FREQ")
    r_fl.tacan = cast(Any, "R_TCN")
    r_pkg.add_flight(r_fl)
    red_ato.add_package(cast(Any, r_pkg))

    gm.squadron_transfer_model.sync_game_and_visibility()

    assert gm.squadron_transfer_model.cancel_transfer(cast(Any, blue_sq)) is True
    gm.release_freq.assert_any_call("B_FL_FREQ")
    gm.release_freq.assert_any_call("B_PKG_FREQ")
    gm.release_tacan.assert_any_call("B_TCN")

    gm.release_freq.reset_mock()
    gm.release_tacan.reset_mock()
    assert gm.squadron_transfer_model.cancel_transfer(cast(Any, red_sq)) is True
    gm.release_freq.assert_not_called()
    gm.release_tacan.assert_not_called()


def test_abort_non_cancelable_flight_does_not_raise() -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world()
    sq = _FakeSquadron("77th FS", home, dest, blue_ato)
    pkg = _FakePackage(dest)
    airborne = _FakeFlight(sq, FlightType.DEAD, pkg, cancelable=False)
    pkg.add_flight(airborne)
    blue_ato.add_package(cast(Any, pkg))

    pkg_model = PackageModel(cast(Any, pkg), cast(Any, gm))
    pkg_model.cancel_or_abort_flight(cast(Any, airborne))
    assert getattr(airborne, "aborted", False) is True


def test_shared_origin_parking_contention_mixed_packages() -> None:
    origin = _SharedOriginCp("Shared Base", total_parking=6)
    game, gm, _home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    sq1 = _FakeSquadron("Sq1", origin, dest, blue_ato, owned=4)
    sq2 = _FakeSquadron("Sq2", origin, dest, blue_ato, owned=4)
    origin.squadrons.extend([sq1, sq2])
    game.blue_squadrons.extend([sq1, sq2])

    # Single mixed package with two relocating squadrons sharing 6 slots
    mixed = _FakePackage(dest)
    f1 = _FakeFlight(sq1, FlightType.FERRY, mixed, cancelable=True)
    f2 = _FakeFlight(sq2, FlightType.FERRY, mixed, cancelable=True)
    aewc = _FakeFlight(sq1, FlightType.AEWC, mixed, cancelable=True)
    mixed.add_flight(f1)
    mixed.add_flight(f2)
    mixed.add_flight(aewc)
    blue_ato.add_package(cast(Any, mixed))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    gm.ato_model.cancel_or_abort_package(cast(Any, mixed))
    assert sq1.destination is None
    assert f1 not in mixed.flights
    assert sq2.destination is dest
    assert f2 in mixed.flights
    assert aewc not in mixed.flights
    assert len(errors) == 1

    # Bulk mixed packages sharing 6 slots
    sq1.destination = dest
    blue_ato.clear()
    errors.clear()
    mix1 = _FakePackage(dest)
    mf1 = _FakeFlight(sq1, FlightType.FERRY, mix1, cancelable=True)
    mix1.add_flight(mf1)
    mix1.add_flight(_FakeFlight(sq1, FlightType.AEWC, mix1, cancelable=True))
    mix2 = _FakePackage(dest)
    mf2 = _FakeFlight(sq2, FlightType.FERRY, mix2, cancelable=True)
    mix2.add_flight(mf2)
    mix2.add_flight(_FakeFlight(sq2, FlightType.AEWC, mix2, cancelable=True))
    blue_ato.add_package(cast(Any, mix1))
    blue_ato.add_package(cast(Any, mix2))

    gm.ato_model.cancel_or_abort_packages(
        [cast(Any, mix1), cast(Any, mix2)], cancel_pending_relocations=True
    )
    assert cast(Any, sq1).destination is None
    assert mf1 not in mix1.flights
    assert cast(Any, sq2).destination is dest
    assert mf2 in mix2.flights
    assert len(errors) == 1


def test_replan_active_flights_orders_escorts_last() -> None:
    game, _gm, home, dest, blue_ato, _red_ato = _make_world()
    sq = _FakeSquadron("77th FS", home, dest, blue_ato)
    pkg = _FakePackage(dest)
    order: list[FlightType] = []

    escort = _FakeFlight(sq, FlightType.ESCORT, pkg, cancelable=True)
    transport = _FakeFlight(sq, FlightType.TRANSPORT, pkg, cancelable=True)
    escort.recreate_flight_plan = lambda: order.append(FlightType.ESCORT)  # type: ignore[method-assign]
    transport.recreate_flight_plan = lambda: order.append(FlightType.TRANSPORT)  # type: ignore[method-assign]
    pkg.add_flight(escort)
    pkg.add_flight(transport)
    blue_ato.add_package(cast(Any, pkg))

    sq.destination = None
    sq.replan_active_flights()
    assert order == [FlightType.TRANSPORT, FlightType.ESCORT]


def test_mixed_plus_blocked_pure_ferry_keeps_both_ferry_flights() -> None:
    origin = _SharedOriginCp("Shared Base", total_parking=6)
    game, gm, _home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    sq1 = _FakeSquadron("Sq1", origin, dest, blue_ato, owned=4)
    sq2 = _FakeSquadron("Sq2", origin, dest, blue_ato, owned=4)
    origin.squadrons.extend([sq1, sq2])
    game.blue_squadrons.extend([sq1, sq2])

    mix1 = _FakePackage(dest)
    mf1 = _FakeFlight(sq1, FlightType.FERRY, mix1, cancelable=True)
    aewc = _FakeFlight(sq1, FlightType.AEWC, mix1, cancelable=True)
    mix1.add_flight(mf1)
    mix1.add_flight(aewc)

    pure1 = _FakePackage(dest)
    pure1.add_flight(_FakeFlight(sq1, FlightType.FERRY, pure1, cancelable=True))
    pure1.add_flight(_FakeFlight(sq2, FlightType.FERRY, pure1, cancelable=True))

    blue_ato.add_package(cast(Any, mix1))
    blue_ato.add_package(cast(Any, pure1))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    gm.ato_model.cancel_or_abort_packages(
        [cast(Any, mix1), cast(Any, pure1)], cancel_pending_relocations=True
    )
    assert mf1 in mix1.flights
    assert aewc not in mix1.flights
    assert pure1 in blue_ato.packages
    assert sq1.destination is dest
    assert sq2.destination is dest
    assert len(errors) == 1


def test_mixed_plus_unblocked_pure_ferry_cancels_relocation_cleanly() -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    sq1 = _FakeSquadron("Sq1", home, dest, blue_ato, owned=4)
    game.blue_squadrons.append(sq1)

    mix1 = _FakePackage(dest)
    mf1 = _FakeFlight(sq1, FlightType.FERRY, mix1, cancelable=True)
    aewc = _FakeFlight(sq1, FlightType.AEWC, mix1, cancelable=True)
    mix1.add_flight(mf1)
    mix1.add_flight(aewc)

    pure1 = _FakePackage(dest)
    pure1.add_flight(_FakeFlight(sq1, FlightType.FERRY, pure1, cancelable=True))

    blue_ato.add_package(cast(Any, mix1))
    blue_ato.add_package(cast(Any, pure1))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    gm.ato_model.cancel_or_abort_packages(
        [cast(Any, mix1), cast(Any, pure1)], cancel_pending_relocations=True
    )
    assert mix1 not in blue_ato.packages
    assert pure1 not in blue_ato.packages
    assert sq1.destination is None
    assert errors == []


def test_cancel_package_with_non_cancelable_sibling_ferry_has_no_error() -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    sq = _FakeSquadron("77th FS", home, dest, blue_ato, owned=6)
    game.blue_squadrons.append(sq)

    pkg = _FakePackage(dest)
    ferry1 = _FakeFlight(sq, FlightType.FERRY, pkg, cancelable=False)
    ferry2 = _FakeFlight(sq, FlightType.FERRY, pkg, cancelable=True)
    pkg.add_flight(ferry1)
    pkg.add_flight(ferry2)
    blue_ato.add_package(cast(Any, pkg))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    gm.ato_model.cancel_or_abort_package(cast(Any, pkg))
    assert ferry2 not in pkg.flights
    assert getattr(ferry1, "aborted", False) is True
    assert sq.destination is dest
    assert errors == []


@pytest.mark.parametrize("retained_kind", ["unselected", "airborne"])
def test_mixed_plus_pure_ferry_with_retained_ferry_deletes_cancelable_mixed(
    retained_kind: str,
) -> None:
    game, gm, home, dest, blue_ato, _red_ato = _make_world(home_parking=20)
    sq = _FakeSquadron("Sq1", home, dest, blue_ato, owned=6)
    game.blue_squadrons.append(sq)

    mix1 = _FakePackage(dest)
    mf1 = _FakeFlight(sq, FlightType.FERRY, mix1, cancelable=True)
    aewc = _FakeFlight(sq, FlightType.AEWC, mix1, cancelable=True)
    mix1.add_flight(mf1)
    mix1.add_flight(aewc)

    pure1 = _FakePackage(dest)
    pure1.add_flight(_FakeFlight(sq, FlightType.FERRY, pure1, cancelable=True))

    retained_pkg = _FakePackage(dest)
    retained_ferry = _FakeFlight(
        sq, FlightType.FERRY, retained_pkg, cancelable=(retained_kind == "unselected")
    )
    retained_pkg.add_flight(retained_ferry)

    blue_ato.add_package(cast(Any, mix1))
    blue_ato.add_package(cast(Any, pure1))
    blue_ato.add_package(cast(Any, retained_pkg))

    errors: list[str] = []
    gm.ato_model.relocation_cancel_failed.connect(errors.append)

    selected = [cast(Any, mix1), cast(Any, pure1)]
    if retained_kind == "airborne":
        selected.append(cast(Any, retained_pkg))
    gm.ato_model.cancel_or_abort_packages(
        selected, cancel_pending_relocations=(retained_kind == "airborne")
    )

    assert mix1 not in blue_ato.packages
    assert pure1 not in blue_ato.packages
    assert retained_pkg in blue_ato.packages
    assert sq.destination is dest
    assert errors == []
