import yaml
import os


def load_test_cases(path):
    """加载 YAML 测试用例文件并返回字典。

    Args:
        path: YAML 文件路径。

    Returns:
        解析后的字典，包含 test_cases 列表。
    """
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data


if __name__ == "__main__":
    config_path = os.path.join(os.path.dirname(__file__), "test_cases.yaml")
    config = load_test_cases(config_path)
    test_cases = config.get("test_cases", [])
    print(f"加载了 {len(test_cases)} 个测试用例:")
    for tc in test_cases:
        print(f"  - {tc['name']}: {tc['command']}")
