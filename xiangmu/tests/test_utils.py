import socket
from unittest import mock

import pytest
import serial

from utils.serial_helper import SerialDevice, SerialDeviceEmulator


# ==================== SerialDevice 单元测试 ====================


class TestSerialDevice:
    """SerialDevice 类的单元测试，mock pyserial。"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """每个测试前创建 SerialDevice 实例。"""
        self.dev = SerialDevice(port="COM3", baudrate=9600, timeout=2)
        self.mock_serial_class = mock.patch("serial.Serial").start()
        self.mock_serial = self.mock_serial_class.return_value
        self.mock_serial.is_open = True
        self.mock_serial.read_all.return_value = b"OK\r\n"
        self.mock_sleep = mock.patch("time.sleep").start()
        yield
        mock.patch.stopall()

    # --- connect ---

    def test_connect_opens_serial_port(self):
        self.dev.connect()
        self.mock_serial_class.assert_called_once_with(
            port="COM3", baudrate=9600, timeout=2
        )

    def test_connect_stores_serial_instance(self):
        self.dev.connect()
        assert self.dev._serial is self.mock_serial

    # --- disconnect ---

    def test_disconnect_closes_port(self):
        self.dev._serial = self.mock_serial
        self.dev.disconnect()
        self.mock_serial.close.assert_called_once()

    def test_disconnect_when_not_connected(self):
        self.dev._serial = None
        self.dev.disconnect()  # 不应抛出异常

    def test_disconnect_when_already_closed(self):
        self.mock_serial.is_open = False
        self.dev._serial = self.mock_serial
        self.dev.disconnect()
        self.mock_serial.close.assert_not_called()

    # --- send_command ---

    def test_send_command_sends_correct_data(self):
        self.dev._serial = self.mock_serial
        self.dev.send_command("AT+TEST")
        self.mock_serial.write.assert_called_once_with(b"AT+TEST\r\n")

    def test_send_command_returns_stripped_response(self):
        self.dev._serial = self.mock_serial
        self.mock_serial.read_all.return_value = b"  Hello World  \n"
        result = self.dev.send_command("CMD")
        assert result == "Hello World"

    def test_send_command_retries_on_serial_exception(self):
        self.dev._serial = self.mock_serial
        self.mock_serial.write.side_effect = [
            serial.SerialException("fail1"),
            serial.SerialException("fail2"),
            None,  # 第三次成功
        ]
        self.mock_serial.read_all.return_value = b"retry_ok"

        result = self.dev.send_command("CMD")

        assert result == "retry_ok"
        assert self.mock_serial.write.call_count == 3

    def test_send_command_raises_runtime_error_after_retries(self):
        self.dev._serial = self.mock_serial
        self.mock_serial.write.side_effect = serial.SerialException("always fail")

        with pytest.raises(RuntimeError, match="已重试 2 次"):
            self.dev.send_command("CMD")

        # write 被调用了 max_retries + 1 = 3 次
        assert self.mock_serial.write.call_count == 3


# ==================== SerialDeviceEmulator 单元测试 ====================


class TestSerialDeviceEmulator:
    """SerialDeviceEmulator 类的单元测试，mock socket。"""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.emu = SerialDeviceEmulator(host="192.168.1.1", port=8080, timeout=3)
        self.mock_socket_class = mock.patch("socket.socket").start()
        self.mock_sock = self.mock_socket_class.return_value
        self.mock_sock.recv.return_value = b"ACK\n"
        self.mock_sleep = mock.patch("time.sleep").start()
        yield
        mock.patch.stopall()

    # --- connect ---

    def test_connect_creates_tcp_socket(self):
        self.emu.connect()
        self.mock_socket_class.assert_called_once_with(
            socket.AF_INET, socket.SOCK_STREAM
        )

    def test_connect_sets_timeout(self):
        self.emu.connect()
        self.mock_sock.settimeout.assert_called_with(3)

    def test_connect_calls_connect_with_host_port(self):
        self.emu.connect()
        self.mock_sock.connect.assert_called_once_with(("192.168.1.1", 8080))

    def test_connect_stores_socket(self):
        self.emu.connect()
        assert self.emu._sock is self.mock_sock

    def test_connect_clears_socket_and_raises_on_failure(self):
        self.mock_sock.connect.side_effect = OSError("Connection refused")
        with pytest.raises(OSError, match="Connection refused"):
            self.emu.connect()
        assert self.emu._sock is None

    # --- disconnect ---

    def test_disconnect_closes_socket(self):
        self.emu._sock = self.mock_sock
        self.emu.disconnect()
        self.mock_sock.close.assert_called_once()

    def test_disconnect_sets_sock_to_none(self):
        self.emu._sock = self.mock_sock
        self.emu.disconnect()
        assert self.emu._sock is None

    def test_disconnect_when_not_connected(self):
        self.emu._sock = None
        self.emu.disconnect()  # 不应抛出异常

    def test_disconnect_handles_close_error(self):
        self.mock_sock.close.side_effect = OSError("already closed")
        self.emu._sock = self.mock_sock
        self.emu.disconnect()  # 不应传播异常
        assert self.emu._sock is None

    # --- send_command ---

    def test_send_command_sends_correct_data(self):
        self.emu._sock = self.mock_sock
        self.emu.send_command("AT+TEST")
        self.mock_sock.sendall.assert_called_once_with(b"AT+TEST\n")

    def test_send_command_returns_stripped_response(self):
        self.emu._sock = self.mock_sock
        self.mock_sock.recv.return_value = b"  v2.1.3  \n"
        result = self.emu.send_command("AT+VERSION")
        assert result == "v2.1.3"

    def test_send_command_retries_on_os_error(self):
        self.emu._sock = self.mock_sock
        self.mock_sock.sendall.side_effect = [
            OSError("broken pipe"),
            OSError("broken pipe"),
            None,
        ]
        self.mock_sock.recv.return_value = b"recovered"

        result = self.emu.send_command("CMD")

        assert result == "recovered"
        assert self.mock_sock.sendall.call_count == 3

    def test_send_command_raises_runtime_error_after_retries(self):
        self.emu._sock = self.mock_sock
        self.mock_sock.sendall.side_effect = OSError("always broken")

        with pytest.raises(RuntimeError, match="已重试 2 次"):
            self.emu.send_command("CMD")

        assert self.mock_sock.sendall.call_count == 3

    # --- 默认参数 ---

    def test_default_host_and_port(self):
        emu = SerialDeviceEmulator()
        assert emu.host == "localhost"
        assert emu.port == 9000
        assert emu.timeout == 1
