from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import patch

import pytest
from dcs.payloads import PayloadDirectories
from game.data.weapons import Weapon, WeaponType
from qt_ui.windows.mission.flight.payload.loadout_helpers import (
    QSearchableLoadoutComboBox,
    allowed_ui_loadouts_for_aircraft,
    build_weapon_menu_tree,
    categorize_weapon,
    clear_payload_names_cache,
    extract_weapon_family,
    format_pylon_label,
    user_and_retribution_payload_names,
    weapon_menu_path,
)


@pytest.fixture(autouse=True)
def _reset_payload_cache() -> Any:
    clear_payload_names_cache()
    yield
    clear_payload_names_cache()


def _fake_weapon(
    name: str, clsid: str, wtype: WeaponType = WeaponType.UNKNOWN
) -> Weapon:
    return cast(
        Weapon,
        SimpleNamespace(
            name=name,
            clsid=clsid,
            weapon_group=SimpleNamespace(type=wtype),
        ),
    )


def test_categorize_weapon_covers_modded_and_standard_stores() -> None:
    cases = [
        (_fake_weapon("AIM-260A", "{AIM260A}"), "A-A Missiles"),
        (_fake_weapon("AIM-2000 - IRIS-T", "{IRIS_T}"), "A-A Missiles"),
        (_fake_weapon("R-77", "{R77}"), "A-A Missiles"),
        (_fake_weapon("AGM-88J HARM", "{AGM88J}", WeaponType.ARM), "A-G Missiles"),
        (_fake_weapon("AGM-158B", "{AGM158B}"), "A-G Missiles"),
        (
            _fake_weapon("BRU-61/A with 4 x GBU-53/B SDB II", "{SDB2}"),
            "GBU / Guided Bombs",
        ),
        (
            _fake_weapon("TER-9/A with 3 x GBU-54 - LJDAM", "{GBU54}", WeaponType.LGB),
            "GBU / Guided Bombs",
        ),
        (_fake_weapon("CBU-97 - 10 x SFW Cluster Bomb", "{CBU97}"), "CBU / Cluster"),
        (_fake_weapon("Mk-82 - 500lb GP Bomb", "{MK82}"), "Unguided Bombs"),
        (_fake_weapon("LAU-68 - 7 x APKWS", "{APKWS}"), "Rockets"),
        (_fake_weapon("Fuel tank 370 gal", "{FT370}"), "Fuel Tanks"),
        (_fake_weapon("3060 lb FUEL (CFT)", "{CFT}"), "Fuel Tanks"),
        (
            _fake_weapon("PIDS+ - JMER ALQ165 MWS AAR57", "{PIDS}", WeaponType.JAMMER),
            "Pods & EW",
        ),
        (_fake_weapon("AN/AWW-13 Data Link Pod", "{AWW13}"), "Pods & EW"),
        (
            _fake_weapon(
                "AN/AAQ-33 - Advanced Targeting Pod", "{SNIPER}", WeaponType.TGP
            ),
            "Pods & EW",
        ),
        (_fake_weapon("ADM-160B MALD", "{MALD}", WeaponType.DECOY), "Decoys & Special"),
        (
            _fake_weapon("AIM-260A - Active Radar AAM", "{F15EX_AIM-260A_CFT_F}"),
            "A-A Missiles",
        ),
        (
            _fake_weapon(
                "AIM-174B Gunslinger - Active Radar ULRAAM", "{F15EX_AIM-174B}"
            ),
            "A-A Missiles",
        ),
        (
            _fake_weapon("CBU-103 - 202 x CEM, CBU with WCMD", "{CFT_L_CBU_103_x_3}"),
            "CBU / Cluster",
        ),
        (
            _fake_weapon("AIM-120C-7 - Active Radar AAM", "{AIM_120C-7_IRST_LEFT}"),
            "A-A Missiles",
        ),
        (
            _fake_weapon("R-27ER", "{MISSILE_R-27ER_APU-470}"),
            "A-A Missiles",
        ),
        (
            _fake_weapon("R-27EP1 (AA-10 Alamo F)", "{SU30_R27EP}"),
            "A-A Missiles",
        ),
        (
            _fake_weapon("R-27ER1 (AA-10 Alamo C)", "{SU30_R27ER}"),
            "A-A Missiles",
        ),
        (
            _fake_weapon("R-27ET1 (AA-10 Alamo D)", "{SU30_R27ET}"),
            "A-A Missiles",
        ),
        (
            _fake_weapon("R-27R1 (AA-10 Alamo A)", "{SU30_R27R}"),
            "A-A Missiles",
        ),
        (
            _fake_weapon("R-27T1 (AA-10 Alamo B)", "{SU30_R27T}"),
            "A-A Missiles",
        ),
        (
            _fake_weapon("AN/ASQ-213 HTS - HARM Targeting System", "{AN_ASQ_213}"),
            "Pods & EW",
        ),
        (
            _fake_weapon(
                "L-081 Fantasmagoria ELINT pod",
                "{0519A264-0AB6-11d6-9193-00A0249B6F00}",
            ),
            "Pods & EW",
        ),
        (_fake_weapon("GPU-5", "{GPU_5_POD}"), "Pods & EW"),
        (_fake_weapon("SUU-23", "{SUU_23_POD}"), "Pods & EW"),
        (_fake_weapon("KG-600", "DIS_SPJ_POD"), "Pods & EW"),
        (_fake_weapon("M134 Door Minigun", "{M134_DOOR}"), "Decoys & Special"),
        (_fake_weapon("M60 Doorgun", "{M60_DOOR}"), "Decoys & Special"),
        (_fake_weapon(" Mystery Widget", "{MYSTERY}"), "Other"),
    ]
    for weapon, expected in cases:
        assert categorize_weapon(weapon) == expected, f"{weapon.name} -> {expected}"


def test_format_pylon_label_special_and_generic() -> None:
    assert format_pylon_label("F-16C_50", 13, []) == "13 (CFT)"
    assert format_pylon_label("F-16C_50", 14, []) == "14 (AUX)"
    assert format_pylon_label("F-16C_50", 15, []) == "15 (PIDS+)"
    assert (
        format_pylon_label("F-15EX", 2, [_fake_weapon("Fuel tank 610 gal", "{FT}")])
        == "2 (Fuel)"
    )
    assert (
        format_pylon_label(
            "F-15EX", 10, [_fake_weapon("AN/AAQ-33 Pod", "{AAQ33}", WeaponType.TGP)]
        )
        == "10 (Pod)"
    )
    assert (
        format_pylon_label(
            "F-15EX",
            3,
            [
                _fake_weapon("AIM-260A", "{AIM260}"),
                _fake_weapon("Fuel tank 610 gal", "{FT}"),
            ],
        )
        == "3"
    )


