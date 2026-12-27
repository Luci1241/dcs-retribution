from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import qt_ui.uiconstants as CONST
from game.debriefing_history import TurnDebriefRecord, TurnLossSummary
from game.game import Game
from qt_ui.windows.stats.QAircraftChart import QAircraftChart
from qt_ui.windows.stats.QArmorChart import QArmorChart


def _populate_summary_table(table: QTableWidget, summary: TurnLossSummary) -> None:
    rows = summary.rows()
    table.setRowCount(len(rows))
    for r_idx, (label, count) in enumerate(rows):
        cat_item = QTableWidgetItem(label)
        cat_item.setFlags(cat_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        cnt_item = QTableWidgetItem(str(count))
        cnt_item.setFlags(cnt_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        cnt_item.setTextAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        table.setItem(r_idx, 0, cat_item)
        table.setItem(r_idx, 1, cnt_item)


def _make_readonly_table(headers: list[str]) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setAlternatingRowColors(True)
    table.setSortingEnabled(True)
    table.verticalHeader().setVisible(False)
    table.setStyleSheet(
        "QTableWidget {"
        "  background-color: #14202B;"
        "  alternate-background-color: #192633;"
        "  gridline-color: #2C3E4C;"
        "  color: #FFFFFF;"
        "}"
    )
    header = table.horizontalHeader()
    header.setStretchLastSection(False)
    if headers:
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, len(headers)):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
    return table


class _NumericTableItem(QTableWidgetItem):
    def __init__(self, value: int) -> None:
        super().__init__(str(value))
        self._value = value
        self.setFlags(self.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.setTextAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

    def __lt__(self, other: QTableWidgetItem) -> bool:
        if isinstance(other, _NumericTableItem):
            return self._value < other._value
        return super().__lt__(other)


class QDebriefHistoryTab(QWidget):
    """Turn-by-turn persisted BDA/debriefing history browser."""

    def __init__(self, game: Game, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.game = game
        self.records: list[TurnDebriefRecord] = list(
            reversed(getattr(game, "debriefing_history", []) or [])
        )

        root = QVBoxLayout(self)
        if not self.records:
            empty = QLabel("No completed turns recorded yet.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: #B7C0C6;")
            root.addWidget(empty)
            return

        splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(splitter)

        self.turn_list = QListWidget()
        self.turn_list.setMaximumWidth(210)
        self.turn_list.setStyleSheet(
            "QListWidget { background-color: #14202B; border: 1px solid #435466; color: #FFFFFF; }"
        )
        for rec in self.records:
            date_txt = f" ({rec.date_iso})" if rec.date_iso else ""
            status = "" if rec.mission_ended else " [Aborted]"
            self.turn_list.addItem(f"Turn {rec.turn}{date_txt}{status}")
        self.turn_list.currentRowChanged.connect(self.on_turn_changed)
        splitter.addWidget(self.turn_list)

        detail_widget = QWidget()
        detail_layout = QHBoxLayout(detail_widget)

        self.blue_group = QGroupBox("Blue Losses")
        blue_vbox = QVBoxLayout(self.blue_group)
        self.blue_table = _make_readonly_table(["Category", "Count"])
        self.blue_table.setSortingEnabled(False)
        blue_vbox.addWidget(self.blue_table)
        detail_layout.addWidget(self.blue_group)

        self.red_group = QGroupBox("Red Losses")
        red_vbox = QVBoxLayout(self.red_group)
        self.red_table = _make_readonly_table(["Category", "Count"])
        self.red_table.setSortingEnabled(False)
        red_vbox.addWidget(self.red_table)
        detail_layout.addWidget(self.red_group)

        splitter.addWidget(detail_widget)
        splitter.setStretchFactor(1, 1)

        self.turn_list.setCurrentRow(0)

    def on_turn_changed(self, row: int) -> None:
        if row < 0 or row >= len(self.records):
            return
        record = self.records[row]
        self.blue_group.setTitle(
            f"{record.blue.country_name} (Blue) — Turn {record.turn}"
        )
        self.red_group.setTitle(f"{record.red.country_name} (Red) — Turn {record.turn}")
        _populate_summary_table(self.blue_table, record.blue)
        _populate_summary_table(self.red_table, record.red)


class QSquadronPilotSummaryTab(QWidget):
    """Sortable Squadron and Pilot sortie/loss summary tab."""

    def __init__(self, game: Game, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.game = game

        root = QVBoxLayout(self)

        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Coalition:"))
        self.side_filter = QComboBox()
        self.side_filter.addItem("All", "all")
        self.side_filter.addItem("Blue", "blue")
        self.side_filter.addItem("Red", "red")
        self.side_filter.currentIndexChanged.connect(self.refresh)
        filter_row.addWidget(self.side_filter)
        filter_row.addStretch()
        root.addLayout(filter_row)

        splitter = QSplitter(Qt.Orientation.Vertical)
        root.addWidget(splitter, 1)

        sq_group = QGroupBox("Squadrons")
        sq_layout = QVBoxLayout(sq_group)
        self.squadron_table = _make_readonly_table(
            [
                "Squadron",
                "Airframe",
                "Base",
                "Owned",
                "Losses",
                "Active Pilots",
                "Dead Pilots",
                "Sorties",
            ]
        )
        sq_layout.addWidget(self.squadron_table)
        splitter.addWidget(sq_group)

        pilot_group = QGroupBox("Pilots")
        pilot_layout = QVBoxLayout(pilot_group)
        self.pilot_table = _make_readonly_table(
            ["Pilot", "Squadron", "Airframe", "Type", "Status", "Sorties"]
        )
        pilot_layout.addWidget(self.pilot_table)
        splitter.addWidget(pilot_group)

        self.refresh()

    def refresh(self) -> None:
        side = self.side_filter.currentData() or "all"
        coalitions = []
        if side in ("all", "blue"):
            coalitions.append(self.game.blue)
        if side in ("all", "red"):
            coalitions.append(self.game.red)

        sq_rows = []
        pilot_rows = []
        for coalition in coalitions:
            air_wing = getattr(coalition, "air_wing", None)
            if air_wing is None:
                continue
            for squadron in air_wing.iter_squadrons():
                roster = list(getattr(squadron, "current_roster", []) or [])
                total_sorties = sum(
                    int(getattr(getattr(p, "record", None), "missions_flown", 0) or 0)
                    for p in roster
                )
                active_count = len(getattr(squadron, "active_pilots", []) or [])
                dead_count = len(getattr(squadron, "dead_pilots", []) or [])
                sq_rows.append(
                    (
                        str(squadron.name),
                        squadron.aircraft.display_name,
                        squadron.location.name if squadron.location else "N/A",
                        int(getattr(squadron, "owned_aircraft", 0) or 0),
                        int(getattr(squadron, "destroyed_aircraft", 0) or 0),
                        active_count,
                        dead_count,
                        total_sorties,
                    )
                )
                for pilot in roster:
                    status = getattr(getattr(pilot, "status", None), "value", "Unknown")
                    sorties = int(
                        getattr(getattr(pilot, "record", None), "missions_flown", 0)
                        or 0
                    )
                    pilot_rows.append(
                        (
                            str(getattr(pilot, "name", "Unknown")),
                            str(squadron.name),
                            squadron.aircraft.display_name,
                            "Player" if getattr(pilot, "player", False) else "AI",
                            str(status),
                            sorties,
                        )
                    )

        self.squadron_table.setSortingEnabled(False)
        self.squadron_table.setRowCount(len(sq_rows))
        for r, (name, ac, base, owned, losses, active_p, dead_p, sorties) in enumerate(
            sq_rows
        ):
            for c, txt in enumerate((name, ac, base)):
                item = QTableWidgetItem(txt)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.squadron_table.setItem(r, c, item)
            for c, val in enumerate(
                (owned, losses, active_p, dead_p, sorties), start=3
            ):
                self.squadron_table.setItem(r, c, _NumericTableItem(val))
        self.squadron_table.setSortingEnabled(True)

        self.pilot_table.setSortingEnabled(False)
        self.pilot_table.setRowCount(len(pilot_rows))
        for r, (name, sq, ac, ptype, status, sorties) in enumerate(pilot_rows):
            for c, txt in enumerate((name, sq, ac, ptype, status)):
                item = QTableWidgetItem(txt)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.pilot_table.setItem(r, c, item)
            self.pilot_table.setItem(r, 5, _NumericTableItem(sorties))
        self.pilot_table.setSortingEnabled(True)


class QStatsWindow(QDialog):
    def __init__(self, game: Game):
        super(QStatsWindow, self).__init__()

        self.game = game
        self.setModal(True)
        self.setWindowTitle("Stats")
        self.setWindowIcon(CONST.ICONS["Statistics"])
        self.setMinimumSize(780, 480)

        self.layout = QGridLayout()
        self.aircraft_charts = QAircraftChart(self.game)
        self.armor_charts = QArmorChart(self.game)
        self.history_tab = QDebriefHistoryTab(self.game)
        self.squadron_tab = QSquadronPilotSummaryTab(self.game)

        self.tabview = QTabWidget()
        self.tabview.addTab(self.aircraft_charts, "Aircraft")
        self.tabview.addTab(self.armor_charts, "Armor")
        self.tabview.addTab(self.history_tab, "BDA History")
        self.tabview.addTab(self.squadron_tab, "Squadrons & Pilots")
        self.layout.addWidget(self.tabview, 0, 0)
        self.setLayout(self.layout)
