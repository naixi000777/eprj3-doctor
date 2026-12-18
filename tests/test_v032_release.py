"""v0.3.2 release guards: bundled declarative sample and E006 calibration contract."""
from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


class BundledDeclarativeSampleTests(unittest.TestCase):
    def test_every_packaged_sample_file_is_byte_identical_to_repo_example(self) -> None:
        root = REPO / "examples" / "declarative-acceptance"
        bundled = SRC / "eprj3_doctor" / "examples" / "declarative-acceptance"
        names = [
            "NOTICE.md", "acceptance/baseline.json", "acceptance/design-tests.json",
            "project/good-board.eprj3", "project/pcb/PCB1.epcb2",
            "project/sch/Schematic1/P1.esch2", "project/sch/Schematic1/schematic1.ecfg",
            "project/sch/Schematic1/Schematic1.evar",
        ]
        for rel in names:
            with self.subTest(rel=rel):
                a, b = root / rel, bundled / rel
                self.assertTrue(a.is_file(), a)
                self.assertTrue(b.is_file(), b)
                self.assertEqual(hashlib.sha256(a.read_bytes()).hexdigest(), hashlib.sha256(b.read_bytes()).hexdigest())
        self.assertEqual((root / "README.md").read_bytes(), (bundled / "README.md").read_bytes())

    def test_package_module_is_not_only_repo_script_and_cli_exposes_demo(self) -> None:
        from eprj3_doctor import __version__
        from eprj3_doctor.cli import build_parser
        from eprj3_doctor import demo_declarative

        self.assertEqual(__version__, "0.3.2")
        self.assertTrue(demo_declarative.SAMPLE_DIR.is_dir())
        self.assertIn("src", demo_declarative.SAMPLE_DIR.parts)
        args = build_parser().parse_args(["demo", "--evidence-dir", "out"])
        self.assertEqual(args.command, "demo")
        self.assertEqual(args.evidence_dir, "out")
        pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('"examples/declarative-acceptance/acceptance/*.json"', pyproject)
        self.assertIn('"examples/declarative-acceptance/project/pcb/*.epcb2"', pyproject)
        self.assertIn('"examples/declarative-acceptance/project/sch/Schematic1/*"', pyproject)

    def test_frozen_cli_backend_reinvokes_packaged_exe_without_python_flags(self) -> None:
        from unittest.mock import patch
        from eprj3_doctor import demo_declarative

        # PyInstaller sets sys.frozen and sys.executable is eprj3-doctor.exe.
        # "exe -X utf8 -c ..." is invalid argparse; the backend must be [exe].
        with patch.object(demo_declarative, "REPO", None), patch.object(sys, "frozen", True, create=True), patch.object(
            sys, "executable", r"C:\frozen\eprj3-doctor.exe"
        ):
            backend, argv, source_path, label = demo_declarative._make_backend(None)
        self.assertEqual(backend, "frozen-cli")
        self.assertEqual(argv, [r"C:\frozen\eprj3-doctor.exe"])
        self.assertIsNone(source_path)
        self.assertEqual(label, "eprj3-doctor.exe")


class E006CalibrationContractTests(unittest.TestCase):
    def test_calibration_constants_are_explicit_and_exported_in_rules(self) -> None:
        from eprj3_doctor import rules

        self.assertEqual(rules.E006_COMPARISON_TOLERANCE_MM, 0.0005)
        self.assertEqual(rules.E006_MIN_LOADABLE_LINE_LENGTH_MM, 0.002)
        self.assertLess(rules.E006_MIN_LOADABLE_LINE_LENGTH_MM, 0.01)
        self.assertLess(rules.E006_COMPARISON_TOLERANCE_MM, 0.001)

    def test_docs_publish_calibrated_no_candidate_result_without_claiming_accuracy(self) -> None:
        root = (REPO / "README.md").read_text(encoding="utf-8")
        self.assertIn("0.0005 mm", root)
        self.assertIn("0.001016–0.001626 mm", root)
        self.assertIn("0/0，分母为零，不可估计", root)
        self.assertNotIn("47/47 = 100.0%", root)
        limits = (REPO / "docs" / "KNOWN_LIMITATIONS.md").read_text(encoding="utf-8")
        self.assertIn("v0.3.2 已校准两类边界", limits)
        self.assertIn("不证明 E006 等同官方", limits)


if __name__ == "__main__":
    unittest.main()
