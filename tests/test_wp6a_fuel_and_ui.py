from __future__ import annotations

import os
import pickle
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from typing import Any, cast
from unittest.mock import patch

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox
from dcs.mapping import Point
from dcs.terrain.persiangulf import PersianGulf

from game import persistency
from game.ato.comm_plan import build_comm_plan_preview
from game.ato.flight import Flight
from game.ato.flightstate.incombat import InCombat
from game.ato.flightstate.navigating import Navigating
from game.ato.flighttype import FlightType
from game.ato.fuel_estimation import (
    compute_payload_fuel_summary,
    estimate_external_fuel_kg,
    format_endurance,
    format_fuel_mass,
)
from game.ato.loadouts import Loadout
from game.ato.package import Package
from game.coords import (
    format_latlon_ddm,
    format_point_coordinates,
    latlon_to_mgrs,
    leg_distance_nm_and_bearing,
)
from game.dcs.aircrafttype import AircraftType
from game.debriefing import Debriefing
from game.debriefing_history import TurnDebriefRecord
from game.missiongenerator.aircraft.bingoestimator import BingoEstimator
from game.theater import Player
from game.unitmap import UnitMap
from game.utils import nautical_miles
from qt_ui.models import GameModel, PackageModel
from qt_ui.simcontroller import SimController
from qt_ui.windows.QDebriefingWindow import QDebriefingWindow
from qt_ui.windows.finances.QFinancesMenu import (
    QFinancesMenu,
    compute_pending_expenses,
)
from qt_ui.windows.mission.QPackageDialog import (
    QPackageDialog,
    SignedDurationSpinBox,
    format_delta_tot,
)
from qt_ui.windows.mission.flight.payload.QFlightPayloadTab import QFlightPayloadTab
from qt_ui.windows.mission.flight.settings.QCommsEditor import QCommsEditor
from qt_ui.windows.mission.flight.waypoints.QFlightWaypointInfoBox import (
    QFlightWaypointInfoBox,
)
from qt_ui.windows.mission.flight.waypoints.QFlightWaypointList import (
    QFlightWaypointList,
)
from qt_ui.windows.mission.flight.waypoints.QFlightWaypointTab import QFlightWaypointTab
from qt_ui.windows.notes.QNotesWindow import (
    NOTE_TEMPLATES,
    QNotesWindow,
    resolve_kneeboard_folder,
)
from qt_ui.windows.settings.QSettingsWindow import QSettingsWindow
from qt_ui.windows.stats.QStatsWindow import QStatsWindow
from qt_ui.widgets.ato import QAirTaskingOrderPanel

REAL_SAVE = Path(
    r"C:\Users\ericw\Saved Games\DCS\Retribution\Saves\scenic_route_combined.retribution"
)
DCS_SAVED_GAMES = r"C:\Users\ericw\Saved Games\DCS"
DCS_INSTALL = r"D:\DCS World\DCS World"


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    from qt_ui import liberation_theme, uiconstants

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    liberation_theme.set_theme_index(0)
    uiconstants.load_icons()
    uiconstants.load_event_icons()
    return cast(QApplication, app)


@pytest.fixture(scope="module", autouse=True)
def _setup_persistency() -> None:
    persistency.setup(DCS_SAVED_GAMES, True, 16880)


@pytest.fixture()
def loaded_game() -> Any:
    if not REAL_SAVE.exists():
        pytest.skip(f"Real save not found: {REAL_SAVE}")
    persistency.setup(DCS_SAVED_GAMES, True, 16880)
    game = persistency.load_game(str(REAL_SAVE))
    assert game is not None
    return game


def _find_any_flight(game: Any) -> tuple[Package, Flight]:
    for coalition in (game.blue, game.red):
        for pkg in coalition.ato.packages:
            if pkg.flights:
                return pkg, pkg.flights[0]
    pytest.skip("No flights present in loaded save")


