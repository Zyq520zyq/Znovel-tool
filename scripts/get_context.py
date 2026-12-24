#!/usr/bin/env python3
"""Print the compact context for the next chapter.

Usage:
    python scripts/get_context.py --project ./my_novel
    python scripts/get_context.py --project ./my_novel --chapter 3
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import SkillError, build_context  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="获取当前章节的续写上下文")
    parser.add_argument("--project", required=True, help="项目目录")
    parser.add_argument("--chapter", type=int, help="章节号；默认使用 state.current_chapter")
    parser.add_argument("--recent", type=int, default=3, help="包含最近几章摘要")
    parser.add_argument("--tail-chars", type=int, default=800, help="包含上一章末尾多少字符")
    parser.add_argument("--lookahead", type=int, default=2, help="提前多少章检查伏笔到期")
    parser.add_argument("--compact", action="store_true", help="输出紧凑 JSON")
    args = parser.parse_args()

    project = Path(args.project).expanduser().resolve()
    try:
        context = build_context(
            project,
            chapter_id=args.chapter,
            recent=max(0, args.recent),
            tail_chars=max(0, args.tail_chars),
            lookahead=max(0, args.lookahead),
        )
        print(json.dumps(context, ensure_ascii=False, indent=None if args.compact else 2))
        return 0
    except SkillError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"未预期错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())