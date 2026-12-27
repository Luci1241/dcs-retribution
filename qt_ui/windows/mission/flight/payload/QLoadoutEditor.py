from collections.abc import Iterator
from dataclasses import dataclass
from shutil import copyfile
from typing import Any, Dict, TYPE_CHECKING, Union

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QPushButton,
    QInputDialog,
    QMessageBox,
    QWidget,
)
from dcs import lua

from game import Game
from game.ato.flight import Flight
from game.ato.flightmember import FlightMember
from game.data.weapons import Pylon
from game.persistency import payloads_dir
from qt_ui.blocksignals import block_signals
from qt_ui.windows.mission.flight.payload.QPylonEditor import QPylonEditor
from qt_ui.windows.mission.flight.payload.loadout_helpers import format_pylon_label

if TYPE_CHECKING:
    from game.ato.loadouts import Loadout


class QLoadoutEditor(QGroupBox):
    saved = Signal(str)
    loadout_modified = Signal()

    def __init__(self, flight: Flight, flight_member: FlightMember, game: Game) -> None:
        super().__init__("Use custom loadout")
        self.flight = flight
        self.flight_member = flight_member
        self.game = game
        self.setCheckable(True)
        self.setChecked(flight_member.loadout.is_custom)

        vbox = QVBoxLayout(self)

        pylon_container = QWidget()
        layout = QGridLayout(pylon_container)
        layout.setContentsMargins(0, 0, 6, 0)
        aircraft_id = self.flight.unit_type.dcs_unit_type.id

        for i, pylon in enumerate(Pylon.iter_pylons(self.flight.unit_type)):
            label_text = format_pylon_label(aircraft_id, pylon.number, pylon.allowed)
            label = QLabel(f"<b>{label_text}</b>")
            label.setSizePolicy(
                QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            )
            layout.addWidget(label, i, 0)
            editor = QPylonEditor(game, flight, flight_member, pylon)
            editor.pylon_changed.connect(self.loadout_modified)
            layout.addWidget(editor, i, 1)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumHeight(240)
        scroll.setWidget(pylon_container)
        vbox.addWidget(scroll, 1)

        btn_layout = QGridLayout()
        save_btn = QPushButton("Save Payload")
        save_btn.setProperty("style", "btn-danger")
        save_btn.setMaximumWidth(250)
        save_btn.clicked.connect(self._save_payload)
        btn_layout.addWidget(save_btn, 0, 0)

        purge_btn = QPushButton("Create Backup")
        purge_btn.setProperty("style", "btn-success")
        purge_btn.setMaximumWidth(250)
        purge_btn.clicked.connect(self._backup_payloads)
        btn_layout.addWidget(purge_btn, 0, 1)

        clear_btn = QPushButton("Clear All")
        clear_btn.setProperty("style", "btn-warning")
        clear_btn.setToolTip("Remove weapons from all pylons")
        clear_btn.setMaximumWidth(250)
        clear_btn.clicked.connect(self._clear_all_pylons)
        btn_layout.addWidget(clear_btn, 0, 2)
        vbox.addLayout(btn_layout)

        self.setLayout(vbox)

        degraded = self._degrade_loadout_once(self.flight_member)
        for pylon_editor in self.iter_pylon_editors():
            pylon_editor.set_from(degraded, already_degraded=True)

    def _degrade_loadout_once(self, flight_member: FlightMember) -> "Loadout":
        loadout = flight_member.loadout
        if self.game.settings.restrict_weapons_by_date:
            should_apply_overrides = (
                not flight_member.is_player
                or self.game.settings.apply_target_overrides_to_loadouts
            )
            target = self.flight.package.target if should_apply_overrides else None
            return loadout.degrade_for_date(
                self.flight.unit_type,
                self.game.date,
                self.flight.squadron.coalition.faction,
                target,
            )
        return loadout

    def iter_pylon_editors(self) -> Iterator[QPylonEditor]:
        yield from self.findChildren(QPylonEditor)

    def set_flight_member(self, flight_member: FlightMember) -> None:
        self.flight_member = flight_member
        with block_signals(self):
            self.setChecked(self.flight_member.use_custom_loadout)
        degraded = self._degrade_loadout_once(flight_member)
        for pylon_editor in self.iter_pylon_editors():
            pylon_editor.set_flight_member(flight_member, degraded_loadout=degraded)

    def _backup_payloads(self) -> None:
        ac_id = self.flight.unit_type.dcs_unit_type.id
        payload_file = payloads_dir() / f"{ac_id}.lua"
        if not payload_file.exists():
            return
        backup_folder = payloads_dir(backup=True)
        backup_file = backup_folder / f"{ac_id}.lua"
        copyfile(payload_file, backup_file)
        QMessageBox.information(
            QWidget(),
            "Backup Payload",
            f"Payload file for {self.flight.unit_type.dcs_unit_type.id} was backed up successfully.\n"
            f"Location: {backup_file}",
        )

    def _save_payload(self) -> None:
        payload_name_input = self._create_input_dialog()
        if not payload_name_input.exec_():
            return
        payload_name = payload_name_input.textValue()
        ac_type = self.flight.unit_type.dcs_unit_type
        ac_id = ac_type.id
        payloads_folder = payloads_dir()
        payload_file = payloads_folder / f"{ac_id}.lua"
        ac_type.payloads[payload_name] = DcsPayload.from_flight_member(
            self.flight_member, payload_name
        ).to_dict()
        if payload_file.exists():
            self._create_backup_if_needed(ac_id)
            with payload_file.open("r", encoding="utf-8") as f:
                payloads = lua.loads(f.read())
            if payloads:
                pdict = payloads["unitPayloads"]["payloads"]
                next_key = len(pdict) + 1
                for p in pdict:
                    if pdict[p]["name"] == payload_name:
                        next_key = p
                pdict[next_key] = DcsPayload.from_flight_member(
                    self.flight_member, payload_name
                ).to_dict()
                with payload_file.open("w", encoding="utf-8") as f:
                    f.write("local unitPayloads = ")
                    f.write(lua.dumps(payloads["unitPayloads"], indent=1))
                    f.write("\nreturn unitPayloads")
        else:
            with payload_file.open("w", encoding="utf-8") as f:
                payloads = {
                    "name": f"{self.flight.unit_type.dcs_unit_type.id}",
                    "payloads": {
                        1: DcsPayload.from_flight_member(
                            self.flight_member, payload_name
                        ).to_dict(),
                    },
                    "unitType": f"{self.flight.unit_type.dcs_unit_type.id}",
                }
                f.write("local unitPayloads = ")
                f.write(lua.dumps(payloads, indent=1))
                f.write("\nreturn unitPayloads")
            self.flight.unit_type.dcs_unit_type.add_to_payload_cache(payload_file)
        self.saved.emit(payload_name)
        QMessageBox.information(
            QWidget(),
            "Payload Saved",
            f"Payload for {self.flight.unit_type.dcs_unit_type.id} was successfully saved.\n"
            f"Location: {payload_file}",
        )

    def _create_backup_if_needed(self, ac_id):
        backup_file = payloads_dir(backup=True) / f"{ac_id}.lua"
        if not backup_file.exists():
            self._backup_payloads()

    def _create_input_dialog(self):
        payload_name_input = QInputDialog()
        payload_name_input.setWindowTitle("Save payload")
        payload_name_input.setLabelText("Enter a name for the payload to be saved:")
        payload_name_input.setTextValue(f"Custom {self.flight.flight_type.name}")
        payload_name_input.setFixedWidth(500)
        return payload_name_input

    def _clear_all_pylons(self) -> None:
        for pylon_editor in self.iter_pylon_editors():
            pylon_editor.clear_pylon()
        self.loadout_modified.emit()

    def reset_pylons(self) -> None:
        self.flight_member.use_custom_loadout = self.isChecked()
        if not self.isChecked():
            for pylon_editor in self.iter_pylon_editors():
                pylon_editor.set_from(self.flight_member.loadout)
        self.loadout_modified.emit()


@dataclass
class DcsPayload:
    displayName: str
    name: str
    pylons: Dict[int, Dict[str, Union[str, int, Dict[str, Any]]]]
    tasks: Dict[int, int]

    @classmethod
    def from_flight_member(cls, member: FlightMember, payload_name: str):
        pylons = {}
        for i, nr in enumerate(member.loadout.pylons, 1):
            wpn = member.loadout.pylons[nr]
            clsid = wpn.clsid if wpn else "<CLEAN>"
            pylon_dict: Dict[str, Union[str, int, Dict[str, Any]]] = {
                "CLSID": clsid,
                "num": nr,
            }

            # Add weapon settings if present
            if nr in member.loadout.pylon_settings:
                settings = member.loadout.pylon_settings[nr]
                if settings:  # Only add if settings dict is non-empty
                    pylon_dict["settings"] = settings

            pylons[i] = pylon_dict

        return DcsPayload(
            f"{payload_name}",
            f"{payload_name}",
            pylons=pylons,
            tasks={1: 31},
        )

    def to_dict(self):
        return {
            "displayName": self.displayName,
            "name": self.name,
            "pylons": self.pylons,
            "tasks": self.tasks,
        }
