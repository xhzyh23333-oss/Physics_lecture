import pytest
import yaml
from pathlib import Path


def test_load_sources_returns_list(tmp_path):
    """load_sources 应返回 sources 列表。"""
    config = {
        "sources": [
            {"id": "test_pdf", "type": "pdf", "enabled": True, "path": "a.pdf"},
            {"id": "test_dir", "type": "directory", "enabled": False, "path": "b/"},
        ],
        "output_dir": "raw/",
        "candidates_dir": "candidates/",
    }
    cfg_file = tmp_path / "sources.yaml"
    cfg_file.write_text(yaml.dump(config, allow_unicode=True))

    from scripts.lib.sources import load_sources
    result = load_sources(str(cfg_file))

    assert len(result["sources"]) == 2
    assert result["output_dir"] == "raw/"
    assert result["candidates_dir"] == "candidates/"


def test_get_enabled_sources(tmp_path):
    """get_enabled_sources 只返回 enabled=True 的来源。"""
    config = {
        "sources": [
            {"id": "s1", "type": "pdf", "enabled": True, "path": "a.pdf"},
            {"id": "s2", "type": "directory", "enabled": False, "path": "b/"},
            {"id": "s3", "type": "directory", "enabled": True, "path": "c/"},
        ],
        "output_dir": "raw/",
        "candidates_dir": "candidates/",
    }
    cfg_file = tmp_path / "sources.yaml"
    cfg_file.write_text(yaml.dump(config, allow_unicode=True))

    from scripts.lib.sources import load_sources, get_enabled_sources
    cfg = load_sources(str(cfg_file))
    enabled = get_enabled_sources(cfg)

    assert len(enabled) == 2
    assert all(s["enabled"] for s in enabled)


def test_load_sources_file_not_found():
    """sources.yaml 不存在时抛出 FileNotFoundError。"""
    from scripts.lib.sources import load_sources
    with pytest.raises(FileNotFoundError):
        load_sources("nonexistent_sources.yaml")
