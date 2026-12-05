# TODO - GSM / LTE Smart Card Emulator

© Copyright 2024-2026 Nsfr750 - All rights reserved.

Project roadmap and known issues. Items are grouped by priority.

## Bug Fixes

- [x] Remove hardcoded path in `python/lte/lte_emulator.py`
  (`sys.path.insert(0, r"c:\Users\guara\Desktop\GSM Emulator\python")`)
  — now resolves `python/` relative to the script location
- [x] **Fix fake crypto**: `comp128.py` implemented a non-COMP128 toy function;
  replaced with the real COMP128 v1/v2/v3 algorithms (verified against
  published test vectors)
- [x] **Fix fake crypto**: `milenage.py` never used SQN/AMF and used wrong
  constants; rewritten to the correct 3GPP TS 35.206 construction
  (verified against TS 35.208 Test Set 1)
- [x] `_authenticate_3g` used a zero SQN and never checked MAC-A; now recovers
  the concealed SQN from AUTN and verifies MAC-A (real mutual authentication)
- [x] SELECT of a DF (e.g. MF) wrongly returned `6A82`; now returns DF FCI
- [x] Corrected wrong TS 35.208 vectors quoted in `python/lte/README.md`

## High Priority

- [x] Add `LICENSE` file (GPLv3) at project root
- [x] Add `version.py` (Semantic Versioning 2.0.0)
- [x] Create `tests/` folder with pytest test suite (107 tests)
  - [x] COMP128 v1/v2/v3 published vectors (`python/gsm/comp128.py`)
  - [x] MILENAGE vectors from 3GPP TS 35.208 (`python/lte/milenage.py`)
  - [x] USIM file system tests (`python/lte/usim_filesystem.py`)
  - [x] APDU command processing tests (GSM + full LTE AKA/AUTS flow)
  - [x] Serial handler tests (mocked serial port)
- [x] Deduplicate `serial_handler.py` — single copy in `python/common/`
- [x] Add `CHANGELOG.md`

## Documentation

- [x] Create `docs/` folder
- [x] Add `docs/STRUCT.md` describing the full project structure
- [x] Document the inverse reader wiring/hardware setup (`docs/HARDWARE.md`)
- [x] Document the GSM SIM file layout (`docs/SIM_FILES.md`)
- [ ] Add usage examples with real hardware captures (APDU traces)

## Features

### Common

- [x] Unified `main.py` entry point to select GSM or LTE emulation
- [x] Graphical interface (`gui.py`, PySide6) with `lang/` translations
  (EN/IT), `menu.py`, `about.py`, `help.py`, `sponsor.py`
- [x] Logging system (`logger.py`) + `view_log.py` utility
- [x] Configuration file support (`emulator.ini`, INI format)
- [x] Virtual smart card / PC/SC bridge mode (`python/common/vpcd_server.py`,
  vsmartcard vpcd/vicc TCP protocol — `--vpcd`, `--vpcd-port`,
  `--vpcd-connect`; works with BixVReader / pcsc-lite vpcd)

### GSM (`python/gsm`)

- [x] COMP128-2 and COMP128-3 algorithm variants
- [x] Full GSM SIM file system (standard GSM 11.11 EF set)
- [x] SMS file handling (EF_SMS linear-fixed records + READ/UPDATE RECORD)

### LTE (`python/lte`)

- [x] Re-synchronization: stale SQN returns an AUTS token (f1*/f5*, 'DC' tag)
- [x] ISIM application support for IMS/VoLTE (ADF_ISIM AID, EF_IMPI/IMPU/DOMAIN/IST/P-CSCF/GBA files)
- [x] SUCI (Subscription Concealed Identifier) concealment + de-concealment
  (ECIES profile A/X25519 + B/P-256, TS 33.501 Annex C)
- [x] TUAK algorithm support (alternative to MILENAGE, 3GPP TS 35.231;
  pure-Python Keccak-p[1600], verified against TS 35.232 vectors)
- [x] 5G AKA ('DD' SN-name object → RES*/CK'/IK') + EAP-AKA' KDF helpers
  (TS 33.501 Annex A / RFC 5448)
- [x] OTA (Over-The-Air) command handling (ENVELOPE SMS-PP, FETCH,
  TERMINAL RESPONSE, TERMINAL PROFILE, proactive commands via '91XX')
- [x] Full SQN sliding-window check (TS 33.102 Annex C array, delta wrap-around
  protection, optional age limit)

## Infrastructure

- [x] Add `pyproject.toml` / packaging so both emulators are installable via pip
- [x] GitHub Actions CI: lint (black), type check, pytest on push
- [x] `requirements-dev.txt` (pytest, black, mypy)
- [x] Code style pass with `black`
