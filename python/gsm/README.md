# GSM Smart Card Emulator - Python Version

Python implementation of the original DOS GSM smart card emulator.

© Copyright 2024-2026 Nsfr750 - All rights reserved.

## Description

This emulator implements a GSM SIM card using the COMP128 A3/A8 authentication algorithm. It is designed to work with a Season type "inverse reader" smart card adapter connected to a serial port.

The COMP128 implementation is based on the reference from [REF](http://www.scard.org/gsm/a3a8.txt)

## Features

- COMP128 A3/A8 authentication algorithm (v1, v2 and v3 variants)
- Serial port communication with inverse reader support
- ISO 7816-4 APDU command processing
- Cross-platform compatibility (Windows, Linux, macOS)

## Requirements

- Python 3.7+
- pyserial library

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
python gsm_emulator.py <IMSI> <Ki>
```

### Examples

```bash
# Using COM1 (default)
python gsm_emulator.py 0x082620103048571130 0x0123456789ABCDEF0123456789ABCDEF

# Using different serial port
python gsm_emulator.py 082620103048571130 0123456789ABCDEF0123456789ABCDEF --port COM3

# Using different baud rate
python gsm_emulator.py 082620103048571130 0123456789ABCDEF0123456789ABCDEF --port COM1 --baudrate 19200

# Test mode (no hardware required)
python gsm_emulator.py 082620103048571130 0123456789ABCDEF0123456789ABCDEF --test
```

## Arguments

- `IMSI`: International Mobile Subscriber Identity (hex string)
- `Ki`: 16-byte authentication key (hex string)
- `--port, -p`: Serial port (default: COM1)
- `--baudrate, -b`: Baud rate (default: 9600)
- `--test, -t`: Run in test mode without hardware

## Available Serial Ports

To list available serial ports:

```python
from serial_handler import SerialHandler
print(SerialHandler.list_ports())
```

## Project Structure

```text
python/
├── common/
│   └── serial_handler.py  # Shared serial / inverse reader code
└── gsm/
    ├── __init__.py        # Package initialization
    ├── comp128.py         # COMP128 v1/v2/v3 A3/A8 authentication
    ├── gsm_emulator.py    # Main emulator
    ├── requirements.txt   # Python dependencies
    └── README.md          # This file
```

## Original DOS Version

This Python version is based on the original DOS application by CCC hackers, designed for Motorola telephones requiring odd baud rates. The original code compiled with Turbo C 2.0.

## License

GPLv3 - See LICENSE file for details.

## Credits

- Original DOS implementation: CCC hackers
- COMP128 reference: [REF](http://www.scard.org/gsm/a3a8.txt)
- Python implementation: Nsfr750

## Security Notice

This software is for educational and testing purposes only. The use of this software may be subject to legal restrictions in your jurisdiction. Always comply with local laws and regulations regarding telecommunications equipment.