# ---------------------------------------------------------------------------
# 1. Liberation v14.1.0 fuel data & fallback tests
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "aircraft_name,expected_cruise",
    [
        ("A-10A Thunderbolt II", 12.0),
        ("A-10C Thunderbolt II (Suite 3)", 12.0),
        ("A-10C Thunderbolt II (Suite 7)", 12.0),
        ("A-4E Skyhawk", 7.7),
        ("AV-8B Harrier II Night Attack", 11.0),
        ("F-14A Tomcat (Block 135-GR Early)", 13.0),
        ("F-14A Tomcat (Block 135-GR Late)", 13.0),
        ("F-14B Tomcat", 13.0),
        ("F-15C Eagle", 11.0),
        ("F-15E Strike Eagle (Suite 4+)", 14.0),
        ("F-15EX", 12.5),
        ("F-15EX (CFTs)", 13.5),
        ("F-22A Raptor", 14.0),
    ],
)
def test_fuel_profiles_loaded(aircraft_name: str, expected_cruise: float) -> None:
    ac = AircraftType.named(aircraft_name)
    assert ac.fuel_consumption is not None
    fc = ac.fuel_consumption
    assert fc.taxi > 0
    assert fc.climb > 0
    assert fc.cruise == pytest.approx(expected_cruise)
    assert fc.combat > 0
    assert fc.min_safe > 0


def test_missing_fuel_profile_graceful_fallback() -> None:
    ac = AircraftType.named("[CH] TB-2 UCAV")
    assert ac.fuel_consumption is None

    terrain = PersianGulf()
    est = BingoEstimator(
        fuel_consumption=None,
        arrival=Point(0, 0, terrain),
        divert=None,
        waypoints=[],
    )
    assert est.estimate_bingo() >= 0
    assert est.estimate_joker() >= est.estimate_bingo()


def test_payload_fuel_summary_fallback_and_incombat(loaded_game: Any) -> None:
    pkg, flight = _find_any_flight(loaded_game)
    member = flight.roster.members[0]
    summary = compute_payload_fuel_summary(flight, member)
    assert summary.internal_fuel_kg >= 0
    assert summary.total_fuel_kg >= summary.internal_fuel_kg
    assert summary.stores_weight_kg >= 0
    assert format_endurance(None) == "N/A"
    assert format_fuel_mass(1000, use_lbs=True).endswith("lbs")
    assert format_fuel_mass(1000, use_lbs=False).endswith("kg")

    # Test missing fuel consumption path explicitly
    orig_fc = flight.unit_type.fuel_consumption
    object.__setattr__(flight.unit_type, "fuel_consumption", None)
    try:
        no_fc_summary = compute_payload_fuel_summary(flight, member)
        assert no_fc_summary.has_fuel_profile is False
        assert no_fc_summary.estimated_range_nm is None
        assert no_fc_summary.estimated_endurance_minutes is None
    finally:
        object.__setattr__(flight.unit_type, "fuel_consumption", orig_fc)

    # Test InCombat.estimate_fuel() and InFlight final-leg fix
    if len(flight.flight_plan.waypoints) >= 2:
        nav = Navigating(flight, loaded_game.settings, 1)
        f_nav = nav.estimate_fuel_at_current_waypoint()
        incombat = InCombat(nav, cast(Any, None))
        assert incombat.estimate_fuel() == pytest.approx(f_nav)
        if flight.unit_type.fuel_consumption is not None:
            # Must deduct taxi + leg 0->1 fuel
            assert f_nav < flight.fuel


def test_external_fuel_tank_detection() -> None:
    from game.data.weapons import Weapon

    fpu8a = Weapon.with_clsid("{FPU_8A_FUEL_TANK}")
    if fpu8a is not None:
        ext_kg = estimate_external_fuel_kg(fpu8a)
        assert ext_kg > 500.0
        # Fuel mass must never exceed total store weight
        assert ext_kg <= float(fpu8a.pydcs_data["weight"])
    assert estimate_external_fuel_kg(None) == 0.0


# ---------------------------------------------------------------------------
# 2. Coordinate / bearing / MGRS math tests
# ---------------------------------------------------------------------------
def test_leg_distance_and_bearing_edge_cases() -> None:
    terrain = PersianGulf()
    p0 = Point(0.0, 0.0, terrain)
    dist, brg = leg_distance_nm_and_bearing(p0, p0)
    assert dist == 0.0
    assert brg is None

    p_north = Point(1852.0 * 10.0, 0.0, terrain)
    dist_n, brg_n = leg_distance_nm_and_bearing(p0, p_north)
    assert dist_n == pytest.approx(10.0, rel=0.05)
    assert brg_n is not None
    assert 0 <= brg_n < 360


def test_format_latlon_ddm_and_rollover() -> None:
    assert "N 26° 12.500'" in format_latlon_ddm(26.0 + 12.5 / 60.0, 56.25)
    assert "S 10°" in format_latlon_ddm(-10.5, -20.5)
    assert "W 020°" in format_latlon_ddm(-10.5, -20.5)
    # Minute rounding carry-over: 59.9999' -> next degree 00.000'
    rollover = format_latlon_ddm(25.0 + 59.9999 / 60.0, 55.0)
    assert "N 26° 00.000'" in rollover


