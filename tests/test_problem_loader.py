import yaml
import pytest
from pathlib import Path


def test_find_problem_yaml_returns_path(tmp_path):
    """find_problem_yaml 应在子目录树中找到对应 YAML 文件。"""
    d = tmp_path / "必修1" / "第一章-运动学"
    d.mkdir(parents=True)
    (d / "必修1-001.yaml").write_text("id: 必修1-001\n", encoding="utf-8")

    from scripts.lib.problem_loader import find_problem_yaml
    result = find_problem_yaml("必修1-001", problems_dir=str(tmp_path))

    assert result is not None
    assert result.name == "必修1-001.yaml"


def test_find_problem_yaml_returns_none_if_missing(tmp_path):
    """找不到时返回 None。"""
    from scripts.lib.problem_loader import find_problem_yaml
    assert find_problem_yaml("必修1-999", problems_dir=str(tmp_path)) is None


def test_load_problem_returns_dict(tmp_path):
    """load_problem 应加载并返回 YAML 字典。"""
    d = tmp_path / "必修1" / "第一章-运动学"
    d.mkdir(parents=True)
    problem = {"id": "必修1-001", "chapter": "第一章 运动学", "topic": "追及", "status": "pending"}
    (d / "必修1-001.yaml").write_text(yaml.dump(problem, allow_unicode=True), encoding="utf-8")

    from scripts.lib.problem_loader import load_problem
    result = load_problem("必修1-001", problems_dir=str(tmp_path))

    assert result["id"] == "必修1-001"
    assert result["chapter"] == "第一章 运动学"


def test_load_problem_raises_if_missing(tmp_path):
    """找不到题目时抛出 FileNotFoundError。"""
    from scripts.lib.problem_loader import load_problem
    with pytest.raises(FileNotFoundError, match="必修1-999"):
        load_problem("必修1-999", problems_dir=str(tmp_path))


def test_get_output_dir_returns_path():
    """get_output_dir 返回 output/<id>/ 路径。"""
    from scripts.lib.problem_loader import get_output_dir
    p = get_output_dir("必修1-001", output_base="output")
    assert p == Path("output") / "必修1-001"


def test_update_problem_status(tmp_path):
    """update_problem_status 应更新 YAML 文件中的 status 字段。"""
    import yaml
    d = tmp_path / "必修1" / "第一章-运动学"
    d.mkdir(parents=True)
    problem = {"id": "必修1-001", "status": "pending", "chapter": "第一章 运动学"}
    yaml_path = d / "必修1-001.yaml"
    yaml_path.write_text(yaml.dump(problem, allow_unicode=True), encoding="utf-8")

    from scripts.lib.problem_loader import update_problem_status
    update_problem_status("必修1-001", "scripted", problems_dir=str(tmp_path))

    updated = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    assert updated["status"] == "scripted"
