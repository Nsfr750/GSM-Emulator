"""
LTE/UMTS USIM Smart Card Emulator

Python implementation of a USIM (Universal Subscriber Identity Module) card emulator
for LTE/4G and UMTS/3G networks using MILENAGE authentication.

Modules:
    milenage: MILENAGE AKA authentication algorithm (3GPP TS 35.206)
    usim_filesystem: USIM file system implementation (3GPP TS 31.102)
    lte_emulator: Main LTE/USIM smart card emulator

Features:
- MILENAGE f1-f5 and f1*, f5* functions
- Full USIM file system with EPS support
- AKA authentication for LTE networks
- ISIM support for IMS services

Standards:
- 3GPP TS 31.101: UICC-terminal interface
- 3GPP TS 31.102: USIM characteristics
- 3GPP TS 35.206: MILENAGE algorithm
- 3GPP TS 35.208: Test data for MILENAGE

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

__version__ = "1.0.0"
__author__ = "Nsfr750"
__license__ = "GPLv3"

from .milenage import (
    milenage,
    milenage_f1_star,
    milenage_f5_star,
    generate_opc,
    hex_to_bytes,
    bytes_to_hex,
)
from .usim_filesystem import (
    USIMFileSystem,
    USIMFile,
    USIMFileID,
    FileType,
    AccessCondition,
)
from common.serial_handler import SerialHandler, InverseReader
from .lte_emulator import LTEEmulator

__all__ = [
    # MILENAGE
    "milenage",
    "milenage_f1_star",
    "milenage_f5_star",
    "generate_opc",
    "hex_to_bytes",
    "bytes_to_hex",
    # USIM File System
    "USIMFileSystem",
    "USIMFile",
    "USIMFileID",
    "FileType",
    "AccessCondition",
    # Serial
    "SerialHandler",
    "InverseReader",
    # LTE Emulator
    "LTEEmulator",
]