def test_latlon_to_mgrs_and_polar() -> None:
    # Dubai area (Persian Gulf) -> zone 40R
    mgrs_dubai = latlon_to_mgrs(25.2532, 55.3657)
    assert mgrs_dubai.startswith("40R ")
    # Norway 32V exception
    mgrs_norway = latlon_to_mgrs(60.3913, 5.3221)
    assert mgrs_norway.startswith("32V ")
    # Polar latitudes
    assert latlon_to_mgrs(85.0, 10.0) == "N/A (Polar)"
    assert latlon_to_mgrs(-85.0, 10.0) == "N/A (Polar)"
    assert latlon_to_mgrs(float("nan"), 10.0) == "N/A"


# ---------------------------------------------------------------------------
# 3. Flight & Package cloning safety tests
# ---------------------------------------------------------------------------
def test_clone_flight_deep_copy_and_exhaustion(loaded_game: Any) -> None:
    pkg, flight = _find_any_flight(loaded_game)
    sq = flight.squadron
    sq.untasked_aircraft = max(sq.untasked_aircraft, flight.count)
    orig_standoff = nautical_miles(35)
    flight.ingress_standoff = orig_standoff
    flight.props["TEST_KEY"] = "orig"
    orig_wpt_count = len(flight.flight_plan.waypoints)
    orig_untasked = sq.untasked_aircraft

    clone = Flight.clone_flight(flight)
    assert clone is not flight
    assert clone.flight_plan.flight is clone
    assert len(clone.flight_plan.waypoints) == orig_wpt_count
    assert sq.untasked_aircraft == orig_untasked - flight.count

    # Mutate clone; original must remain unaffected
    clone.props["TEST_KEY"] = "cloned"
    clone.ingress_standoff = nautical_miles(70)
    clone.roster.members[0].loadout.pylons[99] = None
    assert flight.props["TEST_KEY"] == "orig"
    assert flight.ingress_standoff == orig_standoff
    assert 99 not in flight.roster.members[0].loadout.pylons

    # Clean up clone inventory
    clone.return_pilots_and_aircraft()
    assert sq.untasked_aircraft == orig_untasked

    # Exhaustion must raise ValueError cleanly without leaking
    sq.untasked_aircraft = 0
    reason = Flight.clone_block_reason(flight)
    assert reason is not None
    with pytest.raises(ValueError):
        Flight.clone_flight(flight)
    assert sq.untasked_aircraft == 0


def test_clone_package_aggregate_and_escort_guard(loaded_game: Any) -> None:
    pkg, flight = _find_any_flight(loaded_game)
    sq = flight.squadron
    # Guarantee insufficient spare aircraft across package
    for f in pkg.flights:
        f.squadron.untasked_aircraft = 0
    cloneable, skipped = Package.analyze_clone(pkg)
    assert cloneable == []
    assert len(skipped) == len(pkg.flights)
    with pytest.raises(ValueError):
        Package.clone_package(pkg)

    # Full clone works when enough aircraft/pilots exist
    for f in pkg.flights:
        f.squadron.untasked_aircraft += f.count
    sq.untasked_aircraft = max(
        sq.untasked_aircraft, sum(f.count for f in pkg.flights if f.squadron is sq)
    )
    cloneable, skipped = Package.analyze_clone(pkg)
    assert len(cloneable) == len(pkg.flights)
    assert skipped == []
    cloned_pkg = Package.clone_package(pkg)
    assert cloned_pkg is not pkg
    assert len(cloned_pkg.flights) == len(pkg.flights)
    for cf in list(cloned_pkg.flights):
        cloned_pkg.remove_flight(cf)


# ---------------------------------------------------------------------------
# 4. Debriefing history & legacy save compatibility
# ---------------------------------------------------------------------------
def test_debriefing_history_and_legacy_setstate(loaded_game: Any) -> None:
    # Simulate legacy save lacking debriefing_history
    assert hasattr(loaded_game, "debriefing_history")
    delattr(loaded_game, "debriefing_history")
    state = dict(loaded_game.__dict__)
    loaded_game.__setstate__(state)
    assert loaded_game.debriefing_history == []

    # Record a debriefing summary and verify pickle-friendly plain types
    debrief = Debriefing({"mission_ended": True}, loaded_game, UnitMap())
    rec = TurnDebriefRecord.from_debriefing(debrief)
    assert rec.turn == loaded_game.turn
    assert rec.mission_ended is True
    assert pickle.loads(pickle.dumps(rec)) == rec


