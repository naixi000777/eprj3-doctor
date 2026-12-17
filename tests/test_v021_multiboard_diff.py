"""v0.2.1 多板语义 Diff：物理文档作用域身份、fail-closed 与全几何检漏。

使用真实 tests/fixtures/multiboard-scope：两板共用几乎所有 PCB 图元 id、位号相同，
但 pcb_uuid / board_uuid 不同；原理图两套页也共用器件 id。测试锁定：
- changes/deleted/added 的稳定 semantic_key / scope；
- 同 raw id 两板同时或单板修改 x/value/attrs/pad/track/outline 都列出并 FAIL；
- 重复作用域复合键 semantic_diff 抛 ValueError、verify_fix 返回非 PASS；
- 缺失作用域不误合并；pcb_uuid 缺失时可显式回退 board_uuid；
- 白名单与 W001/E004/E002 修复意图豁免都按作用域匹配，单板旧行为不变；
- 网络指纹按作用域焊盘隔离，单板纯改名仍维持 net_topology_equal。
"""

from __future__ import annotations

import copy
import unittest
from pathlib import Path
from typing import Any

from eprj3_doctor import fix_contract
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
MULTIBOARD = FIXTURES / "multiboard-scope" / "project"
GOOD_BOARD = FIXTURES / "good-board" / "project"

PCB1 = "31fcc6617aca97ff"
PCB2 = "pcb2uuid00000001"
BOARD1 = "b928e3404d112d89"
BOARD2 = "board2uuid0000001"
SCH_PAGE1 = "ea6d0c40a1576515"
SCH_PAGE2 = "sheet2uuid0000000"

R1_ID = "c38c215abc7bd2be"
PAD_ID = "af904f310668056e:e15"
TRACK_ID = "62c924ee718e4734"
SILK_ID = "af904f310668056ee18"
OUTLINE_ID = "06bf6d5071462681"
SCH_COMP_ID = "fde235b382218cb5"

_IR_CACHE: dict[str, dict[str, Any]] = {}


def _parsed(path: Path) -> dict[str, Any]:
    key = str(path)
    if key not in _IR_CACHE:
        _IR_CACHE[key] = parse_eprj3_project(path).to_dict()
    return copy.deepcopy(_IR_CACHE[key])


def _comp(ir: dict[str, Any], pcb_uuid: str) -> dict[str, Any]:
    return next(c for c in ir["pcb"]["components"] if c["id"] == R1_ID and c.get("pcb_uuid") == pcb_uuid)


def _pcb_item(ir: dict[str, Any], collection: str, raw_id: str, pcb_uuid: str) -> dict[str, Any]:
    return next(x for x in ir["pcb"][collection] if x["id"] == raw_id and x["pcb_uuid"] == pcb_uuid)


def _sch_comp(ir: dict[str, Any], page_uuid: str) -> dict[str, Any]:
    return next(
        c for c in ir["schematics"]["components"]
        if c["id"] == SCH_COMP_ID and c["page_uuid"] == page_uuid
    )


