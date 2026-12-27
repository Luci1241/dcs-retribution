"""Dialogs for creating and editing ATO packages."""

import logging
from datetime import timedelta
from typing import Optional

from PySide6.QtCore import QItemSelection, QTime, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTimeEdit,
    QVBoxLayout,
    QLineEdit,
    QWidget,
)

from game.ato.flight import Flight
from game.ato.flightplans.custom import Builder as CustomBuilder
from game.ato.flightplans.planningerror import PlanningError
from game.ato.flighttype import FlightType
from game.ato.package import Package
from game.flightplan.standoff import package_standoff_setting
from game.game import Game
from game.radio.radios import RadioFrequency
from game.server import EventStream
from game.sim import GameUpdateEvents
from game.theater.missiontarget import MissionTarget
from qt_ui.blocksignals import block_signals
from qt_ui.models import GameModel, PackageModel
from qt_ui.uiconstants import EVENT_ICONS
from qt_ui.widgets.QFrequencyWidget import QFrequencyWidget
from qt_ui.widgets.ato import QFlightList
from qt_ui.windows.QRadioFrequencyDialog import QRadioFrequencyDialog
from qt_ui.windows.mission.QAutoCreateDialog import QAutoCreateDialog
from qt_ui.windows.mission.flight.QFlightCreator import QFlightCreator


def format_delta_tot(seconds: int) -> str:
    sign = "-" if seconds < 0 else "+"
    total = abs(int(seconds))
    mins, secs = divmod(total, 60)
    return f"{sign}{mins:02d}:{secs:02d}"


