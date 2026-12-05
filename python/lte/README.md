# LTE/UMTS USIM Smart Card Emulator

Python implementation of a USIM (Universal Subscriber Identity Module) card emulator for LTE/4G and UMTS/3G networks.

© Copyright 2024-2026 Nsfr750 - All rights reserved.

## Description

This emulator implements a USIM card using the MILENAGE authentication algorithm as defined in 3GPP standards. It supports LTE/4G and UMTS/3G networks with full AKA (Authentication and Key Agreement) functionality.

## Standards Compliance

- **3GPP TS 31.101**: UICC-terminal interface; physical and logical characteristics
- **3GPP TS 31.102**: USIM Application characteristics
- **3GPP TS 35.206**: MILENAGE algorithm specification
- **3GPP TS 35.208**: MILENAGE test data

## Features

### Authentication

- MILENAGE AKA (f1, f1*, f2, f3, f4, f5, f5*)
- TUAK AKA (3GPP TS 35.231, Keccak-p[1600])
- 3G/LTE security context
- 5G security context — 'DD' serving network name → RES*/CK'/IK'
- EAP-AKA' key derivation helpers (RFC 5448)
- SQN sliding-window freshness check (TS 33.102 Annex C)
- Re-synchronization support (AUTS)
- OPc generation from OP and K
- SUCI concealment/de-concealment (ECIES profile A/B, TS 33.501)

### File System

- Full USIM file system (3GPP TS 31.102)
- ISIM application (3GPP TS 31.103): EF_IMPI, EF_IMPU, EF_DOMAIN,
  EF_IST, EF_P-CSCF, EF_GBAP, EF_GBANL, EF_NAFKCA
- EPS location information
- NAS security context
- PLMN selection
- SMS and phonebook support
- Service table management

### Commands

- SELECT (by FID and AID, incl. ISIM application selection)
- READ/UPDATE BINARY
- READ/UPDATE RECORD
- VERIFY PIN
- AUTHENTICATE (3G/LTE/5G)
- STATUS
- MANAGE CHANNEL
- TERMINAL PROFILE, ENVELOPE, FETCH, TERMINAL RESPONSE (OTA/CAT)
- GET CHALLENGE

## Requirements

- Python 3.7+
- pyserial library
- pycryptodome library
- cryptography library (SUCI ECIES profiles)

## Installation

```bash
pip install -r ../requirements.txt
```

## Usage

### Basic Usage

```bash
python lte_emulator.py <IMSI> <K> <OP>
```

### Arguments

- `IMSI`: International Mobile Subscriber Identity (15 digits)
- `K`: 16-byte subscriber authentication key (hex)
- `OP`: 16-byte operator variant code (hex)
- `--iccid`: ICCID (default: 8912345678901234567)
- `--port, -p`: Serial port (default: COM1)
- `--baudrate, -b`: Baud rate (default: 9600)
- `--test, -t`: Run in test mode without hardware

### Examples

```bash
# Test mode with example credentials
python lte_emulator.py 310260123456789 0123456789ABCDEF0123456789ABCDEF CDC202D5123E20F62B6D676AC72CB318 --test

# Real usage with hardware on COM3
python lte_emulator.py 310260123456789 0123456789ABCDEF0123456789ABCDEF CDC202D5123E20F62B6D676AC72CB318 --port COM3

# Different baud rate
python lte_emulator.py 310260123456789 0123456789ABCDEF0123456789ABCDEF CDC202D5123E20F62B6D676AC72CB318 --port COM1 --baudrate 19200
```

## Test Vectors

The emulator is verified against the conformance test data in 3GPP TS 35.208:

### Test Set 1

```text
K:     465B5CE8 B199B49F AA5F0A2E E238A6BC
OP:    CDC202D5 123E20F6 2B6D676A C72CB318
OPc:   CD63CB71 954A9F4E 48A5994E 37A02BAF
RAND:  23553CBE 9637A89D 218AE64D AE47BF35
SQN:   FF9BB4D0 B607
AMF:   B9B9
MAC-A: 4A9FFAC3 54DFAFB3
MAC-S: 01CFAF9E C4E871E9
RES:   A54211D5 E3BA50BF
CK:    B40BA9A3 C58B2A05 BBF0D987 B21BF8CB
IK:    F769BCD7 51044604 12767271 1C6D3441
AK:    AA689C64 8370
AK*:   451E8BEC A43B
```

