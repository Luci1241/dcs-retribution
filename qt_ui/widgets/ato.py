"""Widgets for displaying air tasking orders."""

import logging
from contextlib import nullcontext
from copy import deepcopy
from typing import Optional

from PySide6.QtCore import (
    QItemSelectionModel,
    QModelIndex,
    QSize,
    QSortFilterProxyModel,
    Qt,
)
from PySide6.QtGui import (
    QContextMenuEvent,
    QAction,
    QKeyEvent,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QMenu,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QMessageBox,
    QCheckBox,
)

from game.ato.flight import Flight
from game.ato.package import Package
from game.server import EventStream
from game.sim import GameUpdateEvents
from game.theater import Player
from .QLabeledWidget import QLabeledWidget
from ..delegates import TwoColumnRowDelegate
from ..models import AtoModel, GameModel, NullListModel, PackageModel
from ..windows.GameUpdateSignal import GameUpdateSignal
from ..windows.turn_progress import run_turn_with_progress


class FlightDelegate(TwoColumnRowDelegate):
    def __init__(self, package: Package) -> None:
        super().__init__(rows=3, columns=2, font_size=10)
        self.package = package

    @staticmethod
    def flight(index: QModelIndex) -> Flight:
        return index.data(PackageModel.FlightRole)

    def text_for(self, index: QModelIndex, row: int, column: int) -> str:
        flight = self.flight(index)
        if (row, column) == (0, 0):
            return f"{flight}"
        elif (row, column) == (0, 1):
            clients = self.num_clients(index)
            return f"Player Slots: {clients}" if clients else ""
        elif (row, column) == (1, 0):
            origin = flight.departure.name
            if flight.arrival != flight.departure:
                return f"From {origin} to {flight.arrival.name}"
            return f"From {origin}"
        elif (row, column) == (1, 1):
            missing_pilots = flight.missing_pilots
            return f"Missing pilots: {flight.missing_pilots}" if missing_pilots else ""
        elif (row, column) == (2, 0):
            return flight.state.description.title()
        return ""

    def num_clients(self, index: QModelIndex) -> int:
        flight = self.flight(index)
        return flight.client_count


class QFlightList(QListView):
    """List view for displaying the flights of a package."""

    def __init__(
        self, game_model: GameModel, package_model: Optional[PackageModel]
    ) -> None:
        super().__init__()
        self.game_model = game_model
        self.package_model = package_model
        self.set_package(package_model)
        if package_model is not None:
            self.setItemDelegate(FlightDelegate(package_model.package))
        self.setIconSize(QSize(91, 24))
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.doubleClicked.connect(self.on_double_click)

    def set_package(self, model: Optional[PackageModel]) -> None:
        """Sets the package model to display."""
        self.disconnect_model()
        if model is not None:
            self.package_model = model
            self.setItemDelegate(FlightDelegate(model.package))
            self.setModel(model)
            # noinspection PyUnresolvedReferences
            model.deleted.connect(self.disconnect_model)
            self.selectionModel().setCurrentIndex(
                model.index(0, 0, QModelIndex()),
                QItemSelectionModel.SelectionFlag.Select,
            )

    def disconnect_model(self) -> None:
        """Clears the listview of any model attachments.

        Displays an empty list until set_package is called with a valid model.
        """
        model = self.model()
        if model is not None and isinstance(model, PackageModel):
            try:
                model.deleted.disconnect(self.disconnect_model)
            except (RuntimeError, TypeError):
                pass
        self.setModel(NullListModel())

    @property
    def selected_item(self) -> Optional[Flight]:
        """Returns the selected flight, if any."""
        index = self.currentIndex()
        if not index.isValid():
            return None
        return self.package_model.flight_at_index(index)

    def on_double_click(self, index: QModelIndex) -> None:
        if not index.isValid():
            return
        self.edit_flight(index)

    def edit_flight(self, index: QModelIndex) -> None:
        from qt_ui.dialogs import Dialog

        Dialog.open_edit_flight_dialog(
            self.package_model,
            self.package_model.flight_at_index(index),
            parent=self.window(),
        )

    def clone_flight(self, index: QModelIndex) -> None:
        flight = self.package_model.flight_at_index(index)
        try:
            clone = Flight.clone_flight(flight)
        except ValueError as ve:
            QMessageBox.warning(
                self,
                "Can't clone flight",
                f"Cannot clone flight:\n\n{ve}",
            )
            return
        self.package_model.add_flight(clone)
        self.package_model.update_tot()
        EventStream.put_nowait(GameUpdateEvents().new_flight(clone))

    def cancel_or_abort_flight(self, index: QModelIndex) -> None:
        self.package_model.cancel_or_abort_flight_at_index(index)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        index = self.indexAt(event.pos())
        if not index.isValid():
            return

        menu = QMenu("Menu")

        edit_action = QAction("Edit")
        edit_action.triggered.connect(lambda: self.edit_flight(index))
        menu.addAction(edit_action)

        clone_action = QAction("Clone")
        clone_reason = Flight.clone_block_reason(
            self.package_model.flight_at_index(index)
        )
        clone_action.setEnabled(clone_reason is None)
        if clone_reason is not None:
            clone_action.setToolTip(clone_reason)
        clone_action.triggered.connect(lambda: self.clone_flight(index))
        menu.addAction(clone_action)

        delete_action = QAction(f"Delete")
        delete_action.triggered.connect(lambda: self.cancel_or_abort_flight(index))
        menu.addAction(delete_action)

        menu.exec_(event.globalPos())


