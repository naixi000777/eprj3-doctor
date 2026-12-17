"""设计测试配置一致性回归（显式 --config 与工程级 .eprj3doctor.json）。

复现原缺陷：baseline 按工程级/显式配置生成，而 regression 的 before 快照回退到
profile-only 默认配置，导致同一工程、同一配置也报 ERROR/INCONCLUSIVE。
"""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from eprj3_doctor import cli
from eprj3_doctor.baseline import create_baseline
from eprj3_doctor.design_tests import generate_candidate_tests, run_design_tests
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.studio import StudioState

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "typec-breath-led"


def _write_config(path: Path, pad_margin_mm: float) -> Path:
    path.write_text(json.dumps(
        {"rules": {"silkscreen_clearance": {"pad_margin_mm": pad_margin_mm}}}
    ), encoding="utf-8")
    return path


def _spec_for(ir: dict, baseline: dict) -> dict:
    return generate_candidate_tests(
        ir, designators=["J1"], locks=["position"],
        baseline_sha=baseline["semantic_sha256"],
        baseline_full_sha=baseline["full_semantic_sha256"],
    )


class ConfigConsistencyTest(unittest.TestCase):
    def test_explicit_config_regression_identical_project_pass(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = _write_config(Path(td) / "custom-rules.json", 0.42)
            bl = create_baseline(FIXTURE, config_path=cfg)
            ir = parse_eprj3_project(FIXTURE).to_dict()
            r = run_design_tests(
                _spec_for(ir, bl), ir, baseline=bl, before_ir=ir, config_path=str(cfg)
            )
            self.assertEqual(r["overall_status"], "PASS", r.get("baseline_trust_errors"))
            self.assertEqual(r["counts"]["pass"], 2)
            self.assertEqual(r["counts"]["error"], 0)

    def test_cli_explicit_config_regression_exit_zero(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            cfg = _write_config(td / "custom-rules.json", 0.42)
            bl, spec = td / "baseline.json", td / "spec.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(cli.main([
                    "baseline", "create", str(FIXTURE), "--config", str(cfg), "-o", str(bl)
                ]), 0)
                self.assertEqual(cli.main([
                    "spec", "init", str(FIXTURE), "--designator", "J1", "--lock", "position",
                    "--baseline", str(bl), "-o", str(spec),
                ]), 0)
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = cli.main([
                    "regression", str(FIXTURE), str(FIXTURE), "--spec", str(spec),
                    "--baseline", str(bl), "--config", str(cfg), "--format", "json",
                ])
            self.assertEqual(code, 0, out.getvalue()[-800:])
            self.assertEqual(json.loads(out.getvalue())["overall_status"], "PASS")

    def test_project_local_config_test_same_project_pass(self):
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "project"
            shutil.copytree(FIXTURE, proj)
            _write_config(proj / ".eprj3doctor.json", 0.43)
            bl = create_baseline(proj)
            ir = parse_eprj3_project(proj).to_dict()
            r = run_design_tests(_spec_for(ir, bl), ir, baseline=bl)
            self.assertEqual(r["overall_status"], "PASS")
            t_new = next(t for t in r["results"] if t["assertion"] == "no_new_findings")
            self.assertEqual(t_new["status"], "PASS")
            self.assertFalse(t_new["actual"]["config_changed"])

    def test_different_local_configs_still_detected_in_regression(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            before, after = td / "before", td / "after"
            shutil.copytree(FIXTURE, before)
            shutil.copytree(FIXTURE, after)
            _write_config(before / ".eprj3doctor.json", 0.42)
            _write_config(after / ".eprj3doctor.json", 0.43)
            b_ir = parse_eprj3_project(before).to_dict()
            a_ir = parse_eprj3_project(after).to_dict()
            spec = generate_candidate_tests(b_ir, designators=["J1"], locks=["position"])
            r = run_design_tests(spec, a_ir, before_ir=b_ir)
            self.assertEqual(r["overall_status"], "INCONCLUSIVE")
            t_new = next(t for t in r["results"] if t["assertion"] == "no_new_findings")
            self.assertEqual((t_new["status"], t_new["reason"]), ("INCONCLUSIVE", "config_changed"))

    def test_studio_compare_with_project_local_config_pass(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            proj = td / "project"
            shutil.copytree(FIXTURE, proj)
            _write_config(proj / ".eprj3doctor.json", 0.42)
            bl = create_baseline(proj)
            ir = parse_eprj3_project(proj).to_dict()
            spec = _spec_for(ir, bl)
            paths = {}
            for name, obj in (("baseline.json", bl), ("spec.json", spec)):
                paths[name] = td / name
                paths[name].write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
            st = StudioState(proj, compare=proj, spec_path=paths["spec.json"],
                             baseline_path=paths["baseline.json"])
            r = st.run_tests(None)
            self.assertEqual(r["overall_status"], "PASS", r.get("baseline_trust_errors"))
            self.assertTrue(st.state_payload()["diff"]["verified_fix"]["verification_context_equal"])


if __name__ == "__main__":
    unittest.main()
