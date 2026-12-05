"""
Tests for the serial communication handler.

No real serial port is required: pyserial's Serial object is mocked
via monkeypatch.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import time

import pytest

from common.serial_handler import SerialHandler, InverseReader


class FakeSerial:
    """Minimal stand-in for serial.Serial."""

    def __init__(self, **kwargs):
        self.is_open = True
        self.in_waiting = 0
        self.written = bytearray()
        self.dtr = False
        self.rts = False
        self.cts = self.dsr = self.ri = self.cd = False
        self.kwargs = kwargs

    def read(self, n=1):
        return b""

    def write(self, data):
        self.written += data
        return len(data)

    def reset_input_buffer(self):
        pass

    def reset_output_buffer(self):
        pass

    def close(self):
        self.is_open = False


@pytest.fixture
def patched_serial(monkeypatch):
    """Patch serial.Serial inside serial_handler with FakeSerial."""
    import common.serial_handler as sh

    created = []

    def factory(**kwargs):
        s = FakeSerial(**kwargs)
        created.append(s)
        return s

    monkeypatch.setattr(sh.serial, "Serial", factory)
    return created


class TestBasicsNoHardware:
    def test_read_timeout_returns_minus1(self):
        h = SerialHandler()
        assert h.read(timeout=0.05) == -1

    def test_write_validates_range(self):
        h = SerialHandler()
        with pytest.raises(ValueError):
            h.write(256)
        with pytest.raises(ValueError):
            h.write(-1)

    def test_write_queues_bytes(self):
        h = SerialHandler()
        assert h.write(0x41)
        assert h.write_bytes(b"ABC") == 3
        assert h._write_queue.qsize() == 4

    def test_bytes_available(self):
        h = SerialHandler()
        h._read_queue.put(0x42)
        assert h.bytes_available() == 1
        assert h.read(timeout=0.01) == 0x42

    def test_clear_buffers(self):
        h = SerialHandler()
        h._read_queue.put(1)
        h._write_queue.put(1)
        h.clear_buffers()
        assert h.bytes_available() == 0
        assert h._write_queue.qsize() == 0

    def test_not_open_by_default(self):
        assert not SerialHandler().is_open()

    def test_list_ports_returns_list(self):
        ports = SerialHandler.list_ports()
        assert isinstance(ports, list)

    def test_callback(self):
        h = SerialHandler()
        received = []
        h.set_callback(received.append)
        h._callback(0x41)
        assert received == [0x41]


class TestMockedPort:
    def test_open_close(self, patched_serial):
        h = SerialHandler()
        assert h.open("COM99", 9600)
        assert h.is_open()
        h.close()
        assert not h.is_open()
        assert not patched_serial[0].is_open

    def test_port_parameters(self, patched_serial):
        h = SerialHandler()
        h.open("COM99", 19200)
        assert patched_serial[0].kwargs["port"] == "COM99"
        assert patched_serial[0].kwargs["baudrate"] == 19200
        h.close()

    def test_write_reaches_serial(self, patched_serial):
        h = SerialHandler()
        h.open("COM99")
        h.write(0x55)
        deadline = time.time() + 2
        while not patched_serial[0].written and time.time() < deadline:
            time.sleep(0.01)
        h.close()
        assert patched_serial[0].written == b"\x55"


class TestInverseReader:
    def test_open_sets_control_lines(self, patched_serial):
        h = SerialHandler()
        reader = InverseReader(h)
        assert reader.open("COM99", 9600)
        s = patched_serial[0]
        # Smart cards use even parity / two stop bits via InverseReader
        import common.serial_handler as sh

        assert s.kwargs["parity"] == sh.serial.PARITY_EVEN
        assert s.kwargs["stopbits"] == sh.serial.STOPBITS_TWO
        # Power-up: DTR asserted, reset released
        assert s.dtr is True
        assert s.rts is True
        reader.close()

    def test_close_powers_down(self, patched_serial):
        h = SerialHandler()
        reader = InverseReader(h)
        reader.open("COM99")
        reader.close()
        assert patched_serial[0].dtr is False
        assert not patched_serial[0].is_open
