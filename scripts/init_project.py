#!/usr/bin/env python3
"""Initialize a novel project from a structured outline.

Usage:
    python scripts/init_project.py --outline resources/outline.example.yaml --project ./my_novel
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    SkillError,
    atomic_write_json,
    load_outline,
    make_initial_state,
    read_json,
    sha256_file,
    utc_now,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="初始化小说续写项目")
    parser.add_argument("--outline", required=True, help="结构化大纲 YAML 文件")
    parser.add_argument("--project", required=True, help="项目目录")
    parser.add_argument("--force", action="store_true", help="项目已存在时强制重新初始化（旧状态会备份）")
    args = parser.parse_args()

    source = Path(args.outline).expanduser().resolve()
    project = Path(args.project).expanduser().resolve()
    outline_target = project / "outline.yaml"
    state_target = project / "state.json"

    try:
        if not source.exists():
            raise SkillError(f"找不到大纲文件：{source}")

        if state_target.exists() and not args.force:
            raise SkillError(
                f"项目状态已存在：{state_target}\n"
                "如果只是想继续写，请不要重新初始化；如果确定要重来，请加 --force（旧 state 会备份）。"
            )
        if outline_target.exists() and source != outline_target and not args.force:
            raise SkillError(
                f"项目目录已有 outline.yaml：{outline_target}\n"
                "如果要用新的大纲初始化，请使用 --force；旧状态会备份。"
            )

        outline = load_outline(source)

        project.mkdir(parents=True, exist_ok=True)
        for subdir in ("chapters", "summaries", "logs"):
            (project / subdir).mkdir(parents=True, exist_ok=True)

        if args.force and state_target.exists():
            backup = project / "logs" / f"state.backup.{utc_now().replace(':', '-')}.json"
            shutil.copy2(state_target, backup)
            print(f"已备份旧状态：{backup}", file=sys.stderr)

        if source != outline_target:
            shutil.copyfile(source, outline_target)

        outline_hash = sha256_file(outline_target)
        state = make_initial_state(outline, outline_hash)
        atomic_write_json(state_target, state)

        result = {
            "ok": True,
            "project": str(project),
            "title": outline["meta"]["title"],
            "chapters": len(outline["chapters"]),
            "foreshadowing": len(outline["foreshadowing"]),
            "current_chapter": state["current_chapter"],
            "outline_sha256": outline_hash,
            "state_file": str(state_target),
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except SkillError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"未预期错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())