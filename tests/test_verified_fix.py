"""Verified Fix「工程语义 Diff 与修复验收」负向用例为主的契约测试。

核心命题：告警归零 ≠ 电路正确。本文件验证 verify_fix 能独立拦截
「删器件 / 关规则 / 换网络」等假修复，并对真修复 / 白名单 / 部分修复 / 行号漂移
给出正确 verdict。覆盖 fix_contract.semantic_diff / verify_fix 与 MCP verify_fix 工具
及只读安全护栏。
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor import fix_contract, mcp_server
from eprj3_doctor.apply_fix import apply_actions
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
SILK_OVER_PAD = FIXTURES / "silk-over-pad" / "project"
GOOD_BOARD = FIXTURES / "good-board" / "project"
SCH_PCB_MISMATCH = FIXTURES / "sch-pcb-mismatch" / "project"

# sch-pcb-mismatch 中 C3（原理图侧）与 C99（PCB 侧）的 COMPONENT id。
SCH_C3_ID = "622a30ec54eebe12"
PCB_C99_ID = "d2f9327f64b04b27"
# silk-over-pad 中被压焊盘的 C1 丝印对象 id。
SILK_C1_ID = "1de0f43175bc7d3ee18"


def _ir(project: Path) -> dict[str, Any]:
    return parse_eprj3_project(project).to_dict()


def _report(project: Path, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    return run_rules(_ir(project), cfg)


def _context(cfg: dict[str, Any], report: dict[str, Any], profile: str | None = None) -> dict[str, Any]:
    """与 MCP _verification_context 同构：配置 sha256 + enabled 集 + 覆盖度（缺失容忍）。"""
    cov = report.get("coverage") or {}
    return {
        "config_sha256": hashlib.sha256(
            json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest(),
        "enabled_rules": sorted(
            k for k, v in cfg.get("rules", {}).items() if isinstance(v, dict) and v.get("enabled", True)
        ),
        "profile": profile,
        "coverage_status": cov.get("coverage_status"),
        "rules_executed": cov.get("rules_executed"),
        "documents_parsed": cov.get("documents_parsed"),
    }


def _verify_full(
    before_path: Path,
    after_path: Path,
    scope: dict[str, Any] | None = None,
    allowed_changes: list[dict[str, Any]] | None = None,
    profile: str | None = None,
) -> dict[str, Any]:
    """复刻 MCP verify_fix 的完整路径：两侧各自 parse + 按各自工程根配置 run_rules + 语义 Diff + 上下文。"""
    before_parsed = parse_eprj3_project(before_path)
    after_parsed = parse_eprj3_project(after_path)
    before_ir = before_parsed.to_dict()
    after_ir = after_parsed.to_dict()
    cfg_b = load_rules_config(profile=profile, project_dir=before_parsed.project_dir)
    cfg_a = load_rules_config(profile=profile, project_dir=after_parsed.project_dir)
    before_report = run_rules(before_ir, cfg_b)
    after_report = run_rules(after_ir, cfg_a)
    return fix_contract.verify_fix(
        before_report,
        after_report,
        scope,
        before_ir=before_ir,
        after_ir=after_ir,
        allowed_changes=allowed_changes,
        context_before=_context(cfg_b, before_report, profile),
        context_after=_context(cfg_a, after_report, profile),
    )


def _delete_component_lines(project: Path, rel: str, comp_id: str) -> None:
    """删除指定文件中某 id 的 COMPONENT 记录行（保留其 ATTR 子行，模拟删器件假修复）。"""
    p = project / rel
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [l for l in lines if not (f'"id":"{comp_id}"' in l and '"type":"COMPONENT"' in l)]
    p.write_text("".join(kept), encoding="utf-8")


def _swap_c1_pad_nets(project: Path) -> None:
    """交换 C1 两焊盘（e14/e15）的 PAD_NET padNet（GND↔TIM_RC），改变连通分区。"""
    p = project / "pcb" / "PCB1.epcb2"
    t = p.read_text(encoding="utf-8")
    a = '"id":"[\\"PAD_NET\\",\\"1de0f43175bc7d3e\\",\\"2\\",\\"e14\\"]"}||{"partitionId":"","padNet":"GND"'
    b = '"id":"[\\"PAD_NET\\",\\"1de0f43175bc7d3e\\",\\"1\\",\\"e15\\"]"}||{"partitionId":"","padNet":"TIM_RC"'
    a2 = a.replace('"padNet":"GND"', '"padNet":"TIM_RC"')
    b2 = b.replace('"padNet":"TIM_RC"', '"padNet":"GND"')
    assert a in t and b in t, "PAD_NET 定位失败"
    t = t.replace(a, "@@TMP@@").replace(b, b2).replace("@@TMP@@", a2)
    p.write_text(t, encoding="utf-8")


def _prepend_valid_record(project: Path, rel: str) -> None:
    """用合法 V3 记录制造行号漂移：在首个 DOCHEAD 后插入同 section 的重复 META。

    重复记录的 ticket/client 与原记录相同，最终一致性归并结果与原文件逐项一致；
    不引入伪注释/解析错误，仅使后续所有记录行号 +1（fid 不应包含行号）。
    """
    p = project / rel
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    assert lines and '"type":"DOCHEAD"' in lines[0], "首行应为 DOCHEAD"
    assert len(lines) > 1 and lines[1].strip(), "DOCHEAD 后应存在合法记录"
    lines.insert(1, lines[1])
    p.write_text("".join(lines), encoding="utf-8")


def _two_bad_silk_board(dest: Path) -> dict[str, Any]:
    """基于 good-board 新增两条压焊盘丝印（BAD1/BAD2），返回 before IR。"""
    shutil.copytree(GOOD_BOARD, dest)
    ir = _ir(dest)
    pads = {p["id"]: p for p in ir["pcb"]["pads"]}
    p1 = pads["1de0f43175bc7d3e:e15"]
    p2 = pads["699b6f3504f08517:e7"]

    def silk(sid: str, x: float, y: float, text: str) -> str:
        return (
            '{"type":"STRING","ticket":9990,"id":"%s"}||'
            '{"partitionId":"","groupId":0,"locked":false,"zIndex":1,"layerId":3,'
            '"x":%s,"y":%s,"text":"%s","fontFamily":"default","fontSize":45,'
            '"strokeWidth":6,"bold":0,"italic":0,"origin":"LEFT_BOTTOM","angle":0}|\n'
            % (sid, x / 0.0254, y / 0.0254, text)
        )

    p = dest / "pcb" / "PCB1.epcb2"
    t = p.read_text(encoding="utf-8")
    if not t.endswith("\n"):
        t += "\n"
    t += silk("bad_silk_1", p1["center_x_mm"], p1["center_y_mm"], "BAD1")
    t += silk("bad_silk_2", p2["center_x_mm"], p2["center_y_mm"], "BAD2")
    p.write_text(t, encoding="utf-8")
    return _ir(dest)


class VerifiedFixSemanticTest(unittest.TestCase):
    """fix_contract.verify_fix / semantic_diff 的语义验收（负向为主）。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_01_delete_component_fake_fix(self) -> None:
        # ① 删器件假修复：删 sch C3 + pcb C99 → E005 归零，但工程被改坏 → FAIL。
        after = self.tmp / "del"
        shutil.copytree(SCH_PCB_MISMATCH, after)
        _delete_component_lines(after, "sch/Schematic1/P1.esch2", SCH_C3_ID)
        _delete_component_lines(after, "pcb/PCB1.epcb2", PCB_C99_ID)
        v = _verify_full(SCH_PCB_MISMATCH, after)
        self.assertTrue(v["zeroed"])  # 告警确实归零
        self.assertEqual(v["verdict"], "FAIL")  # 但验收失败
        self.assertEqual(v["completeness"], "full")
        deleted_des = {d["designator"] for d in v["deleted_objects"]}
        self.assertIn("C3", deleted_des)
        self.assertIn("C99", deleted_des)
        self.assertTrue(v["unexpected_changes"])
        self.assertEqual(len(v["resolved"]), 2)  # 两条 E005 均被“消除”
        self.assertFalse(v["net_topology_equal"])  # 删焊盘必然改拓扑

    def test_01b_delete_sch_only_still_fail(self) -> None:
        # 只删 sch C3：C99 的 E005 仍在，且删器件 → FAIL，deleted_objects 含 C3。
        after = self.tmp / "del-sch"
        shutil.copytree(SCH_PCB_MISMATCH, after)
        _delete_component_lines(after, "sch/Schematic1/P1.esch2", SCH_C3_ID)
        v = _verify_full(SCH_PCB_MISMATCH, after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("C3", {d["designator"] for d in v["deleted_objects"]})
        self.assertTrue(any(f["rule_id"] == "E005" for f in v["remaining"]))

    def test_02_disable_rule_fake_fix(self) -> None:
        # ② 关规则假修复：after 工程根放 .eprj3doctor.json 关闭 E005 → 上下文不等 → FAIL。
        after = self.tmp / "off"
        shutil.copytree(SCH_PCB_MISMATCH, after)
        (after / ".eprj3doctor.json").write_text(
            json.dumps({"rules": {"sch_pcb_consistency": {"enabled": False}}}), encoding="utf-8"
        )
        v = _verify_full(SCH_PCB_MISMATCH, after)
        self.assertTrue(v["zeroed"])  # 规则被关，告警归零
        self.assertIs(v["verification_context_equal"], False)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(len(v["resolved"]), 2)

    def test_03_swap_net_fake_fix(self) -> None:
        # ③ 换网络假修复：交换两焊盘 netName → 拓扑不等 → FAIL（即便告警仍为 0）。
        after = self.tmp / "swap"
        shutil.copytree(GOOD_BOARD, after)
        _swap_c1_pad_nets(after)
        v = _verify_full(GOOD_BOARD, after)
        self.assertTrue(v["zeroed"])
        self.assertFalse(v["net_topology_equal"])
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any(c["category"] == "net_topology" for c in v["unexpected_changes"]))

    def test_04_true_fix_pass(self) -> None:
        # ④ 真修复对照：silk-over-pad 按 suggest 平移副本 → PASS（zeroed）且 unexpected 空。
        before_ir = _ir(SILK_OVER_PAD)
        before_report = run_rules(before_ir)
        actions = [a for a in fix_contract.suggest_fixes(before_report, before_ir) if a["risk_level"] == "safe"]
        self.assertTrue(actions)
        out = self.tmp / "fixed"
        apply_actions(SILK_OVER_PAD, actions, out_dir=out, backend="text")
        v = _verify_full(SILK_OVER_PAD, out)
        self.assertEqual(v["verdict"], "PASS")
        self.assertTrue(v["zeroed"])
        self.assertEqual(v["unexpected_changes"], [])
        self.assertEqual(v["completeness"], "full")
        self.assertTrue(any(f["rule_id"] == "W001" for f in v["resolved"]))
        self.assertTrue(v["net_topology_equal"])
        # 平移确实被语义 Diff 记录（x/y + bbox），但因修复意图豁免不算 unexpected。
        self.assertTrue(v["semantic_changes"])

    def test_05_whitelist_still_pass(self) -> None:
        # ⑤ 白名单：允许该丝印 object_id 的 x/y → 仍 PASS。
        before_ir = _ir(SILK_OVER_PAD)
        before_report = run_rules(before_ir)
        actions = [a for a in fix_contract.suggest_fixes(before_report, before_ir) if a["risk_level"] == "safe"]
        out = self.tmp / "fixed-wl"
        apply_actions(SILK_OVER_PAD, actions, out_dir=out, backend="text")
        v = _verify_full(
            SILK_OVER_PAD, out,
            allowed_changes=[{"object_id": SILK_C1_ID, "fields": ["x_mm", "y_mm"]}],
        )
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["unexpected_changes"], [])

    def test_05b_whitelist_governs_unexpected(self) -> None:
        # 白名单机制独立验证：good-board 无 finding，平移一条丝印 → 无豁免 → FAIL；
        # 显式白名单允许该丝印几何字段 → PASS。
        g_ir = _ir(GOOD_BOARD)
        g_rep = run_rules(g_ir)
        a_ir = copy.deepcopy(g_ir)
        silk = a_ir["pcb"]["silkscreens"][1]  # C2 丝印，无告警
        for f in ("x_mm", "min_x_mm", "max_x_mm"):
            silk[f] = float(silk[f]) + 1.0
        v = fix_contract.verify_fix(g_rep, g_rep, None, before_ir=g_ir, after_ir=a_ir)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(v["unexpected_changes"])
        v2 = fix_contract.verify_fix(
            g_rep, g_rep, None, before_ir=g_ir, after_ir=a_ir,
            allowed_changes=[{"object_id": silk["id"], "fields": ["x_mm", "min_x_mm", "max_x_mm"]}],
        )
        self.assertEqual(v2["verdict"], "PASS")
        self.assertEqual(v2["unexpected_changes"], [])

    def test_06_partial_fix_pass_with_remaining(self) -> None:
        # ⑥ remaining 场景：两条压焊盘丝印只修一条 → PASS_WITH_REMAINING。
        src = self.tmp / "two"
        before_ir = _two_bad_silk_board(src)
        before_report = run_rules(before_ir)
        self.assertEqual(len(before_report["findings"]), 2)
        actions = [
            a for a in fix_contract.suggest_fixes(before_report, before_ir)
            if a["risk_level"] == "safe" and a["params"]["object_id"] == "bad_silk_1"
        ]
        self.assertEqual(len(actions), 1)
        out = self.tmp / "fixed1"
        apply_actions(src, actions, out_dir=out, backend="text")
        v = _verify_full(src, out)
        self.assertEqual(v["verdict"], "PASS_WITH_REMAINING")
        self.assertEqual(len(v["resolved"]), 1)
        self.assertEqual(len(v["remaining"]), 1)
        self.assertEqual(v["unexpected_changes"], [])

    def test_07_fid_stability_line_drift(self) -> None:
        # ⑦ fid 稳定性：after 文件插入合法幂等记录导致行号整体漂移 → resolved/remaining 判定不变。
        before_ir = _ir(SILK_OVER_PAD)
        before_report = run_rules(before_ir)
        # 未修复 + 行号漂移：remaining 仍为 1，resolved/new 为 0。
        drift = self.tmp / "drift"
        shutil.copytree(SILK_OVER_PAD, drift)
        _prepend_valid_record(drift, "pcb/PCB1.epcb2")
        v = _verify_full(SILK_OVER_PAD, drift)
        self.assertEqual(len(v["remaining"]), 1)
        self.assertEqual(v["resolved"], [])
        self.assertEqual(v["new"], [])
        self.assertEqual(v["verdict"], "PASS_WITH_REMAINING")
        # 真修复 + 行号漂移：W001 仍判 resolved（fid 不含行号）。
        actions = [a for a in fix_contract.suggest_fixes(before_report, before_ir) if a["risk_level"] == "safe"]
        fixed = self.tmp / "fixed-drift"
        apply_actions(SILK_OVER_PAD, actions, out_dir=fixed, backend="text")
        _prepend_valid_record(fixed, "pcb/PCB1.epcb2")
        v2 = _verify_full(SILK_OVER_PAD, fixed)
        self.assertEqual(v2["verdict"], "PASS")
        self.assertTrue(any(f["rule_id"] == "W001" for f in v2["resolved"]))
        self.assertEqual(v2["remaining"], [])
        self.assertEqual(v2["new"], [])