def test_allowed_ui_loadouts_filters_to_user_and_retribution(tmp_path: Path) -> None:
    user_dir = tmp_path / "user"
    fallback_dir = tmp_path / "fallback"
    user_dir.mkdir()
    fallback_dir.mkdir()

    (user_dir / "TESTJET.lua").write_text(
        """local unitPayloads = {
  ["unitType"] = "TESTJET",
  ["payloads"] = {
    [1] = { ["name"] = "My Custom Fit", ["pylons"] = {}, ["tasks"] = {} },
  },
}
return unitPayloads
""",
        encoding="utf-8",
    )
    (fallback_dir / "TESTJET.lua").write_text(
        """local unitPayloads = {
  ["unitType"] = "TESTJET",
  ["payloads"] = {
    [1] = { ["name"] = "Retribution Strike", ["pylons"] = {}, ["tasks"] = {} },
  },
}
return unitPayloads
""",
        encoding="utf-8",
    )

    fake_dcs_type: Any = SimpleNamespace(id="TESTJET")
    fake_aircraft: Any = SimpleNamespace(dcs_unit_type=fake_dcs_type)
    stock: Any = SimpleNamespace(name="DCS Stock Preset", is_custom=False)
    user_lo: Any = SimpleNamespace(name="My Custom Fit", is_custom=False)
    ret_lo: Any = SimpleNamespace(name="Retribution Strike", is_custom=False)

    with (
        patch.object(PayloadDirectories, "preferred", user_dir),
        patch.object(PayloadDirectories, "fallback", fallback_dir),
        patch.object(PayloadDirectories, "user", return_value=user_dir),
        patch(
            "qt_ui.windows.mission.flight.payload.loadout_helpers.Loadout.iter_for_aircraft",
            return_value=[stock, user_lo, ret_lo],
        ),
    ):
        names = user_and_retribution_payload_names(fake_dcs_type)
        assert names == {"My Custom Fit", "Retribution Strike"}

        filtered = allowed_ui_loadouts_for_aircraft(fake_aircraft)
        assert [lo.name for lo in filtered] == ["My Custom Fit", "Retribution Strike"]

        # Legacy stock loadout currently equipped on a flight is preserved.
        preserved = allowed_ui_loadouts_for_aircraft(fake_aircraft, current=stock)
        assert [lo.name for lo in preserved] == [
            "DCS Stock Preset",
            "My Custom Fit",
            "Retribution Strike",
        ]

    # Fallback: aircraft with zero user/Retribution payloads keeps all stock presets.
    empty_dcs_type: Any = SimpleNamespace(id="EMPTYJET")
    empty_aircraft: Any = SimpleNamespace(dcs_unit_type=empty_dcs_type)
    with (
        patch.object(PayloadDirectories, "preferred", user_dir),
        patch.object(PayloadDirectories, "fallback", fallback_dir),
        patch.object(PayloadDirectories, "user", return_value=user_dir),
        patch(
            "qt_ui.windows.mission.flight.payload.loadout_helpers.Loadout.iter_for_aircraft",
            return_value=[stock],
        ),
    ):
        fallback_result = allowed_ui_loadouts_for_aircraft(empty_aircraft)
        assert [lo.name for lo in fallback_result] == ["DCS Stock Preset"]


def test_weapon_menu_tree_cascades_like_dcs_me() -> None:
    stores = [
        _fake_weapon("GBU-10 - 2000lb Laser Guided Bomb", "{GBU10}", WeaponType.LGB),
        _fake_weapon("BRU-61/A with 1 x GBU-53/B SDB II", "{SDB2_1}"),
        _fake_weapon("BRU-61/A with 2 x GBU-53/B SDB II", "{SDB2_2}"),
        _fake_weapon("BRU-61/A with 3 x GBU-53/B SDB II", "{SDB2_3}"),
        _fake_weapon("BRU-61/A with 4 x GBU-53/B SDB II", "{SDB2_4}"),
        _fake_weapon(
            "BDU-50LGB - 500lb Laser Guided Inert Practice Bomb LD", "{BDU50}"
        ),
        _fake_weapon("CBU-97 - 10 x SFW Cluster Bomb", "{CBU97}"),
        _fake_weapon("AIM-260A - Active Radar AAM", "{AIM260_1}"),
        _fake_weapon("AMBER 2x AIM-260A - Active Radar AAM", "{AIM260_2}"),
        _fake_weapon("AN/AAQ-33 - Advanced Targeting Pod", "{AAQ33}", WeaponType.TGP),
        _fake_weapon("ALQ-184 - ECM Pod", "{ALQ184}", WeaponType.JAMMER),
    ]

    assert weapon_menu_path(stores[5]) == ("BOMBS", "Training")
    assert extract_weapon_family(stores[1]) == "GBU-53/B SDB II"
    assert extract_weapon_family(stores[8]) == "AIM-260A"

    tree = build_weapon_menu_tree(stores)
    by_top = {node.label: node for node in tree}
    assert list(by_top.keys()) == ["AA MISSILES", "BOMBS", "PODS"]

    aa_items = {node.label: node for node in by_top["AA MISSILES"].children}
    assert "AIM-260A (2)" in aa_items
    assert len(aa_items["AIM-260A (2)"].children) == 2

    bombs_by_sub = {node.label: node for node in by_top["BOMBS"].children}
    assert list(bombs_by_sub.keys()) == ["CBU", "GBU", "Training"]

    gbu_by_label = {node.label: node for node in bombs_by_sub["GBU"].children}
    # Single-variant GBU-10 stays flat; 4-variant SDB II collapses into submenu.
    assert "GBU-10 - 2000lb Laser Guided Bomb" in gbu_by_label
    assert gbu_by_label["GBU-10 - 2000lb Laser Guided Bomb"].weapon is not None
    assert "GBU-53/B SDB II (4)" in gbu_by_label
    assert [c.label for c in gbu_by_label["GBU-53/B SDB II (4)"].children] == [
        "BRU-61/A with 1 x GBU-53/B SDB II",
        "BRU-61/A with 2 x GBU-53/B SDB II",
        "BRU-61/A with 3 x GBU-53/B SDB II",
        "BRU-61/A with 4 x GBU-53/B SDB II",
    ]

    pods_by_sub = {node.label: node for node in by_top["PODS"].children}
    assert list(pods_by_sub.keys()) == ["Targeting / NAV", "EW / ECM"]


def test_searchable_loadout_combobox_syncs_typed_and_set_text() -> None:
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication([])
    cb = QSearchableLoadoutComboBox()
    barcap: Any = SimpleNamespace(name="Retribution BARCAP")
    strike: Any = SimpleNamespace(name="Retribution Strike")
    with patch(
        "qt_ui.windows.mission.flight.payload.loadout_helpers.Loadout",
        SimpleNamespace,
    ):
        cb.addItem(barcap.name, barcap)
        cb.addItem(strike.name, strike)

        # setCurrentText on an editable QComboBox leaves currentIndex at 0.
        cb.setCurrentText("Retribution Strike")
        assert cb.current_loadout() is strike

        # Typing exact text directly into the line edit also resolves properly.
        line_edit = cb.lineEdit()
        assert line_edit is not None
        line_edit.setText("Retribution BARCAP")
        assert cb.current_loadout() is barcap

        # select_loadout_by_name keeps currentIndex synced too.
        cb.select_loadout_by_name("Retribution Strike")
        assert cb.currentIndex() == 1
        assert cb.current_loadout() is strike

        # Partial, unknown, whitespace, or cleared text returns None (never stale data).
        for bad_text in ("BAR", "does not exist", "   ", ""):
            line_edit.setText(bad_text)
            assert cb.current_loadout() is None

        # Duplicate name overwrite respects currentIndex data (new saved loadout).
        strike_v2: Any = SimpleNamespace(name="Retribution Strike")
        cb.addItem(strike_v2.name, strike_v2)
        cb.setCurrentIndex(2)
        assert cb.current_loadout() is strike_v2


