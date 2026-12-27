from typing import Callable, Optional, Type

from PySide6.QtCore import Qt, Signal, QEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QLineEdit,
    QHBoxLayout,
    QStyledItemDelegate,
    QToolTip,
)
from dcs.unittype import FlyingType

from game import Game
from game.ato.flight import Flight
from game.ato.flightroster import FlightRoster
from game.ato.flightmember import apply_default_player_laser_code
from game.ato.loadouts import Loadout
from game.ato.package import Package
from game.ato.starttype import StartType
from game.flightplan.standoff import is_standoff_eligible, loadout_standoff_range
from game.squadrons.squadron import Squadron
from game.theater import ControlPoint, OffMapSpawn, Player
from game.utils import Distance, meters, nautical_miles
from qt_ui.blocksignals import block_signals
from qt_ui.uiconstants import EVENT_ICONS
from qt_ui.widgets.QFlightSizeSpinner import QFlightSizeSpinner
from qt_ui.widgets.QLabeledWidget import QLabeledWidget
from qt_ui.widgets.combos.QAircraftTypeSelector import QAircraftTypeSelector
from qt_ui.widgets.combos.QArrivalAirfieldSelector import QArrivalAirfieldSelector
from qt_ui.widgets.combos.QFlightTypeComboBox import QFlightTypeComboBox
from qt_ui.windows.mission.flight.SquadronSelector import SquadronSelector
from qt_ui.windows.mission.flight.payload.loadout_helpers import (
    QSearchableLoadoutComboBox,
    allowed_ui_loadouts_for_aircraft,
    weapon_display_name,
)
from qt_ui.windows.mission.flight.settings.QFlightSlotEditor import FlightRosterEditor


