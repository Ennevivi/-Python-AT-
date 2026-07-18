import serial
import socket
import logging
import time

logger = logging.getLogger(__name__)


class SerialDevice:
    """串口设备封装类，提供连接、断开、发送指令等基本操作。"""

    def __init__(self, port, baudrate=115200, timeout=1):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self._serial = None

    def connect(self):
        """打开串口连接。"""
        logger.info("正在连接串口 %s (波特率: %d, 超时: %ds)", self.port, self.baudrate, self.timeout)
        self._serial = serial.Serial(
            port=self.port,
            baudrate=self.baudrate,
            timeout=self.timeout,
        )
        logger.info("串口 %s 连接成功", self.port)

    def disconnect(self):
        """关闭串口连接。"""
        if self._serial is not None and self._serial.is_open:
            logger.info("正在断开串口 %s", self.port)
            self._serial.close()
            logger.info("串口 %s 已断开", self.port)
        self._serial = None

    def send_command(self, cmd: str, wait: float = 0.5) -> str:
        """发送指令并读取返回数据。

        Args:
            cmd: 要发送的指令字符串。
            wait: 发送后等待的秒数。

        Returns:
            解码并 strip 后的返回数据。

        Raises:
            RuntimeError: 重试次数耗尽后仍发送失败。
        """
        data = cmd + "\r\n"
        max_retries = 2

        for attempt in range(max_retries + 1):
            try:
                logger.info("发送指令: %r", cmd)
                self._serial.write(data.encode("utf-8"))
                time.sleep(wait)
                raw = self._serial.read_all()
                result = raw.decode("utf-8").strip()
                logger.info("收到响应: %r", result)
                return result
            except serial.SerialException as e:
                logger.warning("发送指令失败 (第 %d/%d 次): %s", attempt + 1, max_retries + 1, e)
                if attempt < max_retries:
                    time.sleep(0.2)
                else:
                    raise RuntimeError(f"发送指令失败，已重试 {max_retries} 次: {e}") from e


class SerialDeviceEmulator(SerialDevice):
    """串口设备模拟器，通过 TCP socket 连接虚拟设备。

    接口与 SerialDevice 保持一致，内部使用 socket 替代 pyserial。
    """

    def __init__(self, host="localhost", port=9000, timeout=1):
        # 不调用父类 __init__，因为参数语义完全不同
        self.host = host
        self.port = port
        self.timeout = timeout
        self._sock = None

    def connect(self):
        """建立 TCP 连接。"""
        logger.info("正在连接虚拟设备 %s:%d (超时: %ds)", self.host, self.port, self.timeout)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.settimeout(self.timeout)
        try:
            self._sock.connect((self.host, self.port))
        except OSError as e:
            self._sock = None
            logger.error("连接虚拟设备失败: %s", e)
            raise
        logger.info("虚拟设备 %s:%d 连接成功", self.host, self.port)

    def disconnect(self):
        """关闭 TCP 连接。"""
        if self._sock is not None:
            logger.info("正在断开虚拟设备 %s:%d", self.host, self.port)
            try:
                self._sock.close()
            except OSError as e:
                logger.warning("关闭连接时出错: %s", e)
            logger.info("虚拟设备 %s:%d 已断开", self.host, self.port)
        self._sock = None

    def send_command(self, cmd: str, wait: float = 0.5) -> str:
        """发送指令并读取响应。

        Args:
            cmd: 要发送的指令字符串。
            wait: 发送后等待的秒数（仅在 recv 之前设置超时，不影响其他行为）。

        Returns:
            解码并 strip 后的返回数据。

        Raises:
            RuntimeError: 重试次数耗尽后仍发送失败。
        """
        data = cmd + "\n"
        max_retries = 2

        for attempt in range(max_retries + 1):
            try:
                logger.info("发送指令到虚拟设备: %r", cmd)
                self._sock.sendall(data.encode("utf-8"))
                time.sleep(wait)
                self._sock.settimeout(self.timeout)
                raw = self._sock.recv(1024)
                result = raw.decode("utf-8").strip()
                logger.info("收到虚拟设备响应: %r", result)
                return result
            except OSError as e:
                logger.warning("发送指令失败 (第 %d/%d 次): %s", attempt + 1, max_retries + 1, e)
                if attempt < max_retries:
                    time.sleep(0.2)
                else:
                    raise RuntimeError(f"发送指令失败，已重试 {max_retries} 次: {e}") from e


if __name__ == "__main__":
    # 仅用于测试导入和基本调用
    dev = SerialDevice("COM1")
    dev.connect()
    dev.disconnect()

    # 测试模拟器（需要 virtual_device.py 在运行）
    # emu = SerialDeviceEmulator("localhost", 9000)
    # emu.connect()
    # print(emu.send_command("AT+VERSION"))
    # emu.disconnect()
