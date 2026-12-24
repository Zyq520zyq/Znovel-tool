from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL_ROOT / "scripts"
RESOURCES = SKILL_ROOT / "resources"
# Keep test projects inside the workspace: some Windows sandboxes block
# subprocesses from writing to the system temp directory.
TEST_TMP_ROOT = SKILL_ROOT / ".test-tmp"


class WorkflowTest(unittest.TestCase):
    def setUp(self) -> None:
        TEST_TMP_ROOT.mkdir(parents=True, exist_ok=True)
        # Do not use tempfile.TemporaryDirectory here: on this Windows sandbox
        # its owner-only directory ACL prevents child processes from writing.
        self.root = TEST_TMP_ROOT / f"run-{uuid.uuid4().hex[:10]}"
        self.root.mkdir(parents=True, exist_ok=True)
        self.project = self.root / "my_novel"
        self.env = os.environ.copy()
        self.env["PYTHONUTF8"] = "1"
        self.env["PYTHONIOENCODING"] = "utf-8"

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def run_script(self, name: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / name), *args],
            cwd=str(SKILL_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=self.env,
        )

    def write_file(self, name: str, content: str) -> Path:
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        return path

    def init_project(self) -> dict:
        result = self.run_script(
            "init_project.py",
            "--outline",
            str(RESOURCES / "outline.example.yaml"),
            "--project",
            str(self.project),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_full_workflow(self) -> None:
        init_data = self.init_project()
        self.assertTrue(init_data["ok"])
        self.assertEqual(init_data["title"], "雾港来信")
        self.assertEqual(init_data["chapters"], 3)
        self.assertEqual(init_data["foreshadowing"], 2)

        outline_hash_before = hashlib.sha256((self.project / "outline.yaml").read_bytes()).hexdigest()

        context1 = self.run_script("get_context.py", "--project", str(self.project), "--chapter", "1")
        self.assertEqual(context1.returncode, 0, context1.stderr)
        context1_data = json.loads(context1.stdout)
        self.assertEqual(context1_data["chapter"]["id"], 1)
        self.assertIn("F001", [item["id"] for item in context1_data["foreshadowing"]])
        self.assertEqual(context1_data["previous_chapter_tail"], "")

        draft1 = self.write_file(
            "draft1.md",
            "雾港的雨下了整夜。林舟在修船厂的灯下拆开一封被海水泡过的信。"
            "那是姐姐林晚寄来的最后一封信，信纸上只剩“灯塔”和“钟声”几个字。"
            "他把信贴在胸口，听见港口传来一声钟响。",
        )
        summary1 = self.root / "summary1.json"
        shutil.copyfile(RESOURCES / "chapter_summary.example.json", summary1)

        dry = self.run_script(
            "save_chapter.py",
            "--project",
            str(self.project),
            "--text-file",
            str(draft1),
            "--summary-file",
            str(summary1),
            "--dry-run",
        )
        self.assertEqual(dry.returncode, 0, dry.stderr)
        dry_data = json.loads(dry.stdout)
        self.assertTrue(dry_data["dry_run"])
        self.assertFalse((self.project / "chapters" / "ch001.md").exists())

        saved = self.run_script(
            "save_chapter.py",
            "--project",
            str(self.project),
            "--text-file",
            str(draft1),
            "--summary-file",
            str(summary1),
        )
        self.assertEqual(saved.returncode, 0, saved.stderr)
        saved_data = json.loads(saved.stdout)
        self.assertTrue(saved_data["ok"])
        self.assertEqual(saved_data["next_chapter"], 2)

        state = json.loads((self.project / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["current_chapter"], 2)
        self.assertIn("1", state["chapters"])
        self.assertEqual(state["foreshadowing"][0]["status"], "planted")
        self.assertIn("姐姐的信中提到灯塔和钟声", state["characters"]["林舟"]["knows"])
        self.assertIn("查明林晚失踪真相", state["open_threads"])
        self.assertEqual(state["arc_summary"], "林舟收到姐姐最后一封信，循着灯塔和钟声开始调查。")
        self.assertTrue((self.project / "summaries" / "ch001.json").exists())

        status1 = self.run_script("status.py", "--project", str(self.project), "--json")
        self.assertEqual(status1.returncode, 0, status1.stderr)
        status1_data = json.loads(status1.stdout)
        self.assertEqual(status1_data["current_chapter"], 2)
        self.assertEqual({item["id"] for item in status1_data["open_foreshadowing"]}, {"F001", "F002"})

        context2 = self.run_script("get_context.py", "--project", str(self.project), "--chapter", "2")
        self.assertEqual(context2.returncode, 0, context2.stderr)
        context2_data = json.loads(context2.stdout)
        self.assertEqual(context2_data["recent_summaries"][0]["chapter"], 1)
        self.assertTrue(context2_data["previous_chapter_tail"])
        self.assertEqual(context2_data["chapter"]["plant"], ["F002"])

        draft2 = self.write_file(
            "draft2.md",
            "林舟在旧灯塔门口停下。顾岚从阴影里走出来，问他为什么来这里。"
            "两人都没有说实话。灯塔顶层的钟忽然响了一声。",
        )
        summary2 = self.write_file(
            "summary2.json",
            json.dumps(
                {
                    "chapter": 2,
                    "summary": "林舟来到旧灯塔，遇到顾岚。两人互相试探，都隐瞒了部分信息。灯塔顶层传来钟声。",
                    "events": ["林舟到旧灯塔", "顾岚出现", "两人互相试探", "灯塔顶层传来钟声"],
                    "character_updates": [
                        {
                            "name": "顾岚",
                            "state": "开始怀疑林舟知道更多",
                            "knows_add": ["林舟也在调查林晚失踪案"],
                        }
                    ],
                    "new_characters": [],
                    "new_facts": [
                        {"fact": "旧灯塔顶层的钟会在无人时响起", "evidence": "灯塔顶层的钟忽然响了一声"}
                    ],
                    "timeline_events": [
                        {"time": "夜里", "event": "林舟与顾岚在旧灯塔相遇", "evidence": "顾岚从阴影里走出来"}
                    ],
                    "foreshadowing_updates": [
                        {"id": "F002", "status": "planted", "evidence": "顾岚从阴影里走出来，问他为什么来这里。"}
                    ],
                    "threads_add": ["顾岚与林晚的旧关系"],
                    "threads_resolve": [],
                    "arc_summary": "林舟在灯塔遇到顾岚，两人互相试探。",
                },
                ensure_ascii=False,
            ),
        )
        saved2 = self.run_script(
            "save_chapter.py",
            "--project",
            str(self.project),
            "--text-file",
            str(draft2),
            "--summary-file",
            str(summary2),
        )
        self.assertEqual(saved2.returncode, 0, saved2.stderr)
        saved2_data = json.loads(saved2.stdout)
        self.assertEqual(saved2_data["next_chapter"], 3)
        state2 = json.loads((self.project / "state.json").read_text(encoding="utf-8"))
        self.assertEqual(state2["foreshadowing"][1]["status"], "planted")

        draft3 = self.write_file(
            "draft3.md",
            "夜里，林舟再次回到灯塔。他在灯塔地下找到姐姐留下的航海记录。"
            "记录最后一页写着第三个人的名字。",
        )
        invalid_summary3 = self.write_file(
            "summary3_invalid.json",
            json.dumps(
                {
                    "chapter": 3,
                    "summary": "林舟在灯塔地下找到航海记录，发现第三个人的名字。",
                    "events": ["林舟找到航海记录", "发现第三个人的名字"],
                    "foreshadowing_updates": [
                        {"id": "F001", "status": "resolved", "evidence": "他在灯塔地下找到姐姐留下的航海记录。"}
                    ],
                },
                ensure_ascii=False,
            ),
        )
        invalid = self.run_script(
            "save_chapter.py",
            "--project",
            str(self.project),
            "--text-file",
            str(draft3),
            "--summary-file",
            str(invalid_summary3),
        )
        self.assertEqual(invalid.returncode, 2, invalid.stderr)
        self.assertIn("F002", invalid.stderr)
        self.assertEqual(
            json.loads((self.project / "state.json").read_text(encoding="utf-8"))["current_chapter"], 3
        )

        valid_summary3 = self.write_file(
            "summary3.json",
            json.dumps(
                {
                    "chapter": 3,
                    "summary": "林舟在灯塔地下找到姐姐留下的航海记录，并发现第三个人的名字。顾岚赶到，两人决定合作。",
                    "events": ["林舟找到航海记录", "顾岚赶到", "两人决定合作", "发现第三个人的名字"],
                    "character_updates": [
                        {
                            "name": "林舟",
                            "state": "与顾岚结盟，继续追查第三个人",
                            "knows_add": ["航海记录中出现了第三个人的名字"],
                        }
                    ],
                    "new_characters": [],
                    "new_facts": [
                        {"fact": "航海记录最后一页有第三个人的名字", "evidence": "记录最后一页写着第三个人的名字。"}
                    ],
                    "timeline_events": [
                        {"time": "夜里", "event": "林舟在灯塔地下找到航海记录", "evidence": "他在灯塔地下找到姐姐留下的航海记录。"}
                    ],
                    "foreshadowing_updates": [
                        {"id": "F001", "status": "resolved", "evidence": "他在灯塔地下找到姐姐留下的航海记录。"},
                        {"id": "F002", "status": "resolved", "evidence": "顾岚赶到，两人决定合作。"}
                    ],
                    "threads_add": ["第三个人是谁"],
                    "threads_resolve": ["查明林晚失踪真相", "顾岚与林晚的旧关系"],
                    "arc_summary": "林舟与顾岚在灯塔地下找到航海记录，发现第三个人。"
                },
                ensure_ascii=False,
            ),
        )
        saved3 = self.run_script(
            "save_chapter.py",
            "--project",
            str(self.project),
            "--text-file",
            str(draft3),
            "--summary-file",
            str(valid_summary3),
        )
        self.assertEqual(saved3.returncode, 0, saved3.stderr)
        saved3_data = json.loads(saved3.stdout)
        self.assertEqual(saved3_data["next_chapter"], 4)

        status_final = self.run_script("status.py", "--project", str(self.project), "--json")
        self.assertEqual(status_final.returncode, 0, status_final.stderr)
        status_final_data = json.loads(status_final.stdout)
        self.assertTrue(status_final_data["complete"])
        self.assertEqual(status_final_data["written_chapters"], [1, 2, 3])

        outline_hash_after = hashlib.sha256((self.project / "outline.yaml").read_bytes()).hexdigest()
        self.assertEqual(outline_hash_before, outline_hash_after)

    def test_unknown_foreshadowing_id_is_rejected(self) -> None:
        self.init_project()
        draft = self.write_file("draft.md", "林舟在灯塔下停住。")
        summary = self.write_file(
            "summary.json",
            json.dumps(
                {
                    "chapter": 1,
                    "summary": "林舟来到灯塔。",
                    "events": ["林舟来到灯塔"],
                    "foreshadowing_updates": [
                        {"id": "F999", "status": "planted", "evidence": "林舟在灯塔下停住。"}
                    ],
                },
                ensure_ascii=False,
            ),
        )
        result = self.run_script(
            "save_chapter.py",
            "--project",
            str(self.project),
            "--text-file",
            str(draft),
            "--summary-file",
            str(summary),
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("未知伏笔", result.stderr)

    def test_outline_hash_mismatch_is_detected(self) -> None:
        self.init_project()
        outline = self.project / "outline.yaml"
        outline.write_text(outline.read_text(encoding="utf-8") + "\n# 人工改动\n", encoding="utf-8")
        result = self.run_script("get_context.py", "--project", str(self.project))
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("不一致", result.stderr)


if __name__ == "__main__":
    unittest.main()