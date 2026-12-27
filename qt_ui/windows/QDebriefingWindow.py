import logging
from typing import Callable, Dict, Optional, TypeVar

from PySide6.QtGui import QIcon, QPixmap, QCloseEvent
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from game.debriefing import Debriefing
from game.debriefing_history import TurnDebriefRecord, TurnLossSummary
from game.theater import Player
from qt_ui.windows.GameUpdateSignal import GameUpdateSignal

T = TypeVar("T")


class LossGrid(QGridLayout):
    def __init__(self, debriefing: Debriefing, player: Player) -> None:
        super().__init__()

        self.add_loss_rows(
            debriefing.aircraft_losses_by_type(player), lambda u: u.display_name
        )
        self.add_loss_rows(
            debriefing.front_line_losses_by_type(player), lambda u: str(u)
        )
        self.add_loss_rows(
            debriefing.motorpool_losses_by_type(player),
            lambda u: f"{u} from motorpool",
        )
        self.add_loss_rows(
            debriefing.convoy_losses_by_type(player), lambda u: f"{u} from convoy"
        )
        self.add_loss_rows(
            debriefing.cargo_ship_losses_by_type(player),
            lambda u: f"{u} from cargo ship",
        )
        self.add_loss_rows(
            debriefing.airlift_losses_by_type(player), lambda u: f"{u} from airlift"
        )
        self.add_loss_rows(debriefing.ground_object_losses_by_type(player), lambda u: u)
        self.add_loss_rows(debriefing.scenery_losses_by_type(player), lambda u: u)

        if self.rowCount() == 0:
            self.addWidget(QLabel("None"), 0, 0)

    def add_loss_rows(self, losses: Dict[T, int], make_name: Callable[[T], str]):
        for unit_type, count in losses.items():
            row = self.rowCount()
            try:
                name = make_name(unit_type)
            except AttributeError:
                logging.exception(f"Could not make unit name for {unit_type}")
                name = unit_type.id
            self.addWidget(QLabel(name), row, 0)
            self.addWidget(QLabel(str(count)), row, 1)


class SummaryLossGrid(QGridLayout):
    def __init__(self, summary: TurnLossSummary) -> None:
        super().__init__()
        rows = [(label, count) for label, count in summary.rows() if count > 0]
        if not rows:
            self.addWidget(QLabel("None"), 0, 0)
            return
        for row_idx, (label, count) in enumerate(rows):
            self.addWidget(QLabel(label), row_idx, 0)
            self.addWidget(QLabel(str(count)), row_idx, 1)


class ScrollingCasualtyReportContainer(QGroupBox):
    def __init__(self, debriefing: Debriefing, player: Player) -> None:
        country = (
            debriefing.player_country if player.is_blue else debriefing.enemy_country
        )
        super().__init__(f"{country}'s lost units:")
        self.player = player
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        layout = QVBoxLayout()
        layout.addWidget(self.scroll_area)
        self.setLayout(layout)
        self.show_debriefing(debriefing)

    def show_debriefing(self, debriefing: Debriefing) -> None:
        country = (
            debriefing.player_country
            if self.player.is_blue
            else debriefing.enemy_country
        )
        self.setTitle(f"{country}'s lost units:")
        scroll_content = QWidget()
        scroll_content.setLayout(LossGrid(debriefing, self.player))
        self.scroll_area.setWidget(scroll_content)

    def show_summary(self, summary: TurnLossSummary) -> None:
        self.setTitle(f"{summary.country_name}'s lost units:")
        scroll_content = QWidget()
        scroll_content.setLayout(SummaryLossGrid(summary))
        self.scroll_area.setWidget(scroll_content)


class QDebriefingWindow(QDialog):
    def __init__(self, debriefing: Debriefing):
        super(QDebriefingWindow, self).__init__()
        self.debriefing = debriefing

        self.setModal(True)
        self.setWindowTitle("Debriefing")
        self.setMinimumSize(420, 320)
        self.resize(680, 560)
        self.setWindowIcon(QIcon("./resources/icon.png"))

        layout = QVBoxLayout()
        self.setLayout(layout)

        header = QLabel(self)
        header.setGeometry(0, 0, 655, 106)
        pixmap = QPixmap("./resources/ui/debriefing.png")
        header.setPixmap(pixmap)
        layout.addWidget(header)

        title_row = QHBoxLayout()
        title = QLabel("<b>Casualty report</b>")
        title_row.addWidget(title)
        title_row.addStretch()

        title_row.addWidget(QLabel("Viewing:"))
        self.turn_selector = QComboBox()
        current_turn = getattr(debriefing.game, "turn", 0)
        self.turn_selector.addItem(f"Current Turn (Turn {current_turn})", None)
        history = list(getattr(debriefing.game, "debriefing_history", []) or [])
        for record in reversed(history):
            if isinstance(record, TurnDebriefRecord) and record.turn != current_turn:
                date_part = f" — {record.date_iso}" if record.date_iso else ""
                self.turn_selector.addItem(f"Turn {record.turn}{date_part}", record)
        self.turn_selector.currentIndexChanged.connect(self.on_turn_selected)
        title_row.addWidget(self.turn_selector)
        layout.addLayout(title_row)

        self.player_lost_units = ScrollingCasualtyReportContainer(
            debriefing, player=Player.BLUE
        )
        layout.addWidget(self.player_lost_units, 1)

        self.enemy_lost_units = ScrollingCasualtyReportContainer(
            debriefing, player=Player.RED
        )
        layout.addWidget(self.enemy_lost_units, 1)

        okay = QPushButton("Okay")
        okay.clicked.connect(self.close)
        layout.addWidget(okay)

    def on_turn_selected(self, index: int) -> None:
        record: Optional[TurnDebriefRecord] = self.turn_selector.itemData(index)
        if record is None:
            self.player_lost_units.show_debriefing(self.debriefing)
            self.enemy_lost_units.show_debriefing(self.debriefing)
        else:
            self.player_lost_units.show_summary(record.blue)
            self.enemy_lost_units.show_summary(record.red)

    def closeEvent(self, event: QCloseEvent) -> None:
        super().closeEvent(event)
        state = self.debriefing.game.check_win_loss()
        GameUpdateSignal.get_instance().gameStateChanged(state)
