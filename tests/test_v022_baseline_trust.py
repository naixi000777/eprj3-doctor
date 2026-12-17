# -*- coding: utf-8 -*-
"""v0.2.2 N-01：外部锚必须约束回归 before 真值（CLI / Studio / MCP 端到端矩阵）。

核心不变量：
- 有存储基线：断言的所有 before 真值只来自通过完整性/外部摘要校验的
  baseline["snapshot"]；运行时 before 仅供诊断，改配置不能让重算结果变成真值。
- 无存储基线：旧 regression/API 兼容路径才以 runtime before 作真值；调用方一旦声明
  legacy/full 绑定就必须实际校验 runtime 快照，无可验证快照的绑定直接阻断。
- 采购/新身份锁定只在存储基线经外部 full 锚验证，或无基线 runtime before 与
  外部 full 锚实际匹配时可 PASS；其它情形必须 INCONCLUSIVE/ERROR。
- after 相对原基线的真实改动仍正常 FAIL；合法 rules-off 演示 8/8 保持。

测试只复制临时工程并改临时副本，不修改仓库 fixture，Windows/Linux 均可移植。
"""
from __future__ import annotations

import contextlib
import copy
import http.client
import io
import json
import os
import shutil
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from eprj3_doctor import cli
from eprj3_doctor.baseline import (
    build_semantic_snapshot,
    create_baseline,
    effective_identity_sha256,
    full_semantic_sha256,
    semantic_sha256,
)
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.design_tests import _build_context, run_design_tests
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config
from eprj3_doctor.studio import StudioState, _make_handler

try:
    from tests.test_mcp import _by_id, _call, _initialize, _run_session
except ModuleNotFoundError:  # 直接 discover(tests) 时（tests 不是包）
    from test_mcp import _by_id, _call, _initialize, _run_session


REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "good-board" / "project"
MIL_TO_MM = 0.0254


def _write_json(path: Path, obj: object) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _shift_component(project: Path, designator: str = "R1", dx_mm: float = 10.0) -> None:
    """只在临时工程副本内改写 PCB COMPONENT 的 x（mil），模拟 before/after 真实移动。"""
    ir = parse_eprj3_project(project).to_dict()
    matches = [c for c in ir.get("pcb", {}).get("components", [])
               if c.get("designator") == designator]
    if len(matches) != 1:
        raise AssertionError(f"fixture 中位号 {designator} 应唯一，实际 {len(matches)}")
    comp = matches[0]
    fp = project / str(comp["file"]).replace("\\", "/")
    lines = fp.read_text(encoding="utf-8").splitlines(keepends=True)
    for i, line in enumerate(lines):
        if '"type":"COMPONENT"' not in line or f'"id":"{comp["id"]}"' not in line:
            continue
        head, _, rest = line.partition("||")
        data_str, sep, tail = rest.rpartition("|")
        data = json.loads(data_str)
        data["x"] = round(data.get("x", 0) + dx_mm / MIL_TO_MM, 6)
        lines[i] = head + "||" + json.dumps(
            data, ensure_ascii=False, separators=(",", ":")
        ) + sep + tail
        fp.write_text("".join(lines), encoding="utf-8")
        return
    raise AssertionError(f"未找到 PCB COMPONENT {comp['id']} 原始记录")


def _make_pair(tmp: Path, *, shift_before: bool = True, shift_after: bool = True) -> tuple[Path, Path]:
    before, after = tmp / "before", tmp / "after"
    shutil.copytree(FIXTURE, before)
    shutil.copytree(FIXTURE, after)
    if shift_before:
        _shift_component(before, "R1", 10.0)
    if shift_after:
        _shift_component(after, "R1", 10.0)
    return before, after


def _changed_cfg() -> dict:
    cfg = copy.deepcopy(load_rules_config())
    cfg["rules"]["silkscreen_clearance"]["pad_margin_mm"] = 0.42
    return cfg


def _runtime_hashes(ir: dict, *, cfg: dict | None = None) -> tuple[str, str]:
    """按给定运行时配置重算语义快照摘要（仅测试里模拟调用方持有的外部锚）。"""
    use_cfg = cfg if cfg is not None else load_rules_config(project_dir=ir.get("project", {}).get("root_dir"))
    report = run_rules(ir, use_cfg)
    coverage = build_coverage(ir, use_cfg, report)
    snap = build_semantic_snapshot(ir, use_cfg, report, coverage)
    return semantic_sha256(snap), full_semantic_sha256(snap)


