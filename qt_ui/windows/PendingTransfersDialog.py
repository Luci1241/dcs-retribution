from PySide6.QtCore import (
    QItemSelection,
    QItemSelectionModel,
    QModelIndex,
    QSize,
    Qt,
)
from PySide6.QtGui import QCloseEvent, QContextMenuEvent, QAction
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QListView,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
)

from game.squadrons.squadron import Squadron
from game.transfers import TransferOrder
from qt_ui.delegates import TwoColumnRowDelegate
from qt_ui.models import GameModel, SquadronTransferModel, TransferModel


class TransferDelegate(TwoColumnRowDelegate):
    def __init__(self, transfer_model: TransferModel) -> None:
        super().__init__(rows=2, columns=1, font_size=12)
        self.transfer_model = transfer_model

    @staticmethod
    def transfer(index: QModelIndex) -> TransferOrder:
        return index.data(TransferModel.TransferRole)

    def text_for(self, index: QModelIndex, row: int, column: int) -> str:
        if row == 0:
            return self.transfer_model.data(index, Qt.ItemDataRole.DisplayRole)
        elif row == 1:
            return self.transfer(index).description
        return ""


class SquadronTransferDelegate(TwoColumnRowDelegate):
    def __init__(self, transfer_model: SquadronTransferModel) -> None:
        super().__init__(rows=2, columns=2, font_size=11)
        self.transfer_model = transfer_model

    @staticmethod
    def squadron(index: QModelIndex) -> Squadron:
        return index.data(SquadronTransferModel.SquadronRole)

    def text_for(self, index: QModelIndex, row: int, column: int) -> str:
        sq = self.squadron(index)
        if sq is None:
            return ""
        if (row, column) == (0, 0):
            prefix = "[OPFOR] " if sq.player.is_red else ""
            return f"{prefix}{sq}"
        if (row, column) == (0, 1):
            extra = (
                f", +{sq.pending_deliveries} on order"
                if sq.pending_deliveries > 0
                else ""
            )
            return f"{sq.aircraft.display_name} ({sq.owned_aircraft} aircraft{extra})"
        if (row, column) == (1, 0):
            dest_name = sq.destination.name if sq.destination is not None else "None"
            return f"Transfer from {sq.location.name} to {dest_name}"
        if (row, column) == (1, 1):
            if sq.has_ferry_flights():
                return "Ferry flight scheduled"
            return "No ferry flight (moves at turn end)"
        return ""


class PendingTransfersList(QListView):
    """List view for displaying the pending unit transfers."""

    def __init__(self, transfer_model: TransferModel) -> None:
        super().__init__()
        self.transfer_model = transfer_model

        self.setItemDelegate(TransferDelegate(self.transfer_model))
        self.setModel(self.transfer_model)
        self.selectionModel().setCurrentIndex(
            self.transfer_model.index(0, 0, QModelIndex()),
            QItemSelectionModel.SelectionFlag.Select,
        )

        # self.setIconSize(QSize(91, 24))
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        index = self.indexAt(event.pos())
        if not index.isValid():
            return
        transfer = self.transfer_model.transfer_at_index(index)
        if not self.transfer_model._is_transfer_authorized(transfer):
            return

        menu = QMenu("Menu")

        delete_action = QAction("Cancel")
        delete_action.triggered.connect(lambda: self.cancel_transfer(index))
        menu.addAction(delete_action)

        menu.exec_(event.globalPos())

    def cancel_transfer(self, index: QModelIndex) -> None:
        """Cancels the given transfer order."""
        self.transfer_model.cancel_transfer_at_index(index)


class PendingSquadronTransfersList(QListView):
    """List view for displaying pending squadron relocations."""

    def __init__(self, transfer_model: SquadronTransferModel) -> None:
        super().__init__()
        self.transfer_model = transfer_model

        self.setItemDelegate(SquadronTransferDelegate(self.transfer_model))
        self.setModel(self.transfer_model)
        self.setIconSize(QSize(91, 24))
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        if self.transfer_model.rowCount() > 0:
            self.selectionModel().setCurrentIndex(
                self.transfer_model.index(0, 0, QModelIndex()),
                QItemSelectionModel.SelectionFlag.Select,
            )

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        index = self.indexAt(event.pos())
        if not index.isValid():
            return
        squadron = self.transfer_model.squadron_at_index(index)
        if not self.transfer_model.is_squadron_authorized(squadron):
            return

        menu = QMenu("Menu")
        delete_action = QAction("Cancel Squadron Transfer")
        delete_action.triggered.connect(
            lambda: self.transfer_model.cancel_transfer(squadron)
        )
        menu.addAction(delete_action)
        menu.exec_(event.globalPos())

    def cancel_transfer(self, index: QModelIndex) -> None:
        self.transfer_model.cancel_transfer_at_index(index)


