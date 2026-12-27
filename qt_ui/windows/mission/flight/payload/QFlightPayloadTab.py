from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QLabel,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
    QSpinBox,
    QSlider,
    QCheckBox,
    QScrollArea,
)

from game import Game
from game.ato.flight import Flight
from game.ato.flightmember import FlightMember
from game.ato.fuel_estimation import (
    compute_payload_fuel_summary,
    format_endurance,
    format_fuel_mass,
    lbs_to_kg_value,
)
from game.ato.loadouts import Loadout
from qt_ui.blocksignals import block_signals
from qt_ui.widgets.QLabeledWidget import QLabeledWidget
from qt_ui.widgets.combos.QSquadronLiverySelector import SquadronLiverySelector
from .QLoadoutEditor import QLoadoutEditor
from .loadout_helpers import (
    QSearchableLoadoutComboBox,
    allowed_ui_loadouts_for_aircraft,
)
from .ownlasercodeinfo import OwnLaserCodeInfo
from .propertyeditor import PropertyEditor
from .weaponlasercodeselector import WeaponLaserCodeSelector


class DcsLoadoutSelector(QSearchableLoadoutComboBox):
    def __init__(self, flight: Flight, member: FlightMember) -> None:
        super().__init__()
        loadouts = list(
            allowed_ui_loadouts_for_aircraft(flight.unit_type, current=member.loadout)
        )
        seen_names = {lo.name for lo in loadouts}
        for roster_member in flight.roster.members:
            if (
                not roster_member.loadout.is_custom
                and roster_member.loadout.name
                and roster_member.loadout.name not in seen_names
            ):
                loadouts.append(roster_member.loadout)
                seen_names.add(roster_member.loadout.name)
        for loadout in loadouts:
            self.addItem(loadout.name, loadout)
        self.setDisabled(member.loadout.is_custom)
        if member.loadout.is_custom:
            self.select_loadout_by_name(Loadout.default_for(flight).name)
        else:
            self.select_loadout_by_name(member.loadout.name)


