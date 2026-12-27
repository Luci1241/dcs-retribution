from __future__ import annotations

from typing import Optional, Union

from dcs.task import Modulation
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from game.dcs.aircrafttype import AircraftType
from game.radio.presets import (
    aircraft_fm_radio_id,
    aircraft_has_radio_panel,
    aircraft_radio_panels,
    format_preset_channel_label,
)
from game.radio.radios import MHz, RadioFrequency


class QRadioPresetsDialog(QDialog):
    """Dialog for configuring custom squadron or flight radio channel presets."""

    def __init__(
        self,
        aircraft: AircraftType,
        presets: dict[Union[str, int], list[RadioFrequency]],
        title: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.aircraft = aircraft
        self._working: dict[Union[str, int], list[RadioFrequency]] = {
            k: list(v) for k, v in presets.items() if v
        }
        self.setWindowTitle(title)
        self.setMinimumWidth(460)

        root = QVBoxLayout(self)
        self._has_panel = aircraft_has_radio_panel(aircraft)
        self._panels = aircraft_radio_panels(aircraft)
        self._fm_radio_id = aircraft_fm_radio_id(aircraft)

        if not self._has_panel:
            note = QLabel(
                f"{aircraft.display_name} does not expose configurable DCS radio "
                "preset panels; custom presets cannot be applied to this airframe."
            )
            note.setWordWrap(True)
            root.addWidget(note)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            buttons.rejected.connect(self.reject)
            buttons.accepted.connect(self.reject)
            root.addWidget(buttons)
            return

        radio_row = QHBoxLayout()
        radio_row.addWidget(QLabel("Radio:"))
        self.radio_combo = QComboBox()
        self.radio_combo.addItem("Intra-Flight (Auto AM/FM)", "intra_flight")
        self.radio_combo.addItem("Inter-Flight", "inter_flight")
        for radio_id, ch_count in self._panels.items():
            label = format_preset_channel_label(aircraft, radio_id, 1).rsplit(" Ch", 1)[
                0
            ]
            self.radio_combo.addItem(
                f"{label} (Radio {radio_id}, {ch_count} ch)", radio_id
            )
        radio_row.addWidget(self.radio_combo, stretch=1)
        root.addLayout(radio_row)

        if self._fm_radio_id is not None:
            fm_row = QHBoxLayout()
            fm_label = format_preset_channel_label(
                aircraft, self._fm_radio_id, 1
            ).rsplit(" Ch", 1)[0]
            self.vhf_fm_quick_btn = QPushButton(
                f"Quick Preset: {fm_label} Intra-Flight (30.500 MHz FM)"
            )
            self.vhf_fm_quick_btn.clicked.connect(self._apply_vhf_fm_intra_flight)
            fm_row.addWidget(self.vhf_fm_quick_btn)
            root.addLayout(fm_row)

        self.channel_list = QListWidget()
        root.addWidget(self.channel_list)

        add_row = QHBoxLayout()
        self.freq_spin = QDoubleSpinBox()
        self.freq_spin.setRange(30.0, 400.0)
        self.freq_spin.setDecimals(3)
        self.freq_spin.setSingleStep(0.025)
        self.freq_spin.setSuffix(" MHz")
        self.freq_spin.setValue(30.5 if self._fm_radio_id is not None else 251.0)
        add_row.addWidget(self.freq_spin)

        self.mod_combo = QComboBox()
        self.mod_combo.addItem("AM", Modulation.AM)
        self.mod_combo.addItem("FM", Modulation.FM)
        if self._fm_radio_id is not None:
            self.mod_combo.setCurrentIndex(1)
        add_row.addWidget(self.mod_combo)

        self.add_btn = QPushButton("Add Channel")
        self.add_btn.clicked.connect(self._on_add_channel)
        add_row.addWidget(self.add_btn)

        self.remove_btn = QPushButton("Remove Selected")
        self.remove_btn.clicked.connect(self._on_remove_channel)
        add_row.addWidget(self.remove_btn)

        self.clear_btn = QPushButton("Clear Radio")
        self.clear_btn.clicked.connect(self._on_clear_radio)
        add_row.addWidget(self.clear_btn)
        root.addLayout(add_row)

        self.radio_combo.currentIndexChanged.connect(self._refresh_list)
        self._refresh_list()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def result_presets(self) -> dict[Union[str, int], list[RadioFrequency]]:
        return {k: list(v) for k, v in self._working.items() if v}

    def _current_key(self) -> Union[str, int]:
        return self.radio_combo.currentData()

    def _refresh_list(self) -> None:
        self.channel_list.clear()
        key = self._current_key()
        freqs = self._working.get(key, [])
        for idx, freq in enumerate(freqs, start=1):
            item = QListWidgetItem(f"Ch {idx}: {freq}")
            item.setData(Qt.ItemDataRole.UserRole, idx - 1)
            self.channel_list.addItem(item)

    def _apply_vhf_fm_intra_flight(self) -> None:
        self._working["intra_flight"] = [MHz(30, 500, Modulation.FM)]
        idx = self.radio_combo.findData("intra_flight")
        if idx >= 0:
            self.radio_combo.setCurrentIndex(idx)
        self._refresh_list()

    def _on_add_channel(self) -> None:
        key = self._current_key()
        hz = round(self.freq_spin.value() * 1_000_000)
        if hz % 10:
            hz = hz + 10 - (hz % 10)
        mod: Modulation = self.mod_combo.currentData()
        self._working.setdefault(key, []).append(RadioFrequency(hz, modulation=mod))
        self._refresh_list()

    def _on_remove_channel(self) -> None:
        row = self.channel_list.currentRow()
        if row < 0:
            return
        key = self._current_key()
        freqs = self._working.get(key)
        if freqs and row < len(freqs):
            freqs.pop(row)
            if not freqs:
                self._working.pop(key, None)
        self._refresh_list()

    def _on_clear_radio(self) -> None:
        self._working.pop(self._current_key(), None)
        self._refresh_list()
