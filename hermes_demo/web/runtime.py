"""运行时状态容器，避免 server 与各 API 模块之间的循环导入。"""

_runtime: dict[str, object] = {}


def get_runtime() -> dict[str, object]:
    return _runtime