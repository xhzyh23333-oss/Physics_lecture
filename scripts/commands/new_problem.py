"""physics new-problem — 从 candidates.yaml 选中条目生成 problem.yaml。"""
import json
from datetime import date
from pathlib import Path

import typer
import yaml
from rich.console import Console

app = typer.Typer()
console = Console()


def _safe_dirname(name: str) -> str:
    return name.replace(" ", "-").replace("/", "-")


@app.callback(invoke_without_command=True)
def new_problem(
    problem_id: str = typer.Option(..., "--id", help="题目 ID，如 '必修1-001'"),
    from_candidate: str = typer.Option("", help="candidates.yaml 路径，自动导入第一个 selected=True 的条目"),
    problems_dir: str = typer.Option("problems", help="题库根目录"),
):
    """从 candidates.yaml 选中的条目生成 problem.yaml，正式录入题库。"""
    if not from_candidate:
        console.print("[red]错误：请通过 --from-candidate 指定 candidates.yaml 路径[/red]")
        raise typer.Exit(code=1)

    candidates_path = Path(from_candidate)
    if not candidates_path.exists():
        console.print(f"[red]错误：candidates 文件不存在：{from_candidate}[/red]")
        raise typer.Exit(code=1)

    with open(candidates_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    selected = [c for c in data.get("candidates", []) if c.get("selected")]
    if not selected:
        console.print("[red]错误：没有 selected=True 的候选题目，请先编辑 candidates.yaml[/red]")
        raise typer.Exit(code=1)

    candidate = selected[0]
    console.print(f"导入：{candidate['topic']} (难度 {candidate['difficulty']}★)")

    # 读取原始题目文本
    raw_ref = candidate.get("raw_ref", "")
    raw_text = ""
    if raw_ref and Path(raw_ref).exists():
        raw_json = json.loads(Path(raw_ref).read_text(encoding="utf-8"))
        raw_text = raw_json.get("raw_text", "")
        chapter = raw_json.get("chapter", "")
    else:
        chapter = ""

    # 推断存放路径：problems/<必修X>/<第X章-XXX>/<problem_id>.yaml
    parts = problem_id.split("-")
    book = parts[0] if parts else "必修1"
    chapter_dir = _safe_dirname(chapter) if chapter else "第一章-运动学"
    out_dir = Path(problems_dir) / book / chapter_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{problem_id}.yaml"

    problem = {
        "id": problem_id,
        "chapter": chapter or "（待填写）",
        "topic": candidate["topic"],
        "difficulty": candidate["difficulty"],
        "textbook_ref": "人教版必修1（待填写）",
        "problem_text": raw_text or "（待填写）",
        "solution_steps": [
            {"step": "审题：圈出关键信息", "content": "已知：\n求："},
            {"step": "建立物理模型", "content": ""},
            {"step": "列方程求解", "content": ""},
            {"step": "验算", "content": ""},
        ],
        "key_formula": [],
        "key_points": [candidate["topic"]],
        "status": "pending",
        "created_at": date.today().isoformat(),
        "published_at": None,
        "bilibili_bvid": None,
        "douyin_vid": None,
    }

    with open(out_file, "w", encoding="utf-8") as f:
        yaml.dump(problem, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    console.print(f"[green]✓ 已生成：{out_file}[/green]")
    console.print("[yellow]请打开 problem.yaml 补充 solution_steps 和 key_formula[/yellow]")
