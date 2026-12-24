#!/usr/bin/env python3
"""Validate and commit one chapter plus its structured summary.

Usage:
    python scripts/save_chapter.py --project ./my_novel --text-file draft.md --summary-file summary.json
"""

from __future__ import annotations

import argparse
import copy
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    SkillError,
    apply_summary,
    atomic_write_json,
    atomic_write_text,
    chapter_by_id,
    chapter_path,
    load_project,
    read_json,
    summary_path,
    utc_now,
    validate_summary,
    word_stats,
)


def append_log(project: Path, entry: dict) -> None:
    log_path = project / "logs" / "events.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="校验并保存一章正文和摘要")
    parser.add_argument("--project", required=True, help="项目目录")
    parser.add_argument("--chapter", type=int, help="章节号；默认使用 state.current_chapter")
    parser.add_argument("--text-file", required=True, help="章节正文文件（Markdown/纯文本）")
    parser.add_argument("--summary-file", required=True, help="章节摘要 JSON 文件")
    parser.add_argument("--dry-run", action="store_true", help="只校验，不写入文件")
    args = parser.parse_args()

    project = Path(args.project).expanduser().resolve()
    try:
        outline, state, _ = load_project(project)
        chapter_id = args.chapter if args.chapter is not None else state.get("current_chapter", 1)
        total = len(outline["chapters"])
        if chapter_id < 1 or chapter_id > total:
            raise SkillError(f"章节号超出范围：{chapter_id}（共 {total} 章）")
        if chapter_id != state.get("current_chapter", 1):
            raise SkillError(
                f"只能保存当前待写章节（state.current_chapter={state.get('current_chapter')}），"
                f"不能直接保存第 {chapter_id} 章。"
            )
        if chapter_path(project, chapter_id).exists():
            raise SkillError(f"第 {chapter_id} 章已保存；本项目不会自动覆盖已保存章节。")

        text_file = Path(args.text_file).expanduser().resolve()
        summary_file = Path(args.summary_file).expanduser().resolve()
        if not text_file.exists():
            raise SkillError(f"找不到正文文件：{text_file}")
        if not summary_file.exists():
            raise SkillError(f"找不到摘要文件：{summary_file}")

        text = text_file.read_text(encoding="utf-8")
        if not text.strip():
            raise SkillError("正文文件为空")
        summary_raw = read_json(summary_file)
        summary = validate_summary(summary_raw, chapter_id, outline, state)
        stats = word_stats(text)

        chapter = chapter_by_id(outline, chapter_id)
        warnings: list[str] = []
        target = chapter["word_target"]
        if stats["chinese_chars"] < target * 0.5:
            warnings.append(f"中文字符数 {stats['chinese_chars']} 低于目标 {target} 的 50%")
        if stats["chinese_chars"] > target * 1.5:
            warnings.append(f"中文字符数 {stats['chinese_chars']} 高于目标 {target} 的 150%")
        for term in chapter.get("must_include", []):
            if term not in text:
                warnings.append(f"must_include 未在正文中找到：{term}")
        for term in chapter.get("must_not", []):
            if term in text:
                warnings.append(f"must_not 指定内容出现在正文中：{term}")
        if chapter.get("characters"):
            missing = [name for name in chapter["characters"] if name not in text]
            for name in missing:
                warnings.append(f"本章指定人物未在正文中出现：{name}")

        new_state = copy.deepcopy(state)
        apply_warnings = apply_summary(new_state, outline, summary, chapter_id, stats)
        warnings.extend(apply_warnings)
        if chapter_id == total:
            warnings.append("这是大纲的最后一章；保存后项目进入完成状态。")

        result = {
            "ok": True,
            "dry_run": bool(args.dry_run),
            "chapter": chapter_id,
            "title": chapter["title"],
            "next_chapter": new_state.get("current_chapter"),
            "stats": stats,
            "warnings": warnings,
            "summary": summary,
        }

        if args.dry_run:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0

        text_path = chapter_path(project, chapter_id)
        summary_path_ = summary_path(project, chapter_id)
        state_path = project / "state.json"

        logs_dir = project / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        backup_path = logs_dir / f"state_before_ch{chapter_id:03d}.json"
        if state_path.exists():
            shutil.copy2(state_path, backup_path)

        if not text.endswith("\n"):
            text += "\n"
        atomic_write_text(text_path, text)
        atomic_write_json(summary_path_, summary)
        atomic_write_json(state_path, new_state)

        log_entry = {
            "timestamp": utc_now(),
            "event": "chapter_saved",
            "chapter": chapter_id,
            "title": chapter["title"],
            "chinese_chars": stats["chinese_chars"],
            "warnings": warnings,
        }
        append_log(project, log_entry)

        result["saved"] = {
            "chapter_file": str(text_path),
            "summary_file": str(summary_path_),
            "state_file": str(state_path),
            "backup_file": str(backup_path),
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