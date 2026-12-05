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
