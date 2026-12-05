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
│       ├── tuak.py             # TUAK f1-f5, f1*, f5* (3GPP TS 35.231)
│       ├── sqn_window.py       # SQN sliding window (TS 33.102 Annex C)
│       ├── suci.py             # SUCI ECIES concealment (TS 33.501 Annex C)
│       ├── fiveg_aka.py        # 5G-AKA / EAP-AKA' KDFs (TS 33.501, RFC 5448)
│       ├── usim_filesystem.py  # USIM + ISIM file systems (TS 31.102/31.103)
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
│   ├── test_lte_advanced.py    # SQN window, ISIM, SUCI, 5G-AKA, OTA
│   ├── test_tuak.py            # TUAK + Keccak-p[1600] (TS 35.232 vectors)
│   ├── test_vpcd_server.py     # vpcd bridge over real TCP sockets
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
| `python/common/keccakp1600.py` | Pure-Python Keccak-p[1600] permutation (for TUAK) |
| `python/gsm/comp128.py` | COMP128v1 (leaked Racal spec), COMP128v2/v3 (Osmocom tables) |
| `python/gsm/gsm_emulator.py` | GSM APDU dispatch, minimal SIM file set, `GSMEmulator` |
| `python/lte/milenage.py` | MILENAGE f1-f5/f1*/f5*, `generate_opc` |
| `python/lte/tuak.py` | TUAK algorithm, configurable MAC/RES/CK/IK lengths, `make_topc` |
| `python/lte/sqn_window.py` | `SqnWindow` — TS 33.102 Annex C freshness check |
| `python/lte/suci.py` | ECIES profiles A/B, `suci_conceal`/`suci_deconceal`, HN keypairs |
| `python/lte/fiveg_aka.py` | 5G KDF chain (RES*, CK', IK', K_AUSF/K_SEAF/K_AMF), EAP-AKA' |
| `python/lte/usim_filesystem.py` | `USIMFileSystem`, `USIMFile`, FID/type/access enums, ISIM files |
| `python/lte/lte_emulator.py` | USIM APDU dispatch, AKA flow, OTA/CAT, `LTEEmulator` |
| `main.py` | CLI front-end, INI config loading |
| `logger.py` | `get_logger()` — console + rotating file handlers |

## Import conventions

Emulator scripts add `python/` to `sys.path` relative to their own file so
they work both as standalone scripts (`python gsm_emulator.py ...`) and as
package members (`from gsm import GSMEmulator`). Shared code lives in the
`common` package.
