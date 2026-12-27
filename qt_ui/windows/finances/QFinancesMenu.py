import itertools
from dataclasses import dataclass
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

import qt_ui.uiconstants as CONST
from game.game import Game
from game.income import BuildingIncome, Income
from game.theater import ControlPoint, Player


@dataclass(frozen=True)
class PendingExpensesSummary:
    aircraft_orders: list[tuple[str, int, float]]
    ground_orders: list[tuple[str, int, float]]
    total_pending_spend: float
    current_budget: float
    next_turn_income: float
    projected_next_turn_balance: float


def compute_pending_expenses(game: Game, player: Player) -> PendingExpensesSummary:
    """Summarize prepaid/refundable pending turn orders and next-turn projection."""
    coalition = game.coalition_for(player)
    aircraft_orders: list[tuple[str, int, float]] = []
    ground_orders: list[tuple[str, int, float]] = []
    total_pending = 0.0

    air_wing = getattr(coalition, "air_wing", None)
    if air_wing is not None:
        for squadron in air_wing.iter_squadrons():
            qty = int(getattr(squadron, "pending_deliveries", 0) or 0)
            if qty != 0:
                cost = float(qty * squadron.aircraft.price)
                aircraft_orders.append(
                    (f"{squadron.name} ({squadron.aircraft.display_name})", qty, cost)
                )
                total_pending += cost

    for cp in game.theater.controlpoints:
        if cp.captured != player:
            continue
        orders = getattr(cp, "ground_unit_orders", None)
        if orders is None:
            continue
        for unit_type, qty in getattr(orders, "units", {}).items():
            if qty != 0:
                cost = float(qty * unit_type.price)
                ground_orders.append(
                    (f"{cp.name}: {unit_type.display_name}", qty, cost)
                )
                total_pending += cost

    income_total = float(Income(game, player).total)
    current_budget = float(coalition.budget)
    # Pending orders in Retribution are already deducted from coalition.budget when placed.
    projected = current_budget + income_total

    return PendingExpensesSummary(
        aircraft_orders=aircraft_orders,
        ground_orders=ground_orders,
        total_pending_spend=total_pending,
        current_budget=current_budget,
        next_turn_income=income_total,
        projected_next_turn_balance=projected,
    )


class QHorizontalSeparationLine(QFrame):
    def __init__(self):
        super().__init__()
        self.setMinimumWidth(1)
        self.setFixedHeight(20)
        self.setFrameShape(QFrame.Shape.HLine)
        self.setFrameShadow(QFrame.Shadow.Sunken)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)