class QFlightPanel(QGroupBox):
    """The flight display portion of the ATO panel.

    Displays the flights assigned to the selected package, and includes edit and
    delete buttons for flight management.
    """

    def __init__(
        self, game_model: GameModel, package_model: Optional[PackageModel] = None
    ) -> None:
        super().__init__("Flights")
        self.game_model = game_model
        self.package_model = package_model

        self.vbox = QVBoxLayout()
        self.setLayout(self.vbox)

        self.tip = QLabel(
            "To add flights to a package, edit the package by double clicking "
            "it or pressing the edit button."
        )
        self.vbox.addWidget(self.tip)

        self.flight_list = QFlightList(game_model, package_model)
        self.vbox.addWidget(self.flight_list)

        self.button_row = QHBoxLayout()
        self.vbox.addLayout(self.button_row)

        self.edit_button = QPushButton("Edit")
        self.edit_button.clicked.connect(self.on_edit)
        self.button_row.addWidget(self.edit_button)

        self.clone_button = QPushButton("Clone")
        self.clone_button.setProperty("style", "btn-success")
        self.clone_button.clicked.connect(self.on_clone)
        self.button_row.addWidget(self.clone_button)

        self.delete_button = QPushButton("Cancel")
        self.delete_button.setProperty("style", "btn-danger")
        self.delete_button.clicked.connect(self.on_cancel_flight)
        self.button_row.addWidget(self.delete_button)

        self.selection_changed.connect(self.on_selection_changed)
        self.on_selection_changed()

    def set_package(self, model: Optional[PackageModel]) -> None:
        """Sets the package model to display."""
        self.package_model = model
        self.flight_list.set_package(model)
        self.selection_changed.connect(self.on_selection_changed)
        self.on_selection_changed()

    @property
    def selection_changed(self):
        """Returns the signal emitted when the flight selection changes."""
        return self.flight_list.selectionModel().selectionChanged

    def on_selection_changed(self) -> None:
        """Updates the status of the edit and delete buttons."""
        index = self.flight_list.currentIndex()
        enabled = index.isValid()
        self.edit_button.setEnabled(enabled)
        self.clone_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)
        self.change_map_flight_selection(index)
        delete_text = "Cancel"
        if (flight := self.flight_list.selected_item) is not None:
            if not flight.state.cancelable:
                delete_text = "Abort"
        self.delete_button.setText(delete_text)

    def change_map_flight_selection(self, index: QModelIndex) -> None:
        events = GameUpdateEvents()
        if not index.isValid():
            events.deselect_flight()
        else:
            events.select_flight(self.package_model.flight_at_index(index))
        EventStream.put_nowait(events)

    def on_edit(self) -> None:
        """Opens the flight edit dialog."""
        index = self.flight_list.currentIndex()
        if not index.isValid():
            logging.error(f"Cannot edit flight when no flight is selected.")
            return
        self.flight_list.edit_flight(index)

    def on_clone(self) -> None:
        index = self.flight_list.currentIndex()
        if not index.isValid():
            logging.error(f"Cannot clone flight when no flight is selected.")
            return
        self.flight_list.clone_flight(index)

    def on_cancel_flight(self) -> None:
        """Removes the selected flight from the package."""
        index = self.flight_list.currentIndex()
        if not index.isValid():
            logging.error(f"Cannot delete flight when no flight is selected.")
            return
        self.flight_list.cancel_or_abort_flight(index)


class PackageDelegate(TwoColumnRowDelegate):
    def __init__(self, game_model: GameModel) -> None:
        super().__init__(rows=2, columns=2)
        self.game_model = game_model

    @staticmethod
    def package(index: QModelIndex) -> Package:
        return index.data(AtoModel.PackageRole)

    def text_for(self, index: QModelIndex, row: int, column: int) -> str:
        package = self.package(index)
        if (row, column) == (0, 0):
            string = f"{package.package_description} {package.target.name}"
            if package.custom_name:
                string = string + f" ({package.custom_name})"
            return string
        elif (row, column) == (0, 1):
            clients = self.num_clients(index)
            return f"Player Slots: {clients}" if clients else ""
        elif (row, column) == (1, 0):
            return f"TOT at {package.time_over_target:%H:%M:%S}"
        elif (row, column) == (1, 1):
            unassigned_pilots = self.missing_pilots(index)
            return f"Missing pilots: {unassigned_pilots}" if unassigned_pilots else ""
        return ""

    def num_clients(self, index: QModelIndex) -> int:
        package = self.package(index)
        return sum(f.client_count for f in package.flights)

    def missing_pilots(self, index: QModelIndex) -> int:
        package = self.package(index)
        return sum(f.missing_pilots for f in package.flights)


