from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QCheckBox, QWidget
from dcs import Mission, Point
from dcs.cloud_presets import CLOUD_PRESETS
from dcs.point import MovingPoint
from dcs.task import AttackGroup, ControlledTask, WeaponType as DcsWeaponType
from dcs.terrain import Caucasus
from dcs.triggers import TriggerStart
from dcs.unitgroup import FlyingGroup

from game.ato.flightstate import InFlight
from game.ato.flightwaypoint import FlightWaypoint
from game.ato.flightwaypointtype import FlightWaypointType
from game.game import TurnState
from game.missiongenerator.aircraft.waypoints.refuel import RefuelPointBuilder
from game.missiongenerator.aircraft.waypoints.seadingress import (
    MAX_DECOY_ALTITUDE_METERS,
    SeadIngressBuilder,
)
from game.missiongenerator.aircraft.waypoints.strikeingress import StrikeIngressBuilder
from game.missiongenerator.aircraft.waypoints.waypointgenerator import (
    WaypointGenerator,
)
from game.missiongenerator.environmentgenerator import EnvironmentGenerator
from game.missiongenerator.luagenerator import LuaGenerator
from game.missiongenerator.missiondata import MissionData, TankerInfo
from game.missiongenerator.triggergenerator import TriggerGenerator
from game.plugins import LuaPluginManager
from game.radio.radios import MHz
from game.radio.tacan import TacanBand, TacanChannel
from game.settings import BooleanOption, Settings
from game.theater import ConflictTheater, OffMapSpawn, Player
from game.theater.controlpoint import Airfield, PresetLocation
from game.theater.theatergroup import SceneryUnit
from game.theater.theatergroundobject import BuildingGroundObject, SamGroundObject
from game.utils import Heading, feet, meters
from game.weather.fog import Fog
from pydcs_extensions.bandit_clouds.bandit_clouds import BANDIT_CLOUDS, BanditClouds
from qt_ui.windows import QLiberationWindow as lib_win_mod
from qt_ui.windows.groundobject import QGroundObjectMenu as menu_mod
from qt_ui.windows.settings import QSettingsWindow as settings_win_mod


def test_refuel_predicates_start_below_threshold_and_nil_guard() -> None:
    group: FlyingGroup[Any] = FlyingGroup(1, name="Viper 1-1")
    wp = MovingPoint(Point(0, 0, Caucasus()))
    flight = MagicMock()
    flight.flight_plan.waypoints = []
    builder = RefuelPointBuilder(
        MagicMock(), group, flight, MagicMock(), datetime(2024, 1, 1), MissionData()
    )
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(RefuelPointBuilder, "ai_despawn", lambda *a, **kw: False)
        builder.add_tasks(wp)

    task = wp.tasks[0]
    assert isinstance(task, ControlledTask)
    start_lua = task.params["condition"]["condition"]
    stop_lua = task.params["stopCondition"]["condition"]
    assert "if not grp then return false end" in start_lua
    assert "Unit.getFuel(unitObject) < 0.2" in start_lua
    assert "return true" in start_lua
    assert "if not grp then return true end" in stop_lua
    assert "Unit.getFuel(unitObject) < 0.5" in stop_lua
    assert "return false" in stop_lua


def test_environment_generator_enables_fog_when_manual_fog_set() -> None:
    mission = Mission(Caucasus())
    mission.weather.enable_fog = False
    conditions = MagicMock()
    conditions.weather.fog = Fog(visibility=meters(1500), thickness=300)
    gen = EnvironmentGenerator(mission, conditions, datetime(2024, 1, 1), False)
    gen.set_fog(conditions.weather.fog)
    assert mission.weather.enable_fog is True
    assert mission.weather.fog_visibility == 1500
    assert mission.weather.fog_thickness == 300

    mission2 = Mission(Caucasus())
    mission2.weather.enable_fog = False
    gen2 = EnvironmentGenerator(mission2, conditions, datetime(2024, 1, 1), False)
    gen2.set_fog(None)
    assert mission2.weather.enable_fog is False


