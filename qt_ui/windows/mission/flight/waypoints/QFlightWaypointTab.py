from __future__ import annotations

import logging
from typing import Iterable, List, Optional, TYPE_CHECKING

from PySide6.QtCore import Signal, Qt, QModelIndex
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from game import Game
from game.ato.flight import Flight
from game.ato.flightplans.custom import Builder as CustomBuilder, CustomFlightPlan
from game.ato.flightplans.formationattack import FormationAttackFlightPlan
from game.ato.flightplans.planningerror import PlanningError
from game.ato.flightplans.waypointbuilder import WaypointBuilder
from game.ato.flighttype import FlightType
from game.ato.flightwaypoint import FlightWaypoint
from game.ato.flightwaypointtype import FlightWaypointType
from game.flightplan.standoff import (
    flight_standoff_range,
    is_standoff_eligible,
    package_standoff_setting,
)
from game.server import EventStream
from game.sim import GameUpdateEvents
from game.utils import feet, meters, nautical_miles
from game.ato.loadouts import Loadout
from game.ato.package import Package
from game.theater import Player
from qt_ui.blocksignals import block_signals
from qt_ui.windows.mission.flight.waypoints.QFlightWaypointInfoBox import (
    QFlightWaypointInfoBox,
)
from qt_ui.windows.mission.flight.waypoints.QFlightWaypointList import (
    QFlightWaypointList,
)
from qt_ui.windows.mission.flight.waypoints.QPredefinedWaypointSelectionWindow import (
    QPredefinedWaypointSelectionWindow,
)
from qt_ui.windows.mission.flight.waypoints.waypoint_helpers import (
    insert_waypoints_after_row,
)

if TYPE_CHECKING:
    from qt_ui.models import PackageModel


