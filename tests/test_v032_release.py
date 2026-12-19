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

        self.assertEqual(__version__, "0.4.2")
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
        root = (REPO / "docs" / "README_DETAILS.md").read_text(encoding="utf-8")
        self.assertIn("0.0005 mm", root)
        self.assertIn("0.001016–0.001626 mm", root)
        self.assertIn("0/0，分母为零，不可估计", root)
        self.assertNotIn("47/47 = 100.0%", root)
        limits = (REPO / "docs" / "KNOWN_LIMITATIONS.md").read_text(encoding="utf-8")
        self.assertIn("v0.3.2 已校准两类边界", limits)
        self.assertIn("不证明 E006 等同官方", limits)

    def test_published_v032_docs_lock_identity_assets_and_verification(self) -> None:
        notes = (REPO / "docs" / "release" / "V0.3.2_RELEASE_NOTES.md").read_text(encoding="utf-8")
        self.assertTrue(notes.startswith("# EPRJ3 Doctor Studio 0.3.2 - "))
        for required in (
            "0952fa1f71133428a9117dae6c088b9236b79d49",
            "9c3ce84512d279660afe434135fbc3a1fabb1559",
            "487905954", "50301843018", "completed/success，8/8 jobs 成功",
            "372,082", "1e847e05465248993f78b8f8641bda936244a4413953bf3e84c4838513cbcec5",
            "637,653", "e192502586ed9550e4cf0ebeca21fb77005ebe187c1998d44894ebae297590ad",
            "20,439,096", "5a4ca6cbdebfa7154bdcb985758f236a5bb0aa8eaa9cf928fae7d46e8c67aa6b",
            "36,635,295", "3c4b34f156d491b5bacebea162566340c4889a3e146b67bbc1e48f45ebb6a811",
            "392", "d13352d09eedbda32d148c64295534b3615469902bc2826806969bedfe67725c",
            "installed-cli", "frozen-cli", "working_tree_dirty=false",
            "0.0005 mm", "0.002 mm", "0/0，分母为 0，不可估计",
        ):
            with self.subTest(required=required):
                self.assertIn(required, notes)
        self.assertNotIn("__SOURCE_COMMIT__", notes)
        self.assertNotIn("__VERIFICATION_PLACEHOLDER__", notes)
        status = (REPO / "docs" / "RELEASE_STATUS.md").read_text(encoding="utf-8")
        acceptance = (REPO / "docs/history/ACCEPTANCE_v0.4.1_release_ledger.md").read_text(encoding="utf-8")
        for text in (status, acceptance):
            self.assertNotIn("__RELEASE_ID__", text)
            self.assertIn("487905954", text)
            self.assertIn("0952fa1f71133428a9117dae6c088b9236b79d49", text)
            self.assertIn("V0.3.2_RELEASE_NOTES.md", text)


if __name__ == "__main__":
    unittest.main()
