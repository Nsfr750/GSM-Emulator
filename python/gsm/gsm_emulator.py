"""
GSM Smart Card Emulator

Python implementation of the original DOS GSM_EMU.C application.
Emulates a GSM SIM card using COMP128 A3/A8 authentication.

Usage:
    python gsm_emulator.py <IMSI> <Ki> [options]

Example:
    python gsm_emulator.py 0x082620103048571130 0x0123456789ABCDEF0123456789ABCDEF

This software requires a Season type "inverse reader" smart card adapter
connected to a serial port.

Based on the original DOS version by CCC hackers.
COMP128 implementation from http://www.scard.org/gsm/a3a8.txt

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import sys
import os
import argparse
import signal
import time
from typing import Optional, Tuple

# Allow running both as a package member and as a standalone script
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from comp128 import comp128, hex_to_bytes, bytes_to_hex
from common.serial_handler import SerialHandler, InverseReader


# Smart card APDU commands
class APDUCommands:
    """ISO 7816-4 APDU command constants."""

    SELECT = 0xA4
    READ_BINARY = 0xB0
    UPDATE_BINARY = 0xD6
    READ_RECORD = 0xB2
    UPDATE_RECORD = 0xDC
    VERIFY = 0x20
    GET_RESPONSE = 0xC0
    INTERNAL_AUTHENTICATE = 0x88


# GSM SIM file identifiers (GSM 11.11)
class SIMFiles:
    """GSM SIM file identifiers."""

    MF = 0x3F00
    DF_GSM = 0x7F20
    DF_TELECOM = 0x7F10
    EF_ICCID = 0x2FE2
    EF_LP = 0x6F05
    EF_IMSI = 0x6F07
    EF_KC = 0x6F20
    EF_PLMNSEL = 0x6F30
    EF_HPLMN = 0x6F31
    EF_ACMMAX = 0x6F37
    EF_SST = 0x6F38
    EF_ACM = 0x6F39
    EF_ADN = 0x6F3A
    EF_FDN = 0x6F3B
    EF_SMS = 0x6F3C
    EF_CCP = 0x6F3D
    EF_GID1 = 0x6F3E
    EF_GID2 = 0x6F3F
    EF_MSISDN = 0x6F40
    EF_PUCT = 0x6F41
    EF_SMSP = 0x6F42
    EF_SMSS = 0x6F43
    EF_CBMI = 0x6F45
    EF_SPN = 0x6F46
    EF_EXT1 = 0x6F4A
    EF_BCCH = 0x6F74
    EF_ACC = 0x6F78
    EF_FPLMN = 0x6F7B
    EF_LOCI = 0x6F7E
    EF_AD = 0x6FAD
    EF_PHASE = 0x6FAE


class GSMEmulator:
    """
    GSM Smart Card Emulator.

    Emulates a GSM SIM card behavior including:
    - APDU command processing
    - COMP128 A3/A8 authentication
    - File system operations
    """

    # Status words
    SW_OK = 0x9000
    SW_UNKNOWN_CLA = 0x6E00
    SW_UNKNOWN_INS = 0x6D00
    SW_WRONG_LENGTH = 0x6700
    SW_SECURITY_STATUS = 0x6982
    SW_AUTH_FAILED = 0x9804
    SW_FILE_NOT_FOUND = 0x6A82
    SW_FUNC_NOT_SUPPORTED = 0x6A81
    SW_RECORD_NOT_FOUND = 0x6A83

    # Answer To Reset reported in PC/SC bridge mode (T=0 SIM card)
    ATR = bytes.fromhex("3B9F95801FC78031E073FE211B66D00000004B0F00")

    def __init__(self, imsi: str, ki: bytes, serial_port: str = "COM1", baudrate: int = 9600):
        """
        Initialize GSM emulator.

        Args:
            imsi: International Mobile Subscriber Identity
            ki: 16-byte authentication key
            serial_port: Serial port for inverse reader
            baudrate: Communication speed
        """
        self.imsi = imsi
        self.ki = ki

        if len(ki) != 16:
            raise ValueError("Ki must be 16 bytes")

        self._serial_handler = SerialHandler()
        self._inverse_reader = InverseReader(self._serial_handler)
        self._port = serial_port
        self._baudrate = baudrate

        # State
        self._running = False
        self._current_df = SIMFiles.MF
        self._current_ef: Optional[int] = None
        self._authenticated = False
        self._kc: Optional[bytes] = None
        self._sres: Optional[bytes] = None
        self._rand: Optional[bytes] = None

        # SIM file system: transparent EFs and record-based EFs (GSM 11.11)
        self._files: dict = {}
        self._record_files: dict = {}
        self._init_file_system()

    def _init_file_system(self) -> None:
        """Initialize SIM file system (standard GSM 11.11 files)."""
        # Convert IMSI string to BCD
        imsi_bcd = self._imsi_to_bcd(self.imsi)

        # --- Transparent EFs under DF_GSM ---
        self._files[SIMFiles.EF_IMSI] = bytes([len(imsi_bcd)]) + imsi_bcd
        self._files[SIMFiles.EF_LP] = bytes([0xFF])  # Language preference
        self._files[SIMFiles.EF_KC] = bytes(9)  # 8B Kc + 1B seq
        self._files[SIMFiles.EF_PLMNSEL] = bytes([0xFF] * 24)  # PLMN selector
        self._files[SIMFiles.EF_HPLMN] = bytes([0x01])  # HPLMN period (min)
        self._files[SIMFiles.EF_ACMMAX] = bytes([0x00, 0x00, 0x00])  # ACM max
        self._files[SIMFiles.EF_SST] = bytes([0xFF, 0xFF, 0xFF, 0xFF])  # SIM service table
        self._files[SIMFiles.EF_ACM] = bytes([0x00, 0x00, 0x00])  # ACM counter
        self._files[SIMFiles.EF_GID1] = bytes(20)  # Group ID 1
        self._files[SIMFiles.EF_GID2] = bytes(20)  # Group ID 2
        self._files[SIMFiles.EF_PUCT] = bytes([0x00] * 5)  # Price/unit table
        self._files[SIMFiles.EF_CBMI] = bytes([0xFF] * 4)  # Cell broadcast IDs
        self._files[SIMFiles.EF_SPN] = bytes(17)  # Service provider name
        self._files[SIMFiles.EF_BCCH] = bytes([0xFF] * 16)  # BCCH channels
        self._files[SIMFiles.EF_ACC] = bytes([0x00, 0x40])  # Access class
        self._files[SIMFiles.EF_FPLMN] = bytes([0xFF] * 12)  # Forbidden PLMNs
        self._files[SIMFiles.EF_LOCI] = bytes([0xFF] * 11)  # Location info
        self._files[SIMFiles.EF_AD] = bytes([0x00, 0x00, 0x00])  # Admin data
        self._files[SIMFiles.EF_PHASE] = bytes([0x02])  # Phase 2

        # EF_ICCID lives under MF
        self._files[SIMFiles.EF_ICCID] = bytes([0x98] * 10)

        # --- Record-based EFs (linear fixed) ---
        self._record_files[SIMFiles.EF_ADN] = [bytes(28) for _ in range(10)]  # ADN
        self._record_files[SIMFiles.EF_FDN] = [bytes(28) for _ in range(5)]  # FDN
        self._record_files[SIMFiles.EF_SMS] = [bytes(176) for _ in range(10)]  # SMS
        self._record_files[SIMFiles.EF_CCP] = [bytes(14) for _ in range(5)]  # CCP
        self._record_files[SIMFiles.EF_MSISDN] = [bytes(28) for _ in range(2)]  # MSISDN
        self._record_files[SIMFiles.EF_SMSP] = [bytes(28) for _ in range(2)]  # SMS params
        self._record_files[SIMFiles.EF_SMSS] = [bytes(12)]  # SMS status
        self._record_files[SIMFiles.EF_EXT1] = [bytes(13) for _ in range(5)]  # EXT1

    def _imsi_to_bcd(self, imsi: str) -> bytes:
        """Convert IMSI string to BCD format."""
        # Remove prefix if present
        imsi = imsi.replace("0x", "").strip()

        # Pad with F if odd length
        if len(imsi) % 2:
            imsi += "F"

        # Convert to BCD
        bcd = bytearray()
        for i in range(0, len(imsi), 2):
            # Swap nibbles for each byte
            high = int(imsi[i + 1], 16)
            low = int(imsi[i], 16)
            bcd.append((high << 4) | low)

        return bytes(bcd)

    def start(self) -> bool:
        """Start the GSM emulator."""
        print(f"Opening inverse reader on {self._port} at {self._baudrate} baud...")

        if not self._inverse_reader.open(self._port, self._baudrate):
            print("Failed to open serial port!")
            return False

        print("Inverse reader connected.")
        print(f"IMSI: {self.imsi}")
        print(f"Ki: {bytes_to_hex(self.ki)}")
        print("Waiting for commands...")

        self._running = True
        return True

    def stop(self) -> None:
        """Stop the GSM emulator."""
        self._running = False
        self._inverse_reader.close()
        print("Emulator stopped.")

    def run(self) -> None:
        """Main processing loop."""
        apdu_buffer = bytearray()

        while self._running:
            byte = self._serial_handler.read(timeout=0.1)

            if byte < 0:
                continue

            apdu_buffer.append(byte)

            # Check if we have a complete APDU
            if len(apdu_buffer) >= 5:
                result = self._process_apdu(bytes(apdu_buffer))
                if result is not None:
                    # Send response
                    response, sw = result
                    if response:
                        self._serial_handler.write_bytes(response)
                    # Send status word
                    self._serial_handler.write((sw >> 8) & 0xFF)
                    self._serial_handler.write(sw & 0xFF)
                    apdu_buffer.clear()

    # ------------------------------------------------------- vpcd bridge
    def get_atr(self) -> bytes:
        """Return the Answer To Reset (used by the PC/SC bridge)."""
        return self.ATR

    def handle_apdu(self, apdu: bytes) -> bytes:
        """Process a complete C-APDU and return the full R-APDU."""
        result = self._process_apdu(apdu)
        if result is None:
            return self.SW_WRONG_LENGTH.to_bytes(2, "big")
        response, sw = result
        return (response or b"") + sw.to_bytes(2, "big")

    def power_on(self) -> None:
        """Virtual card powered on (PC/SC bridge)."""
        self.reset()

    def power_off(self) -> None:
        """Virtual card powered off (PC/SC bridge)."""

    def reset(self) -> None:
        """Reset card state (PC/SC bridge)."""
        self._current_df = SIMFiles.MF
        self._current_ef = None
        self._authenticated = False
        self._sres = None
        self._kc = None
        self._rand = None

    def _process_apdu(self, apdu: bytes) -> Optional[Tuple[Optional[bytes], int]]:
        """Process APDU command."""
        if len(apdu) < 4:
            return None

        cla = apdu[0]
        ins = apdu[1]
        p1 = apdu[2]
        p2 = apdu[3]

        # Check CLA
        if cla != 0x00 and cla != 0xA0:
            return (None, self.SW_UNKNOWN_CLA)

        # Process command
        if ins == APDUCommands.SELECT:
            return self._cmd_select(p1, p2, apdu[5:] if len(apdu) > 5 else b"")

        elif ins == APDUCommands.READ_BINARY:
            return self._cmd_read_binary(p1, p2, apdu[4] if len(apdu) > 4 else 0)

        elif ins == APDUCommands.INTERNAL_AUTHENTICATE:
            return self._cmd_internal_auth(p1, p2, apdu[5:] if len(apdu) > 5 else b"")

        elif ins == APDUCommands.READ_RECORD:
            return self._cmd_read_record(p1, p2, apdu[4] if len(apdu) > 4 else 0)

        elif ins == APDUCommands.UPDATE_RECORD:
            return self._cmd_update_record(p1, p2, apdu[5 : 5 + apdu[4]] if len(apdu) > 4 else b"")

        elif ins == APDUCommands.GET_RESPONSE:
            return self._cmd_get_response(p1, p2, apdu[4] if len(apdu) > 4 else 0)

        else:
            return (None, self.SW_UNKNOWN_INS)

    def _cmd_select(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """Handle SELECT command."""
        if len(data) < 2:
            return (None, self.SW_WRONG_LENGTH)

        # File ID from data
        fid = (data[0] << 8) | data[1]

        if fid == SIMFiles.DF_GSM or fid == SIMFiles.MF:
            self._current_df = fid
            return (None, self.SW_OK)

        # Check if file exists (transparent or record-based)
        if fid in self._files or fid in self._record_files:
            self._current_ef = fid
            return (None, self.SW_OK)

        return (None, self.SW_FILE_NOT_FOUND)

    def _cmd_read_binary(self, p1: int, p2: int, length: int) -> Tuple[Optional[bytes], int]:
        """Handle READ BINARY command."""
        if self._current_ef is None:
            return (None, self.SW_SECURITY_STATUS)

        if self._current_ef not in self._files:
            return (None, self.SW_FILE_NOT_FOUND)

        offset = (p1 << 8) | p2
        data = self._files[self._current_ef]

        if offset + length > len(data):
            return (None, self.SW_WRONG_LENGTH)

        return (data[offset : offset + length], self.SW_OK)

    def _cmd_internal_auth(self, p1: int, p2: int, rand: bytes) -> Tuple[Optional[bytes], int]:
        """Handle INTERNAL AUTHENTICATE (A3/A8) command."""
        if len(rand) != 16:
            return (None, self.SW_WRONG_LENGTH)

        # Store RAND for response
        self._rand = rand

        # Perform COMP128
        self._sres, self._kc = comp128(self.ki, rand)
        self._authenticated = True

        # Store Kc into EF_Kc (8 bytes Kc + 1 byte key sequence number)
        self._files[SIMFiles.EF_KC] = self._kc + bytes([0x01])

        # Response is SRES + Kc (12 bytes total, but we return 4 for SRES)
        # Actual response is obtained via GET_RESPONSE
        return (None, 0x9F0C)  # 12 bytes response available

    def _cmd_get_response(self, p1: int, p2: int, length: int) -> Tuple[Optional[bytes], int]:
        """Handle GET RESPONSE command."""
        if self._sres is None or self._kc is None:
            return (None, self.SW_AUTH_FAILED)

        # Return SRES + Kc
        response = self._sres + self._kc

        if length > len(response):
            length = len(response)

        return (response[:length], self.SW_OK)

    def _cmd_read_record(self, p1: int, p2: int, length: int) -> Tuple[Optional[bytes], int]:
        """Handle READ RECORD command (mode 04 = absolute)."""
        if self._current_ef is None or self._current_ef not in self._record_files:
            return (None, self.SW_FILE_NOT_FOUND)

        mode = p2 & 0x07
        if mode != 0x04:
            return (None, self.SW_FUNC_NOT_SUPPORTED)

        records = self._record_files[self._current_ef]
        if p1 < 1 or p1 > len(records):
            return (None, self.SW_RECORD_NOT_FOUND)

        return (records[p1 - 1][:length] if length else records[p1 - 1], self.SW_OK)

    def _cmd_update_record(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """Handle UPDATE RECORD command (mode 04 = absolute)."""
        if self._current_ef is None or self._current_ef not in self._record_files:
            return (None, self.SW_FILE_NOT_FOUND)

        mode = p2 & 0x07
        if mode != 0x04:
            return (None, self.SW_FUNC_NOT_SUPPORTED)

        records = self._record_files[self._current_ef]
        if p1 < 1 or p1 > len(records):
            return (None, self.SW_RECORD_NOT_FOUND)

        record_size = len(records[p1 - 1])
        if len(data) > record_size:
            return (None, self.SW_WRONG_LENGTH)

        records[p1 - 1] = data.ljust(record_size, b"\x00")
        return (None, self.SW_OK)


def parse_imsi(imsi_str: str) -> str:
    """Parse IMSI from command line argument."""
    # Remove 0x prefix if present
    imsi_str = imsi_str.strip().replace("0x", "").replace("0X", "")
    return imsi_str


def parse_ki(ki_str: str) -> bytes:
    """Parse Ki from command line argument."""
    return hex_to_bytes(ki_str)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="GSM Smart Card Emulator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    %(prog)s 0x082620103048571130 0x0123456789ABCDEF0123456789ABCDEF
    %(prog)s 082620103048571130 0123456789ABCDEF0123456789ABCDEF --port COM3
        """,
    )

    parser.add_argument("imsi", help="IMSI (International Mobile Subscriber Identity)")
    parser.add_argument("ki", help="Ki (16-byte authentication key in hex)")
    parser.add_argument("--port", "-p", default="COM1", help="Serial port (default: COM1)")
    parser.add_argument(
        "--baudrate", "-b", type=int, default=9600, help="Baud rate (default: 9600)"
    )
    parser.add_argument(
        "--test", "-t", action="store_true", help="Run in test mode (no serial port required)"
    )
    parser.add_argument(
        "--vpcd",
        action="store_true",
        help="PC/SC bridge mode: serve the emulated card over TCP "
        "(vpcd protocol, no serial hardware needed)",
    )
    parser.add_argument(
        "--vpcd-port",
        type=int,
        default=35963,
        help="TCP port for vpcd bridge (default: 35963)",
    )
    parser.add_argument(
        "--vpcd-connect",
        metavar="HOST:PORT",
        help="Connect to a listening vpcd driver instead of listening " "(Windows BixVReader mode)",
    )

    args = parser.parse_args()

    # Parse arguments
    try:
        imsi = parse_imsi(args.imsi)
        ki = parse_ki(args.ki)
    except ValueError as e:
        print(f"Error parsing arguments: {e}")
        sys.exit(1)

    # Test mode
    if args.test:
        print("Running in test mode...")
        print(f"IMSI: {imsi}")
        print(f"Ki: {bytes_to_hex(ki)}")

        # Test COMP128
        test_rand = bytes(
            [
                0x00,
                0x01,
                0x02,
                0x03,
                0x04,
                0x05,
                0x06,
                0x07,
                0x08,
                0x09,
                0x0A,
                0x0B,
                0x0C,
                0x0D,
                0x0E,
                0x0F,
            ]
        )
        sres, kc = comp128(ki, test_rand)
        print(f"Test RAND: {bytes_to_hex(test_rand)}")
        print(f"SRES: {bytes_to_hex(sres)}")
        print(f"Kc: {bytes_to_hex(kc)}")
        return

    # Create and start emulator
    try:
        emulator = GSMEmulator(imsi, ki, args.port, args.baudrate)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    # Setup signal handler
    def signal_handler(sig, frame):
        print("\nShutting down...")
        emulator.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    # PC/SC bridge mode (vpcd protocol over TCP, no serial hardware)
    if args.vpcd:
        from common.vpcd_server import run_vpcd

        connect_to = None
        if args.vpcd_connect:
            host, _, port_str = args.vpcd_connect.partition(":")
            connect_to = (host, int(port_str) if port_str else 35963)
        print(f"IMSI: {imsi}")
        print(f"Ki: {bytes_to_hex(ki)}")
        sys.exit(0 if run_vpcd(emulator, args.vpcd_port, connect_to) else 1)

    # Start emulator
    if not emulator.start():
        sys.exit(1)

    try:
        emulator.run()
    except KeyboardInterrupt:
        pass
    finally:
        emulator.stop()


if __name__ == "__main__":
    main()