def test_sead_ingress_clamps_decoy_altitude_to_35000_ft() -> None:
    mission = Mission(Caucasus())
    tgo = MagicMock(spec=BuildingGroundObject)
    fake_group = SimpleNamespace(group_name="SAM-1")
    tgo.groups = [fake_group]
    tgo.position = Point(10000, 10000, mission.terrain)

    miz_group = SimpleNamespace(id=42)
    cast(Any, mission).find_group = lambda name: miz_group

    flight = MagicMock()
    flight.package = SimpleNamespace(target=tgo)
    group: FlyingGroup[Any] = FlyingGroup(1, name="Weasel 1-1")
    wp = MovingPoint(Point(0, 0, mission.terrain))
    wp.alt = int(feet(30000).meters)  # * 1.5 = 45,000 ft > 35,000 ft cap

    builder = SeadIngressBuilder(
        MagicMock(targets=[]),
        group,
        flight,
        mission,
        datetime(2024, 1, 1),
        MissionData(),
    )
    cast(Any, builder).register_special_strike_points = lambda *a, **kw: None
    cast(Any, builder).register_special_ingress_points = lambda *a, **kw: None
    builder.add_tasks(wp)

    decoy_tasks = [
        t
        for t in wp.tasks
        if isinstance(t, AttackGroup)
        and t.params.get("weaponType") == DcsWeaponType.Decoy.value
    ]
    assert len(decoy_tasks) == 1
    assert decoy_tasks[0].params["altitude"] == MAX_DECOY_ALTITUDE_METERS
    assert decoy_tasks[0].params["altitude"] == round(feet(35000).meters)


def test_trigger_generator_keeps_non_theater_airfields_dry() -> None:
    mission = Mission(Caucasus())
    airports = list(mission.terrain.airport_list())
    theater_airport = airports[0]
    non_theater_airport = airports[1]
    cp = Airfield(
        theater_airport,
        theater=cast(Any, None),
        starting_coalition=Player.BLUE,
    )
    cp._coalition = cast(Any, SimpleNamespace(player=Player.BLUE))
    game = SimpleNamespace(theater=SimpleNamespace(controlpoints=[cp]))
    gen = TriggerGenerator(mission, cast(Any, game))
    gen._set_allegiances("blue", "red")

    assert non_theater_airport.unlimited_fuel is False
    assert non_theater_airport.unlimited_munitions is False
    assert non_theater_airport.unlimited_aircrafts is False


def test_mission_data_tanker_for_group_resolves_explicit_group() -> None:
    now = datetime(2024, 1, 1)
    first = TankerInfo(
        group_name="Shell 1",
        callsign="Shell 1",
        freq=MHz(251),
        blue=Player.BLUE,
        variant="KC-135",
        tacan=TacanChannel(10, TacanBand.Y),
        start_time=now,
        end_time=now + timedelta(hours=1),
    )
    second = TankerInfo(
        group_name="Texaco 1",
        callsign="Texaco 1",
        freq=MHz(252),
        blue=Player.BLUE,
        variant="KC-135MPRS",
        tacan=TacanChannel(20, TacanBand.Y),
        start_time=now,
        end_time=now + timedelta(hours=1),
    )
    md = MissionData(tankers=[first, second])
    assert md.tanker_for_group("Shell 1") is first
    assert md.tanker_for_group("Texaco 1") is second
    assert md.tanker_for_group("Missing") is None


def test_strike_ingress_special_wpts_flag_is_per_instance() -> None:
    a = StrikeIngressBuilder(
        MagicMock(),
        FlyingGroup(1, "A"),
        MagicMock(),
        Mission(),
        datetime(2024, 1, 1),
        MissionData(),
    )
    b = StrikeIngressBuilder(
        MagicMock(),
        FlyingGroup(2, "B"),
        MagicMock(),
        Mission(),
        datetime(2024, 1, 1),
        MissionData(),
    )
    a._special_wpts_injected = True
    assert b._special_wpts_injected is False