def _position_spec(baseline: dict | None, *, include_no_new: bool = False) -> dict:
    tests = [{
        "id": "T001", "name": "R1 位置不变", "assert": "position_unchanged",
        "target": {"designator": "R1"}, "tolerance_mm": 0.05,
    }]
    if include_no_new:
        tests.append({
            "id": "T002", "name": "无新增 error/warning", "assert": "no_new_findings",
            "severity": ["error", "warning"],
        })
    spec: dict = {"schema_version": "1.0", "project": "good-board", "tests": tests}
    if baseline is not None:
        spec["baseline"] = {
            "file": "baseline.json",
            "sha256": baseline["semantic_sha256"],
            "full_sha256": baseline["full_semantic_sha256"],
        }
    return spec


def _r1_x(ir: dict) -> float:
    return next(c["x_mm"] for c in ir["pcb"]["components"] if c.get("designator") == "R1")


def _procurement_ir(value: str, mpn: str, sp: str = "C12345") -> dict:
    """自包含合成 IR：不依赖并行迁移中的仓库 fixture。"""
    comp = {
        "id": "p", "designator": "R12", "kind": "device", "device_uuid": "d1",
        "board_uuid": "b1", "footprint_uuid": "fp1", "footprint_title": "R0603",
        "embedded_attrs": {"Value": value, "Manufacturer Part": mpn, "Supplier Part": sp},
        "attrs": {}, "value": None, "manufacturer_part": None, "supplier_part": None,
        "x_mm": 0.0, "y_mm": 0.0, "angle": 0.0, "pcb": "PCB1", "pcb_uuid": "pd1",
    }
    return {
        "schematics": {"components": [], "pages": []},
        "pcb": {
            "components": [comp], "pads": [],
            "documents": [{"uuid": "pd1", "title": "PCB1", "board_uuid": "b1"}],
        },
        "devices": {"d1": {"attributes": {"Value": value, "Manufacturer Part": mpn,
                                          "Supplier Part": sp}}},
        "nets": [],
    }


def _baseline_from_ir(ir: dict) -> dict:
    cfg = load_rules_config()
    report = run_rules(ir, cfg)
    coverage = build_coverage(ir, cfg, report)
    snap = build_semantic_snapshot(ir, cfg, report, coverage)
    return {
        "schema_version": "eprj3-doctor.baseline/v2",
        "semantic_sha256": semantic_sha256(snap),
        "full_semantic_sha256": full_semantic_sha256(snap),
        "effective_identity_sha256": effective_identity_sha256(snap),
        "snapshot": snap,
    }


