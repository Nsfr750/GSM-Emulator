"""
GSM Smart Card Emulator

Python implementation of a GSM SIM card emulator using COMP128 A3/A8 authentication.

Modules:
    comp128: COMP128 A3/A8 authentication algorithm implementation (v1, v2, v3)
    gsm_emulator: Main GSM smart card emulator

Requires the ``common`` package (``python/common/``) on the import path
for serial port handling.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

__version__ = "1.0.0"
__author__ = "Nsfr750"
__license__ = "GPLv3"

from .comp128 import comp128, comp128v1, comp128v2, comp128v3, hex_to_bytes, bytes_to_hex
from common.serial_handler import SerialHandler, InverseReader
from .gsm_emulator import GSMEmulator

__all__ = [
    "comp128",
    "comp128v1",
    "comp128v2",
    "comp128v3",
    "hex_to_bytes",
    "bytes_to_hex",
    "SerialHandler",
    "InverseReader",
    "GSMEmulator",
]
