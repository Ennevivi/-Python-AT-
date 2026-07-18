import os
import re

from config.config_loader import load_test_cases


def test_firmware_version(device, capture_last_response):
    """验证固件版本指令返回预期内容。"""
    config_path = os.path.join(
        os.path.dirname(__file__), "..", "config", "test_cases.yaml"
    )
    config = load_test_cases(config_path)

    test_case = next(
        tc for tc in config["test_cases"] if tc["name"] == "检查固件版本"
    )

    response = device.send_command(test_case["command"], wait=test_case["timeout"])
    assert test_case["expected_in_response"] in response, (
        f"固件版本不匹配: 期望包含 {test_case['expected_in_response']!r}, "
        f"实际返回 {response!r}"
    )


def test_temperature_sensor(device, capture_last_response):
    """验证温度传感器返回格式符合预期正则。"""
    config_path = os.path.join(
        os.path.dirname(__file__), "..", "config", "test_cases.yaml"
    )
    config = load_test_cases(config_path)

    test_case = next(
        tc for tc in config["test_cases"] if tc["name"] == "检查温度传感器格式"
    )

    response = device.send_command(test_case["command"], wait=test_case["timeout"])
    match = re.search(test_case["expected_pattern"], response)
    assert match is not None, (
        f"温度格式不匹配: 期望匹配模式 {test_case['expected_pattern']!r}, "
        f"实际返回 {response!r}"
    )