def test_payload_tab_rebind_and_reload_preserve_custom_loadout() -> None:
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication
    from qt_ui.windows.mission.flight.payload.QFlightPayloadTab import (
        QFlightPayloadTab,
    )

    from game.ato.loadouts import Loadout

    _app = QApplication.instance() or QApplication([])
    barcap = Loadout("Retribution BARCAP", {}, None, is_custom=False)
    strike = Loadout("Retribution Strike", {}, None, is_custom=False)
    custom = Loadout("Custom", {}, None, is_custom=True)
    m1 = SimpleNamespace(loadout=strike, livery="default")
    m2 = SimpleNamespace(loadout=custom, livery="default")

    tab: Any = SimpleNamespace()
    cb = QSearchableLoadoutComboBox()
    cb.addItem(barcap.name, barcap)
    cb.addItem(strike.name, strike)
    cb.setCurrentIndex(1)

    selected = {"member": m2}
    tab.flight = SimpleNamespace(
        use_same_loadout_for_all_members=False,
        use_same_livery_for_all_members=False,
        roster=SimpleNamespace(
            members=[m1, m2],
            use_same_loadout_for_all_members=lambda: None,
        ),
    )
    tab.member_selector = SimpleNamespace(
        selected_member=m2,
        value=lambda: 2 if selected["member"] is m2 else 1,
    )
    tab.loadout_selector = cb
    tab.property_editor = SimpleNamespace(set_flight_member=lambda _m: None)
    tab.livery_selector = SimpleNamespace(
        findData=lambda _d: -1,
        setCurrentIndex=lambda _i: None,
        setDisabled=lambda _b: None,
        setEnabled=lambda _b: None,
    )
    tab.payload_editor = SimpleNamespace(
        set_flight_member=lambda _m: None,
        reset_pylons=lambda: None,
        setDisabled=lambda _b: None,
        setEnabled=lambda _b: None,
    )
    tab.weapon_laser_code_selector = SimpleNamespace(set_flight_member=lambda _m: None)
    tab.own_laser_code_info = SimpleNamespace(set_flight_member=lambda _m: None)
    cast(Any, cb).currentIndexChanged.connect(
        lambda idx: QFlightPayloadTab.on_new_loadout(tab, idx)
    )

    from qt_ui.blocksignals import block_signals

    with patch(
        "qt_ui.windows.mission.flight.payload.QFlightPayloadTab.Loadout.default_for",
        return_value=barcap,
    ):
        QFlightPayloadTab.rebind_to_selected_member(tab)
        assert m2.loadout is custom
        assert cb.currentIndex() == 0

        with block_signals(cb):
            cb.setCurrentIndex(1)
        QFlightPayloadTab.reload_from_flight(tab)
        assert m2.loadout is custom
        assert cb.currentIndex() == 0


def test_compact_waypoint_names_have_no_whitespace() -> None:
    from game.ato.waypoint_naming import (
        compact_unit_waypoint_name,
        compact_waypoint_name,
    )

    assert (
        compact_unit_waypoint_name(
            "[ARCHERFISH] : AAA ZU-23 Insurgent Closed Emplacement #4"
        )
        == "ZU23"
    )
    assert compact_unit_waypoint_name("ZU-23 on Ural-375") == "ZU23"
    assert compact_unit_waypoint_name("Ural-375 ZU-23") == "ZU23"
    assert compact_unit_waypoint_name("Hawk sr") == "HawkSR"
    assert compact_unit_waypoint_name("Hawk pcp") == "HawkPCP"
    assert compact_unit_waypoint_name("T-72B with Kontakt-1 ERA") == "T72B"
    assert compact_unit_waypoint_name("Ammunition depot") == "AmmoDepot"
    assert compact_waypoint_name("Bandar Abbas Intl") == "BandarAbbasIntl"
    assert compact_waypoint_name("DEAD on TETRA") == "DEADTETRA"

    for raw in (
        "[ARCHERFISH] : AAA ZU-23 Insurgent Closed Emplacement #4",
        "[PARROT] : FARP Tent #0",
        "ZSU-57-2 'Sparka'",
        "[CH] THAAD AN/TPY-2 STR",
    ):
        compacted = compact_unit_waypoint_name(raw)
        assert compacted
        assert " " not in compacted


def test_predefined_waypoint_tree_sorting_and_insertion() -> None:
    from dcs.mapping import Point
    from dcs.terrain import Caucasus
    from game.theater.controlpoint import ControlPointType
    from game.utils import nautical_miles
    from qt_ui.windows.mission.flight.waypoints.waypoint_helpers import (
        build_predefined_waypoint_tree,
        insert_waypoints_after_row,
        waypoints_for_selection,
    )

    terrain = Caucasus()
    ref = Point(0, 0, terrain)
    cp_far = SimpleNamespace(
        name="Far Base",
        position=Point(nautical_miles(120).meters, 0, terrain),
        captured=SimpleNamespace(is_blue=True, is_red=False),
        cptype=ControlPointType.AIRBASE,
    )
    cp_near = SimpleNamespace(
        name="Near Base",
        position=Point(nautical_miles(10).meters, 0, terrain),
        captured=SimpleNamespace(is_blue=False, is_red=True),
        cptype=ControlPointType.AIRBASE,
    )
    tgo_far = SimpleNamespace(
        obj_name="FAROBJ",
        is_friendly=lambda to_player: False,
        strike_targets=[
            SimpleNamespace(
                name="AAA ZU-23 Insurgent Closed Emplacement",
                position=Point(nautical_miles(80).meters, 0, terrain),
            )
        ],
    )
    tgo_near = SimpleNamespace(
        obj_name="ARCHERFISH",
        is_friendly=lambda to_player: False,
        strike_targets=[
            SimpleNamespace(
                name="AAA ZU-23 Insurgent Closed Emplacement",
                position=Point(nautical_miles(20).meters, 0, terrain),
            )
        ],
    )
    game = cast(
        Any,
        SimpleNamespace(
            theater=SimpleNamespace(
                controlpoints=[cp_far, cp_near],
                conflicts=lambda: [],
                ground_objects=[tgo_far, tgo_near],
            ),
            settings=SimpleNamespace(),
        ),
    )

    tree = build_predefined_waypoint_tree(game, ref)
    assert [cp.waypoint.name for cp in tree.control_points] == ["NearBase", "FarBase"]
    assert [g.obj_name for g in tree.enemy_objectives] == ["ARCHERFISH", "FAROBJ"]
    assert tree.enemy_objectives[0].entries[0].waypoint.name == "ZU23"
    assert tree.enemy_objectives[0].entries[0].waypoint.pretty_name == "ZU23"

    first_pick = waypoints_for_selection(
        tree, tree.enemy_objectives[0].entries[0], False
    )
    second_pick = waypoints_for_selection(
        tree, tree.enemy_objectives[0].entries[0], False
    )
    assert first_pick[0] is not second_pick[0]

    existing: list[Any] = ["W1", "W2", "W3"]
    inserted_row = insert_waypoints_after_row(existing, cast(Any, ["A", "B"]), 0)
    assert inserted_row == 1
    assert existing == ["A", "B", "W1", "W2", "W3"]

    inserted_mid = insert_waypoints_after_row(existing, cast(Any, ["C"]), 2)
    assert inserted_mid == 3
    assert existing == ["A", "B", "C", "W1", "W2", "W3"]

    inserted_end = insert_waypoints_after_row(existing, cast(Any, ["Z"]), 999)
    assert inserted_end == 7
    assert existing[-1] == "Z"


