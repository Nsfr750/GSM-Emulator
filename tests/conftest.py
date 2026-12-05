"""
pytest configuration for the GSM/LTE Smart Card Emulator test suite.

Makes the emulator packages (python/common, python/gsm, python/lte)
importable from the tests directory.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PYTHON_DIR = os.path.join(_PROJECT_ROOT, "python")

for _p in (_PYTHON_DIR, os.path.join(_PYTHON_DIR, "gsm"), os.path.join(_PYTHON_DIR, "lte")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