class FinancesLayout(QGridLayout):
    def __init__(self, game: Game, player: Player, total_at_top: bool = False) -> None:
        super().__init__()
        self.row = itertools.count(0)

        income = Income(game, player)
        pending = compute_pending_expenses(game, player)

        if total_at_top:
            self.add_total(game, income, player, pending)
            self.add_line()

        control_points = reversed(
            sorted(income.control_points, key=lambda c: c.income_per_turn)
        )
        for control_point in control_points:
            self.add_control_point(control_point)

        self.add_line()

        buildings = reversed(sorted(income.buildings, key=lambda b: b.income))
        for building in buildings:
            self.add_building(building)

        self.add_line()
        self.add_pending_orders(pending)

        if not total_at_top:
            self.add_line()
            self.add_total(game, income, player, pending)

    def add_pending_orders(self, pending: PendingExpensesSummary) -> None:
        self.add_row(left="<b>Pending Turn Orders (prepaid / refundable)</b>")
        if not pending.aircraft_orders and not pending.ground_orders:
            self.add_row(middle="None", right="0.0M")
            return
        for label, qty, cost in pending.aircraft_orders:
            sign = "+" if qty > 0 else ""
            cost_sign = "-" if cost > 0 else "+"
            self.add_row(
                left=label,
                middle=f"{sign}{qty} aircraft",
                right=f"{cost_sign}{abs(cost):.1f}M",
            )
        for label, qty, cost in pending.ground_orders:
            sign = "+" if qty > 0 else ""
            cost_sign = "-" if cost > 0 else "+"
            self.add_row(
                left=label,
                middle=f"{sign}{qty} unit(s)",
                right=f"{cost_sign}{abs(cost):.1f}M",
            )
        net_label = (
            f"-{pending.total_pending_spend:.1f}M"
            if pending.total_pending_spend > 0
            else (
                f"+{abs(pending.total_pending_spend):.1f}M"
                if pending.total_pending_spend < 0
                else "0.0M"
            )
        )
        self.add_row(middle="<b>Net committed</b>", right=f"<b>{net_label}</b>")

    def add_total(
        self,
        game: Game,
        income: Income,
        player: Player,
        pending: Optional[PendingExpensesSummary] = None,
    ) -> None:
        if pending is None:
            pending = compute_pending_expenses(game, player)
        self.add_row(
            middle=f"Income multiplier: {income.multiplier:.1f}",
            right=f"<b>+{income.total:.1f}M</b>",
        )
        self.add_row(
            middle="Current Balance", right=f"<b>{pending.current_budget:.1f}M</b>"
        )
        proj_row = next(self.row)
        self.addWidget(QLabel("<b>Projected Next-Turn Balance</b>"), proj_row, 1)
        proj_label = QLabel(f"{pending.projected_next_turn_balance:.1f}M")
        if pending.projected_next_turn_balance >= 0:
            proj_label.setProperty("style", "green")
        else:
            proj_label.setStyleSheet("color: #F5A623; font-weight: bold;")
        self.addWidget(proj_label, proj_row, 2)
        self.setRowStretch(next(self.row), 1)

    def add_row(
        self,
        left: Optional[str] = None,
        middle: Optional[str] = None,
        right: Optional[str] = None,
    ) -> None:
        if not any([left, middle, right]):
            raise ValueError

        row = next(self.row)
        if left is not None:
            self.addWidget(QLabel(left), row, 0)
        if middle is not None:
            self.addWidget(QLabel(middle), row, 1)
        if right is not None:
            self.addWidget(QLabel(right), row, 2)

    def add_control_point(self, control_point: ControlPoint) -> None:
        self.add_row(
            left=f"<b>{control_point.name}</b>",
            right=f"{control_point.income_per_turn}M",
        )

    def add_building(self, building: BuildingIncome) -> None:
        row = next(self.row)
        self.addWidget(
            QLabel(f"<b>{building.category.upper()} [{building.name}]</b>"), row, 0
        )
        self.addWidget(
            QLabel(f"{building.number} buildings x {building.income_per_building}M"),
            row,
            1,
        )
        rlabel = QLabel(f"{building.income}M")
        rlabel.setProperty("style", "green")
        self.addWidget(rlabel, row, 2)

    def add_line(self) -> None:
        self.addWidget(QHorizontalSeparationLine(), next(self.row), 0, 1, 3)


class QFinancesMenu(QDialog):
    def __init__(self, game: Game):
        super(QFinancesMenu, self).__init__()

        self.game = game
        self.setModal(True)
        self.setWindowTitle("Finances")
        self.setWindowIcon(CONST.ICONS["Money"])
        self.setMinimumSize(520, 360)
        self.resize(640, 560)

        root = QVBoxLayout(self)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        self.finances_layout = FinancesLayout(game, player=Player.BLUE)
        content.setLayout(self.finances_layout)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        pending = compute_pending_expenses(game, Player.BLUE)
        footer = QFrame(self)
        footer.setStyleSheet(
            "QFrame { background-color: #1D2731; border: 1px solid #435466; "
            "border-radius: 3px; padding: 6px; }"
        )
        footer_grid = QGridLayout(footer)
        footer_grid.setContentsMargins(8, 4, 8, 4)

        footer_grid.addWidget(QLabel("<b>Current Budget:</b>"), 0, 0)
        footer_grid.addWidget(QLabel(f"<b>{pending.current_budget:.1f}M</b>"), 0, 1)
        footer_grid.addWidget(QLabel("<b>Pending Orders:</b>"), 0, 2)
        pending_str = (
            f"-{pending.total_pending_spend:.1f}M"
            if pending.total_pending_spend > 0
            else (
                f"+{abs(pending.total_pending_spend):.1f}M"
                if pending.total_pending_spend < 0
                else "0.0M"
            )
        )
        footer_grid.addWidget(QLabel(pending_str), 0, 3)

        footer_grid.addWidget(QLabel("<b>Next-Turn Income:</b>"), 1, 0)
        footer_grid.addWidget(QLabel(f"+{pending.next_turn_income:.1f}M"), 1, 1)
        footer_grid.addWidget(QLabel("<b>Projected Balance:</b>"), 1, 2)
        self.projected_balance_label = QLabel(
            f"{pending.projected_next_turn_balance:.1f}M"
        )
        if pending.projected_next_turn_balance >= 0:
            self.projected_balance_label.setProperty("style", "green")
        else:
            self.projected_balance_label.setStyleSheet(
                "color: #F5A623; font-weight: bold;"
            )
        footer_grid.addWidget(self.projected_balance_label, 1, 3)
        root.addWidget(footer)