def test_predefined_waypoint_window_init_and_rebind_no_errors(capsys: Any) -> None:
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from dcs.mapping import Point
    from dcs.terrain import Caucasus
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication
    from game.ato.flightwaypoint import FlightWaypoint
    from game.ato.flightwaypointtype import FlightWaypointType
    from game.utils import nautical_miles
    from qt_ui.uiconstants import EVENT_ICONS
    from qt_ui.windows.mission.flight.waypoints.QPredefinedWaypointSelectionWindow import (
        QPredefinedWaypointSelectionWindow,
    )

    _app = QApplication.instance() or QApplication([])
    terrain = Caucasus()
    wp0 = FlightWaypoint(
        "Takeoff",
        FlightWaypointType.TAKEOFF,
        Point(0, 0, terrain),
        pretty_name="Takeoff",
    )
    wp1 = FlightWaypoint(
        "Nav",
        FlightWaypointType.NAV,
        Point(nautical_miles(100).meters, 0, terrain),
        pretty_name="Nav",
    )
    u0 = SimpleNamespace(
        name="T-72B", position=Point(nautical_miles(20).meters, 0, terrain)
    )
    u1 = SimpleNamespace(
        name="T-72B", position=Point(nautical_miles(20).meters, 0, terrain)
    )
    tgo = SimpleNamespace(
        obj_name="ARCHERFISH",
        is_friendly=lambda to_player: False,
        strike_targets=[u0, u1],
    )
    game = cast(
        Any,
        SimpleNamespace(
            theater=SimpleNamespace(
                controlpoints=[],
                conflicts=lambda: [],
                ground_objects=[tgo],
            ),
            settings=SimpleNamespace(),
        ),
    )
    flight = cast(
        Any,
        SimpleNamespace(
            flight_plan=SimpleNamespace(waypoints=[wp0, wp1]),
            departure=SimpleNamespace(position=wp0.position, name="Home"),
        ),
    )
    with patch.dict(EVENT_ICONS, {"strike": QIcon()}, clear=False):
        win = QPredefinedWaypointSelectionWindow(game, flight, None, insert_after_row=0)
    captured = capsys.readouterr()
    assert "AttributeError" not in captured.err
    assert win._tree is not None
    # Pick the second stacked T-72B (#1), then change Insert after -> must keep #1.
    second_entry = next(
        e for e in win._tree.enemy_objectives[0].entries if "#1" in e.menu_label
    )
    win._select_entry(second_entry)
    win.insert_after_combo.setCurrentIndex(1)
    assert win._selected_entry is not None
    assert win._selected_entry.waypoint.targets == [u1]
    assert len(win.selected_waypoints) == 2
    win.close()


def test_flight_creator_standoff_autoseed_override_and_disable(capsys: Any) -> None:
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from dcs.mapping import Point
    from dcs.terrain import Caucasus
    from PySide6.QtWidgets import QApplication, QLabel, QSpinBox
    from game.ato.flighttype import FlightType
    from game.ato.loadouts import Loadout
    from game.utils import nautical_miles
    from qt_ui.windows.mission.flight.QFlightCreator import QFlightCreator

    _app = QApplication.instance() or QApplication([])
    terrain = Caucasus()
    home_pos = Point(0, 0, terrain)
    tgt_pos = Point(nautical_miles(150).meters, 0, terrain)

    siaw = _fake_weapon("AGM-88J HARM", "{POBIT_F16V_SIAW}", WeaponType.ARM)
    jdam = _fake_weapon("GBU-31(V)1/B - JDAM", "{GBU31}")
    lo_siaw = Loadout("Retribution DEAD (PoBit)", {4: siaw}, None, is_custom=False)
    lo_jdam = Loadout("Retribution Strike", {3: jdam}, None, is_custom=False)

    creator: Any = SimpleNamespace()
    creator.is_ownfor = True
    creator.package = SimpleNamespace(
        target=SimpleNamespace(position=tgt_pos, is_friendly=lambda _p: False)
    )
    state: dict[str, Any] = {
        "task": FlightType.DEAD,
        "ac_type": SimpleNamespace(helicopter=False, dcs_unit_type=SimpleNamespace()),
        "loadout": lo_siaw,
        "squadron": SimpleNamespace(location=SimpleNamespace(position=home_pos)),
    }
    creator.task_selector = SimpleNamespace(currentData=lambda: state["task"])
    creator.aircraft_selector = SimpleNamespace(currentData=lambda: state["ac_type"])
    creator.squadron_selector = SimpleNamespace(currentData=lambda: state["squadron"])
    creator.current_loadout = lambda: state["loadout"]
    creator._standoff_manually_edited = False
    creator.standoff_spinner = QSpinBox()
    creator.standoff_spinner.setRange(0, 150)
    creator.standoff_spinner.setSingleStep(5)
    creator.standoff_spinner.setSuffix(" nm")
    creator.standoff_hint = QLabel("")
    creator._is_standoff_applicable = lambda: QFlightCreator._is_standoff_applicable(
        creator
    )
    creator._update_standoff_hint = lambda: QFlightCreator._update_standoff_hint(
        creator
    )
    creator._reset_standoff_from_loadout = (
        lambda: QFlightCreator._reset_standoff_from_loadout(creator)
    )
    cast(Any, creator.standoff_spinner).valueChanged.connect(
        lambda v: QFlightCreator._on_standoff_edited(creator, v)
    )

    # Auto-seed from SiAW loadout: value is 75 nm and manual flag stays False.
    QFlightCreator._reset_standoff_from_loadout(creator)
    assert creator.standoff_spinner.isEnabled()
    assert creator.standoff_spinner.value() == 75
    assert creator.standoff_spinner.specialValueText() == "Auto (75 nm)"
    assert not creator._standoff_manually_edited
    assert "Auto" in creator.standoff_hint.text()
    assert "Auto · 150 nm" in creator.standoff_hint.text()

    # Manual edit flips override flag; changing squadron preserves manual edit.
    creator.standoff_spinner.setValue(95)
    assert getattr(creator, "_standoff_manually_edited") is True
    assert "Override" in creator.standoff_hint.text()
    state["squadron"] = SimpleNamespace(
        location=SimpleNamespace(position=Point(nautical_miles(50).meters, 0, terrain))
    )
    QFlightCreator._update_standoff_hint(creator)
    assert getattr(creator, "_standoff_manually_edited") is True
    assert "Override · 100 nm" in creator.standoff_hint.text()

    # Switching loadout resets manual override and updates auto-seed.
    state["loadout"] = lo_jdam
    QFlightCreator._on_loadout_changed(creator, 0)
    assert getattr(creator, "_standoff_manually_edited") is False
    assert creator.standoff_spinner.value() == 0
    assert creator.standoff_spinner.specialValueText() == "Auto (Doctrine)"

    # Dialing 0 -> 5 -> 0 resets back to Auto (not stuck on Override).
    creator.standoff_spinner.setValue(5)
    assert getattr(creator, "_standoff_manually_edited") is True
    creator.standoff_spinner.setValue(0)
    assert getattr(creator, "_standoff_manually_edited") is False
    assert "Auto" in creator.standoff_hint.text()

    # Non-attack task disables spinner.
    state["task"] = FlightType.BARCAP
    QFlightCreator._reset_standoff_from_loadout(creator)
    assert not creator.standoff_spinner.isEnabled()
    assert creator.standoff_spinner.value() == 0
    assert "N/A" in creator.standoff_hint.text()

    captured = capsys.readouterr()
    assert "AttributeError" not in captured.err


