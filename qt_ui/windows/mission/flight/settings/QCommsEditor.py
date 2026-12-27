from PySide6.QtCore import QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from game.ato import Flight, FlightType
from game.ato.comm_plan import build_comm_plan_preview
from qt_ui.models import GameModel
from qt_ui.widgets.QCallsignWidget import QCallsignWidget
from qt_ui.widgets.QFrequencyWidget import QFrequencyWidget
from qt_ui.widgets.QTacanWidget import QTacanWidget


class QCommsEditor(QGroupBox):
    def __init__(self, flight: Flight, game: GameModel):
        super(QCommsEditor, self).__init__("COMMs")
        self.flight = flight
        self.game_model = game

        layout = QVBoxLayout()

        is_refuel = flight.flight_type == FlightType.REFUELING
        has_tacan = flight.unit_type.dcs_unit_type.tacan

        self.freq_widget = QFrequencyWidget(flight, game)
        self.freq_widget.freq_changed.connect(self.refresh_preview)
        layout.addWidget(self.freq_widget)

        self.callsign_widget = QCallsignWidget(flight, game)
        self.callsign_widget.callsign_changed.connect(self.refresh_preview)
        layout.addWidget(self.callsign_widget)

        self.tacan_widget: QTacanWidget | None = None
        if is_refuel and has_tacan:
            self.tacan_widget = QTacanWidget(flight, game)
            self.tacan_widget.tacan_changed.connect(self.refresh_preview)
            layout.addWidget(self.tacan_widget)

        preview_header = QHBoxLayout()
        preview_label = QLabel("<b>Comm Plan / Kneeboard Preview</b>")
        preview_header.addWidget(preview_label)
        preview_header.addStretch()

        self.copy_comm_plan_btn = QPushButton("Copy Comm Plan")
        self.copy_comm_plan_btn.setProperty("style", "btn-primary")
        self.copy_comm_plan_btn.setToolTip(
            "Copy this flight's comm plan summary to the clipboard."
        )
        self.copy_comm_plan_btn.clicked.connect(self.copy_comm_plan)

        from game.radio.presets import aircraft_has_radio_panel

        self.radio_presets_btn = QPushButton("Radio Presets...")
        has_panel = aircraft_has_radio_panel(flight.unit_type)
        self.radio_presets_btn.setEnabled(has_panel)
        self.radio_presets_btn.setToolTip(
            "Configure per-flight custom radio channel presets (e.g. AH-64D VHF FM intra-flight)."
            if has_panel
            else "This aircraft has no configurable DCS radio preset panels."
        )
        self.radio_presets_btn.clicked.connect(self.edit_radio_presets)
        preview_header.addWidget(self.radio_presets_btn)
        preview_header.addWidget(self.copy_comm_plan_btn)
        layout.addLayout(preview_header)

        self.comm_plan_preview = QPlainTextEdit()
        self.comm_plan_preview.setReadOnly(True)
        mono = QFont("Consolas")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        mono.setPointSize(9)
        self.comm_plan_preview.setFont(mono)
        self.comm_plan_preview.setStyleSheet(
            "QPlainTextEdit {"
            "  background-color: #1D2731;"
            "  color: #E6EDF3;"
            "  border: 1px solid #435466;"
            "  border-radius: 2px;"
            "  padding: 4px;"
            "}"
        )
        self.comm_plan_preview.setMaximumHeight(165)
        self.comm_plan_preview.setMinimumHeight(105)
        layout.addWidget(self.comm_plan_preview)

        self._copy_reset_timer = QTimer(self)
        self._copy_reset_timer.setSingleShot(True)
        self._copy_reset_timer.timeout.connect(
            lambda: self.copy_comm_plan_btn.setText("Copy Comm Plan")
        )

        self.setLayout(layout)
        self.refresh_preview()

    def edit_radio_presets(self) -> None:
        from PySide6.QtWidgets import QDialog
        from qt_ui.windows.QRadioPresetsDialog import QRadioPresetsDialog

        dlg = QRadioPresetsDialog(
            self.flight.unit_type,
            self.flight.effective_radio_presets(),
            f"Radio Presets — {self.flight}",
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            updated = dlg.result_presets()
            sq_presets = getattr(self.flight.squadron, "radio_presets", None) or {}
            # Preserve explicit removals of inherited squadron preset keys.
            for k in sq_presets:
                if k not in updated:
                    updated[k] = []
            self.flight.radio_presets = updated
            self.refresh_preview()

    def refresh_preview(self, *_args) -> None:
        self.comm_plan_preview.setPlainText(
            build_comm_plan_preview(self.flight, self.game_model.game)
        )

    def copy_comm_plan(self) -> None:
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self.comm_plan_preview.toPlainText())
        self.copy_comm_plan_btn.setText("Copied!")
        self._copy_reset_timer.start(2500)