def _run_cli(args: list[str]) -> tuple[int, dict, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(args)
    text = out.getvalue().strip()
    if not text:
        raise AssertionError(f"CLI 没有 JSON 输出（exit={code}），stderr={err.getvalue()!r}")
    return code, json.loads(text), err.getvalue()


def _by_assertion(result: dict, assertion: str) -> dict:
    return next(r for r in result["results"] if r.get("assertion") == assertion)


class BaselineTruthContextTest(unittest.TestCase):
    def test_build_context_splits_trusted_baseline_from_runtime_diagnostic(self):
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-ctx-") as td:
            tmp = Path(td)
            before, after = _make_pair(tmp)
            bl = create_baseline(FIXTURE)
            before_ir = parse_eprj3_project(before).to_dict()
            after_ir = parse_eprj3_project(after).to_dict()
            cfg = _changed_cfg()
            ctx = _build_context(
                after_ir, baseline=bl, before_ir=before_ir, cfg=cfg,
                profile=None, config_path=None,
            )
            # 所有 before 字段均直接指向冻结存储快照。
            self.assertIs(ctx["before_snapshot"], bl["snapshot"])
            self.assertIs(ctx["baseline_snapshot"], bl["snapshot"])
            self.assertIs(ctx["before_components"], bl["snapshot"]["components"])
            self.assertIs(ctx["before_pads"], bl["snapshot"]["pads"])
            # runtime before 被重算保存，但仅作诊断；内容/配置都与冻结快照不同。
            rt = ctx["runtime_before_snapshot"]
            self.assertIsInstance(rt, dict)
            self.assertIsNot(rt, bl["snapshot"])
            stored_x = next(c["x_mm"] for c in bl["snapshot"]["components"]
                            if c.get("designator") == "R1")
            runtime_x = next(c["x_mm"] for c in rt["components"]
                             if c.get("designator") == "R1")
            self.assertAlmostEqual(runtime_x - stored_x, 10.0, places=5)
            self.assertNotEqual(rt["config"]["config_sha256"],
                                bl["snapshot"]["config"]["config_sha256"])
            self.assertNotEqual(full_semantic_sha256(rt), bl["full_semantic_sha256"])

            # 无存储基线的旧兼容路径：runtime before 才可作真值，baseline_snapshot 为空。
            ctx_rt = _build_context(
                after_ir, baseline=None, before_ir=before_ir, cfg=cfg,
                profile=None, config_path=None,
            )
            self.assertIs(ctx_rt["before_snapshot"], ctx_rt["runtime_before_snapshot"])
            self.assertIsNone(ctx_rt["baseline_snapshot"])
            self.assertIs(ctx_rt["before_components"], ctx_rt["runtime_before_snapshot"]["components"])

    def test_tampered_stored_baseline_still_blocked_even_with_both_projects_moved(self):
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-bltamper-") as td:
            tmp = Path(td)
            before, after = _make_pair(tmp)
            bl = create_baseline(FIXTURE)
            spec = _position_spec(bl, include_no_new=True)
            before_ir = parse_eprj3_project(before).to_dict()
            after_ir = parse_eprj3_project(after).to_dict()
            for recompute, errors in (
                (False, ("baseline_content_hash_mismatch",)),
                (True, ("binding_sha256_mismatch", "full_binding_sha256_mismatch")),
            ):
                with self.subTest(recompute_internal=recompute):
                    tampered = copy.deepcopy(bl)
                    r1 = next(c for c in tampered["snapshot"]["components"]
                              if c.get("designator") == "R1")
                    r1["x_mm"] += 10.0
                    if recompute:
                        snap = tampered["snapshot"]
                        tampered["semantic_sha256"] = semantic_sha256(snap)
                        tampered["full_semantic_sha256"] = full_semantic_sha256(snap)
                        tampered["effective_identity_sha256"] = effective_identity_sha256(snap)
                    r = run_design_tests(
                        spec, after_ir, baseline=tampered, before_ir=before_ir, cfg=_changed_cfg()
                    )
                    self.assertEqual((r["overall_status"], r["exit_code"]), ("ERROR", 2))
                    for name in errors:
                        self.assertIn(name, r["baseline_trust_errors"])
                    self.assertTrue(all(item["reason"] == "baseline_integrity_blocked"
                                        for item in r["results"]))


class CliRegressionAnchorMatrixTest(unittest.TestCase):
    def test_tampered_before_and_after_never_pass_under_config_variants(self):
        # 默认 / profile / --config / before 项目配置 / 显式双外部锚：旧实现会在配置
        # 改变时跳过 runtime before 绑定并把篡改前态当真值，从而 position PASS；现须 FAIL。
        modes = ("default", "profile", "explicit_config", "before_project_config",
                 "dual_expect_default", "dual_expect_config")
        for mode in modes:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(prefix="eprj3-v022-cli-") as td:
                tmp = Path(td)
                before, after = _make_pair(tmp)
                bl = create_baseline(FIXTURE)
                bl_path = _write_json(tmp / "baseline.json", bl)
                spec_path = _write_json(tmp / "spec.json", _position_spec(bl))
                cfg_path = tmp / "custom-rules.json"
                _write_json(cfg_path, {"rules": {"silkscreen_clearance": {"pad_margin_mm": 0.42}}})
                args = [
                    "regression", str(before), str(after), "--spec", str(spec_path),
                    "--baseline", str(bl_path), "--format", "json",
                ]
                if mode == "profile":
                    args += ["--profile", "prototype-relaxed"]
                elif mode in ("explicit_config", "dual_expect_config"):
                    args += ["--config", str(cfg_path)]
                elif mode == "before_project_config":
                    _write_json(before / ".eprj3doctor.json",
                                {"rules": {"silkscreen_clearance": {"enabled": False}}})
                if mode.startswith("dual_expect_"):
                    args += [
                        "--expect-sha256", bl["semantic_sha256"],
                        "--expect-full-sha256", bl["full_semantic_sha256"],
                    ]
                    if mode == "dual_expect_default":
                        args += ["--profile", "prototype-relaxed"]
                code, result, stderr = _run_cli(args)
                self.assertEqual(code, 1, (mode, result.get("baseline_trust_errors"), stderr))
                self.assertEqual(result["overall_status"], "FAIL", mode)
                self.assertNotIn("baseline_trust_errors", result)
                pos = _by_assertion(result, "position_unchanged")
                self.assertEqual((pos["status"], pos["reason"]),
                                 ("FAIL", "position_out_of_tolerance"), mode)
                self.assertAlmostEqual(pos["actual"]["displacement_mm"], 10.0, places=5)
                stored_x = next(c["x_mm"] for c in bl["snapshot"]["components"]
                                if c.get("designator") == "R1")
                self.assertAlmostEqual(pos["expected"]["x_mm"], stored_x, places=5)

    def test_only_before_project_config_change_with_position_and_no_new(self):
        # 仅修改 before 项目 .eprj3doctor.json；after 保持基线同配置时 no_new 可 PASS，
        # 但位置断言必须按冻结基线 FAIL，总体绝不得 PASS。
        for after_same_config in (False, True):
            with self.subTest(after_same_config=after_same_config), \
                    tempfile.TemporaryDirectory(prefix="eprj3-v022-localcfg-") as td:
                tmp = Path(td)
                before, after = _make_pair(tmp)
                bl = create_baseline(FIXTURE)
                bl_path = _write_json(tmp / "baseline.json", bl)
                spec_path = _write_json(tmp / "spec.json", _position_spec(bl, include_no_new=True))
                local_cfg = {"rules": {"silkscreen_clearance": {"pad_margin_mm": 0.43}}}
                _write_json(before / ".eprj3doctor.json", local_cfg)
                if after_same_config:
                    _write_json(after / ".eprj3doctor.json", local_cfg)
                code, result, _ = _run_cli([
                    "regression", str(before), str(after), "--spec", str(spec_path),
                    "--baseline", str(bl_path), "--format", "json",
                ])
                self.assertEqual((code, result["overall_status"]), (1, "FAIL"))
                self.assertNotIn("baseline_trust_errors", result)
                pos = _by_assertion(result, "position_unchanged")
                self.assertEqual((pos["status"], pos["reason"]),
                                 ("FAIL", "position_out_of_tolerance"))
                no_new = _by_assertion(result, "no_new_findings")
                if after_same_config:
                    self.assertEqual((no_new["status"], no_new["reason"]),
                                     ("INCONCLUSIVE", "config_changed"))
                    self.assertNotEqual(no_new["actual"]["before_sha256"],
                                        no_new["actual"]["after_sha256"])
                else:
                    self.assertEqual(no_new["status"], "PASS")

    def test_runtime_before_bindings_are_actually_verified_without_baseline(self):
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-runtime-") as td:
            tmp = Path(td)
            before, after = _make_pair(tmp)
            spec_path = _write_json(tmp / "spec.json", _position_spec(None))
            # 无声称基线的 runtime before：声明 legacy/full 锚就必须对 runtime 快照验真。
            cases = (
                (["--expect-sha256", "0" * 64], "before_snapshot_binding_mismatch"),
                (["--expect-full-sha256", "0" * 64], "before_snapshot_full_binding_mismatch"),
            )
            for extra, err_name in cases:
                with self.subTest(anchor=extra[0]):
                    code, result, _ = _run_cli([
                        "regression", str(before), str(after), "--spec", str(spec_path),
                        "--format", "json", *extra,
                    ])
                    self.assertEqual((code, result["overall_status"]), (2, "ERROR"))
                    self.assertIn(err_name, result["baseline_trust_errors"])
                    self.assertTrue(all(item["status"] == "ERROR" and
                                        item["reason"] == "baseline_integrity_blocked"
                                        for item in result["results"]))

            # 调用方若独立持有并声明了“篡改后 runtime before”的外部摘要且实际匹配，
            # 它成为被显式绑定的另一种 before 真值；同样的 before/after 可 PASS。
            before_ir = parse_eprj3_project(before).to_dict()
            rt_legacy, rt_full = _runtime_hashes(before_ir)
            code, result, _ = _run_cli([
                "regression", str(before), str(after), "--spec", str(spec_path),
                "--format", "json",
                "--expect-sha256", rt_legacy, "--expect-full-sha256", rt_full,
            ])
            self.assertEqual((code, result["overall_status"]), (0, "PASS"), result.get("baseline_trust_errors"))
            self.assertNotIn("baseline_trust_errors", result)
            pos = _by_assertion(result, "position_unchanged")
            self.assertEqual(pos["status"], "PASS")
            original_x = _r1_x(parse_eprj3_project(FIXTURE).to_dict())
            self.assertAlmostEqual(pos["expected"]["x_mm"], original_x + 10.0, places=5)

    def test_runtime_before_original_anchors_reject_tampered_before(self):
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-runtime-orig-") as td:
            tmp = Path(td)
            before, after = _make_pair(tmp)
            bl = create_baseline(FIXTURE)
            spec_path = _write_json(tmp / "spec.json", _position_spec(None))
            code, result, _ = _run_cli([
                "regression", str(before), str(after), "--spec", str(spec_path),
                "--format", "json",
                "--expect-sha256", bl["semantic_sha256"],
                "--expect-full-sha256", bl["full_semantic_sha256"],
            ])
            self.assertEqual((code, result["overall_status"]), (2, "ERROR"))
            self.assertIn("before_snapshot_binding_mismatch", result["baseline_trust_errors"])
            self.assertIn("before_snapshot_full_binding_mismatch", result["baseline_trust_errors"])


class ApiBaselineAndProcurementTest(unittest.TestCase):
    def test_python_api_before_ir_and_changed_config_uses_stored_truth(self):
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-api-") as td:
            tmp = Path(td)
            before, after = _make_pair(tmp)
            bl = create_baseline(FIXTURE)
            before_ir = parse_eprj3_project(before).to_dict()
            after_ir = parse_eprj3_project(after).to_dict()
            spec = _position_spec(bl, include_no_new=True)
            r = run_design_tests(
                spec, after_ir, baseline=bl, before_ir=before_ir, cfg=_changed_cfg()
            )
            self.assertEqual((r["overall_status"], r["exit_code"]), ("FAIL", 1))
            self.assertNotIn("baseline_trust_errors", r)
            pos = _by_assertion(r, "position_unchanged")
            self.assertEqual((pos["status"], pos["reason"]),
                             ("FAIL", "position_out_of_tolerance"))
            stored_x = next(c["x_mm"] for c in bl["snapshot"]["components"]
                            if c.get("designator") == "R1")
            self.assertAlmostEqual(pos["expected"]["x_mm"], stored_x, places=5)
            no_new = _by_assertion(r, "no_new_findings")
            self.assertEqual((no_new["status"], no_new["reason"]),
                             ("INCONCLUSIVE", "config_changed"))

    def test_python_api_before_ir_without_baseline_and_bound_full_match(self):
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-api-runtime-") as td:
            tmp = Path(td)
            before, after = _make_pair(tmp)
            before_ir = parse_eprj3_project(before).to_dict()
            after_ir = parse_eprj3_project(after).to_dict()
            cfg = _changed_cfg()
            rt_legacy, rt_full = _runtime_hashes(before_ir, cfg=cfg)
            spec = _position_spec(None)
            # 未绑定：runtime before 是兼容真值，但位置断言仍按 runtime 比较。
            r_unbound = run_design_tests(spec, after_ir, before_ir=before_ir, cfg=cfg)
            self.assertEqual(r_unbound["overall_status"], "PASS")
            # 声明外部摘要且实际匹配：允许旧的 runtime 回归流程。
            r_bound = run_design_tests(
                spec, after_ir, before_ir=before_ir, cfg=cfg,
                expected_baseline_sha256=rt_legacy,
                expected_baseline_full_sha256=rt_full,
            )
            self.assertEqual(r_bound["overall_status"], "PASS", r_bound.get("baseline_trust_errors"))
            # 声明旧原板摘要但 runtime 已变配/移位：必须阻断，不得拿 runtime 当真值通过。
            bl = create_baseline(FIXTURE)
            r_bad = run_design_tests(
                spec, after_ir, before_ir=before_ir, cfg=cfg,
                expected_baseline_sha256=bl["semantic_sha256"],
                expected_baseline_full_sha256=bl["full_semantic_sha256"],
            )
            self.assertEqual((r_bad["overall_status"], r_bad["exit_code"]), ("ERROR", 2))
            self.assertIn("before_snapshot_binding_mismatch", r_bad["baseline_trust_errors"])
            self.assertIn("before_snapshot_full_binding_mismatch", r_bad["baseline_trust_errors"])

    def test_after_only_tamper_still_detected_under_default_and_changed_config(self):
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-after-") as td:
            tmp = Path(td)
            before, after = _make_pair(tmp, shift_before=False, shift_after=True)
            bl = create_baseline(FIXTURE)
            before_ir = parse_eprj3_project(before).to_dict()
            after_ir = parse_eprj3_project(after).to_dict()
            spec = _position_spec(bl, include_no_new=True)
            for mode in ("default", "changed"):
                with self.subTest(mode=mode):
                    kw = {"cfg": _changed_cfg()} if mode == "changed" else {}
                    r = run_design_tests(spec, after_ir, baseline=bl, before_ir=before_ir, **kw)
                    self.assertEqual((r["overall_status"], r["exit_code"]), ("FAIL", 1))
                    self.assertNotIn("baseline_trust_errors", r)
                    pos = _by_assertion(r, "position_unchanged")
                    self.assertEqual((pos["status"], pos["reason"]),
                                     ("FAIL", "position_out_of_tolerance"))
                    no_new = _by_assertion(r, "no_new_findings")
                    if mode == "changed":
                        self.assertEqual((no_new["status"], no_new["reason"]),
                                         ("INCONCLUSIVE", "config_changed"))
                    else:
                        self.assertEqual(no_new["status"], "PASS")

    def test_procurement_value_and_mpn_locks_require_bound_full_identity(self):
        original_ir = _procurement_ir("4.7kΩ", "ORIGINAL-MPN")
        changed = _procurement_ir("9.1kΩ", "CHANGED-MPN")
        bl = _baseline_from_ir(original_ir)
        cfg = _changed_cfg()
        rt_legacy, rt_full = _runtime_hashes(changed, cfg=cfg)
        for field in ("value", "manufacturer_part"):
            lock = {
                "id": "LOCK", "name": f"R12 {field} 保持不变", "assert": "component_unchanged",
                "fields": [field], "target": {"designator": "R12"},
            }
            with self.subTest(field=field):
                # 有基线+外部 full 锚：真值只能是存储快照 → 检测到值/MPN 真实变化 FAIL。
                spec_base = {
                    "schema_version": "1.0", "tests": [lock],
                    "baseline": {"file": "baseline.json", "sha256": bl["semantic_sha256"],
                                 "full_sha256": bl["full_semantic_sha256"]},
                }
                r_base = run_design_tests(
                    spec_base, changed, baseline=bl, before_ir=changed, cfg=cfg
                )
                self.assertEqual((r_base["overall_status"], r_base["exit_code"]), ("FAIL", 1))
                detail = _by_assertion(r_base, "component_unchanged")
                self.assertEqual((detail["status"], detail["reason"]),
                                 ("FAIL", "component_changed"))
                self.assertEqual(detail["actual"]["diffs"][0]["field"], field)

                # 无基线、只有 runtime before、改配置且无外部 full 锚：自动可信已移除 → INCONCLUSIVE。
                spec_no_base = {"schema_version": "1.0", "tests": [lock]}
                r_unbound = run_design_tests(
                    spec_no_base, changed, before_ir=changed, cfg=cfg
                )
                self.assertEqual((r_unbound["overall_status"], r_unbound["exit_code"]),
                                 ("INCONCLUSIVE", 3))
                detail = _by_assertion(r_unbound, "component_unchanged")
                self.assertEqual((detail["status"], detail["reason"]),
                                 ("INCONCLUSIVE", "baseline_full_anchor_required"))

                # 仅 legacy 绑定不足以信任新身份；full 不匹配必须 ERROR 阻断。
                r_legacy = run_design_tests(
                    spec_no_base, changed, before_ir=changed, cfg=cfg,
                    expected_baseline_sha256=rt_legacy,
                )
                self.assertEqual(r_legacy["results"][0]["reason"],
                                 "baseline_full_anchor_required")
                r_bad_full = run_design_tests(
                    spec_no_base, changed, before_ir=changed, cfg=cfg,
                    expected_baseline_full_sha256="0" * 64,
                )
                self.assertEqual((r_bad_full["overall_status"], r_bad_full["exit_code"]),
                                 ("ERROR", 2))
                self.assertIn("before_snapshot_full_binding_mismatch",
                              r_bad_full["baseline_trust_errors"])

                # 调用方独立声明并实际匹配 runtime full 锚 → 才可按该绑定真值 PASS。
                r_bound = run_design_tests(
                    spec_no_base, changed, before_ir=changed, cfg=cfg,
                    expected_baseline_full_sha256=rt_full,
                )
                self.assertEqual((r_bound["overall_status"], r_bound["exit_code"]),
                                 ("PASS", 0), r_bound.get("baseline_trust_errors"))

    def test_binding_with_no_verifiable_snapshot_is_blocked(self):
        ir = parse_eprj3_project(FIXTURE).to_dict()
        bl = create_baseline(FIXTURE)
        spec = _position_spec(bl)
        # 规格声明 legacy/full 绑定，但既没有存储基线也没有 before_ir/runtime before。
        r = run_design_tests(spec, ir, baseline=None, before_ir=None)
        self.assertEqual((r["overall_status"], r["exit_code"]), ("ERROR", 2))
        self.assertIn("binding_without_verifiable_snapshot", r["baseline_trust_errors"])
        # 仅调用方传 full 绑定（无 legacy）同样必须阻断。
        r_full_only = run_design_tests(
            _position_spec(None), ir, baseline=None, before_ir=None,
            expected_baseline_full_sha256=bl["full_semantic_sha256"],
        )
        self.assertEqual((r_full_only["overall_status"], r_full_only["exit_code"]), ("ERROR", 2))
        self.assertIn("binding_without_verifiable_snapshot", r_full_only["baseline_trust_errors"])
        # 显式声明空/非法绑定字符串也算“有绑定”，同样不能因 falsy 被跳过。
        r_empty_full = run_design_tests(
            _position_spec(None), ir, baseline=None, before_ir=None,
            expected_baseline_full_sha256="",
        )
        self.assertEqual((r_empty_full["overall_status"], r_empty_full["exit_code"]), ("ERROR", 2))
        self.assertIn("binding_without_verifiable_snapshot",
                      r_empty_full["baseline_trust_errors"])


class StudioAndMcpEntryTest(unittest.TestCase):
    def test_studio_compare_explicit_config_cannot_use_tampered_runtime_before(self):
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-studio-") as td:
            tmp = Path(td)
            before, after = _make_pair(tmp)
            bl = create_baseline(FIXTURE)
            bl_path = _write_json(tmp / "baseline.json", bl)
            spec_path = _write_json(tmp / "spec.json", _position_spec(bl))
            cfg_path = _write_json(
                tmp / "custom-rules.json",
                {"rules": {"silkscreen_clearance": {"pad_margin_mm": 0.42}}},
            )
            st = StudioState(
                before, compare=after, spec_path=spec_path,
                baseline_path=bl_path, config_path=cfg_path,
            )
            # 走真实 Studio HTTP `/api/run` 入口，而非只调用内部 helper。
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(st))
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", httpd.server_address[1], timeout=60)
                try:
                    conn.request(
                        "POST", "/api/run", body="{}",
                        headers={
                            "Host": f"127.0.0.1:{httpd.server_address[1]}",
                            "Content-Type": "application/json",
                        },
                    )
                    resp = conn.getresponse()
                    body = resp.read().decode("utf-8")
                    self.assertEqual(resp.status, 200, body)
                    r = json.loads(body)
                finally:
                    conn.close()
            finally:
                httpd.shutdown()
                httpd.server_close()
                thread.join(timeout=10)
            self.assertEqual((r["overall_status"], r["exit_code"]), ("FAIL", 1),
                             r.get("baseline_trust_errors"))
            self.assertNotIn("baseline_trust_errors", r)
            pos = _by_assertion(r, "position_unchanged")
            self.assertEqual((pos["status"], pos["reason"]),
                             ("FAIL", "position_out_of_tolerance"))
            stored_x = next(c["x_mm"] for c in bl["snapshot"]["components"]
                            if c.get("designator") == "R1")
            self.assertAlmostEqual(pos["expected"]["x_mm"], stored_x, places=5)
            # Studio 导出走同一结果，不得因缓存/重算绕过。
            export = st.build_export()
            self.assertEqual(export["overall_status"], "FAIL")
            exported_pos = _by_assertion(export["payload"]["result"], "position_unchanged")
            self.assertEqual(exported_pos["status"], "FAIL")

    def test_mcp_compare_and_run_design_tests_entries(self):
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-mcp-") as td:
            tmp = Path(td)
            before, after = _make_pair(tmp)
            bl = create_baseline(FIXTURE)
            bl_path = _write_json(tmp / "baseline.json", bl)
            spec = _position_spec(bl)
            # 1) compare_designs：带 profile 变配 + 篡改 before/after，design_tests 必须 FAIL。
            # 2) run_design_tests：原基线 + 篡改 after，仍应正常检出位移 FAIL。
            msgs = [
                _initialize(1),
                _call(2, "compare_designs", {
                    "before_path": str(before), "after_path": str(after),
                    "spec": spec, "baseline_path": str(bl_path),
                    "profile": "prototype-relaxed",
                }),
                _call(3, "run_design_tests", {
                    "project_path": str(after), "spec": spec, "baseline_path": str(bl_path),
                }),
            ]
            with mock.patch.dict(os.environ, {"EPRJ3_MCP_ALLOWED_ROOTS": str(tmp)}):
                by = _by_id(_run_session(msgs))
            compare = by[2]["result"]["structuredContent"]
            dt_compare = compare["design_tests"]
            self.assertEqual((dt_compare["overall_status"], dt_compare["exit_code"]),
                             ("FAIL", 1), dt_compare.get("baseline_trust_errors"))
            self.assertNotIn("baseline_trust_errors", dt_compare)
            pos_compare = _by_assertion(dt_compare, "position_unchanged")
            self.assertEqual((pos_compare["status"], pos_compare["reason"]),
                             ("FAIL", "position_out_of_tolerance"))
            stored_x = next(c["x_mm"] for c in bl["snapshot"]["components"]
                            if c.get("designator") == "R1")
            self.assertAlmostEqual(pos_compare["expected"]["x_mm"], stored_x, places=5)

            direct = by[3]["result"]["structuredContent"]
            self.assertEqual((direct["overall_status"], direct["exit_code"]), ("FAIL", 1))
            self.assertNotIn("baseline_trust_errors", direct)
            pos_direct = _by_assertion(direct, "position_unchanged")
            self.assertEqual((pos_direct["status"], pos_direct["reason"]),
                             ("FAIL", "position_out_of_tolerance"))