class FlightMemberSelector(QSpinBox):
    def __init__(self, flight: Flight, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.flight = flight
        self.setMinimum(1)
        self.setMaximum(flight.count)

    @property
    def selected_member(self) -> FlightMember:
        return self.flight.roster.members[self.value() - 1]


class DcsFuelSelector(QHBoxLayout):
    LBS2KGS_FACTOR = 0.45359237

    def __init__(self, flight: Flight) -> None:
        super().__init__()
        self.flight = flight
        self.unit_changing = False

        self.label = QLabel("Internal Fuel Quantity: ")
        self.addWidget(self.label)

        self.max_fuel = int(flight.unit_type.dcs_unit_type.fuel_max)
        self.fuel = QSlider(Qt.Orientation.Horizontal)
        self.fuel.setRange(0, self.max_fuel)
        self.fuel.setValue(min(round(self.flight.fuel), self.max_fuel))
        self.fuel.valueChanged.connect(self.on_fuel_change)
        self.addWidget(self.fuel, 1)

        self.fuel_spinner = QSpinBox()
        self.fuel_spinner.setRange(0, self.max_fuel)
        self.fuel_spinner.setValue(self.fuel.value())
        self.fuel_spinner.valueChanged.connect(self.update_fuel_slider)
        self.addWidget(self.fuel_spinner)

        self.unit = QComboBox()
        self.unit.insertItems(0, ["kg", "lbs"])
        self.unit.currentIndexChanged.connect(self.on_unit_change)
        self.unit.setCurrentIndex(1)
        self.addWidget(self.unit)

    def on_fuel_change(self, value: int) -> None:
        self.flight.fuel = value
        if self.unit.currentIndex() == 0:
            self.fuel_spinner.setValue(value)
        elif self.unit.currentIndex() == 1 and not self.unit_changing:
            self.fuel_spinner.setValue(self.kg2lbs(value))

    def update_fuel_slider(self, value: int) -> None:
        if self.unit_changing:
            return
        if self.unit.currentIndex() == 0:
            self.fuel.setValue(value)
        elif self.unit.currentIndex() == 1:
            self.unit_changing = True
            self.fuel.setValue(self.lbs2kg(value))
            self.unit_changing = False

    def on_unit_change(self, index: int) -> None:
        self.unit_changing = True
        if index == 0:
            self.fuel_spinner.setMaximum(self.max_fuel)
            self.fuel_spinner.setValue(self.fuel.value())
        elif index == 1:
            self.fuel_spinner.setMaximum(self.kg2lbs(self.max_fuel))
            self.fuel_spinner.setValue(self.kg2lbs(self.fuel.value()))
        self.unit_changing = False

    def kg2lbs(self, value: int) -> int:
        return round(value / self.LBS2KGS_FACTOR)

    def lbs2kg(self, value: int) -> int:
        return round(value * self.LBS2KGS_FACTOR)


class PayloadSummaryBar(QFrame):
    """Live dark-themed fuel, gross weight/MTOW, range, and bingo summary bar."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setStyleSheet(
            "PayloadSummaryBar {"
            "  background-color: #1D2731;"
            "  border: 1px solid #435466;"
            "  border-radius: 3px;"
            "  padding: 4px 8px;"
            "}"
        )
        vbox = QVBoxLayout(self)
        vbox.setContentsMargins(6, 4, 6, 4)
        vbox.setSpacing(2)

        top_row = QHBoxLayout()
        self.fuel_label = QLabel("Fuel: —")
        self.fuel_label.setProperty("style", "text-sm")
        self.weight_label = QLabel("Weight: —")
        self.weight_label.setProperty("style", "text-sm")
        top_row.addWidget(self.fuel_label)
        top_row.addStretch()
        top_row.addWidget(self.weight_label)
        vbox.addLayout(top_row)

        bottom_row = QHBoxLayout()
        self.range_label = QLabel("Range: —")
        self.range_label.setProperty("style", "text-sm")
        self.warning_label = QLabel("")
        self.warning_label.setProperty("style", "text-sm")
        self.warning_label.setVisible(False)
        bottom_row.addWidget(self.range_label)
        bottom_row.addStretch()
        bottom_row.addWidget(self.warning_label)
        vbox.addLayout(bottom_row)

    def update_summary(
        self, flight: Flight, member: FlightMember, use_lbs: bool
    ) -> None:
        summary = compute_payload_fuel_summary(flight, member)
        int_txt = format_fuel_mass(summary.internal_fuel_kg, use_lbs)
        ext_txt = format_fuel_mass(summary.external_fuel_kg, use_lbs)
        tot_txt = format_fuel_mass(summary.total_fuel_kg, use_lbs)
        self.fuel_label.setText(
            f"<b>Fuel:</b> {int_txt} int + {ext_txt} ext = <b>{tot_txt}</b>"
        )

        if summary.gross_weight_kg is not None and summary.mtow_kg is not None:
            gross_txt = format_fuel_mass(summary.gross_weight_kg, use_lbs)
            mtow_txt = format_fuel_mass(summary.mtow_kg, use_lbs)
            if summary.is_overweight:
                over_txt = format_fuel_mass(summary.overweight_kg, use_lbs)
                self.weight_label.setText(
                    f"<b>Weight:</b> <span style='color:#F5A623;'>{gross_txt} / "
                    f"{mtow_txt} (OVERWEIGHT +{over_txt})</span>"
                )
            else:
                self.weight_label.setText(f"<b>Weight:</b> {gross_txt} / {mtow_txt}")
        else:
            stores_txt = format_fuel_mass(summary.stores_weight_kg, use_lbs)
            self.weight_label.setText(f"<b>Stores:</b> {stores_txt} (MTOW N/A)")

        parts: list[str] = []
        if summary.has_fuel_profile and summary.estimated_range_nm is not None:
            end_txt = format_endurance(summary.estimated_endurance_minutes)
            parts.append(
                f"<b>Est. Range:</b> ~{round(summary.estimated_range_nm)} nm ({end_txt})"
            )
            if summary.estimated_combat_radius_nm is not None:
                parts.append(
                    f"<b>Radius:</b> ~{round(summary.estimated_combat_radius_nm)} nm"
                )
        else:
            parts.append("<b>Est. Range:</b> N/A (no fuel profile)")

        if summary.bingo_lbs is not None and summary.joker_lbs is not None:
            bingo_kg = lbs_to_kg_value(summary.bingo_lbs)
            joker_kg = lbs_to_kg_value(summary.joker_lbs)
            parts.append(f"<b>Bingo:</b> {format_fuel_mass(bingo_kg, use_lbs)}")
            parts.append(f"<b>Joker:</b> {format_fuel_mass(joker_kg, use_lbs)}")

        self.range_label.setText("  |  ".join(parts))

        warnings: list[str] = []
        if summary.is_overweight:
            warnings.append("OVERWEIGHT")
        if summary.is_fuel_short:
            warnings.append("FUEL < BINGO")
        if warnings:
            self.warning_label.setText(
                f"<b style='color:#F5A623;'>⚠ {' · '.join(warnings)}</b>"
            )
            self.warning_label.setVisible(True)
        else:
            self.warning_label.setText("")
            self.warning_label.setVisible(False)


class QFlightPayloadTab(QFrame):
    def __init__(self, flight: Flight, game: Game):
        super(QFlightPayloadTab, self).__init__()
        self.flight = flight
        self.payload_editor = QLoadoutEditor(
            flight, self.flight.roster.members[0], game
        )
        self.payload_editor.toggled.connect(self.on_custom_toggled)
        self.payload_editor.saved.connect(self.on_saved_payload)
        self.payload_editor.loadout_modified.connect(self.refresh_summary)

        layout = QVBoxLayout()

        self.member_selector = FlightMemberSelector(self.flight, self)
        self.member_selector.valueChanged.connect(self.rebind_to_selected_member)
        layout.addLayout(QLabeledWidget("Flight member:", self.member_selector))
        self.same_loadout_for_all_checkbox = QCheckBox(
            "Use same loadout for all flight members"
        )
        self.same_loadout_for_all_checkbox.setChecked(
            self.flight.use_same_loadout_for_all_members
        )
        self.same_loadout_for_all_checkbox.toggled.connect(self.on_same_loadout_toggled)
        layout.addWidget(self.same_loadout_for_all_checkbox)
        layout.addWidget(
            QLabel(
                "<strong>Warning: AI flights should use the same loadout for all members.</strong>"
            )
        )

        hbox = QHBoxLayout()
        self.same_livery_for_all_checkbox = QCheckBox(
            "Use same livery for all flight members"
        )
        self.same_livery_for_all_checkbox.setChecked(
            self.flight.use_same_livery_for_all_members
        )
        self.same_livery_for_all_checkbox.toggled.connect(self.on_same_livery_toggled)
        hbox.addWidget(self.same_livery_for_all_checkbox)
        self.livery_selector = SquadronLiverySelector(
            self.flight.squadron, update_squadron=False
        )
        self.livery_selector.currentIndexChanged.connect(self.on_livery_change)
        hbox.addWidget(self.livery_selector)
        layout.addLayout(hbox)

        scroll_content = QWidget()
        scrolling_layout = QVBoxLayout()
        scroll_content.setLayout(scrolling_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(scroll_content)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(scroll, stretch=1)

        self.own_laser_code_info = OwnLaserCodeInfo(
            game, self.member_selector.selected_member
        )
        scrolling_layout.addLayout(self.own_laser_code_info)

        self.weapon_laser_code_selector = WeaponLaserCodeSelector(
            game, self.member_selector.selected_member, self
        )
        self.own_laser_code_info.assigned_laser_code_changed.connect(
            self.weapon_laser_code_selector.rebuild
        )
        scrolling_layout.addLayout(
            QLabeledWidget(
                "Preset laser code for weapons:", self.weapon_laser_code_selector
            )
        )
        scrolling_layout.addWidget(
            QLabel(
                "Equipped weapons will be pre-configured to the selected laser code at "
                "mission start."
            )
        )

        self.property_editor = PropertyEditor(
            self.flight, self.member_selector.selected_member, game
        )
        scrolling_layout.addLayout(self.property_editor)

        # Docs Link
        docsText = QLabel(
            '<a href="https://github.com/dcs-retribution/dcs-retribution/wiki/Custom-Loadouts"><span style="color:#FFFFFF;">How to create your own default loadout</span></a>'
        )
        docsText.setAlignment(Qt.AlignmentFlag.AlignCenter)
        docsText.setOpenExternalLinks(True)

        self.fuel_selector = DcsFuelSelector(flight)
        self.fuel_selector.fuel.valueChanged.connect(self.refresh_summary)
        self.fuel_selector.unit.currentIndexChanged.connect(self.refresh_summary)
        layout.addLayout(self.fuel_selector)

        self.summary_bar = PayloadSummaryBar(self)
        layout.addWidget(self.summary_bar)

        self.loadout_selector = DcsLoadoutSelector(
            flight, self.member_selector.selected_member
        )
        self.loadout_selector.currentIndexChanged.connect(self.on_new_loadout)
        layout.addWidget(self.loadout_selector)
        layout.addWidget(self.payload_editor, stretch=3)
        layout.addWidget(docsText)

        self.setLayout(layout)
        self.refresh_summary()

    def refresh_summary(self, *_args) -> None:
        if not hasattr(self, "summary_bar"):
            return
        use_lbs = self.fuel_selector.unit.currentIndex() == 1
        self.summary_bar.update_summary(
            self.flight, self.member_selector.selected_member, use_lbs
        )

    def resize_for_flight(self) -> None:
        self.member_selector.setMaximum(self.flight.count)
        self.refresh_summary()

    def reload_from_flight(self) -> None:
        member = self.member_selector.selected_member
        name = (
            Loadout.default_for(self.flight).name
            if member.loadout.is_custom
            else member.loadout.name
        )
        with block_signals(self.loadout_selector):
            self.loadout_selector.select_loadout_by_name(name)
        if callable(getattr(self, "refresh_summary", None)):
            self.refresh_summary()

    def rebind_to_selected_member(self) -> None:
        member = self.member_selector.selected_member
        self.property_editor.set_flight_member(member)
        name = (
            Loadout.default_for(self.flight).name
            if member.loadout.is_custom
            else member.loadout.name
        )
        with block_signals(self.loadout_selector):
            self.loadout_selector.select_loadout_by_name(name)
        self.loadout_selector.setDisabled(member.loadout.is_custom)
        self.livery_selector.setCurrentIndex(
            self.livery_selector.findData(member.livery)
        )
        self.payload_editor.set_flight_member(member)
        self.weapon_laser_code_selector.set_flight_member(member)
        self.own_laser_code_info.set_flight_member(member)
        if self.member_selector.value() != 1:
            self.loadout_selector.setDisabled(
                self.flight.use_same_loadout_for_all_members
            )
            self.payload_editor.setDisabled(
                self.flight.use_same_loadout_for_all_members
            )
            self.livery_selector.setDisabled(
                self.flight.use_same_livery_for_all_members
            )
        else:
            self.loadout_selector.setEnabled(True)
            self.payload_editor.setEnabled(True)
            self.livery_selector.setEnabled(True)
        if callable(getattr(self, "refresh_summary", None)):
            self.refresh_summary()

    def loadout_at(self, index: int) -> Loadout:
        loadout = self.loadout_selector.itemData(index)
        if loadout is None:
            return Loadout.empty_loadout()
        return loadout

    def current_loadout(self) -> Loadout:
        loadout = self.loadout_selector.current_loadout()
        if loadout is None:
            return Loadout.empty_loadout()
        return loadout

    def on_new_loadout(self, index: int) -> None:
        if index < 0:
            return
        loadout = self.loadout_selector.itemData(index)
        if not isinstance(loadout, Loadout):
            return
        self.member_selector.selected_member.loadout = loadout
        if self.flight.use_same_loadout_for_all_members:
            self.flight.roster.use_same_loadout_for_all_members()
        self.payload_editor.reset_pylons()
        self.refresh_summary()

    def on_custom_toggled(self, use_custom: bool) -> None:
        self.loadout_selector.setDisabled(use_custom)
        member = self.member_selector.selected_member
        member.use_custom_loadout = use_custom
        if use_custom:
            member.loadout = member.loadout.derive_custom("Custom")
        else:
            member.loadout = self.current_loadout()
            self.payload_editor.reset_pylons()
        if self.flight.use_same_loadout_for_all_members:
            self.flight.roster.use_same_loadout_for_all_members()
        self.refresh_summary()

    def on_saved_payload(self, payload_name: str) -> None:
        loadout = self.member_selector.selected_member.loadout
        existing_idx = self.loadout_selector.findText(
            payload_name, Qt.MatchFlag.MatchExactly
        )
        if existing_idx >= 0:
            self.loadout_selector.setItemData(existing_idx, loadout)
            self.loadout_selector.setCurrentIndex(existing_idx)
        else:
            self.loadout_selector.addItem(payload_name, loadout)
            self.loadout_selector.setCurrentIndex(self.loadout_selector.count() - 1)
        self.refresh_summary()

    def on_same_loadout_toggled(self, checked: bool) -> None:
        self.flight.use_same_loadout_for_all_members = checked
        if self.member_selector.value():
            self.loadout_selector.setDisabled(checked)
            self.payload_editor.setDisabled(checked)
        if checked:
            self.flight.roster.use_same_loadout_for_all_members()
            if self.member_selector.value():
                self.rebind_to_selected_member()
        else:
            self.flight.roster.use_distinct_loadouts_for_each_member()
        self.refresh_summary()

    def on_same_livery_toggled(self, checked: bool) -> None:
        self.flight.use_same_livery_for_all_members = checked
        if self.member_selector.value():
            self.livery_selector.setDisabled(checked)
        if checked:
            self.flight.roster.use_same_livery_for_all_members()
            if self.member_selector.value():
                self.rebind_to_selected_member()

    def on_livery_change(self) -> None:
        livery = self.livery_selector.currentData()
        use_livery_set = self.livery_selector.using_livery_set
        if self.flight.use_same_livery_for_all_members:
            for m in self.flight.roster.members:
                m.livery = livery
                m.use_livery_set = use_livery_set
        else:
            self.member_selector.selected_member.livery = livery
            self.member_selector.selected_member.use_livery_set = use_livery_set