def test_on_end_game_uses_actual_state(monkeypatch: pytest.MonkeyPatch) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    captured: list[tuple[str, str]] = []

    def _fake_info(_parent: Any, title: str, text: str, *_args: Any) -> Any:
        captured.append((title, text))
        return lib_win_mod.QMessageBox.StandardButton.No

    monkeypatch.setattr(lib_win_mod.QMessageBox, "information", _fake_info)
    monkeypatch.setattr(
        lib_win_mod.GameUpdateSignal,
        "get_instance",
        lambda: SimpleNamespace(updateGame=lambda _g: None),
    )
    monkeypatch.setattr(
        lib_win_mod.QApplication, "topLevelWidgets", staticmethod(lambda: [])
    )

    win = lib_win_mod.QLiberationWindow.__new__(lib_win_mod.QLiberationWindow)
    win.top_panel = cast(Any, SimpleNamespace(setControls=lambda _enabled: None))
    win.onEndGame(TurnState.LOSS)
    win.onEndGame(TurnState.WIN)

    assert captured[0][0] == "Defeat!"
    assert "lost" in captured[0][1]
    assert captured[1][0] == "Victory!"
    assert "won" in captured[1][1]


def _make_cp(
    cls: type[Airfield] | type[OffMapSpawn],
    name: str,
    start: Player,
    cur: Player,
    terrain: Caucasus,
) -> Airfield | OffMapSpawn:
    if cls is OffMapSpawn:
        cp: Airfield | OffMapSpawn = OffMapSpawn(
            name=name,
            position=Point(0, 0, terrain),
            theater=cast(Any, None),
            starts_blue=start,
        )
    else:
        cp = Airfield(
            list(terrain.airport_list())[0],
            theater=cast(Any, None),
            starting_coalition=start,
        )
    cp._coalition = cast(Any, SimpleNamespace(player=cur))
    return cp


def test_control_points_for_excludes_off_map_only_on_state_check() -> None:
    terrain = Caucasus()
    red_lost_af = _make_cp(Airfield, "Anapa", Player.RED, Player.BLUE, terrain)
    red_offmap = _make_cp(OffMapSpawn, "Russia", Player.RED, Player.RED, terrain)
    blue_af = _make_cp(Airfield, "Kutaisi", Player.BLUE, Player.BLUE, terrain)

    theater = object.__new__(ConflictTheater)
    theater.controlpoints = [red_lost_af, red_offmap, blue_af]

    assert red_offmap in list(theater.control_points_for(Player.RED, state_check=False))
    assert list(theater.control_points_for(Player.RED, state_check=True)) == []
    assert list(theater.control_points_for(Player.BLUE, state_check=True)) == [
        red_lost_af,
        blue_af,
    ]


def test_control_points_for_guards_off_map_only_starting_side() -> None:
    terrain = Caucasus()
    red_offmap = _make_cp(OffMapSpawn, "Russia", Player.RED, Player.RED, terrain)
    blue_af = _make_cp(Airfield, "Kutaisi", Player.BLUE, Player.BLUE, terrain)

    theater = object.__new__(ConflictTheater)
    theater.controlpoints = [red_offmap, blue_af]

    assert list(theater.control_points_for(Player.RED, state_check=True)) == [
        red_offmap
    ]


