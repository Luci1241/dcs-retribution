from types import SimpleNamespace
from typing import Any, cast

import pytest
from PySide6.QtWidgets import QApplication, QWidget
from dcs.mapping import Point

from game.ato.flighttype import FlightType
from game.theater.controlpoint import OffMapSpawn, Player
from game.theater.presetlocation import PresetLocation
from game.theater.theatergroundobject import (
    BuildingGroundObject,
    CarrierGroundObject,
    LhaGroundObject,
    MissileSiteGroundObject,
    CoastalSiteGroundObject,
    SamGroundObject,
    VehicleGroupGroundObject,
    EwrGroundObject,
    ShipGroundObject,
    IadsBuildingGroundObject,
)
from game.utils import Heading


@pytest.fixture
def test_mission_types_friendly(mocker: Any) -> None:
    """
    Test the mission types that can be planned against friendly Theater Ground Objects
    """
    # Set up dummy inputs
    dummy_location = PresetLocation(
        name="dummy_location", position=Point(0, 0, None), heading=Heading(0)  # type: ignore
    )
    dummy_control_point = OffMapSpawn(
        name="dummy_control_point",
        position=Point(0, 0, None),  # type: ignore
        theater=None,  # type: ignore
        starts_blue=Player.BLUE,
    )

    # Patch is_friendly as it's difficult to set up a proper ControlPoint
    mocker.patch("game.theater.controlpoint.OffMapSpawn.is_friendly", return_value=True)

    for ground_object_type in [
        CarrierGroundObject,
        LhaGroundObject,
        MissileSiteGroundObject,
        CoastalSiteGroundObject,
        SamGroundObject,
        VehicleGroupGroundObject,
        EwrGroundObject,
        ShipGroundObject,
    ]:
        ground_object = ground_object_type(
            name="test",
            location=dummy_location,
            control_point=dummy_control_point,
            task=None,
        )
        mission_types = list(ground_object.mission_types(for_player=Player.BLUE))
        assert mission_types == [FlightType.BARCAP]

    for ground_object_type in [BuildingGroundObject, IadsBuildingGroundObject]:
        ground_object = ground_object_type(
            name="test",
            category="ammo",
            location=dummy_location,
            control_point=dummy_control_point,
            task=None,
        )
        mission_types = list(ground_object.mission_types(for_player=Player.BLUE))
        assert mission_types == [FlightType.BARCAP]


