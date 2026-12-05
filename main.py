"""
GSM / LTE Smart Card Emulator - Unified entry point.

Usage:
    python main.py gsm <IMSI> <Ki> [options]
    python main.py lte <IMSI> <K> <OP> [options]
    python main.py --config emulator.ini

Configuration file (INI format):

    [emulator]
    type = lte                ; gsm | lte
    test = false

    [credentials]
    imsi = 310260123456789
    ki   = 0123...            ; GSM only (16-byte hex)
    k    = 0123...            ; LTE only (16-byte hex)
    op   = CDC2...            ; LTE only (16-byte hex)
    iccid = 8912345678901234567

    [serial]
    port = COM1
    baudrate = 9600

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import argparse
import configparser
import os
import sys

_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
_PYTHON_DIR = os.path.join(_PROJECT_DIR, "python")

for _p in (_PYTHON_DIR, os.path.join(_PYTHON_DIR, "gsm"), os.path.join(_PYTHON_DIR, "lte")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from logger import get_logger
from version import __version__

log = get_logger("main")


def _hex_to_bytes(value: str) -> bytes:
    """Parse a hex string (with optional 0x prefix/spaces) to bytes."""
    value = value.replace(" ", "").replace("0x", "").replace("0X", "")
    return bytes.fromhex(value)


def _vpcd_args(vpcd: bool, vpcd_port: int, vpcd_connect: str) -> list:
    """Build the --vpcd* argument tail shared by both emulators."""
    if not vpcd:
        return []
    args = ["--vpcd", "--vpcd-port", str(vpcd_port)]
    if vpcd_connect:
        args += ["--vpcd-connect", vpcd_connect]
    return args


def run_gsm(
    imsi: str,
    ki: bytes,
    port: str,
    baudrate: int,
    test: bool,
    vpcd: bool = False,
    vpcd_port: int = 35963,
    vpcd_connect: str = "",
) -> int:
    """Run the GSM SIM emulator."""
    sys.argv = (
        [
            "gsm_emulator.py",
            imsi,
            ki.hex().upper(),
            "--port",
            port,
            "--baudrate",
            str(baudrate),
        ]
        + (["--test"] if test else [])
        + _vpcd_args(vpcd, vpcd_port, vpcd_connect)
    )

    import gsm_emulator

    gsm_emulator.main()
    return 0


def run_lte(
    imsi: str,
    k: bytes,
    op: bytes,
    iccid: str,
    port: str,
    baudrate: int,
    test: bool,
    vpcd: bool = False,
    vpcd_port: int = 35963,
    vpcd_connect: str = "",
    top: bytes = None,
) -> int:
    """Run the LTE/UMTS USIM emulator."""
    sys.argv = (
        [
            "lte_emulator.py",
            imsi,
            k.hex().upper(),
            op.hex().upper(),
            "--iccid",
            iccid,
            "--port",
            port,
            "--baudrate",
            str(baudrate),
        ]
        + (["--test"] if test else [])
        + _vpcd_args(vpcd, vpcd_port, vpcd_connect)
        + (["--top", top.hex().upper()] if top else [])
    )

    import lte_emulator

    lte_emulator.main()
    return 0


def run_from_config(path: str) -> int:
    """Run the emulator described by an INI configuration file."""
    cfg = configparser.ConfigParser()
    if not cfg.read(path):
        log.error("Cannot read configuration file: %s", path)
        return 1

    emu_type = cfg.get("emulator", "type", fallback="gsm").lower()
    test = cfg.getboolean("emulator", "test", fallback=False)
    port = cfg.get("serial", "port", fallback="COM1")
    baudrate = cfg.getint("serial", "baudrate", fallback=9600)
    vpcd = cfg.getboolean("vpcd", "enabled", fallback=False)
    vpcd_port = cfg.getint("vpcd", "port", fallback=35963)
    vpcd_connect = cfg.get("vpcd", "connect", fallback="")
    imsi = cfg.get("credentials", "imsi", fallback="")

    if not imsi:
        log.error("Missing 'imsi' in [credentials] section of %s", path)
        return 1

    if emu_type == "gsm":
        ki = _hex_to_bytes(cfg.get("credentials", "ki"))
        return run_gsm(imsi, ki, port, baudrate, test, vpcd, vpcd_port, vpcd_connect)

    if emu_type == "lte":
        k = _hex_to_bytes(cfg.get("credentials", "k"))
        op = _hex_to_bytes(cfg.get("credentials", "op"))
        iccid = cfg.get("credentials", "iccid", fallback="8912345678901234567")
        top_hex = cfg.get("credentials", "top", fallback="")
        top = _hex_to_bytes(top_hex) if top_hex else None
        return run_lte(imsi, k, op, iccid, port, baudrate, test, vpcd, vpcd_port, vpcd_connect, top)

    log.error("Unknown emulator type '%s' (expected 'gsm' or 'lte')", emu_type)
    return 1


def main() -> None:
    parser = argparse.ArgumentParser(
        description="GSM / LTE Smart Card Emulator - unified entry point",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", "-V", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--config", "-c", metavar="FILE", help="run from an INI configuration file")

    sub = parser.add_subparsers(dest="mode")

    g = sub.add_parser("gsm", help="run the GSM SIM emulator")
    g.add_argument("imsi")
    g.add_argument("ki", help="16-byte Ki in hex")
    g.add_argument("--port", "-p", default="COM1")
    g.add_argument("--baudrate", "-b", type=int, default=9600)
    g.add_argument("--test", "-t", action="store_true")
    g.add_argument("--vpcd", action="store_true", help="PC/SC bridge mode (no serial hardware)")
    g.add_argument("--vpcd-port", type=int, default=35963)
    g.add_argument("--vpcd-connect", metavar="HOST:PORT", default="")

    l = sub.add_parser("lte", help="run the LTE/UMTS USIM emulator")
    l.add_argument("imsi")
    l.add_argument("k", help="16-byte K in hex")
    l.add_argument("op", help="16-byte OP in hex")
    l.add_argument("--iccid", default="8912345678901234567")
    l.add_argument("--port", "-p", default="COM1")
    l.add_argument("--baudrate", "-b", type=int, default=9600)
    l.add_argument("--test", "-t", action="store_true")
    l.add_argument("--vpcd", action="store_true", help="PC/SC bridge mode (no serial hardware)")
    l.add_argument("--vpcd-port", type=int, default=35963)
    l.add_argument("--vpcd-connect", metavar="HOST:PORT", default="")
    l.add_argument("--top", help="32-byte TUAK TOP in hex (enables TUAK instead of MILENAGE)")

    args = parser.parse_args()

    if args.config:
        sys.exit(run_from_config(args.config))

    if args.mode == "gsm":
        log.info(
            "Starting GSM emulator (IMSI=%s, port=%s @ %d)", args.imsi, args.port, args.baudrate
        )
        sys.exit(
            run_gsm(
                args.imsi,
                _hex_to_bytes(args.ki),
                args.port,
                args.baudrate,
                args.test,
                args.vpcd,
                args.vpcd_port,
                args.vpcd_connect,
            )
        )

    if args.mode == "lte":
        log.info(
            "Starting LTE emulator (IMSI=%s, port=%s @ %d)", args.imsi, args.port, args.baudrate
        )
        sys.exit(
            run_lte(
                args.imsi,
                _hex_to_bytes(args.k),
                _hex_to_bytes(args.op),
                args.iccid,
                args.port,
                args.baudrate,
                args.test,
                args.vpcd,
                args.vpcd_port,
                args.vpcd_connect,
                _hex_to_bytes(args.top) if args.top else None,
            )
        )

    parser.print_help()


if __name__ == "__main__":
    main()
