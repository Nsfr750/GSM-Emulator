# GSM / LTE Smart Card Emulator

© Copyright 2024-2026 Nsfr750 - All rights reserved.

Software emulation of GSM SIM and LTE/UMTS USIM smart cards, designed to work
with a Season type "inverse reader" smart card adapter connected to a serial
port.

## Overview

This project contains two independent Python implementations of mobile network
subscriber identity modules:

| Component | Path | Description |
| --- | --- | --- |
| **GSM SIM Emulator** | `python/gsm/` | GSM SIM card using the COMP128 A3/A8 authentication algorithms (v1, v2, v3) |
| **LTE/UMTS USIM Emulator** | `python/lte/` | USIM card using the MILENAGE AKA algorithm (3G/4G), 3GPP TS 35.206 |

Both emulators process ISO 7816-4 APDU commands over a serial port, emulating
the electrical and logical behavior of a real smart card. All cryptographic
implementations are verified against published conformance test vectors
(COMP128 reference vectors, 3GPP TS 35.208 Test Set 1).

## Features

### GSM SIM (`python/gsm`)

- COMP128 A3/A8 authentication — real implementations of **v1, v2 and v3**
  (v1 based on the leaked Racal spec at <http://www.scard.org/gsm/a3a8.txt>,
  v2/v3 on the Osmocom implementation)
- ISO 7816-4 APDU command processing (SELECT, READ/UPDATE BINARY, VERIFY,
  INTERNAL AUTHENTICATE, GET RESPONSE)
- GSM SIM file system (MF, DF_GSM, DF_TELECOM, EF_IMSI, EF_Kc, ...)
- PC/SC bridge mode (`--vpcd`) — expose the emulated card to PC/SC
  applications over TCP, no serial hardware needed

### LTE/UMTS USIM (`python/lte`)

- MILENAGE AKA: f1, f1*, f2, f3, f4, f5, f5* (3GPP TS 35.206) —
  verified against TS 35.208 conformance vectors
- TUAK AKA (3GPP TS 35.231) — alternative to MILENAGE, with a
  pure-Python Keccak-p[1600] permutation, verified against TS 35.232
- 5G-AKA (TS 33.501) — 'DD' serving-network-name object returns
  RES*/CK'/IK'; EAP-AKA' KDF helpers (RFC 5448)
- SUCI concealment + de-concealment — ECIES profile A (X25519) and
  profile B (secp256r1) per TS 33.501 Annex C
- ISIM application (3GPP TS 31.103) — selectable by AID, with IMPI/IMPU
  automatically derived from the IMSI
- Real mutual authentication: the concealed SQN is recovered from AUTN,
  MAC-A is verified, and freshness is checked with the full
  TS 33.102 Annex C sliding window (AUTS resync on stale SQN)
- Full USIM file system (3GPP TS 31.102) with EPS location info and NAS
  security context
- OTA/CAT handling: ENVELOPE (SMS-PP), FETCH, TERMINAL RESPONSE,
  TERMINAL PROFILE, proactive commands
- PIN management, MANAGE CHANNEL, STATUS, FCI responses

### Tooling

- `gui.py` — PySide6 graphical interface (start/stop, config, log pane)
- `main.py` — unified CLI entry point (`gsm`/`lte` subcommands, INI config)
- `logger.py` — logging to console + rotating file (`logs/gsm_emulator.log`)
- `view_log.py` — log viewer (`-n` lines, `-f` follow)
- `tests/` — pytest suite (155 tests, no hardware required)

## Requirements

- Python 3.7+
- `pyserial >= 3.5`
- `pycryptodome >= 3.15.0` (LTE emulator only)
- `cryptography >= 42.0.0` (LTE emulator only — SUCI ECIES profiles)
- `PySide6 >= 6.5` (GUI only — `pip install -r requirements-gui.txt`)

For development: `pip install -r requirements-dev.txt`

### Hardware

For real usage (not `--test` mode) see [docs/HARDWARE.md](docs/HARDWARE.md):

- Season type "inverse reader" smart card adapter
- USB-to-serial adapter with DTR/RTS exposed (e.g. FTDI)
- Connection to a phone or test equipment

## Installation

```bash
# GSM emulator
pip install -r python/gsm/requirements.txt

# LTE emulator (includes pyserial + pycryptodome)
pip install -r python/lte/requirements.txt
```

## Usage

### Graphical interface

```bash
pip install -r requirements-gui.txt
python gui.py
```

