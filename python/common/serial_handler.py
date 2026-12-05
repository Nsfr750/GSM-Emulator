"""
Serial Communication Handler for GSM/LTE Smart Card Emulator

This module handles serial port communication for the GSM/LTE emulator,
replacing the interrupt-driven assembly code from the original DOS version.

Supports standard baud rates and odd baud rates needed for Motorola phones.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import serial
import serial.tools.list_ports
import threading
import queue
import time
from typing import Optional, Callable, List


class SerialHandler:
    """
    Handles serial port communication for the GSM/LTE smart card emulator.
    Uses pyserial for cross-platform compatibility.
    """

    # Common baud rates plus odd rates for Motorola phones
    STANDARD_BAUDRATES = [150, 300, 600, 1200, 2400, 4800, 9600, 19200, 28800, 38400, 57600, 115200]

    # Serial port defaults
    DEFAULT_PORT = "COM1"
    DEFAULT_BAUDRATE = 9600
    DEFAULT_BYTESIZE = serial.EIGHTBITS
    DEFAULT_PARITY = serial.PARITY_NONE
    DEFAULT_STOPBITS = serial.STOPBITS_ONE

    def __init__(self):
        self._serial: Optional[serial.Serial] = None
        self._read_thread: Optional[threading.Thread] = None
        self._write_thread: Optional[threading.Thread] = None
        self._running = False
        self._read_queue: queue.Queue[int] = queue.Queue()
        self._write_queue: queue.Queue[int] = queue.Queue()
        self._callback: Optional[Callable[[int], None]] = None
        self._lock = threading.Lock()

    def open(
        self,
        port: str = DEFAULT_PORT,
        baudrate: int = DEFAULT_BAUDRATE,
        bytesize: int = DEFAULT_BYTESIZE,
        parity: int = DEFAULT_PARITY,
        stopbits: int = DEFAULT_STOPBITS,
        timeout: float = 0.1,
    ) -> bool:
        """
        Open and initialize the serial port.

        Args:
            port: Serial port name (e.g., 'COM1', '/dev/ttyS0')
            baudrate: Baud rate (standard or custom)
            bytesize: Number of data bits
            parity: Parity type
            stopbits: Number of stop bits
            timeout: Read timeout in seconds

        Returns:
            True if port opened successfully, False otherwise
        """
        try:
            self._serial = serial.Serial(
                port=port,
                baudrate=baudrate,
                bytesize=bytesize,
                parity=parity,
                stopbits=stopbits,
                timeout=timeout,
                write_timeout=timeout,
            )

            # Clear buffers
            self._serial.reset_input_buffer()
            self._serial.reset_output_buffer()

            # Start reader thread
            self._running = True
            self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self._read_thread.start()

            # Start writer thread
            self._write_thread = threading.Thread(target=self._write_loop, daemon=True)
            self._write_thread.start()

            return True

        except serial.SerialException as e:
            print(f"Failed to open serial port {port}: {e}")
            return False

    def close(self) -> None:
        """Close the serial port and stop threads."""
        self._running = False

        if self._read_thread:
            self._read_thread.join(timeout=1.0)

        if self._write_thread:
            self._write_thread.join(timeout=1.0)

        if self._serial and self._serial.is_open:
            self._serial.close()

        self._serial = None

    def _read_loop(self) -> None:
        """Background thread for reading from serial port."""
        while self._running:
            if not self._serial or not self._serial.is_open:
                time.sleep(0.01)
                continue

            try:
                # Read available bytes
                if self._serial.in_waiting > 0:
                    data = self._serial.read(self._serial.in_waiting)
                    for byte in data:
                        self._read_queue.put(byte)
                        # Call callback if registered
                        if self._callback:
                            self._callback(byte)
                else:
                    # Small delay to prevent busy waiting
                    time.sleep(0.001)

            except serial.SerialException:
                # Port error, will retry
                time.sleep(0.01)

    def _write_loop(self) -> None:
        """Background thread for writing to serial port."""
        while self._running:
            try:
                # Get byte from queue (blocking with timeout)
                byte = self._write_queue.get(timeout=0.1)

                if self._serial and self._serial.is_open:
                    try:
                        self._serial.write(bytes([byte]))
                    except serial.SerialException:
                        # Write failed, put back in queue
                        with self._lock:
                            # Put back at front of queue
                            temp_list = [byte]
                            while not self._write_queue.empty():
                                try:
                                    temp_list.append(self._write_queue.get_nowait())
                                except queue.Empty:
                                    break
                            for b in temp_list:
                                self._write_queue.put(b)

            except queue.Empty:
                continue

    def read(self, timeout: Optional[float] = None) -> int:
        """
        Read a single byte from the serial port.

        Args:
            timeout: Maximum time to wait for a byte (None = blocking)

        Returns:
            Byte value (0-255), or -1 if timeout/no data
        """
        try:
            return self._read_queue.get(timeout=timeout)
        except queue.Empty:
            return -1

    def write(self, byte: int) -> bool:
        """
        Write a single byte to the serial port.

        Args:
            byte: Byte value to write (0-255)

        Returns:
            True if byte queued successfully
        """
        if not 0 <= byte <= 255:
            raise ValueError("Byte must be in range 0-255")

        try:
            self._write_queue.put(byte, block=False)
            return True
        except queue.Full:
            return False

    def write_bytes(self, data: bytes) -> int:
        """
        Write multiple bytes to the serial port.

        Args:
            data: Bytes to write

        Returns:
            Number of bytes queued
        """
        count = 0
        for byte in data:
            if self.write(byte):
                count += 1
            else:
                break
        return count

    def bytes_available(self) -> int:
        """Return number of bytes available in read buffer."""
        return self._read_queue.qsize()

    def clear_buffers(self) -> None:
        """Clear both read and write buffers."""
        # Clear read queue
        while not self._read_queue.empty():
            try:
                self._read_queue.get_nowait()
            except queue.Empty:
                break

        # Clear write queue
        while not self._write_queue.empty():
            try:
                self._write_queue.get_nowait()
            except queue.Empty:
                break

        # Clear hardware buffers
        if self._serial and self._serial.is_open:
            self._serial.reset_input_buffer()
            self._serial.reset_output_buffer()

    def set_callback(self, callback: Optional[Callable[[int], None]]) -> None:
        """Set callback function for received bytes."""
        self._callback = callback

    def set_dtr(self, state: bool) -> None:
        """Set DTR line state."""
        if self._serial and self._serial.is_open:
            self._serial.dtr = state

    def set_rts(self, state: bool) -> None:
        """Set RTS line state."""
        if self._serial and self._serial.is_open:
            self._serial.rts = state

    def get_cts(self) -> bool:
        """Get CTS line state."""
        if self._serial and self._serial.is_open:
            return self._serial.cts
        return False

    def get_dsr(self) -> bool:
        """Get DSR line state."""
        if self._serial and self._serial.is_open:
            return self._serial.dsr
        return False

    def get_ri(self) -> bool:
        """Get RI line state."""
        if self._serial and self._serial.is_open:
            return self._serial.ri
        return False

    def get_cd(self) -> bool:
        """Get CD (DCD) line state."""
        if self._serial and self._serial.is_open:
            return self._serial.cd
        return False

    def is_open(self) -> bool:
        """Check if serial port is open."""
        return self._serial is not None and self._serial.is_open

    @staticmethod
    def list_ports() -> List[str]:
        """List available serial ports."""
        return [port.device for port in serial.tools.list_ports.comports()]


class InverseReader:
    """
    Handler for Season type "inverse reader" smart card adapter.

    The inverse reader inverts the smart card signals for direct
    connection to a phone without a SIM card.
    """

    def __init__(self, serial_handler: SerialHandler):
        self._serial = serial_handler

    def open(self, port: str = "COM1", baudrate: int = 9600) -> bool:
        """
        Open connection to inverse reader.

        Args:
            port: Serial port for the adapter
            baudrate: Communication speed

        Returns:
            True if opened successfully
        """
        # Set DTR and RTS for smart card power and reset
        success = self._serial.open(
            port=port,
            baudrate=baudrate,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_EVEN,  # Smart cards typically use even parity
            stopbits=serial.STOPBITS_TWO,
        )

        if success:
            # Power up sequence
            self._serial.set_dtr(True)  # Power
            self._serial.set_rts(False)  # Reset high
            time.sleep(0.1)
            self._serial.set_rts(True)  # Release reset
            time.sleep(0.01)

        return success

    def close(self) -> None:
        """Close connection and power down."""
        if self._serial.is_open():
            # Power down
            self._serial.set_dtr(False)
            self._serial.set_rts(False)
            self._serial.close()


if __name__ == "__main__":
    # Test serial handler
    print("Available serial ports:")
    for port in SerialHandler.list_ports():
        print(f"  {port}")

    # Simple test
    handler = SerialHandler()
    print(f"\nSerial handler created")
    print(f"Default port: {SerialHandler.DEFAULT_PORT}")
    print(f"Default baudrate: {SerialHandler.DEFAULT_BAUDRATE}")
