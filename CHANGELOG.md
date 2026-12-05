# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-05

### Added

- GSM SIM emulator with COMP128 A3/A8 authentication (`python/gsm/`)
- LTE/UMTS USIM emulator with MILENAGE AKA (`python/lte/`)
- USIM file system per 3GPP TS 31.102
- Serial inverse reader support (`python/common/serial_handler.py`)
- Unified entry point `main.py` (GSM/LTE selection, config file support)
- Logging system `logger.py` and `view_log.py` utility
- pytest test suite under `tests/` (COMP128 vectors, 3GPP TS 35.208
  MILENAGE vectors, USIM file system, APDU, serial handler)
- Project documentation under `docs/`
- `pyproject.toml` packaging, `requirements-dev.txt`, GitHub Actions CI
- PC/SC bridge mode (`python/common/vpcd_server.py`) — the emulated
  card is served over TCP with the vsmartcard vpcd protocol so PC/SC
  applications see a real reader (BixVReader / pcsc-lite vpcd);
  `--vpcd`, `--vpcd-port`, `--vpcd-connect` CLI options, `[vpcd]` INI
  section, and a GUI toggle
- PySide6 GUI (`gui.py`) — emulator type/credential/serial selection,
  test mode, subprocess output pane, INI config save/load, EN/IT
  translations (`lang/`), `menu.py`, `about.py`, `help.py`, `sponsor.py`
- Root `README.md`, `TODO.md`, `CHANGELOG.md`, `LICENSE` (GPLv3),
  `version.py`
- TUAK authentication algorithm (`python/lte/tuak.py`) with a pure-Python
  Keccak-p[1600] permutation (`python/common/keccakp1600.py`), verified
  against the TS 35.232 test vectors
- Full SQN sliding-window check (`python/lte/sqn_window.py`) per
  TS 33.102 Annex C.2 — 32-entry SEQ array, delta wrap-around
  protection, optional age limit; replaces the simple greater-than
  compare and feeds the real SQN_MS into AUTS tokens
- ISIM application support (3GPP TS 31.103) — ADF_ISIM selectable by
  AID `A0000000871004`, with EF_IMPI, EF_IMPU, EF_DOMAIN, EF_IST,
  EF_P-CSCF, EF_GBAP, EF_GBANL, EF_NAFKCA, EF_PSISMSC and EF_UICCIARI;
  IMPI/IMPU are derived automatically from the IMSI
- SUCI concealment + de-concealment (`python/lte/suci.py`) — ECIES
  profile A (X25519) and profile B (secp256r1) per TS 33.501 Annex C
- 5G-AKA support (`python/lte/fiveg_aka.py`) — a 'DD' Serving Network
  name object in AUTHENTICATE returns RES*/CK'/IK'; KDF chain for
  K_AUSF/K_SEAF/K_AMF plus EAP-AKA' helpers (RFC 5448)
- OTA/CAT command handling — ENVELOPE (SMS-PP download), FETCH,
  TERMINAL RESPONSE, TERMINAL PROFILE and GET CHALLENGE; proactive
  commands are queued and signalled with '91XX'

### Fixed

- **Security**: replaced placeholder `comp128.py` with the real COMP128
  algorithm (v1, v2, v3) verified against published test vectors
- **Security**: rewrote `milenage.py` to the correct 3GPP TS 35.206
  construction — the previous code never used SQN/AMF and produced
  non-conformant authentication vectors (verified against TS 35.208
  Test Set 1)
- LTE emulator now recovers the concealed SQN from AUTN and verifies
  MAC-A (real mutual authentication) instead of using a zero SQN
- Removed hardcoded absolute path `c:\Users\guara\Desktop\...` in
  `lte_emulator.py`
- Removed duplicated `serial_handler.py` (single copy now lives in
  `python/common/`)
- Corrected the TS 35.208 test vectors quoted in `python/lte/README.md`
  (K, RAND, OPc and several output values were wrong)
