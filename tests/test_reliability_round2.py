# -*- coding: utf-8 -*-
"""第二轮独立验收整改回归（P0-1/2/3/4）。自包含合成 fixture，复刻 GPT 官方回读反例。

P0-1 采购来源证据优先级：独立 ATTR > 内嵌 > 器件库（conflict/inverse 两方向）。
P0-2 显式清空 vs 缺失 vs 继承：禁止跨文档补值（emptySP/MP/Val/nullSP）。
P0-3 采购锁定：有效身份进入基线投影；新基线捕获变化、旧基线迁移未决；legacy 哈希兼容。
P0-4 跨板身份：board 过滤不回退全局；板名/PCB名/UUID 区分；跨板共用图元 ID 删件检出。
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.material_identity import resolve_component_identity
from eprj3_doctor.component_review import _find_comp, _resolve_board_uuid, review_component
from eprj3_doctor.design_tests import (run_design_tests, _assert_component_unchanged,
                                        _resolve_component, _component_identity_key)
from eprj3_doctor.baseline import semantic_sha256, effective_identity_sha256, build_semantic_snapshot
from eprj3_doctor.material_snapshot import build_snapshot
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config
from eprj3_doctor.coverage import build_coverage

DEV_NEW = {"attributes": {"Value": "4.7kΩ", "Supplier Part": "C23162", "Manufacturer Part": "0603WAF4701T5E"}}


def _comp(cid, desig, *, device="d1", board="b1", embedded=None, value=None, sp=None, mp=None,
          fp="fp1", pcb="PCB1", pcb_uuid="pcbdoc1"):
    return {"id": cid, "designator": desig, "kind": "device", "device_uuid": device,
            "board_uuid": board, "footprint_uuid": fp, "footprint_title": "R0603",
            "embedded_attrs": embedded or {}, "attrs": {}, "value": value,
            "supplier_part": sp, "manufacturer_part": mp, "x_mm": 0.0, "y_mm": 0.0,
            "angle": 0.0, "pcb": pcb, "pcb_uuid": pcb_uuid}


def _ir(sch, pcb, devices, docs=None):
    return {"schematics": {"components": sch, "pages": []},
            "pcb": {"components": pcb, "pads": [],
                    "documents": docs or [{"uuid": "pcbdoc1", "title": "PCB1", "board_uuid": "b1"}]},
            "devices": devices, "nets": []}


def _ident_result(ir, desig="R12", board=None):
    t = {"designator": desig}
    if board:
        t["board"] = board
    spec = {"schema_version": "1.0", "tests": [{"id": "ID", "assert": "procurement_identity_consistent", "target": t}]}
    return run_design_tests(spec, ir)["results"][0]


class P01SourcePriorityTest(unittest.TestCase):
    def test_conflict_independent_wins_fail(self):
        # conflict：独立 C21190、内嵌 C23162 → 官方 C21190；sch C23162 → 必须 FAIL
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162",
                                                         "Manufacturer Part": "0603WAF4701T5E"}, sp="C21190")
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        self.assertEqual(resolve_component_identity(pcb, ir["devices"])["effective_identity"]["supplier_part"], "C21190")
        self.assertEqual(_ident_result(ir)["status"], "FAIL")

    def test_inverse_independent_wins_pass(self):
        # inverse：独立 C23162、内嵌 C21190 → 官方 C23162；sch C23162 → PASS（不得采用错误内嵌来源）
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C21190",
                                                         "Manufacturer Part": "0603WAF4701T5E"}, sp="C23162")
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        self.assertEqual(resolve_component_identity(pcb, ir["devices"])["effective_identity"]["supplier_part"], "C23162")
        self.assertEqual(_ident_result(ir)["status"], "PASS")

    def test_control_order_embedded_when_instance_absent_fail(self):
        # control-order：独立缺失、内嵌 C21190 → 官方 C21190；sch C23162 → FAIL（第一轮保持）
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C21190",
                                                         "Manufacturer Part": "0603WAF4701T5E"})
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        self.assertEqual(_ident_result(ir)["status"], "FAIL")

    def test_conflict_evidence_propagates_to_review(self):
        sch = _comp("s", "R12", device="dnew", sp="C23162", mp="0603WAF4701T5E", value="4.7kΩ")
        pcb = _comp("p", "R12", device="dnew", embedded={"Supplier Part": "C23162"}, sp="C21190")
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        rev = review_component(ir, "R12")
        self.assertTrue(any(c["kind"] == "embedded_vs_instance_attr" for c in rev["identity_conflicts"]))
        self.assertEqual(rev["effective_identity"]["pcb"]["supplier_part"], "C21190")


class P02ExplicitClearTest(unittest.TestCase):
    def setUp(self):
        self.snap_obj = build_snapshot(
            {"C23162": {"category": "resistor", "value": "4.7kΩ", "manufacturer_part": "0603WAF4701T5E",
                        "source_url": "https://example.invalid/C23162", "queried_at": "2026-12-17"}},
            [{"url": "https://example.invalid", "queried_at": "2026-12-17"}])
        self.td = tempfile.mkdtemp(prefix="r2-snap-")
        self.snap = Path(self.td) / "snap.json"
        self.snap.write_text(json.dumps(self.snap_obj), encoding="utf-8")

    def _spec_result(self, pcb):
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        spec = {"schema_version": "1.0", "tests": [
            {"id": "SP", "assert": "procurement_spec_matches_design", "target": {"designator": "R12"},
             "material_snapshot": str(self.snap)}]}
        return run_design_tests(spec, ir)["results"][0]

    def test_empty_sp_not_cross_filled(self):
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "",
                                                         "Manufacturer Part": "0603WAF4701T5E"})
        r = self._spec_result(pcb)
        self.assertEqual(r["status"], "INCONCLUSIVE")  # 官方 BOM SP 为空，不得用 sch 补值
        self.assertEqual(r["reason"], "no_trusted_source_for_supplier")

    def test_empty_mp_not_cross_filled(self):
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162",
                                                         "Manufacturer Part": ""})
        r = self._spec_result(pcb)
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertEqual(r["reason"], "manufacturer_part_missing")

    def test_empty_value_not_cross_filled(self):
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "", "Supplier Part": "C23162",
                                                         "Manufacturer Part": "0603WAF4701T5E"})
        r = self._spec_result(pcb)
        self.assertEqual(r["status"], "INCONCLUSIVE")

    def test_null_sp_inherits_device_pass(self):
        # nullSP：JSON null → 合法继承器件库 C23162 → PASS
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": None,
                                                         "Manufacturer Part": "0603WAF4701T5E"})
        r = self._spec_result(pcb)
        self.assertEqual(r["status"], "PASS")

    def test_no_pcb_object_uses_schematic(self):
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")
        ir = _ir([sch], [], {"dnew": DEV_NEW})
        spec = {"schema_version": "1.0", "tests": [
            {"id": "SP", "assert": "procurement_spec_matches_design", "target": {"designator": "R12"},
             "material_snapshot": str(self.snap)}]}
        self.assertEqual(run_design_tests(spec, ir)["results"][0]["status"], "PASS")


class P03ProcurementLockTest(unittest.TestCase):
    def _ctx(self, before_comp, after_comp, *, trusted=True):
        # R3：新增身份投影须受外部信任锚保护（trusted 模拟 full 锚已绑定 / before_ir 回归）。
        return {"before_snapshot": {"components": [before_comp]},
                "before_components": [before_comp], "after_components": [after_comp],
                "devices": {"dnew": DEV_NEW}, "boards": [{"uuid": "pcbdoc1", "title": "PCB1", "board_uuid": "b1"}],
                "baseline_new_identity_trusted": trusted}

    def test_new_baseline_catches_supplier_change(self):
        # 新基线含 effective_identity（C23162）；after 有效 C21190 → FAIL
        before = _comp("p", "R12", device="dnew", embedded={"Supplier Part": "C23162"})
        before["effective_identity"] = {"value": "4.7kΩ", "manufacturer_part": "0603WAF4701T5E", "supplier_part": "C23162"}
        after = _comp("p", "R12", device="dnew", embedded={"Supplier Part": "C21190"})
        t = {"id": "L", "assert": "component_unchanged", "fields": ["supplier_part"], "target": {"designator": "R12"}}
        self.assertEqual(_assert_component_unchanged(t, self._ctx(before, after))["status"], "FAIL")

    def test_old_baseline_migration_inconclusive(self):
        # 旧基线：无 effective_identity、独立采购字段全 None、无内嵌 → 证据不足未决
        before = _comp("p", "R12", device="dnew")  # value/sp/mp None, embedded {}
        del before["embedded_attrs"]
        after = _comp("p", "R12", device="dnew", embedded={"Supplier Part": "C21190"})
        t = {"id": "L", "assert": "component_unchanged", "fields": ["supplier_part"], "target": {"designator": "R12"}}
        r = _assert_component_unchanged(t, self._ctx(before, after))
        self.assertEqual(r["status"], "INCONCLUSIVE")
        self.assertEqual(r["reason"], "baseline_migration_required")

    def test_legacy_semantic_hash_excludes_effective_identity(self):
        # 同一工程：含/不含 effective_identity 的快照 legacy semantic_sha256 相同（兼容旧基线信任锚）
        pcb = [_comp("p", "R12", device="dnew", embedded={"Supplier Part": "C23162"})]
        ir = _ir([], pcb, {"dnew": DEV_NEW})
        cfg = load_rules_config()
        rep = run_rules(ir, cfg)
        cov = build_coverage(ir, cfg, rep)
        snap = build_semantic_snapshot(ir, cfg, rep, cov)
        h_with = semantic_sha256(snap)
        snap_legacy = dict(snap)
        snap_legacy["components"] = [{k: v for k, v in c.items() if k not in ("effective_identity", "pcb_uuid")}
                                     for c in snap["components"]]
        self.assertEqual(h_with, semantic_sha256(snap_legacy))
        # 有效身份独立锚覆盖新字段
        self.assertEqual(len(effective_identity_sha256(snap)), 64)


class P04CrossBoardIdentityTest(unittest.TestCase):
    def test_board_resolution_name_uuid(self):
        boards = [{"uuid": "pcbdoc1", "title": "PCB1", "board_uuid": "b1"},
                  {"uuid": "pcbdoc2", "title": "PCB2", "board_uuid": "b2"}]
        self.assertEqual(_resolve_board_uuid(boards, "PCB2"), "b2")     # PCB 文档名
        self.assertEqual(_resolve_board_uuid(boards, "pcbdoc2"), "b2")  # PCB 文档 uuid
        self.assertEqual(_resolve_board_uuid(boards, "b2"), "b2")       # 板 uuid
        self.assertIsNone(_resolve_board_uuid(boards, "DOES_NOT_EXIST"))

    def test_wrong_board_no_global_fallback(self):
        pcb = [_comp("p", "R12", device="dnew", board="b1", sp="C23162")]
        ir = _ir([], pcb, {"dnew": DEV_NEW})
        comp, err, _ = _resolve_component(pcb, {"designator": "R12", "board": "DOES_NOT_EXIST"},
                                          ir["pcb"]["documents"])
        self.assertIsNone(comp)
        self.assertEqual(err, "board_not_found")
        r = _ident_result(ir, board="DOES_NOT_EXIST")
        self.assertNotEqual(r["status"], "PASS")

    def test_cross_board_shared_id_deletion_object_id(self):
        # PCB1/PCB2 R6 共用图元 ID；删 PCB2 R6 → object_id 模式必须检出
        docs = [{"uuid": "pd1", "title": "PCB1", "board_uuid": "b1"},
                {"uuid": "pd2", "title": "PCB2", "board_uuid": "b2"}]
        before = [_comp("shared", "R6", board="b1", pcb="PCB1", pcb_uuid="pd1"),
                  _comp("shared", "R6", board="b2", pcb="PCB2", pcb_uuid="pd2")]
        after = [_comp("shared", "R6", board="b1", pcb="PCB1", pcb_uuid="pd1")]
        ir_b = _ir([], before, {}, docs)
        ir_a = _ir([], after, {}, docs)
        for mode in ("object_id", "semantic"):
            spec = {"schema_version": "1.0", "tests": [
                {"id": "D", "assert": "no_unexpected_deletions", "identity_mode": mode}]}
            r = run_design_tests(spec, ir_a, before_ir=ir_b)["results"][0]
            self.assertEqual(r["status"], "FAIL", mode)

    def test_cross_board_component_exists_no_borrow(self):
        docs = [{"uuid": "pd1", "title": "PCB1", "board_uuid": "b1"},
                {"uuid": "pd2", "title": "PCB2", "board_uuid": "b2"}]
        after = [_comp("shared", "R6", board="b1", pcb="PCB1", pcb_uuid="pd1")]
        ir = _ir([], after, {}, docs)
        spec = {"schema_version": "1.0", "tests": [
            {"id": "E", "assert": "component_exists", "target": {"designator": "R6", "board": "PCB2"}}]}
        self.assertEqual(run_design_tests(spec, ir)["results"][0]["status"], "FAIL")

    def test_identity_key_scoped(self):
        c1 = _comp("shared", "R6", board="b1", pcb="PCB1", pcb_uuid="pd1")
        c2 = _comp("shared", "R6", board="b2", pcb="PCB2", pcb_uuid="pd2")
        self.assertNotEqual(_component_identity_key(c1), _component_identity_key(c2))

    def test_single_board_lost_assoc_inference(self):
        # 单板原理图板关联丢失：按位号安全推断（保留正常断言），不回退全局多板
        sch = [_comp("s", "R12", device="dnew", board="", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")]
        pcb = [_comp("p", "R12", device="dnew", board="b1", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162",
                                                                      "Manufacturer Part": "0603WAF4701T5E"})]
        ir = _ir(sch, pcb, {"dnew": DEV_NEW})
        spec = {"schema_version": "1.0", "tests": [
            {"id": "V", "assert": "component_value_equals", "target": {"designator": "R12", "board": "PCB1"},
             "expected_value": "4.7kΩ", "scope": "both"}]}
        self.assertEqual(run_design_tests(spec, ir)["results"][0]["status"], "PASS")


if __name__ == "__main__":
    unittest.main()