class LegalRuleoffTest(unittest.TestCase):
    def test_legitimate_ruleoff_keeps_position_pass_and_reports_config_changed(self):
        # 原板原基线 + 仅 after 侧显式关规则：合法配置变化，不是基线篡改。
        with tempfile.TemporaryDirectory(prefix="eprj3-v022-ruleoff-") as td:
            tmp = Path(td)
            bl = create_baseline(FIXTURE)
            ir = parse_eprj3_project(FIXTURE).to_dict()
            cfg_path = _write_json(
                tmp / "rules-off.json",
                {"rules": {"silkscreen_clearance": {"enabled": False}}},
            )
            spec = _position_spec(bl, include_no_new=True)
            r = run_design_tests(spec, ir, baseline=bl, before_ir=ir, config_path=str(cfg_path))
            self.assertEqual((r["overall_status"], r["exit_code"]), ("INCONCLUSIVE", 3),
                             r.get("baseline_trust_errors"))
            self.assertNotIn("baseline_trust_errors", r)
            pos = _by_assertion(r, "position_unchanged")
            self.assertEqual((pos["status"], pos["reason"]),
                             ("PASS", "position_within_tolerance"))
            no_new = _by_assertion(r, "no_new_findings")
            self.assertEqual((no_new["status"], no_new["reason"]),
                             ("INCONCLUSIVE", "config_changed"))


if __name__ == "__main__":
    unittest.main()
