"""v0.2.1 Studio 多板语义 Diff 适配与键盘可访问性回归。

- 后端契约：真实 fix_contract.semantic_diff 的多板输出经 StudioState._diff / state_payload
  原样保留 semantic_key + scope + 原始 object_id（studio.py 无需额外改序列化）。
- 浏览器：tests/studio_v021_diff.mjs 在真实 Chrome/CDP 中验证多板分行/非预期标记/
  Tab-Enter-Space/aria-expanded-pressed/匿名控件/对比度/单板不回归。
"""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from eprj3_doctor.fix_contract import semantic_diff
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.studio import StudioState

ROOT = Path(__file__).resolve().parents[1]
MULTIBOARD = ROOT / "tests" / "fixtures" / "multiboard-scope" / "project"


def _changed_multiboard_after() -> tuple[dict, dict]:
    """真实双板 fixture：两板同 raw id 的 R1 分别右移 1/4mm，R1 焊盘同步移动。"""
    before = parse_eprj3_project(MULTIBOARD).to_dict()
    after = copy.deepcopy(before)
    r1 = [c for c in after["pcb"]["components"] if c.get("designator") == "R1"]
    if len(r1) != 2 or r1[0]["id"] != r1[1]["id"] or r1[0]["pcb_uuid"] == r1[1]["pcb_uuid"]:
        raise AssertionError("multiboard-scope fixture 不再包含两板同 raw id 的 R1")
    r1[0]["x_mm"] += 1
    r1[1]["x_mm"] += 4
    for pad in after["pcb"]["pads"]:
        if pad.get("component_designator") == "R1":
            pad["center_x_mm"] += 1 if pad["pcb_uuid"] == r1[0]["pcb_uuid"] else 4
    return before, after


class StudioDiffBackendContractTests(unittest.TestCase):
    def test_real_multiboard_semantic_diff_passthrough_keeps_scope_fields(self):
        before, after = _changed_multiboard_after()
        state = StudioState(MULTIBOARD)
        state.after_ir = after
        payload = state.state_payload()
        # 经 state_payload 的 JSON 序列化往返，确认没有在 Studio API 层丢字段。
        payload = json.loads(json.dumps(payload, ensure_ascii=False))
        diff = payload["diff"]
        self.assertEqual(payload["meta"]["mode"], "compare")
        sd = diff["semantic_diff"]
        self.assertEqual(sd["scope_model"]["multi_board"], True)
        direct = semantic_diff(before, after)
        self.assertEqual(sd["changes"], direct["changes"])
        self.assertEqual(sd["unexpected_changes"], direct["unexpected_changes"])
        self.assertGreaterEqual(len(sd["changes"]), 6)
        for row in sd["changes"] + sd["unexpected_changes"] + sd["added_objects"] + sd["deleted_objects"]:
            self.assertIsInstance(row.get("semantic_key"), str)
            self.assertTrue(row["semantic_key"])
            self.assertIsInstance(row.get("scope"), dict)
            self.assertIn(row["scope"].get("kind"), ("pcb", "schematic", "legacy", "unscoped"))
            self.assertIn("object_id", row)
        comp = [c for c in sd["changes"] if c["category"] == "components"]
        self.assertEqual(len(comp), 2)
        self.assertEqual(comp[0]["object_id"], comp[1]["object_id"], "原始 object_id 必须保留为两板相同的 raw id")
        self.assertNotEqual(comp[0]["semantic_key"], comp[1]["semantic_key"])
        self.assertEqual(comp[0]["semantic_key"], f"pcb:{comp[0]['scope']['pcb_uuid']}:components:{comp[0]['object_id']}")
        self.assertEqual({c["scope"]["scope_id"] for c in comp}, {c["scope"]["pcb_uuid"] for c in comp})
        self.assertEqual(len({c["scope"]["scope_id"] for c in comp}), 2)
        # 两板同 raw id 的 pad 变化也各自保留 semantic_key/scope，不能被后端或 API 合并。
        pads = [c for c in sd["changes"] if c["category"] == "pads"]
        self.assertGreaterEqual(len(pads), 4)
        self.assertEqual(len({p["semantic_key"] for p in pads}), len(pads))
        self.assertGreaterEqual(len({p["scope"]["scope_id"] for p in pads}), 2)

    def test_single_board_real_diff_keeps_legacy_compatible_keys_and_schema(self):
        good = ROOT / "tests" / "fixtures" / "good-board" / "project"
        before = parse_eprj3_project(good).to_dict()
        after = copy.deepcopy(before)
        comp = next(c for c in after["pcb"]["components"] if c.get("designator") == "R1")
        comp["x_mm"] += 2
        for pad in after["pcb"]["pads"]:
            if pad.get("component_designator") == "R1":
                pad["center_x_mm"] += 2
        sch = next(c for c in after["schematics"]["components"] if c.get("designator") == "R1")
        sch["value"] = "X-changed"
        sd = semantic_diff(before, after)
        self.assertEqual(sd["scope_model"]["multi_board"], False)
        kinds = {c["scope"]["kind"] for c in sd["changes"]}
        self.assertEqual(kinds, {"pcb", "schematic"})
        pcb_comp = next(c for c in sd["changes"] if c["category"] == "components" and c["scope"]["kind"] == "pcb")
        self.assertEqual(pcb_comp["semantic_key"], f"pcb:{pcb_comp['scope']['pcb_uuid']}:components:{pcb_comp['object_id']}")
        sch_comp = [c for c in sd["changes"] if c["category"] == "components" and c["scope"]["kind"] == "schematic"]
        self.assertGreaterEqual(len(sch_comp), 2, "原理图 value 与 effective_identity 应为同一 semantic_key 的两个字段变化")
        self.assertEqual(len({c["semantic_key"] for c in sch_comp}), 1)
        self.assertTrue(sch_comp[0]["semantic_key"].startswith(f"schematic:{sch_comp[0]['scope']['page_uuid']}:components:"))


class ChromiumV021DiffA11yTests(unittest.TestCase):
    def test_real_chrome_cdp_multiboard_diff_keyboard_accessibility(self):
        if os.environ.get("EPRJ3_SKIP_BROWSER") == "1":
            self.skipTest("EPRJ3_SKIP_BROWSER=1")
        node = shutil.which("node") or next(
            (p for p in (r"C:\Program Files\nodejs\node.exe", r"C:\Program Files (x86)\nodejs\node.exe") if Path(p).is_file()), None)
        browsers = [
            os.environ.get("EPRJ3_CHROME", ""),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ]
        if not node or not any(p and Path(p).is_file() for p in browsers):
            self.skipTest("未找到 Node 或 Chrome/Edge，真实浏览器层未执行")
        script = ROOT / "tests" / "studio_v021_diff.mjs"
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
        proc = subprocess.run(
            [node, str(script)], cwd=ROOT, env=env, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=180,
        )
        details = f"exit={proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        self.assertEqual(proc.returncode, 0, details)
        match = re.search(r"Chromium V021 Diff CDP: (\d+) passed, 0 failed", proc.stdout)
        self.assertIsNotNone(match, details)
        self.assertGreaterEqual(int(match.group(1)), 8, details)
        for title in (
            "按 semantic_key 分两行", "Tab→Enter→Tab→Space", "增删保留 semantic_key",
            "正常单板旧载荷回退兼容", "正常单板新契约", "真实 fix_contract.semantic_diff 双板载荷",
            "真实 fix_contract.semantic_diff 单板混合", "未命名控件",
        ):
            self.assertIn(title, proc.stdout, details)


if __name__ == "__main__":
    unittest.main(verbosity=2)
