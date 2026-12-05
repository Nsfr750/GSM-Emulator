"""
Virtual PC/SC bridge for the GSM/LTE Smart Card Emulator.

Implements the card-side (vicc) end of the vsmartcard vpcd protocol:
a virtual PC/SC reader driver (BixVReader on Windows, vpcd on
pcsc-lite) forwards PC/SC calls over a TCP socket. Each message is
framed as a 2-byte big-endian length followed by the payload:

- payload of 1 byte = control message:
    0x00 Power Off, 0x01 Power On, 0x02 Reset (no response),
    0x04 Get ATR (response = ATR)
- any other payload = C-APDU, answered with the R-APDU frame.

Two connection modes are supported:

- listen  (default): the emulator binds a TCP port and waits for the
  vpcd driver to connect — typical on Linux/macOS with pcsc-lite vpcd
  configured with a hostname.
- connect (--vpcd-connect): the emulator connects to a socket that the
  vpcd driver is listening on — the usual mode for Windows BixVReader
  (TCP_PORT in BixVReader.ini).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import socket
import struct
from typing import Optional, Protocol, Tuple

# Default TCP port used by vpcd / BixVReader (0x8C7B)
DEFAULT_VPCD_PORT = 0x8C7B  # 35963

# Control message opcodes (payload of exactly 1 byte)
VPCD_CTRL_POWER_OFF = 0x00
VPCD_CTRL_POWER_ON = 0x01
VPCD_CTRL_RESET = 0x02
VPCD_CTRL_GET_ATR = 0x04

_MAX_FRAME = 0xFFFF


class ViccCard(Protocol):
    """Interface the VpcdServer expects from an emulated card."""

    def get_atr(self) -> bytes:
        """Return the Answer To Reset."""
        ...

    def handle_apdu(self, apdu: bytes) -> bytes:
        """Process a complete C-APDU and return the R-APDU (data + SW)."""
        ...

    def power_on(self) -> None:
        """Virtual card powered on / inserted."""
        ...

    def power_off(self) -> None:
        """Virtual card powered off / removed."""
        ...

    def reset(self) -> None:
        """Virtual card reset."""
        ...


def _recv_exact(conn: socket.socket, size: int) -> Optional[bytes]:
    """Read exactly `size` bytes; return None on EOF/error.

    ``socket.timeout`` (an OSError subclass) is re-raised so the caller
    can distinguish an idle connection from a closed one.
    """
    data = bytearray()
    while len(data) < size:
        try:
            chunk = conn.recv(size - len(data))
        except socket.timeout:
            raise
        except OSError:
            return None
        if not chunk:
            return None
        data += chunk
    return bytes(data)


def _recv_frame(conn: socket.socket) -> Optional[bytes]:
    """Receive one length-prefixed vpcd frame."""
    header = _recv_exact(conn, 2)
    if header is None:
        return None
    (length,) = struct.unpack(">H", header)
    if length == 0 or length > _MAX_FRAME:
        return b""
    return _recv_exact(conn, length)


def _send_frame(conn: socket.socket, payload: bytes) -> bool:
    """Send one length-prefixed vpcd frame."""
    try:
        conn.sendall(struct.pack(">H", len(payload)) + payload)
        return True
    except OSError:
        return False


class VpcdServer:
    """
    TCP server speaking the vpcd protocol.

    Wraps an emulated card object (see ViccCard) so PC/SC applications
    can talk to it through a virtual reader driver — no serial hardware
    needed.
    """

    def __init__(
        self,
        card: ViccCard,
        port: int = DEFAULT_VPCD_PORT,
        host: str = "0.0.0.0",
    ) -> None:
        """
        Initialize the bridge.

        Args:
            card: emulated card implementing get_atr/handle_apdu
            port: TCP port to listen on
            host: bind address
        """
        self._card = card
        self._host = host
        self._port = port
        self._running = False
        self._server: Optional[socket.socket] = None

    def serve_forever(self) -> None:
        """Listen for vpcd connections and serve APDUs until stopped."""
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server.bind((self._host, self._port))
        self._server.listen(1)
        self._server.settimeout(0.5)
        print(f"PC/SC bridge listening on {self._host}:{self._port}")
        print("Waiting for vpcd driver connection...")

        self._running = True
        while self._running:
            try:
                conn, addr = self._server.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            print(f"vpcd connected from {addr[0]}:{addr[1]}")
            self._serve_connection(conn)

    def connect_and_serve(self, host: str, port: int) -> bool:
        """
        Connect to a listening vpcd driver (Windows BixVReader mode).

        Args:
            host: vpcd host (usually 127.0.0.1)
            port: vpcd listening port

        Returns:
            False if the connection could not be established.
        """
        try:
            conn = socket.create_connection((host, port), timeout=10)
        except OSError as e:
            print(f"Cannot connect to vpcd at {host}:{port}: {e}")
            return False
        print(f"Connected to vpcd at {host}:{port}")
        self._running = True
        self._serve_connection(conn)
        return True

    def stop(self) -> None:
        """Stop serving and close the listening socket."""
        self._running = False
        if self._server is not None:
            try:
                self._server.close()
            except OSError:
                pass

    # ------------------------------------------------------------ internal
    def _serve_connection(self, conn: socket.socket) -> None:
        """Handle one vpcd session until disconnect or stop."""
        conn.settimeout(1.0)
        try:
            while self._running:
                try:
                    frame = _recv_frame(conn)
                except socket.timeout:
                    continue
                if frame is None:
                    break
                if not self._dispatch(conn, frame):
                    break
        finally:
            try:
                conn.close()
            except OSError:
                pass
            print("vpcd disconnected")

    def _dispatch(self, conn: socket.socket, frame: bytes) -> bool:
        """Dispatch one frame; return False if the socket died."""
        if len(frame) == 1:
            return self._handle_control(conn, frame[0])
        return _send_frame(conn, self._card.handle_apdu(frame))

    def _handle_control(self, conn: socket.socket, code: int) -> bool:
        """Handle a 1-byte vpcd control message."""
        if code == VPCD_CTRL_GET_ATR:
            return _send_frame(conn, self._card.get_atr())
        if code == VPCD_CTRL_POWER_ON:
            print("vpcd: card powered on")
            self._card.power_on()
        elif code == VPCD_CTRL_POWER_OFF:
            print("vpcd: card powered off")
            self._card.power_off()
        elif code == VPCD_CTRL_RESET:
            print("vpcd: card reset")
            self._card.reset()
        return True


def run_vpcd(
    card: ViccCard,
    port: int = DEFAULT_VPCD_PORT,
    connect_to: Optional[Tuple[str, int]] = None,
) -> bool:
    """
    Run a vpcd bridge session for an emulated card until interrupted.

    Args:
        card: emulated card (GSMEmulator / LTEEmulator)
        port: TCP port to listen on (ignored when connect_to is given)
        connect_to: optional ``(host, port)`` of a listening vpcd driver
            (Windows BixVReader mode) instead of listening

    Returns:
        False if the bridge could not be established.
    """
    server = VpcdServer(card, port=port)
    try:
        if connect_to is not None:
            return server.connect_and_serve(*connect_to)
        server.serve_forever()
        return True
    except KeyboardInterrupt:
        return True
    except OSError as e:
        print(f"PC/SC bridge error: {e}")
        return False
    finally:
        server.stop()
