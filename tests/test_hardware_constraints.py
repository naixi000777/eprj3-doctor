"""RC3 M4 硬件专业约束断言测试：pad_distance_max / track_width_min / via_count_change / net_track_length_max。

每断言覆盖正/负/未知；含真实已布线工程（prompt-badge-4layer）集成。
"""
from __future__ import annotations

import unittest
from pathlib import Path

from eprj3_doctor.design_tests import (
    _assert_net_track_length_max,
    _assert_pad_distance_max,
    _assert_track_width_min,
    _assert_via_count_change,
    run_design_tests,
    validate_spec,
)
from eprj3_doctor.project_parser import parse_eprj3_project

PROMPT_BADGE = Path(r"D:\dshwork\tmp-realscan\prompt-badge-4layer\board\rev3-4layer")


def _comp(cid, desig):
    return {"id": cid, "designator": desig, "board_uuid": "b1", "pcb": "PCB1",
            "x_mm": 0, "y_mm": 0, "angle": 0, "layer_id": 1}


def _pad(pid, cid, desig, num, x, y, w=1.0):
    return {"id": pid, "component_id": cid, "component_designator": desig, "num": num,
            "center_x_mm": x, "center_y_mm": y, "width_mm": w, "height_mm": w, "net_name": "N"}


def _ctx(*, after_pads=None, after_comps=None, after_tracks=None, before_tracks=None):
    return {
        "after_pads": after_pads or [], "after_components": after_comps or [],
        "after_ir": {"pcb": {"tracks": after_tracks or []}},
        "before_snapshot": {"tracks": before_tracks} if before_tracks is not None else None,
        "boards": [{"uuid": "b1", "title": "PCB1"}],
    }


class PadDistanceTest(unittest.TestCase):
    def setUp(self):
        self.comps = [_comp("c1", "U1"), _comp("c2", "C5")]
        self.pads = [_pad("c1:12", "c1", "U1", "12", 0, 0), _pad("c2:1", "c2", "C5", "1", 2, 0)]

    def _t(self, max_mm):
        return {"id": "T", "assert": "pad_distance_max",
                "from": {"designator": "U1", "pad": "12"}, "to": {"designator": "C5", "pad": "1"}, "max_mm": max_mm}

    def test_pass(self):
        r = _assert_pad_distance_max(self._t(3.0), _ctx(after_pads=self.pads, after_comps=self.comps))
        self.assertEqual(r["status"], "PASS")
        self.assertAlmostEqual(r["actual"]["center_distance_mm"], 2.0)
        self.assertEqual(r["evidence"][0]["semantics"], "center_to_center")

    def test_fail(self):
        r = _assert_pad_distance_max(self._t(1.0), _ctx(after_pads=self.pads, after_comps=self.comps))
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["reason"], "pad_distance_exceeded")

    def test_pad_missing_inconclusive(self):
        r = _assert_pad_distance_max(self._t(3.0), _ctx(after_pads=self.pads[:1], after_comps=self.comps))
        self.assertEqual(r["status"], "INCONCLUSIVE")

    def test_validation(self):
        ok, _ = validate_spec({"schema_version": "1.0", "tests": [self._t(3.0)]})
        self.assertTrue(ok)
        bad = {"id": "T", "assert": "pad_distance_max", "from": {"designator": "U1"}, "max_mm": -1}
        ok2, errs = validate_spec({"schema_version": "1.0", "tests": [bad]})
        self.assertFalse(ok2)


class TrackWidthTest(unittest.TestCase):
    def _tracks(self):
        return [{"id": "t1", "type": "LINE", "net_name": "VCC", "width_mm": 0.2},
                {"id": "t2", "type": "LINE", "net_name": "VCC", "width_mm": 0.5}]

    def test_fail(self):
        r = _assert_track_width_min({"id": "T", "assert": "track_width_min", "net": "VCC", "min_mm": 0.3},
                                    _ctx(after_tracks=self._tracks()))
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(len(r["actual"]["violations"]), 1)

    def test_pass(self):
        r = _assert_track_width_min({"id": "T", "assert": "track_width_min", "net": "VCC", "min_mm": 0.1},
                                    _ctx(after_tracks=self._tracks()))
        self.assertEqual(r["status"], "PASS")

    def test_no_tracks_inconclusive(self):
        r = _assert_track_width_min({"id": "T", "assert": "track_width_min", "net": "GND", "min_mm": 0.3},
                                    _ctx(after_tracks=self._tracks()))
        self.assertEqual(r["status"], "INCONCLUSIVE")