# ---------------------------------------------------------------------------
# 5. Offscreen Qt widget/window smoke tests against real save
# ---------------------------------------------------------------------------
def test_offscreen_ui_widgets_smoke(
    qapp: QApplication, loaded_game: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    gm = GameModel(loaded_game, sim_controller=SimController(loaded_game))
    pkg, flight = _find_any_flight(loaded_game)
    pm = PackageModel(pkg, gm)

    # ATO panel preserves Recalculate Packages button
    ato_panel = QAirTaskingOrderPanel(gm)
    assert hasattr(ato_panel.package_panel, "recalculate_packages_button")
    assert hasattr(ato_panel.package_panel, "search_input")

    # Package dialog + TOT timeline strip + Δ TOT spinbox
    pkg_dlg = QPackageDialog(gm, pm)
    assert hasattr(pkg_dlg, "clone_flight_button")
    assert hasattr(pkg_dlg, "tot_timeline")
    assert format_delta_tot(-90) == "-01:30"
    assert format_delta_tot(150) == "+02:30"
    spin = SignedDurationSpinBox()
    assert spin.valueFromText("-02:30") == -150
    css_path = Path("resources/stylesheets/style-dcs.css")
    if css_path.exists():
        orig_ss = qapp.styleSheet()
        try:
            qapp.setStyleSheet(css_path.read_text(encoding="utf-8"))
            styled_spin = SignedDurationSpinBox()
            styled_spin.resize(
                styled_spin.minimumWidth(), styled_spin.sizeHint().height()
            )
            styled_spin.show()
            qapp.processEvents()
            assert styled_spin.minimumWidth() >= 116
            le = styled_spin.lineEdit()
            assert le is not None
            max_text_w = max(
                le.fontMetrics().horizontalAdvance(s) for s in ("+59:59", "-59:59")
            )
            assert le.contentsRect().width() >= max_text_w
            styled_spin.close()
        finally:
            qapp.setStyleSheet(orig_ss)
    pkg_dlg.close()

    # Payload summary bar live refresh
    payload_tab = QFlightPayloadTab(flight, loaded_game)
    orig_text = payload_tab.summary_bar.fuel_label.text()
    cast(Any, payload_tab.fuel_selector.fuel).setValue(
        max(0, payload_tab.fuel_selector.fuel.value() // 2)
    )
    payload_tab.refresh_summary()
    assert payload_tab.summary_bar.fuel_label.text() != orig_text
    cast(Any, payload_tab.fuel_selector.unit).setCurrentIndex(0)
    assert "kg" in payload_tab.summary_bar.fuel_label.text()

    # Waypoint list (no fixed width, 6 cols incl. Dist/Brg) & info box (DDM/MGRS)
    wpt_tab = QFlightWaypointTab(loaded_game, pkg, flight, package_model=pm)
    wpt_list = cast(QFlightWaypointList, wpt_tab.flight_waypoint_list)
    wpt_model = cast(Any, wpt_list.model)
    assert wpt_model.columnCount() == 6
    assert wpt_list.maximumWidth() > 10000
    assert wpt_model.item(0, 3).text() == "—"
    assert wpt_model.item(0, 4).text() == "—"
    assert wpt_tab.waypoint_info_box.ddm_label.text() != ""
    assert wpt_tab.waypoint_info_box.mgrs_label.text() != ""
    assert hasattr(wpt_tab, "ingress_standoff")

    info_box = QFlightWaypointInfoBox()
    if flight.flight_plan.waypoints:
        info_box.set_flight_waypoint(flight.flight_plan.waypoints[0])
        ddm_txt, mgrs_txt = format_point_coordinates(
            flight.flight_plan.waypoints[0].position
        )
        assert info_box.ddm_label.text() == ddm_txt
        assert info_box.mgrs_label.text() == mgrs_txt

    # Comm plan preview card
    comms = QCommsEditor(flight, gm)
    preview_txt = build_comm_plan_preview(flight, loaded_game)
    assert "Airfields:" in preview_txt
    assert "AWACS:" in preview_txt
    assert "Tankers:" in preview_txt
    assert "JTAC:" in preview_txt
    assert comms.comm_plan_preview.isReadOnly()
    assert comms.comm_plan_preview.toPlainText() == preview_txt

    # Debriefing window with history selector (skips duplicate current turn)
    debrief = Debriefing({"mission_ended": True}, loaded_game, UnitMap())
    rec_current = TurnDebriefRecord.from_debriefing(debrief)
    rec_prev = TurnDebriefRecord(
        turn=max(0, loaded_game.turn - 1),
        date_iso="2005-07-04",
        mission_ended=True,
        blue=rec_current.blue,
        red=rec_current.red,
    )
    loaded_game.debriefing_history = [rec_prev, rec_current]
    debrief_win = QDebriefingWindow(debrief)
    assert debrief_win.turn_selector.count() == 2
    debrief_win.on_turn_selected(1)
    debrief_win.on_turn_selected(0)

    # Stats window with BDA History & Squadrons/Pilots tabs
    stats_win = QStatsWindow(loaded_game)
    assert stats_win.tabview.count() == 4
    # Turn 0 empty history state
    loaded_game.debriefing_history = []
    empty_stats_win = QStatsWindow(loaded_game)
    assert empty_stats_win.tabview.count() == 4

    # Finances window scrollable + pending orders + projection
    fin_summary = compute_pending_expenses(loaded_game, Player.BLUE)
    assert fin_summary.projected_next_turn_balance == pytest.approx(
        fin_summary.current_budget + fin_summary.next_turn_income
    )
    fin_win = QFinancesMenu(loaded_game)
    assert fin_win.projected_balance_label is not None

    # Notes window: dirty tracking, template insert, Cancel/Save, Open Kneeboard Folder
    notes_win = QNotesWindow(loaded_game)
    assert not notes_win.is_dirty
    notes_win.insert_template(next(iter(NOTE_TEMPLATES)))
    assert bool(notes_win.is_dirty) is True
    assert notes_win.windowTitle() == "Notes *"
    with patch.object(
        QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel
    ):
        notes_win.reject()
    assert bool(notes_win.is_dirty) is True
    with patch.object(
        QMessageBox, "question", return_value=QMessageBox.StandardButton.Save
    ):
        notes_win.close()
    assert loaded_game.notes == notes_win.textbox.toPlainText()
    assert resolve_kneeboard_folder() is not None
    with patch.object(
        persistency, "base_path", side_effect=AssertionError("unconfigured")
    ):
        assert resolve_kneeboard_folder() is None

    # Settings window: live search filter & restore + plugin descriptions
    settings_win = QSettingsWindow(loaded_game)
    sw = settings_win.settings_widget
    sw.search_input.setText("zzzz_nonexistent_option_12345")
    hidden_count = sum(
        sw.categoryList.isRowHidden(r) for r in range(sw.categoryModel.rowCount())
    )
    assert hidden_count == sw.categoryModel.rowCount()
    sw.search_input.clear()
    hidden_after_clear = sum(
        sw.categoryList.isRowHidden(r) for r in range(sw.categoryModel.rowCount())
    )
    assert hidden_after_clear == 0
    assert len(sw.pluginsPage.plugins_box.plugin_map) > 0

    err = capsys.readouterr().err
    assert "AttributeError" not in err


def test_clone_custom_flight_and_player_slot_isolation(loaded_game: Any) -> None:
    from game.ato.flightplans.custom import Builder as CustomBuilder

    pkg, flight = _find_any_flight(loaded_game)
    sq = flight.squadron
    sq.untasked_aircraft = max(sq.untasked_aircraft, flight.count * 2)

    # Mark lead as player and ensure a unique AI pilot is available
    src_pilot = flight.roster.members[0].pilot
    if src_pilot is not None:
        src_pilot.player = True

    flight.degrade_to_custom_flight_plan()
    assert isinstance(flight._flight_plan_builder, CustomBuilder)
    orig_wpt_count = len(flight.flight_plan.waypoints)

    clone = Flight.clone_flight(flight)
    try:
        assert isinstance(clone._flight_plan_builder, CustomBuilder)
        assert clone.flight_plan.flight is clone
        assert clone.roster.members[0].pilot is not src_pilot
        if src_pilot is not None and clone.roster.members[0].pilot is not None:
            assert not clone.roster.members[0].pilot.player
        # Recreating the cloned custom plan must preserve all copied waypoints
        clone.recreate_flight_plan()
        assert len(clone.flight_plan.waypoints) == orig_wpt_count
    finally:
        clone.return_pilots_and_aircraft()
        if src_pilot is not None:
            src_pilot.player = False


def test_comm_plan_includes_airfield_atc_and_clone_add_failure_rollback(
    loaded_game: Any,
) -> None:
    # Verify real airfield ATC/TACAN data surfaces in comm plan preview
    found_atc = False
    for coalition in (loaded_game.blue, loaded_game.red):
        for pkg in coalition.ato.packages:
            for fl in pkg.flights:
                if getattr(fl.departure, "airport", None) is not None:
                    preview = build_comm_plan_preview(fl, loaded_game)
                    if "ATC " in preview:
                        found_atc = True
                        break
            if found_atc:
                break
        if found_atc:
            break
    assert found_atc

    # Verify _build_cloned_package rolls back cf if add_flight raises
    pkg, flight = _find_any_flight(loaded_game)
    sq = flight.squadron
    sq.untasked_aircraft = max(sq.untasked_aircraft, flight.count * 2)
    before = sq.untasked_aircraft
    with patch.object(Package, "add_flight", side_effect=RuntimeError("boom")):
        with pytest.raises(RuntimeError, match="boom"):
            Package._build_cloned_package(pkg, [flight])
    assert sq.untasked_aircraft == before


def test_notes_insert_template_respects_cursor_context(
    qapp: QApplication, loaded_game: Any
) -> None:
    notes_win = QNotesWindow(loaded_game)
    notes_win.textbox.setPlainText("Header\n\nFooter")
    cursor = notes_win.textbox.textCursor()
    cursor.setPosition(len("Header\n\n"))
    notes_win.textbox.setTextCursor(cursor)
    notes_win.insert_template("Turn Plan")
    text = notes_win.textbox.toPlainText()
    assert "Header\n\n=== TURN PLAN ===" in text
    assert text.endswith("Footer")
    with patch.object(
        QMessageBox, "question", return_value=QMessageBox.StandardButton.Discard
    ):
        notes_win.close()


def test_payload_overweight_warning(qapp: QApplication, loaded_game: Any) -> None:
    from game.ato import fuel_estimation

    pkg, flight = _find_any_flight(loaded_game)
    orig_profiles = dict(fuel_estimation.AIRCRAFT_WEIGHT_PROFILES_KG)
    ac_id = flight.unit_type.dcs_unit_type.id
    # Force low MTOW so current gross weight triggers OVERWEIGHT
    fuel_estimation.AIRCRAFT_WEIGHT_PROFILES_KG[ac_id] = (10000.0, 10001.0)
    try:
        payload_tab = QFlightPayloadTab(flight, loaded_game)
        assert "OVERWEIGHT" in payload_tab.summary_bar.weight_label.text()
        assert payload_tab.summary_bar.warning_label.isVisible() or (
            "OVERWEIGHT" in payload_tab.summary_bar.warning_label.text()
        )
    finally:
        fuel_estimation.AIRCRAFT_WEIGHT_PROFILES_KG.clear()
        fuel_estimation.AIRCRAFT_WEIGHT_PROFILES_KG.update(orig_profiles)


def test_settings_preserves_invert_sync(qapp: QApplication, loaded_game: Any) -> None:
    from game.settings import BooleanOption, Settings

    settings_win = QSettingsWindow(loaded_game)
    sw = settings_win.settings_widget
    # Pick the first BooleanOption and verify update_from_settings honors invert=True
    for page in sw.pages.values():
        page_layout = cast(Any, page.layout)
        for group in page_layout.widgets:
            grp_layout = cast(Any, group.layout)
            fields = list(Settings.fields(grp_layout.page, grp_layout.section))
            for name, desc in fields:
                if isinstance(desc, BooleanOption):
                    cb = grp_layout.settings_map[name]
                    orig_val = loaded_game.settings.__dict__[name]
                    inv_desc = BooleanOption(
                        page=desc.page,
                        section=desc.section,
                        text=desc.text,
                        detail=desc.detail,
                        tooltip=desc.tooltip,
                        invert=True,
                        causes_expensive_game_update=desc.causes_expensive_game_update,
                    )
                    patched_fields = [
                        (n, inv_desc if n == name else d) for n, d in fields
                    ]
                    with patch.object(Settings, "fields", return_value=patched_fields):
                        loaded_game.settings.__dict__[name] = True
                        grp_layout.update_from_settings()
                        assert cb.isChecked() is False
                        loaded_game.settings.__dict__[name] = False
                        grp_layout.update_from_settings()
                        assert cb.isChecked() is True
                    loaded_game.settings.__dict__[name] = orig_val
                    grp_layout.update_from_settings()
                    return
    pytest.fail("No BooleanOption found in Settings")
