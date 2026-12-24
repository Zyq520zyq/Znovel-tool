#!/usr/bin/env python3
"""Show project progress and open threads."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    OPEN_FORESHADOWING,
    SkillError,
    chapter_by_id,
    load_project,
)


def build_status(project: Path) -> dict:
    outline, state, _ = load_project(project)
    total = len(outline["chapters"])
    current = state.get("current_chapter", 1)
    written = sorted(int(cid) for cid in state.get("chapters", {}))
    open_fs = []
    for item in state.get("foreshadowing", []):
        if item.get("status") not in OPEN_FORESHADOWING:
            continue
        due = item.get("due_chapter", 0)
        open_fs.append(
            {
                "id": item.get("id"),
                "status": item.get("status"),
                "due_chapter": due,
                "importance": item.get("importance"),
                "setup": item.get("setup"),
                "overdue": due < current,
                "due_soon": current <= due <= current + 2,
            }
        )
    current_outline = None
    if 1 <= current <= total:
        chapter = chapter_by_id(outline, current)
        current_outline = {
            "chapter": chapter["id"],
            "title": chapter["title"],
            "goal": chapter["goal"],
            "word_target": chapter["word_target"],
            "plant": chapter["plant"],
            "payoff": chapter["payoff"],
        }
    last_summary = None
    if written:
        last = state.get("summaries", {}).get(str(written[-1]))
        if last:
            last_summary = {
                "chapter": written[-1],
                "summary": last.get("summary", ""),
                "events": last.get("events", []),
            }
    return {
        "project": str(project),
        "title": outline["meta"]["title"],
        "outline_version": (state.get("outline") or {}).get("version"),
        "total_chapters": total,
        "written_chapters": written,
        "current_chapter": current if current <= total else None,
        "complete": current > total,
        "current_outline": current_outline,
        "open_foreshadowing": open_fs,
        "open_threads": state.get("open_threads", []),
        "last_summary": last_summary,
        "arc_summary": state.get("arc_summary", ""),
    }


def render_human(data: dict) -> str:
    lines: list[str] = []
    lines.append(f"项目：{data['title']}")
    lines.append(f"大纲版本：{data['outline_version']}")
    lines.append(f"进度：{len(data['written_chapters'])}/{data['total_chapters']} 章已写")
    if data["complete"]:
        lines.append("状态：全部章节已完成")
    else:
        item = data["current_outline"]
        lines.append(f"下一章：第 {item['chapter']} 章《{item['title']}》")
        lines.append(f"目标：{item['goal']}")
        lines.append(f"目标字数：{item['word_target']}")
        if item.get("plant"):
            lines.append(f"本章要埋：{', '.join(item['plant'])}")
        if item.get("payoff"):
            lines.append(f"本章要回收：{', '.join(item['payoff'])}")
    if data["open_foreshadowing"]:
        lines.append("")
        lines.append("未回收伏笔：")
        for item in data["open_foreshadowing"]:
            flags = []
            if item["overdue"]:
                flags.append("已过期")
            elif item["due_soon"]:
                flags.append("即将到期")
            flag_text = f" [{'/'.join(flags)}]" if flags else ""
            lines.append(f"- {item['id']} [{item['status']}] due={item['due_chapter']}{flag_text} {item['setup']}")
    if data["open_threads"]:
        lines.append("")
        lines.append("未解线索：")
        for thread in data["open_threads"]:
            lines.append(f"- {thread}")
    if data["last_summary"]:
        lines.append("")
        lines.append(f"上一章摘要（第 {data['last_summary']['chapter']} 章）：")
        lines.append(data["last_summary"]["summary"])
    if data["arc_summary"]:
        lines.append("")
        lines.append("当前篇章摘要：")
        lines.append(data["arc_summary"])
    if not data["complete"]:
        lines.append("")
        lines.append("下一步：")
        lines.append(f"python scripts/get_context.py --project {data['project']}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="查看项目进度")
    parser.add_argument("--project", required=True, help="项目目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()

    project = Path(args.project).expanduser().resolve()
    try:
        data = build_status(project)
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(render_human(data))
        return 0
    except SkillError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"未预期错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())