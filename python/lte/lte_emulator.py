"""
LTE/UMTS USIM Smart Card Emulator

Python implementation of a USIM (Universal Subscriber Identity Module) card emulator
for LTE/4G networks. Uses MILENAGE authentication algorithm as defined in 3GPP.

Features:
- MILENAGE AKA authentication (f1-f5, f1*, f5*)
- Full USIM file system (3GPP TS 31.102)
- EPS (Evolved Packet System) location management
- NAS Security Context
- ISIM support for IMS services

Usage:
    python lte_emulator.py <IMSI> <K> <OP> [options]

Example:
    python lte_emulator.py 310260123456789 0123456789ABCDEF0123456789ABCDEF CDC202D5123E20F62B6D676AC72CB318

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

from milenage import (
    milenage,
    milenage_f1_star,
    milenage_f5_star,
    generate_opc,
    hex_to_bytes,
    bytes_to_hex,
)
from usim_filesystem import USIMFileSystem, USIMFileID
from sqn_window import SqnWindow
from fiveg_aka import derive_ck_ik_prime, derive_res_star
from tuak import TUAK
from common.serial_handler import SerialHandler, InverseReader


# USIM APDU Commands (3GPP TS 31.101)
class USIMCommands:
    """USIM APDU command constants."""

    SELECT = 0xA4
    STATUS = 0xF2
    READ_BINARY = 0xB0
    UPDATE_BINARY = 0xD6
    READ_RECORD = 0xB2
    UPDATE_RECORD = 0xDC
    SEARCH_RECORD = 0xA2
    INCREASE = 0x32
    VERIFY_PIN = 0x20
    CHANGE_PIN = 0x24
    DISABLE_PIN = 0x26
    ENABLE_PIN = 0x28
    UNBLOCK_PIN = 0x2C
    DEACTIVATE_FILE = 0x04
    ACTIVATE_FILE = 0x44
    AUTHENTICATE = 0x88
    GET_CHALLENGE = 0x84
    TERMINAL_PROFILE = 0x10
    ENVELOPE = 0xC2
    FETCH = 0x12
    TERMINAL_RESPONSE = 0x14
    MANAGE_CHANNEL = 0x70
    RETRIEVE_DATA = 0xCB
    SET_DATA = 0xDB


# Authentication contexts
class AuthContext:
    """Authentication context types."""

    GSM_SECURITY = 0x00
    G_3G_SECURITY = 0x01
    VGCS_VBS_SECURITY = 0x02
    GSM_SECURITY_II = 0x03
    G_3G_SECURITY_II = 0x04


class LTEEmulator:
    """
    LTE/UMTS USIM Smart Card Emulator.

    Emulates a USIM card for LTE/4G networks including:
    - MILENAGE AKA authentication
    - USIM file system
    - EPS location services
    - ISIM for IMS
    """

    # Status words
    SW_OK = 0x9000
    SW_PIN_REQUIRED = 0x9804
    SW_AUTH_FAILED = 0x9862
    SW_FILE_NOT_FOUND = 0x6A82
    SW_INS_NOT_SUPPORTED = 0x6D00
    SW_WRONG_LENGTH = 0x6700
    SW_SECURITY_STATUS = 0x6982
    SW_COND_NOT_SATISFIED = 0x6985
    SW_CMD_NOT_ALLOWED = 0x6986
    SW_WRONG_DATA = 0x6A80
    SW_FUNC_NOT_SUPPORTED = 0x6A81
    SW_RECORD_NOT_FOUND = 0x6A83
    SW_FILE_FULL = 0x6A84
    SW_INCORRECT_P1P2 = 0x6A86
    SW_REF_DATA_NOT_FOUND = 0x6A88
    SW_APP_TEMP_BLOCKED = 0x6A89
    SW_SEQ_COUNTER_ERROR = 0x9863
    SW_AUTH_SYNC_ERROR = 0x9864
    SW_MORE_DATA = 0x6310
    SW_WARNING = 0x6200

    # Answer To Reset reported in PC/SC bridge mode (USIM, T=0)
    ATR = bytes.fromhex("3B9F96801FC78031E073FE211B66D00101074B0F01")

    def __init__(
        self,
        imsi: str,
        k: bytes,
        op: bytes,
        iccid: str = "8912345678901234567",
        serial_port: str = "COM1",
        baudrate: int = 9600,
        top: Optional[bytes] = None,
    ):
        """
        Initialize LTE/USIM emulator.

        Args:
            imsi: International Mobile Subscriber Identity
            k: 16-byte subscriber key
            op: 16-byte operator code
            iccid: Integrated Circuit Card Identifier
            serial_port: Serial port for inverse reader
            baudrate: Communication speed
            top: 32-byte TUAK operator variant — if given, TUAK
                (TS 35.231) is used instead of MILENAGE
        """
        self.imsi = imsi
        self.k = k
        self.op = op
        self.opc = generate_opc(op, k)
        self.top = top
        self._tuak = TUAK(top) if top is not None else None

        if len(k) != 16:
            raise ValueError("K must be 16 bytes")
        if len(op) != 16:
            raise ValueError("OP must be 16 bytes")
        if top is not None and len(top) != 32:
            raise ValueError("TOP must be 32 bytes")

        self._serial_handler = SerialHandler()
        self._inverse_reader = InverseReader(self._serial_handler)
        self._port = serial_port
        self._baudrate = baudrate

        # Initialize USIM file system
        self._iccid = iccid
        self._fs = USIMFileSystem(imsi, iccid)

        # State
        self._running = False
        self._pin_verified = True  # Simplified: PIN always verified
        self._pin2_verified = False
        self._adm_verified = False
        self._sqn_window = SqnWindow()

        # Authentication state
        self._last_rand: Optional[bytes] = None
        self._last_sqn: Optional[bytes] = None
        self._last_amf: Optional[bytes] = None
        self._last_res: Optional[bytes] = None
        self._last_ck: Optional[bytes] = None
        self._last_ik: Optional[bytes] = None
        self._last_ak: Optional[bytes] = None
        self._last_mac_a: Optional[bytes] = None

        # Channel management
        self._logical_channels: list = [True]  # Channel 0 is basic, always open
        self._current_channel = 0

        # OTA / CAT state
        self._terminal_profile: Optional[bytes] = None
        self._pending_proactive: Optional[bytes] = None
        self._last_envelope: Optional[bytes] = None

    def start(self) -> bool:
        """Start the LTE emulator."""
        print(f"Opening inverse reader on {self._port} at {self._baudrate} baud...")

        if not self._inverse_reader.open(self._port, self._baudrate):
            print("Failed to open serial port!")
            return False

        print("Inverse reader connected.")
        print(f"IMSI: {self.imsi}")
        print(f"K:    {bytes_to_hex(self.k)}")
        print(f"OP:   {bytes_to_hex(self.op)}")
        print(f"OPc:  {bytes_to_hex(self.opc)}")
        print("Waiting for USIM commands...")

        self._running = True
        return True

    def stop(self) -> None:
        """Stop the LTE emulator."""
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

            # Check for complete APDU
            if len(apdu_buffer) >= 5:
                # Parse APDU structure
                result = self._process_apdu(bytes(apdu_buffer))
                if result is not None:
                    response, sw = result

                    # Send response data if any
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
        self._fs = USIMFileSystem(self.imsi, self._iccid)
        self._pin_verified = True
        self._pin2_verified = False
        self._adm_verified = False
        self._sqn_window.reset()
        self._last_rand = None
        self._last_sqn = None
        self._last_amf = None
        self._logical_channels = [True]
        self._current_channel = 0
        self._terminal_profile = None
        self._pending_proactive = None
        self._last_envelope = None

    def _process_apdu(self, apdu: bytes) -> Optional[Tuple[Optional[bytes], int]]:
        """Process USIM APDU command."""
        if len(apdu) < 5:
            return None

        cla = apdu[0]
        ins = apdu[1]
        p1 = apdu[2]
        p2 = apdu[3]
        lc = apdu[4]  # Length of command data

        # Check CLA: 0x00-0x0F basic/logical channel, 0x80 for CAT commands
        if cla not in (0x00, 0x04, 0x0C, 0x80):
            if cla & 0xFC != 0x00:
                return (None, self.SW_CMD_NOT_ALLOWED)

        # Extract command data if present
        data = b""
        if lc > 0 and len(apdu) >= 5 + lc:
            data = apdu[5 : 5 + lc]

        # Process based on INS
        if ins == USIMCommands.SELECT:
            return self._cmd_select(p1, p2, data)

        elif ins == USIMCommands.READ_BINARY:
            return self._cmd_read_binary(p1, p2, data, lc)

        elif ins == USIMCommands.UPDATE_BINARY:
            return self._cmd_update_binary(p1, p2, data)

        elif ins == USIMCommands.READ_RECORD:
            return self._cmd_read_record(p1, p2, data, lc)

        elif ins == USIMCommands.VERIFY_PIN:
            return self._cmd_verify_pin(p1, p2, data)

        elif ins == USIMCommands.AUTHENTICATE:
            return self._cmd_authenticate(p1, p2, data)

        elif ins == USIMCommands.STATUS:
            return self._cmd_status(p1, p2, lc)

        elif ins == USIMCommands.MANAGE_CHANNEL:
            return self._cmd_manage_channel(p1, p2, data)

        elif ins == USIMCommands.TERMINAL_PROFILE:
            return self._cmd_terminal_profile(p1, p2, data)

        elif ins == USIMCommands.ENVELOPE:
            return self._cmd_envelope(p1, p2, data)

        elif ins == USIMCommands.FETCH:
            return self._cmd_fetch(p1, p2, lc)

        elif ins == USIMCommands.TERMINAL_RESPONSE:
            return self._cmd_terminal_response(p1, p2, data)

        elif ins == USIMCommands.GET_CHALLENGE:
            return self._cmd_get_challenge(lc)

        else:
            return (None, self.SW_INS_NOT_SUPPORTED)

    # ------------------------------------------------------- OTA / CAT

    def _cmd_terminal_profile(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """
        Handle TERMINAL PROFILE (ETS 102 223 / CAT activation).

        Stores the ME's CAT capability profile; required before any
        proactive command or OTA envelope processing.
        """
        if not data:
            return (None, self.SW_WRONG_LENGTH)
        self._terminal_profile = data
        return (None, self.SW_OK)

    def _cmd_envelope(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """
        Handle ENVELOPE (OTA data download, TS 31.115 / TS 31.116).

        Supports:
        - SMS-PP Data Download (tag 'D1'): secured packet -> OTA response '91XX'
          or direct ack; commands destined for the card are queued for FETCH.
        - Cell Broadcast / Menu Selection / Call Control envelopes: acked.

        For SMS-PP we return a proactive-command-available status '91xx' if a
        proactive command is queued, otherwise SW 9000.
        """
        if not data or data[0] not in (0xD1, 0xD0, 0xD3, 0xD4, 0xD7):
            return (None, self.SW_WRONG_DATA)

        tag = data[0]
        if tag == 0xD1:  # SMS-PP Data Download
            return self._ota_sms_pp(data)
        if tag == 0xD3:  # Menu Selection -> proactive command may be pending
            return self._proactive_status()
        # Other envelopes (Cell Broadcast D4, USSD D7, ...) acknowledged
        return self._proactive_status()

    def _proactive_status(self) -> Tuple[Optional[bytes], int]:
        """Return '91XX' if a proactive command is pending, else '9000'."""
        if self._pending_proactive is not None:
            n = len(self._pending_proactive)
            return (None, 0x9100 | min(n, 0x7F))
        return (None, self.SW_OK)

    def _ota_sms_pp(self, data: bytes) -> Tuple[Optional[bytes], int]:
        """
        Process an SMS-PP Data Download envelope (TS 31.115).

        Minimal OTA support: the envelope payload is stored in the OTA
        buffer; if a proactive command is pending the ME is notified via
        '91XX'. A real secured-packet deciphering (KIC/KID per 03.48) is
        out of scope — the payload is exposed for inspection/testing.
        """
        self._last_envelope = data
        return self._proactive_status()

    def _cmd_fetch(self, p1: int, p2: int, le: int) -> Tuple[Optional[bytes], int]:
        """Handle FETCH — return the pending proactive command."""
        if self._pending_proactive is None:
            return (None, self.SW_COND_NOT_SATISFIED)
        cmd = self._pending_proactive
        return (cmd, self.SW_OK)

    def _cmd_terminal_response(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """Handle TERMINAL RESPONSE — consume the pending proactive command."""
        if self._pending_proactive is None:
            return (None, self.SW_COND_NOT_SATISFIED)
        self._pending_proactive = None
        return (None, self.SW_OK)

    def queue_proactive_command(self, cmd: bytes) -> None:
        """Queue a proactive command for FETCH (testing/OTA simulation)."""
        self._pending_proactive = cmd

    def _cmd_get_challenge(self, le: int) -> Tuple[Optional[bytes], int]:
        """Handle GET CHALLENGE — return a random challenge."""
        import secrets

        n = le if le > 0 else 8
        return (secrets.token_bytes(n), self.SW_OK)

    def _cmd_select(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """Handle SELECT command (3GPP TS 31.101)."""
        if p1 == 0x04:  # Select by name (AID)
            if len(data) >= 5:
                if self._fs.select_aid(data):
                    if self._fs.in_isim:
                        return (self._build_isim_fci(), self.SW_OK)
                    return (self._build_usim_fci(), self.SW_OK)
            return (None, self.SW_FILE_NOT_FOUND)

        elif p1 == 0x00:  # Select by FID
            if len(data) < 2:
                return (None, self.SW_WRONG_LENGTH)

            fid = (data[0] << 8) | data[1]

            if self._fs.select_file(fid):
                file_info = self._fs.get_file(fid)
                if file_info:
                    fci = self._build_fci(file_info)
                    return (fci, self.SW_OK)
                # DF selected (MF, DF_USIM, ...) — not an EF in the file map
                return (self._build_df_fci(fid), self.SW_OK)

            return (None, self.SW_FILE_NOT_FOUND)

        return (None, self.SW_INCORRECT_P1P2)

    def _cmd_read_binary(
        self, p1: int, p2: int, data: bytes, le: int
    ) -> Tuple[Optional[bytes], int]:
        """Handle READ BINARY command."""
        if not self._pin_verified:
            return (None, self.SW_PIN_REQUIRED)

        offset = (p1 << 8) | p2

        # Check if file is selected
        current_file = self._fs.get_current_ef()
        if current_file is None:
            return (None, self.SW_CMD_NOT_ALLOWED)

        try:
            file_data = current_file.read(offset, le if le > 0 else None)
            return (file_data, self.SW_OK)
        except ValueError as e:
            return (None, self.SW_COND_NOT_SATISFIED)

    def _cmd_update_binary(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """Handle UPDATE BINARY command."""
        if not self._pin_verified:
            return (None, self.SW_PIN_REQUIRED)

        offset = (p1 << 8) | p2

        current_file = self._fs.get_current_ef()
        if current_file is None:
            return (None, self.SW_CMD_NOT_ALLOWED)

        try:
            current_file.write(offset, data)
            return (None, self.SW_OK)
        except ValueError:
            return (None, self.SW_COND_NOT_SATISFIED)

    def _cmd_read_record(
        self, p1: int, p2: int, data: bytes, le: int
    ) -> Tuple[Optional[bytes], int]:
        """Handle READ RECORD command."""
        if not self._pin_verified:
            return (None, self.SW_PIN_REQUIRED)

        record_num = p1
        mode = p2 & 0x07

        current_file = self._fs.get_current_ef()
        if current_file is None:
            return (None, self.SW_CMD_NOT_ALLOWED)

        try:
            if mode == 0x04:  # Absolute mode
                file_data = current_file.read_record(record_num)
                return (file_data, self.SW_OK)
        except ValueError:
            return (None, self.SW_RECORD_NOT_FOUND)

        return (None, self.SW_FUNC_NOT_SUPPORTED)

    def _cmd_verify_pin(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """Handle VERIFY PIN command."""
        # Simplified: accept any PIN
        if p2 == 0x01:  # PIN1
            self._pin_verified = True
        elif p2 == 0x81:  # PIN2
            self._pin2_verified = True
        return (None, self.SW_OK)

    def _cmd_authenticate(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """
        Handle AUTHENTICATE command for MILENAGE AKA.

        Context values:
        - 0x00: GSM security context
        - 0x01: 3G security context
        - 0x02: VGCS/VBS security context
        """
        if not self._pin_verified:
            return (None, self.SW_PIN_REQUIRED)

        # Determine context from P2
        context = p2 & 0x0F

        if context == AuthContext.GSM_SECURITY:
            # GSM authentication (not supported by USIM)
            return (None, self.SW_FUNC_NOT_SUPPORTED)

        elif context == AuthContext.G_3G_SECURITY:
            # 3G/LTE authentication using MILENAGE
            return self._authenticate_3g(data)

        elif context == AuthContext.G_3G_SECURITY_II:
            # 3G with re-synchronization: same AKA flow; a stale SQN
            # produces an AUTS token (handled inside _authenticate_3g)
            return self._authenticate_3g(data)

        return (None, self.SW_FUNC_NOT_SUPPORTED)

    def _authenticate_3g(self, data: bytes) -> Tuple[Optional[bytes], int]:
        """Perform 3G/LTE authentication using MILENAGE."""
        # Parse RAND (16 bytes) and AUTN (16 bytes)
        if len(data) < 33:  # RAND(16) + L(AUTN) + AUTN(16)
            return (None, self.SW_WRONG_LENGTH)

        rand_len = data[16]
        if rand_len != 16:
            return (None, self.SW_WRONG_DATA)

        autn_len = data[17]
        if autn_len != 16:
            return (None, self.SW_WRONG_DATA)

        rand = data[0:16]
        autn = data[18:34]

        # Optional 'DD' data object: Serving Network name -> 5G-AKA
        sn_name: Optional[bytes] = None
        if len(data) > 34 and data[34] == 0xDD and len(data) >= 36 + data[35]:
            sn_name = data[36 : 36 + data[35]]

        # AUTN = (SQN XOR AK) || AMF || MAC-A
        sqn_x_ak = autn[0:6]
        amf = autn[6:8]
        mac_a_received = autn[8:16]

        # Run the configured AKA algorithm (MILENAGE or TUAK)
        try:
            # AK (f5) does not depend on SQN: compute it with a dummy SQN,
            # then unmask the concealed sequence number
            _, _, _, _, ak = self._aka(rand, bytes(6), bytes(2))
            sqn = bytes(a ^ b for a, b in zip(sqn_x_ak, ak))

            # Recompute with the real SQN and verify network authentication
            mac_a, res, ck, ik, ak = self._aka(rand, sqn, amf)

            if mac_a != mac_a_received:
                return (None, self.SW_AUTH_FAILED)

            # Replay protection: sliding-window check (TS 33.102 Annex C.2)
            if not self._sqn_window.check(sqn):
                return self._build_auts_response(rand, self._sqn_window.sqn_ms)

            # Store results
            self._last_rand = rand
            self._last_sqn = sqn
            self._last_amf = amf
            self._last_res = res
            self._last_ck = ck
            self._last_ik = ik
            self._last_ak = ak
            self._last_mac_a = mac_a

            if sn_name is not None:
                # 5G-AKA: derive RES*, CK', IK' (TS 33.501 Annex A)
                sqn_x_ak = autn[0:6]
                ck_p, ik_p = derive_ck_ik_prime(ck, ik, sn_name, sqn_x_ak)
                res_star = derive_res_star(ck, ik, sn_name, rand, res)
                response = bytes([0xDB, len(res_star) + len(ck_p) + len(ik_p) + 6])
                response += bytes([0xDB, len(res_star)]) + res_star
                response += bytes([0xDB, len(ck_p)]) + ck_p
                response += bytes([0xDB, len(ik_p)]) + ik_p
                return (response, self.SW_OK)

            # Build response: RES || CK || IK
            # According to 3GPP, response format is:
            # Tag 'DB' (Response) || L || RES || L || CK || L || IK
            response = bytes([0xDB])  # Response tag
            response += bytes([len(res) + len(ck) + len(ik) + 6])  # Total length
            response += bytes([0xDB]) + bytes([len(res)]) + res
            response += bytes([0xDB]) + bytes([len(ck)]) + ck
            response += bytes([0xDB]) + bytes([len(ik)]) + ik

            return (response, self.SW_OK)

        except Exception as e:
            return (None, self.SW_AUTH_FAILED)

    def _aka(self, rand: bytes, sqn: bytes, amf: bytes) -> Tuple[bytes, bytes, bytes, bytes, bytes]:
        """Run the configured AKA algorithm — returns (MAC-A, RES, CK, IK, AK)."""
        if self._tuak is not None:
            mac_a = self._tuak.f1(self.k, rand, sqn, amf)
            res, ck, ik, ak = self._tuak.f2345(self.k, rand)
            return mac_a, res, ck, ik, ak
        return milenage(self.opc, self.k, rand, sqn, amf)

    def _build_auts_response(self, rand: bytes, sqn_ms: bytes) -> Tuple[Optional[bytes], int]:
        """
        Build an AUTS re-synchronization token.

        AUTS = (SQNMS XOR AK*) || MAC-S, returned with the 'DC' tag.
        """
        amf_star = bytes(2)  # AMF* is 0x0000 for re-synchronization

        if self._tuak is not None:
            ak_star = self._tuak.f5_star(self.k, rand)
            mac_s = self._tuak.f1_star(self.k, rand, sqn_ms, amf_star)
        else:
            ak_star = milenage_f5_star(self.opc, self.k, rand)
            mac_s = milenage_f1_star(self.opc, self.k, rand, sqn_ms, amf_star)
        auts = bytes(a ^ b for a, b in zip(sqn_ms, ak_star)) + mac_s

        response = bytes([0xDC, len(auts)]) + auts
        return (response, self.SW_AUTH_SYNC_ERROR)

    def _cmd_status(self, p1: int, p2: int, le: int) -> Tuple[Optional[bytes], int]:
        """Handle STATUS command."""
        # Return FCI of current DF
        fci = self._build_df_fci(self._fs.current_df)
        return (fci, self.SW_OK)

    def _cmd_manage_channel(self, p1: int, p2: int, data: bytes) -> Tuple[Optional[bytes], int]:
        """Handle MANAGE CHANNEL command."""
        if p1 == 0x00:  # Open logical channel
            for i in range(1, 4):  # Channels 1-3
                if i < len(self._logical_channels) and not self._logical_channels[i]:
                    self._logical_channels[i] = True
                    return (bytes([i]), self.SW_OK)
                elif i >= len(self._logical_channels):
                    self._logical_channels.append(True)
                    return (bytes([i]), self.SW_OK)
            return (None, self.SW_FILE_FULL)

        elif p1 == 0x80:  # Close logical channel
            channel = p2
            if channel > 0 and channel < len(self._logical_channels):
                self._logical_channels[channel] = False
                return (None, self.SW_OK)
            return (None, self.SW_REF_DATA_NOT_FOUND)

        return (None, self.SW_FUNC_NOT_SUPPORTED)

    def _build_usim_fci(self) -> bytes:
        """Build FCI for USIM application selection."""
        # Simplified FCI response
        # Tag 6F (FCI Template)
        fci = bytes(
            [
                0x6F,
                0x20,  # FCI Template, length 32
                0x84,
                0x10,  # DF Name (AID) tag + length
                0xA0,
                0x00,
                0x00,
                0x00,
                0x87,
                0x10,
                0x02,
                0xFF,
                0x33,
                0xFF,
                0x00,
                0x00,
                0x00,
                0x00,
                0x00,
                0xFF,
                0xA5,
                0x0C,  # Proprietary info tag + length
                0x80,
                0x01,
                0x71,  # File size
                0x81,
                0x02,
                0x00,
                0x00,  # File descriptor
                0x8A,
                0x01,
                0x05,  # Life cycle status
            ]
        )
        return fci

    def _build_isim_fci(self) -> bytes:
        """Build FCI for ISIM application selection (ADF_ISIM)."""
        return bytes(
            [
                0x6F,
                0x12,  # FCI Template
                0x84,
                0x07,  # DF Name (AID) tag + length
                0xA0,
                0x00,
                0x00,
                0x00,
                0x87,
                0x10,
                0x04,  # ISIM AID
                0xA5,
                0x05,  # Proprietary info
                0x80,
                0x01,
                0x71,
                0x8A,
                0x01,
                0x05,
            ]
        )

    def _build_fci(self, file_info) -> bytes:
        """Build FCI for file selection."""
        # Simplified FCI
        return bytes(
            [
                0x6F,
                0x10,  # FCI Template
                0x82,
                0x02,
                0x00,
                file_info.file_type,  # File descriptor
                0x80,
                0x02,
                0x00,
                file_info.size,  # File size
                0x8A,
                0x01,
                0x05,  # Life cycle status
            ]
        )

    def _build_df_fci(self, df_id: int) -> bytes:
        """Build FCI for DF selection."""
        return bytes(
            [
                0x6F,
                0x12,  # FCI Template
                0x84,
                0x02,
                (df_id >> 8) & 0xFF,
                df_id & 0xFF,  # DF Name
                0xA5,
                0x08,  # Proprietary info
                0x80,
                0x02,
                0x00,
                0x00,
                0x8A,
                0x01,
                0x05,
            ]
        )


def parse_imsi(imsi_str: str) -> str:
    """Parse IMSI from command line argument."""
    return imsi_str.strip().replace("0x", "").replace("0X", "")


def parse_key(key_str: str) -> bytes:
    """Parse key from command line argument."""
    return hex_to_bytes(key_str)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="LTE/UMTS USIM Smart Card Emulator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    %(prog)s 310260123456789 0123456789ABCDEF0123456789ABCDEF CDC202D5123E20F62B6D676AC72CB318
    %(prog)s 310260123456789 0123456789ABCDEF0123456789ABCDEF CDC202D5123E20F62B6D676AC72CB318 --port COM3
    %(prog)s 310260123456789 0123456789ABCDEF0123456789ABCDEF CDC202D5123E20F62B6D676AC72CB318 --test
        """,
    )

    parser.add_argument("imsi", help="IMSI (International Mobile Subscriber Identity)")
    parser.add_argument("k", help="K - 16-byte subscriber key in hex")
    parser.add_argument("op", help="OP - 16-byte operator code in hex")
    parser.add_argument(
        "--iccid", default="8912345678901234567", help="ICCID (default: 8912345678901234567)"
    )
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
    parser.add_argument(
        "--top",
        help="TUAK operator variant TOP — 32-byte hex; enables TUAK "
        "(TS 35.231) instead of MILENAGE",
    )

    args = parser.parse_args()

    # Parse arguments
    try:
        imsi = parse_imsi(args.imsi)
        k = parse_key(args.k)
        op = parse_key(args.op)
        top = parse_key(args.top) if args.top else None
    except ValueError as e:
        print(f"Error parsing arguments: {e}")
        sys.exit(1)

    # Generate OPc
    opc = generate_opc(op, k)
    print(f"Generated OPc: {bytes_to_hex(opc)}")

    # Test mode
    if args.test:
        print("\nRunning in test mode...")
        print(f"IMSI: {imsi}")
        print(f"K:    {bytes_to_hex(k)}")
        print(f"OP:   {bytes_to_hex(op)}")
        print(f"OPc:  {bytes_to_hex(opc)}")

        # Test MILENAGE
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
        test_sqn = bytes([0x00, 0x00, 0x00, 0x00, 0x00, 0x01])
        test_amf = bytes([0x80, 0x00])

        mac_a, res, ck, ik, ak = milenage(opc, k, test_rand, test_sqn, test_amf)

        print(f"\nTest MILENAGE:")
        print(f"RAND:  {bytes_to_hex(test_rand)}")
        print(f"SQN:   {bytes_to_hex(test_sqn)}")
        print(f"AMF:   {bytes_to_hex(test_amf)}")
        print(f"MAC-A: {bytes_to_hex(mac_a)}")
        print(f"RES:   {bytes_to_hex(res)}")
        print(f"CK:    {bytes_to_hex(ck)}")
        print(f"IK:    {bytes_to_hex(ik)}")
        print(f"AK:    {bytes_to_hex(ak)}")

        print("\nUSIM File System initialized with:")
        fs = USIMFileSystem(imsi, args.iccid)
        print(f"  {len(fs.files)} files")
        return

    # Create and start emulator
    try:
        emulator = LTEEmulator(imsi, k, op, args.iccid, args.port, args.baudrate, top=top)
        if top is not None:
            print("Algorithm: TUAK (TS 35.231)")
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
        print(f"K:    {bytes_to_hex(k)}")
        print(f"OPc:  {bytes_to_hex(opc)}")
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
