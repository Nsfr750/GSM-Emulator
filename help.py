"""
Help dialog for the GSM / LTE Smart Card Emulator GUI (PySide6).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from lang.language_manager import LanguageManager

_CLOSE_STYLE = "background-color: red; color: white; font-weight: bold;"


class HelpDialog(QDialog):
    """Modal dialog showing basic usage instructions."""

    def __init__(self, parent: QWidget, lang: LanguageManager) -> None:
        """Build and show the Help dialog.

        Args:
            parent: parent widget
            lang: language manager for translations
        """
        super().__init__(parent)
        self.setWindowTitle(lang.t("menu_help_contents"))
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(lang.t("help_text")))

        close_btn = QPushButton(lang.t("close"))
        close_btn.setStyleSheet(_CLOSE_STYLE)
        close_btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(close_btn)
        layout.addLayout(row)

        self.exec()
