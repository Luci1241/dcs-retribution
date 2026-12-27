import logging
import operator
from typing import Optional

from PySide6.QtCore import QPoint, QTimer, Qt, Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QMenu,
    QPushButton,
    QWidget,
    QWidgetAction,
)

from dcs.planes import FA_18C_hornet

from game import Game
from game.ato.flight import Flight
from game.ato.flightmember import FlightMember
from game.ato.loadouts import Loadout
from game.data.weapons import Pylon, Weapon
from pydcs_extensions.ch_aim174b import (
    CH_AIM174B_CHEEK_CLSID,
    CH_AIM174B_DISALLOWED_CHEEK_STATIONS,
    is_ch_aim174b_active,
)
from .QWeaponSettingsDialog import QWeaponSettingsDialog
from .loadout_helpers import (
    WeaponMenuNode,
    build_weapon_menu_tree,
    weapon_display_name,
)

_WEAPON_BUTTON_STYLE = """
QPushButton {
    text-align: left;
    padding: 4px 10px;
    border: 1px solid #3B4656;
    border-radius: 2px;
    background: #1D2731;
    color: #FFFFFF;
}
QPushButton:hover {
    border-color: #3592C4;
}
QPushButton:disabled {
    color: #B7C0C6;
    background: #435466;
    border: 1px solid #3B4656;
}
"""

_SETTINGS_BUTTON_STYLE = """
QPushButton {
    border: 1px solid #3B4656;
    border-radius: 2px;
    background: #1D2731;
    color: #FFFFFF;
}
QPushButton:hover {
    border-color: #3592C4;
}
QPushButton:disabled {
    color: #B7C0C6;
    background: #435466;
    border: 1px solid #3B4656;
}
"""