class QFlightWaypointTab(QFrame):
    loadout_changed = Signal()

    # Waypoint types whose altitude the bulk setter must not touch. Their altitude is
    # tied to something other than the en-route cruise band, so overwriting it with a
    # cruise MSL would break the flight plan:
    #   * Takeoff / pattern / landing points are tied to the airfield.
    #   * Divert and cargo-stop points are alternate landing fields.
    #   * Target points carry the target's own elevation (used for attack geometry).
    #   * Pickup / dropoff zones are ground-level helo landing zones.
    #   * Refuel / recovery-tanker points are tied to the tanker's orbit altitude.
    #   * Bullseye is a fixed map reference, not a flown waypoint.
    BULK_ALTITUDE_SKIP_TYPES = frozenset(
        {
            FlightWaypointType.TAKEOFF,
            FlightWaypointType.DESCENT_POINT,
            FlightWaypointType.LANDING_POINT,
            FlightWaypointType.DIVERT,
            FlightWaypointType.CARGO_STOP,
            FlightWaypointType.TARGET_POINT,
            FlightWaypointType.TARGET_GROUP_LOC,
            FlightWaypointType.TARGET_SHIP,
            FlightWaypointType.PICKUP_ZONE,
            FlightWaypointType.DROPOFF_ZONE,
            FlightWaypointType.REFUEL,
            FlightWaypointType.RECOVERY_TANKER,
            FlightWaypointType.BULLSEYE,
        }
    )

    def __init__(
        self,
        game: Game,
        package: Package,
        flight: Flight,
        package_model: Optional[PackageModel] = None,
    ):
        super(QFlightWaypointTab, self).__init__()
        self.game = game
        self.coalition = game.coalition_for(player=Player.BLUE)
        self.package = package
        self.flight = flight
        self.package_model = package_model

        self.flight_waypoint_list: Optional[QFlightWaypointList] = None
        self.rtb_waypoint: Optional[QPushButton] = None
        self.delete_selected: Optional[QPushButton] = None
        self.add_nav_waypoint: Optional[QPushButton] = None
        self.open_fast_waypoint_button: Optional[QPushButton] = None
        self.recreate_buttons: List[QPushButton] = []
        self.init_ui()

    def init_ui(self):
        layout = QGridLayout()
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 0)

        self.flight_waypoint_list = QFlightWaypointList(self.package, self.flight)
        sel_model = (
            self.flight_waypoint_list.selectionModel()
            if hasattr(self.flight_waypoint_list, "selectionModel")
            else None
        )
        if sel_model is not None:
            sel_model.currentRowChanged.connect(self._update_waypoint_info_box)
        layout.addWidget(self.flight_waypoint_list, 0, 0)

        self.waypoint_info_box = QFlightWaypointInfoBox()
        layout.addWidget(self.waypoint_info_box, 1, 0)

        rlayout = QVBoxLayout()
        layout.addLayout(rlayout, 0, 1, 2, 1)

        rlayout.addWidget(QLabel("<strong>Altitude :</strong>"))
        rlayout.addWidget(QLabel("<small>Set all en-route waypoints</small>"))
        bulk_alt_layout = QHBoxLayout()
        self.bulk_altitude = QSpinBox()
        self.bulk_altitude.setMinimum(0)
        self.bulk_altitude.setMaximum(40000)
        self.bulk_altitude.setSingleStep(1000)
        self.bulk_altitude.setValue(self._default_bulk_altitude())
        self.bulk_altitude.setSuffix(" ft")
        self.bulk_altitude.setToolTip(
            "Apply this MSL altitude to every en-route waypoint. Takeoff, landing, "
            "divert, target, landing-zone, tanker, and ground (AGL) waypoints are "
            "left unchanged."
        )
        bulk_alt_layout.addWidget(self.bulk_altitude)
        self.apply_bulk_altitude = QPushButton("Apply to all")
        self.apply_bulk_altitude.clicked.connect(self.on_apply_bulk_altitude)
        bulk_alt_layout.addWidget(self.apply_bulk_altitude)
        rlayout.addLayout(bulk_alt_layout)

        rlayout.addWidget(QLabel("<strong>Ingress Standoff :</strong>"))
        self.standoff_info_label = QLabel("")
        rlayout.addWidget(self.standoff_info_label)
        standoff_layout = QHBoxLayout()
        self.ingress_standoff = QSpinBox()
        self.ingress_standoff.setRange(0, 150)
        self.ingress_standoff.setSingleStep(5)
        self.ingress_standoff.setSuffix(" nm")
        self.ingress_standoff.setSpecialValueText("Auto (Doctrine)")
        self.ingress_standoff.ensurePolished()
        standoff_le = self.ingress_standoff.lineEdit()
        standoff_text_w = max(
            self.ingress_standoff.fontMetrics().horizontalAdvance("Auto (Doctrine)"),
            (
                standoff_le.fontMetrics().horizontalAdvance("Auto (Doctrine)")
                if standoff_le is not None
                else 0
            ),
        )
        standoff_min_w = max(180, standoff_text_w + 56)
        # Override style-dcs.css's global `QSpinBox { min-width: 40px; }`.
        self.ingress_standoff.setStyleSheet(
            f"QSpinBox {{ min-width: {standoff_min_w}px; }}"
        )
        self.ingress_standoff.setMinimumWidth(standoff_min_w)
        if standoff_le is not None:
            standoff_le.home(False)
        self.ingress_standoff.setToolTip(
            "Override the package ingress standoff distance in nautical miles. "
            "Set to 0 to use automatic doctrine/weapon standoff."
        )
        standoff_layout.addWidget(self.ingress_standoff)
        self.apply_ingress_standoff = QPushButton("Apply")
        self.apply_ingress_standoff.clicked.connect(self.on_apply_ingress_standoff)
        standoff_layout.addWidget(self.apply_ingress_standoff)
        rlayout.addLayout(standoff_layout)

        rlayout.addWidget(QLabel("<strong>Generator :</strong>"))
        rlayout.addWidget(QLabel("<small>AI compatible</small>"))

        self.recreate_buttons.clear()
        for task in self.package.target.mission_types(for_player=Player.BLUE):
            if task == FlightType.AIR_ASSAULT and not self.game.settings.plugin_option(
                "ctld"
            ):
                # Only add Air Assault if ctld plugin is enabled
                continue

            def make_closure(arg):
                def closure():
                    return self.confirm_recreate(arg)

                return closure

            button = QPushButton(f"Recreate as {task}")
            button.clicked.connect(make_closure(task))
            rlayout.addWidget(button)
            self.recreate_buttons.append(button)

        self.add_nav_waypoint = QPushButton("Insert NAV point")
        self.add_nav_waypoint.clicked.connect(self.on_add_nav)
        rlayout.addWidget(self.add_nav_waypoint)

        rlayout.addWidget(QLabel("<strong>Advanced : </strong>"))
        rlayout.addWidget(QLabel("<small>Do not use for AI flights</small>"))

        self.rtb_waypoint = QPushButton("Add RTB Waypoint")
        self.rtb_waypoint.clicked.connect(self.on_rtb_waypoint)
        rlayout.addWidget(self.rtb_waypoint)

        self.delete_selected = QPushButton("Delete Selected")
        self.delete_selected.clicked.connect(self.on_delete_waypoint)
        rlayout.addWidget(self.delete_selected)

        self.open_fast_waypoint_button = QPushButton("Add Waypoint")
        self.open_fast_waypoint_button.clicked.connect(self.on_fast_waypoint)
        rlayout.addWidget(self.open_fast_waypoint_button)
        rlayout.addStretch()
        self.setLayout(layout)
        self.refresh_standoff_controls()
        self._update_waypoint_info_box()

    def _update_waypoint_info_box(self, *_args) -> None:
        if self.flight_waypoint_list is None or not hasattr(self, "waypoint_info_box"):
            return
        waypoints = self.flight.flight_plan.waypoints
        if not waypoints:
            return
        row = (
            self.flight_waypoint_list.currentIndex().row()
            if hasattr(self.flight_waypoint_list, "currentIndex")
            else 0
        )
        if row < 0 or row >= len(waypoints):
            row = 0
        self.waypoint_info_box.set_flight_waypoint(waypoints[row])

    def on_add_nav(self):
        selected = self.flight_waypoint_list.selectedIndexes()
        if not selected:
            return
        index: QModelIndex = selected[0]
        self.flight_waypoint_list.setCurrentIndex(index)
        wpt: FlightWaypoint = self.flight_waypoint_list.model.data(
            index, Qt.ItemDataRole.UserRole
        )
        next_wpt: Optional[FlightWaypoint] = None
        if index.row() + 1 < self.flight_waypoint_list.model.rowCount():
            next_wpt = self.flight_waypoint_list.model.data(
                index.siblingAtRow(index.row() + 1), Qt.ItemDataRole.UserRole
            )
        if not self.flight.flight_plan.layout.add_waypoint(wpt, next_wpt):
            QMessageBox.critical(
                QWidget(),
                "Failed to add NAV waypoint",
                "Could not insert a new waypoint given the currently selected waypoint.\n"
                "Please select a different waypoint to insert the new NAV waypoint.",
            )
        else:
            self.flight_waypoint_list.model.insertRow(
                self.flight_waypoint_list.model.rowCount()
            )
            self.on_change()

    def on_delete_waypoint(self):
        waypoints = []
        selection = self.flight_waypoint_list.selectionModel()
        for selected_row in selection.selectedIndexes():
            if selected_row.row() > 0:
                waypoints.append(self.flight.flight_plan.waypoints[selected_row.row()])
        for waypoint in waypoints:
            self.delete_waypoint(waypoint)
        self.on_change()

    def delete_waypoint(self, waypoint: FlightWaypoint) -> None:
        # Need to degrade to a custom flight plan and remove the waypoint.
        # If the waypoint is a target waypoint and is not the last target
        # waypoint, we don't need to degrade.
        fp = self.flight.flight_plan
        if isinstance(fp, FormationAttackFlightPlan):
            is_target = waypoint in fp.target_area_waypoint.targets
            count = len(fp.target_area_waypoint.targets)
            if is_target and count > 1:
                fp.target_area_waypoint.targets.remove(waypoint)
                return
        model = self.flight_waypoint_list.model
        if fp.layout.delete_waypoint(waypoint):
            model.removeRow(model.rowCount() - 1)
            return

        if not self.flight.flight_plan.is_custom:
            confirmed = self.confirm_degrade()
            if not confirmed:
                return
        model.removeRow(model.rowCount() - 1)
        self.degrade_to_custom_flight_plan()
        assert isinstance(self.flight.flight_plan, CustomFlightPlan)
        self.flight.flight_plan.layout.custom_waypoints.remove(waypoint)

    def confirm_degrade(self, parent: Optional[QWidget] = None) -> bool:
        result = QMessageBox.warning(
            parent if parent else self,
            "Degrade flight-plan?",
            "Deleting the selected waypoint(s) will require degradation to a custom flight-plan. "
            "A custom flight-plan will no longer respect the TOTs of the package.<br><br>"
            "<b>Are you sure you wish to continue?</b>",
            QMessageBox.StandardButton.Yes,
            QMessageBox.StandardButton.No,
        )
        return result == QMessageBox.StandardButton.Yes

    def on_fast_waypoint(self):
        selected = self.flight_waypoint_list.selectedIndexes()
        insert_after_row = selected[0].row() if selected else 0
        self.subwindow = QPredefinedWaypointSelectionWindow(
            self.game,
            self.flight,
            self.flight_waypoint_list,
            insert_after_row=insert_after_row,
        )
        self.subwindow.waypoints_added.connect(self.on_waypoints_added)
        self.subwindow.show()

    def on_waypoints_added(
        self,
        waypoints: Iterable[FlightWaypoint],
        insert_after_row: Optional[int] = None,
    ) -> None:
        new_waypoints = list(waypoints)
        if not new_waypoints:
            return
        self.degrade_to_custom_flight_plan()
        custom_wpts = self.flight.flight_plan.layout.custom_waypoints
        row = len(custom_wpts) if insert_after_row is None else insert_after_row
        first_new_row = insert_waypoints_after_row(custom_wpts, new_waypoints, row)
        self.add_rows(len(new_waypoints))
        self.flight_waypoint_list.setCurrentIndex(
            self.flight_waypoint_list.model.index(first_new_row, 0)
        )

    def add_rows(self, count: int) -> None:
        rc = self.flight_waypoint_list.model.rowCount()
        self.flight_waypoint_list.model.insertRows(rc, count)
        self.on_change()

    def on_rtb_waypoint(self):
        rtb = WaypointBuilder(self.flight).land(self.flight.arrival)
        self.degrade_to_custom_flight_plan()
        assert isinstance(self.flight.flight_plan, CustomFlightPlan)
        self.flight.flight_plan.layout.custom_waypoints.append(rtb)
        self.add_rows(1)

    def degrade_to_custom_flight_plan(self) -> None:
        if not isinstance(self.flight.flight_plan, CustomFlightPlan):
            self.flight.degrade_to_custom_flight_plan()

    def confirm_recreate(self, task: FlightType) -> None:
        result = QMessageBox.question(
            self,
            "Regenerate flight?",
            (
                "Changing the flight type will reset its flight plan. Do you want "
                "to continue?"
            ),
            QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        original_task = self.flight.flight_type
        if result == QMessageBox.StandardButton.Yes:
            original_standoff = getattr(self.flight, "ingress_standoff", None)
            original_waypoints = self.package.waypoints
            original_setting = package_standoff_setting(self.package)
            original_loadouts = [
                (member, member.loadout) for member in self.flight.iter_members()
            ]
            original_builder = self.flight._flight_plan_builder
            original_plans = [
                (f, f._flight_plan_builder._flight_plan) for f in self.package.flights
            ]
            self.flight.set_flight_type(task)
            if not is_standoff_eligible(task, self.flight.is_helo):
                self.flight.ingress_standoff = None
            for member in self.flight.iter_members():
                if not member.loadout.is_custom:
                    member.loadout = Loadout.default_for(self.flight)
            replan_siblings = (
                original_waypoints is not None
                and package_standoff_setting(self.package) != original_setting
            )
            try:
                if replan_siblings:
                    self.package.waypoints = None
                    siblings = [
                        sibling
                        for sibling in self.package.flights
                        if sibling is not self.flight
                        and not isinstance(sibling._flight_plan_builder, CustomBuilder)
                        and sibling.state.is_waiting_for_start
                    ]
                    plan_order = sorted(
                        [self.flight, *siblings],
                        key=lambda f: f.flight_type
                        in {FlightType.ESCORT, FlightType.SEAD_ESCORT},
                    )
                    for idx, planned in enumerate(plan_order):
                        planned.recreate_flight_plan(dump_debug_info=(idx == 0))
                else:
                    self.flight.recreate_flight_plan(dump_debug_info=True)
            except PlanningError as ex:
                self.flight.set_flight_type(original_task)
                self.flight.ingress_standoff = original_standoff
                self.flight._flight_plan_builder = original_builder
                self.package.waypoints = original_waypoints
                for f, plan in original_plans:
                    f._flight_plan_builder._flight_plan = plan
                for member, loadout in original_loadouts:
                    member.loadout = loadout
                logging.exception("Could not recreate flight")
                QMessageBox.critical(
                    self,
                    "Could not recreate flight",
                    str(ex),
                    QMessageBox.StandardButton.Ok,
                )
            else:
                if replan_siblings:
                    if self.package_model is not None:
                        self.package_model.update_tot()
                    EventStream.put_nowait(
                        GameUpdateEvents().update_flights_in_package(self.package)
                    )
                self.loadout_changed.emit()
            self.refresh_standoff_controls()
            self.flight_waypoint_list.update_list()
            self.on_change()

    def refresh_standoff_controls(self) -> None:
        eligible = (
            is_standoff_eligible(self.flight.flight_type, self.flight.is_helo)
            and not self.package.target.is_friendly(self.flight.blue)
            and self.flight.state.is_waiting_for_start
        )
        auto_dist = flight_standoff_range(self.flight)
        auto_nm = min(150, round(auto_dist.nautical_miles)) if auto_dist else 0
        self.ingress_standoff.setSpecialValueText(
            f"Auto ({auto_nm} nm)" if auto_nm > 0 else "Auto (Doctrine)"
        )
        override = getattr(self.flight, "ingress_standoff", None)
        value = (
            min(150, max(1, round(override.nautical_miles)))
            if (override is not None and override.meters > 0)
            else 0
        )
        with block_signals(self.ingress_standoff):
            self.ingress_standoff.setValue(value)
        if value == 0 and (le := self.ingress_standoff.lineEdit()) is not None:
            le.home(False)
        self.ingress_standoff.setEnabled(eligible)
        self.apply_ingress_standoff.setEnabled(eligible)
        if not eligible:
            self.standoff_info_label.setText("<small>N/A for this flight</small>")
        else:
            target_nm = round(
                meters(
                    self.flight.departure.position.distance_to_point(
                        self.package.target.position
                    )
                ).nautical_miles
            )
            auto_text = f"{auto_nm} nm" if auto_nm > 0 else "Doctrine"
            self.standoff_info_label.setText(
                f"<small>Auto: {auto_text} · Target: {target_nm} nm</small>"
            )

    def on_apply_ingress_standoff(self) -> None:
        if not self.apply_ingress_standoff.isEnabled():
            return
        was_custom = isinstance(self.flight.flight_plan, CustomFlightPlan)
        if was_custom:
            result = QMessageBox.question(
                self,
                "Regenerate custom flight plan?",
                (
                    f"Applying ingress standoff will regenerate this custom flight "
                    f"plan as {self.flight.flight_type}. Do you want to continue?"
                ),
                QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if result != QMessageBox.StandardButton.Yes:
                self.refresh_standoff_controls()
                return

        old_standoff = getattr(self.flight, "ingress_standoff", None)
        old_waypoints = self.package.waypoints
        old_builder = self.flight._flight_plan_builder
        old_plans = [
            (f, f._flight_plan_builder._flight_plan) for f in self.package.flights
        ]

        val = self.ingress_standoff.value()
        self.flight.ingress_standoff = nautical_miles(val) if val > 0 else None
        if was_custom:
            self.flight.set_flight_type(self.flight.flight_type)
        self.package.waypoints = None

        try:
            siblings = [
                sibling
                for sibling in self.package.flights
                if sibling is not self.flight
                and not isinstance(sibling._flight_plan_builder, CustomBuilder)
                and sibling.state.is_waiting_for_start
            ]
            plan_order = sorted(
                [self.flight, *siblings],
                key=lambda f: f.flight_type
                in {FlightType.ESCORT, FlightType.SEAD_ESCORT},
            )
            for idx, planned in enumerate(plan_order):
                planned.recreate_flight_plan(dump_debug_info=(idx == 0))
        except PlanningError as ex:
            self.flight.ingress_standoff = old_standoff
            self.flight._flight_plan_builder = old_builder
            self.package.waypoints = old_waypoints
            for f, plan in old_plans:
                f._flight_plan_builder._flight_plan = plan
            self.refresh_standoff_controls()
            logging.exception("Could not update ingress standoff")
            QMessageBox.critical(
                self,
                "Could not update ingress standoff",
                str(ex),
                QMessageBox.StandardButton.Ok,
            )
        else:
            if self.package_model is not None:
                self.package_model.update_tot()
            EventStream.put_nowait(
                GameUpdateEvents().update_flights_in_package(self.package)
            )
            self.refresh_standoff_controls()
            self.on_change()

    def _is_bulk_editable(self, waypoint: FlightWaypoint) -> bool:
        # Skip pattern waypoints and any AGL/ground-referenced point (takeoff and
        # landing are RADIO, alt 0) so the bulk set only moves the en-route legs.
        if waypoint.waypoint_type in self.BULK_ALTITUDE_SKIP_TYPES:
            return False
        return waypoint.alt_type != "RADIO"

    def _default_bulk_altitude(self) -> int:
        # Seed the spinner with the highest en-route altitude already planned so the
        # control opens on a sensible value rather than zero.
        altitudes = [
            round(wpt.alt.feet)
            for wpt in self.flight.flight_plan.waypoints
            if self._is_bulk_editable(wpt)
        ]
        return max(altitudes, default=0)

    def on_apply_bulk_altitude(self) -> None:
        altitude = feet(self.bulk_altitude.value())
        changed = False
        for waypoint in self.flight.flight_plan.waypoints:
            if self._is_bulk_editable(waypoint):
                waypoint.alt = altitude
                changed = True
        if changed:
            self.on_change()

    def on_change(self):
        self.flight_waypoint_list.update_list()
        self.flight_waypoint_list.on_changed()
        self._update_waypoint_info_box()
        self.update()
