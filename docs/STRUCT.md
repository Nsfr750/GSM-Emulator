# Project Structure

© Copyright 2024-2026 Nsfr750 - All rights reserved.

```text
GSM Emulator/
├── main.py                     # Unified entry point (gsm|lte, --config)
├── gui.py                      # PySide6 GUI (start/stop, config, log pane)
├── menu.py                     # GUI menu bar
├── about.py                    # About dialog
├── help.py                     # Help dialog
├── sponsor.py                  # Sponsor dialog
├── requirements-gui.txt        # GUI dependencies (PySide6)
├── version.py                  # Project version (Semantic Versioning 2.0.0)
├── logger.py                   # Logging system (console + rotating file)
├── view_log.py                 # Log viewer utility
├── emulator.ini.example        # Example INI configuration file
├── requirements-dev.txt        # Development dependencies
├── pyproject.toml              # Packaging / tool configuration
├── README.md                   # Project overview
├── TODO.md                     # Project roadmap
├── CHANGELOG.md                # Release history
├── LICENSE                     # GPLv3
│
├── lang/                       # GUI language system
│   ├── language_manager.py     # Translation lookup / switching
│   └── translations.py         # EN/IT strings
│
├── python/
│   ├── common/                 # Shared modules
│   │   ├── __init__.py
│   │   ├── serial_handler.py   # Serial port / inverse reader communication
│   │   └── vpcd_server.py      # PC/SC bridge (vpcd/vicc TCP protocol)
│   │
│   ├── gsm/                    # GSM SIM emulator (2G, COMP128)
│   │   ├── __init__.py
│   │   ├── comp128.py          # COMP128 v1/v2/v3 A3/A8 algorithms
│   │   ├── gsm_emulator.py     # Main GSM emulator (APDU processing)
│   │   ├── requirements.txt    # pyserial
│   │   └── README.md
│   │
│   └── lte/                    # LTE/UMTS USIM emulator (3G/4G, MILENAGE)
│       ├── __init__.py
│       ├── milenage.py         # MILENAGE f1-f5, f1*, f5* (3GPP TS 35.206)
│       ├── usim_filesystem.py  # USIM file system (3GPP TS 31.102)
│       ├── lte_emulator.py     # Main LTE/USIM emulator (APDU processing)
│       ├── requirements.txt    # pyserial + pycryptodome
│       └── README.md
│
├── tests/                      # pytest test suite
│   ├── conftest.py             # Import path setup
│   ├── test_comp128.py         # COMP128 v1/v2/v3 published vectors
│   ├── test_milenage.py        # 3GPP TS 35.208 conformance vectors
│   ├── test_usim_filesystem.py # File system tests
│   ├── test_gsm_emulator.py    # GSM APDU processing
│   ├── test_lte_emulator.py    # LTE APDU + full AKA flow
│   └── test_serial_handler.py  # Serial handler (mocked port)
│
├── docs/
│   ├── STRUCT.md               # This file
│   └── HARDWARE.md             # Inverse reader wiring/setup notes
│
└── .github/
    └── workflows/
        └── ci.yml              # Lint + tests on push
```

## Module responsibilities

| Module | Responsibility |
| --- | --- |
| `python/common/serial_handler.py` | pyserial wrapper, reader/writer threads, `InverseReader` power/reset sequencing |
| `python/common/vpcd_server.py` | vpcd (virtual PC/SC) TCP framing, control messages, APDU relay |
| `python/gsm/comp128.py` | COMP128v1 (leaked Racal spec), COMP128v2/v3 (Osmocom tables) |
| `python/gsm/gsm_emulator.py` | GSM APDU dispatch, minimal SIM file set, `GSMEmulator` |
| `python/lte/milenage.py` | MILENAGE f1-f5/f1*/f5*, `generate_opc` |
| `python/lte/usim_filesystem.py` | `USIMFileSystem`, `USIMFile`, FID/type/access enums |
| `python/lte/lte_emulator.py` | USIM APDU dispatch, AKA flow, `LTEEmulator` |
| `main.py` | CLI front-end, INI config loading |
| `logger.py` | `get_logger()` — console + rotating file handlers |

## Import conventions

Emulator scripts add `python/` to `sys.path` relative to their own file so
they work both as standalone scripts (`python gsm_emulator.py ...`) and as
package members (`from gsm import GSMEmulator`). Shared code lives in the
`common` package.