def test_package_dialog_add_flight_replans_and_rolls_back(capsys: Any) -> None:
    from game.ato.flightplans.planningerror import PlanningError
    from game.ato.flighttype import FlightType
    from game.utils import nautical_miles
    from qt_ui.windows.mission.QPackageDialog import QPackageDialog

    old_wps = object()
    sibling_plan_before = object()
    plan_calls: list[str] = []
    tot_updated = {"count": 0}
    emitted: list[Any] = []
    auto_create_disabled: list[bool] = []

    class _FakeFlight:
        _flight_plan_builder: Any
        state: Any

        def __init__(self, **kwargs: Any) -> None:
            self.__dict__.update(kwargs)

    sibling: Any = _FakeFlight(
        flight_type=FlightType.STRIKE,
        is_helo=False,
        ingress_standoff=None,
        flight_plan=SimpleNamespace(is_custom=False),
        state=SimpleNamespace(is_waiting_for_start=True),
        iter_members=lambda: iter([]),
        _flight_plan_builder=SimpleNamespace(_flight_plan=sibling_plan_before),
        recreate_flight_plan=lambda dump_debug_info=False: plan_calls.append("strike"),
    )
    sead_escort = _FakeFlight(
        flight_type=FlightType.SEAD_ESCORT,
        is_helo=False,
        ingress_standoff=nautical_miles(90),
        state=SimpleNamespace(is_waiting_for_start=True, cancelable=True),
        iter_members=lambda: iter([]),
        _flight_plan_builder=SimpleNamespace(_flight_plan=None),
        recreate_flight_plan=lambda dump_debug_info=False: plan_calls.append(
            "sead_escort"
        ),
    )
    package = SimpleNamespace(flights=[sibling], waypoints=old_wps)
    pkg_model = SimpleNamespace(
        package=package,
        add_flight=lambda f: package.flights.append(f),
        delete_flight=lambda f: package.flights.remove(f),
        cancel_or_abort_flight=lambda f: package.flights.remove(f),
        update_tot=lambda: tot_updated.__setitem__("count", tot_updated["count"] + 1),
    )
    dialog: Any = SimpleNamespace(
        package_model=pkg_model,
        package_view=SimpleNamespace(selected_item=sead_escort),
        auto_create_button=SimpleNamespace(
            setDisabled=lambda b: auto_create_disabled.append(b)
        ),
        package_changed=SimpleNamespace(emit=lambda: None),
    )

    with patch(
        "qt_ui.windows.mission.QPackageDialog.EventStream.put_nowait",
        side_effect=emitted.append,
    ):
        QPackageDialog.add_flight(dialog, cast(Any, sead_escort))
    assert package.waypoints is None
    assert plan_calls == ["strike", "sead_escort"]
    assert tot_updated["count"] == 1
    assert auto_create_disabled == [True]
    assert len(emitted) == 1

    # Deleting the overriding flight when replan raises PlanningError keeps the
    # flight in the package, restores package.waypoints & sibling plan.
    package.waypoints = old_wps
    sibling._flight_plan_builder._flight_plan = sibling_plan_before
    cancel_calls: list[Any] = []

    def _cancel_flight(f: Any) -> None:
        cancel_calls.append(f)
        if f.state.cancelable:
            package.flights.remove(f)

    pkg_model.cancel_or_abort_flight = _cancel_flight
    sibling.recreate_flight_plan = lambda dump_debug_info=False: (_ for _ in ()).throw(
        PlanningError("delete replan failed")
    )
    flight_present_in_modal: list[bool] = []
    with patch(
        "qt_ui.windows.mission.QPackageDialog.QMessageBox.critical",
        side_effect=lambda *_a, **_k: flight_present_in_modal.append(
            sead_escort in package.flights
        ),
    ) as mock_crit:
        QPackageDialog.on_delete_flight(dialog)
    assert mock_crit.called
    assert flight_present_in_modal == [True]
    assert cancel_calls == []
    assert sead_escort in package.flights
    assert package.waypoints is old_wps
    assert sibling._flight_plan_builder._flight_plan is sibling_plan_before

    # Non-PlanningError during delete replan restores package.flights, waypoints & sibling.
    sibling.recreate_flight_plan = lambda dump_debug_info=False: (_ for _ in ()).throw(
        RuntimeError("unexpected")
    )
    with pytest.raises(RuntimeError, match="unexpected"):
        QPackageDialog.on_delete_flight(dialog)
    assert sead_escort in package.flights
    assert package.waypoints is old_wps
    assert sibling._flight_plan_builder._flight_plan is sibling_plan_before

    # When no waiting non-custom sibling exists (to_replan == []), keep package.waypoints.
    sibling.state.is_waiting_for_start = False
    emitted.clear()
    with patch(
        "qt_ui.windows.mission.QPackageDialog.EventStream.put_nowait",
        side_effect=emitted.append,
    ):
        QPackageDialog.on_delete_flight(dialog)
    assert sead_escort not in package.flights
    assert package.waypoints is old_wps
    assert emitted == []
    package.flights.append(sead_escort)
    sibling.state.is_waiting_for_start = True

    # Aborting a non-cancelable flight after replanning calls update_tot().
    sead_escort.state.cancelable = False
    tot_updated["count"] = 0
    sibling.recreate_flight_plan = lambda dump_debug_info=False: plan_calls.append(
        "strike"
    )
    plan_calls.clear()
    with patch(
        "qt_ui.windows.mission.QPackageDialog.EventStream.put_nowait",
        side_effect=emitted.append,
    ):
        QPackageDialog.on_delete_flight(dialog)
    assert sead_escort in package.flights
    assert package.waypoints is None
    assert plan_calls == ["strike"]
    assert tot_updated["count"] == 1
    sead_escort.state.cancelable = True

    # Deleting the overriding flight clears package.waypoints and replans sibling.
    package.waypoints = old_wps
    sibling.recreate_flight_plan = lambda dump_debug_info=False: plan_calls.append(
        "strike"
    )
    plan_calls.clear()
    with patch(
        "qt_ui.windows.mission.QPackageDialog.EventStream.put_nowait",
        side_effect=emitted.append,
    ):
        QPackageDialog.on_delete_flight(dialog)
    assert sead_escort not in package.flights
    assert package.waypoints is None
    assert plan_calls == ["strike"]

    # Rollback on PlanningError with a non-empty package restores waypoints & sibling.
    package.waypoints = old_wps
    sibling._flight_plan_builder._flight_plan = sibling_plan_before
    auto_create_disabled.clear()
    failing_flight = _FakeFlight(
        flight_type=FlightType.DEAD,
        is_helo=False,
        ingress_standoff=nautical_miles(110),
        iter_members=lambda: iter([]),
        recreate_flight_plan=lambda dump_debug_info=False: (_ for _ in ()).throw(
            PlanningError("boom")
        ),
    )
    with patch(
        "qt_ui.windows.mission.QPackageDialog.QMessageBox.critical"
    ) as mock_crit:
        QPackageDialog.add_flight(dialog, cast(Any, failing_flight))
    assert mock_crit.called
    assert package.waypoints is old_wps
    assert sibling._flight_plan_builder._flight_plan is sibling_plan_before
    assert failing_flight not in package.flights
    assert auto_create_disabled == []

    # Failed first flight on an empty package keeps Auto Create enabled.
    package.flights.clear()
    package.waypoints = None
    auto_create_disabled.clear()
    with patch(
        "qt_ui.windows.mission.QPackageDialog.QMessageBox.critical"
    ) as mock_crit:
        QPackageDialog.add_flight(dialog, cast(Any, failing_flight))
    assert mock_crit.called
    assert package.waypoints is None
    assert failing_flight not in package.flights
    assert auto_create_disabled == []

    captured = capsys.readouterr()
    assert "AttributeError" not in captured.err