@pytest.fixture
def test_mission_types_enemy(mocker: Any) -> None:
    """
    Test the mission types that can be planned against enemy Theater Ground Objects
    """
    # Set up dummy inputs
    dummy_location = PresetLocation(
        name="dummy_location", position=Point(0, 0, None), heading=Heading(0)  # type: ignore
    )
    dummy_control_point = OffMapSpawn(
        name="dummy_control_point",
        position=Point(0, 0, None),  # type: ignore
        theater=None,  # type: ignore
        starts_blue=Player.BLUE,
    )

    # Patch is_friendly as it's difficult to set up a proper ControlPoint
    mocker.patch(
        "game.theater.controlpoint.OffMapSpawn.is_friendly", return_value=False
    )

    building = BuildingGroundObject(
        name="test",
        category="ammo",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )
    mission_types = list(building.mission_types(for_player=Player.RED))
    assert len(mission_types) == 6
    assert FlightType.STRIKE in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SWEEP in mission_types

    iads_building = IadsBuildingGroundObject(
        name="test",
        category="ammo",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )
    mission_types = list(iads_building.mission_types(for_player=Player.RED))
    assert len(mission_types) == 7
    assert FlightType.STRIKE in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SWEEP in mission_types
    assert FlightType.DEAD in mission_types

    for ground_object_type in [
        CarrierGroundObject,
        LhaGroundObject,
        ShipGroundObject,
    ]:
        ground_object = ground_object_type(  # type: ignore
            name="test",
            location=dummy_location,
            control_point=dummy_control_point,
            task=None,
        )
        mission_types = list(ground_object.mission_types(for_player=Player.RED))
        assert len(mission_types) == 7
        assert FlightType.ANTISHIP in mission_types
        assert FlightType.STRIKE in mission_types
        assert FlightType.REFUELING in mission_types
        assert FlightType.ESCORT in mission_types
        assert FlightType.TARCAP in mission_types
        assert FlightType.SEAD_ESCORT in mission_types
        assert FlightType.SWEEP in mission_types

    sam = SamGroundObject(
        name="test",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )
    mission_types = list(sam.mission_types(for_player=Player.RED))
    assert len(mission_types) == 8
    assert FlightType.DEAD in mission_types
    assert FlightType.SEAD in mission_types
    assert FlightType.STRIKE in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SWEEP in mission_types

    ewr = EwrGroundObject(
        name="test",
        location=dummy_location,
        control_point=dummy_control_point,
    )
    mission_types = list(ewr.mission_types(for_player=Player.RED))
    assert len(mission_types) == 7
    assert FlightType.DEAD in mission_types
    assert FlightType.STRIKE in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SWEEP in mission_types

    for ground_object_type in [  # type: ignore
        CoastalSiteGroundObject,
        MissileSiteGroundObject,
    ]:
        ground_object = ground_object_type(  # type: ignore
            name="test",
            location=dummy_location,
            control_point=dummy_control_point,
        )
        mission_types = list(ground_object.mission_types(for_player=Player.RED))
        assert len(mission_types) == 7
        assert FlightType.BAI in mission_types
        assert FlightType.STRIKE in mission_types
        assert FlightType.REFUELING in mission_types
        assert FlightType.ESCORT in mission_types
        assert FlightType.TARCAP in mission_types
        assert FlightType.SEAD_ESCORT in mission_types
        assert FlightType.SWEEP in mission_types

    vehicles = VehicleGroupGroundObject(
        name="test",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )
    mission_types = list(vehicles.mission_types(for_player=Player.RED))
    assert len(mission_types) == 7
    assert FlightType.BAI in mission_types
    assert FlightType.STRIKE in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SWEEP in mission_types


def test_ship_ground_object_purchasable_after_turn_0() -> None:
    dummy_location = PresetLocation(
        name="ASP", position=Point(0, 0, None), heading=Heading(0)  # type: ignore
    )
    game_stub = SimpleNamespace(turn=0)
    cp = OffMapSpawn(
        name="dummy_cp",
        position=Point(0, 0, None),  # type: ignore
        theater=None,  # type: ignore
        starts_blue=Player.BLUE,
    )
    cp._coalition = SimpleNamespace(game=game_stub)  # type: ignore

    ship = ShipGroundObject(name="ASP", location=dummy_location, control_point=cp)
    carrier = CarrierGroundObject(name="CVN", location=dummy_location, control_point=cp)
    lha = LhaGroundObject(name="LHA", location=dummy_location, control_point=cp)

    assert ship.purchasable is True
    assert bool(carrier.purchasable) is True
    assert bool(lha.purchasable) is True

    cast(Any, game_stub).turn = 20
    assert ship.purchasable is True
    assert carrier.purchasable is False
    assert lha.purchasable is False


