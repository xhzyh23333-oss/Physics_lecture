#!/usr/bin/env python3
"""
PostToolUse Hook: 当 Write 工具写入 output/ 目录下的文件时，
自动更新对应 problem.yaml 的 status 字段。
"""
import json
import sys
from pathlib import Path

import yaml

# Status 状态机：文件扩展名 → 下一个状态
FILE_STATUS_MAP = {
    "script.md": "scripted",
    "animation.py": "animated",
    "animation.mp4": "rendered",
    "voice.mp3": "voiced",
    "final.mp4": "composed",
    "publish_log.yaml": "published",
}


def main():
    try:
        hook_input = json.loads(sys.stdin.read())
    except Exception:
        sys.exit(0)

    tool_name = hook_input.get("tool_name", "")
    tool_input = hook_input.get("tool_input", {})

    if tool_name != "Write":
        sys.exit(0)

    file_path = Path(tool_input.get("file_path", ""))

    # 只处理 output/ 目录下的文件
    parts = file_path.parts
    if "output" not in parts:
        sys.exit(0)

    output_idx = list(parts).index("output")
    if len(parts) <= output_idx + 2:
        sys.exit(0)

    problem_id = parts[output_idx + 1]
    filename = parts[-1]

    new_status = FILE_STATUS_MAP.get(filename)
    if not new_status:
        sys.exit(0)

    # 查找并更新 problem.yaml
    problems_dir = Path("problems")
    yaml_files = list(problems_dir.rglob(f"*{problem_id}*.yaml"))
    if not yaml_files:
        sys.exit(0)

    yaml_path = yaml_files[0]
    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if data.get("status") != new_status:
        data["status"] = new_status
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False)
        print(f"[hook] Updated {yaml_path.name}: status → {new_status}", file=sys.stderr)

    sys.exit(0)


if __name__ == "__main__":
    main()
