"""Offline integrity/consistency tests for the archived official CLI real-run evidence.

These tests never launch the desktop client or access the network. They inspect
only files under evidence/official-cli-loop/ plus its runner and documentation.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = REPO_ROOT / "evidence" / "official-cli-loop"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_bytes())


ARCHIVED = {
    "artifacts/stm32-original/stm32ruler_gerber.zip": (254816, "a8d4aaa86e22bd0b830559fa947ff72afc92a337315464b4df65cc68e1149fb3"),
    "artifacts/stm32-original/stm32ruler_bom.xlsx": (8191, "f8383474399dc9bdf19cb54f20f2ea024dfb3422303285bbef2c11160d8ac786"),
    "artifacts/stm32-original/stm32ruler_pnp.xlsx": (10092, "b752f819f56f8de903cea33dc7813f3ea1909b0cb97ea5acf994a7b641b8178e"),
    "artifacts/emc-repaired/emc4layer_gerber.zip": (20559, "0eddfbb0372c330e903e18f9499de3e661bd1b36c33311b2d2aede37d7485e54"),
    "artifacts/emc-repaired/emc4layer_bom.xlsx": (7013, "5129666025419537231045470328605ca4fe1bb1edb48a11417f9b1bb56d67d4"),
    "artifacts/emc-repaired/emc4layer_pnp.xlsx": (7805, "8add50d3998e8c7eae04cea60ac63f155b92616b9046e09eca03de9850deb51e"),
}

ORIG_Y = {"CN1": 1100, "D1": 960, "R1": 1100, "R2": 1100, "C1": 1100, "C4": 775,
          "X1": 700, "C2": 520, "C3": 520, "R3": 960, "CN2": 960, "D2": 1160}
CLEAN_Y = {"CN1": 1150, "D1": 1010, "R1": 1150, "R2": 1150, "C1": 1150, "C4": 820,
           "X1": 750, "C2": 560, "C3": 560, "R3": 1000, "CN2": 1020, "D2": 1210}


class OfficialCliLoopEvidenceTest(unittest.TestCase):
    def test_manifest_sources_versions_and_stage_exit_codes(self):
        m = load(EVIDENCE / "manifest.json")
        self.assertEqual(m["schema"], "eprj3-doctor.official-cli-loop-evidence/v1")
        self.assertEqual(m["projects"]["stm32Original"]["commit"], "b8485fc911f9e98571d5891d1356d8e5d9f0f178")
        self.assertIn("not declared", m["projects"]["stm32Original"]["license"])
        self.assertEqual(m["projects"]["emcFixed"]["commit"], "fb441236815e7c0d1c26ed79307064250c25a8cc")
        self.assertIn("MIT", m["projects"]["emcFixed"]["license"])
        by_stage = {s["stage"]: s for s in m["doctorStages"]}
        expected = {
            "original_public_copy": (1, 12, 0, 12),
            "after_initial_official_api_silkscreen_cleanup": (0, 0, 0, 0),
            "after_controlled_R1_regression": (1, 1, 0, 1),
            "after_official_api_repair": (0, 0, 0, 0),
        }
        for stage, (exit_code, total, errors, warnings) in expected.items():
            s = by_stage[stage]
            self.assertEqual((s["exitCode"], s["summary"]["total_findings"], s["summary"]["error"], s["summary"]["warning"]),
                             (exit_code, total, errors, warnings), stage)
            self.assertEqual(s["coverageStatus"], "FULL")
            self.assertEqual(s["report"]["sha256"], sha256(EVIDENCE / s["report"]["path"]))
        self.assertEqual(by_stage["original_public_copy"]["summary"]["by_rule"], {"silkscreen_clearance": 12})
        self.assertEqual(by_stage["after_controlled_R1_regression"]["summary"]["by_rule"], {"silkscreen_clearance": 1})
        env = load(EVIDENCE / "environment.json")
        self.assertIn("4.1.123.e61f456f", env["officialClient"]["helpHeader"])
        self.assertEqual(env["officialClient"]["mode"], "HALF_OFFLINE")
        self.assertEqual(env["doctor"]["installedVenvExecutable"]["--versionOutput"], "eprj3-doctor 0.3.0")
        self.assertEqual(env["doctor"]["gateImplementationUsed"]["version"], "0.3.1")

    def test_raw_doctor_reports_match_independent_expectations(self):
        original = load(EVIDENCE / "doctor/emc_original_v031.json")
        cleaned = load(EVIDENCE / "doctor/emc_cleaned_baseline_pass_v031.json")
        bad = load(EVIDENCE / "doctor/emc_regression_fail_v031.json")
        repaired = load(EVIDENCE / "doctor/emc_repaired_pass_v031.json")
        v030 = load(EVIDENCE / "doctor/emc_original_v030_installed_exe.json")
        self.assertEqual(original["summary"]["total_findings"], 12)
        self.assertEqual(len(original["findings"]), 12)
        self.assertTrue(all(f["rule_id"] == "W001" and f["severity"] == "warning" for f in original["findings"]))
        self.assertEqual(cleaned["summary"]["total_findings"], 0)
        self.assertEqual(cleaned["findings"], [])
        self.assertEqual(cleaned["coverage"]["coverage_status"], "FULL")
        self.assertEqual(cleaned["coverage"]["documents_parsed"], 64)
        self.assertEqual(cleaned["coverage"]["records_recognized"], 1928)
        self.assertEqual(bad["summary"]["total_findings"], 1)
        self.assertEqual(bad["summary"]["error"], 0)
        self.assertEqual(bad["summary"]["warning"], 1)
        f = bad["findings"][0]
        self.assertEqual((f["rule_id"], f["severity"]), ("W001", "warning"))
        self.assertEqual(f["location"]["designator"], "R1")
        self.assertIn("R1", f["message"])
        self.assertEqual(f["extra"]["issue"], "silk_on_pad")
        self.assertEqual(repaired["summary"]["total_findings"], 0)
        self.assertEqual(repaired["findings"], [])
        # The deterministic report is restored after repair, despite official reserialization.
        self.assertEqual(cleaned, repaired)
        self.assertEqual(v030["summary"]["by_rule"], original["summary"]["by_rule"])
        self.assertEqual(v030["summary"]["warning"], original["summary"]["warning"])

    def test_raw_official_invoke_edit_receipts(self):
        reloc = load(EVIDENCE / "invoke/emc_relocate_silks_invoke.json")
        regress = load(EVIDENCE / "invoke/emc_regress_r1_invoke.json")
        repair = load(EVIDENCE / "invoke/emc_repair_r1_invoke.json")
        for j in (reloc, regress, repair):
            self.assertTrue(j["ok"])
            self.assertTrue(j["value"]["saveReturned"])
            self.assertTrue(all(m["ok"] for m in j["value"]["moves"]))
            for m in j["value"]["moves"]:
                before, after = m["expectedBefore"], m["expectedAfter"]
                self.assertEqual((before["key"], before["layer"], before["valueVisible"]), ("Designator", 3, True))
                self.assertEqual((after["key"], after["layer"], after["valueVisible"]), ("Designator", 3, True))
                self.assertEqual((before["value"], before["x"], before["fontSize"], before["rotation"]),
                                 (after["value"], after["x"], after["fontSize"], after["rotation"]))
        moves = reloc["value"]["moves"]
        self.assertEqual(len(moves), 12)
        self.assertEqual({m["designator"]: (m["expectedBefore"]["y"], m["expectedAfter"]["y"]) for m in moves},
                         {d: (ORIG_Y[d], CLEAN_Y[d]) for d in ORIG_Y})
        self.assertEqual(len(regress["value"]["moves"]), 1)
        rm = regress["value"]["moves"][0]
        self.assertEqual((rm["designator"], rm["expectedBefore"]["y"], rm["expectedAfter"]["y"]), ("R1", 1150, 1100))
        self.assertEqual(len(repair["value"]["moves"]), 1)
        rm = repair["value"]["moves"][0]
        self.assertEqual((rm["designator"], rm["expectedBefore"]["y"], rm["expectedAfter"]["y"]), ("R1", 1100, 1150))
        fresh = load(EVIDENCE / "invoke/emc_inspect_repaired_fresh_invoke.json")
        rows = [r for r in fresh["value"]["model"]["attributes"]["rows"]
                if r.get("Key") == "Designator" and r.get("ValueVisible") is True]
        self.assertEqual({r["Value"]: r["Y"] for r in rows}, {**CLEAN_Y, "U1": 700})
        self.assertEqual(fresh["value"]["model"]["components"]["count"], 13)
        ba = load(EVIDENCE / "before_after_designators.json")
        self.assertEqual(len(ba["before"]["visibleTopDesignators"]), 13)
        self.assertEqual(len(ba["after"]["visibleTopDesignators"]), 13)
        self.assertEqual({r["designator"]: r["yMil"] for r in ba["before"]["visibleTopDesignators"]},
                         {**ORIG_Y, "U1": 700})
        self.assertEqual({r["designator"]: r["yMil"] for r in ba["after"]["visibleTopDesignators"]},
                         {**CLEAN_Y, "U1": 700})

    def test_archived_exports_hashes_and_official_receipts(self):
        m = load(EVIDENCE / "manifest.json")
        receipt_files = []
        for group, entries in m["artifacts"].items():
            self.assertEqual(len(entries), 3)
            self.assertEqual({e["kind"] for e in entries}, {"gerber", "bom", "pnp"})
            for e in entries:
                p = EVIDENCE / e["path"]
                self.assertIn(e["path"], ARCHIVED)
                exp_bytes, exp_sha = ARCHIVED[e["path"]]
                self.assertEqual(p.stat().st_size, exp_bytes)
                self.assertEqual(e["bytes"], exp_bytes)
                self.assertEqual(sha256(p), exp_sha)
                self.assertEqual(e["sha256"], exp_sha)
                raw = e["rawOfficialInvoke"]
                rp = EVIDENCE / raw["path"]
                self.assertEqual(raw["sha256"], sha256(rp))
                self.assertEqual(raw["officialCliExitCode"], 0)
                self.assertTrue(raw["outerOk"] and raw["innerOk"] and raw["saved"])
                j = load(rp)
                self.assertTrue(j["ok"])
                v = j["value"]
                self.assertTrue(v["ok"] and v["saved"])
                self.assertEqual(v["file"]["returned"], "object")
                self.assertEqual(v["file"]["tag"], "[object File]")
                self.assertEqual(v["file"]["size"], p.stat().st_size)
                self.assertEqual(v["file"]["size"], exp_bytes)
                receipt_files.append((v["kind"], rp.name))
        self.assertEqual(len(receipt_files), 6)
        checks = load(EVIDENCE / "artifact_checks.json")
        self.assertEqual(set(checks["sets"]), {"stm32-original", "emc-repaired"})
        for tag, s in checks["sets"].items():
            self.assertEqual({f["kind"] for f in s["files"]}, {"gerber", "bom", "pnp"})
            for f in s["files"]:
                p = EVIDENCE / s["dir"] / f["file"]
                self.assertEqual(f["sha256"], sha256(p))
                self.assertEqual(f["bytes"], p.stat().st_size)

    def test_export_containers_have_real_manufacturing_content(self):
        expected = {
            "stm32-original": {
                "zip": "stm32ruler_gerber.zip", "bom": "stm32ruler_bom.xlsx", "pnp": "stm32ruler_pnp.xlsx",
                "must_names": ["Gerber_TopLayer.GTL", "Gerber_BottomLayer.GBL", "Gerber_TopSilkscreenLayer.GTO",
                               "Gerber_BottomSolderMaskLayer.GBS", "Gerber_BoardOutlineLayer.GKO", "Drill_PTH_Through.DRL"],
                "sheet": "STM32Ruler_BOMxlsx", "pnp_sheet": "STM32Ruler_PnP", "bom_marker": "C52923",
            },
            "emc-repaired": {
                "zip": "emc4layer_gerber.zip", "bom": "emc4layer_bom.xlsx", "pnp": "emc4layer_pnp.xlsx",
                "must_names": ["Gerber_TopLayer.GTL", "Gerber_BottomLayer.GBL", "Gerber_TopSilkscreenLayer.GTO",
                               "Gerber_InnerLayer1.G1", "Gerber_InnerLayer2.G2", "Gerber_BoardOutlineLayer.GKO",
                               "Drill_PTH_Through.DRL"],
                "sheet": "EMC4Layer_BOMxlsx", "pnp_sheet": "EMC4Layer_PnP", "bom_marker": "PWR_24V",
            },
        }
        for folder, exp in expected.items():
            base = EVIDENCE / "artifacts" / folder
            with zipfile.ZipFile(base / exp["zip"]) as z:
                self.assertIsNone(z.testzip())
                names = set(z.namelist())
                self.assertTrue(set(exp["must_names"]).issubset(names))
                self.assertGreaterEqual(sum(n.lower().endswith(".drl") for n in names), 2)
                top = z.read("Gerber_TopLayer.GTL").decode("utf-8", errors="replace")
                self.assertIn("G04 Layer: TopLayer", top)
                self.assertIn("D01*", top)
                self.assertIn("D03*", top)
                self.assertTrue(top.rstrip().endswith("M02*"))
                outline = z.read("Gerber_BoardOutlineLayer.GKO").decode("utf-8", errors="replace")
                self.assertIn("D01*", outline)
                self.assertTrue(outline.rstrip().endswith("M02*"))
            for kind, sheet_name in (("bom", exp["sheet"]), ("pnp", exp["pnp_sheet"])):
                with zipfile.ZipFile(base / exp[kind]) as z:
                    self.assertIsNone(z.testzip())
                    names = set(z.namelist())
                    self.assertTrue({"xl/workbook.xml", "xl/worksheets/sheet1.xml"}.issubset(names))
                    self.assertIn(sheet_name, z.read("xl/workbook.xml").decode("utf-8"))
                    strings = z.read("xl/sharedStrings.xml").decode("utf-8")
                if kind == "bom":
                    self.assertIn("Designator", strings)
                    self.assertIn("Supplier Part", strings)
                    self.assertIn(exp["bom_marker"], strings)
                else:
                    self.assertIn("Mid X", strings)
                    self.assertIn("Mid Y", strings)
                    self.assertIn("Rotation", strings)

    def test_runner_docs_and_independent_reproducibility_summary(self):
        script = REPO_ROOT / "scripts" / "reproduce_official_cli_loop.py"
        self.assertTrue(script.is_file())
        help_proc = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=30, check=False)
        self.assertEqual(help_proc.returncode, 0, msg=help_proc.stderr)
        self.assertIn("--run-root", help_proc.stdout)
        self.assertIn("--doctor-src", help_proc.stdout)
        self.assertIn("--client", help_proc.stdout)
        source = script.read_text(encoding="utf-8")
        self.assertNotIn("D:\\new", source)
        self.assertNotIn("Osaka", source)
        for name in ("cli_capture.py", "verify_artifacts.py"):
            self.assertTrue((EVIDENCE / "repro" / name).is_file())
        for name in ("open_pcb.js", "inspect_pcb_primitives.js", "relocate_designators.js", "export_one.js"):
            self.assertTrue((EVIDENCE / "calls" / name).is_file())
        for forbidden in ("Osaka", "API_KEY", "Bearer "):
            for p in EVIDENCE.rglob("*"):
                if p.is_file() and p.suffix.lower() in {".json", ".py", ".js", ".md", ".txt"}:
                    self.assertNotIn(forbidden, p.read_text(encoding="utf-8", errors="replace"), msg=str(p))
        doc = (REPO_ROOT / "docs" / "OFFICIAL_CLI_LOOP.md").read_text(encoding="utf-8")
        for phrase in ("openDocument", "waitForDocumentReady", "0.3.0", "0.3.1", "W001", "字节哈希", "HALF_OFFLINE"):
            self.assertIn(phrase, doc)
        repro = load(EVIDENCE / "reproducibility.json")
        self.assertEqual(repro["scriptExitCode"], 0)
        self.assertEqual(repro["ownSessionsRemaining"], [])
        stages = repro["doctorStages"]
        self.assertEqual([stages[k]["exitCode"] for k in ("emc_original", "emc_clean_strict_pass", "emc_regression_strict_fail", "emc_repaired_strict_pass")],
                         [1, 0, 1, 0])
        self.assertTrue(repro["reportsEqualCleanVsRepaired"])


if __name__ == "__main__":
    unittest.main()