def test_ship_ground_object_buy_and_disband_ui(monkeypatch: pytest.MonkeyPatch) -> None:
    from PySide6.QtGui import QIcon, QPixmap
    from qt_ui.windows.groundobject import (
        QGroundObjectBuyMenu as buy_menu_mod,
        QGroundObjectMenu as menu_mod,
    )
    from qt_ui.windows.groundobject.QGroundObjectBuyMenu import QGroundObjectBuyMenu
    from qt_ui.windows.groundobject.QGroundObjectMenu import QGroundObjectMenu

    app = QApplication.instance() or QApplication([])
    assert app is not None
    monkeypatch.setitem(menu_mod.EVENT_ICONS, "capture", QIcon())
    monkeypatch.setitem(buy_menu_mod.EVENT_ICONS, "capture", QIcon())
    monkeypatch.setitem(menu_mod.ICONS, "heading", QPixmap(1, 1))
    monkeypatch.setitem(menu_mod.ICONS, "blue-sam", QPixmap(1, 1))

    class _StubBudgetBox(QWidget):
        def __init__(self, _game: Any) -> None:
            super().__init__()

        def setGame(self, _game: Any) -> None:
            pass

    budget_updates: list[Any] = []
    dirty_flags: list[bool] = []
    monkeypatch.setattr(menu_mod, "QBudgetBox", _StubBudgetBox)
    monkeypatch.setattr(
        menu_mod.GameUpdateSignal,
        "get_instance",
        lambda: SimpleNamespace(
            updateGame=lambda _g: None,
            updateBudget=lambda g: budget_updates.append(g),
        ),
    )

    dummy_location = PresetLocation(
        name="ASP", position=Point(0, 0, None), heading=Heading(0)  # type: ignore
    )
    threat_calls: list[Any] = []
    invalidated: list[bool] = []

    def _compute_threat_zones(events: Any) -> None:
        threat_calls.append(events)

    coalition = SimpleNamespace(
        player=Player.BLUE,
        budget=500,
        armed_forces=SimpleNamespace(groups_for_tasks=lambda _tasks: []),
    )
    game_stub = SimpleNamespace(
        turn=20,
        blue=coalition,
        settings=SimpleNamespace(enable_enemy_buy_sell=False),
        theater=SimpleNamespace(
            iads_network=SimpleNamespace(update_tgo=lambda _tgo, _ev: None),
            heading_to_conflict_from=lambda _pos: Heading(90),
        ),
        ato_for=lambda player: SimpleNamespace(packages=[]),
        compute_threat_zones=_compute_threat_zones,
    )
    coalition.game = game_stub

    cp = OffMapSpawn(
        name="Fleet",
        position=Point(0, 0, None),  # type: ignore
        theater=None,  # type: ignore
        starts_blue=Player.BLUE,
    )
    cp._coalition = coalition  # type: ignore

    ship = ShipGroundObject(name="ASP", location=dummy_location, control_point=cp)
    ship.target_position = Point(5000, 0, None)  # type: ignore
    fake_unit = SimpleNamespace(
        alive=True,
        repairable=True,
        is_static=False,
        display_name="0001 | Perry",
        unit_name="0001 | Perry",
        unit_type=SimpleNamespace(price=120),
    )
    ship.groups = [SimpleNamespace(units=[fake_unit])]  # type: ignore

    orig_invalidate = ship.invalidate_threat_poly

    def _track_invalidate() -> None:
        invalidated.append(True)
        orig_invalidate()

    ship.invalidate_threat_poly = _track_invalidate  # type: ignore

    gm = SimpleNamespace(
        game=game_stub,
        is_ownfor=True,
        set_packages_rebuild_dirty=lambda dirty, player=None: dirty_flags.append(dirty),
    )
    parent = QWidget()
    menu = QGroundObjectMenu(parent, ship, cp, cast(Any, gm))

    assert menu.show_buy_sell_actions is True
    sell_btn = cast(Any, menu).sell_all_button
    assert sell_btn is not None
    assert menu.actionLayout.indexOf(menu.buy_replace) >= 0
    assert menu.actionLayout.indexOf(sell_btn) >= 0

    menu.sell_all()
    assert coalition.budget == 620
    assert ship.groups == []
    assert cast(Any, ship).target_position is None
    assert len(invalidated) >= 1
    assert len(threat_calls) == 0
    assert len(budget_updates) == 1
    assert dirty_flags[-1] is True

    # Empty naval templates must not raise AttributeError.
    buy_menu = QGroundObjectBuyMenu(parent, ship, cast(Any, game_stub), 0)
    assert buy_menu.force_group_selector.count() == 0
    buy_menu.close()
    menu.close()
    parent.close()
