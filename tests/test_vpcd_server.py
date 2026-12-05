"""Tests for the vpcd (virtual PC/SC) bridge — no hardware needed."""

import socket
import struct
import threading
import time

from common.vpcd_server import (
    DEFAULT_VPCD_PORT,
    VPCD_CTRL_GET_ATR,
    VPCD_CTRL_POWER_ON,
    VpcdServer,
)
from lte_emulator import LTEEmulator
from gsm_emulator import GSMEmulator
from milenage import generate_opc, milenage


IMSI = "310260123456789"
K = bytes.fromhex("465B5CE8B199B49FAA5F0A2EE238A6BC")
OP = bytes.fromhex("CDC202D5123E20F62B6D676AC72CB318")
KI = bytes.fromhex("00112233445566778899AABBCCDDEEFF")
RAND = bytes.fromhex("23553CBE9637A89D218AE64DAE47BF35")
SQN = bytes.fromhex("FF9BB4D0B607")
AMF = bytes.fromhex("B9B9")


def _build_autn(sqn: bytes = SQN, amf: bytes = AMF) -> bytes:
    """Build a valid AUTN = (SQN^AK)||AMF||MAC-A for the fixture keys."""
    opc = generate_opc(OP, K)
    mac_a, _res, _ck, _ik, ak = milenage(opc, K, RAND, sqn, amf)
    return bytes(a ^ b for a, b in zip(sqn, ak)) + amf + mac_a


def _send_frame(sock: socket.socket, payload: bytes) -> None:
    sock.sendall(struct.pack(">H", len(payload)) + payload)


def _recv_frame(sock: socket.socket) -> bytes:
    header = b""
    while len(header) < 2:
        header += sock.recv(2 - len(header))
    (length,) = struct.unpack(">H", header)
    data = b""
    while len(data) < length:
        data += sock.recv(length - len(data))
    return data


def _serve(port_holder: dict, card) -> VpcdServer:
    """Start a VpcdServer on an ephemeral port in a thread."""
    server = VpcdServer(card, port=0, host="127.0.0.1")
    server._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server._server.bind(("127.0.0.1", 0))
    server._server.listen(1)
    port_holder["port"] = server._server.getsockname()[1]
    server._server.settimeout(0.5)
    server._running = True

    def loop() -> None:
        while server._running:
            try:
                conn, _ = server._server.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            server._serve_connection(conn)

    threading.Thread(target=loop, daemon=True).start()
    return server


class TestVpcdProtocol:
    """Wire-level protocol tests over a real localhost socket."""

    def _client(self, port: int) -> socket.socket:
        sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        sock.settimeout(5)
        return sock

    def test_atr_request_lte(self):
        card = LTEEmulator(IMSI, K, OP)
        holder: dict = {}
        server = _serve(holder, card)
        try:
            with self._client(holder["port"]) as sock:
                _send_frame(sock, bytes([VPCD_CTRL_GET_ATR]))
                assert _recv_frame(sock) == card.ATR
        finally:
            server.stop()

    def test_atr_request_gsm(self):
        card = GSMEmulator("082620103048571130", KI)
        holder: dict = {}
        server = _serve(holder, card)
        try:
            with self._client(holder["port"]) as sock:
                _send_frame(sock, bytes([VPCD_CTRL_GET_ATR]))
                atr = _recv_frame(sock)
                assert atr == card.ATR
                assert atr[0] == 0x3B
        finally:
            server.stop()

    def test_power_on_no_response(self):
        card = LTEEmulator(IMSI, K, OP)
        holder: dict = {}
        server = _serve(holder, card)
        try:
            with self._client(holder["port"]) as sock:
                _send_frame(sock, bytes([VPCD_CTRL_POWER_ON]))
                # Control messages produce no reply; next frame must still work
                _send_frame(sock, bytes([VPCD_CTRL_GET_ATR]))
                assert _recv_frame(sock) == card.ATR
        finally:
            server.stop()

    def test_select_mf_apdu_lte(self):
        card = LTEEmulator(IMSI, K, OP)
        holder: dict = {}
        server = _serve(holder, card)
        try:
            with self._client(holder["port"]) as sock:
                # SELECT MF 3F00 (case-3, data in body)
                _send_frame(sock, bytes.fromhex("00A40000023F00"))
                resp = _recv_frame(sock)
                assert resp[-2:] == b"\x90\x00"
                assert len(resp) > 2  # FCI data before SW
        finally:
            server.stop()

    def test_select_ef_imsi_gsm(self):
        card = GSMEmulator("082620103048571130", KI)
        holder: dict = {}
        server = _serve(holder, card)
        try:
            with self._client(holder["port"]) as sock:
                _send_frame(sock, bytes.fromhex("A0A40000026F07"))
                resp = _recv_frame(sock)
                assert resp == b"\x90\x00"
                # READ BINARY 9 bytes
                _send_frame(sock, bytes.fromhex("A0B0000009"))
                resp = _recv_frame(sock)
                assert resp[-2:] == b"\x90\x00"
                assert resp[0] == 0x09  # IMSI length byte
        finally:
            server.stop()

    def test_full_aka_over_vpcd(self):
        """Drive a real 3G AKA flow through the vpcd socket."""
        card = LTEEmulator(IMSI, K, OP)
        holder: dict = {}
        server = _serve(holder, card)
        try:
            with self._client(holder["port"]) as sock:
                # SELECT USIM ADF
                _send_frame(
                    sock,
                    bytes.fromhex("00A4040C07A0000000871002"),
                )
                resp = _recv_frame(sock)
                assert resp[-2:] == b"\x90\x00"

                # AUTHENTICATE 3G context: data = RAND||0x10||0x10||AUTN
                autn = _build_autn()
                data = RAND + b"\x10\x10" + autn
                _send_frame(
                    sock,
                    bytes([0x00, 0x88, 0x00, 0x81, len(data)]) + data,
                )
                resp = _recv_frame(sock)
                assert resp[-2:] == b"\x90\x00"
                # Response: DB len RES len CK len IK len
                assert resp[0] == 0xDB
        finally:
            server.stop()

    def test_connection_survives_idle(self):
        """Idle connections must not be dropped (regression: socket.timeout
        is an OSError subclass and must not be mistaken for EOF)."""
        card = LTEEmulator(IMSI, K, OP)
        holder: dict = {}
        server = _serve(holder, card)
        try:
            with self._client(holder["port"]) as sock:
                _send_frame(sock, bytes([VPCD_CTRL_GET_ATR]))
                assert _recv_frame(sock) == card.ATR
                time.sleep(2.0)  # longer than the 1 s poll timeout
                _send_frame(sock, bytes([VPCD_CTRL_GET_ATR]))
                assert _recv_frame(sock) == card.ATR
        finally:
            server.stop()

    def test_default_port(self):
        assert DEFAULT_VPCD_PORT == 35963
