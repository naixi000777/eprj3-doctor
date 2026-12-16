"""P1 孔环告警最小回归：旗舰板 380 条 W004 的真实原因（配置不匹配，非解析错误）。

代表过孔 holeDiameter=12mil(0.3048mm) / viaDiameter=20.5mil(0.5207mm) → 环宽 0.108mm。
默认阈值 0.15mm → 告警；用户按工艺配置 0.10mm → 不告警。工具不自动放宽阈值。
"""
from __future__ import annotations

import unittest
from pathlib import Path

from eprj3_doctor.rules import _check_annular_ring
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

FLAGSHIP = Path(r"D:\dshwork\rc3-demo-flagship\before")


def _via_ir(vd_mm, hd_mm):
    return {"pcb": {"pads": [], "tracks": [
        {"type": "VIA", "id": "v1", "via_diameter_mm": vd_mm, "hole_diameter_mm": hd_mm,
         "center_x_mm": 0, "center_y_mm": 0, "net_name": "3V3"}]}}


class AnnularRegressionTest(unittest.TestCase):
    def test_representative_via_flagged_at_default(self):
        # 0.5207/0.3048 → ring 0.108 < 0.15
        f = _check_annular_ring(_via_ir(0.5207, 0.3048), {"enabled": True, "min_annular_ring_mm": 0.15})
        self.assertEqual(len(f), 1)
        self.assertAlmostEqual(f[0].extra["ring_mm"], 0.108, places=3)

    def test_representative_via_pass_at_process_threshold(self):
        # 用户按实际工艺配置 0.10mm → 不告警（非工具自动放宽）
        f = _check_annular_ring(_via_ir(0.5207, 0.3048), {"enabled": True, "min_annular_ring_mm": 0.10})
        self.assertEqual(len(f), 0)

    def test_unit_conversion_mil_to_mm(self):
        # 12mil=0.3048mm, 20.5mil=0.5207mm
        self.assertAlmostEqual(12 * 0.0254, 0.3048, places=4)
        self.assertAlmostEqual(20.5 * 0.0254, 0.5207, places=4)
        self.assertAlmostEqual((20.5 - 12) / 2 * 0.0254, 0.10795, places=4)

    def test_genuine_violation_still_flagged(self):
        # 真实小环宽 0.05mm 在 0.10 阈值下仍告警（不掩盖真实违规）
        f = _check_annular_ring(_via_ir(0.4, 0.3), {"enabled": True, "min_annular_ring_mm": 0.10})
        self.assertEqual(len(f), 1)  # ring 0.05 < 0.10

    @unittest.skipUnless(FLAGSHIP.is_dir(), "旗舰工程不可用")
    def test_flagship_380_via_warnings_all_same_spec(self):
        ir = parse_eprj3_project(FLAGSHIP).to_dict()
        rep = run_rules(ir, load_rules_config())
        w004 = [f for f in rep["findings"] if f["rule_id"] == "W004"]
        self.assertEqual(len(w004), 380)
        self.assertTrue(all(f["extra"]["kind"] == "via" for f in w004))
        rings = {round(f["extra"]["ring_mm"], 3) for f in w004}
        self.assertEqual(rings, {0.108})  # 全部同一规格环宽
        specs = {(round(f["extra"]["via_diameter_mm"], 4), round(f["extra"]["hole_diameter_mm"], 4)) for f in w004}
        self.assertEqual(specs, {(0.5207, 0.3048)})


if __name__ == "__main__":
    unittest.main()