class SignedDurationSpinBox(QSpinBox):
    """Spinbox representing a signed TOT offset in seconds (displayed as ±mm:ss)."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setRange(-3540, 3540)
        self.setSingleStep(30)
        self.ensurePolished()
        le = self.lineEdit()
        samples = ("+59:59", "-59:59")
        text_w = max(
            max(self.fontMetrics().horizontalAdvance(s) for s in samples),
            (
                max(le.fontMetrics().horizontalAdvance(s) for s in samples)
                if le is not None
                else 0
            ),
        )
        min_w = max(116, text_w + 56)
        self.setStyleSheet(
            f"QSpinBox {{ min-width: {min_w}px; padding: 4px 6px; }}"
            "QSpinBox QLineEdit { padding: 0px 2px; border: none; background: transparent; }"
        )
        self.setMinimumWidth(min_w)
        if le is not None:
            le.home(False)
        self.setToolTip(
            "Time offset relative to package TOT (negative = ahead, positive = behind)."
        )

    def textFromValue(self, value: int) -> str:
        return format_delta_tot(value)

    def valueFromText(self, text: str) -> int:
        raw = text.strip()
        if not raw:
            return 0
        sign = -1 if raw.startswith("-") else 1
        raw = raw.lstrip("+-").strip()
        try:
            if ":" in raw:
                mins_s, secs_s = raw.split(":", 1)
                return sign * (int(mins_s) * 60 + int(secs_s))
            return sign * int(raw)
        except ValueError:
            return self.value()


class PackageTotTimelineStrip(QFrame):
    """Compact chronological TOT timeline readout + selected flight Δ TOT editor."""

    delta_tot_changed = Signal(int)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setStyleSheet(
            "PackageTotTimelineStrip {"
            "  background-color: #1D2731;"
            "  border: 1px solid #435466;"
            "  border-radius: 3px;"
            "}"
        )
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 6, 8, 6)
        root.setSpacing(4)

        top = QHBoxLayout()
        title = QLabel("<b>Package TOT Timeline</b>")
        title.setProperty("style", "text-sm")
        top.addWidget(title)
        top.addStretch()

        delta_label = QLabel("Selected Flight Δ TOT:")
        delta_label.setProperty("style", "text-sm")
        top.addWidget(delta_label)

        self.delta_spinbox = SignedDurationSpinBox(self)
        self.delta_spinbox.setEnabled(False)
        self.delta_spinbox.valueChanged.connect(self.delta_tot_changed)
        top.addWidget(self.delta_spinbox)

        self.reset_delta_btn = QPushButton("0")
        self.reset_delta_btn.setMaximumWidth(28)
        self.reset_delta_btn.setToolTip("Reset selected flight Δ TOT to +00:00")
        self.reset_delta_btn.setEnabled(False)
        self.reset_delta_btn.clicked.connect(lambda: self.delta_spinbox.setValue(0))
        top.addWidget(self.reset_delta_btn)
        root.addLayout(top)

        self.strip_container = QWidget()
        self.strip_layout = QHBoxLayout(self.strip_container)
        self.strip_layout.setContentsMargins(0, 0, 0, 0)
        self.strip_layout.setSpacing(6)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setFixedHeight(44)
        self.scroll.setWidget(self.strip_container)
        root.addWidget(self.scroll)

    def refresh(self, package: Package, selected_flight: Optional[Flight]) -> None:
        while self.strip_layout.count():
            item = self.strip_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        flights = list(package.flights)
        if not flights:
            empty = QLabel("No flights in package")
            empty.setProperty("style", "text-sm")
            empty.setStyleSheet("color: #B7C0C6;")
            self.strip_layout.addWidget(empty)
            self.strip_layout.addStretch()
        else:

            def _sort_key(fl: Flight):
                try:
                    return fl.flight_plan.tot
                except Exception:
                    return package.time_over_target + fl.flight_plan.tot_offset

            for fl in sorted(flights, key=_sort_key):
                offset_s = round(fl.flight_plan.tot_offset.total_seconds())
                try:
                    fl_tot = fl.flight_plan.tot
                    tot_txt = f"{fl_tot:%H:%M:%S}"
                except Exception:
                    tot_txt = "--:--:--"
                cs = (
                    f"{fl.callsign.name} {fl.callsign.nr}"
                    if fl.callsign is not None
                    else (fl.custom_name or fl.unit_type.display_name)
                )
                badge = QLabel(
                    f"<b>{fl.flight_type.value}</b> {cs} · {tot_txt} "
                    f"(Δ {format_delta_tot(offset_s)})"
                )
                try:
                    start_txt = f"{fl.flight_plan.startup_time():%H:%M:%S}"
                    to_txt = f"{fl.flight_plan.takeoff_time():%H:%M:%S}"
                    badge.setToolTip(
                        f"{cs} ({fl.flight_type.value})\n"
                        f"Startup: {start_txt} · Takeoff: {to_txt} · TOT: {tot_txt}"
                    )
                except Exception:
                    pass
                badge.setProperty("style", "text-xs")
                is_sel = fl is selected_flight
                border = "#3592C4" if is_sel else "#435466"
                bg = "#2C3E4C" if is_sel else "#14202B"
                badge.setStyleSheet(
                    f"QLabel {{ background: {bg}; border: 1px solid {border}; "
                    "border-radius: 3px; padding: 3px 7px; color: #FFFFFF; }}"
                )
                self.strip_layout.addWidget(badge)
            self.strip_layout.addStretch()

        editable = (
            selected_flight is not None and selected_flight.state.is_waiting_for_start
        )
        with block_signals(self.delta_spinbox):
            if selected_flight is not None:
                secs = round(selected_flight.flight_plan.tot_offset.total_seconds())
                self.delta_spinbox.setValue(max(-3540, min(3540, secs)))
            else:
                self.delta_spinbox.setValue(0)
        self.delta_spinbox.setEnabled(editable)
        self.reset_delta_btn.setEnabled(editable)


class QPackageDialog(QDialog):
    """Base package management dialog.

    The dialogs for creating a new package and editing an existing dialog are
    very similar, and this implements the shared behavior.
    """

    #: Emitted when a change is made to the package.
    package_changed = Signal()

    def __init__(self, game_model: GameModel, model: PackageModel, parent=None) -> None:
        super().__init__(parent)
        self.game_model = game_model
        self.package_model = model
        self.add_flight_dialog: Optional[QFlightCreator] = None

        self.setMinimumSize(1000, 440)
        self.setWindowTitle(
            f"Mission Package: {self.package_model.mission_target.name}"
        )
        self.setWindowIcon(EVENT_ICONS["strike"])

        self.layout = QVBoxLayout()

        self.summary_row = QHBoxLayout()
        self.layout.addLayout(self.summary_row)

        self.package_type_column = QVBoxLayout()
        self.summary_row.addLayout(self.package_type_column)

        package_type_row = QHBoxLayout()
        self.package_type_label = QLabel("Package Type:")
        self.package_type_text = QLabel(self.package_model.description)
        # noinspection PyUnresolvedReferences
        self.package_changed.connect(self.on_package_changed)
        package_type_row.addWidget(self.package_type_label)
        package_type_row.addWidget(self.package_type_text)
        self.package_type_column.addLayout(package_type_row)

        self.summary_row.addStretch(1)

        self.package_name_column = QHBoxLayout()
        self.summary_row.addLayout(self.package_name_column)
        self.package_name_label = QLabel("Package Name:")
        self.package_name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.package_name_text = QLineEdit(self.package_model.package.custom_name)
        self.package_name_text.textChanged.connect(self.on_change_name)
        self.package_name_column.addWidget(self.package_name_label)
        self.package_name_column.addWidget(self.package_name_text)

        self.summary_row.addStretch(1)

        self.tot_column = QHBoxLayout()
        self.summary_row.addLayout(self.tot_column)

        self.tot_label = QLabel("Time Over Target:")
        self.tot_column.addWidget(self.tot_label)

        self.tot_spinner = QTimeEdit(self.tot_qtime())
        self.tot_spinner.setMinimumTime(QTime(0, 0))
        self.tot_spinner.setDisplayFormat("hh:mm:ss")
        self.tot_spinner.timeChanged.connect(self.save_tot)
        self.tot_spinner.setToolTip("Package TOT relative to mission TOT")
        self.tot_spinner.setEnabled(
            not self.package_model.package.auto_asap
            and self.package_model.package.all_flights_waiting_for_start()
        )
        self.tot_column.addWidget(self.tot_spinner)

        self.auto_asap = QCheckBox("ASAP")
        self.auto_asap.setToolTip(
            "Sets the package TOT to the earliest time that all flights can "
            "arrive at the target."
        )
        self.auto_asap.setChecked(self.package_model.package.auto_asap)
        self.auto_asap.setEnabled(
            self.package_model.package.all_flights_waiting_for_start()
        )
        self.auto_asap.toggled.connect(self.set_asap)
        self.tot_column.addWidget(self.auto_asap)

        self.tot_help_label = QLabel(
            '<a href="https://github.com/dcs-retribution/dcs-retribution/wiki/Mission-planning"><span style="color:#FFFFFF;">Help</span></a>'
        )
        self.tot_help_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tot_help_label.setOpenExternalLinks(True)
        self.tot_column.addWidget(self.tot_help_label)

        self.tot_timeline = PackageTotTimelineStrip(self)
        self.tot_timeline.delta_tot_changed.connect(self.on_delta_tot_changed)
        self.layout.addWidget(self.tot_timeline)

        self.package_view = QFlightList(self.game_model, self.package_model)
        self.package_view.selectionModel().selectionChanged.connect(
            self.on_selection_changed
        )
        self.layout.addWidget(self.package_view)

        self.button_layout = QHBoxLayout()
        self.layout.addLayout(self.button_layout)

        self.add_flight_button = QPushButton("Add Flight")
        self.add_flight_button.clicked.connect(self.on_add_flight)
        self.button_layout.addWidget(self.add_flight_button)

        self.clone_flight_button = QPushButton("Clone Selected")
        self.clone_flight_button.setProperty("style", "btn-success")
        self.clone_flight_button.clicked.connect(self.on_clone_flight)
        self.clone_flight_button.setEnabled(False)
        self.button_layout.addWidget(self.clone_flight_button)

        self.delete_flight_button = QPushButton("Delete Selected")
        self.delete_flight_button.setProperty("style", "btn-danger")
        self.delete_flight_button.clicked.connect(self.on_delete_flight)
        self.delete_flight_button.setEnabled(model.rowCount() > 0)
        self.button_layout.addWidget(self.delete_flight_button)

        self.auto_create_button = QPushButton("Auto Create")
        self.auto_create_button.setDisabled(len(list(self.package_model.flights)) > 0)
        self.auto_create_button.clicked.connect(self.on_auto_create)
        self.button_layout.addWidget(self.auto_create_button)

        self.button_layout.addStretch()

        self.freq_widget = QFrequencyWidget(self.package_model.package, game_model)
        self.button_layout.addWidget(self.freq_widget)

        self.button_layout.addStretch()

        self.setLayout(self.layout)

        self.package_model.tot_changed.connect(self.update_tot)

        self.accepted.connect(self.on_save)
        self.finished.connect(self.on_close)
        self.rejected.connect(self.on_cancel)
        self._refresh_clone_button()
        self.tot_timeline.refresh(
            self.package_model.package, self.package_view.selected_item
        )

    @property
    def game(self) -> Game:
        return self.game_model.game

    def tot_qtime(self) -> QTime:
        tot = self.package_model.package.time_over_target
        return QTime(tot.hour, tot.minute, tot.second)

    def on_cancel(self) -> None:
        pass

    def on_close(self, _result) -> None:
        EventStream.put_nowait(
            GameUpdateEvents().update_flights_in_package(self.package_model.package)
        )

    def on_save(self) -> None:
        # TODO: Cache package start state and only update if valid
        if not self.package_valid():
            return
        self.save_tot()

    def save_tot(self) -> None:
        # TODO: This is going to break horribly around midnight.
        time = self.tot_spinner.time()
        self.package_model.set_tot(
            self.package_model.package.time_over_target.replace(
                hour=time.hour(), minute=time.minute(), second=time.second()
            )
        )

    def set_asap(self, checked: bool) -> None:
        self.package_model.set_asap(checked)
        self.tot_spinner.setEnabled(not self.package_model.package.auto_asap)
        self.update_tot()

    def update_tot(self) -> None:
        with block_signals(self.tot_spinner):
            self.tot_spinner.setTime(self.tot_qtime())
        if hasattr(self, "tot_timeline"):
            self.tot_timeline.refresh(
                self.package_model.package, self.package_view.selected_item
            )

    def _refresh_clone_button(self) -> None:
        if not hasattr(self, "clone_flight_button"):
            return
        selected = self.package_view.selected_item
        if selected is None:
            self.clone_flight_button.setEnabled(False)
            self.clone_flight_button.setToolTip("Select a flight to clone.")
            return
        reason = Flight.clone_block_reason(selected)
        self.clone_flight_button.setEnabled(reason is None)
        self.clone_flight_button.setToolTip(
            reason if reason is not None else "Clone the selected flight."
        )

    def on_clone_flight(self) -> None:
        flight = self.package_view.selected_item
        if flight is None:
            return
        try:
            clone = Flight.clone_flight(flight)
        except ValueError as ve:
            QMessageBox.warning(
                self, "Can't clone flight", f"Cannot clone flight:\n\n{ve}"
            )
            self._refresh_clone_button()
            return
        self.package_model.add_flight(clone)
        self.package_model.update_tot()
        EventStream.put_nowait(GameUpdateEvents().new_flight(clone))
        self.package_changed.emit()

    def on_delta_tot_changed(self, seconds: int) -> None:
        flight = self.package_view.selected_item
        if flight is None or not flight.state.is_waiting_for_start:
            return
        flight.flight_plan.tot_offset = timedelta(seconds=seconds)
        self.package_model.update_tot()
        self.package_changed.emit()

    def on_selection_changed(
        self, selected: QItemSelection, _deselected: QItemSelection
    ) -> None:
        """Updates the state of the delete and clone buttons and TOT strip."""
        self.delete_flight_button.setEnabled(not selected.empty())
        self._refresh_clone_button()
        if hasattr(self, "tot_timeline"):
            self.tot_timeline.refresh(
                self.package_model.package, self.package_view.selected_item
            )

    def on_add_flight(self) -> None:
        """Opens the new flight dialog."""
        self.add_flight_dialog = QFlightCreator(
            self.game,
            self.package_model.package,
            is_ownfor=self.game_model.is_ownfor,
            parent=self.window(),
        )
        self.add_flight_dialog.created.connect(self.add_flight)
        self.add_flight_dialog.show()

    def add_flight(self, flight: Flight) -> None:
        """Adds the new flight to the package."""
        package = self.package_model.package
        old_waypoints = package.waypoints
        old_setting = package_standoff_setting(package)
        existing_flights = list(package.flights)
        old_plans = [(f, f._flight_plan_builder._flight_plan) for f in existing_flights]

        self.package_model.add_flight(flight)
        replan_package = (
            old_waypoints is not None
            and package_standoff_setting(package) != old_setting
        )
        try:
            updated_siblings: list[Flight] = []
            if replan_package:
                package.waypoints = None
                to_replan = [
                    sibling
                    for sibling in existing_flights
                    if not isinstance(sibling._flight_plan_builder, CustomBuilder)
                    and sibling.state.is_waiting_for_start
                ]
                plan_order = sorted(
                    [flight, *to_replan],
                    key=lambda f: f.flight_type
                    in {FlightType.ESCORT, FlightType.SEAD_ESCORT},
                )
                for planned in plan_order:
                    planned.recreate_flight_plan(dump_debug_info=False)
                    if planned is not flight:
                        updated_siblings.append(planned)
            else:
                flight.recreate_flight_plan()
            self.package_model.update_tot()
            events = GameUpdateEvents().new_flight(flight)
            for sibling in updated_siblings:
                events.update_flight(sibling)
            EventStream.put_nowait(events)
        except PlanningError as ex:
            package.waypoints = old_waypoints
            for f, plan in old_plans:
                f._flight_plan_builder._flight_plan = plan
            self.package_model.delete_flight(flight)
            logging.exception("Could not create flight")
            QMessageBox.critical(
                self, "Could not create flight", str(ex), QMessageBox.StandardButton.Ok
            )
        else:
            self.auto_create_button.setDisabled(True)
        # noinspection PyUnresolvedReferences
        self.package_changed.emit()

    def on_delete_flight(self) -> None:
        """Removes the selected flight from the package."""
        flight = self.package_view.selected_item
        if flight is None:
            logging.error(f"Cannot delete flight when no flight is selected.")
            return
        package = self.package_model.package
        old_waypoints = package.waypoints
        old_setting = package_standoff_setting(package)
        old_index = package.flights.index(flight)
        remaining = [f for f in package.flights if f is not flight]
        old_plans = [(f, f._flight_plan_builder._flight_plan) for f in remaining]
        was_cancelable = flight.state.cancelable
        replanned = False
        if remaining and old_waypoints is not None:
            to_replan = sorted(
                [
                    sibling
                    for sibling in remaining
                    if not isinstance(sibling._flight_plan_builder, CustomBuilder)
                    and sibling.state.is_waiting_for_start
                ],
                key=lambda f: f.flight_type
                in {FlightType.ESCORT, FlightType.SEAD_ESCORT},
            )
            if to_replan:
                # Validate replanning against the package WITHOUT mutating/canceling
                # the flight first, so any exception leaves everything untouched.
                planning_error: Optional[PlanningError] = None
                package.flights.remove(flight)
                try:
                    new_setting = package_standoff_setting(package)
                    if new_setting != old_setting:
                        package.waypoints = None
                        for sibling in to_replan:
                            sibling.recreate_flight_plan(dump_debug_info=False)
                        replanned = True
                except PlanningError as ex:
                    package.waypoints = old_waypoints
                    for f, plan in old_plans:
                        f._flight_plan_builder._flight_plan = plan
                    planning_error = ex
                except Exception:
                    package.waypoints = old_waypoints
                    for f, plan in old_plans:
                        f._flight_plan_builder._flight_plan = plan
                    raise
                finally:
                    package.flights.insert(old_index, flight)

                if planning_error is not None:
                    logging.error(
                        "Could not replan package after deleting flight",
                        exc_info=planning_error,
                    )
                    QMessageBox.critical(
                        self,
                        "Could not replan package",
                        str(planning_error),
                        QMessageBox.StandardButton.Ok,
                    )
                    return

        self.package_model.cancel_or_abort_flight(flight)
        if not package.flights:
            self.auto_create_button.setDisabled(False)
        elif replanned:
            if not was_cancelable:
                self.package_model.update_tot()
            EventStream.put_nowait(
                GameUpdateEvents().update_flights_in_package(package)
            )
        # noinspection PyUnresolvedReferences
        self.package_changed.emit()

    def on_auto_create(self) -> None:
        """Opens the new flight dialog."""
        auto_create_dialog = QAutoCreateDialog(
            self.game,
            self.package_model,
            self.game_model.is_ownfor,
            parent=self.window(),
        )
        if auto_create_dialog.exec_() == QDialog.DialogCode.Accepted:
            for f in self.package_model.package.flights:
                EventStream.put_nowait(GameUpdateEvents().new_flight(f))
            self.package_model.update_tot()
            self.package_changed.emit()
            self.auto_create_button.setDisabled(True)

    def on_change_name(self) -> None:
        self.package_model.package.custom_name = self.package_name_text.text()

    def on_open_radio(self) -> None:
        self.package_frequency_dialog = QRadioFrequencyDialog(
            parent=self.window(), container=self.package_model.package
        )
        self.package_frequency_dialog.accepted.connect(self.assign_frequency)
        self.package_frequency_dialog.show()

    def assign_frequency(self):
        hz = round(self.package_frequency_dialog.frequency_input.value() * 10**6)
        self.package_model.package.frequency = RadioFrequency(hertz=hz)
        self.package_changed.emit()

    def on_package_changed(self):
        self.package_type_text.setText(self.package_model.description)
        self.freq_widget.check_freq()
        self._refresh_clone_button()
        if hasattr(self, "tot_timeline"):
            self.tot_timeline.refresh(
                self.package_model.package, self.package_view.selected_item
            )

    def on_reset_radio(self):
        self.package_model.package.frequency = None
        self.package_freq_text.setText("AUTO")

    def package_valid(self) -> bool:
        """Validates the package before saving.

        Returns:
            True if the package is valid, False otherwise.
        """
        # Validate the package has more than just escort flights but allow empty packages
        if len(self.package_model.package.flights) == 0:
            return True
        if any(
            flight.flight_type.name not in {"ESCORT", "SEAD_ESCORT"}
            for flight in self.package_model.package.flights
        ):
            return True
        else:
            for flight in list(self.package_model.package.flights):
                self.package_model.cancel_or_abort_flight(flight)
            QMessageBox.critical(
                self,
                "Invalid Package",
                "Package cannot contain only escort flights.",
                QMessageBox.StandardButton.Ok,
            )
            return False


class QNewPackageDialog(QPackageDialog):
    """Dialog window for creating a new package.

    New packages do not affect the ATO model until they are saved.
    """

    def __init__(
        self, game_model: GameModel, target: MissionTarget, parent=None
    ) -> None:
        super().__init__(
            game_model,
            PackageModel(
                Package(target, game_model.game.db.flights, auto_asap=True), game_model
            ),
            parent=parent,
        )
        self.ato_model = (
            game_model.ato_model if game_model.is_ownfor else game_model.red_ato_model
        )

        # In the *new* package dialog, a package has been created and may have aircraft
        # assigned to it, but it is not a part of the ATO until the user saves it.
        #
        # Other actions (modifying settings, closing some other dialogs like the base
        # menu) can cause a Game update which will forcibly close this window without
        # either accepting or rejecting it, so we neither save the package nor release
        # any allocated units.
        #
        # While it would be preferable to be able to update this dialog as needed in the
        # event of game updates, the quick fix is to just not allow interaction with
        # other UI elements until the new package has either been finalized or canceled.
        self.setModal(True)

        self.save_button = QPushButton("Save")
        self.save_button.setProperty("style", "start-button")
        self.save_button.clicked.connect(self.accept)
        self.button_layout.addWidget(self.save_button)

    def on_save(self) -> None:
        """Saves the created package.

        Empty packages may be created. They can be modified later, and will have
        no effect if empty when the mission is generated.
        """
        if not super().package_valid():
            return
        super().on_save()
        self.ato_model.add_package(self.package_model.package)

    def on_cancel(self) -> None:
        super().on_cancel()
        for flight in list(self.package_model.package.flights):
            self.package_model.cancel_or_abort_flight(flight)


class QEditPackageDialog(QPackageDialog):
    """Dialog window for editing an existing package.

    Changes to existing packages occur immediately.
    """

    def __init__(self, gm: GameModel, package: PackageModel) -> None:
        super().__init__(gm, package)
        self.ato_model = gm.ato_model if gm.is_ownfor else gm.red_ato_model

        self.delete_button = QPushButton("Delete package")
        self.delete_button.setProperty("style", "btn-danger")
        self.delete_button.clicked.connect(self.on_delete)
        self.button_layout.addWidget(self.delete_button)

        self.done_button = QPushButton("Done")
        self.done_button.setProperty("style", "start-button")
        self.done_button.clicked.connect(self.accept)
        self.button_layout.addWidget(self.done_button)

    def on_delete(self) -> None:
        """Removes the viewed package from the ATO."""
        # The ATO model returns inventory for us when deleting a package.
        self.ato_model.cancel_or_abort_package(self.package_model.package)
        if self.package_model.package not in self.ato_model.ato.packages:
            self.close()
