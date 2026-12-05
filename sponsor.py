"""
Sponsor dialog for the GSM / LTE Smart Card Emulator GUI (PySide6).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from lang.language_manager import LanguageManager

PAYPAL_URL = "https://paypal.me/3dmega"
MONERO_ADDRESS = (
    "47Jc6MC47WJVFhiQFYwHyBNQP5BEsjUPG6tc8R37FwcTY8K5Y3LvFzveSXoGiaDQSx"
    "DrnCUBJ5WBj6Fgmsfix8VPD4w3gXF"
)
_CLOSE_STYLE = "background-color: red; color: white; font-weight: bold;"


class SponsorDialog(QDialog):
    """Modal dialog with donation links (PayPal, Monero)."""

    def __init__(self, parent: QWidget, lang: LanguageManager) -> None:
        """Build and show the Sponsor dialog.

        Args:
            parent: parent widget
            lang: language manager for translations
        """
        super().__init__(parent)
        self.setWindowTitle(lang.t("menu_sponsor"))
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(lang.t("sponsor_text")))

        paypal_btn = QPushButton("PayPal")
        paypal_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(PAYPAL_URL)))
        layout.addWidget(paypal_btn)

        close_btn = QPushButton(lang.t("close"))
        close_btn.setStyleSheet(_CLOSE_STYLE)
        close_btn.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(close_btn)
        layout.addLayout(row)

        self.exec()
