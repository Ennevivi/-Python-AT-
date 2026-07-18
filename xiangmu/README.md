# AT Device Test Framework

基于 Python 的 AT 指令设备自动化测试框架，支持真实串口设备和 TCP 模拟器两种模式，通过 YAML 配置测试用例，pytest 驱动执行，自动生成 HTML 报告。

## 环境要求

- Python 3.8+
- 依赖包：

```bash
pip install -r requirements.txt
```

| 包 | 用途 |
|---|------|
| `pytest` | 测试框架 |
| `pytest-html` | HTML 报告生成 |
| `pyserial` | 真实串口通信（SerialDevice） |
| `pyyaml` | YAML 测试用例解析 |

## 目录结构

```
xiangmu/
├── config/
│   ├── __init__.py
│   ├── config_loader.py      # YAML 配置加载
│   └── test_cases.yaml        # 测试用例定义
├── utils/
│   ├── __init__.py
│   └── serial_helper.py       # 设备驱动层（SerialDevice / Emulator）
├── scripts/
│   ├── __init__.py
│   └── virtual_device.py      # TCP 虚拟设备模拟器
├── tests/
│   ├── __init__.py
│   ├── conftest.py            # pytest fixtures 与 hooks
│   ├── test_device_info.py    # 集成测试（需设备运行）
│   └── test_utils.py          # 单元测试（mock，无需设备）
├── requirements.txt
├── pytest.ini
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动虚拟设备（在一个终端中）

```bash
python scripts/virtual_device.py
```

输出：

```
虚拟设备启动中，监听 localhost:9000 ...
支持的指令: AT+VERSION, AT+TEMP, AT+REBOOT
```

### 3. 运行测试（在另一个终端中）

```bash
# 使用模拟器（默认）
pytest

# 仅运行集成测试
pytest tests/test_device_info.py -v

# 仅运行单元测试（无需虚拟设备）
pytest tests/test_utils.py -v
```

### 4. 查看报告

测试完成后打开项目根目录下的 `report.html`。

## 连接真实硬件

```bash
pytest --device=serial --port=COM3          # Windows
pytest --device=serial --port=/dev/ttyUSB0  # Linux
pytest --device=serial --port=/dev/tty.usbserial  # macOS
```

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--device` | `emulator` | `serial`（真实串口）或 `emulator`（TCP 模拟器） |
| `--port` | `/dev/ttyUSB0` | 串口设备路径 |
| `--host` | `localhost` | 模拟器 IP 地址 |
| `--port-num` | `9000` | 模拟器 TCP 端口 |

## 添加新用例

### 1. 在 `config/test_cases.yaml` 中定义用例

```yaml
test_cases:
  - name: "检查信号强度"
    command: "AT+CSQ"
    expected_in_response: "+CSQ"
    timeout: 2
  - name: "检查 IMEI 格式"
    command: "AT+CGSN"
    expected_pattern: "\\d{15}"
    timeout: 3
```

**字段说明：**

| 字段 | 必填 | 说明 |
|------|------|------|
| `name` | 是 | 用例名称，在代码中通过此字段查找 |
| `command` | 是 | 要发送的 AT 指令 |
| `expected_in_response` | 否 | 断言响应包含此字符串 |
| `expected_pattern` | 否 | 断言响应匹配此正则表达式 |
| `timeout` | 是 | `send_command` 的 `wait` 参数（秒） |

### 2. 在 `tests/` 中编写测试函数

```python
import os
import re
from config.config_loader import load_test_cases


def test_signal_strength(device, capture_last_response):
    config = load_test_cases("config/test_cases.yaml")
    tc = next(t for t in config["test_cases"] if t["name"] == "检查信号强度")
    response = device.send_command(tc["command"], wait=tc["timeout"])
    assert tc["expected_in_response"] in response


def test_imei_format(device, capture_last_response):
    config = load_test_cases("config/test_cases.yaml")
    tc = next(t for t in config["test_cases"] if t["name"] == "检查 IMEI 格式")
    response = device.send_command(tc["command"], wait=tc["timeout"])
    assert re.search(tc["expected_pattern"], response), f"不匹配: {response}"
```

### 3. 在虚拟设备中添加指令支持

编辑 `scripts/virtual_device.py`，在 `COMMANDS` 字典中添加：

```python
COMMANDS = {
    "AT+VERSION": "v2.1.3",
    "AT+TEMP": "TEMP:36.5C",
    "AT+REBOOT": "Rebooting...",
    "AT+CSQ": "+CSQ: 20,99",       # 新增
    "AT+CGSN": "123456789012345",   # 新增
}
```

## 运行全部测试

```bash
# 单元测试（mock，瞬间完成）
pytest tests/test_utils.py -v

# 集成测试（需设备/模拟器运行）
pytest tests/test_device_info.py -v

# 全部测试
pytest -v
```

## 项目特色

- **双模式运行**：同一套测试代码，通过 `--device` 参数在真实硬件与模拟器间切换
- **YAML 驱动**：测试数据与代码分离，新增用例只需编辑配置文件
- **自动重试**：网络/串口异常时自动重试 2 次，提高稳定性
- **失败诊断**：测试失败时自动记录最后一次串口交互，附加到终端和 HTML 报告
- **HTML 报告**：pytest-html 生成自包含报告，包含失败详情与串口交互记录
