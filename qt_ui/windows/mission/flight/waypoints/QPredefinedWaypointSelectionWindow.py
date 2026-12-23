from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidgetAction,
)

from game import Game
from game.ato.flight import Flight
from game.ato.flightwaypoint import FlightWaypoint
from qt_ui.uiconstants import EVENT_ICONS
from qt_ui.windows.mission.flight.waypoints.QFlightWaypointInfoBox import (
    QFlightWaypointInfoBox,
)
from qt_ui.windows.mission.flight.waypoints.waypoint_helpers import (
    ObjectiveWaypointGroup,
    PredefinedWaypointEntry,
    PredefinedWaypointTree,
    build_predefined_waypoint_tree,
    waypoints_for_selection,
)

PREDEFINED_WAYPOINT_CATEGORIES = [
    "Frontline (CAS AREA)",
    "Building",
    "Units",
    "Airbase",
]

_NEARBY_OBJECTIVE_NM = 50.0
_MAX_SEARCH_RESULTS = 40


class QPredefinedWaypointSelectionWindow(QDialog):
    # (list[FlightWaypoint], insert_after_row)
    waypoints_added = Signal(list, int)

    def __init__(
        self,
        game: Game,
        flight: Flight,
        flight_waypoint_list,
        insert_after_row: Optional[int] = None,
    ):
        super(QPredefinedWaypointSelectionWindow, self).__init__()
        self.game = game
        self.flight = flight
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setMinimumSize(440, 300)
        self.setModal(True)
        self.setWindowTitle("Add Predefined Waypoint")
        self.setWindowIcon(EVENT_ICONS["strike"])
        self.flight_waypoint_list = flight_waypoint_list

        self._waypoints = list(self.flight.flight_plan.waypoints)
        default_row = (
            insert_after_row
            if insert_after_row is not None
            else max(0, len(self._waypoints) - 1)
        )
        default_row = max(0, min(default_row, max(0, len(self._waypoints) - 1)))

        self.insert_after_combo = QComboBox()
        for row, wpt in enumerate(self._waypoints):
            self.insert_after_combo.addItem(f"{row}: {wpt.display_name}", row)
        self.insert_after_combo.setCurrentIndex(default_row)
        self.insert_after_combo.currentIndexChanged.connect(self._rebuild_tree)

        self.sort_origin_label = QLabel()
        self.sort_origin_label.setStyleSheet("color: #B7C0C6;")

        self.wpt_picker_button = QPushButton("Select waypoint...")
        self.wpt_picker_button.setMinimumWidth(260)
        self.wpt_picker_button.clicked.connect(self._open_waypoint_menu)

        self._tree: Optional[PredefinedWaypointTree] = None
        self._selected_entry: Optional[PredefinedWaypointEntry] = None
        self.selected_waypoints: list[FlightWaypoint] = []
        self.wpt_info = QFlightWaypointInfoBox()

        self.add_button = QPushButton("Add")
        self.add_button.setDisabled(True)
        self.add_button.clicked.connect(self.add_waypoint)

        self.include_all = QCheckBox()
        self.include_all.setChecked(True)
        self.include_all.stateChanged.connect(self._update_selected_waypoints)

        self.init_ui()
        self._rebuild_tree()

    def init_ui(self) -> None:
        layout = QVBoxLayout()

        insert_layout = QHBoxLayout()
        insert_layout.addWidget(QLabel("Insert after : "))
        insert_layout.addWidget(self.insert_after_combo, 1)
        layout.addLayout(insert_layout)

        wpt_layout = QHBoxLayout()
        wpt_layout.addWidget(QLabel("Waypoint : "))
        wpt_layout.addWidget(self.wpt_picker_button, 1)
        layout.addLayout(wpt_layout)

        layout.addWidget(self.sort_origin_label)
        layout.addWidget(self.wpt_info)

        include_all = QHBoxLayout()
        include_all.addWidget(QLabel("Include all objects from the same location : "))
        include_all.addWidget(self.include_all)
        include_all.addStretch()
        layout.addLayout(include_all)

        layout.addStretch()
        layout.addWidget(self.add_button)

        self.setLayout(layout)

    def _reference_point(self):
        row = self.insert_after_combo.currentIndex()
        if 0 <= row < len(self._waypoints):
            wpt = self._waypoints[row]
            return wpt.position, f"{row}: {wpt.display_name}"
        return self.flight.departure.position, self.flight.departure.name

    def _entry_identity(
        self, entry: PredefinedWaypointEntry
    ) -> tuple[str, int, float, float, str, tuple[int, ...]]:
        wpt = entry.waypoint
        target_ids = tuple(id(t) for t in wpt.targets)
        return (
            entry.group_key,
            wpt.waypoint_type.value,
            wpt.position.x,
            wpt.position.y,
            wpt.name,
            target_ids,
        )

    def _find_matching_entry(
        self, tree: PredefinedWaypointTree, target: PredefinedWaypointEntry
    ) -> Optional[PredefinedWaypointEntry]:
        key = self._entry_identity(target)
        for candidate in tree.all_entries_by_distance():
            if self._entry_identity(candidate) == key:
                return candidate
        return None

    def _rebuild_tree(self) -> None:
        ref_point, ref_label = self._reference_point()
        self.sort_origin_label.setText(f"Sorted by distance from: {ref_label}")
        self._tree = build_predefined_waypoint_tree(self.game, ref_point)
        if self._selected_entry is not None:
            matched = self._find_matching_entry(self._tree, self._selected_entry)
            self._selected_entry = matched
            if matched is not None:
                self.wpt_picker_button.setText(matched.menu_label)
            else:
                self.wpt_picker_button.setText("Select waypoint...")
        self._update_selected_waypoints()

    def _select_entry(self, entry: PredefinedWaypointEntry) -> None:
        self._selected_entry = entry
        self.wpt_picker_button.setText(entry.menu_label)
        self._update_selected_waypoints()

    def _update_selected_waypoints(self) -> None:
        if self._tree is None or self._selected_entry is None:
            self.selected_waypoints = []
            self.add_button.setDisabled(True)
            return
        self.selected_waypoints = waypoints_for_selection(
            self._tree, self._selected_entry, self.include_all.isChecked()
        )
        if not self.selected_waypoints:
            self.add_button.setDisabled(True)
        else:
            self.wpt_info.set_flight_waypoint(self.selected_waypoints[0])
            self.add_button.setDisabled(False)

    def _add_entry_action(self, menu: QMenu, entry: PredefinedWaypointEntry) -> QAction:
        action = QAction(entry.menu_label, menu)
        action.triggered.connect(lambda _checked=False, e=entry: self._select_entry(e))
        menu.addAction(action)
        return action

    def _add_objective_group_submenu(
        self, parent: QMenu, group: ObjectiveWaypointGroup
    ) -> None:
        submenu = parent.addMenu(f"{group.obj_name} ({group.distance_nm:.0f} nm)")
        for entry in group.entries:
            self._add_entry_action(submenu, entry)

    def _build_waypoint_menu(self) -> QMenu:
        assert self._tree is not None
        menu = QMenu(self)
        menu.setMinimumWidth(max(360, self.wpt_picker_button.width()))

        search_edit = QLineEdit(menu)
        search_edit.setPlaceholderText("Search objectives, units, or airbases...")
        search_edit.setClearButtonEnabled(True)
        search_action = QWidgetAction(menu)
        search_action.setDefaultWidget(search_edit)
        menu.addAction(search_action)

        sep = menu.addSeparator()

        browse_actions: list[QAction] = []

        cp_menu = menu.addMenu(f"Control Points ({len(self._tree.control_points)})")
        for entry in self._tree.control_points:
            self._add_entry_action(cp_menu, entry)
        browse_actions.append(cp_menu.menuAction())

        if self._tree.frontlines:
            fl_menu = menu.addMenu(f"Frontlines ({len(self._tree.frontlines)})")
            for entry in self._tree.frontlines:
                self._add_entry_action(fl_menu, entry)
            browse_actions.append(fl_menu.menuAction())

        nearby = sorted(
            (
                g
                for g in (*self._tree.enemy_objectives, *self._tree.friendly_objectives)
                if g.distance_nm <= _NEARBY_OBJECTIVE_NM
            ),
            key=lambda g: (g.distance_nm, g.obj_name.casefold()),
        )
        if nearby:
            nearby_menu = menu.addMenu(
                f"Nearby Objectives (<= {int(_NEARBY_OBJECTIVE_NM)} nm) ({len(nearby)})"
            )
            for group in nearby:
                self._add_objective_group_submenu(nearby_menu, group)
            browse_actions.append(nearby_menu.menuAction())

        if self._tree.enemy_objectives:
            enemy_menu = menu.addMenu(
                f"Enemy Objectives ({len(self._tree.enemy_objectives)})"
            )
            for group in self._tree.enemy_objectives:
                self._add_objective_group_submenu(enemy_menu, group)
            browse_actions.append(enemy_menu.menuAction())

        if self._tree.friendly_objectives:
            friendly_menu = menu.addMenu(
                f"Friendly Objectives ({len(self._tree.friendly_objectives)})"
            )
            for group in self._tree.friendly_objectives:
                self._add_objective_group_submenu(friendly_menu, group)
            browse_actions.append(friendly_menu.menuAction())

        # Search hits are populated lazily when typing so opening the menu is instant.
        all_entries = self._tree.all_entries_by_distance()
        search_actions: list[QAction] = []
        no_matches_action = QAction("No matching waypoints", menu)
        no_matches_action.setEnabled(False)
        no_matches_action.setVisible(False)
        menu.addAction(no_matches_action)

        def clear_search_actions() -> None:
            for action in search_actions:
                menu.removeAction(action)
                action.deleteLater()
            search_actions.clear()

        def apply_filter(text: str) -> None:
            query = text.strip().casefold()
            searching = bool(query)
            sep.setVisible(not searching)
            for action in browse_actions:
                action.setVisible(not searching)
            clear_search_actions()
            if not searching:
                no_matches_action.setVisible(False)
                return
            hits = 0
            for entry in all_entries:
                if query in entry.search_text:
                    action = QAction(entry.menu_label, menu)
                    action.triggered.connect(
                        lambda _checked=False, e=entry: self._select_entry(e)
                    )
                    menu.insertAction(no_matches_action, action)
                    search_actions.append(action)
                    hits += 1
                    if hits >= _MAX_SEARCH_RESULTS:
                        break
            no_matches_action.setVisible(hits == 0)

        def select_first_match() -> None:
            if search_actions:
                search_actions[0].trigger()
                menu.close()

        search_edit.textChanged.connect(apply_filter)
        search_edit.returnPressed.connect(select_first_match)
        QTimer.singleShot(0, search_edit.setFocus)
        return menu

    def _open_waypoint_menu(self) -> None:
        if self._tree is None:
            self._rebuild_tree()
        menu = self._build_waypoint_menu()
        popup_pos = self.wpt_picker_button.mapToGlobal(
            QPoint(0, self.wpt_picker_button.height())
        )
        menu.exec(popup_pos)
        menu.deleteLater()

    def add_waypoint(self) -> None:
        if not self.selected_waypoints:
            return
        self.waypoints_added.emit(
            self.selected_waypoints, self.insert_after_combo.currentIndex()
        )
        self.close()
