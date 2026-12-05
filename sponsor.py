"""
Sponsor dialog for the GSM / LTE Smart Card Emulator GUI (PySide6).

Shows PayPal and Monero donation options; the Monero address is also
rendered as a QR code (generated with qrcode + wand, no PIL).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from lang.language_manager import LanguageManager

PAYPAL_URL = "https://paypal.me/3dmega"
MONERO_ADDRESS = (
    "47Jc6MC47WJVFhiQFYwHyBNQP5BEsjUPG6tc8R37FwcTY8K5Y3LvFzveSXoGiaDQSx"
    "DrnCUBJ5WBj6Fgmsfix8VPD4w3gXF"
)
MONERO_URI = f"monero:{MONERO_ADDRESS}"
_CLOSE_STYLE = "background-color: red; color: white; font-weight: bold;"


def make_monero_qr(size: int = 200) -> QPixmap:
    """Render the Monero donation address as a QR code pixmap.

    The QR matrix is produced by ``qrcode`` and drawn with ``wand``
    (ImageMagick) — no PIL involved.

    Args:
        size: target pixmap size in pixels

    Returns:
        QPixmap with the QR code, or a null pixmap if the optional
        dependencies are missing.
    """
    import io

    import qrcode
    from wand.color import Color
    from wand.drawing import Drawing
    from wand.image import Image

    qr = qrcode.QRCode(border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(MONERO_URI)
    qr.make(fit=True)
    matrix = qr.get_matrix()

    modules = len(matrix)
    scale = max(1, size // modules)
    png = io.BytesIO()
    with Image(width=modules * scale, height=modules * scale, background=Color("white")) as img:
        with Drawing() as draw:
            draw.fill_color = Color("black")
            for y, row in enumerate(matrix):
                for x, cell in enumerate(row):
                    if cell:
                        draw.rectangle(
                            x * scale, y * scale, (x + 1) * scale - 1, (y + 1) * scale - 1
                        )
            draw(img)
        img.format = "PNG"
        img.save(png)

    pixmap = QPixmap()
    pixmap.loadFromData(png.getvalue())
    return pixmap


class SponsorDialog(QDialog):
    """Modal dialog with donation options (PayPal, Monero + QR code)."""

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

        try:
            qr_label = QLabel()
            qr_label.setPixmap(make_monero_qr())
            qr_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(qr_label)
        except Exception:
            # qrcode/wand unavailable or ImageMagick missing — text only
            pass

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