class PendingTransfersDialog(QDialog):
    """Dialog window showing all scheduled ground and squadron transfers."""

    def __init__(self, game_model: GameModel, parent=None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.transfer_model = game_model.transfer_model
        self.squadron_transfer_model = game_model.squadron_transfer_model
        self._signals_disconnected = False

        self.setMinimumSize(1000, 560)
        self.setWindowTitle("Pending Transfers")
        # TODO: self.setWindowIcon()

        layout = QVBoxLayout()
        self.setLayout(layout)

        splitter = QSplitter(Qt.Orientation.Vertical)
        layout.addWidget(splitter)

        ground_group = QGroupBox("Ground Unit Transfers")
        ground_layout = QVBoxLayout()
        ground_group.setLayout(ground_layout)

        self.transfer_list = PendingTransfersList(self.transfer_model)
        ground_layout.addWidget(self.transfer_list)

        ground_button_layout = QHBoxLayout()
        ground_button_layout.addStretch()
        self.cancel_button = QPushButton("Cancel Transfer")
        self.cancel_button.setProperty("style", "btn-danger")
        self.cancel_button.clicked.connect(self.on_cancel_transfer)
        self.cancel_button.setEnabled(
            self.can_cancel(self.transfer_list.currentIndex())
        )
        ground_button_layout.addWidget(self.cancel_button)
        ground_layout.addLayout(ground_button_layout)
        splitter.addWidget(ground_group)

        squadron_group = QGroupBox("Squadron Transfers")
        squadron_layout = QVBoxLayout()
        squadron_group.setLayout(squadron_layout)

        self.squadron_transfer_list = PendingSquadronTransfersList(
            self.squadron_transfer_model
        )
        squadron_layout.addWidget(self.squadron_transfer_list)

        squadron_button_layout = QHBoxLayout()
        squadron_button_layout.addStretch()
        self.cancel_squadron_button = QPushButton("Cancel Squadron Transfer")
        self.cancel_squadron_button.setProperty("style", "btn-danger")
        self.cancel_squadron_button.clicked.connect(self.on_cancel_squadron_transfer)
        self.cancel_squadron_button.setEnabled(
            self.can_cancel_squadron(self.squadron_transfer_list.currentIndex())
        )
        squadron_button_layout.addWidget(self.cancel_squadron_button)
        squadron_layout.addLayout(squadron_button_layout)
        splitter.addWidget(squadron_group)

        self.transfer_model.authorization_failed.connect(self.show_authorization_error)
        self.transfer_list.selectionModel().selectionChanged.connect(
            self.on_selection_changed
        )
        self.squadron_transfer_model.authorization_failed.connect(
            self.show_authorization_error
        )
        self.squadron_transfer_model.cancel_failed.connect(self.show_cancel_error)
        self.squadron_transfer_model.modelReset.connect(self._update_squadron_button)
        self.squadron_transfer_model.rowsInserted.connect(self._update_squadron_button)
        self.squadron_transfer_model.rowsRemoved.connect(self._update_squadron_button)
        self.squadron_transfer_list.selectionModel().selectionChanged.connect(
            self.on_squadron_selection_changed
        )
        self.finished.connect(self._disconnect_signals)

    def _disconnect_signals(self, _result: int = 0) -> None:
        if self._signals_disconnected:
            return
        self._signals_disconnected = True
        for sig, slot in (
            (self.transfer_model.authorization_failed, self.show_authorization_error),
            (
                self.squadron_transfer_model.authorization_failed,
                self.show_authorization_error,
            ),
            (self.squadron_transfer_model.cancel_failed, self.show_cancel_error),
            (self.squadron_transfer_model.modelReset, self._update_squadron_button),
            (self.squadron_transfer_model.rowsInserted, self._update_squadron_button),
            (self.squadron_transfer_model.rowsRemoved, self._update_squadron_button),
        ):
            try:
                sig.disconnect(slot)
            except (RuntimeError, TypeError):
                pass

    def closeEvent(self, event: QCloseEvent) -> None:
        self._disconnect_signals()
        super().closeEvent(event)

    def on_cancel_transfer(self) -> None:
        """Cancels the selected transfer order."""
        self.transfer_model.cancel_transfer_at_index(self.transfer_list.currentIndex())

    def on_cancel_squadron_transfer(self) -> None:
        """Cancels the selected squadron relocation order."""
        self.squadron_transfer_model.cancel_transfer_at_index(
            self.squadron_transfer_list.currentIndex()
        )

    def show_authorization_error(self, reason: str) -> None:
        QMessageBox.warning(self, "Transfer not cancelled", reason)

    def show_cancel_error(self, reason: str) -> None:
        QMessageBox.warning(self, "Transfer not cancelled", reason)

    def can_cancel(self, index: QModelIndex) -> bool:
        if not index.isValid():
            return False
        return self.transfer_model._is_transfer_authorized(
            self.transfer_model.transfer_at_index(index)
        )

    def can_cancel_squadron(self, index: QModelIndex) -> bool:
        if not index.isValid():
            return False
        return self.squadron_transfer_model.is_squadron_authorized(
            self.squadron_transfer_model.squadron_at_index(index)
        )

    def _update_squadron_button(self, *_args) -> None:
        if (
            not self.squadron_transfer_list.currentIndex().isValid()
            and self.squadron_transfer_model.rowCount() > 0
        ):
            self.squadron_transfer_list.selectionModel().setCurrentIndex(
                self.squadron_transfer_model.index(0, 0, QModelIndex()),
                QItemSelectionModel.SelectionFlag.Select,
            )
        self.cancel_squadron_button.setEnabled(
            self.can_cancel_squadron(self.squadron_transfer_list.currentIndex())
        )

    def on_selection_changed(
        self, selected: QItemSelection, _deselected: QItemSelection
    ) -> None:
        """Updates the state of the delete button."""
        if selected.empty():
            self.cancel_button.setEnabled(
                self.can_cancel(self.transfer_list.currentIndex())
            )
            return
        self.cancel_button.setEnabled(self.can_cancel(selected.indexes()[0]))

    def on_squadron_selection_changed(
        self, selected: QItemSelection, _deselected: QItemSelection
    ) -> None:
        if selected.empty():
            self.cancel_squadron_button.setEnabled(
                self.can_cancel_squadron(self.squadron_transfer_list.currentIndex())
            )
            return
        self.cancel_squadron_button.setEnabled(
            self.can_cancel_squadron(selected.indexes()[0])
        )
