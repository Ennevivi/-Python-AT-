import sys
import os

import pytest
import serial

# 确保项目根目录在 sys.path 中，以便导入 utils 包
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.serial_helper import SerialDevice, SerialDeviceEmulator

# pytest-html 可能未安装，做保护性导入
try:
    from pytest_html import extras as html_extras
except ImportError:
    html_extras = None


def pytest_addoption(parser):
    """注册自定义命令行选项。"""
    parser.addoption(
        "--device",
        action="store",
        default="emulator",
        choices=["serial", "emulator"],
        help="设备类型: serial (真实串口) 或 emulator (TCP 模拟器)",
    )
    parser.addoption(
        "--port",
        action="store",
        default="/dev/ttyUSB0",
        help="串口设备路径 (--device=serial 时生效)",
    )
    parser.addoption(
        "--host",
        action="store",
        default="localhost",
        help="模拟器地址 (--device=emulator 时生效)",
    )
    parser.addoption(
        "--port-num",
        action="store",
        default=9000,
        type=int,
        help="模拟器端口 (--device=emulator 时生效)",
    )


@pytest.fixture(scope="session")
def device(request):
    """会话级 fixture：根据命令行参数创建并连接设备。"""
    device_type = request.config.getoption("--device")

    if device_type == "serial":
        port = request.config.getoption("--port")
        dev = SerialDevice(port=port)
    else:
        host = request.config.getoption("--host")
        port_num = request.config.getoption("--port-num")
        dev = SerialDeviceEmulator(host=host, port=port_num)

    try:
        dev.connect()
    except serial.SerialException as e:
        pytest.exit(
            f"无法打开串口设备:\n"
            f"  设备路径: {dev.port if device_type == 'serial' else 'N/A'}\n"
            f"  错误原因: {e}\n"
            f"  请检查: 设备是否已连接、端口是否被占用、权限是否足够"
        )
    except OSError as e:
        pytest.exit(
            f"无法连接虚拟设备:\n"
            f"  目标地址: {dev.host}:{dev.port}\n"
            f"  错误原因: {e}\n"
            f"  请检查: virtual_device.py 是否已启动、地址和端口是否正确"
        )
    except Exception as e:
        pytest.exit(
            f"连接设备时发生未知错误:\n"
            f"  设备类型: {device_type}\n"
            f"  错误原因: {type(e).__name__}: {e}"
        )

    yield dev

    try:
        dev.disconnect()
    except Exception as e:
        print(f"[警告] 断开设备时出错: {e}")


# ---------- 测试失败时自动捕获交互记录 ----------

_last_interaction = {"command": None, "response": None}


@pytest.fixture(scope="function")
def capture_last_response(request, device):
    """函数级 fixture：包装 send_command，记录每次交互。

    测试失败时自动将最后的命令和回复附加到 HTML 报告。
    """

    original_send = device.send_command

    def _wrapped_send(cmd: str, wait: float = 0.5) -> str:
        result = original_send(cmd, wait)
        _last_interaction["command"] = cmd
        _last_interaction["response"] = result
        return result

    device.send_command = _wrapped_send

    yield

    # 还原原始方法
    device.send_command = original_send


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """测试失败时将最后的串口交互记录附加到 HTML 报告和终端输出。"""
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        cmd = _last_interaction.get("command")
        resp = _last_interaction.get("response")

        # 终端输出
        detail_lines = ["", "=" * 60, "最后一次串口交互:"]
        if cmd is not None:
            detail_lines.append(f"  发送: {cmd!r}")
        if resp is not None:
            detail_lines.append(f"  接收: {resp!r}")
        detail_lines.append("=" * 60)
        print("\n".join(detail_lines))

        # 附加到 HTML 报告
        if html_extras is not None:
            html_lines = ["<h3>最后一次串口交互</h3>", "<table>"]
            if cmd is not None:
                html_lines.append(
                    f"<tr><td><b>发送</b></td>"
                    f"<td><pre>{cmd}</pre></td></tr>"
                )
            if resp is not None:
                html_lines.append(
                    f"<tr><td><b>接收</b></td>"
                    f"<td><pre>{resp}</pre></td></tr>"
                )
            html_lines.append("</table>")
            extra = html_extras.html("".join(html_lines))
            report.extras.append(extra)
