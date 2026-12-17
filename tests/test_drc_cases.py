"""评审 P0.3：DRC 对照案例离线侧断言 + 分类函数单测（不依赖客户端）。

覆盖：
- 我们的 E006 对 01/05/08/09/10 报、02/03/04/07 不报、11/12 不报（OUT_OF_SCOPE）；
- 06 边界仅记录、不断言方向；
- human-truth 与离线结论一致性（boundary 除外）；
- 官方 state=incomplete / failedItems>0 → INCONCLUSIVE（构造 raw dict 直调分类函数，不伪造 live incomplete）。
"""

from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
CASES_DIR = REPO_ROOT / "tests" / "fixtures" / "drc-cases"

# 以文件路径加载批量对照脚本（scripts 非包），复用其纯函数做分类单测。
_spec = importlib.util.spec_from_file_location(
    "eda_drc_crosscheck", REPO_ROOT / "scripts" / "eda_drc_crosscheck.py"
)
xcheck = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(xcheck)

VIOLATION_CASES = [
    "01-same-layer-diffnet-violation",
    "05-below-threshold",
    "08-crossing-tracks",
    "09-parallel-tracks",
    "10-endpoint-near",
]
CLEAN_CASES = [
    "02-same-layer-diffnet-ok",
    "03-same-net-close",
    "04-diff-layer-projection-cross",
    "07-above-threshold",
]
OUT_OF_SCOPE_CASES = ["11-unsupported-arc", "12-unsupported-pad-pad"]
BOUNDARY_CASE = "06-at-threshold"


def load_case(name: str):
    cdir = CASES_DIR / name
    truth = json.loads((cdir / "human-truth.json").read_text(encoding="utf-8"))
    proj = cdir / "project"
    ir = parse_eprj3_project(proj).to_dict()
    cfg = load_rules_config(project_dir=proj)
    report = run_rules(ir, cfg)
    pairs = {
        tuple(sorted(f["extra"]["pair_ids"]))
        for f in report["findings"]
        if f["rule_id"] == "E006" and f.get("extra", {}).get("pair_ids")
    }
    return truth, ir, report, pairs, cfg


def target_pair(truth) -> tuple:
    return tuple(sorted(truth["pair_ids"]))


class DrcCasesOfflineTest(unittest.TestCase):
    def test_at_least_12_cases_with_schema(self) -> None:
        dirs = sorted(d for d in CASES_DIR.iterdir() if d.is_dir() and (d / "human-truth.json").is_file())
        self.assertGreaterEqual(len(dirs), 12)
        for d in dirs:
            truth = json.loads((d / "human-truth.json").read_text(encoding="utf-8"))
            for key in ("expected", "pair_ids", "geometry_note", "truth_source"):
                self.assertIn(key, truth, f"{d.name} 缺字段 {key}")
            self.assertEqual(truth["truth_source"], "human_constructed")
            self.assertIn(truth["expected"], ("violation", "clean", "boundary", "out_of_scope"))
            self.assertTrue((d / "project").is_dir(), f"{d.name} 缺 project/")

    def test_violation_cases_reported_by_e006(self) -> None:
        for name in VIOLATION_CASES:
            with self.subTest(case=name):
                truth, _ir, _rep, pairs, _cfg = load_case(name)
                self.assertEqual(truth["expected"], "violation")
                self.assertIn(target_pair(truth), pairs, f"{name} 应被 E006 报出")

    def test_clean_cases_not_reported_by_e006(self) -> None:
        for name in CLEAN_CASES:
            with self.subTest(case=name):
                truth, _ir, _rep, pairs, _cfg = load_case(name)
                self.assertEqual(truth["expected"], "clean")
                self.assertNotIn(target_pair(truth), pairs, f"{name} 不应被 E006 报出")
                self.assertEqual(len(pairs), 0, f"{name} 远区放置应无任何 E006 对")

    def test_out_of_scope_cases_not_reported_by_e006(self) -> None:
        for name in OUT_OF_SCOPE_CASES:
            with self.subTest(case=name):
                truth, ir, _rep, pairs, _cfg = load_case(name)
                self.assertEqual(truth["expected"], "out_of_scope")
                self.assertEqual(len(pairs), 0, f"{name} E006 不覆盖 ARC/焊盘，应静默")
        # 证明确实构造了范围外对象（而非空案例）
        _t, ir_arc, _r, _p, _c = load_case("11-unsupported-arc")
        self.assertTrue(any(t["type"] == "ARC" for t in ir_arc["pcb"]["tracks"]), "11 应含 ARC 走线")
        _t, ir_pad, _r, _p, _c = load_case("12-unsupported-pad-pad")
        pad_ids = {p["id"] for p in ir_pad["pcb"]["pads"]}
        self.assertTrue({"s12_pad_alpha", "s12_pad_beta"} <= pad_ids, "12 应含两个近距焊盘")

    def test_boundary_recorded_without_direction_assertion(self) -> None:
        truth, _ir, _rep, pairs, cfg = load_case(BOUNDARY_CASE)
        self.assertEqual(truth["expected"], "boundary")
        # 仅记录离线侧是否报出，不断言方向（边界语义）
        recorded = target_pair(truth) in pairs
        self.assertIsInstance(recorded, bool)
        self.assertAlmostEqual(cfg["rules"]["clearance"]["min_clearance_mm"], truth["requirement_mm"], places=6)
        # 分类函数在可用结果下应给 BOUNDARY（不硬断言违规/干净）
        cls = xcheck.classify_case("boundary", [target_pair(truth)], set(), set(), set(), False)
        self.assertEqual(cls, "BOUNDARY")

    def test_human_truth_offline_consistency_except_boundary(self) -> None:
        for d in sorted(CASES_DIR.iterdir()):
            if not d.is_dir() or not (d / "human-truth.json").is_file():
                continue
            truth, _ir, _rep, pairs, _cfg = load_case(d.name)
            expected = truth["expected"]
            if expected == "boundary":
                continue  # 边界不做方向一致性断言
            with self.subTest(case=d.name):
                reported = target_pair(truth) in pairs
                if expected == "violation":
                    self.assertTrue(reported, f"{d.name} 人工=违规 但离线未报")
                else:  # clean / out_of_scope
                    self.assertFalse(reported, f"{d.name} 人工={expected} 但离线报出")

    def test_threshold_aligned_to_official_requirement(self) -> None:
        # 各案例离线阈值对齐官方 Track-Track 0.102mm，保证正反例可比
        for d in sorted(CASES_DIR.iterdir()):
            if not d.is_dir() or not (d / "human-truth.json").is_file():
                continue
            _t, _ir, _r, _p, cfg = load_case(d.name)
            self.assertAlmostEqual(cfg["rules"]["clearance"]["min_clearance_mm"], 0.102, places=6)


