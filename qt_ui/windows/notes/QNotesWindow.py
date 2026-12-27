from pathlib import Path
from typing import Optional

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QCloseEvent, QDesktopServices, QShowEvent, QTextCursor
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

import qt_ui.uiconstants as CONST
from game import persistency
from game.game import Game

NOTE_TEMPLATES: dict[str, str] = {
    "Turn Plan": (
        "=== TURN PLAN ===\n"
        "Objective:\n"
        "- \n"
        "Packages:\n"
        "- SEAD/DEAD:\n"
        "- Strike:\n"
        "- CAP/Escort:\n"
        "Key Threats:\n"
        "- \n"
        "Contingencies / Divert:\n"
        "- \n"
    ),
    "Target / TOT Matrix": (
        "=== TARGET / TOT MATRIX ===\n"
        "Package | Target | TOT (Z/L) | Ingress | Notes\n"
        "--------|--------|-----------|---------|------\n"
        "        |        |           |         |      \n"
    ),
    "Comm Scratchpad": (
        "=== COMM SCRATCHPAD ===\n"
        "Intra-Flight: \n"
        "Package:      \n"
        "Dep ATC:      \n"
        "Arr ATC:      \n"
        "AWACS:        \n"
        "Tanker / TCN: \n"
        "JTAC / Laser: \n"
    ),
}


def resolve_kneeboard_folder() -> Optional[Path]:
    """Resolve the user's DCS Saved Games Kneeboard directory safely."""
    try:
        saved_games = persistency.base_path()
    except Exception:
        return None
    if saved_games is None:
        return None
    kb_dir = saved_games / "Kneeboard"
    if kb_dir.exists():
        return kb_dir
    if saved_games.exists():
        try:
            kb_dir.mkdir(parents=True, exist_ok=True)
            return kb_dir
        except OSError:
            return saved_games
    return None


class QNotesWindow(QDialog):
    def __init__(self, game: Game):
        super(QNotesWindow, self).__init__()

        self.game = game
        self._saved_text: str = getattr(self.game, "notes", "") or ""
        self._closing_confirmed = False

        self.setWindowTitle("Notes")
        self.setWindowIcon(CONST.ICONS["Notes"])
        self.setMinimumSize(460, 260)
        self.resize(640, 480)

        self.vbox = QVBoxLayout()
        self.setLayout(self.vbox)

        self.vbox.addWidget(
            QLabel("Saved notes are available as a page in your kneeboard.")
        )

        self.textbox = QPlainTextEdit(self)
        if self._saved_text:
            self.textbox.setPlainText(self._saved_text)
            self.textbox.moveCursor(QTextCursor.MoveOperation.End)
        self.textbox.setStyleSheet(
            "QPlainTextEdit { background: #1D2731; color: #FFFFFF; "
            "border: 1px solid #435466; padding: 6px; }"
        )
        self.textbox.textChanged.connect(self._update_title)
        self.vbox.addWidget(self.textbox)

        self.button_row = QHBoxLayout()
        self.vbox.addLayout(self.button_row)

        self.template_button = QPushButton("Insert Template", self)
        self.template_button.setProperty("style", "btn-primary")
        self.template_menu = QMenu(self)
        for name in NOTE_TEMPLATES:
            action = self.template_menu.addAction(name)
            action.triggered.connect(
                lambda _checked=False, n=name: self.insert_template(n)
            )
        self.template_button.setMenu(self.template_menu)
        self.button_row.addWidget(self.template_button)

        self.open_kneeboard_button = QPushButton("Open Kneeboard Folder", self)
        self.open_kneeboard_button.clicked.connect(self.open_kneeboard_folder)
        self.button_row.addWidget(self.open_kneeboard_button)

        self.button_row.addStretch()

        self.clear_button = QPushButton(self)
        self.clear_button.setText("CLEAR")
        self.clear_button.setProperty("style", "btn-primary")
        self.clear_button.clicked.connect(self.clearNotes)
        self.button_row.addWidget(self.clear_button)

        self.save_button = QPushButton(self)
        self.save_button.setText("SAVE")
        self.save_button.setProperty("style", "btn-success")
        self.save_button.clicked.connect(self.saveNotes)
        self.button_row.addWidget(self.save_button)

        self._save_label_timer = QTimer(self)
        self._save_label_timer.setSingleShot(True)
        self._save_label_timer.timeout.connect(lambda: self.save_button.setText("SAVE"))

    @property
    def is_dirty(self) -> bool:
        return self.textbox.toPlainText() != self._saved_text

    def showEvent(self, event: QShowEvent) -> None:
        self._closing_confirmed = False
        super().showEvent(event)

    def _update_title(self) -> None:
        self._closing_confirmed = False
        self.setWindowTitle("Notes *" if self.is_dirty else "Notes")

    def insert_template(self, template_name: str) -> None:
        template = NOTE_TEMPLATES.get(template_name)
        if not template:
            return
        cursor = self.textbox.textCursor()
        text_before = self.textbox.toPlainText()[: cursor.position()]
        prefix = "\n\n" if text_before and not text_before.endswith("\n\n") else ""
        if text_before.endswith("\n") and prefix == "\n\n":
            prefix = "\n"
        cursor.insertText(prefix + template)
        self.textbox.setTextCursor(cursor)
        self.textbox.setFocus()

    def clearNotes(self) -> None:
        self.textbox.setPlainText("")

    def saveNotes(self) -> None:
        text = self.textbox.toPlainText()
        self.game.notes = text
        self._saved_text = text
        self._update_title()
        self.save_button.setText("SAVED")
        self._save_label_timer.start(5000)

    def _open_folder(self, path: Path) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def open_kneeboard_folder(self) -> None:
        folder = resolve_kneeboard_folder()
        if folder is None or not folder.exists():
            QMessageBox.information(
                self,
                "Kneeboard Folder Not Found",
                "Could not locate your DCS Saved Games Kneeboard folder.\n\n"
                "Make sure your DCS Saved Games path is configured in Retribution.",
            )
            return
        self._open_folder(folder)

    def _confirm_discard_or_save(self) -> bool:
        if not self.is_dirty or self._closing_confirmed:
            return True
        choice = QMessageBox.question(
            self,
            "Unsaved Notes",
            "You have unsaved changes to your campaign notes.\n\n"
            "Do you want to save them before closing?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if choice == QMessageBox.StandardButton.Save:
            self.saveNotes()
            self._closing_confirmed = True
            return True
        if choice == QMessageBox.StandardButton.Discard:
            self._closing_confirmed = True
            return True
        return False

    def reject(self) -> None:
        if not self._confirm_discard_or_save():
            return
        super().reject()

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self._confirm_discard_or_save():
            event.ignore()
            return
        super().closeEvent(event)