def test_waypoint_tab_standoff_controls_apply_rollback_and_tab_refresh(
    capsys: Any,
) -> None:
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from dcs.mapping import Point
    from dcs.terrain import Caucasus
    from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QSpinBox
    from game.ato.flightplans.planningerror import PlanningError
    from game.ato.flighttype import FlightType
    from game.utils import nautical_miles
    from qt_ui.windows.mission.flight.QFlightPlanner import QFlightPlanner
    from qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab import (
        QFlightWaypointTab,
    )

    _app = QApplication.instance() or QApplication([])
    terrain = Caucasus()
    home_pos = Point(0, 0, terrain)
    tgt_pos = Point(nautical_miles(140).meters, 0, terrain)
    siaw = _fake_weapon("AGM-88J HARM", "{POBIT_F16V_SIAW}", WeaponType.ARM)
    member = SimpleNamespace(loadout=SimpleNamespace(pylons={4: siaw}))

    old_wps = object()
    old_builder = SimpleNamespace(_flight_plan=object())
    sib_plan = object()
    sib_recreated = {"count": 0}
    changed = {"count": 0}
    tot_updated = {"count": 0}

    class _FakeFlight:
        def __init__(self, **kwargs: Any) -> None:
            self.__dict__.update(kwargs)

    sibling: Any = _FakeFlight(
        flight_type=FlightType.STRIKE,
        is_helo=False,
        ingress_standoff=None,
        flight_plan=SimpleNamespace(is_custom=False),
        state=SimpleNamespace(is_waiting_for_start=True),
        _flight_plan_builder=SimpleNamespace(_flight_plan=sib_plan),
        recreate_flight_plan=lambda dump_debug_info=False: sib_recreated.__setitem__(
            "count", sib_recreated["count"] + 1
        ),
    )
    flight: Any = _FakeFlight(
        flight_type=FlightType.DEAD,
        is_helo=False,
        blue=True,
        ingress_standoff=None,
        departure=SimpleNamespace(position=home_pos),
        flight_plan=SimpleNamespace(is_custom=False),
        state=SimpleNamespace(is_waiting_for_start=True),
        iter_members=lambda: iter([member]),
        _flight_plan_builder=old_builder,
        recreate_flight_plan=lambda dump_debug_info=False: None,
    )
    package = SimpleNamespace(
        flights=[flight, sibling],
        waypoints=old_wps,
        target=SimpleNamespace(position=tgt_pos, is_friendly=lambda _p: False),
    )

    tab: Any = SimpleNamespace(
        flight=flight,
        package=package,
        package_model=SimpleNamespace(
            update_tot=lambda: tot_updated.__setitem__(
                "count", tot_updated["count"] + 1
            )
        ),
        ingress_standoff=QSpinBox(),
        apply_ingress_standoff=QPushButton("Apply"),
        standoff_info_label=QLabel(""),
        on_change=lambda: changed.__setitem__("count", changed["count"] + 1),
    )
    tab.ingress_standoff.setRange(0, 150)
    tab.ingress_standoff.setSingleStep(5)
    tab.ingress_standoff.setSuffix(" nm")
    tab.refresh_standoff_controls = (
        lambda: QFlightWaypointTab.refresh_standoff_controls(tab)
    )

    QFlightWaypointTab.refresh_standoff_controls(tab)
    assert tab.ingress_standoff.isEnabled()
    assert tab.ingress_standoff.value() == 0
    assert tab.ingress_standoff.specialValueText() == "Auto (75 nm)"
    assert "Auto: 75 nm" in tab.standoff_info_label.text()
    assert "Target: 140 nm" in tab.standoff_info_label.text()

    # Apply 95 nm override.
    tab.ingress_standoff.setValue(95)
    with patch(
        "qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab.EventStream.put_nowait"
    ):
        QFlightWaypointTab.on_apply_ingress_standoff(tab)
    assert flight.ingress_standoff == nautical_miles(95)
    assert package.waypoints is None
    assert sib_recreated["count"] == 1
    assert tot_updated["count"] == 1
    assert changed["count"] == 1

    # Rollback on PlanningError restores previous standoff, waypoints, and sibling plan.
    package.waypoints = old_wps
    sibling._flight_plan_builder._flight_plan = sib_plan
    flight.recreate_flight_plan = lambda dump_debug_info=False: (_ for _ in ()).throw(
        PlanningError("nope")
    )
    tab.ingress_standoff.setValue(120)
    with patch(
        "qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab.QMessageBox.critical"
    ) as mock_crit:
        QFlightWaypointTab.on_apply_ingress_standoff(tab)
    assert mock_crit.called
    assert flight.ingress_standoff == nautical_miles(95)
    assert package.waypoints is old_wps
    assert sibling._flight_plan_builder._flight_plan is sib_plan
    assert tab.ingress_standoff.value() == 95

    # Clearing back to 0 resets override to None and replans sibling before SEAD_ESCORT.
    order: list[tuple[str, bool]] = []
    flight.flight_type = FlightType.SEAD_ESCORT
    flight.recreate_flight_plan = lambda dump_debug_info=False: order.append(
        ("sead_escort", dump_debug_info)
    )
    sibling.recreate_flight_plan = lambda dump_debug_info=False: order.append(
        ("strike", dump_debug_info)
    )
    tab.ingress_standoff.setValue(0)
    with patch(
        "qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab.EventStream.put_nowait"
    ):
        QFlightWaypointTab.on_apply_ingress_standoff(tab)
    assert flight.ingress_standoff is None
    assert order == [("strike", True), ("sead_escort", False)]

    # Non-attack / non-waiting flights disable standoff controls.
    flight.state.is_waiting_for_start = False
    QFlightWaypointTab.refresh_standoff_controls(tab)
    assert not tab.ingress_standoff.isEnabled()
    assert not tab.apply_ingress_standoff.isEnabled()

    # QFlightPlanner._on_tab_changed refreshes standoff controls on Waypoints tab.
    refreshed = {"count": 0}
    wt = SimpleNamespace(
        refresh_standoff_controls=lambda: refreshed.__setitem__(
            "count", refreshed["count"] + 1
        )
    )
    planner: Any = SimpleNamespace(
        waypoint_tab=wt,
        widget=lambda idx: wt if idx == 2 else object(),
    )
    QFlightPlanner._on_tab_changed(planner, 1)
    assert refreshed["count"] == 0
    QFlightPlanner._on_tab_changed(planner, 2)
    assert refreshed["count"] == 1

    captured = capsys.readouterr()
    assert "AttributeError" not in captured.err