class QFlightCreator(QDialog):
    created = Signal(Flight)

    def __init__(
        self, game: Game, package: Package, is_ownfor: bool, parent=None
    ) -> None:
        super().__init__(parent=parent)
        self.setMinimumWidth(460)

        self.game = game
        self.package = package
        self.is_ownfor = is_ownfor
        self.custom_name_text = None

        # Make dialog modal to prevent background windows to close unexpectedly.
        self.setModal(True)

        self.setWindowTitle("Create flight")
        self.setWindowIcon(EVENT_ICONS["strike"])

        layout = QVBoxLayout()

        self.task_selector = QFlightTypeComboBox(
            self.game.theater, package.target, self.game.settings, is_ownfor
        )
        self.task_selector.setCurrentIndex(0)
        self.task_selector.currentIndexChanged.connect(self.on_task_changed)
        layout.addLayout(QLabeledWidget("Task:", self.task_selector))

        self.air_wing = self.game.blue.air_wing if is_ownfor else self.game.red.air_wing
        self.aircraft_selector = QAircraftTypeSelector(
            self.air_wing.best_available_aircrafts_for(self.task_selector.currentData())
        )
        self.aircraft_selector.setCurrentIndex(0)
        self.aircraft_selector.currentIndexChanged.connect(self.on_aircraft_changed)
        layout.addLayout(QLabeledWidget("Aircraft:", self.aircraft_selector))

        self.squadron_selector = SquadronSelector(
            self.air_wing,
            self.task_selector.currentData(),
            self.aircraft_selector.currentData(),
        )
        self.squadron_selector.setCurrentIndex(0)
        layout.addLayout(QLabeledWidget("Squadron:", self.squadron_selector))

        self._parking_cache: dict[tuple[int, Optional[str]], object] = {}
        self.parking_info_label = QLabel()
        self.parking_info_label.setProperty("style", "text-sm")
        layout.addLayout(QLabeledWidget("Base Parking:", self.parking_info_label))

        self.divert = QArrivalAirfieldSelector(
            [
                cp
                for cp in game.theater.controlpoints
                if cp.captured.is_blue == is_ownfor and not cp.captured.is_neutral
            ],
            self.aircraft_selector.currentData(),
            "None",
        )
        layout.addLayout(QLabeledWidget("Divert:", self.divert))

        self.flight_size_spinner = QFlightSizeSpinner()
        self.update_max_size(self.squadron_selector.aircraft_available)
        layout.addLayout(QLabeledWidget("Size:", self.flight_size_spinner))

        hbox = QHBoxLayout()
        self.loadout_selector = QSearchableLoadoutComboBox(self)
        self.loadout_selector.setItemDelegate(
            LoadoutDelegate(self.loadout_selector, self.aircraft_selector.currentData)
        )
        self._standoff_manually_edited: bool = False
        self._loadout_manually_edited: bool = False
        self.standoff_spinner = QSpinBox()
        self.standoff_spinner.setRange(0, 150)
        self.standoff_spinner.setSingleStep(5)
        self.standoff_spinner.setSuffix(" nm")
        self.standoff_spinner.setSpecialValueText("Auto (Doctrine)")
        self.standoff_spinner.ensurePolished()
        standoff_le = self.standoff_spinner.lineEdit()
        standoff_text_w = max(
            self.standoff_spinner.fontMetrics().horizontalAdvance("Auto (Doctrine)"),
            (
                standoff_le.fontMetrics().horizontalAdvance("Auto (Doctrine)")
                if standoff_le is not None
                else 0
            ),
        )
        standoff_min_w = max(180, standoff_text_w + 56)
        # Override style-dcs.css's global `QSpinBox { min-width: 40px; }`.
        self.standoff_spinner.setStyleSheet(
            f"QSpinBox {{ min-width: {standoff_min_w}px; }}"
        )
        self.standoff_spinner.setMinimumWidth(standoff_min_w)
        if standoff_le is not None:
            standoff_le.home(False)
        self.standoff_spinner.setToolTip(
            "Target ingress standoff distance in nautical miles. Leave at the "
            "auto-seeded value to follow doctrine/weapon standoff, or dial a "
            "custom distance (0 = Auto)."
        )
        self.standoff_hint = QLabel("")
        self.standoff_spinner.valueChanged.connect(self._on_standoff_edited)
        self.loadout_selector.currentIndexChanged.connect(self._on_loadout_changed)
        self._init_loadout_selector()
        hbox.addWidget(QLabel("Loadout:"))
        hbox.addWidget(self.loadout_selector, 1)
        layout.addLayout(hbox)

        standoff_layout = QHBoxLayout()
        standoff_layout.addWidget(QLabel("Ingress Standoff:"))
        standoff_layout.addWidget(self.standoff_spinner)
        standoff_layout.addWidget(self.standoff_hint, 1)
        layout.addLayout(standoff_layout)

        required_start_type = None
        squadron = self.squadron_selector.currentData()
        if squadron is None:
            roster = None
        else:
            required_start_type = squadron.location.required_aircraft_start_type
            roster = FlightRoster(
                squadron, initial_size=self.flight_size_spinner.value()
            )
        self.roster_editor = FlightRosterEditor(squadron, roster)
        self.flight_size_spinner.valueChanged.connect(self.roster_editor.resize)
        self.squadron_selector.currentIndexChanged.connect(self.on_squadron_changed)
        roster_layout = QHBoxLayout()
        layout.addLayout(roster_layout)
        roster_layout.addWidget(QLabel("Assigned pilots:"))
        roster_layout.addLayout(self.roster_editor)

        self.roster_editor.pilots_changed.connect(self.on_pilot_selected)

        # When an off-map spawn overrides the start type to in-flight, we save
        # the selected type into this value. If a non-off-map spawn is selected
        # we restore the previous choice.
        self.restore_start_type: Optional[str] = None
        self.start_type = QComboBox()
        for start_type in StartType:
            self.start_type.addItem(start_type.value, userData=start_type)
        self.start_type.setCurrentText(self.game.settings.default_start_type.value)
        layout.addLayout(
            QLabeledWidget(
                "Start type:",
                self.start_type,
                tooltip="Selects the start type for this flight.",
            )
        )
        if squadron is not None and required_start_type:
            self.start_type.setEnabled(False)
        layout.addWidget(
            QLabel(
                "Any option other than Cold will make this flight "
                + "non-targetable<br />by OCA/Aircraft missions. This will affect "
                + "game balance."
            )
        )

        self.custom_name = QLineEdit()
        self.custom_name.textChanged.connect(self.set_custom_name_text)
        layout.addLayout(
            QLabeledWidget("Custom Flight Name (Optional)", self.custom_name)
        )

        layout.addStretch()

        self.create_button = QPushButton("Create")
        self.create_button.clicked.connect(self.create_flight)
        layout.addWidget(self.create_button, alignment=Qt.AlignmentFlag.AlignRight)

        self.setLayout(layout)

        self._update_parking_info()
        self.roster_editor.pilots_changed.emit()

    def reject(self) -> None:
        super().reject()
        # Clear the roster to return pilots to the pool.
        self.roster_editor.replace(None, None)

    def set_custom_name_text(self, text: str):
        self.custom_name_text = text

    def verify_form(self) -> Optional[str]:
        aircraft: Optional[Type[FlyingType]] = self.aircraft_selector.currentData()
        squadron: Optional[Squadron] = self.squadron_selector.currentData()
        divert: Optional[ControlPoint] = self.divert.currentData()
        size: int = self.flight_size_spinner.value()
        if aircraft is None:
            return "You must select an aircraft type."
        if squadron is None:
            return "You must select a squadron."
        if divert is not None and divert.captured != squadron.player:
            return f"{divert.name} is not owned by your coalition."
        available = squadron.untasked_aircraft
        if not available:
            return f"{squadron} has no aircraft available."
        if size > available:
            return f"{squadron} has only {available} aircraft available."
        if size <= 0:
            return f"Flight must have at least one aircraft."
        if self.custom_name_text and "|" in self.custom_name_text:
            return f"Cannot include | in flight name"
        return None

    def create_flight(self) -> None:
        error = self.verify_form()
        if error is not None:
            QMessageBox.critical(
                self, "Could not create flight", error, QMessageBox.StandardButton.Ok
            )
            return

        task = self.task_selector.currentData()
        squadron = self.squadron_selector.currentData()
        divert = self.divert.currentData()
        roster = self.roster_editor.roster

        ingress_standoff: Optional[Distance] = (
            nautical_miles(self.standoff_spinner.value())
            if (
                self.standoff_spinner.isEnabled()
                and self._standoff_manually_edited
                and self.standoff_spinner.value() > 0
            )
            else None
        )

        flight = Flight(
            self.package,
            squadron,
            # A bit of a hack to work around the old API. Not actually relevant because
            # the roster is passed explicitly. Needs a refactor.
            roster.max_size,
            task,
            self.start_type.currentData(),
            divert,
            custom_name=self.custom_name_text,
            roster=roster,
            ingress_standoff=ingress_standoff,
        )

        for member in flight.iter_members():
            apply_default_player_laser_code(
                member, self.game.settings, self.game.laser_code_registry
            )
            member.loadout = self.current_loadout()

        # noinspection PyUnresolvedReferences
        self.created.emit(flight)
        self.accept()

    def on_aircraft_changed(self, index: int) -> None:
        new_aircraft = self.aircraft_selector.itemData(index)
        self.squadron_selector.update_items(
            self.task_selector.currentData(), new_aircraft
        )
        self.divert.change_aircraft(new_aircraft)
        self.roster_editor.pilots_changed.emit()
        self._init_loadout_selector()

    def on_departure_changed(self, departure: ControlPoint) -> None:
        if isinstance(departure, OffMapSpawn):
            previous_type = self.start_type.currentData()
            if previous_type != StartType.IN_FLIGHT:
                self.restore_start_type = previous_type
            self.start_type.setCurrentText(StartType.IN_FLIGHT.value)
            self.start_type.setEnabled(False)
        else:
            self.start_type.setEnabled(True)
            if self.restore_start_type is not None:
                self.start_type.setCurrentText(self.restore_start_type.value)
                self.restore_start_type = None

    def on_task_changed(self, index: int) -> None:
        task = self.task_selector.itemData(index)
        prev_aircraft = self.aircraft_selector.currentData()
        with block_signals(self.aircraft_selector):
            self.aircraft_selector.update_items(
                self.air_wing.best_available_aircrafts_for(task)
            )
        new_aircraft = self.aircraft_selector.currentData()
        if new_aircraft is not prev_aircraft:
            self.on_aircraft_changed(self.aircraft_selector.currentIndex())
        else:
            self.squadron_selector.update_items(task, new_aircraft)
            self._init_loadout_selector()

    def on_squadron_changed(self, index: int) -> None:
        squadron: Optional[Squadron] = self.squadron_selector.itemData(index)
        self.update_max_size(self.squadron_selector.aircraft_available)
        # Clear the roster first so we return the pilots to the pool. This way if we end
        # up repopulating from the same squadron we'll get the same pilots back.
        self.roster_editor.replace(None, None)
        if squadron is not None:
            self.roster_editor.replace(
                squadron, FlightRoster(squadron, self.flight_size_spinner.value())
            )
            self.on_departure_changed(squadron.location)

            self.roster_editor.pilots_changed.emit()
        self._update_standoff_hint()
        self._update_parking_info()

    def _update_parking_info(self) -> None:
        if not hasattr(self, "parking_info_label"):
            return
        from qt_ui.windows.parking_info import compute_parking_breakdown

        squadron: Optional[Squadron] = self.squadron_selector.currentData()
        if squadron is None:
            self.parking_info_label.setText("N/A")
            self.parking_info_label.setToolTip("")
            return
        info = compute_parking_breakdown(
            squadron.location,
            aircraft=squadron.aircraft,
            cache=self._parking_cache,  # type: ignore[arg-type]
        )
        self.parking_info_label.setText(info.format_flight_creator_label())
        self.parking_info_label.setToolTip(info.format_tooltip())

    def update_max_size(self, available: int) -> None:
        aircraft = self.aircraft_selector.currentData()
        if aircraft is None:
            self.flight_size_spinner.setMaximum(0)
            return

        self.flight_size_spinner.setMaximum(min(available, aircraft.max_group_size))

        default_size = max(2, available, aircraft.max_group_size)
        self.flight_size_spinner.setValue(default_size)

        try:
            self.roster_editor.pilots_changed.emit()
        except AttributeError:
            return

    def on_pilot_selected(self):
        # Pilot selection detected. If this is a player flight, set start_type
        # as configured for players in the settings.
        # Otherwise, set the start_type as configured for AI.
        # https://github.com/dcs-liberation/dcs_liberation/issues/1567

        roster = self.roster_editor.roster
        required_start_type = None
        squadron = self.squadron_selector.currentData()
        if squadron:
            required_start_type = squadron.location.required_aircraft_start_type

        if required_start_type:
            start_type = required_start_type
        elif roster is not None and roster.player_count > 0:
            start_type = self.game.settings.default_start_type_client
        else:
            start_type = self.game.settings.default_start_type

        self.start_type.setCurrentText(start_type.value)
        if not self._loadout_manually_edited:
            self._select_default_loadout()

    def current_loadout(self) -> Loadout:
        loadout = self.loadout_selector.current_loadout()
        if loadout is None:
            return Loadout.empty_loadout()
        return loadout

    def _is_standoff_applicable(self) -> bool:
        task = self.task_selector.currentData()
        ac_type = self.aircraft_selector.currentData()
        if task is None or ac_type is None:
            return False
        if not is_standoff_eligible(task, ac_type.helicopter):
            return False
        player = Player.BLUE if self.is_ownfor else Player.RED
        return not self.package.target.is_friendly(player)

    def _reset_standoff_from_loadout(self) -> None:
        self._standoff_manually_edited = False
        if not self._is_standoff_applicable():
            self.standoff_spinner.setEnabled(False)
            self.standoff_spinner.setSpecialValueText("Auto (Doctrine)")
            with block_signals(self.standoff_spinner):
                self.standoff_spinner.setValue(0)
            player = Player.BLUE if self.is_ownfor else Player.RED
            if self.package.target.is_friendly(player):
                self.standoff_hint.setText("<small>N/A (friendly)</small>")
                self.standoff_hint.setToolTip(
                    "Ingress standoff does not apply to friendly targets."
                )
            else:
                self.standoff_hint.setText("<small>N/A</small>")
                self.standoff_hint.setToolTip(
                    "Ingress standoff does not apply to this task or aircraft type."
                )
            return

        task = self.task_selector.currentData()
        ac_type = self.aircraft_selector.currentData()
        auto_dist = loadout_standoff_range(
            self.current_loadout(), task, is_helo=ac_type.helicopter
        )
        auto_nm = min(150, round(auto_dist.nautical_miles)) if auto_dist else 0
        self.standoff_spinner.setEnabled(True)
        self.standoff_spinner.setSpecialValueText(
            f"Auto ({auto_nm} nm)" if auto_nm > 0 else "Auto (Doctrine)"
        )
        with block_signals(self.standoff_spinner):
            self.standoff_spinner.setValue(auto_nm)
        self._update_standoff_hint()

    def _on_loadout_changed(self, _index: int) -> None:
        self._loadout_manually_edited = True
        self._reset_standoff_from_loadout()

    def _on_standoff_edited(self, value: int) -> None:
        self._standoff_manually_edited = value > 0
        self._update_standoff_hint()

    def _update_standoff_hint(self) -> None:
        if not self.standoff_spinner.isEnabled():
            return
        mode = "Override" if self._standoff_manually_edited else "Auto"
        squadron = self.squadron_selector.currentData()
        if squadron is not None:
            dist_nm = round(
                meters(
                    squadron.location.position.distance_to_point(
                        self.package.target.position
                    )
                ).nautical_miles
            )
            self.standoff_hint.setText(f"<small>{mode} · {dist_nm} nm</small>")
            self.standoff_hint.setToolTip(
                f"{mode} ingress standoff ({dist_nm} nm from departure to target)."
            )
        else:
            self.standoff_hint.setText(f"<small>{mode}</small>")
            self.standoff_hint.setToolTip(f"{mode} ingress standoff.")

    def _is_player_flight(self) -> bool:
        roster_editor = getattr(self, "roster_editor", None)
        roster = roster_editor.roster if roster_editor is not None else None
        return bool(roster is not None and roster.player_count > 0)

    def _select_default_loadout(self, *, force_reset_standoff: bool = False) -> None:
        ac_type = self.aircraft_selector.currentData()
        if ac_type is None or not self.loadout_selector.isEnabled():
            return
        prev_index = self.loadout_selector.currentIndex()
        changed = False
        with block_signals(self.loadout_selector):
            for loadout_name in Loadout.default_loadout_names_for(
                self.task_selector.currentData(),
                ac_type.dcs_unit_type,
                for_player=self._is_player_flight(),
            ):
                index = self.loadout_selector.findText(loadout_name)
                if index != -1:
                    self.loadout_selector.setCurrentIndex(index)
                    changed = index != prev_index
                    break
        if force_reset_standoff or changed:
            self._reset_standoff_from_loadout()

    def _init_loadout_selector(self):
        self._loadout_manually_edited = False
        with block_signals(self.loadout_selector):
            self.loadout_selector.clear()
            ac_type = self.aircraft_selector.currentData()
            if ac_type is None:
                self.loadout_selector.addItem("No loadouts available", None)
                self.loadout_selector.setDisabled(True)
                self._reset_standoff_from_loadout()
                return
            loadouts = allowed_ui_loadouts_for_aircraft(ac_type)
            if not loadouts:
                self.loadout_selector.addItem("No loadouts available", None)
                self.loadout_selector.setDisabled(True)
                self._reset_standoff_from_loadout()
                return
            self.loadout_selector.setDisabled(False)
            for loadout in loadouts:
                self.loadout_selector.addItem(loadout.name, loadout)
        self._select_default_loadout(force_reset_standoff=True)


class LoadoutDelegate(QStyledItemDelegate):
    def __init__(
        self,
        parent=None,
        aircraft_getter: Optional[Callable[[], Optional[Type[FlyingType]]]] = None,
    ) -> None:
        super().__init__(parent)
        self._aircraft_getter = aircraft_getter

    def helpEvent(self, event, view, option, index):
        if event.type() == QEvent.ToolTip:
            loadout = index.data(Qt.UserRole)
            if loadout:
                ac_type = (
                    self._aircraft_getter()
                    if self._aircraft_getter is not None
                    else None
                )
                dcs_type = (
                    getattr(ac_type, "dcs_unit_type", None)
                    if ac_type is not None
                    else None
                )
                max_pylon = max(loadout.pylons.keys(), default=0)
                pylons_info = "\n".join(
                    f"Pylon {pylon}: {weapon_display_name(weapon, dcs_type, pylon) if (weapon := loadout.pylons.get(pylon)) is not None else 'Clean'}"
                    for pylon in range(1, max_pylon + 1)
                )
                QToolTip.showText(event.globalPos(), pylons_info, view)
                return True