class ViaCountTest(unittest.TestCase):
    def test_fail_increase(self):
        r = _assert_via_count_change({"id": "T", "assert": "via_count_change", "max_increase": 0},
                                     _ctx(after_tracks=[{"type": "VIA"}] * 3, before_tracks=[{"type": "VIA"}] * 2))
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["actual"]["delta"], 1)

    def test_pass(self):
        r = _assert_via_count_change({"id": "T", "assert": "via_count_change", "max_increase": 2},
                                     _ctx(after_tracks=[{"type": "VIA"}] * 3, before_tracks=[{"type": "VIA"}] * 2))
        self.assertEqual(r["status"], "PASS")

    def test_no_baseline_inconclusive(self):
        r = _assert_via_count_change({"id": "T", "assert": "via_count_change", "max_increase": 0},
                                     _ctx(after_tracks=[{"type": "VIA"}]))
        self.assertEqual(r["status"], "INCONCLUSIVE")


class NetTrackLengthTest(unittest.TestCase):
    def _tracks(self):
        return [{"id": "t1", "type": "LINE", "net_name": "VCC", "start_x_mm": 0, "start_y_mm": 0, "end_x_mm": 3, "end_y_mm": 0},
                {"id": "t2", "type": "LINE", "net_name": "VCC", "start_x_mm": 3, "start_y_mm": 0, "end_x_mm": 3, "end_y_mm": 4}]

    def test_pass(self):
        r = _assert_net_track_length_max({"id": "T", "assert": "net_track_length_max", "net": "VCC", "max_mm": 10},
                                         _ctx(after_tracks=self._tracks()))
        self.assertEqual(r["status"], "PASS")
        self.assertAlmostEqual(r["actual"]["total_length_mm"], 7.0)

    def test_fail(self):
        r = _assert_net_track_length_max({"id": "T", "assert": "net_track_length_max", "net": "VCC", "max_mm": 5},
                                         _ctx(after_tracks=self._tracks()))
        self.assertEqual(r["status"], "FAIL")

    def test_no_tracks_inconclusive(self):
        r = _assert_net_track_length_max({"id": "T", "assert": "net_track_length_max", "net": "GND", "max_mm": 5},
                                         _ctx(after_tracks=self._tracks()))
        self.assertEqual(r["status"], "INCONCLUSIVE")


@unittest.skipUnless(PROMPT_BADGE.is_dir(), "prompt-badge 真实工程不可用")
class RealBoardHardwareTest(unittest.TestCase):
    def setUp(self):
        self.ir = parse_eprj3_project(PROMPT_BADGE).to_dict()
        # 找一个有 LINE 走线的网络
        nets = {}
        for t in self.ir["pcb"]["tracks"]:
            if t.get("type") == "LINE" and t.get("net_name"):
                nets.setdefault(t["net_name"], []).append(t)
        self.net = max(nets, key=lambda n: len(nets[n]))
        self.net_tracks = nets[self.net]

    def test_track_width_real_pass_and_fail(self):
        spec_ok = {"schema_version": "1.0", "tests": [
            {"id": "T1", "assert": "track_width_min", "net": self.net, "min_mm": 0.0}]}
        r = run_design_tests(spec_ok, self.ir)
        self.assertEqual(r["results"][0]["status"], "PASS")
        spec_bad = {"schema_version": "1.0", "tests": [
            {"id": "T1", "assert": "track_width_min", "net": self.net, "min_mm": 100.0}]}
        r2 = run_design_tests(spec_bad, self.ir)
        self.assertEqual(r2["results"][0]["status"], "FAIL")

    def test_via_count_regression_identical(self):
        spec = {"schema_version": "1.0", "tests": [
            {"id": "T1", "assert": "via_count_change", "max_increase": 0}]}
        r = run_design_tests(spec, self.ir, before_ir=self.ir)
        self.assertEqual(r["results"][0]["status"], "PASS")
        self.assertEqual(r["results"][0]["actual"]["delta"], 0)

    def test_net_length_real(self):
        spec = {"schema_version": "1.0", "tests": [
            {"id": "T1", "assert": "net_track_length_max", "net": self.net, "max_mm": 1e9}]}
        r = run_design_tests(spec, self.ir)
        self.assertEqual(r["results"][0]["status"], "PASS")
        self.assertGreater(r["results"][0]["actual"]["total_length_mm"], 0)


if __name__ == "__main__":
    unittest.main()