def test_waypoint_tab_confirm_recreate_clears_standoff_replans_and_rolls_back(
    capsys: Any,
) -> None:
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import (
        QApplication,
        QLabel,
        QMessageBox,
        QPushButton,
        QSpinBox,
    )
    from game.ato.flightplans.planningerror import PlanningError
    from game.ato.flighttype import FlightType
    from game.utils import nautical_miles
    from qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab import (
        QFlightWaypointTab,
    )

    _app = QApplication.instance() or QApplication([])

    class _FakeFlight:
        def __init__(self, **kwargs: Any) -> None:
            self.__dict__.update(kwargs)

        def set_flight_type(self, task: FlightType) -> None:
            self.flight_type = task

    old_wps = object()
    old_builder = SimpleNamespace(_flight_plan=object())
    sib_plan = object()
    plan_order: list[tuple[str, bool]] = []
    tot_updated = {"count": 0}
    emitted: list[Any] = []
    loadout_emitted = {"count": 0}
    member = SimpleNamespace(loadout=SimpleNamespace(is_custom=True, pylons={}))

    sibling: Any = _FakeFlight(
        flight_type=FlightType.STRIKE,
        is_helo=False,
        ingress_standoff=None,
        flight_plan=SimpleNamespace(is_custom=False),
        state=SimpleNamespace(is_waiting_for_start=True),
        iter_members=lambda: iter([]),
        _flight_plan_builder=SimpleNamespace(_flight_plan=sib_plan),
        recreate_flight_plan=lambda dump_debug_info=False: plan_order.append(
            ("strike", dump_debug_info)
        ),
    )
    flight: Any = _FakeFlight(
        flight_type=FlightType.DEAD,
        is_helo=False,
        blue=True,
        ingress_standoff=nautical_miles(90),
        flight_plan=SimpleNamespace(is_custom=False),
        state=SimpleNamespace(is_waiting_for_start=True),
        iter_members=lambda: iter([member]),
        _flight_plan_builder=old_builder,
        recreate_flight_plan=lambda dump_debug_info=False: plan_order.append(
            ("recreated", dump_debug_info)
        ),
    )
    package = SimpleNamespace(
        flights=[flight, sibling],
        waypoints=old_wps,
    )
    tab: Any = SimpleNamespace(
        flight=flight,
        package=package,
        package_model=SimpleNamespace(
            update_tot=lambda: tot_updated.__setitem__(
                "count", tot_updated["count"] + 1
            )
        ),
        ingress_standoff=QSpinBox(),
        apply_ingress_standoff=QPushButton("Apply"),
        standoff_info_label=QLabel(""),
        flight_waypoint_list=SimpleNamespace(update_list=lambda: None),
        loadout_changed=SimpleNamespace(
            emit=lambda: loadout_emitted.__setitem__(
                "count", loadout_emitted["count"] + 1
            )
        ),
        refresh_standoff_controls=lambda: None,
        on_change=lambda: None,
    )

    # Success: switching DEAD (90 nm) -> BARCAP clears standoff and replans sibling.
    with (
        patch(
            "qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Yes,
        ),
        patch(
            "qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab.EventStream.put_nowait",
            side_effect=emitted.append,
        ),
    ):
        QFlightWaypointTab.confirm_recreate(tab, FlightType.BARCAP)
    assert flight.flight_type is FlightType.BARCAP
    assert flight.ingress_standoff is None
    assert package.waypoints is None
    assert plan_order == [("recreated", True), ("strike", False)]
    assert tot_updated["count"] == 1
    assert loadout_emitted["count"] == 1
    assert len(emitted) == 1

    # Rollback on PlanningError restores flight_type, ingress_standoff, waypoints & sibling.
    flight.flight_type = FlightType.DEAD
    flight.ingress_standoff = nautical_miles(90)
    package.waypoints = old_wps
    sibling._flight_plan_builder._flight_plan = sib_plan
    flight.recreate_flight_plan = lambda dump_debug_info=False: (_ for _ in ()).throw(
        PlanningError("recreate boom")
    )
    with (
        patch(
            "qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Yes,
        ),
        patch(
            "qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab.QMessageBox.critical"
        ) as mock_crit,
    ):
        QFlightWaypointTab.confirm_recreate(tab, FlightType.BARCAP)
    assert mock_crit.called
    assert flight.flight_type is FlightType.DEAD
    assert flight.ingress_standoff == nautical_miles(90)
    assert package.waypoints is old_wps
    assert sibling._flight_plan_builder._flight_plan is sib_plan

    captured = capsys.readouterr()
    assert "AttributeError" not in captured.err


def test_standoff_spinner_minimum_widths_prevent_clipping(capsys: Any) -> None:
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from pathlib import Path
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication, QComboBox, QFrame, QWidget
    from qt_ui.uiconstants import EVENT_ICONS
    from qt_ui.windows.mission.flight.QFlightCreator import QFlightCreator
    from qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab import (
        QFlightWaypointTab,
    )

    app = cast(QApplication, QApplication.instance() or QApplication([]))
    prev_css = app.styleSheet()
    dcs_css = Path("resources/stylesheets/style-dcs.css").read_text(encoding="utf-8")
    app.setStyleSheet(dcs_css)
    try:
        # QFlightWaypointTab minimum width & inner lineEdit check under style-dcs.css.
        from game.ato.flighttype import FlightType

        fake_flight = SimpleNamespace(
            flight_type=FlightType.STRIKE,
            is_helo=False,
            blue=True,
            ingress_standoff=None,
            flight_plan=SimpleNamespace(waypoints=[]),
            state=SimpleNamespace(is_waiting_for_start=False),
            departure=SimpleNamespace(
                position=SimpleNamespace(distance_to_point=lambda _p: 0)
            ),
            iter_members=lambda: iter([]),
        )
        fake_pkg = SimpleNamespace(
            target=SimpleNamespace(
                mission_types=lambda for_player=None: [],
                is_friendly=lambda _p: False,
                position=None,
            ),
            flights=[fake_flight],
        )
        fake_wt: Any = QFlightWaypointTab.__new__(QFlightWaypointTab)
        QFrame.__init__(fake_wt)
        fake_wt.game = SimpleNamespace(
            settings=SimpleNamespace(plugin_option=lambda _n: False)
        )
        fake_wt.package = fake_pkg
        fake_wt.flight = fake_flight
        fake_wt.package_model = None
        fake_wt.recreate_buttons = []
        with patch(
            "qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab.QFlightWaypointList",
            return_value=QFrame(),
        ):
            fake_wt.init_ui()
        fake_wt.show()
        app.processEvents()
        wt_le = fake_wt.ingress_standoff.lineEdit()
        assert wt_le is not None
        wt_text_w = wt_le.fontMetrics().horizontalAdvance("Auto (Doctrine)")
        assert wt_le.contentsRect().width() >= wt_text_w + 8
        fake_wt.close()

        class _DummySelector(QComboBox):
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                super().__init__()
                self.aircraft_available = 0

            def update_items(self, *args: Any, **kwargs: Any) -> None:
                pass

        class _DummyRoster(QWidget):
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                super().__init__()
                self.roster = None
                self.pilots_changed = SimpleNamespace(
                    connect=lambda _fn: None, emit=lambda: None
                )

            def resize(self, *args: Any) -> None:
                pass

            def replace(self, *args: Any) -> None:
                pass

        fake_game = cast(
            Any,
            SimpleNamespace(
                theater=SimpleNamespace(controlpoints=[]),
                settings=SimpleNamespace(
                    default_start_type=SimpleNamespace(value="Cold"),
                    default_start_type_client=SimpleNamespace(value="Cold"),
                ),
                blue=SimpleNamespace(
                    air_wing=SimpleNamespace(best_available_aircrafts_for=lambda _t: [])
                ),
                red=SimpleNamespace(
                    air_wing=SimpleNamespace(best_available_aircrafts_for=lambda _t: [])
                ),
            ),
        )
        with (
            patch.dict(EVENT_ICONS, {"strike": QIcon()}, clear=False),
            patch(
                "qt_ui.windows.mission.flight.QFlightCreator.QFlightTypeComboBox",
                _DummySelector,
            ),
            patch(
                "qt_ui.windows.mission.flight.QFlightCreator.QAircraftTypeSelector",
                _DummySelector,
            ),
            patch(
                "qt_ui.windows.mission.flight.QFlightCreator.SquadronSelector",
                _DummySelector,
            ),
            patch(
                "qt_ui.windows.mission.flight.QFlightCreator.QArrivalAirfieldSelector",
                _DummySelector,
            ),
            patch(
                "qt_ui.windows.mission.flight.QFlightCreator.FlightRosterEditor",
                lambda *a, **k: _DummyRoster(),
            ),
            patch(
                "qt_ui.windows.mission.flight.QFlightCreator.QHBoxLayout.addLayout",
                lambda self, *a: None,
            ),
        ):
            creator = QFlightCreator(fake_game, cast(Any, fake_pkg), is_ownfor=True)
        creator.show()
        app.processEvents()
        cr_le = creator.standoff_spinner.lineEdit()
        assert cr_le is not None
        cr_text_w = cr_le.fontMetrics().horizontalAdvance("Auto (Doctrine)")
        assert creator.minimumWidth() >= 460
        assert cr_le.contentsRect().width() >= cr_text_w + 8
        creator.close()
    finally:
        app.setStyleSheet(prev_css)

    captured = capsys.readouterr()
    assert "AttributeError" not in captured.err