class PackageFilterProxyModel(QSortFilterProxyModel):
    """Filters ATO packages by free-text search and player-slot presence."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._search_text: str = ""
        self._players_only: bool = False
        self.setDynamicSortFilter(True)

    def lessThan(self, source_left: QModelIndex, source_right: QModelIndex) -> bool:
        left_pkg = source_left.data(AtoModel.PackageRole)
        right_pkg = source_right.data(AtoModel.PackageRole)
        if left_pkg is None or right_pkg is None:
            return super().lessThan(source_left, source_right)
        if not (
            hasattr(left_pkg, "time_over_target")
            and hasattr(right_pkg, "time_over_target")
        ):
            return super().lessThan(source_left, source_right)
        left_tot = left_pkg.time_over_target
        right_tot = right_pkg.time_over_target
        if left_tot != right_tot:
            if left_tot is None:
                return False
            if right_tot is None:
                return True
            return left_tot < right_tot
        return source_left.row() < source_right.row()

    def set_search_text(self, text: str) -> None:
        normalized = text.strip().casefold()
        if normalized == self._search_text:
            return
        self._search_text = normalized
        self.invalidateFilter()

    def set_players_only(self, players_only: bool) -> None:
        if players_only == self._players_only:
            return
        self._players_only = players_only
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        source_model = self.sourceModel()
        if not isinstance(source_model, AtoModel):
            return True
        packages = source_model.ato.packages
        if source_row < 0 or source_row >= len(packages):
            return False
        package = packages[source_row]
        if self._players_only and not package.has_players:
            return False
        if not self._search_text:
            return True

        haystacks = [
            package.package_description,
            package.target.name,
            package.custom_name or "",
        ]
        for flight in package.flights:
            haystacks.append(flight.unit_type.display_name)
            haystacks.append(flight.departure.name)
            haystacks.append(flight.flight_type.value)
            for member in flight.roster.members:
                if member.pilot is not None:
                    haystacks.append(member.pilot.name)

        return any(self._search_text in text.casefold() for text in haystacks if text)


class QPackageList(QListView):
    """List view for displaying the packages of an ATO."""

    def __init__(self, game_model: GameModel, model: AtoModel) -> None:
        super().__init__()
        self.ato_model = model
        self.proxy_model = PackageFilterProxyModel(self)
        self.proxy_model.setSourceModel(model)
        self.proxy_model.sort(0, Qt.SortOrder.AscendingOrder)
        self.setModel(self.proxy_model)
        self.setItemDelegate(PackageDelegate(game_model))
        self.setIconSize(QSize(0, 0))
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.ato_model.rowsInserted.connect(self.on_new_packages)
        self.doubleClicked.connect(self.on_double_click)

    def source_index(self, index: QModelIndex) -> QModelIndex:
        if not index.isValid():
            return QModelIndex()
        return self.proxy_model.mapToSource(index)

    def set_ato_model(self, model: AtoModel) -> None:
        try:
            self.ato_model.rowsInserted.disconnect(self.on_new_packages)
        except RuntimeError:
            pass
        self.ato_model = model
        self.proxy_model.setSourceModel(model)
        self.proxy_model.sort(0, Qt.SortOrder.AscendingOrder)
        self.ato_model.rowsInserted.connect(self.on_new_packages)

    @property
    def selected_item(self) -> Optional[Package]:
        """Returns the selected package, if any."""
        src_index = self.source_index(self.currentIndex())
        if not src_index.isValid():
            return None
        return self.ato_model.package_at_index(src_index)

    def edit_package(self, index: QModelIndex) -> None:
        src_index = self.source_index(index)
        if not src_index.isValid():
            return
        from qt_ui.dialogs import Dialog

        Dialog.open_edit_package_dialog(self.ato_model.get_package_model(src_index))

    def clone_package(self, index: QModelIndex) -> None:
        src_index = self.source_index(index)
        if not src_index.isValid():
            return
        package_model = self.ato_model.get_package_model(src_index)
        package = package_model.package
        cloneable, skipped = Package.analyze_clone(package)
        if not skipped:
            try:
                clone = Package.clone_package(package)
            except ValueError as ve:
                QMessageBox.warning(
                    self,
                    "Can't clone package",
                    f"Cannot clone package:\n\n{ve}",
                )
                return
        elif not cloneable:
            QMessageBox.warning(
                self,
                "Can't clone package",
                "Insufficient aircraft/pilots to clone package:\n\n"
                + "\n".join(skipped),
            )
            return
        elif Package._is_escort_only(cloneable):
            QMessageBox.warning(
                self,
                "Can't clone package",
                "Partial clone would leave only escort flights.\n\n"
                + "\n".join(skipped),
            )
            return
        else:
            reply = QMessageBox.question(
                self,
                "Partial package clone",
                f"Only {len(cloneable)} of {len(package.flights)} flight(s) can be "
                "cloned due to available aircraft/pilots:\n\n"
                + "\n".join(skipped)
                + "\n\nClone the available flight(s) anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            try:
                clone, _ = Package.clone_package_partial(package)
            except ValueError as ve:
                QMessageBox.warning(
                    self,
                    "Can't clone package",
                    f"Cannot clone package:\n\n{ve}",
                )
                return

        self.ato_model.add_package(clone)
        events = GameUpdateEvents()
        for f in clone.flights:
            events.new_flight(f)
        EventStream.put_nowait(events)

    def delete_package(self, index: QModelIndex) -> None:
        src_index = self.source_index(index)
        if not src_index.isValid():
            return
        self.ato_model.cancel_or_abort_package_at_index(src_index)

    def on_new_packages(self, _parent: QModelIndex, first: int, _last: int) -> None:
        # Select newly created packages (connected to source ato_model so
        # clearing filters never jumps selection to restored rows).
        src_index = self.ato_model.index(first, 0)
        proxy_index = self.proxy_model.mapFromSource(src_index)
        if proxy_index.isValid():
            self.selectionModel().setCurrentIndex(
                proxy_index, QItemSelectionModel.SelectionFlag.Select
            )

    def on_double_click(self, index: QModelIndex) -> None:
        if not index.isValid():
            return
        self.edit_package(index)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        index = self.indexAt(event.pos())
        if not index.isValid():
            return

        menu = QMenu("Menu")

        edit_action = QAction("Edit")
        edit_action.triggered.connect(lambda: self.edit_package(index))
        menu.addAction(edit_action)

        clone_action = QAction("Clone")
        clone_action.triggered.connect(lambda: self.clone_package(index))
        menu.addAction(clone_action)

        delete_action = QAction(f"Delete")
        delete_action.triggered.connect(lambda: self.delete_package(index))
        menu.addAction(delete_action)

        menu.exec_(event.globalPos())

    def keyPressEvent(self, event: QKeyEvent) -> None:
        # Delete/Supr cancels (deletes) the selected package, so several can be
        # cleared in a row without reaching for the context menu each time.
        if event.key() == Qt.Key.Key_Delete:
            index = self.currentIndex()
            if index.isValid():
                row = index.row()
                self.delete_package(index)
                # Keep a package selected so repeated Delete clears consecutive
                # packages: the same row now holds the next one (clamped to the
                # new last row). If the package wasn't removed (its flights were
                # only aborted, not cancelled), this re-selects it harmlessly.
                remaining = self.model().rowCount()
                if remaining:
                    self.setCurrentIndex(self.model().index(min(row, remaining - 1), 0))
                event.accept()
                return
        super().keyPressEvent(event)


class QPackagePanel(QGroupBox):
    """The package display portion of the ATO panel.

    Displays the package assigned to the player's ATO, and includes edit and
    delete buttons for package management.
    """

    def __init__(self, game_model: GameModel, ato_model: AtoModel) -> None:
        super().__init__("Packages")
        self.game_model = game_model
        self.ato_model = ato_model
        self._rebuilding = False
        self._connected_game_signal: Optional[GameUpdateSignal] = None

        self.vbox = QVBoxLayout()
        self.setLayout(self.vbox)

        self.tip = QLabel(
            "To create a new package, right click the mission target on the "
            "map. To target airbase objectives, use\n"
            "the attack button in the airbase view."
        )
        self.vbox.addWidget(self.tip)

        self.filter_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter packages...")
        self.search_input.setClearButtonEnabled(True)
        self.players_only_checkbox = QCheckBox("Players only")
        self.filter_row.addWidget(self.search_input, 1)
        self.filter_row.addWidget(self.players_only_checkbox)
        self.vbox.addLayout(self.filter_row)

        self.package_list = QPackageList(game_model, self.ato_model)
        self.vbox.addWidget(self.package_list)

        self.search_input.textChanged.connect(
            self.package_list.proxy_model.set_search_text
        )
        self.players_only_checkbox.toggled.connect(
            self.package_list.proxy_model.set_players_only
        )

        self.button_row = QHBoxLayout()
        self.vbox.addLayout(self.button_row)

        self.edit_button = QPushButton("Edit")
        self.edit_button.clicked.connect(self.on_edit)
        self.button_row.addWidget(self.edit_button)

        self.clone_button = QPushButton("Clone")
        self.clone_button.setProperty("style", "btn-success")
        self.clone_button.clicked.connect(self.on_clone)
        self.button_row.addWidget(self.clone_button)

        self.delete_button = QPushButton("Cancel/abort")
        self.delete_button.setProperty("style", "btn-danger")
        self.delete_button.clicked.connect(self.on_delete)
        self.button_row.addWidget(self.delete_button)

        self.bulk_clear_row = QHBoxLayout()
        self.vbox.addLayout(self.bulk_clear_row)

        self.clear_ai_button = QPushButton("Clear AI")
        self.clear_ai_button.setToolTip(
            "Cancel/abort all packages with no player slots."
        )
        self.clear_ai_button.clicked.connect(self.clear_ai_packages)
        self.bulk_clear_row.addWidget(self.clear_ai_button)

        self.clear_all_button = QPushButton("Clear All")
        self.clear_all_button.setProperty("style", "btn-danger")
        self.clear_all_button.setToolTip(
            "Cancel/abort all packages in the current ATO."
        )
        self.clear_all_button.clicked.connect(self.clear_all_packages)
        self.bulk_clear_row.addWidget(self.clear_all_button)

        self.rebuild_packages_button = QPushButton()
        self.rebuild_packages_button.clicked.connect(self.on_rebuild_packages)
        self.vbox.addWidget(self.rebuild_packages_button)

        self._connect_game_signals()
        self.destroyed.connect(self._disconnect_game_signals)

        self._connect_ato_model_signals(self.ato_model)
        self.current_changed.connect(self.on_current_changed)
        self.on_current_changed()
        self.update_rebuild_button()

    @property
    def current_player(self) -> Player:
        return (
            Player.RED
            if self.ato_model is self.game_model.red_ato_model
            else Player.BLUE
        )

    def _connect_game_signals(self) -> None:
        signal = GameUpdateSignal.get_instance()
        if signal is not None:
            self._connected_game_signal = signal
            signal.packages_rebuild_dirty_changed.connect(self.update_rebuild_button)
            signal.gameupdated.connect(self.update_rebuild_button)
        sq_tm = getattr(self.game_model, "squadron_transfer_model", None)
        if sq_tm is not None:
            sq_tm.transfers_changed.connect(self.update_clear_buttons)
        for model in (
            getattr(self.game_model, "ato_model", None),
            getattr(self.game_model, "red_ato_model", None),
        ):
            if model is not None and hasattr(model, "relocation_cancel_failed"):
                model.relocation_cancel_failed.connect(self.on_relocation_cancel_failed)

    def _disconnect_game_signals(self, *_args) -> None:
        signal = self._connected_game_signal
        self._connected_game_signal = None
        if signal is not None:
            for sig in (signal.packages_rebuild_dirty_changed, signal.gameupdated):
                try:
                    sig.disconnect(self.update_rebuild_button)
                except (RuntimeError, TypeError):
                    pass
        sq_tm = getattr(self.game_model, "squadron_transfer_model", None)
        if sq_tm is not None:
            try:
                sq_tm.transfers_changed.disconnect(self.update_clear_buttons)
            except (RuntimeError, TypeError):
                pass
        for model in (
            getattr(self.game_model, "ato_model", None),
            getattr(self.game_model, "red_ato_model", None),
        ):
            if model is not None and hasattr(model, "relocation_cancel_failed"):
                try:
                    model.relocation_cancel_failed.disconnect(
                        self.on_relocation_cancel_failed
                    )
                except (RuntimeError, TypeError):
                    pass

    def update_rebuild_button(self, *_args) -> None:
        player = self.current_player
        side = "Blue" if player.is_blue else "Red"
        has_game = self.game_model.game is not None
        is_dirty_fn = getattr(self.game_model, "is_packages_rebuild_dirty", None)
        dirty = has_game and callable(is_dirty_fn) and bool(is_dirty_fn(player))
        btn = self.rebuild_packages_button
        btn.setEnabled(has_game and not self._rebuilding)
        if dirty:
            btn.setText(f"Rebuild {side} Packages (Pending)")
            btn.setProperty("style", "btn-warning")
            btn.setToolTip(
                f"Threat, ground/SAM, or Air Wing changes are pending. Click to "
                f"refresh threat zones, IADS links, and navmeshes and rebuild AI "
                f"packages for {side} only (preserves player-slotted packages, "
                f"custom flight plans, pending ferry/cargo flights, and the "
                f"opposing ATO)."
            )
        else:
            btn.setText(f"Rebuild {side} Packages")
            btn.setProperty("style", "")
            btn.setToolTip(
                f"Refresh threat zones, IADS links, and navmeshes and rebuild AI "
                f"packages for {side} only (preserves player-slotted packages, "
                f"custom flight plans, pending ferry/cargo flights, and the "
                f"opposing ATO)."
            )
        style = btn.style()
        if style is not None:
            style.unpolish(btn)
            style.polish(btn)

    def on_rebuild_packages(self) -> None:
        if self._rebuilding or self.game_model.game is None:
            return
        game = self.game_model.game
        player = self.current_player
        side = "Blue" if player.is_blue else "Red"
        was_dirty = bool(
            callable(getattr(self.game_model, "is_packages_rebuild_dirty", None))
            and self.game_model.is_packages_rebuild_dirty(player)
        )
        sim_controller = self.game_model.sim_controller
        sim_now = (
            sim_controller.current_time_in_sim_if_game_loaded
            if sim_controller is not None
            else None
        )
        game_loop = getattr(sim_controller, "game_loop", None)
        sim_started = bool(
            getattr(game_loop, "started", False)
            or (
                sim_controller is not None and getattr(sim_controller, "started", False)
            )
        )
        events = GameUpdateEvents()
        self._rebuilding = True
        self.update_rebuild_button()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        result = None
        published = False
        try:
            pause_ctx = (
                sim_controller.paused_sim()
                if (sim_controller is not None and sim_controller.game_loop is not None)
                else nullcontext()
            )
            with pause_ctx:
                result = run_turn_with_progress(
                    self.window(),
                    f"Rebuilding {side} Packages",
                    "Refreshing threat zones, IADS network, and navmeshes...",
                    lambda cb: game.rebuild_packages(
                        events,
                        player=player,
                        now=sim_now,
                        progress_callback=cb,
                        sim_started=sim_started,
                    ),
                )
                game_loop = getattr(sim_controller, "game_loop", None)
                sim = getattr(game_loop, "sim", None)
                if sim is not None and hasattr(game, "ato_has_clients"):
                    sim._has_clients = game.ato_has_clients()
                if events.deleted_flights:
                    events.deselect_flight()
                if not events.empty:
                    EventStream.put_nowait(events)
                published = True
            self.game_model.set_packages_rebuild_dirty(
                False, player=player, force_notify=was_dirty
            )
        finally:
            if not published:
                if events.deleted_flights:
                    events.deselect_flight()
                if not events.empty:
                    EventStream.put_nowait(events)
            self.game_model.ato_model_for(player).replace_from_game(
                player=player.is_blue
            )
            if hasattr(self.game_model, "init_comms_registry"):
                self.game_model.init_comms_registry()
            signal = GameUpdateSignal.get_instance()
            if signal is not None and hasattr(signal, "atoChanged"):
                signal.atoChanged()
            QApplication.restoreOverrideCursor()
            self._rebuilding = False
            self.on_current_changed()
            self.update_rebuild_button()

        if result is not None and result.failed_preserved_packages:
            max_shown = 10
            lines = [
                f"- {pkg.package_description} {pkg.target.name}: {reason}"
                for pkg, reason in result.failed_preserved_packages[:max_shown]
            ]
            extra = len(result.failed_preserved_packages) - max_shown
            if extra > 0:
                lines.append(f"... and {extra} more")
            QMessageBox.warning(
                self,
                f"Some Preserved {side} Packages Kept Previous Routes",
                "The following preserved packages could not be rerouted and kept "
                "their previous flight plans:\n\n" + "\n".join(lines),
            )

    def _connect_ato_model_signals(self, model: AtoModel) -> None:
        model.layoutChanged.connect(self.on_current_changed)
        model.rowsInserted.connect(self.update_clear_buttons)
        model.rowsRemoved.connect(self.update_clear_buttons)
        model.modelReset.connect(self.update_clear_buttons)
        model.client_slots_changed.connect(self.on_client_slots_changed)

    def _disconnect_ato_model_signals(self, model: AtoModel) -> None:
        for signal, slot in (
            (model.layoutChanged, self.on_current_changed),
            (model.rowsInserted, self.update_clear_buttons),
            (model.rowsRemoved, self.update_clear_buttons),
            (model.modelReset, self.update_clear_buttons),
            (model.client_slots_changed, self.on_client_slots_changed),
        ):
            try:
                signal.disconnect(slot)
            except RuntimeError:
                pass

    def on_relocation_cancel_failed(self, reason: str) -> None:
        QMessageBox.warning(self, "Transfer not cancelled", reason)

    def on_client_slots_changed(self, *_args) -> None:
        self.package_list.proxy_model.invalidateFilter()
        self.update_clear_buttons()
        self.on_current_changed()

    def set_ato_model(self, model: AtoModel) -> None:
        if model is self.ato_model:
            return
        self._disconnect_ato_model_signals(self.ato_model)
        self.ato_model = model
        self.package_list.set_ato_model(model)
        self._connect_ato_model_signals(model)
        self.on_current_changed()
        self.update_rebuild_button()

    def _pending_relocating_squadrons(self) -> list:
        game = self.game_model.game
        if game is None or not hasattr(game, "coalition_for"):
            return []
        coalition = game.coalition_for(self.current_player)
        return [
            sq
            for sq in coalition.air_wing.iter_squadrons()
            if sq.destination is not None and not sq.has_non_cancelable_flights()
        ]

    def update_clear_buttons(self, *_args) -> None:
        packages = self.ato_model.ato.packages
        has_any = len(packages) > 0
        has_ai_only = any(not p.has_players for p in packages)
        has_pending_relocations = bool(self._pending_relocating_squadrons())
        self.clear_ai_button.setEnabled(has_ai_only)
        self.clear_all_button.setEnabled(has_any or has_pending_relocations)

    @property
    def current_changed(self):
        """Returns the signal emitted when the flight selection changes."""
        return self.package_list.selectionModel().currentChanged

    def on_current_changed(self) -> None:
        """Updates the status of the edit and delete buttons."""
        index = self.package_list.currentIndex()
        enabled = index.isValid()
        self.edit_button.setEnabled(enabled)
        self.clone_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)
        self.update_clear_buttons()
        self.change_map_package_selection(index)

    def change_map_package_selection(self, index: QModelIndex) -> None:
        src_index = self.package_list.source_index(index)
        if not src_index.isValid():
            EventStream.put_nowait(GameUpdateEvents().deselect_flight())
            return

        package = self.ato_model.get_package_model(src_index)
        if package.rowCount() == 0:
            EventStream.put_nowait(GameUpdateEvents().deselect_flight())
        else:
            EventStream.put_nowait(
                GameUpdateEvents().select_flight(
                    package.flight_at_index(package.index(0))
                )
            )

    def clear_ai_packages(self) -> None:
        targets = [p for p in list(self.ato_model.ato.packages) if not p.has_players]
        if not targets:
            return
        from game.ato.flighttype import FlightType

        target_set = set(targets)
        sim_controller = getattr(self.game_model, "sim_controller", None)
        pause_ctx = (
            sim_controller.paused_sim()
            if (
                sim_controller is not None
                and getattr(sim_controller, "game_loop", None) is not None
            )
            else nullcontext()
        )
        cancelled_reloc_count = 0
        with pause_ctx:
            saved_dests: list[tuple] = []
            try:
                pure_ferry_pkgs = [
                    p
                    for p in targets
                    if p.flights
                    and all(
                        f.flight_type is FlightType.FERRY and f.state.cancelable
                        for f in p.flights
                    )
                ]
                pure_ferry_sq_set = {
                    f.squadron for p in pure_ferry_pkgs for f in p.flights
                }
                other_pkgs = [p for p in targets if p not in pure_ferry_pkgs]

                def _has_rem(sq) -> bool:
                    return any(
                        other.squadron == sq
                        and other.flight_type is FlightType.FERRY
                        and (other_pkg not in target_set or not other.state.cancelable)
                        for other_pkg in self.ato_model.ato.packages
                        for other in other_pkg.flights
                    )

                # Mirror AtoModel.cancel_or_abort_packages(): mixed first, then pure-FERRY.
                seen_mixed = set()
                for p in other_pkgs:
                    for f in p.flights:
                        sq = f.squadron
                        if (
                            f.state.cancelable
                            and f.flight_type is FlightType.FERRY
                            and sq.destination is not None
                            and sq not in pure_ferry_sq_set
                            and sq not in seen_mixed
                            and not _has_rem(sq)
                        ):
                            seen_mixed.add(sq)
                            if sq.can_cancel_relocation() is None:
                                saved_dests.append((sq, sq.destination))
                                sq.destination = None
                                cancelled_reloc_count += 1

                remaining_pure = list(pure_ferry_pkgs)
                for p in pure_ferry_pkgs:
                    losing = []
                    seen = set()
                    for f in p.flights:
                        sq = f.squadron
                        if sq.destination is None or sq in seen:
                            continue
                        if not _has_rem(sq):
                            seen.add(sq)
                            losing.append(sq)
                    if losing and not AtoModel._joint_cancel_errors(losing):
                        remaining_pure.remove(p)
                        for sq in losing:
                            if sq.destination is None:
                                continue
                            still_in_pure = any(
                                other_f.squadron == sq
                                for rem_p in remaining_pure
                                for other_f in rem_p.flights
                            )
                            if not still_in_pure:
                                saved_dests.append((sq, sq.destination))
                                sq.destination = None
                                cancelled_reloc_count += 1
            finally:
                for sq, dest in saved_dests:
                    sq.destination = dest
        msg = f"Cancel/abort {len(targets)} AI-only package(s) with no player slots?"
        if cancelled_reloc_count > 0:
            msg += (
                f"\n\nThis will also cancel {cancelled_reloc_count} pending "
                f"squadron transfer(s)."
            )
        reply = QMessageBox.question(
            self,
            "Clear AI Packages",
            msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.ato_model.cancel_or_abort_packages(targets)
        self.on_current_changed()

    def clear_all_packages(self) -> None:
        targets = list(self.ato_model.ato.packages)
        pending_relocations = self._pending_relocating_squadrons()
        if not targets and not pending_relocations:
            return
        if targets and pending_relocations:
            msg = (
                f"Cancel/abort ALL {len(targets)} package(s) in this ATO "
                f"(including player flights) and cancel {len(pending_relocations)} "
                f"pending squadron transfer(s)?"
            )
        elif targets:
            msg = (
                f"Cancel/abort ALL {len(targets)} package(s) in this ATO "
                f"(including player flights)?"
            )
        else:
            msg = (
                f"Cancel {len(pending_relocations)} pending squadron transfer(s) "
                f"in this coalition?"
            )
        reply = QMessageBox.question(
            self,
            "Clear All Packages",
            msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.ato_model.cancel_or_abort_packages(
            targets, cancel_pending_relocations=True
        )
        self.on_current_changed()

    def on_edit(self) -> None:
        """Opens the package edit dialog."""
        index = self.package_list.currentIndex()
        if not index.isValid():
            logging.error(f"Cannot edit package when no package is selected.")
            return
        self.package_list.edit_package(index)

    def on_clone(self) -> None:
        index = self.package_list.currentIndex()
        if not index.isValid():
            logging.error(f"Cannot clone package when no package is selected.")
            return
        self.package_list.clone_package(index)

    def on_delete(self) -> None:
        """Removes the package from the ATO."""
        index = self.package_list.currentIndex()
        if not index.isValid():
            logging.error(f"Cannot delete package when no package is selected.")
            return
        self.package_list.delete_package(index)

    def enable_buttons(self, enabled: bool) -> None:
        self.edit_button.setEnabled(enabled)
        self.clone_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)


class QAirTaskingOrderPanel(QSplitter):
    """A split panel for displaying the packages and flights of an ATO.

    Used as the left-bar of the main UI. The top half of the panel displays the
    packages of the player's ATO, and the bottom half displays the flights of
    the selected package.
    """

    def __init__(self, game_model: GameModel) -> None:
        super().__init__(Qt.Orientation.Vertical)
        self.game_model = game_model
        self.ato_model = game_model.ato_model

        # ATO
        self.red_ato_checkbox = QCheckBox()
        self.red_ato_checkbox.toggled.connect(self.on_ato_changed)
        self.red_ato_labeled = QLabeledWidget(
            "Show/Plan OPFOR's ATO: ", self.red_ato_checkbox
        )

        self.ato_group_box = QGroupBox("ATO")
        self.ato_group_box.setLayout(self.red_ato_labeled)
        self.addWidget(self.ato_group_box)

        self.package_panel = QPackagePanel(game_model, self.ato_model)
        self.package_panel.current_changed.connect(self.on_package_change)
        self.addWidget(self.package_panel)

        self.flight_panel = QFlightPanel(game_model)
        self.addWidget(self.flight_panel)

    def select_flight_on_map(self, flight: Flight) -> bool:
        """Selects the package and flight owning the given flight.

        Triggered when the player clicks a flight's route line on the web map.
        Returns True if both the package and flight were found and selected.
        """
        # Make sure the panel is showing the ATO that owns this flight.
        show_opfor = not flight.blue.is_blue
        if self.red_ato_checkbox.isChecked() != show_opfor:
            self.red_ato_checkbox.setChecked(show_opfor)

        packages = list(self.ato_model.ato.packages)
        if flight.package not in packages:
            return False
        package_row = packages.index(flight.package)
        source_index = self.ato_model.index(package_row, 0)
        proxy_model = self.package_panel.package_list.proxy_model
        proxy_index = proxy_model.mapFromSource(source_index)
        if not proxy_index.isValid():
            self.package_panel.search_input.clear()
            if not flight.package.has_players:
                self.package_panel.players_only_checkbox.setChecked(False)
            proxy_index = proxy_model.mapFromSource(source_index)
        if not proxy_index.isValid():
            return False
        self.package_panel.package_list.selectionModel().setCurrentIndex(
            proxy_index,
            QItemSelectionModel.SelectionFlag.ClearAndSelect,
        )

        # Selecting the package synchronously triggers on_package_change, which
        # sets the flight panel's package model. Now select the flight row.
        if flight not in flight.package.flights:
            return False
        flight_row = flight.package.flights.index(flight)
        self.flight_panel.flight_list.selectionModel().setCurrentIndex(
            self.flight_panel.flight_list.model().index(flight_row, 0),
            QItemSelectionModel.SelectionFlag.ClearAndSelect,
        )
        return True

    def on_package_change(self) -> None:
        """Sets the newly selected flight for display in the bottom panel."""
        src_index = self.package_panel.package_list.source_index(
            self.package_panel.package_list.currentIndex()
        )
        if src_index.isValid():
            self.package_panel.enable_buttons(True)
            self.flight_panel.set_package(self.ato_model.get_package_model(src_index))
        else:
            self.package_panel.enable_buttons(False)
            self.flight_panel.set_package(None)

    def on_ato_changed(self) -> None:
        opfor = self.red_ato_checkbox.isChecked()
        ato_model = (
            self.game_model.red_ato_model if opfor else self.game_model.ato_model
        )
        self.ato_model = ato_model
        self.package_panel.set_ato_model(ato_model)
        self.package_panel.enable_buttons(False)
        self.flight_panel.flight_list.set_package(None)
        events = GameUpdateEvents().deselect_flight()
        EventStream.put_nowait(events)
        self.game_model.is_ownfor = not opfor
