from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import yaml


SKILL_ROOT = Path(__file__).resolve().parents[1]


class ManifestTest(unittest.TestCase):
    def test_skill_md_frontmatter(self) -> None:
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"), "SKILL.md 必须以 YAML frontmatter 开头")
        _, frontmatter, body = text.split("---", 2)
        meta = yaml.safe_load(frontmatter)
        self.assertIsInstance(meta, dict)
        self.assertEqual(meta.get("name"), "novel-continuation")
        self.assertTrue(meta.get("description"))
        self.assertIn("续写", meta["description"])
        self.assertIn("伏笔", meta["description"])
        self.assertTrue(body.strip())

    def test_ms_agent_compatibility(self) -> None:
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        # MS-Agent's schema parser uses this frontmatter pattern.
        match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
        self.assertIsNotNone(match, "MS-Agent 需要以 --- 包住的 YAML frontmatter")
        meta = yaml.safe_load(match.group(1))
        # MS-Agent uses the directory name as skill_id; keep it aligned with name.
        self.assertEqual(SKILL_ROOT.name, meta.get("name"))
        self.assertLessEqual(len(str(meta.get("name"))), 64)
        self.assertLessEqual(len(str(meta.get("description"))), 1024)

    def test_only_one_skill_md_at_root(self) -> None:
        found = []
        for path in SKILL_ROOT.rglob("SKILL.md"):
            rel = path.relative_to(SKILL_ROOT)
            if any(part in {".test-tmp", "__pycache__", ".venv", "venv"} for part in rel.parts):
                continue
            found.append(rel)
        self.assertEqual(found, [Path("SKILL.md")])

    def test_required_files_exist(self) -> None:
        required = [
            "SKILL.md",
            "reference.md",
            "README.md",
            "PUBLISH.md",
            "requirements.txt",
            "scripts/common.py",
            "scripts/init_project.py",
            "scripts/get_context.py",
            "scripts/save_chapter.py",
            "scripts/status.py",
            "resources/outline.example.yaml",
            "resources/chapter_summary.example.json",
            "resources/chapter_summary.schema.json",
            "resources/state.schema.json",
        ]
        for rel in required:
            self.assertTrue((SKILL_ROOT / rel).is_file(), f"缺少文件：{rel}")

    def test_resources_parse(self) -> None:
        outline = yaml.safe_load((SKILL_ROOT / "resources" / "outline.example.yaml").read_text(encoding="utf-8"))
        self.assertEqual(outline["meta"]["title"], "雾港来信")
        self.assertEqual(len(outline["volumes"][0]["chapters"]), 3)
        for name in ("chapter_summary.example.json", "chapter_summary.schema.json", "state.schema.json"):
            json.loads((SKILL_ROOT / "resources" / name).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()