def test_ground_object_menu_exact_budget_repair_and_refresh(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None
    monkeypatch.setitem(menu_mod.EVENT_ICONS, "capture", QIcon())
    monkeypatch.setitem(menu_mod.ICONS, "heading", QPixmap(1, 1))
    monkeypatch.setitem(menu_mod.ICONS, "blue-sam", QPixmap(1, 1))

    class _StubBudgetBox(QWidget):
        def __init__(self, _game: Any) -> None:
            super().__init__()
            self.calls = 0

        def setGame(self, _game: Any) -> None:
            self.calls += 1

    update_game_calls: list[Any] = []
    update_budget_calls: list[Any] = []
    monkeypatch.setattr(menu_mod, "QBudgetBox", _StubBudgetBox)
    monkeypatch.setattr(
        menu_mod.GameUpdateSignal,
        "get_instance",
        lambda: SimpleNamespace(
            updateGame=lambda g: update_game_calls.append(g),
            updateBudget=lambda g: update_budget_calls.append(g),
        ),
    )

    terrain = Caucasus()
    coalition = SimpleNamespace(player=Player.BLUE, budget=50)
    game_stub = SimpleNamespace(
        blue=coalition,
        settings=SimpleNamespace(enable_enemy_buy_sell=False),
        theater=SimpleNamespace(
            iads_network=SimpleNamespace(update_tgo=lambda _tgo, _ev: None),
            heading_to_conflict_from=lambda _pos: Heading(90),
        ),
        ato_for=lambda player: SimpleNamespace(packages=[]),
        compute_threat_zones=lambda _ev: None,
        clear_destroyed_units_near=lambda _pos, radius_m=15.0: 0,
    )
    cp = OffMapSpawn(
        name="Home",
        position=Point(0, 0, terrain),
        theater=cast(Any, None),
        starts_blue=Player.BLUE,
    )
    cp._coalition = cast(Any, coalition)
    loc = PresetLocation(
        name="Factory", position=Point(0, 0, terrain), heading=Heading(0)
    )

    building = BuildingGroundObject(
        name="Factory", category="factory", location=loc, control_point=cp, task=None
    )
    parent = QWidget()
    gm = SimpleNamespace(game=game_stub, is_ownfor=True)
    menu = menu_mod.QGroundObjectMenu(parent, building, cp, cast(Any, gm))
    menu.do_refresh_layout()
    widgets = [
        menu.mainLayout.itemAt(i).widget() for i in range(menu.mainLayout.count())
    ]
    assert menu.budget not in widgets
    assert menu.financesBox in widgets
    menu.close()

    sam_tgo = SamGroundObject(name="SAM", location=loc, control_point=cp, task=None)
    dead_unit = SimpleNamespace(
        alive=False,
        repairable=True,
        is_static=False,
        display_name="SA-10 LN",
        unit_name="SA-10 LN",
        position=Point(0, 0, terrain),
        unit_type=SimpleNamespace(price=50),
    )
    sam_tgo.groups = [cast(Any, SimpleNamespace(units=[dead_unit]))]
    sam_menu = menu_mod.QGroundObjectMenu(parent, sam_tgo, cp, cast(Any, gm))
    sam_menu.repair_unit(dead_unit, 50)
    assert dead_unit.alive is True
    assert coalition.budget == 0
    assert update_game_calls == []
    assert len(update_budget_calls) == 1
    sam_menu.close()

    red_coal = SimpleNamespace(player=Player.RED, budget=50)
    red_cp = OffMapSpawn(
        name="Red",
        position=Point(0, 0, terrain),
        theater=cast(Any, None),
        starts_blue=Player.RED,
    )
    red_cp._coalition = cast(Any, red_coal)
    red_sam = SamGroundObject(
        name="Red SAM", location=loc, control_point=red_cp, task=None
    )
    red_menu = menu_mod.QGroundObjectMenu(parent, red_sam, red_cp, cast(Any, gm))
    red_menu.do_refresh_layout()
    red_widgets = [
        red_menu.mainLayout.itemAt(i).widget()
        for i in range(red_menu.mainLayout.count())
    ]
    assert red_menu.hiddenBox in red_widgets
    red_menu.close()
    parent.close()
    assert "AttributeError" not in capsys.readouterr().err


def test_auto_settings_layout_update_respects_invert_and_blocks_signals(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None

    opt = BooleanOption(
        text="Inverted Option",
        page="p",
        section="s",
        detail=None,
        tooltip=None,
        invert=True,
        causes_expensive_game_update=True,
    )
    sc = SimpleNamespace(settings=SimpleNamespace(inv_opt=False))
    monkeypatch.setattr(
        settings_win_mod.Settings,
        "fields",
        staticmethod(lambda _p, _s: [("inv_opt", opt)]),
    )
    calls = 0

    def _write() -> None:
        nonlocal calls
        calls += 1

    layout = settings_win_mod.AutoSettingsLayout("p", "s", cast(Any, sc), _write)
    cb = layout.settings_map["inv_opt"]
    assert isinstance(cb, QCheckBox)
    assert cb.isChecked() is True

    sc.settings.inv_opt = True
    layout.update_from_settings()
    assert cb.isChecked() is False
    assert calls == 0


def test_removed_plugins_pruned_and_moose_soundhandler_toggle() -> None:
    plugins_data = json.loads(Path("resources/plugins/plugins.json").read_text())
    assert "ewrs" not in plugins_data
    assert "dismounts" not in plugins_data

    s = Settings()
    s.__setstate__(
        {
            "plugins": {
                "ewrs": True,
                "ewrs.something": True,
                "dismounts": True,
                "MooseSoundhandler": True,
            }
        }
    )
    assert "ewrs" not in s.plugins
    assert "ewrs.something" not in s.plugins
    assert "dismounts" not in s.plugins
    assert s.plugins["MooseSoundhandler.BallisticLaunchSounds"] is False

    ids = {p.definition.identifier for p in LuaPluginManager.plugins()}
    assert "ewrs" not in ids
    assert "dismounts" not in ids


def test_bandit_clouds_includes_presets_72_through_79() -> None:
    expected = {f"Preset{n}" for n in range(72, 80)}
    assert expected.issubset(BANDIT_CLOUDS.keys())
    before = set(CLOUD_PRESETS.keys())
    try:
        BanditClouds.activate()
        assert expected.issubset(CLOUD_PRESETS.keys())
    finally:
        BanditClouds.deactivate()
        assert set(CLOUD_PRESETS.keys()) == before - expected


def test_waypoint_generator_slices_kneeboard_waypoints_for_inflight_start() -> None:
    terrain = Caucasus()
    wps = [
        FlightWaypoint("WP0", FlightWaypointType.TAKEOFF, Point(0, 0, terrain)),
        FlightWaypoint("WP1", FlightWaypointType.NAV, Point(1000, 0, terrain)),
        FlightWaypoint("WP2", FlightWaypointType.TARGET_POINT, Point(2000, 0, terrain)),
    ]
    flight = MagicMock()
    flight.points = []
    flight.flight_plan.waypoints = wps
    flight.unit_type.fuel_consumption = None
    flight.unit_type.dcs_unit_type = None
    flight.client_count = 1
    state = MagicMock(spec=InFlight)
    state.in_flight = True
    state.waypoint_index = 2
    state.spawn_type = MagicMock()
    flight.state = state
    flight.departure.is_fleet = False
    flight.flight_plan.takeoff_time.return_value = datetime(2024, 1, 1)

    gen = WaypointGenerator(
        flight,
        FlyingGroup(1, "AirStart"),
        Mission(terrain),
        datetime(2024, 1, 1),
        Settings(),
        MissionData(),
    )
    _, kneeboard = gen.create_waypoints()
    assert kneeboard == wps[2:]


def test_lua_generator_seeds_live_and_dead_scenery_objectives() -> None:
    terrain = Caucasus()
    live = object.__new__(SceneryUnit)
    live.name = "Live Obj"
    live.position = cast(Any, Point(100, 200, terrain))
    live.alive = True
    dead = object.__new__(SceneryUnit)
    dead.name = 'Dead "Obj"'
    dead.position = cast(Any, Point(300, 400, terrain))
    dead.alive = False

    tgo = SimpleNamespace(units=[live, dead])
    game = SimpleNamespace(theater=SimpleNamespace(ground_objects=[tgo]))
    mission = Mission(terrain)
    gen = LuaGenerator(cast(Any, game), mission, MissionData())
    gen._seed_scenery_objectives()

    triggers = [
        t
        for t in mission.triggerrules.triggers
        if isinstance(t, TriggerStart)
        and t.comment == "Building objectives (positions)"
    ]
    assert len(triggers) == 1
    script = str(cast(Any, triggers[0].actions[0]).dict()["text"])
    assert "RETRIBUTION_SCENERY_ZONES" in script
    assert 'name = "Live Obj", x = 100, y = 200, dead = false' in script
    assert "name = \"Dead 'Obj'\", x = 300, y = 400, dead = true" in script


def test_sead_ingress_does_not_descend_above_35000_ft() -> None:
    mission = Mission(Caucasus())
    tgo = MagicMock(spec=BuildingGroundObject)
    tgo.groups = [SimpleNamespace(group_name="SAM-1")]
    tgo.position = Point(10000, 10000, mission.terrain)
    cast(Any, mission).find_group = lambda name: SimpleNamespace(id=42)

    flight = MagicMock()
    flight.package = SimpleNamespace(target=tgo)
    wp = MovingPoint(Point(0, 0, mission.terrain))
    wp.alt = int(feet(38000).meters)  # Already above 35,000 ft cap

    builder = SeadIngressBuilder(
        MagicMock(targets=[]),
        FlyingGroup(1, name="Weasel 1-1"),
        flight,
        mission,
        datetime(2024, 1, 1),
        MissionData(),
    )
    cast(Any, builder).register_special_strike_points = lambda *a, **kw: None
    cast(Any, builder).register_special_ingress_points = lambda *a, **kw: None
    builder.add_tasks(wp)

    decoy_tasks = [
        t
        for t in wp.tasks
        if isinstance(t, AttackGroup)
        and t.params.get("weaponType") == DcsWeaponType.Decoy.value
    ]
    assert len(decoy_tasks) == 1
    assert decoy_tasks[0].params["altitude"] == wp.alt


def test_spinsliders_set_raw_value_syncs_slider_and_spinner_silently() -> None:
    from qt_ui.widgets.spinsliders import FloatSpinSlider, TimeInputs

    app = QApplication.instance() or QApplication([])
    assert app is not None

    fired = 0

    def _bump() -> None:
        nonlocal fired
        fired += 1

    fss = FloatSpinSlider(0.0, 10.0, 2.0, 10)
    cast(Any, fss.spinner).valueChanged.connect(_bump)
    cast(Any, fss.slider).valueChanged.connect(_bump)
    fss.set_raw_value(80)
    assert fss.spinner.value() == 80
    assert fss.slider.value() == 80
    assert fired == 0

    ti = TimeInputs(timedelta(minutes=30), 0, 120)
    cast(Any, ti.spinner).valueChanged.connect(_bump)
    cast(Any, ti.slider).valueChanged.connect(_bump)
    ti.set_raw_value(90)
    assert ti.spinner.value() == 90
    assert ti.slider.value() == 90
    assert fired == 0


def test_pretense_trigger_generator_keeps_non_theater_airfields_dry() -> None:
    from game.pretense.pretensetriggergenerator import PretenseTriggerGenerator

    mission = Mission(Caucasus())
    airports = list(mission.terrain.airport_list())
    theater_airport = airports[0]
    non_theater_airport = airports[1]
    cp = Airfield(
        theater_airport,
        theater=cast(Any, None),
        starting_coalition=Player.BLUE,
    )
    cp._coalition = cast(Any, SimpleNamespace(player=Player.BLUE))
    game = SimpleNamespace(theater=SimpleNamespace(controlpoints=[cp]))
    gen = PretenseTriggerGenerator(mission, cast(Any, game))
    gen._set_allegiances("blue", "red")

    assert non_theater_airport.unlimited_fuel is False
    assert non_theater_airport.unlimited_munitions is False
    assert non_theater_airport.unlimited_aircrafts is False


def test_pretense_mid_mission_propagates_unit_alt_type() -> None:
    from dcs.planes import F_16C_50
    from unittest.mock import patch
    from game.pretense.pretenseflightgroupspawner import PretenseFlightGroupSpawner
    from game.utils import Distance, Speed, knots

    mission = Mission(Caucasus())
    origin = OffMapSpawn(
        name="OffMap",
        position=Point(0, 0, mission.terrain),
        theater=cast(Any, None),
        starts_blue=Player.BLUE,
    )

    class _EstimateState(InFlight):
        def __init__(self) -> None:
            pass

        def estimate_position(self) -> Point:
            return Point(100, 200, mission.terrain)

        def estimate_altitude(self) -> tuple[Distance, str]:
            return feet(1000), "RADIO"

        def estimate_speed(self) -> Speed:
            return knots(300)

        @property
        def spawn_type(self) -> Any:
            return None

        @property
        def description(self) -> str:
            return "estimate"

        def on_game_tick(self, *_args: Any) -> None:
            pass

    state = _EstimateState()
    flight = SimpleNamespace(
        custom_name=None,
        package=SimpleNamespace(target=SimpleNamespace(name="Tgt")),
        flight_type=SimpleNamespace(value="BARCAP"),
        unit_type=SimpleNamespace(
            dcs_unit_type=F_16C_50,
            variant_id=F_16C_50.id,
            helicopter=False,
            max_speed=knots(500),
        ),
        is_helo=False,
        state=state,
        squadron=SimpleNamespace(location=origin),
        departure=origin,
        count=2,
        callsign=None,
    )
    spawner = PretenseFlightGroupSpawner(
        cast(Any, flight),
        mission.country("USA"),
        mission,
        {},
        {},
        {},
        {},
        MissionData(),
    )
    with patch.object(PretenseFlightGroupSpawner, "insert_into_pretense"):
        group = spawner.generate_mid_mission()

    assert group.points[0].alt_type == "RADIO"
    for unit in group.units:
        assert unit.alt_type == "RADIO"
