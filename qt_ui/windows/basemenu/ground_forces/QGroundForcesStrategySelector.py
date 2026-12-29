from __future__ import annotations

from typing import Optional, TYPE_CHECKING

from PySide6.QtWidgets import QComboBox

from game.theater import CombatStance, ControlPoint
from qt_ui.blocksignals import block_signals

if TYPE_CHECKING:
    from game import Game


class QGroundForcesStrategySelector(QComboBox):
    def __init__(
        self,
        cp: ControlPoint,
        enemy_cp: ControlPoint,
        game: Optional[Game] = None,
    ) -> None:
        super(QGroundForcesStrategySelector, self).__init__()
        self.cp = cp
        self.enemy_cp = enemy_cp
        self.game = game

        if enemy_cp.id not in self.cp.stances:
            self.cp.stances[enemy_cp.id] = CombatStance.DEFENSIVE

        for i, stance in enumerate(CombatStance):
            self.addItem(stance.name, userData=stance)
            if self.cp.stances[enemy_cp.id] == stance:
                self.setCurrentIndex(i)

        self.currentIndexChanged.connect(self.on_change)
        self.activated.connect(self.on_change)

    def refresh_from_cp(self) -> None:
        target = self.cp.stances.get(self.enemy_cp.id, CombatStance.DEFENSIVE)
        with block_signals(self):
            for i in range(self.count()):
                if self.itemData(i) == target:
                    self.setCurrentIndex(i)
                    break

    def on_change(self, _index: int = 0) -> None:
        stance = self.currentData()
        if not isinstance(stance, CombatStance):
            return
        if self.game is not None:
            if self.cp.stances.get(
                self.enemy_cp.id
            ) == stance and self.game.has_frontline_stance_override(
                self.cp, self.enemy_cp
            ):
                return
            self.game.set_frontline_stance_override(self.cp, self.enemy_cp, stance)
        else:
            self.cp.stances[self.enemy_cp.id] = stance