class QPylonEditor(QWidget):
    pylon_changed = Signal()

    def __init__(
        self, game: Game, flight: Flight, flight_member: FlightMember, pylon: Pylon
    ) -> None:
        super().__init__()
        self.flight = flight
        self.flight_member = flight_member
        self.pylon = pylon
        self.game = game
        self._current_weapon: Optional[Weapon] = None

        if self.game.settings.restrict_weapons_by_date:
            weapons = pylon.available_on(
                self.game.date, flight.squadron.coalition.faction
            )
        else:
            weapons = pylon.allowed
        if (
            is_ch_aim174b_active()
            and flight.unit_type.dcs_unit_type is FA_18C_hornet
            and pylon.number in CH_AIM174B_DISALLOWED_CHEEK_STATIONS
        ):
            weapons = [w for w in weapons if w.clsid != CH_AIM174B_CHEEK_CLSID]
        self.allowed_weapons: list[Weapon] = sorted(weapons, key=self._weapon_label)
        self._clean_weapon: Optional[Weapon] = None

        # Create layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        # DCS-style cascading weapon picker button (left-click or right-click)
        self.weapon_button = QPushButton("None")
        self.weapon_button.setStyleSheet(_WEAPON_BUTTON_STYLE)
        self.weapon_button.setToolTip(
            "Click or right-click to select weapon by category or search"
        )
        self.weapon_button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.weapon_button.clicked.connect(self._open_weapon_menu)
        self.weapon_button.customContextMenuRequested.connect(self._open_weapon_menu)
        layout.addWidget(self.weapon_button, 1)

        # Create settings button (initially hidden)
        self.settings_button = QPushButton()
        self.settings_button.setIcon(QIcon.fromTheme("preferences-system"))
        self.settings_button.setText("⚙")  # Gear emoji as fallback
        self.settings_button.setStyleSheet(_SETTINGS_BUTTON_STYLE)
        self.settings_button.setMaximumWidth(30)
        self.settings_button.setToolTip("Configure weapon settings")
        self.settings_button.clicked.connect(self.open_settings_dialog)
        self.settings_button.setVisible(False)
        layout.addWidget(self.settings_button)

        current = self.flight_member.loadout.pylons.get(self.pylon.number)
        if current is not None and current.clsid == "<CLEAN>":
            self._register_clean_weapon(current)
        self._set_displayed_weapon(current)

    def _weapon_label(self, weapon: Weapon) -> str:
        return weapon_display_name(
            weapon, self.flight.unit_type.dcs_unit_type, self.pylon.number
        )

    def _register_clean_weapon(self, weapon: Weapon) -> None:
        if self._clean_weapon is None:
            self._clean_weapon = weapon
            self.allowed_weapons = sorted(
                [*self.allowed_weapons, weapon], key=self._weapon_label
            )

    def current_weapon(self) -> Optional[Weapon]:
        return self._current_weapon

    def _set_displayed_weapon(self, weapon: Optional[Weapon]) -> None:
        self._current_weapon = weapon
        text = self._weapon_label(weapon) if weapon is not None else "None"
        self.weapon_button.setText(text)
        self.weapon_button.setToolTip(
            f"{text}\n(Click or right-click to change weapon)"
        )
        self.update_settings_button_visibility()

    def select_weapon(self, weapon: Optional[Weapon]) -> None:
        """Equip ``weapon`` (or empty the pylon if ``None``) and clear stale settings."""
        if weapon is not None and weapon.clsid == "<CLEAN>":
            self._register_clean_weapon(weapon)
        self.flight_member.loadout.pylons[self.pylon.number] = weapon
        if self.pylon.number in self.flight_member.loadout.pylon_settings:
            del self.flight_member.loadout.pylon_settings[self.pylon.number]
        self._set_displayed_weapon(weapon)

        if weapon is None:
            logging.debug(f"Pylon {self.pylon.number} emptied")
        else:
            logging.debug(f"Pylon {self.pylon.number} changed to {weapon.name}")
        self.pylon_changed.emit()

    def clear_pylon(self) -> None:
        """Clear any store on this pylon."""
        self.select_weapon(None)

    def _build_weapon_menu(self) -> QMenu:
        menu = QMenu(self)
        menu.setMinimumWidth(max(280, self.weapon_button.width()))

        search_edit = QLineEdit(menu)
        search_edit.setPlaceholderText("Search weapons...")
        search_edit.setClearButtonEnabled(True)
        search_action = QWidgetAction(menu)
        search_action.setDefaultWidget(search_edit)
        menu.addAction(search_action)

        menu.addSeparator()

        none_action = QAction("None (Empty)", menu)
        none_action.setCheckable(True)
        none_action.setChecked(self._current_weapon is None)
        none_action.triggered.connect(lambda _checked=False: self.select_weapon(None))
        menu.addAction(none_action)

        cat_sep = menu.addSeparator()

        tree = getattr(self, "_cached_weapon_tree", None)
        if tree is None:
            tree = build_weapon_menu_tree(
                self.allowed_weapons, display_name_fn=self._weapon_label
            )
            self._cached_weapon_tree = tree
        use_direct_list = len(tree) == 1 and len(self.allowed_weapons) <= 6

        browse_actions: list[QAction] = []
        if use_direct_list:
            for weapon in self.allowed_weapons:
                action = self._make_weapon_action(menu, weapon)
                menu.addAction(action)
                browse_actions.append(action)
        else:
            for node in tree:
                browse_actions.append(self._add_menu_node(menu, node))

        search_actions: list[tuple[str, QAction]] = []
        for weapon in self.allowed_weapons:
            action = self._make_weapon_action(menu, weapon)
            action.setVisible(False)
            menu.addAction(action)
            search_actions.append((self._weapon_label(weapon).casefold(), action))

        no_matches_action = QAction("No matching weapons", menu)
        no_matches_action.setEnabled(False)
        no_matches_action.setVisible(False)
        menu.addAction(no_matches_action)

        def apply_filter(text: str) -> None:
            query = text.strip().casefold()
            searching = bool(query)
            cat_sep.setVisible(not searching)
            none_action.setVisible(not searching)
            for action in browse_actions:
                action.setVisible(not searching)

            matches = 0
            if searching:
                for name_lower, action in search_actions:
                    hit = query in name_lower
                    action.setVisible(hit)
                    if hit:
                        matches += 1
            else:
                for _, action in search_actions:
                    action.setVisible(False)
            no_matches_action.setVisible(searching and matches == 0)

        def select_first_match() -> None:
            if not search_edit.text().strip():
                return
            for _, action in search_actions:
                if action.isVisible():
                    action.trigger()
                    menu.close()
                    return

        search_edit.textChanged.connect(apply_filter)
        search_edit.returnPressed.connect(select_first_match)
        QTimer.singleShot(0, search_edit.setFocus)
        return menu

    def _add_menu_node(self, parent: QMenu, node: WeaponMenuNode) -> QAction:
        if node.weapon is not None:
            action = self._make_weapon_action(parent, node.weapon)
            parent.addAction(action)
            return action
        submenu = parent.addMenu(node.label)
        for child in node.children:
            self._add_menu_node(submenu, child)
        return submenu.menuAction()

    def _make_weapon_action(self, parent: QMenu, weapon: Weapon) -> QAction:
        action = QAction(self._weapon_label(weapon), parent)
        action.setCheckable(True)
        action.setChecked(self._current_weapon == weapon)
        action.triggered.connect(lambda _checked=False, w=weapon: self.select_weapon(w))
        return action

    def _open_weapon_menu(self, _pos: Optional[QPoint] = None) -> None:
        if not self.isEnabled():
            return
        menu = self._build_weapon_menu()
        popup_pos = self.weapon_button.mapToGlobal(
            QPoint(0, self.weapon_button.height())
        )
        menu.exec(popup_pos)
        menu.deleteLater()

    def update_settings_button_visibility(self) -> None:
        """Show/hide settings button based on whether current weapon has settings."""
        weapon = self._current_weapon
        self.settings_button.setVisible(weapon is not None and weapon.has_settings())

    def open_settings_dialog(self) -> None:
        """Open the weapon settings dialog."""
        weapon = self._current_weapon
        if weapon is None:
            return

        current_settings = self.flight_member.loadout.pylon_settings.get(
            self.pylon.number
        )

        dialog = QWeaponSettingsDialog(weapon, current_settings, self)
        if dialog.exec():
            settings_dict = dialog.get_settings_dict()
            self.flight_member.loadout.pylon_settings[self.pylon.number] = settings_dict
            logging.info(
                f"Updated settings for pylon {self.pylon.number}: {settings_dict}"
            )

    def weapon_from_loadout(self, loadout: Loadout) -> Optional[Weapon]:
        weapon = loadout.pylons.get(self.pylon.number)
        if weapon is None:
            return None
        if weapon.clsid == "<CLEAN>":
            self._register_clean_weapon(weapon)
        return weapon

    def matching_weapon(
        self, loadout: Loadout, already_degraded: bool = False
    ) -> Optional[Weapon]:
        if not already_degraded and self.game.settings.restrict_weapons_by_date:
            should_apply_overrides = (
                not self.flight_member.is_player
                or self.game.settings.apply_target_overrides_to_loadouts
            )
            target = self.flight.package.target if should_apply_overrides else None
            loadout = loadout.degrade_for_date(
                self.flight.unit_type,
                self.game.date,
                self.flight.squadron.coalition.faction,
                target,
            )
        return self.weapon_from_loadout(loadout)

    def set_flight_member(
        self,
        flight_member: FlightMember,
        degraded_loadout: Optional[Loadout] = None,
    ) -> None:
        self.flight_member = flight_member
        if degraded_loadout is not None:
            self.set_from(degraded_loadout, already_degraded=True)
        else:
            self.set_from(self.flight_member.loadout)

    def set_from(self, loadout: Loadout, already_degraded: bool = False) -> None:
        weapon = self.matching_weapon(loadout, already_degraded=already_degraded)
        self._set_displayed_weapon(weapon)