def test_pass_turn_emits_monotonic_progress_and_dialog_cleans_up() -> None:
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from game.game import Game
    from qt_ui.windows.turn_progress import run_turn_with_progress

    _app = QApplication.instance() or QApplication([])

    calls: list[tuple[str, int, int]] = []
    fake_game: Any = SimpleNamespace(
        turn=1,
        message=lambda *_a, **_k: None,
        blue=SimpleNamespace(
            end_turn=lambda _e: None,
            initialize_turn=lambda *_a, **_k: None,
        ),
        red=SimpleNamespace(
            end_turn=lambda _e: None,
            process_tgo_procurement=lambda _e: None,
            initialize_turn=lambda *_a, **_k: None,
        ),
        theater=SimpleNamespace(
            controlpoints=[],
            ground_objects=[],
            player_points=lambda: [],
        ),
        generate_conditions=lambda: None,
        check_win_loss=lambda: SimpleNamespace(name="CONTINUE"),
        set_bullseye=lambda: None,
        game_stats=SimpleNamespace(update=lambda _g: None),
        compute_threat_zones=lambda _e: None,
        refresh_motorpools=lambda *_a, **_k: None,
        compute_unculled_zones=lambda _e: None,
        _report_progress=Game._report_progress,
    )
    fake_game.finish_turn = lambda *a, **k: Game.finish_turn(fake_game, *a, **k)
    fake_game.initialize_turn = lambda *a, **k: Game.initialize_turn(fake_game, *a, **k)

    with (
        patch("game.theater.shipmovement.move_and_reparent_ships"),
        patch("game.server.EventStream.put_nowait"),
        patch("game.game.persistency.autosave"),
    ):
        Game.pass_turn(
            fake_game,
            no_action=True,
            progress_callback=lambda msg, step, total: calls.append((msg, step, total)),
        )

    assert calls
    assert all(msg for msg, _, _ in calls)
    steps = [step for _, step, _ in calls]
    assert steps == sorted(steps)
    assert steps[0] == 0
    assert steps[-1] == 10
    assert all(total == 10 for _, _, total in calls)
    assert any("OPFOR" in msg for msg, _, _ in calls)
    assert any("Blue" in msg for msg, _, _ in calls)
    assert any("Red" in msg for msg, _, _ in calls)
    assert any("Autosaving" in msg for msg, _, _ in calls)

    # run_turn_with_progress returns result on success.
    result = run_turn_with_progress(
        None,
        "Test",
        "Start",
        lambda cb: (cb("Mid", 5, 10), "ok")[1],
    )
    assert result == "ok"

    # run_turn_with_progress propagates exception and closes dialog cleanly.
    from PySide6.QtWidgets import QProgressDialog

    seen_dialogs: list[Any] = []

    class _TrackingDialog(QProgressDialog):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self.closed = False
            seen_dialogs.append(self)

        def close(self) -> bool:
            self.closed = True
            return super().close()

    with patch("qt_ui.windows.turn_progress.QProgressDialog", _TrackingDialog):
        with pytest.raises(RuntimeError, match="turn boom"):
            run_turn_with_progress(
                None,
                "Fail Test",
                "Start",
                lambda cb: (_ for _ in ()).throw(RuntimeError("turn boom")),
            )
    assert len(seen_dialogs) == 1
    assert seen_dialogs[0].closed is True


def test_package_filter_proxy_sorts_by_tot_and_updates_dynamically() -> None:
    import datetime
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    from qt_ui.models import AtoModel
    from qt_ui.widgets.ato import PackageFilterProxyModel

    _app = QApplication.instance() or QApplication([])

    class _FakePkg:
        def __init__(
            self,
            desc: str,
            target: str,
            tot: datetime.datetime | None,
            has_players: bool = False,
        ) -> None:
            self.package_description = desc
            self.target = SimpleNamespace(name=target)
            self.custom_name = None
            self.time_over_target = tot
            self.has_players = has_players
            self.auto_asap = False
            self.flights: list[Any] = []

    def _pkg(
        desc: str,
        target: str,
        tot: datetime.datetime | None,
        has_players: bool = False,
    ) -> Any:
        return _FakePkg(desc, target, tot, has_players)

    p_late = _pkg("BARCAP", "Kish Intl", datetime.datetime(2026, 1, 1, 10, 40, 0))
    p_mid_a = _pkg("Strike", "COYOTE", datetime.datetime(2026, 1, 1, 10, 18, 30), True)
    p_mid_b = _pkg("AEW&C", "Kish Intl", datetime.datetime(2026, 1, 1, 10, 26, 59))
    p_early = _pkg("AEW&C", "FOB Seerik", datetime.datetime(2026, 1, 1, 10, 9, 31))
    p_tie = _pkg("BARCAP", "FOB Seerik", datetime.datetime(2026, 1, 1, 10, 40, 0))
    p_none = _pkg("CAP", "NoTOT", None)

    class _DummySimController:
        def __init__(self) -> None:
            self.sim_update = SimpleNamespace(connect=lambda _fn: None)

        def paused_sim(self) -> Any:
            from contextlib import nullcontext

            return nullcontext()

    fake_gm: Any = SimpleNamespace(
        game=None,
        sim_controller=_DummySimController(),
    )
    fake_ato: Any = SimpleNamespace(
        packages=[p_mid_b, p_mid_a, p_late, p_early, p_tie, p_none]
    )
    ato_model = AtoModel(fake_gm, fake_ato)
    proxy = PackageFilterProxyModel()
    proxy.setSourceModel(ato_model)
    proxy.sort(0, Qt.SortOrder.AscendingOrder)

    def _ordered_targets() -> list[str]:
        return [
            proxy.index(r, 0).data(AtoModel.PackageRole).target.name
            for r in range(proxy.rowCount())
        ]

    # Chronological ascending TOT; equal 10:40:00 keeps creation order (Kish before Seerik);
    # None sorts last.
    ordered = [
        proxy.index(r, 0).data(AtoModel.PackageRole) for r in range(proxy.rowCount())
    ]
    assert ordered == [p_early, p_mid_a, p_mid_b, p_late, p_tie, p_none]

    # mapToSource stays aligned with sorted proxy rows.
    assert proxy.mapToSource(proxy.index(0, 0)).row() == 3
    assert proxy.mapToSource(proxy.index(1, 0)).row() == 1

    # Dynamic re-sort when TOT changes via PackageModel.set_tot / notify_package_tot_changed.
    pm_late = ato_model.get_package_model(ato_model.index(2, 0))
    pm_late.set_tot(datetime.datetime(2026, 1, 1, 10, 0, 0))
    ordered_after = [
        proxy.index(r, 0).data(AtoModel.PackageRole) for r in range(proxy.rowCount())
    ]
    assert ordered_after == [p_late, p_early, p_mid_a, p_mid_b, p_tie, p_none]

    # Filtering composes cleanly with TOT sorting.
    proxy.set_search_text("Kish")
    assert _ordered_targets() == ["Kish Intl", "Kish Intl"]
    proxy.set_search_text("")
    proxy.set_players_only(True)
    assert [
        proxy.index(r, 0).data(AtoModel.PackageRole) for r in range(proxy.rowCount())
    ] == [p_mid_a]