Run `python milenage.py` to reproduce these values, or
`python -m pytest tests/test_milenage.py` from the project root.

## Project Structure

```text
python/
├── common/
│   └── serial_handler.py   # Shared serial / inverse reader code
└── lte/
    ├── __init__.py           # Package initialization
    ├── milenage.py           # MILENAGE authentication algorithm
    ├── usim_filesystem.py    # USIM file system implementation
    ├── lte_emulator.py       # Main LTE emulator
    ├── requirements.txt      # Python dependencies
    └── README.md             # This file
```

## Modules

### milenage.py

Implements the MILENAGE algorithm functions:

- `milenage()`: Main authentication function (f1-f5)
- `milenage_f1_star()`: Re-synchronization MAC (f1*)
- `milenage_f5_star()`: Re-synchronization anonymity key (f5*)
- `generate_opc()`: Generate OPc from OP and K

### usim_filesystem.py

Implements the USIM file system:

- `USIMFileSystem`: File system manager
- `USIMFile`: Individual file representation
- `USIMFileID`: File identifier constants
- `FileType`: File type enumeration
- `AccessCondition`: Access condition constants

### lte_emulator.py

Main emulator class:

- `LTEEmulator`: USIM card emulation
- APDU command processing
- Authentication handling

## Authentication Flow

1. Network sends RAND (16 bytes) and AUTN (16 bytes) to USIM
2. USIM extracts:
   - SQN ⊕ AK from AUTN[0:6]
   - AMF from AUTN[6:8]
   - MAC-A from AUTN[8:16]
3. USIM computes:
   - RES, CK, IK, AK using MILENAGE
   - Expected MAC-A
4. USIM compares received MAC-A with computed MAC-A
5. If valid, USIM returns RES, CK, IK to network

## Security Notes

- Authentication is based on shared secret (K)
- OPc provides operator-specific variation
- SQN provides replay protection
- Separate keys for ciphering (CK) and integrity (IK)

## Differences from GSM SIM

| Feature | GSM SIM | USIM |
| ------- | ------- | ---- |
| Algorithm | COMP128 | MILENAGE |
| Key length | 16 bytes | 16 bytes |
| Operator code | None | OP/OPc |
| Sequence number | None | SQN (6 bytes) |
| Cipher key | Kc (8 bytes) | CK (16 bytes) |
| Integrity key | None | IK (16 bytes) |
| Response | SRES (4 bytes) | RES (8 bytes) |
| Authentication | One-way | Mutual (AKA) |

## Hardware Requirements

For real usage, you need:

- Season type "inverse reader" smart card adapter
- USB-to-serial adapter (if no native serial port)
- Connection to LTE/UMTS test equipment or phone

## License

GPLv3 - See LICENSE file for details.

## Credits

- MILENAGE specification: 3GPP
- Test vectors: 3GPP TS 35.208
- Python implementation: Nsfr750

## References

- 3GPP TS 31.101: <http://www.3gpp.org/ftp/Specs/html-info/31101.htm>
- 3GPP TS 31.102: <http://www.3gpp.org/ftp/Specs/html-info/31102.htm>
- 3GPP TS 35.206: <http://www.3gpp.org/ftp/Specs/html-info/35206.htm>
- 3GPP TS 35.208: <http://www.3gpp.org/ftp/Specs/html-info/35208.htm>

## Security Notice

This software is for educational and testing purposes only. The use of this software may be subject to legal restrictions in your jurisdiction. Always comply with local laws and regulations regarding telecommunications equipment and encryption.

The cryptographic keys and algorithms used in this emulator are the same as those used in real mobile networks. Handle with appropriate care and security measures.
