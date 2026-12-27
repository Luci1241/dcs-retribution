from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from game.ato.flightwaypoint import FlightWaypoint
from game.coords import format_point_coordinates


class QFlightWaypointInfoBox(QGroupBox):
    def __init__(self) -> None:
        super(QFlightWaypointInfoBox, self).__init__("Waypoint")
        self.x_position_label = QLabel("0")
        self.y_position_label = QLabel("0")
        self.ddm_label = QLabel("N/A")
        self.mgrs_label = QLabel("N/A")
        self.alt_label = QLabel("0")
        self.name_label = QLabel("")
        self.desc_label = QLabel("")
        self._ddm_timer = QTimer(self)
        self._ddm_timer.setSingleShot(True)
        self._mgrs_timer = QTimer(self)
        self._mgrs_timer.setSingleShot(True)
        self.init_ui()

    def init_ui(self) -> None:
        layout = QVBoxLayout()

        self.ddm_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.mgrs_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        self.copy_ddm_button = QPushButton("Copy")
        self.copy_ddm_button.setMaximumWidth(56)
        self.copy_ddm_button.setToolTip("Copy Lat/Lon DDM coordinates")
        self.copy_ddm_button.clicked.connect(
            lambda: self._copy_text(
                self.ddm_label.text(), self.copy_ddm_button, self._ddm_timer
            )
        )
        self._ddm_timer.timeout.connect(lambda: self.copy_ddm_button.setText("Copy"))

        self.copy_mgrs_button = QPushButton("Copy")
        self.copy_mgrs_button.setMaximumWidth(56)
        self.copy_mgrs_button.setToolTip("Copy MGRS grid coordinates")
        self.copy_mgrs_button.clicked.connect(
            lambda: self._copy_text(
                self.mgrs_label.text(), self.copy_mgrs_button, self._mgrs_timer
            )
        )
        self._mgrs_timer.timeout.connect(lambda: self.copy_mgrs_button.setText("Copy"))

        ddm_layout = QHBoxLayout()
        ddm_layout.addWidget(QLabel("<b>Lat/Lon (DDM) : </b>"))
        ddm_layout.addWidget(self.ddm_label)
        ddm_layout.addStretch()
        ddm_layout.addWidget(self.copy_ddm_button)

        mgrs_layout = QHBoxLayout()
        mgrs_layout.addWidget(QLabel("<b>MGRS : </b>"))
        mgrs_layout.addWidget(self.mgrs_label)
        mgrs_layout.addStretch()
        mgrs_layout.addWidget(self.copy_mgrs_button)

        xy_layout = QHBoxLayout()
        xy_layout.addWidget(QLabel("<b>X : </b>"))
        xy_layout.addWidget(self.x_position_label)
        xy_layout.addSpacing(12)
        xy_layout.addWidget(QLabel("<b>Y : </b>"))
        xy_layout.addWidget(self.y_position_label)
        xy_layout.addSpacing(12)
        xy_layout.addWidget(QLabel("<b>Alt : </b>"))
        xy_layout.addWidget(self.alt_label)
        xy_layout.addStretch()

        desc_layout = QHBoxLayout()
        desc_layout.addWidget(QLabel("<b>Description : </b>"))
        desc_layout.addWidget(self.desc_label)
        desc_layout.addStretch()

        layout.addLayout(ddm_layout)
        layout.addLayout(mgrs_layout)
        layout.addLayout(xy_layout)
        layout.addLayout(desc_layout)

        self.setLayout(layout)

    @staticmethod
    def _copy_text(text: str, button: QPushButton, timer: QTimer) -> None:
        if not text or text == "N/A":
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(text)
        button.setText("Copied")
        timer.start(2000)

    def set_flight_waypoint(self, flight_wpt: FlightWaypoint) -> None:
        self.x_position_label.setText(f"{flight_wpt.x:.0f}")
        self.y_position_label.setText(f"{flight_wpt.y:.0f}")
        self.alt_label.setText(f"{int(flight_wpt.alt.feet)} ft")
        self.name_label.setText(str(flight_wpt.name))
        self.desc_label.setText(str(flight_wpt.description))
        ddm_text, mgrs_text = format_point_coordinates(flight_wpt.position)
        self.ddm_label.setText(ddm_text)
        self.mgrs_label.setText(mgrs_text)
        self.setTitle(flight_wpt.name)