class DrcClassificationTest(unittest.TestCase):
    """纯函数单测：构造 raw dict 直调，不伪造 live incomplete。"""

    IR = {"pcb": {"tracks": [{"id": "L1", "type": "LINE"}, {"id": "L2", "type": "LINE"}]}}
    REPORT_EMPTY = {"findings": []}

    def _raw(self, state, failed_items, violations):
        return {"result": {"state": state, "failedItems": failed_items, "violations": violations}}

    def test_incomplete_state_is_inconclusive(self) -> None:
        raw = self._raw("incomplete", 0, [])
        self.assertTrue(xcheck.is_inconclusive("incomplete", 0))
        summary = xcheck.compute_crosscheck(self.IR, self.REPORT_EMPTY, raw)
        self.assertEqual(summary["verdict"], "INCONCLUSIVE")
        cls = xcheck.classify_case("violation", [("L1", "L2")], set(), set(), set(), True)
        self.assertEqual(cls, "INCONCLUSIVE")

    def test_failed_items_positive_is_inconclusive(self) -> None:
        raw = self._raw("failed", 2, [])
        self.assertTrue(xcheck.is_inconclusive("failed", 2))
        summary = xcheck.compute_crosscheck(self.IR, self.REPORT_EMPTY, raw)
        self.assertEqual(summary["verdict"], "INCONCLUSIVE")

    def test_failed_state_zero_failed_items_not_inconclusive(self) -> None:
        # state=failed 且 failedItems=0 是「完整且确有违规/或仅单对象噪声」，不得当 incomplete
        raw = self._raw("failed", 0, [])
        self.assertFalse(xcheck.is_inconclusive("failed", 0))
        summary = xcheck.compute_crosscheck(self.IR, self.REPORT_EMPTY, raw)
        self.assertEqual(summary["verdict"], "PASS")

    def test_raw_none_is_inconclusive(self) -> None:
        summary = xcheck.compute_crosscheck(self.IR, self.REPORT_EMPTY, None)
        self.assertEqual(summary["verdict"], "INCONCLUSIVE")

    def test_classify_tp_fp_fn_tn(self) -> None:
        pair = ("L1", "L2")
        self.assertEqual(xcheck.classify_case("violation", [pair], {pair}, set(), set(), False), "TP")
        self.assertEqual(xcheck.classify_case("violation", [pair], set(), {pair}, set(), False), "FP")
        self.assertEqual(xcheck.classify_case("violation", [pair], set(), set(), {pair}, False), "FN")
        self.assertEqual(xcheck.classify_case("clean", [pair], set(), set(), set(), False), "TN")

    def test_classify_out_of_scope_and_boundary(self) -> None:
        pair = ("L1", "L2")
        self.assertEqual(xcheck.classify_case("out_of_scope", [pair], set(), set(), {pair}, False), "OUT_OF_SCOPE")
        self.assertEqual(xcheck.classify_case("boundary", [pair], set(), set(), set(), False), "BOUNDARY")
        # incomplete 优先级最高
        self.assertEqual(xcheck.classify_case("out_of_scope", [pair], set(), set(), set(), True), "INCONCLUSIVE")

    def test_arc_pair_out_of_scope_not_fn(self) -> None:
        # 官方报 ARC↔LINE，但 E006 支持范围仅 LINE↔LINE → 不计 FN，记范围外
        ir = {"pcb": {"tracks": [{"id": "L1", "type": "LINE"}, {"id": "A1", "type": "ARC"}]}}
        raw = self._raw("failed", 0, [{"obj1": "A1", "obj2": "L1", "obj1Type": "Track", "obj2Type": "Track"}])
        summary = xcheck.compute_crosscheck(ir, self.REPORT_EMPTY, raw)
        self.assertEqual(summary["FN"], 0)
        self.assertEqual(summary["drc_in_supported_scope"], 0)
        self.assertEqual(summary["drc_out_of_scope"], 1)
        self.assertIn("Track", summary["out_of_scope_object_types"])

    def test_line_pair_tp_agreement(self) -> None:
        report = {"findings": [{"rule_id": "E006", "extra": {"pair_ids": ["L1", "L2"]}}]}
        raw = self._raw("failed", 0, [{"obj1": "L2", "obj2": "L1", "obj1Type": "Track", "obj2Type": "Track"}])
        summary = xcheck.compute_crosscheck(self.IR, report, raw)
        self.assertEqual(summary["TP"], 1)
        self.assertEqual(summary["FP"], 0)
        self.assertEqual(summary["FN"], 0)
        self.assertEqual(summary["verdict"], "PASS")


if __name__ == "__main__":
    unittest.main()
