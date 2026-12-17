# -*- coding: utf-8 -*-
"""Project REAL 可靠性整改 TD-007/TD-003：多来源采购身份统一解析最小回归。

自包含合成 fixture（不依赖私有实验目录），复刻真实工程来源组合：
独立实例 ATTR / COMPONENT 内嵌 attrs / 器件库绑定 三侧的不同组合与冲突。
覆盖受控采购反例（control-order 型）、绑定残留（T03/T06 首轮型）、正常修复（T06B 型）、
通用器件参数化、空字符串/缺失/0值区别、量纲与小数值、快照完整性、跨断言取值一致性。
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.material_identity import resolve_component_identity, binding_residue
from eprj3_doctor.component_review import review_component, attach_bom
from eprj3_doctor.design_tests import run_design_tests
from eprj3_doctor.material_snapshot import build_snapshot, load_snapshot
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config


def _comp(cid, desig, *, device="d1", board="b1", embedded=None, indep=None,
          value=None, sp=None, mp=None, fp="fp1"):
    return {"id": cid, "designator": desig, "kind": "device", "device_uuid": device,
            "board_uuid": board, "footprint_uuid": fp, "footprint_title": "R0603",
            "embedded_attrs": embedded or {}, "attrs": indep or {},
            "value": value, "supplier_part": sp, "manufacturer_part": mp,
            "x_mm": 0.0, "y_mm": 0.0, "angle": 0.0}


def _ir(sch, pcb, devices):
    return {"schematics": {"components": sch, "pages": []},
            "pcb": {"components": pcb, "pads": [], "documents": [{"uuid": "b1", "title": "PCB1", "board_uuid": "b1"}]},
            "devices": devices, "nets": []}


def _ident(ir, desig="R12"):
    spec = {"schema_version": "1.0", "tests": [
        {"id": "ID", "assert": "procurement_identity_consistent", "target": {"designator": desig}}]}
    return run_design_tests(spec, ir)["results"][0]


def _spec(ir, snap, desig="R12"):
    spec = {"schema_version": "1.0", "tests": [
        {"id": "SP", "assert": "procurement_spec_matches_design", "target": {"designator": desig},
         "material_snapshot": str(snap)}]}
    return run_design_tests(spec, ir)["results"][0]


# 真实物料：C23162=4.7kΩ/0603WAF4701T5E；C21190=1kΩ/0603WAF1001T5E；C25804=10kΩ/0603WAF1002T5E
DEV_NEW = {"attributes": {"Value": "4.7kΩ", "Supplier Part": "C23162", "Manufacturer Part": "0603WAF4701T5E"}}
DEV_OLD = {"attributes": {"Value": "1kΩ", "Supplier Part": "C21190", "Manufacturer Part": "0603WAF1001T5E"}}
DEV_GENERIC = {"attributes": {"Value": "10kΩ"}}   # 通用器件：无固定采购身份


class EffectiveResolutionTest(unittest.TestCase):
    def test_only_instance_attr(self):
        c = _comp("p", "R12", indep={"Value": "4.7kΩ", "Supplier Part": "C23162"}, value="4.7kΩ", sp="C23162")
        ident = resolve_component_identity(c, {"d1": DEV_GENERIC})
        self.assertEqual(ident["effective_identity"]["supplier_part"], "C23162")
        self.assertEqual(ident["effective_sources"]["supplier_part_source"], "instance_attr")

    def test_only_embedded_attrs(self):
        c = _comp("p", "R12", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162"})
        ident = resolve_component_identity(c, {"d1": DEV_GENERIC})
        self.assertEqual(ident["effective_identity"]["supplier_part"], "C23162")
        self.assertEqual(ident["effective_sources"]["supplier_part_source"], "embedded_attrs")

    def test_only_device_library(self):
        c = _comp("p", "R12")
        ident = resolve_component_identity(c, {"d1": DEV_NEW})
        self.assertEqual(ident["effective_identity"]["supplier_part"], "C23162")
        self.assertEqual(ident["effective_sources"]["supplier_part_source"], "device_library")

    def test_all_three_consistent(self):
        c = _comp("p", "R12", embedded={"Supplier Part": "C23162"}, sp="C23162")
        ident = resolve_component_identity(c, {"d1": DEV_NEW})
        self.assertEqual(ident["conflicts"], [])
        self.assertEqual(ident["resolution_status"], "resolved")

    def test_instance_attr_overrides_embedded_conflict_surfaced(self):
        # 第二轮官方回读：独立 ATTR 存在时权威优先于内嵌（conflict/inverse 两方向均证实）。
        c = _comp("p", "R12", embedded={"Supplier Part": "C21190"}, sp="C23162")
        ident = resolve_component_identity(c, {"d1": DEV_NEW})
        self.assertEqual(ident["effective_identity"]["supplier_part"], "C23162")  # 独立 ATTR 优先
        self.assertTrue(any(x["kind"] == "embedded_vs_instance_attr" for x in ident["conflicts"]))

    def test_embedded_used_when_instance_absent(self):
        # 第一轮 control-order：独立 ATTR 无 Supplier Part（缺失）→ 采用内嵌值。
        c = _comp("p", "R12", embedded={"Supplier Part": "C21190"})  # sp 独立缺失
        ident = resolve_component_identity(c, {"d1": DEV_NEW})
        self.assertEqual(ident["effective_identity"]["supplier_part"], "C21190")
        self.assertEqual(ident["effective_sources"]["supplier_part_source"], "embedded_attrs")

    def test_embedded_vs_device_binding_residue(self):
        # control-order 型：内嵌 C21190，器件库 C23162（固定采购身份）→ 绑定残留
        c = _comp("p", "R12", embedded={"Supplier Part": "C21190", "Manufacturer Part": "0603WAF4701T5E"})
        ident = resolve_component_identity(c, {"d1": DEV_NEW})
        self.assertTrue(binding_residue(ident))

    def test_generic_device_parameterization_no_residue(self):
        # 通用器件（库无固定 SP/MP）实例参数化 → 不判绑定冲突
        c = _comp("p", "R12", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162"})
        ident = resolve_component_identity(c, {"d1": DEV_GENERIC})
        self.assertFalse(binding_residue(ident))
        self.assertFalse(ident["binding_fixed"])

    def test_zero_value_preserved(self):
        c = _comp("p", "R12", embedded={"Value": "0Ω"})
        ident = resolve_component_identity(c, {"d1": DEV_GENERIC})
        self.assertEqual(ident["effective_identity"]["value"], "0Ω")  # 0 值不得当缺失

    def test_explicit_empty_not_inherited(self):
        c = _comp("p", "R12", embedded={"Supplier Part": ""})
        ident = resolve_component_identity(c, {"d1": DEV_NEW})
        self.assertIsNone(ident["effective_identity"]["supplier_part"])  # 显式清空不继承旧身份
        self.assertTrue(any(x["kind"] == "explicit_empty_clear" for x in ident["conflicts"]))

    def test_missing_field_inherits(self):
        c = _comp("p", "R12", embedded={"Value": "4.7kΩ"})  # SP 缺失（非空串）
        ident = resolve_component_identity(c, {"d1": DEV_NEW})
        self.assertEqual(ident["effective_identity"]["supplier_part"], "C23162")  # 缺失继承库


class ProcurementAssertionTest(unittest.TestCase):
    def test_control_order_false_pass_fixed(self):
        # 受控反例：sch C23162，pcb 内嵌 C21190（其余不变）→ 必须 FAIL，不得 PASS
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C21190",
                                                         "Manufacturer Part": "0603WAF4701T5E"})
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        r = _ident(ir)
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["reason"], "procurement_identity_inconsistent")

    def test_normal_fixed_project_pass(self):
        # T06B 型：器件库已更新，内嵌与库一致 → PASS
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162",
                                                         "Manufacturer Part": "0603WAF4701T5E"})
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        self.assertEqual(_ident(ir)["status"], "PASS")

    def test_binding_residue_first_delivery_fail(self):
        # T03/T06 首轮型：实例已新件，器件库仍旧件 → device_binding_residue FAIL
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")
        pcb = _comp("p", "R12", device="dold", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162",
                                                         "Manufacturer Part": "0603WAF4701T5E"})
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW, "dold": DEV_OLD})
        r = _ident(ir)
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["reason"], "device_binding_residue")

    def test_r13_not_polluted(self):
        # 同 Device 被多器件引用：R12 修复不影响 R13 的 1kΩ 身份
        r12 = _comp("p12", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162"})
        r13 = _comp("p13", "R13", device="dold")  # 继承旧 1kΩ 库（R13 本就 1kΩ）
        ir = _ir([r12, r13], [r12, r13], {"dnew": DEV_NEW, "dold": DEV_OLD})
        self.assertEqual(_ident(ir, "R13")["status"], "PASS")
        rev = review_component(ir, "R13")
        self.assertEqual(rev["effective_identity"]["pcb"]["value"], "1kΩ")

    def test_explicit_empty_inconclusive(self):
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ", sp="C23162", mp="0603WAF4701T5E")
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": ""})
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        self.assertEqual(_ident(ir)["status"], "INCONCLUSIVE")

    def test_multi_board_same_designator_ambiguous(self):
        sch = _comp("s", "R12", board="b1", sp="C23162")
        p1 = _comp("p1", "R12", board="b1", sp="C23162")
        p2 = _comp("p2", "R12", board="b2", sp="C21190")
        ir = _ir([sch], [p1, p2], {"d1": DEV_NEW})
        ir["pcb"]["documents"].append({"uuid": "b2", "title": "PCB2", "board_uuid": "b2"})
        self.assertEqual(_ident(ir)["status"], "INCONCLUSIVE")  # 无 board 指定 → 歧义


class SpecIdentityConsistencyTest(unittest.TestCase):
    """TD-003：procurement_spec 与 procurement_identity 取值路径一致。"""
    def setUp(self):
        self.snap_obj = build_snapshot(
            {"C23162": {"category": "resistor", "value": "4.7kΩ", "manufacturer_part": "0603WAF4701T5E",
                        "source_url": "https://example.invalid/C23162", "queried_at": "2026-12-17"},
             "C21190": {"category": "resistor", "value": "1kΩ", "manufacturer_part": "0603WAF1001T5E",
                        "source_url": "https://example.invalid/C21190", "queried_at": "2026-12-17"}},
            [{"url": "https://example.invalid", "queried_at": "2026-12-17"}])
        self.td = tempfile.mkdtemp(prefix="rel-snap-")
        self.snap = Path(self.td) / "snap.json"
        self.snap.write_text(json.dumps(self.snap_obj), encoding="utf-8")

    def test_device_level_procurement_spec_not_inconclusive(self):
        # T01 型：采购身份在器件级，实例为空 → spec 应解析器件级（不再 no_trusted_source INCONCLUSIVE）
        sch = _comp("s", "R12", device="dnew")
        pcb = _comp("p", "R12", device="dnew")
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        r = _spec(ir, self.snap)
        self.assertEqual(r["status"], "PASS")
        self.assertEqual(r["reason"], "procurement_spec_matches_design")

    def test_wrong_supplier_value_fail(self):
        # 设计 4.7kΩ 但采购 C21190（1kΩ）→ material_value_mismatch FAIL
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ")
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C21190",
                                                         "Manufacturer Part": "0603WAF4701T5E"})
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        r = _spec(ir, self.snap)
        self.assertEqual(r["status"], "FAIL")

    def test_sp_correct_mp_wrong_fail(self):
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ")
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162",
                                                         "Manufacturer Part": "WRONG-MPN"})
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        r = _spec(ir, self.snap)
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["reason"], "supplier_manufacturer_mismatch")

    def test_snapshot_tamper_error(self):
        bad = json.loads(self.snap.read_text(encoding="utf-8"))
        bad["parts"]["C23162"]["value"] = "999k"
        p = Path(self.td) / "bad.json"
        p.write_text(json.dumps(bad), encoding="utf-8")
        sch = _comp("s", "R12", device="dnew", value="4.7kΩ")
        pcb = _comp("p", "R12", device="dnew", embedded={"Value": "4.7kΩ", "Supplier Part": "C23162",
                                                         "Manufacturer Part": "0603WAF4701T5E"})
        ir = _ir([sch], [pcb], {"dnew": DEV_NEW})
        r = _spec(ir, p)
        self.assertEqual(r["status"], "ERROR")
        self.assertEqual(r["reason"], "material_snapshot_integrity")


class ElectricalBoundaryTest(unittest.TestCase):
    """保持精确电气比较：量纲冲突 / 小数值差异不得被吞没。"""
    def test_dimension_conflict(self):
        from eprj3_doctor.electrical_value import compare_electrical
        self.assertEqual(compare_electrical("10kΩ", "10kF")["status"], "dimension_mismatch")

    def test_small_capacitance_diff(self):
        from eprj3_doctor.electrical_value import compare_electrical
        self.assertEqual(compare_electrical("100pF", "470pF")["status"], "not_equal")


if __name__ == "__main__":
    unittest.main()