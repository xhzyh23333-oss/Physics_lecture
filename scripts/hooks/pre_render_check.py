#!/usr/bin/env python3
"""
PreToolUse Hook: 在执行 Bash 命令前，检查 manim 渲染命令
是否使用了正确的输出路径。
"""
import json
import sys


def main():
    try:
        hook_input = json.loads(sys.stdin.read())
    except Exception:
        sys.exit(0)

    tool_name = hook_input.get("tool_name", "")
    tool_input = hook_input.get("tool_input", {})

    if tool_name != "Bash":
        sys.exit(0)

    command = tool_input.get("command", "")

    if "manim" not in command:
        sys.exit(0)

    # 检查必须指定输出目录
    if "--media_dir" not in command and "-o" not in command:
        print(
            json.dumps({
                "decision": "block",
                "reason": (
                    "Manim 渲染命令必须指定输出目录。"
                    "请使用: manim --media_dir output/<id>/ animation.py <SceneName>"
                )
            })
        )
        sys.exit(0)

    sys.exit(0)


if __name__ == "__main__":
    main()
