"""
About dialog for the GSM / LTE Smart Card Emulator GUI (PySide6).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from lang.language_manager import LanguageManager
from version import __version__

_CLOSE_STYLE = "background-color: red; color: white; font-weight: bold;"


class AboutDialog(QDialog):
    """Modal dialog showing application name, version and credits."""

    def __init__(self, parent: QWidget, lang: LanguageManager) -> None:
        """Build and show the About dialog.

        Args:
            parent: parent widget
            lang: language manager for translations
        """
        super().__init__(parent)
        self.setWindowTitle(lang.t("menu_about"))
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.addWidget(
            QLabel(lang.t("about_text", version=__version__), alignment=Qt.AlignCenter)
        )

        close_btn = QPushButton(lang.t("close"))
        close_btn.setStyleSheet(_CLOSE_STYLE)
        close_btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(close_btn)
        layout.addLayout(row)

        self.exec()