Select GSM or LTE, fill in the card credentials, pick the serial port
(or enable Test mode) and press Start. The emulator output is shown in
the log pane; configurations can be saved/loaded as `emulator.ini` files.
The UI is available in English and Italian (Language menu).

### Unified entry point

```bash
python main.py gsm <IMSI> <Ki> [options]
python main.py lte <IMSI> <K> <OP> [options]
python main.py --config emulator.ini
```

### GSM SIM Emulator

```bash
cd python/gsm
python gsm_emulator.py <IMSI> <Ki> [options]

# Example (test mode, no hardware)
python gsm_emulator.py 082620103048571130 00112233445566778899AABBCCDDEEFF --test
```

### LTE USIM Emulator

```bash
cd python/lte
python lte_emulator.py <IMSI> <K> <OP> [options]

# Example (test mode, no hardware)
python lte_emulator.py 310260123456789 465B5CE8B199B49FAA5F0A2EE238A6BC CDC202D5123E20F62B6D676AC72CB318 --test
```

### PC/SC bridge mode (no serial hardware)

Both emulators can serve the virtual card over TCP using the
[vsmartcard](https://frankmorgner.github.io/vsmartcard/) `vpcd` protocol,
so PC/SC applications see a real reader:

```bash
# Listen for the vpcd driver (Linux/macOS, default port 35963)
python main.py lte <IMSI> <K> <OP> --vpcd

# Connect to a listening driver (Windows BixVReader)
python main.py gsm <IMSI> <Ki> --vpcd --vpcd-connect 127.0.0.1:35963
```

Install the virtual reader driver (BixVReader on Windows, `vpcd` for
pcsc-lite on Linux) pointed at the bridge port; then any PC/SC tool
(pyscard, GlobalPlatformPro, ...) sees the emulated SIM/USIM.

See the component READMEs for full argument lists and examples:

- [python/gsm/README.md](python/gsm/README.md)
- [python/lte/README.md](python/lte/README.md)

## Testing

```bash
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

The suite runs entirely without hardware: COMP128 published vectors,
3GPP TS 35.208 MILENAGE conformance vectors, USIM file system behavior,
APDU processing (including a full 3G AKA flow) and a mocked serial port.

## Project Structure

```text
GSM Emulator/
├── main.py                  # Unified entry point (gsm|lte, --config)
├── gui.py                   # PySide6 GUI (start/stop, config, log pane)
├── menu.py / about.py / help.py / sponsor.py   # GUI support modules
├── lang/                    # GUI translations (language_manager, translations)
├── version.py               # Version (SemVer 2.0.0)
├── logger.py                # Logging system
├── view_log.py              # Log viewer
├── emulator.ini.example     # Example configuration
├── pyproject.toml           # Packaging / tool config
├── requirements-dev.txt     # Dev dependencies
├── docs/                    # Documentation (STRUCT.md, HARDWARE.md)
├── tests/                   # pytest suite
└── python/
    ├── common/              # Shared modules (serial_handler)
    ├── gsm/                 # GSM SIM emulator (COMP128 v1/v2/v3)
    └── lte/                 # LTE/UMTS USIM emulator (MILENAGE)
```

Full layout: [docs/STRUCT.md](docs/STRUCT.md)

## License

GPLv3 - See [LICENSE](LICENSE) file for details.

## Credits

- **Author**: Nsfr750 — [https://github.com/Nsfr750](https://github.com/Nsfr750)
- **Website**: [https://www.tuxxle.org](https://www.tuxxle.org)
- **Organization**: Tuxxle
- Original DOS GSM implementation: CCC hackers
- COMP128 reference: <http://www.scard.org/gsm/a3a8.txt> (leaked Racal spec),
  Osmocom libosmocore comp128.c / comp128v23.c
- MILENAGE specification and test vectors: 3GPP TS 35.206 / TS 35.207 / TS 35.208

## Sponsor

If you find this project useful, you can support its development:

- **PayPal**: [https://paypal.me/3dmega](https://paypal.me/3dmega)
- **Monero**: `47Jc6MC47WJVFhiQFYwHyBNQP5BEsjUPG6tc8R37FwcTY8K5Y3LvFzveSXoGiaDQSxDrnCUBJ5WBj6Fgmsfix8VPD4w3gXF`

## Security Notice

This software is for educational and testing purposes only. The use of this
software may be subject to legal restrictions in your jurisdiction. Always
comply with local laws and regulations regarding telecommunications equipment
and encryption.

The cryptographic keys and algorithms used in these emulators are the same as
those used in real mobile networks. Handle with appropriate care and security
measures. Security reports: <info@tuxxle.org>