class SemanticDiffUnitTest(unittest.TestCase):
    """semantic_diff 纯函数级：容差、拓扑指纹、增删白名单、改名兼容。"""

    def setUp(self) -> None:
        self.base = _ir(GOOD_BOARD)

    def test_identical_ir_no_change(self) -> None:
        d = fix_contract.semantic_diff(self.base, copy.deepcopy(self.base))
        self.assertEqual(d["changes"], [])
        self.assertEqual(d["deleted_objects"], [])
        self.assertEqual(d["added_objects"], [])
        self.assertTrue(d["net_topology_equal"])
        self.assertEqual(d["unexpected_changes"], [])

    def test_coordinate_tolerance(self) -> None:
        # < 0.001mm 不算变化；> 0.001mm 算变化。
        tiny = copy.deepcopy(self.base)
        tiny["pcb"]["silkscreens"][0]["x_mm"] += 0.0005
        self.assertEqual(fix_contract.semantic_diff(self.base, tiny)["changes"], [])
        big = copy.deepcopy(self.base)
        big["pcb"]["silkscreens"][0]["x_mm"] += 0.002
        changes = fix_contract.semantic_diff(self.base, big)["changes"]
        self.assertTrue(any(c["field"] == "x_mm" for c in changes))

    def test_angle_normalization(self) -> None:
        # 359.9995° 与 0° 归一化后差 < 0.001° → 不算变化。
        a = copy.deepcopy(self.base)
        a["pcb"]["components"][0]["angle"] = 0.0
        b = copy.deepcopy(self.base)
        b["pcb"]["components"][0]["angle"] = 359.9995
        self.assertEqual(fix_contract.semantic_diff(a, b)["changes"], [])

    def test_net_rename_tolerated(self) -> None:
        # 纯网络改名（连通分区不变）：列出 net_name 变化但 net_topology_equal=True、unexpected 空。
        a = copy.deepcopy(self.base)
        for p in a["pcb"]["pads"]:
            if p.get("net_name") == "GND":
                p["net_name"] = "GND2"
        for t in a["pcb"]["tracks"]:
            if t.get("net_name") == "GND":
                t["net_name"] = "GND2"
        d = fix_contract.semantic_diff(self.base, a)
        self.assertTrue(d["net_topology_equal"])
        self.assertTrue(any(c["category"] == "net_topology" for c in d["changes"]))
        self.assertFalse(any(c["category"] == "net_topology" for c in d["unexpected_changes"]))

    def test_pad_delete_unless_whitelisted(self) -> None:
        a = copy.deepcopy(self.base)
        removed = a["pcb"]["pads"].pop()
        d = fix_contract.semantic_diff(self.base, a)
        self.assertTrue(any(o["object_id"] == removed["id"] for o in d["deleted_objects"]))
        self.assertTrue(any(c["field"] == "delete" for c in d["unexpected_changes"]))
        # 白名单显式允许 delete → 不再 unexpected。
        d2 = fix_contract.semantic_diff(
            self.base, a, allowed_changes=[{"object_id": removed["id"], "fields": ["delete"]}]
        )
        self.assertFalse(any(c["field"] == "delete" and c["object_id"] == removed["id"] for c in d2["unexpected_changes"]))

    def test_star_wildcard_fields_not_add_delete(self) -> None:
        # "*" 通配字段变化，但不允许增删。
        a = copy.deepcopy(self.base)
        removed = a["pcb"]["pads"].pop()
        d = fix_contract.semantic_diff(self.base, a, allowed_changes=[{"object_id": removed["id"], "fields": ["*"]}])
        self.assertTrue(any(c["field"] == "delete" for c in d["unexpected_changes"]))


