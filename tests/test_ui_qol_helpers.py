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