def _verify(
    before_ir: dict[str, Any],
    after_ir: dict[str, Any],
    *,
    before_report: dict[str, Any] | None = None,
    after_report: dict[str, Any] | None = None,
    allowed_changes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    br = before_report if before_report is not None else run_rules(before_ir)
    ar = after_report if after_report is not None else run_rules(after_ir)
    return fix_contract.verify_fix(
        br, ar, None,
        before_ir=before_ir, after_ir=after_ir, allowed_changes=allowed_changes,
    )


def _report_with(findings: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "findings": findings,
        "summary": {
            "error": sum(1 for f in findings if f.get("severity") == "error"),
            "warning": sum(1 for f in findings if f.get("severity") == "warning"),
        },
    }


def _scope_pcb(pcb_uuid: str, board_uuid: str) -> dict[str, Any]:
    return {
        "kind": "pcb",
        "scope_id": pcb_uuid,
        "scope_field": "pcb_uuid",
        "pcb_uuid": pcb_uuid,
        "page_uuid": None,
        "board_uuid": board_uuid,
    }


class SemanticScopeOutputTest(unittest.TestCase):
    def test_projection_version_scope_model_and_exact_row_shape(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        _comp(after, PCB1)["x_mm"] += 1.0
        _comp(after, PCB2)["x_mm"] += 1.0
        diff = fix_contract.semantic_diff(base, after)
        self.assertEqual(diff["projection_version"], fix_contract.SEMANTIC_PROJECTION_VERSION)
        self.assertGreaterEqual(diff["projection_version"], 3)
        self.assertEqual(diff["scope_model"], {
            "multi_board": True,
            "legacy_unscoped": False,
            "raw_object_id_compatible": False,
        })
        self.assertEqual(len(diff["changes"]), 2)
        by_scope = {c["scope"]["scope_id"]: c for c in diff["changes"]}
        for pcb_uuid, board_uuid in ((PCB1, BOARD1), (PCB2, BOARD2)):
            row = by_scope[pcb_uuid]
            self.assertEqual(row["object_id"], R1_ID)  # 旧原始 id 保留
            self.assertEqual(row["semantic_key"], f"pcb:{pcb_uuid}:components:{R1_ID}")
            self.assertEqual(row["scope"], _scope_pcb(pcb_uuid, board_uuid))
            self.assertEqual((row["category"], row["field"]), ("components", "x_mm"))
        self.assertEqual(diff["unexpected_changes"], diff["changes"])

    def test_real_fixture_all_colliding_categories_have_distinct_keys(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        for pcb_uuid in (PCB1, PCB2):
            _comp(after, pcb_uuid)["x_mm"] += 1.0
            _pcb_item(after, "pads", PAD_ID, pcb_uuid)["center_x_mm"] += 1.0
            _pcb_item(after, "tracks", TRACK_ID, pcb_uuid)["width_mm"] += 0.1
            _pcb_item(after, "silkscreens", SILK_ID, pcb_uuid)["x_mm"] += 1.0
            _pcb_item(after, "board_outlines", OUTLINE_ID, pcb_uuid)["geometry"]["points_mm"][0][0] += 1.0
            _sch_comp(after, SCH_PAGE1 if pcb_uuid == PCB1 else SCH_PAGE2)["x_mm"] += 1.0
        diff = fix_contract.semantic_diff(base, after)
        changes = diff["changes"]
        checks = [
            ("components", f"pcb:{PCB1}:components:{R1_ID}", f"pcb:{PCB2}:components:{R1_ID}"),
            ("components", f"schematic:{SCH_PAGE1}:components:{SCH_COMP_ID}",
             f"schematic:{SCH_PAGE2}:components:{SCH_COMP_ID}"),
            ("pads", f"pcb:{PCB1}:pads:{PAD_ID}", f"pcb:{PCB2}:pads:{PAD_ID}"),
            ("tracks", f"pcb:{PCB1}:tracks:{TRACK_ID}", f"pcb:{PCB2}:tracks:{TRACK_ID}"),
            ("silkscreens", f"pcb:{PCB1}:silkscreens:{SILK_ID}", f"pcb:{PCB2}:silkscreens:{SILK_ID}"),
            ("outlines", f"pcb:{PCB1}:outlines:{OUTLINE_ID}", f"pcb:{PCB2}:outlines:{OUTLINE_ID}"),
        ]
        for category, key1, key2 in checks:
            with self.subTest(category=category):
                keys = {c["semantic_key"] for c in changes if c["category"] == category}
                self.assertIn(key1, keys)
                self.assertIn(key2, keys)
                self.assertNotEqual(key1, key2)
        # 每条变化/新增/删除都带完整 identity 元数据；同 id 跨板不得只列一边。
        for row in changes + diff["deleted_objects"] + diff["added_objects"]:
            self.assertIsInstance(row["semantic_key"], str)
            self.assertTrue(row["semantic_key"])
            self.assertIsInstance(row["scope"], dict)
            self.assertIn(row["scope"]["kind"], ("pcb", "schematic", "legacy", "unscoped"))
            self.assertIn("scope_id", row["scope"])
            self.assertIn("scope_field", row["scope"])
        self.assertTrue(any(c["category"] == "components" and c["scope"]["scope_id"] == PCB2
                            and c["field"] == "x_mm" for c in diff["unexpected_changes"]))
        self.assertEqual(_verify(base, after)["verdict"], "FAIL")

    def test_schematic_same_raw_id_modification_only_lists_target_page(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        _sch_comp(after, SCH_PAGE2)["value"] = "TAMPERED-VALUE"
        diff = fix_contract.semantic_diff(base, after)
        comp_changes = [c for c in diff["changes"] if c["category"] == "components"]
        self.assertTrue(comp_changes)
        self.assertEqual({c["semantic_key"] for c in comp_changes},
                         {f"schematic:{SCH_PAGE2}:components:{SCH_COMP_ID}"})
        row = comp_changes[0]
        self.assertEqual(row["object_id"], SCH_COMP_ID)
        self.assertEqual(row["semantic_key"], f"schematic:{SCH_PAGE2}:components:{SCH_COMP_ID}")
        self.assertEqual(row["scope"]["kind"], "schematic")
        self.assertEqual(row["scope"]["scope_id"], SCH_PAGE2)
        self.assertEqual(row["scope"]["scope_field"], "page_uuid")
        self.assertIsNone(row["scope"]["pcb_uuid"])
        self.assertIn("value", {c["field"] for c in comp_changes})
        v = _verify(base, after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(v["unexpected_changes"])
        self.assertTrue(any(c["scope"]["scope_id"] == SCH_PAGE2 for c in v["unexpected_changes"]))
        self.assertTrue(all(c["scope"]["scope_id"] != SCH_PAGE1 for c in v["sch_electrical_changes"]))


class SymmetricMultiboardRegressionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.base = _parsed(MULTIBOARD)
        self.report = run_rules(self.base)

    def test_both_boards_r1_x_value_attrs_are_all_listed_and_fail(self) -> None:
        after = copy.deepcopy(self.base)
        for pcb_uuid in (PCB1, PCB2):
            comp = _comp(after, pcb_uuid)
            comp["x_mm"] += 1.0
            comp["value"] = "FAKE-999k\u03a9"
            comp["attrs"]["Value"] = "FAKE-999k\u03a9"
            comp["attrs"]["Tampered Attr"] = "injected"
        diff = fix_contract.semantic_diff(self.base, after)
        comp_rows = [c for c in diff["changes"] if c["category"] == "components"]
        keys = {c["semantic_key"] for c in comp_rows}
        self.assertEqual(keys, {
            f"pcb:{PCB1}:components:{R1_ID}",
            f"pcb:{PCB2}:components:{R1_ID}",
        })
        for pcb_uuid in (PCB1, PCB2):
            fields = {c["field"] for c in comp_rows if c["semantic_key"] == f"pcb:{pcb_uuid}:components:{R1_ID}"}
            self.assertTrue({"x_mm", "value", "attrs"} <= fields, fields)
        v = _verify(self.base, after, before_report=self.report, after_report=self.report)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "unexpected_changes")
        self.assertFalse(v["no_op"])
        unexpected_keys = {c["semantic_key"] for c in v["unexpected_changes"] if c["category"] == "components"}
        self.assertEqual(unexpected_keys, keys)
        for pcb_uuid in (PCB1, PCB2):
            fields = {c["field"] for c in v["unexpected_changes"]
                      if c.get("semantic_key") == f"pcb:{pcb_uuid}:components:{R1_ID}"}
            self.assertTrue({"x_mm", "value", "attrs"} <= fields, fields)

    def _assert_single_r1_change(self, target_pcb: str, other_pcb: str) -> None:
        after = copy.deepcopy(self.base)
        _comp(after, target_pcb)["x_mm"] += 1.0
        diff = fix_contract.semantic_diff(self.base, after)
        rows = [c for c in diff["changes"] if c["category"] == "components"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["semantic_key"], f"pcb:{target_pcb}:components:{R1_ID}")
        self.assertEqual(rows[0]["scope"]["scope_id"], target_pcb)
        self.assertEqual(rows[0]["field"], "x_mm")
        v = _verify(self.base, after, before_report=self.report, after_report=self.report)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "unexpected_changes")
        self.assertFalse(v["no_op"])
        self.assertTrue(v["unexpected_changes"])
        self.assertTrue(all(c["semantic_key"] == f"pcb:{target_pcb}:components:{R1_ID}"
                            for c in v["unexpected_changes"]))
        self.assertFalse(any(c.get("scope", {}).get("scope_id") == other_pcb for c in v["semantic_changes"]))

    def test_pcb1_only_r1_x_change_is_listed_and_fails(self) -> None:
        self._assert_single_r1_change(PCB1, PCB2)

    def test_pcb2_only_r1_x_change_is_listed_and_fails(self) -> None:
        self._assert_single_r1_change(PCB2, PCB1)

    def test_front_board_only_r1_pad_and_track_all_detected_and_fail(self) -> None:
        after = copy.deepcopy(self.base)
        _comp(after, PCB1)["x_mm"] += 1.0
        _pcb_item(after, "pads", PAD_ID, PCB1)["center_x_mm"] += 1.0
        _pcb_item(after, "tracks", TRACK_ID, PCB1)["width_mm"] += 0.25
        diff = fix_contract.semantic_diff(self.base, after)
        expected = {
            f"pcb:{PCB1}:components:{R1_ID}",
            f"pcb:{PCB1}:pads:{PAD_ID}",
            f"pcb:{PCB1}:tracks:{TRACK_ID}",
        }
        self.assertEqual({c["semantic_key"] for c in diff["changes"]}, expected)
        self.assertTrue(all(c["scope"]["scope_id"] == PCB1 for c in diff["changes"]))
        v = _verify(self.base, after, before_report=self.report, after_report=self.report)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "unexpected_changes")
        self.assertEqual({c["semantic_key"] for c in v["unexpected_changes"]}, expected)
        self.assertFalse(v["no_op"])

    def test_pad_and_track_changes_are_symmetric_across_both_boards(self) -> None:
        for target_pcb in (PCB1, PCB2):
            with self.subTest(target_pcb=target_pcb):
                after = copy.deepcopy(self.base)
                _pcb_item(after, "pads", PAD_ID, target_pcb)["center_y_mm"] += 1.0
                _pcb_item(after, "tracks", TRACK_ID, target_pcb)["width_mm"] += 0.25
                diff = fix_contract.semantic_diff(self.base, after, None)
                expected = {
                    f"pcb:{target_pcb}:pads:{PAD_ID}",
                    f"pcb:{target_pcb}:tracks:{TRACK_ID}",
                }
                self.assertEqual({c["semantic_key"] for c in diff["changes"]}, expected)
                self.assertEqual({c["semantic_key"] for c in diff["unexpected_changes"]}, expected)
                v = _verify(self.base, after, before_report=self.report, after_report=self.report)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertEqual({c["semantic_key"] for c in v["unexpected_changes"]}, expected)

    def test_unchanged_ir_is_noop_pass_only_when_no_other_findings(self) -> None:
        cfg = load_rules_config()
        for key in ("duplicate_or_missing_designator", "sch_pcb_consistency"):
            cfg["rules"][key]["enabled"] = False
        clean = run_rules(self.base, cfg)
        self.assertEqual(clean["summary"]["error"], 0)
        self.assertEqual(clean["summary"]["warning"], 0)
        v = fix_contract.verify_fix(
            clean, copy.deepcopy(clean), None,
            before_ir=self.base, after_ir=copy.deepcopy(self.base),
        )
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["verdict_reason"], "no_op_clean")
        self.assertTrue(v["no_op"])
        self.assertFalse(v["fix_performed"])
        self.assertEqual(v["semantic_changes"], [])
        self.assertEqual(v["unexpected_changes"], [])
        self.assertFalse(any(c["category"] == "outlines" for c in v["semantic_changes"]))
        self.assertTrue(v["net_topology_equal"])
        self.assertIsNone(v["verification_error"])
        # 原始 multiboard-scope 自带 3 条 finding：同 IR 也不冒称「已修复」，残留使 verdict 非 PASS。
        v_with_findings = _verify(self.base, copy.deepcopy(self.base), before_report=self.report,
                                   after_report=self.report)
        self.assertTrue(v_with_findings["no_op"])
        self.assertFalse(v_with_findings["fix_performed"])
        self.assertEqual(v_with_findings["verdict"], "PASS_WITH_REMAINING")
        self.assertEqual(v_with_findings["semantic_changes"], [])
        self.assertEqual(v_with_findings["unexpected_changes"], [])
        self.assertEqual(v_with_findings["resolved"], [])


class DuplicateCompositeIdentityTest(unittest.TestCase):
    def test_duplicate_pcb_component_same_scope_raises_and_verify_not_pass(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        after["pcb"]["components"].append(copy.deepcopy(_comp(after, PCB1)))
        key = f"pcb:{PCB1}:components:{R1_ID}"
        with self.assertRaises(fix_contract.DuplicateSemanticKeyError) as ctx:
            fix_contract.semantic_diff(base, after)
        self.assertIsInstance(ctx.exception, ValueError)
        message = str(ctx.exception)
        self.assertIn(key, message)
        self.assertIn(R1_ID, message)
        self.assertTrue("重复" in message or "duplicate" in message.lower())
        v = _verify(base, after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "duplicate_semantic_key")
        self.assertIn(key, v["verification_error"])
        self.assertFalse(v["no_op"])
        self.assertNotIn(v["verdict"], ("PASS", "PASS_WITH_REMAINING", "INCONCLUSIVE"))

    def test_duplicate_composite_key_fail_closed_for_every_collection(self) -> None:
        base = _parsed(MULTIBOARD)
        cases = [
            ("pcb.components", "components", lambda ir: _comp(ir, PCB1)),
            ("pcb.pads", "pads", lambda ir: _pcb_item(ir, "pads", PAD_ID, PCB1)),
            ("pcb.tracks", "tracks", lambda ir: _pcb_item(ir, "tracks", TRACK_ID, PCB1)),
            ("pcb.silkscreens", "silkscreens", lambda ir: _pcb_item(ir, "silkscreens", SILK_ID, PCB1)),
            ("pcb.board_outlines", "board_outlines", lambda ir: _pcb_item(ir, "board_outlines", OUTLINE_ID, PCB1)),
        ]
        for label, collection, pick in cases:
            with self.subTest(collection=label):
                after = copy.deepcopy(base)
                after["pcb"][collection].append(copy.deepcopy(pick(after)))
                with self.assertRaises(ValueError) as ctx:
                    fix_contract.semantic_diff(base, after)
                self.assertIn(f"pcb:{PCB1}:", str(ctx.exception))
                v = _verify(base, after)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertEqual(v["verdict_reason"], "duplicate_semantic_key")
        # 原理图器件：同 page_uuid + 同 id 重复也必须拒绝。
        after = copy.deepcopy(base)
        after["schematics"]["components"].append(copy.deepcopy(_sch_comp(after, SCH_PAGE1)))
        with self.assertRaises(ValueError) as ctx:
            fix_contract.semantic_diff(base, after)
        self.assertIn(f"schematic:{SCH_PAGE1}:components:{SCH_COMP_ID}", str(ctx.exception))

    def test_same_raw_id_in_different_scope_is_not_a_duplicate(self) -> None:
        base = _parsed(MULTIBOARD)
        diff = fix_contract.semantic_diff(base, copy.deepcopy(base))
        self.assertEqual(diff["changes"], [])
        self.assertEqual(diff["unexpected_changes"], [])
        indexed = fix_contract._index_by_id(base["pcb"]["pads"], "pads", scope_kind="pcb",
                                            legacy_unscoped=False)
        self.assertEqual(len(indexed), 50)
        self.assertIn(f"pcb:{PCB1}:pads:{PAD_ID}", indexed)
        self.assertIn(f"pcb:{PCB2}:pads:{PAD_ID}", indexed)
        self.assertEqual(indexed[f"pcb:{PCB1}:pads:{PAD_ID}"]["pcb_uuid"], PCB1)
        self.assertEqual(indexed[f"pcb:{PCB2}:pads:{PAD_ID}"]["pcb_uuid"], PCB2)

    def test_duplicate_unscoped_identity_after_scope_loss_also_fails_closed(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        target = _comp(after, PCB2)
        for field in ("pcb_uuid", "board_uuid", "board"):
            target.pop(field, None)
        after["pcb"]["components"].append(copy.deepcopy(target))
        with self.assertRaises(ValueError) as ctx:
            fix_contract.semantic_diff(base, after)
        self.assertIn(f"unscoped:after:components:{R1_ID}", str(ctx.exception))


class MissingAndFallbackScopeTest(unittest.TestCase):
    def test_missing_pcb_uuid_is_not_merged_with_scoped_object(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        target = _comp(after, PCB2)
        for field in ("pcb_uuid", "board_uuid", "board"):
            target.pop(field, None)
        diff = fix_contract.semantic_diff(base, after)
        self.assertEqual(diff["changes"], [])
        self.assertEqual(len(diff["deleted_objects"]), 1)
        self.assertEqual(len(diff["added_objects"]), 1)
        deleted = diff["deleted_objects"][0]
        added = diff["added_objects"][0]
        self.assertEqual(deleted["semantic_key"], f"pcb:{PCB2}:components:{R1_ID}")
        self.assertEqual(deleted["scope"]["kind"], "pcb")
        self.assertEqual(added["semantic_key"], f"unscoped:after:components:{R1_ID}")
        self.assertEqual(added["scope"]["kind"], "unscoped")
        self.assertNotEqual(deleted["semantic_key"], added["semantic_key"])
        self.assertEqual(diff["unexpected_changes"][0]["field"], "delete")
        self.assertEqual(diff["unexpected_changes"][1]["field"], "add")
        self.assertEqual(diff["unexpected_changes"][0]["semantic_key"], deleted["semantic_key"])
        self.assertEqual(diff["unexpected_changes"][1]["semantic_key"], added["semantic_key"])
        v = _verify(base, after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "unexpected_changes")
        self.assertFalse(any(c["category"] == "components" and c["field"] == "x_mm"
                             for c in v["semantic_changes"]))

    def test_missing_page_uuid_is_not_merged_with_other_board_schematic(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        _sch_comp(after, SCH_PAGE1).pop("page_uuid", None)
        diff = fix_contract.semantic_diff(base, after)
        self.assertFalse(any(c["category"] == "components" for c in diff["changes"]))
        deleted = [o for o in diff["deleted_objects"] if o["category"] == "components"]
        added = [o for o in diff["added_objects"] if o["category"] == "components"]
        self.assertEqual([o["semantic_key"] for o in deleted],
                         [f"schematic:{SCH_PAGE1}:components:{SCH_COMP_ID}"])
        self.assertEqual([o["semantic_key"] for o in added],
                         [f"unscoped:after:components:{SCH_COMP_ID}"])
        self.assertEqual(added[0]["scope"]["kind"], "unscoped")
        v = _verify(base, after)
        self.assertNotIn(v["verdict"], ("PASS", "PASS_WITH_REMAINING"))
        self.assertTrue(v["unexpected_changes"])

    def test_board_uuid_fallback_still_scopes_when_pcb_uuid_missing(self) -> None:
        base = _parsed(MULTIBOARD)
        _comp(base, PCB2).pop("pcb_uuid", None)
        after = copy.deepcopy(base)
        target = next(c for c in after["pcb"]["components"] if c["id"] == R1_ID and c.get("board_uuid") == BOARD2)
        target["x_mm"] += 1.0
        diff = fix_contract.semantic_diff(base, after)
        self.assertEqual(len(diff["changes"]), 1)
        row = diff["changes"][0]
        self.assertEqual(row["semantic_key"], f"pcb:{BOARD2}:components:{R1_ID}")
        self.assertEqual(row["scope"], {
            "kind": "pcb",
            "scope_id": BOARD2,
            "scope_field": "board_uuid",
            "pcb_uuid": None,
            "page_uuid": None,
            "board_uuid": BOARD2,
        })
        self.assertEqual(row["field"], "x_mm")
        self.assertEqual({c["semantic_key"] for c in diff["unexpected_changes"]}, {row["semantic_key"]})
        v = _verify(base, after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual({c["semantic_key"] for c in v["unexpected_changes"]}, {row["semantic_key"]})

    def test_same_board_uuid_different_pcb_uuid_still_distinguished(self) -> None:
        base = _parsed(MULTIBOARD)
        for collection in ("components", "pads", "tracks", "silkscreens", "board_outlines"):
            for item in base["pcb"][collection]:
                item["board_uuid"] = "shared-board-uuid"
                item["raw_board_uuid"] = "shared-board-uuid"
        for comp in base["schematics"]["components"]:
            comp["board_uuid"] = "shared-board-uuid"
            comp["raw_board_uuid"] = "shared-board-uuid"
        after = copy.deepcopy(base)
        _comp(after, PCB1)["x_mm"] += 1.0
        _comp(after, PCB2)["x_mm"] += 1.0
        diff = fix_contract.semantic_diff(base, after)
        self.assertTrue(diff["scope_model"]["multi_board"])
        comp_changes = [c for c in diff["changes"] if c["category"] == "components"]
        self.assertEqual({c["semantic_key"] for c in comp_changes}, {
            f"pcb:{PCB1}:components:{R1_ID}",
            f"pcb:{PCB2}:components:{R1_ID}",
        })
        self.assertEqual(len({c["scope"]["scope_id"] for c in comp_changes}), 2)
        self.assertEqual({c["scope"]["board_uuid"] for c in comp_changes}, {"shared-board-uuid"})

    def test_fully_scope_less_legacy_ir_still_matches_by_raw_id(self) -> None:
        before = {"pcb": {"components": [{"id": "legacy-r1", "x_mm": 1.0, "value": "10k"}]}}
        after = copy.deepcopy(before)
        after["pcb"]["components"][0]["x_mm"] = 2.0
        diff = fix_contract.semantic_diff(before, after)
        self.assertEqual(diff["scope_model"], {
            "multi_board": False,
            "legacy_unscoped": True,
            "raw_object_id_compatible": True,
        })
        self.assertEqual(len(diff["changes"]), 1)
        row = diff["changes"][0]
        self.assertEqual(row["semantic_key"], "legacy-r1")
        self.assertEqual(row["object_id"], "legacy-r1")
        self.assertEqual(row["scope"]["kind"], "legacy")
        self.assertIsNone(row["scope"]["scope_id"])
        allowed = fix_contract.semantic_diff(
            before, after, allowed_changes=[{"object_id": "legacy-r1", "fields": ["x_mm"]}]
        )
        self.assertEqual(allowed["unexpected_changes"], [])

    def test_single_board_old_raw_whitelist_and_outline_object_id_still_work(self) -> None:
        base = _parsed(GOOD_BOARD)
        after = copy.deepcopy(base)
        silk = after["pcb"]["silkscreens"][1]
        raw_id = silk["id"]
        silk["x_mm"] += 1.0
        after["pcb"]["board_outlines"][0]["geometry"]["points_mm"][0][0] += 1.0
        d0 = fix_contract.semantic_diff(base, after)
        self.assertEqual(d0["scope_model"], {
            "multi_board": False,
            "legacy_unscoped": False,
            "raw_object_id_compatible": True,
        })
        self.assertTrue(any(c["category"] == "outlines" and c["object_id"] == "board_outlines"
                            for c in d0["unexpected_changes"]))
        allowed = fix_contract.semantic_diff(base, after, allowed_changes=[
            {"object_id": raw_id, "fields": ["x_mm"]},
            {"object_id": "board_outlines", "fields": ["geometry"]},
        ])
        self.assertEqual(allowed["unexpected_changes"], [])
        # 新式 semantic_key 也可直接作为 object_id 传入（兼容 MCP 旧白名单 schema）。
        semantic_key = next(c["semantic_key"] for c in d0["changes"] if c["category"] == "outlines")
        allowed2 = fix_contract.semantic_diff(base, after, allowed_changes=[
            {"semantic_key": f"pcb:{PCB1}:silkscreens:{raw_id}", "fields": ["x_mm"]},
            {"object_id": semantic_key, "fields": ["geometry"]},
        ])
        self.assertEqual(allowed2["unexpected_changes"], [])


class ScopedWhitelistTest(unittest.TestCase):
    def test_multiboard_bare_raw_id_or_designator_does_not_exempt(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        for pcb_uuid in (PCB1, PCB2):
            _pcb_item(after, "silkscreens", SILK_ID, pcb_uuid)["x_mm"] += 1.0
            comp = _comp(after, pcb_uuid)
            comp["x_mm"] += 1.0
            comp["value"] = "TAMPERED"
        for allowed_changes in (
            [{"object_id": SILK_ID, "fields": ["x_mm"]}],
            [{"object_id": R1_ID, "fields": ["*"]}],
            [{"object_id": "R1", "fields": ["*"]}],
            [{"semantic_key": "R1", "fields": ["*"]}],
        ):
            with self.subTest(allowed=allowed_changes):
                diff = fix_contract.semantic_diff(base, after, allowed_changes=allowed_changes)
                raw_silk = [c for c in diff["changes"]
                            if c["category"] == "silkscreens" and c["object_id"] == SILK_ID]
                self.assertEqual(len(raw_silk), 2)
                self.assertTrue(all(c in diff["unexpected_changes"] for c in raw_silk))
                raw_comp = [c for c in diff["changes"]
                            if c["category"] == "components" and c["object_id"] == R1_ID]
                self.assertTrue(raw_comp)
                self.assertTrue(all(c in diff["unexpected_changes"] for c in raw_comp))
        v = _verify(base, after, allowed_changes=[{"object_id": SILK_ID, "fields": ["x_mm"]}])
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any(c["category"] == "silkscreens" for c in v["unexpected_changes"]))

    def test_scoped_whitelist_only_exempts_exact_board_semantic_key(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        for pcb_uuid in (PCB1, PCB2):
            _pcb_item(after, "silkscreens", SILK_ID, pcb_uuid)["x_mm"] += 1.0
        key1 = f"pcb:{PCB1}:silkscreens:{SILK_ID}"
        key2 = f"pcb:{PCB2}:silkscreens:{SILK_ID}"
        variants = [
            [{"semantic_key": key1, "fields": ["x_mm"]}],
            [{"object_id": key1, "fields": ["x_mm"]}],
            [{"object_id": SILK_ID, "scope": {"pcb_uuid": PCB1}, "fields": ["x_mm"]}],
            [{"object_id": SILK_ID, "scope": _scope_pcb(PCB1, BOARD1), "fields": ["x_mm"]}],
            [{"object_id": SILK_ID, "scope": PCB1, "fields": ["x_mm"]}],
            [{"object_id": SILK_ID, "scope": {"board": BOARD1}, "fields": ["x_mm"]}],
            [{"object_id": SILK_ID, "scope": "pcb", "pcb_uuid": PCB1, "fields": ["x_mm"]}],
            [{"object_id": SILK_ID, "semantic_key": key1, "fields": ["x_mm"]}],
        ]
        for allowed_changes in variants:
            with self.subTest(allowed=allowed_changes):
                diff = fix_contract.semantic_diff(base, after, allowed_changes=allowed_changes)
                self.assertEqual({c["semantic_key"] for c in diff["unexpected_changes"]}, {key2})
                self.assertEqual({c["semantic_key"] for c in diff["changes"]}, {key1, key2})
                self.assertTrue(all(c["field"] == "x_mm" for c in diff["changes"]))
        # 单边变动 + 精确作用域白名单：该项被允许，不再 unexpected（非多板裸 id）。
        only_first = copy.deepcopy(base)
        _pcb_item(only_first, "silkscreens", SILK_ID, PCB1)["x_mm"] += 1.0
        v = _verify(base, only_first, before_report=run_rules(base), after_report=run_rules(base),
                    allowed_changes=[{"semantic_key": key1, "fields": ["x_mm"]}])
        self.assertEqual(v["unexpected_changes"], [])
        self.assertNotEqual(v["verdict"], "FAIL")
        self.assertTrue(any(c["semantic_key"] == key1 for c in v["semantic_changes"]))

    def test_scoped_delete_whitelist_and_invalid_scope_filter(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        removed = _pcb_item(after, "silkscreens", SILK_ID, PCB1)
        after["pcb"]["silkscreens"].remove(removed)
        key1 = f"pcb:{PCB1}:silkscreens:{SILK_ID}"
        allowed = fix_contract.semantic_diff(
            base, after, allowed_changes=[{"semantic_key": key1, "fields": ["delete"]}],
        )
        self.assertFalse(any(c.get("semantic_key") == key1 and c.get("field") == "delete"
                             for c in allowed["unexpected_changes"]))
        # 只有目标 scope 的 delete 被允许；裸 raw id 在多板不可豁免。
        other = fix_contract.semantic_diff(
            base, after, allowed_changes=[{"object_id": SILK_ID, "fields": ["delete"]}],
        )
        self.assertTrue(any(c.get("semantic_key") == key1 and c.get("field") == "delete"
                            for c in other["unexpected_changes"]))
        with self.assertRaises(ValueError):
            fix_contract.semantic_diff(base, after, allowed_changes=[
                {"object_id": SILK_ID, "scope": {}, "fields": ["x_mm"]},
            ])
        with self.assertRaises(ValueError):
            fix_contract.semantic_diff(base, after, allowed_changes=[
                {"object_id": SILK_ID, "scope": {"kind": "pcb"}, "fields": ["x_mm"]},
            ])
        with self.assertRaises(ValueError):
            fix_contract.semantic_diff(base, after, allowed_changes=[
                {"scope": {"pcb_uuid": PCB1}, "fields": ["x_mm"]},
            ])


class ScopedOutlineGeometryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.base = _parsed(MULTIBOARD)
        self.report = run_rules(self.base)

    def test_same_outline_id_modified_independently_on_each_board(self) -> None:
        for target_pcb in (PCB1, PCB2):
            with self.subTest(target_pcb=target_pcb):
                after = copy.deepcopy(self.base)
                outline = _pcb_item(after, "board_outlines", OUTLINE_ID, target_pcb)
                outline["geometry"]["points_mm"][0][0] += 1.0
                diff = fix_contract.semantic_diff(self.base, after)
                rows = [c for c in diff["changes"] if c["category"] == "outlines"]
                self.assertEqual(len(rows), 1)
                row = rows[0]
                key = f"pcb:{target_pcb}:outlines:{OUTLINE_ID}"
                self.assertEqual(row["semantic_key"], key)
                self.assertEqual(row["object_id"], OUTLINE_ID)
                self.assertEqual(row["scope"]["scope_id"], target_pcb)
                self.assertEqual(row["field"], "geometry")
                self.assertEqual(len(row["before"]), 1)
                self.assertEqual(len(row["after"]), 1)
                self.assertNotEqual(row["before"][0]["fragments"][0]["geometry"]["points_mm"][0][0],
                                    row["after"][0]["fragments"][0]["geometry"]["points_mm"][0][0])
                self.assertEqual(row["before"][0]["semantic_key"], key)
                self.assertEqual(row["after"][0]["semantic_key"], key)
                v = _verify(self.base, after, before_report=self.report, after_report=self.report)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertEqual({c["semantic_key"] for c in v["unexpected_changes"]}, {key})

    def test_both_boards_same_outline_id_changed_are_both_listed(self) -> None:
        after = copy.deepcopy(self.base)
        for pcb_uuid in (PCB1, PCB2):
            outline = _pcb_item(after, "board_outlines", OUTLINE_ID, pcb_uuid)
            outline["geometry"]["points_mm"][1][1] += 1.0
        diff = fix_contract.semantic_diff(self.base, after)
        rows = [c for c in diff["changes"] if c["category"] == "outlines"]
        expected = {
            f"pcb:{PCB1}:outlines:{OUTLINE_ID}",
            f"pcb:{PCB2}:outlines:{OUTLINE_ID}",
        }
        self.assertEqual({c["semantic_key"] for c in rows}, expected)
        self.assertEqual(len(rows), 2)
        self.assertEqual({c["scope"]["scope_id"] for c in rows}, {PCB1, PCB2})
        v = _verify(self.base, after, before_report=self.report, after_report=self.report)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual({c["semantic_key"] for c in v["unexpected_changes"] if c["category"] == "outlines"},
                         expected)

    def test_outline_whitelist_is_scoped_to_semantic_key(self) -> None:
        after = copy.deepcopy(self.base)
        for pcb_uuid in (PCB1, PCB2):
            _pcb_item(after, "board_outlines", OUTLINE_ID, pcb_uuid)["geometry"]["points_mm"][0][0] += 1.0
        key1 = f"pcb:{PCB1}:outlines:{OUTLINE_ID}"
        key2 = f"pcb:{PCB2}:outlines:{OUTLINE_ID}"
        diff = fix_contract.semantic_diff(
            self.base, after, allowed_changes=[{"semantic_key": key1, "fields": ["geometry"]}],
        )
        self.assertEqual({c["semantic_key"] for c in diff["unexpected_changes"]}, {key2})
        # 多板下裸 raw outline id 或旧汇总 id 均不误豁免。
        for bare in (OUTLINE_ID, "board_outlines"):
            d = fix_contract.semantic_diff(
                self.base, after, allowed_changes=[{"object_id": bare, "fields": ["geometry"]}],
            )
            self.assertEqual({c["semantic_key"] for c in d["unexpected_changes"]}, {key1, key2})

    def test_outline_deleted_on_one_board_is_listed_with_scope_and_fail(self) -> None:
        after = copy.deepcopy(self.base)
        removed = _pcb_item(after, "board_outlines", OUTLINE_ID, PCB2)
        after["pcb"]["board_outlines"].remove(removed)
        diff = fix_contract.semantic_diff(self.base, after)
        deleted = [o for o in diff["deleted_objects"] if o["category"] == "outlines"]
        self.assertEqual(len(deleted), 1)
        key = f"pcb:{PCB2}:outlines:{OUTLINE_ID}"
        self.assertEqual(deleted[0]["semantic_key"], key)
        self.assertEqual(deleted[0]["object_id"], OUTLINE_ID)
        self.assertEqual(deleted[0]["scope"]["scope_id"], PCB2)
        unexplained = [c for c in diff["unexpected_changes"] if c.get("field") == "delete"]
        self.assertEqual([(c["semantic_key"], c["category"]) for c in unexplained], [(key, "outlines")])
        v = _verify(self.base, after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any(c["semantic_key"] == key and c["field"] == "delete"
                            for c in v["unexpected_changes"]))


class ScopedNetFingerprintTest(unittest.TestCase):
    def setUp(self) -> None:
        self.base = _parsed(MULTIBOARD)

    def test_fingerprint_uses_scoped_pad_ids_without_collision(self) -> None:
        mapping, partition = fix_contract._net_fingerprints(self.base)
        self.assertEqual(len(mapping), 50)
        tokens = [token for token, _net in mapping]
        self.assertEqual(len(set(tokens)), 50)
        self.assertIn(f"pcb:{PCB1}:pads:{PAD_ID}", tokens)
        self.assertIn(f"pcb:{PCB2}:pads:{PAD_ID}", tokens)
        flat = [token for group in partition for token in group]
        self.assertEqual(len(flat), len(set(flat)))
        self.assertIn(f"pcb:{PCB1}:pads:{PAD_ID}", flat)
        self.assertIn(f"pcb:{PCB2}:pads:{PAD_ID}", flat)

    def test_pure_net_rename_on_one_board_keeps_connected_partitions(self) -> None:
        after = copy.deepcopy(self.base)
        renamed_pad_tokens: set[str] = set()
        for pad in after["pcb"]["pads"]:
            if pad["pcb_uuid"] == PCB1 and pad.get("net_name") == "GND":
                pad["net_name"] = "GND_RENAMED_ON_PCB1"
                renamed_pad_tokens.add(f"pcb:{PCB1}:pads:{pad['id']}")
        diff = fix_contract.semantic_diff(self.base, after)
        self.assertTrue(diff["net_topology_equal"])
        net_rows = [c for c in diff["changes"] if c["category"] == "net_topology"]
        self.assertEqual({c["semantic_key"] for c in net_rows}, renamed_pad_tokens)
        self.assertTrue(all(c["rename_only"] is True for c in net_rows))
        self.assertTrue(all(c["scope"]["scope_id"] == PCB1 for c in net_rows))
        self.assertFalse(any(c["category"] == "net_topology" for c in diff["unexpected_changes"]))
        # 未改的 PCB2 同名 GND 不受 PCB1 改名干扰，也没有被误列。
        self.assertTrue(all(f"pcb:{PCB2}:" not in c["semantic_key"] for c in net_rows))

    def test_pure_net_rename_on_both_boards_still_rename_only(self) -> None:
        after = copy.deepcopy(self.base)
        for pad in after["pcb"]["pads"]:
            if pad.get("net_name") == "GND":
                pad["net_name"] = "GND2"
        for track in after["pcb"]["tracks"]:
            if track.get("net_name") == "GND":
                track["net_name"] = "GND2"
        diff = fix_contract.semantic_diff(self.base, after)
        self.assertTrue(diff["net_topology_equal"])
        net_rows = [c for c in diff["changes"] if c["category"] == "net_topology"]
        self.assertTrue(net_rows)
        self.assertTrue(all(c["rename_only"] is True for c in net_rows))
        self.assertFalse(any(c["category"] == "net_topology" for c in diff["unexpected_changes"]))
        self.assertEqual({c["scope"]["scope_id"] for c in net_rows}, {PCB1, PCB2})

    def test_rewiring_one_board_only_lists_scoped_topology_changes_and_fails(self) -> None:
        after = copy.deepcopy(self.base)
        target = next(
            p for p in after["pcb"]["pads"]
            if p["id"] == PAD_ID and p["pcb_uuid"] == PCB1
        )
        target["net_name"] = "GND" if target.get("net_name") != "GND" else "VCC"
        diff = fix_contract.semantic_diff(self.base, after)
        self.assertFalse(diff["net_topology_equal"])
        net_rows = [c for c in diff["unexpected_changes"] if c["category"] == "net_topology"]
        self.assertEqual(len(net_rows), 1)
        self.assertEqual(net_rows[0]["semantic_key"], f"pcb:{PCB1}:pads:{PAD_ID}")
        self.assertEqual(net_rows[0]["scope"]["scope_id"], PCB1)
        self.assertFalse(net_rows[0]["rename_only"])
        v = _verify(self.base, after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertFalse(v["net_topology_equal"])
        self.assertTrue(any(c["category"] == "net_topology" and c["scope"]["scope_id"] == PCB1
                            for c in v["unexpected_changes"]))


class ScopedSchematicGuardTest(unittest.TestCase):
    def test_duplicate_in_page_object_same_page_uuid_fails_closed(self) -> None:
        base = _parsed(GOOD_BOARD)
        after = copy.deepcopy(base)
        page = after["schematics"]["pages"][0]
        page["wire_lines"].append(copy.deepcopy(page["wire_lines"][0]))
        raw_id = page["wire_lines"][0]["id"]
        with self.assertRaises(ValueError) as ctx:
            fix_contract._sch_electrical_fingerprint(after, side="after")
        self.assertIn(f"schematic:{page['uuid']}:wire_lines:{raw_id}", str(ctx.exception))
        v = _verify(base, after)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["verdict_reason"], "duplicate_semantic_key")
        self.assertIn(f"schematic:{page['uuid']}:wire_lines:{raw_id}", v["verification_error"])

    def test_guard_whitelist_scoped_and_raw_id_disabled_on_multiboard(self) -> None:
        base = _parsed(MULTIBOARD)
        after = copy.deepcopy(base)
        page1 = next(p for p in after["schematics"]["pages"]
                     if p.get("wire_lines") and p.get("board_uuid") == BOARD1)
        page2 = next(p for p in after["schematics"]["pages"]
                     if p.get("wire_lines") and p.get("board_uuid") == BOARD2)
        raw_id = page1["wire_lines"][0]["id"]
        self.assertEqual(raw_id, page2["wire_lines"][0]["id"])
        for page in (page1, page2):
            page["wire_lines"][0]["start_x_raw"] += 10
        key1 = f"schematic:{page1['uuid']}:wire_lines:{raw_id}"
        key2 = f"schematic:{page2['uuid']}:wire_lines:{raw_id}"
        report = run_rules(base)
        plain = fix_contract.verify_fix(
            report, copy.deepcopy(report), None, before_ir=base, after_ir=after,
        )
        self.assertEqual(plain["verdict"], "INCONCLUSIVE")
        self.assertEqual({c["semantic_key"] for c in plain["unverified_electrical_changes"]}, {key1, key2})
        raw_allowed = fix_contract.verify_fix(
            report, copy.deepcopy(report), None, before_ir=base, after_ir=after,
            allowed_changes=[{"object_id": raw_id, "fields": ["start_x_raw"]}],
        )
        self.assertEqual({c["semantic_key"] for c in raw_allowed["unverified_electrical_changes"]}, {key1, key2})
        scoped_allowed = fix_contract.verify_fix(
            report, copy.deepcopy(report), None, before_ir=base, after_ir=after,
            allowed_changes=[{"semantic_key": key1, "fields": ["start_x_raw"]}],
        )
        self.assertEqual({c["semantic_key"] for c in scoped_allowed["unverified_electrical_changes"]}, {key2})
        guarded = [c for c in scoped_allowed["sch_electrical_changes"] if c["semantic_key"] == key1]
        self.assertEqual(len(guarded), 1)
        self.assertEqual(guarded[0]["scope"]["scope_id"], page1["uuid"])
        self.assertEqual(guarded[0]["scope"]["kind"], "schematic")


class ScopedFixIntentExemptionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.base = _parsed(MULTIBOARD)

    def test_w001_exemption_only_for_resolved_board_silk(self) -> None:
        before = copy.deepcopy(self.base)
        src = _pcb_item(before, "silkscreens", SILK_ID, PCB1)
        finding = {
            "rule_id": "W001",
            "severity": "warning",
            "location": {
                "designator": src.get("component_designator"),
                "file": src["file"],
                "line": src["line"],
                "x_mm": src["x_mm"],
                "y_mm": src["y_mm"],
            },
            "extra": {"issue": "silk_on_pad", "silk_text": src["text"]},
        }
        before_report = _report_with([finding])
        after_report = _report_with([])

        def moved(targets: tuple[str, ...]) -> dict[str, Any]:
            ir = copy.deepcopy(before)
            for pcb_uuid in targets:
                silk = _pcb_item(ir, "silkscreens", SILK_ID, pcb_uuid)
                for field in ("x_mm", "min_x_mm", "max_x_mm"):
                    silk[field] += 1.0
            return ir

        only_target = _verify(before, moved((PCB1,)), before_report=before_report, after_report=after_report)
        self.assertEqual(only_target["verdict"], "PASS")
        self.assertEqual(only_target["unexpected_changes"], [])
        self.assertEqual(len(only_target["resolved"]), 1)
        both = _verify(before, moved((PCB1, PCB2)), before_report=before_report, after_report=after_report)
        self.assertEqual(both["verdict"], "FAIL")
        self.assertEqual(both["verdict_reason"], "unexpected_changes")
        self.assertEqual(
            {(c["semantic_key"], c["field"]) for c in both["unexpected_changes"]},
            {
                (f"pcb:{PCB2}:silkscreens:{SILK_ID}", "x_mm"),
                (f"pcb:{PCB2}:silkscreens:{SILK_ID}", "min_x_mm"),
                (f"pcb:{PCB2}:silkscreens:{SILK_ID}", "max_x_mm"),
            },
        )
        self.assertFalse(any(c["semantic_key"] == f"pcb:{PCB1}:silkscreens:{SILK_ID}"
                             for c in both["unexpected_changes"]))

    def test_e004_exemption_only_for_resolved_board_track(self) -> None:
        before = copy.deepcopy(self.base)
        src = _pcb_item(before, "tracks", TRACK_ID, PCB1)
        finding = {
            "rule_id": "E004",
            "severity": "error",
            "location": {"file": src["file"], "line": src["line"], "net_name": src.get("net_name")},
            "extra": {"track_id": TRACK_ID, "required_min_width_mm": 0.9},
        }
        before_report = _report_with([finding])
        after_report = _report_with([])

        def widened(targets: tuple[str, ...]) -> dict[str, Any]:
            ir = copy.deepcopy(before)
            for pcb_uuid in targets:
                _pcb_item(ir, "tracks", TRACK_ID, pcb_uuid)["width_mm"] = 0.9
            return ir

        only_target = _verify(before, widened((PCB1,)), before_report=before_report, after_report=after_report)
        self.assertEqual(only_target["verdict"], "PASS")
        self.assertEqual(only_target["unexpected_changes"], [])
        both = _verify(before, widened((PCB1, PCB2)), before_report=before_report, after_report=after_report)
        self.assertEqual(both["verdict"], "FAIL")
        self.assertEqual({c["semantic_key"] for c in both["unexpected_changes"]},
                         {f"pcb:{PCB2}:tracks:{TRACK_ID}"})
        self.assertEqual({c["field"] for c in both["unexpected_changes"]}, {"width_mm"})

    def test_e002_exemption_only_for_resolved_schematic_page_component(self) -> None:
        before = copy.deepcopy(self.base)
        src = _sch_comp(before, SCH_PAGE1)
        finding = {
            "rule_id": "E002",
            "severity": "error",
            "location": {
                "designator": src["designator"],
                "file": src["file"],
                "line": src["line"],
                "x_mm": src["x_mm"],
                "y_mm": src["y_mm"],
            },
            "extra": {"scope": "schematic", "component_id": SCH_COMP_ID, "count": 2},
        }
        before_report = _report_with([finding])
        after_report = _report_with([])

        def renamed(targets: tuple[str, ...]) -> dict[str, Any]:
            ir = copy.deepcopy(before)
            for page_uuid in targets:
                comp = _sch_comp(ir, page_uuid)
                comp["designator"] = "R99"
                comp["attrs"]["Designator"] = "R99"
            return ir

        only_target = _verify(before, renamed((SCH_PAGE1,)), before_report=before_report,
                              after_report=after_report)
        self.assertEqual(only_target["verdict"], "PASS")
        self.assertEqual(only_target["unexpected_changes"], [])
        self.assertEqual(only_target["unverified_electrical_changes"], [])
        both = _verify(before, renamed((SCH_PAGE1, SCH_PAGE2)), before_report=before_report,
                       after_report=after_report)
        self.assertEqual(both["verdict"], "FAIL")
        self.assertEqual(both["verdict_reason"], "unexpected_changes")
        non_target = f"schematic:{SCH_PAGE2}:components:{SCH_COMP_ID}"
        self.assertTrue(both["unexpected_changes"])
        self.assertTrue(all(c["semantic_key"] == non_target for c in both["unexpected_changes"]))
        self.assertTrue(all(c["semantic_key"] == non_target for c in both["unverified_electrical_changes"]))
        self.assertFalse(any(c["semantic_key"] == f"schematic:{SCH_PAGE1}:components:{SCH_COMP_ID}"
                             for c in both["unverified_electrical_changes"]))


if __name__ == "__main__":
    unittest.main()
