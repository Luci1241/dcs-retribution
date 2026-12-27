from typing import Optional

from PySide6.QtCore import QItemSelectionModel, QPoint, QModelIndex
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QHeaderView,
    QSizePolicy,
    QTableView,
    QStyledItemDelegate,
    QWidget,
    QStyleOptionViewItem,
    QDoubleSpinBox,
)

from game.ato.flight import Flight
from game.ato.flightwaypoint import FlightWaypoint
from game.ato.flightwaypointtype import FlightWaypointType
from game.ato.package import Package
from game.coords import leg_distance_nm_and_bearing
from game.utils import Distance
from qt_ui.windows.mission.flight.waypoints.QFlightWaypointItem import QWaypointItem

HEADER_LABELS = ["Name", "Alt (ft)", "Alt Type", "Dist (nm)", "Brg", "TOT/DEPART"]


class AltitudeEditorDelegate(QStyledItemDelegate):
    def createEditor(
        self, parent: QWidget, option: QStyleOptionViewItem, index: QModelIndex
    ) -> QDoubleSpinBox:
        editor = QDoubleSpinBox(parent)
        editor.setMinimum(0)
        editor.setMaximum(40000)
        editor.setDecimals(0)
        editor.setSingleStep(1000)
        return editor


class QFlightWaypointList(QTableView):
    def __init__(self, package: Package, flight: Flight):
        super().__init__()
        self._last_waypoint: Optional[FlightWaypoint] = None
        self.package = package
        self.flight = flight

        self.model = QStandardItemModel(self)
        self.model.itemChanged.connect(self.on_changed)
        self.setModel(self.model)
        self.model.setHorizontalHeaderLabels(HEADER_LABELS)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumWidth(420)
        self._configure_header_modes()
        self.update_list()

        self.selectionModel().setCurrentIndex(
            self.indexAt(QPoint(1, 1)), QItemSelectionModel.SelectionFlag.Select
        )

        self.altitude_editor_delegate = AltitudeEditorDelegate(self)
        self.setItemDelegateForColumn(1, self.altitude_editor_delegate)

    def _configure_header_modes(self) -> None:
        header = self.horizontalHeader()
        header.setStretchLastSection(False)
        if self.model.columnCount() >= 6:
            header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            for col in range(1, 6):
                header.setSectionResizeMode(
                    col, QHeaderView.ResizeMode.ResizeToContents
                )

    def update_list(self) -> None:
        # ignore signals when updating list so on_changed does not fire
        self.model.blockSignals(True)
        try:
            # We need to keep just the row and rebuild the index later because the
            # QModelIndex will not be valid after the model is cleared.
            current_index = self.currentIndex().row()
            self.model.clear()

            self.model.setHorizontalHeaderLabels(HEADER_LABELS)
            self._configure_header_modes()

            waypoints = self.flight.flight_plan.waypoints
            prev_wpt: Optional[FlightWaypoint] = None
            for row, waypoint in enumerate(waypoints):
                self._add_waypoint_row(row, self.flight, waypoint, prev_wpt)
                prev_wpt = waypoint
            if waypoints:
                safe_row = max(0, min(current_index, len(waypoints) - 1))
                self.selectionModel().setCurrentIndex(
                    self.model.index(safe_row, 0),
                    QItemSelectionModel.SelectionFlag.Select,
                )
            self.model.setVerticalHeaderLabels([str(n) for n in range(len(waypoints))])
            self.verticalHeader().setMaximumWidth(25)

            self.resizeColumnsToContents()
        finally:
            # stop ignoring signals
            self.model.blockSignals(False)
            self.update(self.currentIndex())

    def _add_waypoint_row(
        self,
        row: int,
        flight: Flight,
        waypoint: FlightWaypoint,
        prev_waypoint: Optional[FlightWaypoint] = None,
    ) -> None:
        self.model.insertRow(self.model.rowCount())

        self.model.setItem(row, 0, QWaypointItem(waypoint, row))

        altitude = round(waypoint.alt.feet)
        altitude_item = QStandardItem(f"{altitude}")
        altitude_item.setEditable(True)
        self.model.setItem(row, 1, altitude_item)

        altitude_type = "AGL" if waypoint.alt_type == "RADIO" else "MSL"
        altitude_type_item = QStandardItem(f"{altitude_type}")
        altitude_type_item.setEditable(False)
        self.model.setItem(row, 2, altitude_type_item)

        if row == 0 or prev_waypoint is None:
            dist_text = "—"
            brg_text = "—"
        else:
            dist_nm, brg_deg = leg_distance_nm_and_bearing(
                prev_waypoint.position, waypoint.position
            )
            dist_text = f"{dist_nm:.1f}"
            brg_text = f"{brg_deg:03d}°" if brg_deg is not None else "—"

        dist_item = QStandardItem(dist_text)
        dist_item.setEditable(False)
        self.model.setItem(row, 3, dist_item)

        brg_item = QStandardItem(brg_text)
        brg_item.setEditable(False)
        self.model.setItem(row, 4, brg_item)

        tot = self.tot_text(flight, waypoint)
        tot_item = QStandardItem(tot)
        tot_item.setEditable(False)
        self.model.setItem(row, 5, tot_item)

    def on_changed(self) -> None:
        for i in range(self.model.rowCount()):
            # waypoints materializes a fresh list each access; resolve once per row so the
            # altitude and name edits land on the same waypoint object.
            waypoint = self.flight.flight_plan.waypoints[i]
            altitude_feet = float(self.model.item(i, 1).text())
            waypoint.alt = Distance.from_feet(altitude_feet)
            waypoint.apply_name_edit(self.model.item(i, 0).text())

    def tot_text(
        self,
        flight: Flight,
        waypoint: FlightWaypoint,
    ) -> str:
        if waypoint.waypoint_type == FlightWaypointType.TAKEOFF:
            self.update_last_tot(flight.flight_plan.takeoff_time())
            self._last_waypoint = waypoint
            return self.takeoff_text(flight)
        prefix = ""
        time = flight.flight_plan.tot_for_waypoint(waypoint)
        if time is None:
            prefix = "Depart "
            time = flight.flight_plan.depart_time_for_waypoint(waypoint)
        if time is None and self._last_waypoint is not None:
            prefix = ""
            timedelta = flight.flight_plan.travel_time_between_waypoints(
                self._last_waypoint, waypoint
            )
            time = self._last_tot + timedelta
        elif time is None:
            return ""
        self.update_last_tot(time)
        self._last_waypoint = waypoint
        return f"{prefix}{time:%H:%M:%S}"

    @staticmethod
    def takeoff_text(flight: Flight) -> str:
        return f"{flight.flight_plan.takeoff_time():%H:%M:%S}"

    def update_last_tot(self, time) -> None:
        if time is not None:
            self._last_tot = time
