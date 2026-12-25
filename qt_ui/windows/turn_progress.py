from __future__ import annotations

from collections.abc import Callable
from typing import Optional, TypeVar

from PySide6 import QtCore
from PySide6.QtCore import QEventLoop
from PySide6.QtWidgets import QApplication, QProgressDialog, QWidget

TurnProgressCallback = Callable[[str, int, int], None]
T = TypeVar("T")


def run_turn_with_progress(
    parent: Optional[QWidget],
    title: str,
    initial_label: str,
    fn: Callable[[TurnProgressCallback], T],
) -> T:
    """Run turn processing with a modal determinate QProgressDialog."""
    progress = QProgressDialog(initial_label, "", 0, 10, parent)
    progress.setWindowTitle(title)
    progress.setWindowModality(QtCore.Qt.WindowModality.ApplicationModal)
    progress.setCancelButton(None)
    progress.setMinimumDuration(0)
    progress.setAutoClose(False)
    progress.setAutoReset(False)
    progress.setMinimumWidth(380)
    progress.setValue(0)
    progress.show()
    QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)

    def on_progress(message: str, step: int, total: int) -> None:
        if total > 0 and progress.maximum() != total:
            progress.setMaximum(total)
        progress.setLabelText(message)
        progress.setValue(max(0, min(step, progress.maximum())))
        QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)

    try:
        return fn(on_progress)
    finally:
        progress.close()
        progress.deleteLater()
