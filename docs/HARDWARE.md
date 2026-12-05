# Hardware Setup — Season "Inverse Reader"

© Copyright 2024-2026 Nsfr750 - All rights reserved.

Both emulators speak ISO 7816-4 APDUs over a serial port. To make a real
phone talk to the emulated card you need a **Season-type "inverse reader"**
smart card adapter — the classic adapter used by the original DOS tools,
wired so the *PC emulates the card* while the *phone acts as the reader*.

## Concept

```text
 Phone (SIM socket)  <====>  Inverse reader PCB  <====>  PC serial port
   reader role               signal inversion/level         emulator role
```

| Signal | Reader pin | Serial line       | Direction          |
| ------ | ---------- | ----------------- | ------------------ |
| Vcc    | C1         | DTR               | PC -> card (power) |
| RST    | C2         | RTS               | PC -> card (reset) |
| CLK    | C3         | derived / crystal | card slot clock    |
| GND    | C5         | GND               | —                  |
| Vpp    | C6         | (unused / 5V)     | —                  |
| I/O    | C7         | TXD/RXD           | half-duplex data   |

`InverseReader.open()` in `python/common/serial_handler.py` performs the
power-up sequence: DTR on (power), RTS low→high (reset release), even
parity and two stop bits (typical smart card settings).

## Serial settings

- Default baud rate: **9600** (option `--baudrate`)
- 8 data bits, **even parity**, **2 stop bits**
- Some old Motorola phones required non-standard ("odd") baud rates —
  `SerialHandler.STANDARD_BAUDRATES` lists the supported values.

## USB-to-serial adapters

Any USB-RS232 adapter works, but verify it exposes DTR/RTS — the card
power and reset lines depend on them. FTDI-based adapters are the most
reliable.

## Testing without hardware

Use `--test` on either emulator; it prints the key material, runs a
self-check of the authentication algorithm, and skips serial I/O:

```bash
python gsm_emulator.py <IMSI> <Ki> --test
python lte_emulator.py <IMSI> <K> <OP> --test
```

The pytest suite (`tests/`) also runs entirely without hardware.

## Warnings

- Do not connect a real SIM card to the adapter while emulating.
- Mind the voltage: classic SIMs are 5V/3V; USIMs may be 1.8V.
- This software is for education/testing only — see the legal notice in
  the README.
