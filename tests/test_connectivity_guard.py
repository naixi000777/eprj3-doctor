"""原理图连通性保守保护测试（评审 P1.6）：未建模电气变化 → INCONCLUSIVE，噪声/豁免不误判。"""

from __future__ import annotations

import re
import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor.apply_fix import apply_actions
from eprj3_doctor.fix_contract import suggest_fixes, verify_fix
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules

REPO = Path(__file__).resolve().parents[1]
GOOD = REPO / "tests" / "fixtures" / "good-board" / "project"
NATIVE = REPO / "tests" / "fixtures" / "client-native-minimal" / "project"
P1 = "sch/Schematic1/P1.esch2"


def _append_atoms(proj: Path, rel: str, atoms: str) -> None:
    p = proj / rel
    text = p.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    p.write_text(text + atoms, encoding="utf-8")


WIRE_ATOMS = (
    '{"type":"WIRE","ticket":9999,"id":"w_extra"}||{"netName":"GND"}|\n'
    '{"type":"LINE","ticket":9999,"id":"l_extra"}||{"lineGroup":"w_extra","startX":100,"startY":100,"endX":200,"endY":100}|\n'
)
NETLABEL_GND = '{"type":"NETLABEL","ticket":9999,"id":"nl_x"}||{"net":"GND","x":100,"y":100}|\n'
NETLABEL_VCC = '{"type":"NETLABEL","ticket":9999,"id":"nl_x"}||{"net":"VCC","x":100,"y":100}|\n'
PORT_ATOM = '{"type":"PORT","ticket":9999,"id":"p_x"}||{"net":"GND","x":100,"y":100}|\n'
GRAPHIC_LINE = '{"type":"LINE","ticket":9999,"id":"g_extra"}||{"lineGroup":"","startX":10,"startY":10,"endX":20,"endY":20}|\n'


class ConnectivityGuardTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _copy(self, name: str, src: Path = GOOD) -> Path:
        d = self.tmp / name
        shutil.copytree(src, d)
        return d

    def _verify(self, before: Path, after: Path, **kw):
        bi, ai = parse_eprj3_project(before).to_dict(), parse_eprj3_project(after).to_dict()
        return verify_fix(run_rules(bi), run_rules(ai), before_ir=bi, after_ir=ai, **kw)

    def test_01_added_sch_wire_inconclusive(self) -> None:
        b = self._copy("b1")
        a = self._copy("a1")
        _append_atoms(a, P1, WIRE_ATOMS)
        v = self._verify(b, a)
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertTrue(v["unverified_electrical_changes"])
        self.assertEqual(v["verification_scope"]["sch_connectivity"], "guarded_not_reconstructed")

    def test_02_netlabel_net_change_inconclusive(self) -> None:
        b = self._copy("b2")
        a = self._copy("a2")
        _append_atoms(b, P1, NETLABEL_GND)
        _append_atoms(a, P1, NETLABEL_VCC)
        v = self._verify(b, a)
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertTrue(any(c["category"] == "netlabel" for c in v["unverified_electrical_changes"]))

    def test_03_port_deleted_inconclusive(self) -> None:
        b = self._copy("b3")
        a = self._copy("a3")
        _append_atoms(b, P1, PORT_ATOM)
        v = self._verify(b, a)
        self.assertEqual(v["verdict"], "INCONCLUSIVE")
        self.assertTrue(any(c["category"] == "port" and c["change"] == "deleted" for c in v["unverified_electrical_changes"]))

    def test_04_graphic_line_change_informational_only(self) -> None:
        b = self._copy("b4")
        a = self._copy("a4")
        _append_atoms(a, P1, GRAPHIC_LINE)
        v = self._verify(b, a)
        self.assertEqual(v["verdict"], "PASS")
        self.assertFalse(v["unverified_electrical_changes"])
        self.assertTrue(v["informational_text_changes"])

    def test_05_ticket_bump_and_order_noise_not_misjudged(self) -> None:
        b = self._copy("b5")
        a = self._copy("a5")
        p = a / P1
        text = p.read_text(encoding="utf-8")
        text = re.sub(r'"ticket":(\d+)', lambda m: f'"ticket":{int(m.group(1)) + 1000}', text)
        lines = text.splitlines(keepends=True)
        # 段内记录顺序噪声：交换前两条 ATTR 行（DOCHEAD 分段结构保持）
        idx = [i for i, ln in enumerate(lines) if '"type":"ATTR"' in ln][:2]
        if len(idx) == 2:
            lines[idx[0]], lines[idx[1]] = lines[idx[1]], lines[idx[0]]
        p.write_text("".join(lines), encoding="utf-8")
        v = self._verify(b, a)
        self.assertEqual(v["verdict"], "PASS")
        self.assertFalse(v["unverified_electrical_changes"])

    def test_06_designator_assign_exempt_not_inconclusive(self) -> None:
        b = self._copy("b6", NATIVE)
        a = self.tmp / "a6"
        bi = parse_eprj3_project(b).to_dict()
        actions = [x for x in suggest_fixes(run_rules(bi), bi) if x["action"] == "assign_designator"]
        apply_actions(b, actions, out_dir=a, backend="text")
        v = self._verify(b, a)
        self.assertNotEqual(v["verdict"], "INCONCLUSIVE")
        self.assertFalse(v["unverified_electrical_changes"])

    def test_07_whitelist_allows_wire_deletion(self) -> None:
        b = self._copy("b7")
        a = self._copy("a7")
        _append_atoms(b, P1, WIRE_ATOMS)
        v = self._verify(b, a, allowed_changes=[{"object_id": "w_extra", "fields": ["*"]}, {"object_id": "l_extra", "fields": ["*"]}])
        self.assertFalse(v["unverified_electrical_changes"])
        self.assertEqual(v["verdict"], "PASS")

    def test_08_good_board_self_pass_with_scope(self) -> None:
        v = self._verify(GOOD, GOOD)
        self.assertEqual(v["verdict"], "PASS")
        self.assertEqual(v["verification_scope"]["pcb_semantics"], "covered")
        self.assertEqual(v["completeness"], "full")
        self.assertEqual(v["verification_completeness"], "pcb_full_sch_guarded")


if __name__ == "__main__":
    unittest.main()
