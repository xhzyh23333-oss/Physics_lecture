"""读取和解析 sources.yaml 配置文件。"""
from pathlib import Path
from typing import Any

import yaml


def load_sources(config_path: str = "sources.yaml") -> dict[str, Any]:
    """读取 sources.yaml，返回完整配置字典。"""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"sources.yaml not found: {config_path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_enabled_sources(config: dict[str, Any]) -> list[dict[str, Any]]:
    """返回所有 enabled=True 的来源列表。"""
    return [s for s in config.get("sources", []) if s.get("enabled", False)]