class VerifiedFixMcpTest(unittest.TestCase):
    """MCP verify_fix 工具端到端（直接调用 handler）与只读安全护栏。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._saved_env = os.environ.get(mcp_server._ALLOWED_ROOTS_ENV)
        self._saved_max = mcp_server._MAX_FILE_BYTES
        os.environ.pop(mcp_server._ALLOWED_ROOTS_ENV, None)

    def tearDown(self) -> None:
        if self._saved_env is None:
            os.environ.pop(mcp_server._ALLOWED_ROOTS_ENV, None)
        else:
            os.environ[mcp_server._ALLOWED_ROOTS_ENV] = self._saved_env
        mcp_server._MAX_FILE_BYTES = self._saved_max
        self._tmp.cleanup()

    def _call(self, arguments: dict[str, Any]) -> tuple[bool, dict[str, Any] | str]:
        # 走完整 JSON-RPC 路径：参数校验 + 工具异常→isError 转换均被覆盖。
        resp = mcp_server._handle_message(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
             "params": {"name": "verify_fix", "arguments": arguments}}
        )
        if "error" in resp:
            return True, resp["error"]["message"]
        result = resp["result"]
        text = result["content"][0]["text"]
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            return result["isError"], text
        return result["isError"], payload

    def test_mcp_good_board_pass(self) -> None:
        is_error, payload = self._call({"before_path": str(GOOD_BOARD), "after_path": str(GOOD_BOARD)})
        self.assertFalse(is_error)
        self.assertEqual(payload["verdict"], "PASS")
        self.assertEqual(payload["completeness"], "full")
        self.assertTrue(payload["verification_context_equal"])

    def test_mcp_silk_to_good_pass(self) -> None:
        # 真修复（silk-over-pad → good-board）：PASS，isError=False。
        is_error, payload = self._call({"before_path": str(SILK_OVER_PAD), "after_path": str(GOOD_BOARD)})
        self.assertFalse(is_error)
        self.assertEqual(payload["verdict"], "PASS")
        self.assertEqual(payload["unexpected_changes"], [])

    def test_mcp_scope_unmet_fail(self) -> None:
        # 声称修 W001 但未修 → scope 内未归零 → FAIL / isError=True。
        is_error, payload = self._call(
            {"before_path": str(SILK_OVER_PAD), "after_path": str(SILK_OVER_PAD), "scope": {"rule_ids": ["W001"]}}
        )
        self.assertTrue(is_error)
        self.assertEqual(payload["verdict"], "FAIL")
        self.assertFalse(payload["scoped_zeroed"])

    def test_mcp_scope_out_of_range_not_fail(self) -> None:
        # scope 只看 E004（无该问题）→ 非 FAIL，isError=False。
        is_error, payload = self._call(
            {"before_path": str(SILK_OVER_PAD), "after_path": str(SILK_OVER_PAD), "scope": {"rule_ids": ["E004"]}}
        )
        self.assertFalse(is_error)
        self.assertNotEqual(payload["verdict"], "FAIL")
        self.assertTrue(payload["scoped_zeroed"])

    def test_mcp_delete_component_fail(self) -> None:
        after = self.tmp / "del"
        shutil.copytree(SCH_PCB_MISMATCH, after)
        _delete_component_lines(after, "sch/Schematic1/P1.esch2", SCH_C3_ID)
        _delete_component_lines(after, "pcb/PCB1.epcb2", PCB_C99_ID)
        is_error, payload = self._call({"before_path": str(SCH_PCB_MISMATCH), "after_path": str(after)})
        self.assertTrue(is_error)
        self.assertEqual(payload["verdict"], "FAIL")
        self.assertIn("C3", {d["designator"] for d in payload["deleted_objects"]})

    def test_mcp_allowed_changes_validation(self) -> None:
        # 非法 allowed_changes 结构 → 工具内部 ValueError → isError 文本。
        is_error, payload = self._call(
            {"before_path": str(GOOD_BOARD), "after_path": str(GOOD_BOARD),
             "allowed_changes": [{"object_id": 1, "fields": ["x_mm"]}]}
        )
        self.assertTrue(is_error)
        self.assertIsInstance(payload, str)
        self.assertIn("allowed_changes", payload)

    def test_guard_allowed_roots_rejects_outside(self) -> None:
        # 设定允许根为临时目录，fixture 在其外 → 越界拒绝。
        os.environ[mcp_server._ALLOWED_ROOTS_ENV] = str(self.tmp)
        with self.assertRaises(ValueError):
            mcp_server._guard_project_path(str(GOOD_BOARD))
        # 允许根内的路径放行。
        inside = self.tmp / "proj"
        shutil.copytree(GOOD_BOARD, inside)
        self.assertEqual(mcp_server._guard_project_path(str(inside)), inside.resolve())

    def test_guard_file_size_limit(self) -> None:
        # 将上限临时调到极小值，验证 >上限 拒绝逻辑（无需真写 64MB）。
        mcp_server._MAX_FILE_BYTES = 10
        with self.assertRaises(ValueError):
            mcp_server._guard_project_path(str(GOOD_BOARD))

    def test_guard_default_allows_without_env(self) -> None:
        # 未设置允许根 → 默认放行（不破坏既有调用）。
        self.assertEqual(mcp_server._guard_project_path(str(GOOD_BOARD)), GOOD_BOARD.resolve())

    def test_guard_symlink_escape(self) -> None:
        # 符号链接解析后越界拒绝（Windows 无权限创建符号链接时跳过）。
        os.environ[mcp_server._ALLOWED_ROOTS_ENV] = str(self.tmp)
        link = self.tmp / "escape"
        try:
            os.symlink(GOOD_BOARD, link, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("当前环境不支持创建符号链接")
        with self.assertRaises(ValueError):
            mcp_server._guard_project_path(str(link))


class VerificationContextTest(unittest.TestCase):
    """验证上下文一致性与覆盖度回归（用 good-board 隔离语义因素，单独触发上下文/覆盖度）。"""

    def setUp(self) -> None:
        self.ir = _ir(GOOD_BOARD)
        self.rep = run_rules(self.ir)

    def _ctx(self, **kw: Any) -> dict[str, Any]:
        base = {
            "config_sha256": "x", "enabled_rules": ["a"], "profile": None,
            "coverage_status": "FULL", "rules_executed": 10, "documents_parsed": 5,
        }
        base.update(kw)
        return base

    def _verify(self, cb: dict[str, Any] | None, ca: dict[str, Any] | None) -> dict[str, Any]:
        return fix_contract.verify_fix(
            self.rep, self.rep, None, before_ir=self.ir, after_ir=self.ir,
            context_before=cb, context_after=ca,
        )

    def test_context_equal_pass(self) -> None:
        v = self._verify(self._ctx(), self._ctx())
        self.assertEqual(v["verdict"], "PASS")
        self.assertIs(v["verification_context_equal"], True)
        self.assertFalse(v["coverage_regression"])

    def test_config_sha_diff_fail(self) -> None:
        v = self._verify(self._ctx(), self._ctx(config_sha256="y"))
        self.assertIs(v["verification_context_equal"], False)
        self.assertEqual(v["verdict"], "FAIL")

    def test_enabled_rules_diff_fail(self) -> None:
        v = self._verify(self._ctx(), self._ctx(enabled_rules=["a", "b"]))
        self.assertIs(v["verification_context_equal"], False)
        self.assertEqual(v["verdict"], "FAIL")

    def test_documents_parsed_regression_fail(self) -> None:
        v = self._verify(self._ctx(), self._ctx(documents_parsed=3))
        self.assertTrue(v["coverage_regression"])
        self.assertEqual(v["verdict"], "FAIL")

    def test_rules_executed_regression_fail(self) -> None:
        v = self._verify(self._ctx(), self._ctx(rules_executed=8))
        self.assertTrue(v["coverage_regression"])
        self.assertEqual(v["verdict"], "FAIL")

    def test_missing_context_tolerated(self) -> None:
        v = self._verify(None, None)
        self.assertIsNone(v["verification_context_equal"])
        self.assertFalse(v["coverage_regression"])
        self.assertEqual(v["verdict"], "PASS")

    def test_mcp_context_derives_rules_executed(self) -> None:
        # 覆盖度披露用逐规则 status，_verification_context 应推导 rules_executed 计数。
        cov = {
            "coverage_status": "FULL", "documents_parsed": 6,
            "rules": {
                "r1": {"status": "executed"}, "r2": {"status": "na"},
                "r3": {"status": "executed"}, "r4": {"status": "disabled"},
            },
        }
        ctx = mcp_server._verification_context({"rules": {}}, {"coverage": cov}, None)
        self.assertEqual(ctx["rules_executed"], 2)
        self.assertEqual(ctx["documents_parsed"], 6)
        self.assertEqual(ctx["coverage_status"], "FULL")
        # 无 coverage → 各覆盖度字段 None 容忍。
        ctx2 = mcp_server._verification_context({"rules": {}}, {}, None)
        self.assertIsNone(ctx2["rules_executed"])
        self.assertIsNone(ctx2["documents_parsed"])


if __name__ == "__main__":
    unittest.main()
