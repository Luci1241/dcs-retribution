from __future__ import annotations

import logging
import weakref
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Iterator, Optional
from uuid import UUID

from PySide6.QtCore import (
    QAbstractItemModel,
    QEvent,
    QModelIndex,
    QPersistentModelIndex,
    QRect,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QFont,
    QFontMetrics,
    QHelpEvent,
    QIcon,
    QMouseEvent,
    QPainter,
    QPen,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QToolTip,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from game import Game
from game.armedforces.armedforces import ArmedForces
from game.ato.flight import Flight
from game.factions import Faction
from game.purchaseadapter import AircraftPurchaseAdapter, TransactionError
from game.server import EventStream
from game.sim import GameUpdateEvents
from game.squadrons import Squadron
from game.theater import (
    AircraftAllocations,
    ConflictTheater,
    ControlPoint,
    OffMapSpawn,
    ParkingType,
    Player,
)
from qt_ui.delegates import painter_context
from qt_ui.models import AirWingModel, AtoModel, GameModel, SquadronModel
from qt_ui.simcontroller import SimController
from qt_ui.uiconstants import AIRCRAFT_ICONS
from qt_ui.windows.AirWingConfigurationDialog import AirWingConfigurationDialog
from qt_ui.windows.GameUpdateSignal import GameUpdateSignal
from qt_ui.windows.SquadronDialog import SquadronDialog
from qt_ui.windows.newgame.WizardPages.QFactionSelection import QFactionUnits


class AirWingGroupingMode(Enum):
    BY_LOCATION = "By Location"
    BY_AIRFRAME = "By Airframe"
    FLAT = "Flat"


@dataclass
class _SessionTabState:
    mode: AirWingGroupingMode
    expanded_keys: set[str]


_SESSION_GAME_REF: Optional[weakref.ReferenceType[Any]] = None
_SESSION_GAME_FALLBACK_ID: Optional[int] = None
_SESSION_TAB_STATES: dict[Player, _SessionTabState] = {}


def _is_same_session_game(game: Game) -> bool:
    if _SESSION_GAME_REF is not None:
        return _SESSION_GAME_REF() is game
    return _SESSION_GAME_FALLBACK_ID == id(game)


def _get_session_state(game: Optional[Game], player: Player) -> _SessionTabState:
    global _SESSION_GAME_REF, _SESSION_GAME_FALLBACK_ID
    if game is None:
        return _SessionTabState(
            mode=AirWingGroupingMode.BY_LOCATION, expanded_keys=set()
        )
    if not _is_same_session_game(game):
        _SESSION_TAB_STATES.clear()
        try:
            _SESSION_GAME_REF = weakref.ref(game)
            _SESSION_GAME_FALLBACK_ID = None
        except TypeError:
            _SESSION_GAME_REF = None
            _SESSION_GAME_FALLBACK_ID = id(game)
    state = _SESSION_TAB_STATES.get(player)
    if state is None:
        state = _SessionTabState(
            mode=AirWingGroupingMode.BY_LOCATION, expanded_keys=set()
        )
        _SESSION_TAB_STATES[player] = state
    return state


def clear_session_tab_states() -> None:
    global _SESSION_GAME_REF, _SESSION_GAME_FALLBACK_ID
    _SESSION_GAME_REF = None
    _SESSION_GAME_FALLBACK_ID = None
    _SESSION_TAB_STATES.clear()


@dataclass(frozen=True)
class _SquadronPurchaseState:
    visible: bool
    can_buy: bool
    buy_tooltip: str
    can_sell: bool
    sell_tooltip: str
    pending: int
    price: int


@dataclass
class _GroupNode:
    key: str
    title: str
    summary: str
    squadrons: list[Squadron]
    icon_name: Optional[str] = None


def _purchase_amount_from_modifiers() -> int:
    modifiers = QApplication.keyboardModifiers()
    if modifiers & Qt.KeyboardModifier.ShiftModifier:
        return 10
    if modifiers & Qt.KeyboardModifier.ControlModifier:
        return 5
    return 1


class GroupedAirWingModel(QAbstractItemModel):
    """Two-level (or flat) tree model for an Air Wing with cached parking/icons."""

    IsGroupRole = Qt.ItemDataRole.UserRole
    SquadronRole = Qt.ItemDataRole.UserRole + 1
    GroupNodeRole = Qt.ItemDataRole.UserRole + 2
    PurchaseStateRole = Qt.ItemDataRole.UserRole + 3

    def __init__(
        self,
        game_model: GameModel,
        player: Player,
        mode: AirWingGroupingMode = AirWingGroupingMode.BY_LOCATION,
    ) -> None:
        super().__init__()
        self.game_model = game_model
        self.player = player
        self._mode = mode
        self._groups: list[_GroupNode] = []
        self._flat_squadrons: list[Squadron] = []
        self._icon_cache: dict[str, Optional[QIcon]] = {}
        self._parking_cache: dict[
            tuple[ControlPoint, bool, bool, bool], tuple[int, int]
        ] = {}
        self._header_parking_cache: dict[
            ControlPoint, tuple[AircraftAllocations, int]
        ] = {}
        self._purchase_state_cache: dict[UUID, _SquadronPurchaseState] = {}
        self._build_data()

    @property
    def mode(self) -> AirWingGroupingMode:
        return self._mode

    @property
    def game(self) -> Optional[Game]:
        return self.game_model.game

    @property
    def purchase_adapter(self) -> Optional[AircraftPurchaseAdapter]:
        if self.game is None:
            return None
        return AircraftPurchaseAdapter(coalition=self.game.coalition_for(self.player))

    def set_mode(self, mode: AirWingGroupingMode) -> None:
        if mode is self._mode:
            return
        self._mode = mode
        self.rebuild()

    def _invalidate_caches(self) -> None:
        self._parking_cache.clear()
        self._header_parking_cache.clear()
        self._purchase_state_cache.clear()

    def _get_icon(self, dcs_id: str) -> Optional[QIcon]:
        name = dcs_id.replace("/", "_")
        if name not in self._icon_cache:
            if name in AIRCRAFT_ICONS:
                self._icon_cache[name] = QIcon(AIRCRAFT_ICONS[name])
            else:
                self._icon_cache[name] = None
        return self._icon_cache[name]

    def _parking_for(
        self, cp: ControlPoint, parking_type: ParkingType
    ) -> tuple[int, int]:
        key = (
            cp,
            parking_type.include_fixed_wing,
            parking_type.include_fixed_wing_stol,
            parking_type.include_rotary_wing,
        )
        cached = self._parking_cache.get(key)
        if cached is None:
            total = cp.total_aircraft_parking(parking_type)
            unclaimed = cp.unclaimed_parking(parking_type)
            cached = (unclaimed, total)
            self._parking_cache[key] = cached
        return cached

    def _header_parking_for(self, cp: ControlPoint) -> tuple[AircraftAllocations, int]:
        cached = self._header_parking_cache.get(cp)
        if cached is None:
            pt = ParkingType(fixed_wing=True, fixed_wing_stol=True, rotary_wing=True)
            cached = (cp.allocated_aircraft(pt), cp.total_aircraft_parking(pt))
            self._header_parking_cache[cp] = cached
        return cached

    def _format_location_summary(
        self, cp: ControlPoint, squadrons: list[Squadron]
    ) -> str:
        count = len(squadrons)
        sq_word = "squadron" if count == 1 else "squadrons"
        alloc, max_parking = self._header_parking_for(cp)
        if isinstance(cp, OffMapSpawn):
            parts = [f"{count} {sq_word}", f"{alloc.total_present} aircraft (Off-map)"]
        else:
            parts = [f"{count} {sq_word}", f"{alloc.total}/{max_parking} parking"]
        if alloc.total_ordered > 0:
            parts.append(f"+{alloc.total_ordered} on order")
        elif alloc.total_ordered < 0:
            parts.append(f"{alloc.total_ordered} selling")
        if alloc.total_transferring > 0:
            parts.append(f"+{alloc.total_transferring} transferring in")
        elif alloc.total_transferring < 0:
            parts.append(f"{alloc.total_transferring} transferring out")
        return " · ".join(parts)

    @staticmethod
    def _format_airframe_summary(squadrons: list[Squadron]) -> str:
        count = len(squadrons)
        sq_word = "squadron" if count == 1 else "squadrons"
        owned = sum(s.owned_aircraft for s in squadrons)
        unassigned = sum(s.untasked_crewed_aircraft for s in squadrons)
        pending = sum(s.pending_deliveries for s in squadrons)
        parts = [
            f"{count} {sq_word}",
            f"{owned} aircraft ({unassigned} crewed unassigned)",
        ]
        if pending > 0:
            parts.append(f"+{pending} on order")
        elif pending < 0:
            parts.append(f"{pending} selling")
        return " · ".join(parts)

    def _build_data(self) -> None:
        self._invalidate_caches()
        self._groups = []
        self._flat_squadrons = []
        if self.game is None:
            return
        air_wing = self.game.air_wing_for(self.player)
        squadrons = list(air_wing.iter_squadrons())
        if self._mode is AirWingGroupingMode.FLAT:
            self._flat_squadrons = squadrons
            return

        if self._mode is AirWingGroupingMode.BY_LOCATION:
            by_loc: dict[ControlPoint, list[Squadron]] = defaultdict(list)
            for s in squadrons:
                by_loc[s.location].append(s)
            for cp in sorted(by_loc.keys(), key=lambda c: c.name):
                group_sq = sorted(
                    by_loc[cp], key=lambda s: (s.aircraft.display_name, s.name)
                )
                self._groups.append(
                    _GroupNode(
                        key=f"loc:{cp.id}",
                        title=cp.name,
                        summary=self._format_location_summary(cp, group_sq),
                        squadrons=group_sq,
                    )
                )
            return

        # BY_AIRFRAME
        by_ac: dict[str, list[Squadron]] = defaultdict(list)
        ac_meta: dict[str, Any] = {}
        for s in squadrons:
            key = s.aircraft.variant_id
            by_ac[key].append(s)
            ac_meta[key] = s.aircraft
        for key in sorted(by_ac.keys(), key=lambda k: ac_meta[k].display_name):
            ac = ac_meta[key]
            group_sq = sorted(by_ac[key], key=lambda s: (s.location.name, s.name))
            self._groups.append(
                _GroupNode(
                    key=f"ac:{ac.variant_id}",
                    title=ac.display_name,
                    summary=self._format_airframe_summary(group_sq),
                    squadrons=group_sq,
                    icon_name=ac.dcs_id,
                )
            )

    def _refresh_group_summaries(self) -> None:
        if self._mode is AirWingGroupingMode.BY_LOCATION:
            for g in self._groups:
                if g.squadrons:
                    g.summary = self._format_location_summary(
                        g.squadrons[0].location, g.squadrons
                    )
        elif self._mode is AirWingGroupingMode.BY_AIRFRAME:
            for g in self._groups:
                g.summary = self._format_airframe_summary(g.squadrons)

    def rebuild(self) -> None:
        self.beginResetModel()
        self._build_data()
        self.endResetModel()

    def notify_data_changed(self) -> None:
        self._invalidate_caches()
        self._refresh_group_summaries()
        if self._mode is AirWingGroupingMode.FLAT:
            count = len(self._flat_squadrons)
            if count > 0:
                self.dataChanged.emit(
                    self.index(0, 0, QModelIndex()),
                    self.index(count - 1, 0, QModelIndex()),
                )
            return

        gcount = len(self._groups)
        if gcount > 0:
            self.dataChanged.emit(
                self.index(0, 0, QModelIndex()),
                self.index(gcount - 1, 0, QModelIndex()),
            )
        for gidx, group in enumerate(self._groups):
            scount = len(group.squadrons)
            if scount > 0:
                parent_idx = self.index(gidx, 0, QModelIndex())
                self.dataChanged.emit(
                    self.index(0, 0, parent_idx),
                    self.index(scount - 1, 0, parent_idx),
                )

    def purchase_state_for(self, squadron: Squadron) -> _SquadronPurchaseState:
        cached = self._purchase_state_cache.get(squadron.id)
        if cached is not None:
            return cached
        adapter = self.purchase_adapter
        if adapter is None:
            state = _SquadronPurchaseState(False, False, "", False, "", 0, 0)
            self._purchase_state_cache[squadron.id] = state
            return state
        visible = adapter.is_authorized(squadron)
        price = adapter.price_of(squadron)
        pending = squadron.pending_deliveries
        if not visible:
            state = _SquadronPurchaseState(
                visible=False,
                can_buy=False,
                buy_tooltip=adapter.cannot_buy_reason(squadron) or "",
                can_sell=False,
                sell_tooltip=adapter.cannot_sell_reason(squadron) or "",
                pending=pending,
                price=price,
            )
            self._purchase_state_cache[squadron.id] = state
            return state

        target_cp = adapter.target_control_point(squadron)
        pt = ParkingType().from_squadron(squadron)
        unclaimed, total = self._parking_for(target_cp, pt)
        buy_reason = adapter.cannot_buy_reason(
            squadron,
            unclaimed_parking_override=unclaimed,
            total_parking_override=total,
        )
        sell_reason = adapter.cannot_sell_reason(squadron)
        state = _SquadronPurchaseState(
            visible=True,
            can_buy=buy_reason is None,
            buy_tooltip=buy_reason or "Buy aircraft. Shift-click: ×10, Ctrl-click: ×5.",
            can_sell=sell_reason is None,
            sell_tooltip=sell_reason
            or "Sell aircraft or cancel order. Shift-click: ×10, Ctrl-click: ×5.",
            pending=pending,
            price=price,
        )
        self._purchase_state_cache[squadron.id] = state
        return state

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.column() > 0:
            return 0
        if not parent.isValid():
            if self._mode is AirWingGroupingMode.FLAT:
                return len(self._flat_squadrons)
            return len(self._groups)
        if parent.internalId() == 0 and self._mode is not AirWingGroupingMode.FLAT:
            row = parent.row()
            if 0 <= row < len(self._groups):
                return len(self._groups[row].squadrons)
        return 0

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 1

    def index(
        self, row: int, column: int, parent: QModelIndex = QModelIndex()
    ) -> QModelIndex:
        if not self.hasIndex(row, column, parent):
            return QModelIndex()
        if not parent.isValid():
            return self.createIndex(row, column, 0)
        return self.createIndex(row, column, parent.row() + 1)

    def parent(self, index: QModelIndex) -> QModelIndex:  # type: ignore[override]
        if not index.isValid():
            return QModelIndex()
        internal_id = index.internalId()
        if internal_id == 0:
            return QModelIndex()
        return self.createIndex(internal_id - 1, 0, 0)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        internal_id = index.internalId()
        if internal_id == 0 and self._mode is not AirWingGroupingMode.FLAT:
            group = self._groups[index.row()]
            if role == self.IsGroupRole:
                return True
            if role == self.GroupNodeRole:
                return group
            if role == Qt.ItemDataRole.DisplayRole:
                return f"{group.title} ({group.summary})"
            if role == Qt.ItemDataRole.DecorationRole and group.icon_name is not None:
                return self._get_icon(group.icon_name)
            return None

        squadron = self.squadron_at_index(index)
        if squadron is None:
            return None
        if role == self.IsGroupRole:
            return False
        if role == self.SquadronRole:
            return squadron
        if role == self.PurchaseStateRole:
            return self.purchase_state_for(squadron)
        if role == Qt.ItemDataRole.DisplayRole:
            return str(squadron)
        if role == Qt.ItemDataRole.DecorationRole:
            return self._get_icon(squadron.aircraft.dcs_id)
        return None

    def flags(self, index: QModelIndex) -> Qt.ItemFlag:
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

    def squadron_at_index(self, index: QModelIndex) -> Optional[Squadron]:
        if not index.isValid():
            return None
        internal_id = index.internalId()
        if internal_id == 0:
            if self._mode is AirWingGroupingMode.FLAT:
                row = index.row()
                if 0 <= row < len(self._flat_squadrons):
                    return self._flat_squadrons[row]
            return None
        group_idx = internal_id - 1
        row = index.row()
        if 0 <= group_idx < len(self._groups):
            squadrons = self._groups[group_idx].squadrons
            if 0 <= row < len(squadrons):
                return squadrons[row]
        return None

    def group_key_at_index(self, index: QModelIndex) -> Optional[str]:
        if (
            not index.isValid()
            or self._mode is AirWingGroupingMode.FLAT
            or index.internalId() != 0
        ):
            return None
        row = index.row()
        if 0 <= row < len(self._groups):
            return self._groups[row].key
        return None

    def index_for_group_key(self, key: str) -> QModelIndex:
        if self._mode is AirWingGroupingMode.FLAT:
            return QModelIndex()
        for row, group in enumerate(self._groups):
            if group.key == key:
                return self.index(row, 0, QModelIndex())
        return QModelIndex()

    def index_for_squadron_id(self, sq_id: UUID) -> QModelIndex:
        if self._mode is AirWingGroupingMode.FLAT:
            for row, sq in enumerate(self._flat_squadrons):
                if sq.id == sq_id:
                    return self.index(row, 0, QModelIndex())
            return QModelIndex()
        for gidx, group in enumerate(self._groups):
            for sidx, sq in enumerate(group.squadrons):
                if sq.id == sq_id:
                    return self.index(sidx, 0, self.index(gidx, 0, QModelIndex()))
        return QModelIndex()

    def all_group_indices(self) -> list[QModelIndex]:
        if self._mode is AirWingGroupingMode.FLAT:
            return []
        return [self.index(row, 0, QModelIndex()) for row in range(len(self._groups))]


class SquadronTreeDelegate(QStyledItemDelegate):
    """Owner-drawn delegate with group headers and inline purchase controls."""

    HMARGIN = 6
    VMARGIN = 4
    GROUP_HEIGHT = 32
    ROW_HEIGHT = 48

    STRIP_WIDTH = 176
    PRICE_WIDTH = 62
    BTN_SIZE = 24
    COUNT_WIDTH = 36
    BTN_GAP = 6
    RIGHT_PAD = 8

    # Theme colors matching resources/stylesheets/style-dcs.css
    GROUP_BG = QColor("#202C3A")
    GROUP_BG_HOVER = QColor("#263545")
    GROUP_BG_SELECTED = QColor("#2C3E4C")
    GROUP_BORDER = QColor("#1D2731")
    TEXT_PRIMARY = QColor("#FFFFFF")
    TEXT_SECONDARY = QColor("#B7C0C6")

    BUY_BG = QColor("#82A466")
    BUY_BG_HOVER = QColor("#5C863F")
    SELL_BG = QColor("#9E3232")
    SELL_BG_HOVER = QColor("#D84545")
    BTN_DISABLED_BG = QColor("#4E5760")
    BTN_DISABLED_TEXT = QColor("#9AA3AB")
    COUNT_POSITIVE = QColor("#82A466")
    COUNT_NEGATIVE = QColor("#D84545")

    def __init__(
        self,
        on_transaction: Callable[[Squadron, bool, int], None],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._on_transaction = on_transaction
        self._hover_index = QPersistentModelIndex()
        self._hover_button: Optional[str] = None

    def set_hover(
        self, index: QModelIndex, button: Optional[str]
    ) -> tuple[QModelIndex, QModelIndex]:
        old_idx = (
            QModelIndex(self._hover_index)
            if self._hover_index.isValid()
            else QModelIndex()
        )
        new_persistent = (
            QPersistentModelIndex(index) if index.isValid() else QPersistentModelIndex()
        )
        if new_persistent == self._hover_index and button == self._hover_button:
            return QModelIndex(), QModelIndex()
        self._hover_index = new_persistent
        self._hover_button = button
        return old_idx, index

    @classmethod
    def purchase_rects(cls, row_rect: QRect) -> tuple[QRect, QRect, QRect, QRect]:
        y_btn = row_rect.top() + (row_rect.height() - cls.BTN_SIZE) // 2
        plus_left = row_rect.right() - cls.RIGHT_PAD - cls.BTN_SIZE
        plus_rect = QRect(plus_left, y_btn, cls.BTN_SIZE, cls.BTN_SIZE)

        count_left = plus_left - cls.BTN_GAP - cls.COUNT_WIDTH
        count_rect = QRect(
            count_left, row_rect.top(), cls.COUNT_WIDTH, row_rect.height()
        )

        minus_left = count_left - cls.BTN_GAP - cls.BTN_SIZE
        minus_rect = QRect(minus_left, y_btn, cls.BTN_SIZE, cls.BTN_SIZE)

        price_left = minus_left - cls.BTN_GAP - cls.PRICE_WIDTH
        price_rect = QRect(
            price_left, row_rect.top(), cls.PRICE_WIDTH, row_rect.height()
        )
        return price_rect, minus_rect, count_rect, plus_rect

    @classmethod
    def purchase_strip_left(cls, row_rect: QRect) -> int:
        return cls.purchase_rects(row_rect)[0].left() - 6

    def trigger_button_click(self, index: QModelIndex, button: str) -> None:
        if bool(index.data(GroupedAirWingModel.IsGroupRole)):
            return
        state: Optional[_SquadronPurchaseState] = index.data(
            GroupedAirWingModel.PurchaseStateRole
        )
        if state is None or not state.visible:
            return
        squadron: Optional[Squadron] = index.data(GroupedAirWingModel.SquadronRole)
        if squadron is None:
            return
        amount = _purchase_amount_from_modifiers()
        if button == "plus" and state.can_buy:
            self._on_transaction(squadron, True, amount)
        elif button == "minus" and state.can_sell:
            self._on_transaction(squadron, False, amount)

    @staticmethod
    def _icon_size(option: QStyleOptionViewItem) -> QSize:
        icon_size: Optional[QSize] = option.decorationSize
        # Under PySide6 6.4.x the option passed to sizeHint() can carry a
        # decorationSize that isn't a QSize; guard cleanly.
        if not isinstance(icon_size, QSize):
            return QSize(0, 0)
        return icon_size

    @staticmethod
    def _icon_mode(option: QStyleOptionViewItem) -> QIcon.Mode:
        if not (option.state & QStyle.StateFlag.State_Enabled):
            return QIcon.Mode.Disabled
        if option.state & QStyle.StateFlag.State_Selected:
            return QIcon.Mode.Selected
        if option.state & QStyle.StateFlag.State_Active:
            return QIcon.Mode.Active
        return QIcon.Mode.Normal

    @staticmethod
    def _squadron_text(squadron: Squadron, row: int, col: int) -> str:
        if (row, col) == (0, 0):
            nickname = f' "{squadron.nickname}"' if squadron.nickname else ""
            return f"{squadron.name}{nickname}"
        if (row, col) == (0, 1):
            return squadron.aircraft.display_name
        if (row, col) == (1, 0):
            if squadron.destination is not None:
                return (
                    f"{squadron.location.name} - transfer ordered to "
                    f"{squadron.destination.name}"
                )
            return squadron.location.name
        if (row, col) == (1, 1):
            pilots = len(squadron.living_pilots)
            aircraft = squadron.owned_aircraft
            unassigned = squadron.untasked_crewed_aircraft
            qra = (
                getattr(squadron, "intercept_reserve", 0)
                if getattr(squadron, "qra_capable", True)
                else 0
            )
            qra_suffix = f", {qra} QRA" if qra > 0 else ""
            return (
                f"{pilots} {'pilot' if pilots == 1 else 'pilots'}, "
                f"{aircraft} aircraft ({unassigned} crewed unassigned{qra_suffix})"
            )
        return ""

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        if bool(index.data(GroupedAirWingModel.IsGroupRole)):
            return QSize(300, self.GROUP_HEIGHT)
        icon_size = self._icon_size(option)
        return QSize(360, max(self.ROW_HEIGHT, icon_size.height() + 2 * self.VMARGIN))

    def paint(
        self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex
    ) -> None:
        if bool(index.data(GroupedAirWingModel.IsGroupRole)):
            self._paint_group(painter, option, index)
            return
        self._paint_squadron(painter, option, index)

    def _paint_group(
        self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex
    ) -> None:
        group: Optional[_GroupNode] = index.data(GroupedAirWingModel.GroupNodeRole)
        if group is None:
            return
        rect = option.rect
        with painter_context(painter):
            if option.state & QStyle.StateFlag.State_Selected:
                bg = self.GROUP_BG_SELECTED
            elif option.state & QStyle.StateFlag.State_MouseOver:
                bg = self.GROUP_BG_HOVER
            else:
                bg = self.GROUP_BG
            painter.fillRect(rect, bg)
            painter.setPen(QPen(self.GROUP_BORDER, 1))
            painter.drawLine(rect.bottomLeft(), rect.bottomRight())

            inner = rect.adjusted(self.HMARGIN, 2, -self.HMARGIN - 4, -2)
            icon: Optional[QIcon] = index.data(Qt.ItemDataRole.DecorationRole)
            if icon is not None:
                icon_w = 56
                icon_rect = QRect(inner.left(), inner.top(), icon_w, inner.height())
                icon.paint(
                    painter,
                    icon_rect,
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    self._icon_mode(option),
                    QIcon.State.Off,
                )
                inner.setLeft(inner.left() + icon_w + self.HMARGIN)

            summary_font = QFont(option.font)
            summary_font.setPointSize(10)
            summary_metrics = QFontMetrics(summary_font)
            summary_width = min(
                summary_metrics.horizontalAdvance(group.summary) + 12,
                max(0, inner.width() * 3 // 5),
            )
            summary_rect = QRect(
                inner.right() - summary_width,
                inner.top(),
                summary_width,
                inner.height(),
            )
            title_rect = QRect(
                inner.left(),
                inner.top(),
                max(0, summary_rect.left() - inner.left() - 8),
                inner.height(),
            )

            title_font = QFont(option.font)
            title_font.setPointSize(11)
            title_font.setBold(True)
            title_metrics = QFontMetrics(title_font)
            painter.setFont(title_font)
            painter.setPen(self.TEXT_PRIMARY)
            painter.drawText(
                title_rect,
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                title_metrics.elidedText(
                    group.title, Qt.TextElideMode.ElideRight, title_rect.width()
                ),
            )

            painter.setFont(summary_font)
            painter.setPen(self.TEXT_SECONDARY)
            painter.drawText(
                summary_rect,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                summary_metrics.elidedText(
                    group.summary, Qt.TextElideMode.ElideRight, summary_rect.width()
                ),
            )

    def _paint_squadron(
        self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex
    ) -> None:
        # Draw default selection backdrop without text.
        super().paint(painter, option, QModelIndex())

        squadron: Optional[Squadron] = index.data(GroupedAirWingModel.SquadronRole)
        if squadron is None:
            return
        state: Optional[_SquadronPurchaseState] = index.data(
            GroupedAirWingModel.PurchaseStateRole
        )
        rect = option.rect.adjusted(
            self.HMARGIN, self.VMARGIN, -self.HMARGIN, -self.VMARGIN
        )

        with painter_context(painter):
            icon: Optional[QIcon] = index.data(Qt.ItemDataRole.DecorationRole)
            icon_size = self._icon_size(option)
            if icon is not None and icon_size.width() > 0:
                icon.paint(
                    painter,
                    rect,
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    self._icon_mode(option),
                    QIcon.State.Off,
                )
            text_left = rect.left() + (
                icon_size.width() + self.HMARGIN if icon_size.width() > 0 else 0
            )
            text_right = (
                option.rect.right() - self.STRIP_WIDTH - self.HMARGIN
                if state is not None and state.visible
                else rect.right()
            )
            text_rect = QRect(
                text_left,
                rect.top(),
                max(0, text_right - text_left),
                rect.height(),
            )

            font = QFont(option.font)
            font.setPointSize(11)
            painter.setFont(font)
            metrics = QFontMetrics(font)
            row_h = text_rect.height() // 2
            for row in range(2):
                y = text_rect.top() + row * row_h
                h = row_h if row == 0 else text_rect.bottom() - y + 1
                left_text = self._squadron_text(squadron, row, 0)
                right_text = self._squadron_text(squadron, row, 1)
                right_w = min(
                    metrics.horizontalAdvance(right_text) + 4,
                    max(0, text_rect.width() // 2),
                )
                left_w = max(0, text_rect.width() - right_w - 10)
                left_box = QRect(text_rect.left(), y, left_w, h)
                right_box = QRect(text_rect.right() - right_w, y, right_w, h)
                painter.setPen(self.TEXT_PRIMARY if row == 0 else self.TEXT_SECONDARY)
                painter.drawText(
                    left_box,
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                    metrics.elidedText(
                        left_text, Qt.TextElideMode.ElideRight, left_box.width()
                    ),
                )
                painter.drawText(
                    right_box,
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    metrics.elidedText(
                        right_text, Qt.TextElideMode.ElideRight, right_box.width()
                    ),
                )

            if state is not None and state.visible:
                self._paint_purchase_strip(painter, option, index, state)

    def _paint_purchase_strip(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex,
        state: _SquadronPurchaseState,
    ) -> None:
        price_rect, minus_rect, count_rect, plus_rect = self.purchase_rects(option.rect)
        is_hover_row = (
            self._hover_index.isValid() and QModelIndex(self._hover_index) == index
        )

        # Subtle vertical divider separating the purchase strip.
        sep_x = price_rect.left() - 6
        painter.setPen(QPen(self.GROUP_BORDER, 1))
        painter.drawLine(sep_x, option.rect.top() + 6, sep_x, option.rect.bottom() - 6)

        price_font = QFont(option.font)
        price_font.setPointSize(10)
        painter.setFont(price_font)
        painter.setPen(self.TEXT_PRIMARY)
        painter.drawText(
            price_rect,
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
            f"$ {state.price} M",
        )

        self._paint_button(
            painter,
            minus_rect,
            "-",
            enabled=state.can_sell,
            hovered=is_hover_row and self._hover_button == "minus",
            bg_normal=self.SELL_BG,
            bg_hover=self.SELL_BG_HOVER,
            font=option.font,
        )

        count_font = QFont(option.font)
        count_font.setPointSize(11)
        count_font.setBold(True)
        painter.setFont(count_font)
        if state.pending > 0:
            painter.setPen(self.COUNT_POSITIVE)
        elif state.pending < 0:
            painter.setPen(self.COUNT_NEGATIVE)
        else:
            painter.setPen(self.TEXT_PRIMARY)
        painter.drawText(
            count_rect,
            Qt.AlignmentFlag.AlignCenter,
            str(state.pending),
        )

        self._paint_button(
            painter,
            plus_rect,
            "+",
            enabled=state.can_buy,
            hovered=is_hover_row and self._hover_button == "plus",
            bg_normal=self.BUY_BG,
            bg_hover=self.BUY_BG_HOVER,
            font=option.font,
        )

    def _paint_button(
        self,
        painter: QPainter,
        rect: QRect,
        label: str,
        *,
        enabled: bool,
        hovered: bool,
        bg_normal: QColor,
        bg_hover: QColor,
        font: QFont,
    ) -> None:
        if not enabled:
            bg = self.BTN_DISABLED_BG
            fg = self.BTN_DISABLED_TEXT
        elif hovered:
            bg = bg_hover
            fg = self.TEXT_PRIMARY
        else:
            bg = bg_normal
            fg = self.TEXT_PRIMARY

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bg)
        painter.drawRoundedRect(rect, 2, 2)

        btn_font = QFont(font)
        btn_font.setPointSize(11)
        btn_font.setBold(True)
        painter.setFont(btn_font)
        painter.setPen(fg)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)

    def editorEvent(
        self,
        event: QEvent,
        model: QAbstractItemModel,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> bool:
        if bool(index.data(GroupedAirWingModel.IsGroupRole)):
            return False
        state: Optional[_SquadronPurchaseState] = index.data(
            GroupedAirWingModel.PurchaseStateRole
        )
        if state is None or not state.visible:
            return False
        if not isinstance(event, QMouseEvent):
            return False
        if event.button() != Qt.MouseButton.LeftButton:
            return False

        pos = event.position().toPoint()
        _, minus_rect, _, plus_rect = self.purchase_rects(option.rect)
        in_minus = minus_rect.contains(pos)
        in_plus = plus_rect.contains(pos)
        if not (in_minus or in_plus):
            return False

        ev_type = event.type()
        if ev_type == QEvent.Type.MouseButtonPress:
            self.trigger_button_click(index, "plus" if in_plus else "minus")
            return True
        if ev_type == QEvent.Type.MouseButtonRelease:
            return True
        return False

    def helpEvent(
        self,
        event: QHelpEvent,
        view: QAbstractItemView,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> bool:
        if event.type() == QEvent.Type.ToolTip and not bool(
            index.data(GroupedAirWingModel.IsGroupRole)
        ):
            state: Optional[_SquadronPurchaseState] = index.data(
                GroupedAirWingModel.PurchaseStateRole
            )
            if state is not None and state.visible:
                pos = event.pos()
                _, minus_rect, _, plus_rect = self.purchase_rects(option.rect)
                if plus_rect.contains(pos):
                    QToolTip.showText(event.globalPos(), state.buy_tooltip, view)
                    return True
                if minus_rect.contains(pos):
                    QToolTip.showText(event.globalPos(), state.sell_tooltip, view)
                    return True
            QToolTip.hideText()
        return super().helpEvent(event, view, option, index)


class SquadronTreeView(QTreeView):
    """Tree view with lightweight per-button hover repaint tracking."""

    def __init__(self, delegate: SquadronTreeDelegate) -> None:
        super().__init__()
        self._squadron_delegate = delegate
        self.setItemDelegate(delegate)
        self.setHeaderHidden(True)
        self.setUniformRowHeights(False)
        self.setIndentation(16)
        self.setIconSize(QSize(91, 24))
        self.setExpandsOnDoubleClick(True)
        self.setMouseTracking(True)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

    def _hit_test_button(self, index: QModelIndex, pos) -> Optional[str]:
        if not index.isValid() or bool(index.data(GroupedAirWingModel.IsGroupRole)):
            return None
        state: Optional[_SquadronPurchaseState] = index.data(
            GroupedAirWingModel.PurchaseStateRole
        )
        if state is None or not state.visible:
            return None
        rect = self.visualRect(index)
        _, minus_rect, _, plus_rect = SquadronTreeDelegate.purchase_rects(rect)
        if plus_rect.contains(pos):
            return "plus"
        if minus_rect.contains(pos):
            return "minus"
        return None

    def _in_purchase_strip(self, index: QModelIndex, pos) -> bool:
        if not index.isValid() or bool(index.data(GroupedAirWingModel.IsGroupRole)):
            return False
        state: Optional[_SquadronPurchaseState] = index.data(
            GroupedAirWingModel.PurchaseStateRole
        )
        if state is None or not state.visible:
            return False
        rect = self.visualRect(index)
        return pos.x() >= SquadronTreeDelegate.purchase_strip_left(rect)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            index = self.indexAt(pos)
            if self._in_purchase_strip(index, pos):
                button = self._hit_test_button(index, pos)
                if button is not None:
                    self._squadron_delegate.trigger_button_click(index, button)
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position().toPoint()
        index = self.indexAt(pos)
        button = self._hit_test_button(index, pos)
        old_idx, new_idx = self._squadron_delegate.set_hover(index, button)
        if old_idx.isValid():
            self.viewport().update(self.visualRect(old_idx))
        if new_idx.isValid():
            self.viewport().update(self.visualRect(new_idx))
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        old_idx, _ = self._squadron_delegate.set_hover(QModelIndex(), None)
        if old_idx.isValid():
            self.viewport().update(self.visualRect(old_idx))
        super().leaveEvent(event)


class SquadronTabWidget(QWidget):
    """Tab contents displaying an air wing with grouping toggle and inline buy/sell."""

    def __init__(
        self,
        game_model: GameModel,
        ato_model: AtoModel,
        air_wing_model: AirWingModel,
        theater: ConflictTheater,
        sim_controller: SimController,
    ) -> None:
        super().__init__()
        self.game_model = game_model
        self.ato_model = ato_model
        self.air_wing_model = air_wing_model
        self.player = air_wing_model.player
        self.theater = theater
        self.sim_controller = sim_controller
        self.dialog: Optional[SquadronDialog] = None
        self._restoring_expansion = False
        self._in_inline_transaction = False

        session_state = _get_session_state(game_model.game, self.player)

        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        self.setLayout(layout)

        toolbar = QHBoxLayout()
        toolbar.addWidget(QLabel("Group by:"))
        self.grouping_combo = QComboBox()
        for mode in AirWingGroupingMode:
            self.grouping_combo.addItem(mode.value, mode)
        idx = self.grouping_combo.findData(session_state.mode)
        self.grouping_combo.setCurrentIndex(idx if idx >= 0 else 0)
        toolbar.addWidget(self.grouping_combo)

        self.expand_all_button = QPushButton("Expand All")
        toolbar.addWidget(self.expand_all_button)
        self.collapse_all_button = QPushButton("Collapse All")
        toolbar.addWidget(self.collapse_all_button)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        self.model = GroupedAirWingModel(game_model, self.player, session_state.mode)
        self.delegate = SquadronTreeDelegate(self.perform_inline_transaction, self)
        self.tree = SquadronTreeView(self.delegate)
        self.tree.setModel(self.model)
        layout.addWidget(self.tree)

        self._update_expand_buttons()
        self._apply_session_expansion(session_state.expanded_keys)

        self.grouping_combo.currentIndexChanged.connect(self._on_grouping_changed)
        self.expand_all_button.clicked.connect(self.expand_all)
        self.collapse_all_button.clicked.connect(self.collapse_all)
        self.tree.expanded.connect(self._on_group_expanded)
        self.tree.collapsed.connect(self._on_group_collapsed)
        self.tree.doubleClicked.connect(self.on_double_click)

    def _update_expand_buttons(self) -> None:
        grouped = self.model.mode is not AirWingGroupingMode.FLAT
        self.expand_all_button.setVisible(grouped)
        self.collapse_all_button.setVisible(grouped)
        self.expand_all_button.setEnabled(grouped)
        self.collapse_all_button.setEnabled(grouped)

    def _current_expanded_keys(self) -> set[str]:
        keys: set[str] = set()
        for idx in self.model.all_group_indices():
            if self.tree.isExpanded(idx):
                key = self.model.group_key_at_index(idx)
                if key is not None:
                    keys.add(key)
        return keys

    def _save_session_state(self) -> None:
        if self.game_model.game is None:
            return
        state = _get_session_state(self.game_model.game, self.player)
        state.mode = self.model.mode
        if self.model.mode is not AirWingGroupingMode.FLAT:
            state.expanded_keys = self._current_expanded_keys()

    def _apply_session_expansion(self, expanded_keys: set[str]) -> None:
        self._restoring_expansion = True
        try:
            if self.model.mode is AirWingGroupingMode.FLAT:
                return
            for idx in self.model.all_group_indices():
                key = self.model.group_key_at_index(idx)
                self.tree.setExpanded(idx, key in expanded_keys)
        finally:
            self._restoring_expansion = False

    def _on_grouping_changed(self, _index: int) -> None:
        mode = self.grouping_combo.currentData()
        if not isinstance(mode, AirWingGroupingMode):
            return
        self.model.set_mode(mode)
        self._update_expand_buttons()
        state = _get_session_state(self.game_model.game, self.player)
        state.mode = mode
        if mode is not AirWingGroupingMode.FLAT:
            self._apply_session_expansion(state.expanded_keys)

    def _on_group_expanded(self, _index: QModelIndex) -> None:
        if not self._restoring_expansion:
            self._save_session_state()

    def _on_group_collapsed(self, _index: QModelIndex) -> None:
        if not self._restoring_expansion:
            self._save_session_state()

    def expand_all(self) -> None:
        self._restoring_expansion = True
        try:
            self.tree.expandAll()
        finally:
            self._restoring_expansion = False
        self._save_session_state()

    def collapse_all(self) -> None:
        self._restoring_expansion = True
        try:
            self.tree.collapseAll()
        finally:
            self._restoring_expansion = False
        self._save_session_state()

    def refresh_preserving_state(self, *, structural: bool = False) -> None:
        if not structural:
            self.model.notify_data_changed()
            return
        expanded_keys = self._current_expanded_keys()
        if (
            self.model.mode is AirWingGroupingMode.FLAT
            and self.game_model.game is not None
        ):
            expanded_keys = set(
                _get_session_state(self.game_model.game, self.player).expanded_keys
            )
        selected_sq = self.model.squadron_at_index(self.tree.currentIndex())
        selected_id = selected_sq.id if selected_sq is not None else None
        scroll_val = self.tree.verticalScrollBar().value()

        self.model.rebuild()
        self._apply_session_expansion(expanded_keys)
        if selected_id is not None:
            new_idx = self.model.index_for_squadron_id(selected_id)
            if new_idx.isValid():
                self.tree.setCurrentIndex(new_idx)
        self.tree.verticalScrollBar().setValue(scroll_val)

    def perform_inline_transaction(
        self, squadron: Squadron, is_buy: bool, max_amount: int
    ) -> None:
        if self.game_model.game is None:
            return
        adapter = AircraftPurchaseAdapter(
            coalition=self.game_model.game.coalition_for(self.player)
        )
        before_untasked = squadron.untasked_aircraft
        before_crewed = squadron.untasked_crewed_aircraft
        try:
            if is_buy:
                adapter.buy_up_to(squadron, max_amount)
            else:
                adapter.sell_up_to(squadron, max_amount)
        except TransactionError as ex:
            logging.exception("Inline aircraft transaction failed")
            QMessageBox.warning(
                self,
                "Purchase failed" if is_buy else "Sale failed",
                str(ex),
                QMessageBox.StandardButton.Ok,
            )
        finally:
            self.model.notify_data_changed()
            if (
                squadron.untasked_aircraft > before_untasked
                or squadron.untasked_crewed_aircraft > before_crewed
            ) and hasattr(self.game_model, "set_packages_rebuild_dirty"):
                self.game_model.set_packages_rebuild_dirty(True, player=self.player)
            if self.game_model.game is not None:
                self._in_inline_transaction = True
                try:
                    GameUpdateSignal.get_instance().updateBudget(self.game_model.game)
                finally:
                    self._in_inline_transaction = False

    def on_double_click(self, index: QModelIndex) -> None:
        if not index.isValid():
            return
        if bool(index.data(GroupedAirWingModel.IsGroupRole)):
            return
        squadron = self.model.squadron_at_index(index)
        if squadron is None:
            return
        orig_location = squadron.location
        dialog = SquadronDialog(
            self.ato_model,
            SquadronModel(squadron),
            self.theater,
            self.sim_controller,
            self,
        )

        def _on_squadron_changed(sq: Squadron) -> None:
            nonlocal orig_location
            location_changed = sq.location != orig_location
            orig_location = sq.location
            self.refresh_preserving_state(
                structural=location_changed
                and self.model.mode is AirWingGroupingMode.BY_LOCATION
            )

        dialog.squadron_changed.connect(_on_squadron_changed)
        self.dialog = dialog
        dialog.show()


@dataclass(frozen=True)
class AircraftInventoryData:
    location: str
    unit_type: str
    task: str
    target: str
    pilot: str
    player: str

    @classmethod
    def headers(cls) -> list[str]:
        return ["Base", "Type", "Flight Type", "Target", "Pilot", "Player"]

    @property
    def columns(self) -> Iterator[str]:
        yield self.location
        yield self.unit_type
        yield self.task
        yield self.target
        yield self.pilot
        yield self.player

    @classmethod
    def from_flight(cls, flight: Flight) -> Iterator[AircraftInventoryData]:
        num_units = flight.count
        flight_type = flight.flight_type.value
        target = flight.package.target.name
        for idx in range(0, num_units):
            pilot = flight.roster.pilot_at(idx)
            if pilot is None:
                pilot_name = "Unassigned"
                player = ""
            else:
                pilot_name = pilot.name
                player = "Player" if pilot.player else "AI"
            yield AircraftInventoryData(
                flight.departure.name,
                flight.unit_type.display_name,
                flight_type,
                target,
                pilot_name,
                player,
            )

    @classmethod
    def each_untasked_from_squadron(
        cls, squadron: Squadron
    ) -> Iterator[AircraftInventoryData]:
        for _ in range(0, squadron.untasked_aircraft):
            yield AircraftInventoryData(
                squadron.location.name,
                squadron.aircraft.display_name,
                "Idle",
                "N/A",
                "N/A",
                "N/A",
            )


class AirInventoryView(QWidget):
    enemy_info_toggled = Signal(bool)

    def __init__(self, game_model: GameModel) -> None:
        super().__init__()
        self.game_model = game_model

        self.only_unallocated = False
        self.enemy_info = False

        layout = QVBoxLayout()
        self.setLayout(layout)

        checkbox_row = QHBoxLayout()
        layout.addLayout(checkbox_row)

        self.only_unallocated_cb = QCheckBox("Unallocated only")
        self.only_unallocated_cb.toggled.connect(self.set_only_unallocated)
        checkbox_row.addWidget(self.only_unallocated_cb)

        self.enemy_info_cb = QCheckBox("Show enemy info")
        self.enemy_info_cb.toggled.connect(self.set_enemy_info)
        checkbox_row.addWidget(self.enemy_info_cb)

        checkbox_row.addStretch()

        self.table = QTableWidget()
        layout.addWidget(self.table)

        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.set_only_unallocated(False)

    def set_only_unallocated(self, value: bool) -> None:
        self.only_unallocated = value
        self.update_table()

    def set_enemy_info(self, value: bool) -> None:
        self.enemy_info = value
        self.update_table()
        self.enemy_info_toggled.emit(value)

    def update_table(self) -> None:
        self.table.setSortingEnabled(False)
        self.table.clear()

        inventory_rows = list(self.get_data())
        self.table.setRowCount(len(inventory_rows))
        headers = AircraftInventoryData.headers()
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)

        for row, data in enumerate(inventory_rows):
            for column, value in enumerate(data.columns):
                self.table.setItem(row, column, QTableWidgetItem(value))

        self.table.resizeColumnsToContents()
        self.table.setSortingEnabled(True)

    def iter_allocated_aircraft(self) -> Iterator[AircraftInventoryData]:
        coalition = self.game_model.game.coalition_for(
            Player.BLUE if not self.enemy_info else Player.RED
        )
        for package in coalition.ato.packages:
            for flight in package.flights:
                yield from AircraftInventoryData.from_flight(flight)

    def iter_unallocated_aircraft(self) -> Iterator[AircraftInventoryData]:
        coalition = self.game_model.game.coalition_for(
            Player.BLUE if not self.enemy_info else Player.RED
        )
        for squadron in coalition.air_wing.iter_squadrons():
            yield from AircraftInventoryData.each_untasked_from_squadron(squadron)

    def get_data(self) -> Iterator[AircraftInventoryData]:
        yield from self.iter_unallocated_aircraft()
        if not self.only_unallocated:
            yield from self.iter_allocated_aircraft()


class AirWingTabs(QTabWidget):
    def __init__(self, game_model: GameModel) -> None:
        super().__init__()

        self.game_model = game_model

        self.ownfor_tab = SquadronTabWidget(
            game_model,
            game_model.ato_model,
            game_model.blue_air_wing_model,
            game_model.game.theater,
            game_model.sim_controller,
        )
        self.addTab(self.ownfor_tab, "Squadrons OWNFOR")

        self.opfor_tab = SquadronTabWidget(
            game_model,
            game_model.red_ato_model,
            game_model.red_air_wing_model,
            game_model.game.theater,
            game_model.sim_controller,
        )
        self.addTab(self.opfor_tab, "Squadrons OPFOR")

        self.inventory_view = AirInventoryView(game_model)
        self.addTab(self.inventory_view, "Inventory")

        self.cheats_tab: Optional[QWidget] = None
        if game_model.game.settings.enable_air_wing_adjustments:
            pb = QPushButton("Open Air Wing Config Dialog")
            pb.clicked.connect(self.open_awcd)
            pb.setMaximumWidth(300)
            layout = QHBoxLayout()
            layout.addWidget(pb)
            w = QWidget(layout=layout)
            self.cheats_tab = w
            self.addTab(w, "Cheats")

        self.faction_ownfor_tab = QFactionUnits(
            game_model.game.coalition_for(Player.BLUE).faction,
            self,
            show_jtac=True,
            show_doctrine=True,
            editable=True,
            in_use=lambda unit: self._in_use_by(unit, Player.BLUE),
        )
        self.faction_ownfor_tab.faction_changed.connect(self.faction_updated_ownfor)
        self.addTab(self.faction_ownfor_tab, "Faction OWNFOR")

        self.faction_opfor_tab = QFactionUnits(
            game_model.game.coalition_for(Player.RED).faction,
            self,
            show_jtac=True,
            show_doctrine=True,
            editable=True,
            in_use=lambda unit: self._in_use_by(unit, Player.RED),
        )
        self.faction_opfor_tab.faction_changed.connect(self.faction_updated_opfor)
        self.addTab(self.faction_opfor_tab, "Faction OPFOR")

    def coalition_for_widget(self, widget: Optional[QWidget]) -> Optional[Player]:
        if widget in (self.ownfor_tab, self.faction_ownfor_tab):
            return Player.BLUE
        if widget in (self.opfor_tab, self.faction_opfor_tab):
            return Player.RED
        if widget is self.inventory_view:
            return Player.RED if self.inventory_view.enemy_info else Player.BLUE
        return None

    def open_awcd(self) -> None:
        AirWingConfigurationDialog(self.game_model.game, True, self).exec_()
        events = GameUpdateEvents().begin_new_turn()
        EventStream.put_nowait(events)
        self.game_model.ato_model.on_sim_update(events)
        self.ownfor_tab.refresh_preserving_state(structural=True)
        self.opfor_tab.refresh_preserving_state(structural=True)

    def _in_use_by(self, unit: Any, player: Player) -> Optional[str]:
        """Why this side cannot give up ``unit`` yet, or None if it can.

        Deliberately counts what is ON THE MAP rather than what the faction lists:
        the point is to keep the campaign consistent, not the paperwork.
        """
        coalition = self.game_model.game.coalition_for(player)
        squadrons = [
            s for s in coalition.air_wing.iter_squadrons() if s.aircraft == unit
        ]
        if squadrons:
            names = ", ".join(sorted(str(s.name) for s in squadrons)[:3])
            more = " and others" if len(squadrons) > 3 else ""
            return f"{len(squadrons)} squadron(s) fly it ({names}{more})"
        deployed = 0
        for cp in self.game_model.game.theater.controlpoints:
            if cp.captured != player:
                continue
            for tgo in cp.ground_objects:
                for theater_unit in getattr(tgo, "units", []):
                    if getattr(theater_unit, "unit_type", None) == unit:
                        deployed += 1
        if deployed:
            return f"{deployed} of them are deployed on the map"
        return None

    def faction_updated_ownfor(self, f: Faction) -> None:
        self.faction_updated(f, player=Player.BLUE)

    def faction_updated_opfor(self, f: Faction) -> None:
        self.faction_updated(f, player=Player.RED)

    def faction_updated(self, f: Faction, player: Player) -> None:
        """Rebuild the coalition's forces from the faction as it now stands."""
        self.game_model.game.coalition_for(player).armed_forces = ArmedForces(f)


class AirWingDialog(QDialog):
    """Dialog window showing the player's air wing."""

    def __init__(self, game_model: GameModel, parent) -> None:
        super().__init__(parent)
        self.game_model = game_model
        self.air_wing_model = game_model.blue_air_wing_model

        self.setMinimumSize(1060, 480)
        self.setWindowTitle("Air Wing")

        layout = QVBoxLayout()
        self.setLayout(layout)

        self.tabs = AirWingTabs(game_model)
        layout.addWidget(self.tabs)

        footer = QHBoxLayout()
        self.hint_label = QLabel(
            "Shift-click: ×10 · Ctrl-click: ×5 · Double-click squadron for details"
        )
        self.hint_label.setProperty("style", "text-sm")
        footer.addWidget(self.hint_label)
        footer.addStretch()

        self.budget_display = QLabel()
        self.budget_display.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.budget_display.setProperty("style", "budget-label")
        footer.addWidget(self.budget_display)
        layout.addLayout(footer)

        self._signals_disconnected = False
        self._last_blue_budget: Optional[float] = (
            game_model.game.blue.budget if game_model.game is not None else None
        )
        self._last_red_budget: Optional[float] = (
            game_model.game.red.budget if game_model.game is not None else None
        )

        self._update_footer(self.game_model.game)

        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tabs.inventory_view.enemy_info_toggled.connect(self._on_enemy_info_toggled)
        signal = GameUpdateSignal.get_instance()
        signal.budgetupdated.connect(self._on_budget_updated)
        signal.gameupdated.connect(self._on_game_updated)
        signal.settings_changed.connect(self._on_settings_changed)
        signal.ato_changed.connect(self._on_ato_changed)
        sq_tm = getattr(self.game_model, "squadron_transfer_model", None)
        if sq_tm is not None:
            sq_tm.transfers_changed.connect(self._on_squadron_transfers_changed)
        self.finished.connect(self._disconnect_signals)

    def _update_footer(self, game: Optional[Game]) -> None:
        current = self.tabs.currentWidget()
        is_squadrons_tab = current in (self.tabs.ownfor_tab, self.tabs.opfor_tab)
        self.hint_label.setVisible(is_squadrons_tab)

        player = self.tabs.coalition_for_widget(current)
        if game is None or player is None:
            self.budget_display.setVisible(False)
            return

        label = "OWNFOR" if player.is_blue else "OPFOR"
        budget = game.coalition_for(player).budget
        self.budget_display.setText(f"{label} Available Budget: <b>${budget:.2f}M</b>")
        self.budget_display.setVisible(True)

    def _on_tab_changed(self, _index: int) -> None:
        self._update_footer(self.game_model.game)

    def _on_enemy_info_toggled(self, _value: bool) -> None:
        self._update_footer(self.game_model.game)

    def _on_budget_updated(self, game: Optional[Game]) -> None:
        self._update_footer(game)
        if game is None:
            return
        blue_budget = game.blue.budget
        red_budget = game.red.budget
        blue_changed = blue_budget != self._last_blue_budget
        red_changed = red_budget != self._last_red_budget
        self._last_blue_budget = blue_budget
        self._last_red_budget = red_budget
        # If neither delta differs (e.g., an external event), refresh both tabs.
        refresh_both = not blue_changed and not red_changed
        if (
            blue_changed or refresh_both
        ) and not self.tabs.ownfor_tab._in_inline_transaction:
            self.tabs.ownfor_tab.refresh_preserving_state(structural=False)
        if (
            red_changed or refresh_both
        ) and not self.tabs.opfor_tab._in_inline_transaction:
            self.tabs.opfor_tab.refresh_preserving_state(structural=False)

    def _on_game_updated(self, game: Optional[Game]) -> None:
        if game is None:
            self._update_footer(None)
            return
        self._last_blue_budget = game.blue.budget
        self._last_red_budget = game.red.budget
        self.tabs.ownfor_tab.refresh_preserving_state(structural=True)
        self.tabs.opfor_tab.refresh_preserving_state(structural=True)
        self._update_footer(game)

    def _on_settings_changed(self) -> None:
        self.tabs.ownfor_tab.refresh_preserving_state(structural=False)
        self.tabs.opfor_tab.refresh_preserving_state(structural=False)

    def _on_ato_changed(self) -> None:
        self.tabs.ownfor_tab.refresh_preserving_state(structural=False)
        self.tabs.opfor_tab.refresh_preserving_state(structural=False)
        self.tabs.inventory_view.update_table()

    def _on_squadron_transfers_changed(self) -> None:
        self.tabs.ownfor_tab.refresh_preserving_state(structural=False)
        self.tabs.opfor_tab.refresh_preserving_state(structural=False)

    def _disconnect_signals(self, _result: int = 0) -> None:
        if self._signals_disconnected:
            return
        self._signals_disconnected = True
        signal = GameUpdateSignal.get_instance()
        for sig, slot in (
            (signal.budgetupdated, self._on_budget_updated),
            (signal.gameupdated, self._on_game_updated),
            (signal.settings_changed, self._on_settings_changed),
            (signal.ato_changed, self._on_ato_changed),
        ):
            try:
                sig.disconnect(slot)
            except (RuntimeError, TypeError):
                pass
        sq_tm = getattr(self.game_model, "squadron_transfer_model", None)
        if sq_tm is not None:
            try:
                sq_tm.transfers_changed.disconnect(self._on_squadron_transfers_changed)
            except (RuntimeError, TypeError):
                pass

    def closeEvent(self, close_event: QCloseEvent) -> None:
        self._disconnect_signals()
        super().closeEvent(close_event)
