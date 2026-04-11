"""在 problems/ 目录中按 ID 查找、加载 problem.yaml，管理 output 目录。"""
from pathlib import Path
from typing import Optional

import yaml


def find_problem_yaml(problem_id: str, problems_dir: str = "problems") -> Optional[Path]:
    """在 problems/ 目录树中查找指定 ID 的 YAML 文件。"""
    for yaml_file in Path(problems_dir).rglob(f"{problem_id}.yaml"):
        return yaml_file
    return None


def load_problem(problem_id: str, problems_dir: str = "problems") -> dict:
    """加载 problem.yaml，找不到时抛出 FileNotFoundError。"""
    path = find_problem_yaml(problem_id, problems_dir)
    if path is None:
        raise FileNotFoundError(f"找不到题目 {problem_id}，请检查 problems/ 目录")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_output_dir(problem_id: str, output_base: str = "output") -> Path:
    """返回题目的输出目录路径（output/<id>/）。"""
    return Path(output_base) / problem_id


def update_problem_status(
    problem_id: str,
    new_status: str,
    problems_dir: str = "problems",
) -> None:
    """更新 problem.yaml 中的 status 字段。"""
    path = find_problem_yaml(problem_id, problems_dir)
    if path is None:
        raise FileNotFoundError(f"找不到题目 {problem_id}")
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    data["status"] = new_status
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
