"""声明式验收样例的离线自动化测试。

测试会真实重跑 scripts/demo_declarative.py（子进程调用真实 CLI），校验：
- 5 条声明的意图与规格参数，以及冻结 baseline 与实际工程字节一致；
- 初始 / 无关改版 / 破坏性改版 / 恢复后的逐阶段结果，失败断言与对象的真实输出；
- 仓内 evidence 的 SHA256 清单完整，且与一次新的真实 CLI 重放逐字节一致。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SAMPLE = REPO / "examples" / "declarative-acceptance"
EVIDENCE = SAMPLE / "evidence"
DEMO_SCRIPT = REPO / "scripts" / "demo_declarative.py"

SUMMARY_SCHEMA = "eprj3-doctor.declarative-replay/v1"
MANIFEST_SCHEMA = "eprj3-doctor.declarative-evidence-manifest/v1"
TEST_IDS = [
    "I01-J1-ANCHOR",
    "I02-U1-ANCHOR",
    "I03-GND-WIDTH",
    "I04-J1-VCC",
    "I05-NO-NEW-FINDINGS",
]
PHASE_IDS = [
    "00-version",
    "01-spec-validate",
    "02-baseline-create",
    "03-initial-test",
    "04-benign-regression",
    "05-damaged-regression",
    "06-restored-regression",
    "07-restored-final-test",
]
PASS_COUNTS = {"total": 5, "pass": 5, "fail": 0, "inconclusive": 0, "error": 0, "skip": 0}
DAMAGED_COUNTS = {"total": 5, "pass": 1, "fail": 4, "inconclusive": 0, "error": 0, "skip": 0}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _actual_project_hashes(project_dir: Path) -> dict[str, str]:
    return {
        path.relative_to(project_dir).as_posix(): _sha256_file(path)
        for path in sorted(p for p in project_dir.rglob("*") if p.is_file())
    }


class DeclarativeExampleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(prefix="eprj3-decl-test-")
        cls.fresh_dir = Path(cls._tmp.name) / "evidence"
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        cls.proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(DEMO_SCRIPT), "--evidence-dir", str(cls.fresh_dir)],
            cwd=str(REPO),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
            check=False,
        )
        cls.fresh = _load(cls.fresh_dir / "summary.json") if (cls.fresh_dir / "summary.json").is_file() else None
        cls.committed = _load(EVIDENCE / "summary.json")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def _phase(self, summary: dict, phase_id: str) -> dict:
        matches = [p for p in summary["phases"] if p["id"] == phase_id]
        self.assertEqual(len(matches), 1, f"{phase_id} 应恰好出现一次")
        return matches[0]

    def _verify_manifest(self, evidence_dir: Path, summary: dict) -> None:
        manifest_path = evidence_dir / "SHA256SUMS.json"
        self.assertTrue(manifest_path.is_file(), "缺少 SHA256SUMS.json")
        manifest = _load(manifest_path)
        self.assertEqual(manifest["schema_version"], MANIFEST_SCHEMA)
        actual = {
            path.relative_to(evidence_dir).as_posix(): path.read_bytes()
            for path in sorted(evidence_dir.rglob("*"))
            if path.is_file() and path.name != "SHA256SUMS.json"
        }
        self.assertEqual(set(manifest["files"]), set(actual), "manifest 文件集合与证据目录不一致")
        for rel, data in actual.items():
            entry = manifest["files"][rel]
            self.assertEqual(entry["bytes"], len(data), rel)
            self.assertEqual(entry["sha256"], _sha256_bytes(data), rel)
        self.assertIn("summary.json", manifest["files"])
        expected_logs = set()
        for phase in summary["phases"]:
            for direction in ("stdout", "stderr"):
                rel = phase[direction]["path"]
                expected_logs.add(rel)
                self.assertIn(rel, manifest["files"])
                self.assertEqual(phase[direction]["bytes"], len(actual[rel]))
                self.assertEqual(phase[direction]["sha256"], _sha256_bytes(actual[rel]))
        logged = {rel for rel in manifest["files"] if rel.startswith("logs/")}
        self.assertEqual(logged, expected_logs, "logs/ 与 summary.phases 登记的原始日志不一致")
        self.assertEqual(len(logged), 16, "8 次 CLI 调用应各有 stdout/stderr 两份原始日志")

    def test_sample_declares_five_intents_and_pins_baseline_to_project_bytes(self):
        spec = _load(SAMPLE / "acceptance" / "design-tests.json")
        self.assertEqual(spec["schema_version"], "1.0")
        self.assertIs(spec["strict"], True)
        tests = spec["tests"]
        self.assertEqual([t["id"] for t in tests], TEST_IDS)
        self.assertEqual(len({t["id"] for t in tests}), 5)
        for test in tests:
            self.assertNotIn("skip", test)
        by_id = {t["id"]: t for t in tests}

        self.assertEqual(by_id["I01-J1-ANCHOR"]["assert"], "position_unchanged")
        self.assertEqual(by_id["I01-J1-ANCHOR"]["target"], {"designator": "J1"})
        self.assertEqual(by_id["I01-J1-ANCHOR"]["tolerance_mm"], 0.05)
        self.assertEqual(by_id["I02-U1-ANCHOR"]["assert"], "position_unchanged")
        self.assertEqual(by_id["I02-U1-ANCHOR"]["target"], {"designator": "U1"})
        self.assertEqual(by_id["I02-U1-ANCHOR"]["tolerance_mm"], 0.05)
        self.assertEqual(by_id["I03-GND-WIDTH"]["assert"], "track_width_min")
        self.assertEqual(by_id["I03-GND-WIDTH"]["net"], "GND")
        self.assertEqual(by_id["I03-GND-WIDTH"]["min_mm"], 0.25)
        self.assertEqual(by_id["I04-J1-VCC"]["assert"], "preserve_pad_net")
        self.assertEqual(by_id["I04-J1-VCC"]["target"], {"designator": "J1", "pad": "1"})
        self.assertEqual(by_id["I04-J1-VCC"]["expected_net"], "VCC")
        self.assertEqual(by_id["I05-NO-NEW-FINDINGS"]["assert"], "no_new_findings")
        self.assertEqual(by_id["I05-NO-NEW-FINDINGS"]["severity"], ["error", "warning"])
        self.assertEqual(
            set(by_id["I05-NO-NEW-FINDINGS"]["rule_ids"]),
            {"E001", "E002", "E003", "E004", "E005", "E006", "W001", "W002", "W003", "W004"},
        )

        baseline = _load(SAMPLE / "acceptance" / "baseline.json")
        self.assertEqual(spec["baseline"]["file"], "baseline.json")
        self.assertEqual(spec["baseline"]["sha256"], baseline["semantic_sha256"])
        self.assertEqual(spec["baseline"]["full_sha256"], baseline["full_semantic_sha256"])
        self.assertEqual(
            baseline["source"]["file_hashes"],
            _actual_project_hashes(SAMPLE / "project"),
            "固定 baseline 的源文件哈希必须与仓内样例工程字节一致",
        )
        self.assertRegex(baseline["source"]["project_tree_sha256"], r"^[0-9a-f]{64}$")
        notice = (SAMPLE / "NOTICE.md").read_text(encoding="utf-8")
        self.assertIn("MIT License", notice)
        self.assertIn("linxi27667/agent-eda-flow", notice)
        self.assertIn("fb441236815e7c0d1c26ed79307064250c25a8cc", notice)

    def test_fresh_replay_reports_exact_outcomes_and_failure_evidence(self):
        self.assertEqual(
            self.proc.returncode,
            0,
            msg=f"demo_declarative 重放失败\nstdout={self.proc.stdout}\nstderr={self.proc.stderr}",
        )
        self.assertIsNotNone(self.fresh, "重放未写出 summary.json")
        fresh = self.fresh
        self.assertEqual(fresh["schema_version"], SUMMARY_SCHEMA)
        self.assertEqual(fresh["demo"]["kind"], "deterministic-offline-revision-replay")
        self.assertIs(fresh["demo"]["uses_ai"], False)
        self.assertEqual(fresh["demo"]["generator"], "scripts/demo_declarative.py")

        init_text = (REPO / "src" / "eprj3_doctor" / "__init__.py").read_text(encoding="utf-8")
        version_match = re.search(r'^__version__\s*=\s*"([^"]+)"', init_text, flags=re.MULTILINE)
        self.assertIsNotNone(version_match)
        repo_version = version_match.group(1)
        self.assertEqual(fresh["tool"]["backend"], "working-tree-source")
        self.assertIs(fresh["tool"]["working_tree_source_injected"], True)
        self.assertEqual(fresh["tool"]["version"], repo_version)
        self.assertEqual(fresh["tool"]["version_output"], f"eprj3-doctor {repo_version}")
        self.assertEqual(self._phase(fresh, "00-version")["version_output"], f"eprj3-doctor {repo_version}")
        self.assertEqual(self._phase(fresh, "01-spec-validate")["output"], {"ok": True, "errors": []})

        self.assertEqual([p["id"] for p in fresh["phases"]], PHASE_IDS)
        self.assertTrue(all(self._phase(fresh, pid)["exit_code"] == 0 for pid in PHASE_IDS[:4]))
        self.assertEqual(self._phase(fresh, "05-damaged-regression")["exit_code"], 1)
        self.assertEqual(self._phase(fresh, "06-restored-regression")["exit_code"], 0)
        self.assertEqual(self._phase(fresh, "07-restored-final-test")["exit_code"], 0)

        self.assertTrue(all(fresh["baseline"]["checks"].values()), "重新生成基线与固定绑定不一致")
        pinned = fresh["baseline"]["pinned"]
        regen = fresh["baseline"]["regenerated"]
        self.assertEqual(regen["semantic_sha256"], pinned["semantic_sha256"])
        self.assertEqual(regen["full_semantic_sha256"], pinned["full_semantic_sha256"])
        self.assertEqual(pinned["semantic_sha256"], fresh["baseline"]["spec_binding"]["sha256"])
        self.assertEqual(pinned["full_semantic_sha256"], fresh["baseline"]["spec_binding"]["full_sha256"])

        expected_outcomes = {
            "03-initial-test": (0, "PASS", PASS_COUNTS),
            "04-benign-regression": (0, "PASS", PASS_COUNTS),
            "05-damaged-regression": (1, "FAIL", DAMAGED_COUNTS),
            "06-restored-regression": (0, "PASS", PASS_COUNTS),
            "07-restored-final-test": (0, "PASS", PASS_COUNTS),
        }
        self.assertEqual(set(fresh["outcomes"]), set(expected_outcomes))
        for phase_id, (exit_code, status, counts) in expected_outcomes.items():
            self.assertEqual(
                fresh["outcomes"][phase_id],
                {"exit_code": exit_code, "overall_status": status, "counts": counts},
                phase_id,
            )

        # 独立读取每一份原始 CLI stdout，确认 summary 的逐断言摘要确实来自它。
        for phase_id in expected_outcomes:
            phase = self._phase(fresh, phase_id)
            raw = _load(self.fresh_dir / phase["stdout"]["path"])
            self.assertEqual(raw["overall_status"], phase["overall_status"], phase_id)
            self.assertEqual(raw["exit_code"], phase["exit_code"], phase_id)
            self.assertEqual(raw["counts"], phase["counts"], phase_id)
            self.assertEqual(raw.get("coverage_status"), phase["coverage_status"], phase_id)
            self.assertEqual([r["id"] for r in raw["results"]], TEST_IDS, phase_id)
            self.assertEqual([r["id"] for r in phase["results"]], TEST_IDS, phase_id)
            for summarized, original in zip(phase["results"], raw["results"]):
                for key, value in summarized.items():
                    self.assertEqual(original[key], value, f"{phase_id}/{summarized['id']}/{key}")

        # 改版与恢复的文件范围可独立核对。
        benign = fresh["revisions"]["benign"]
        self.assertEqual(benign["changed_files_vs_initial"], ["pcb/PCB1.epcb2"])
        self.assertEqual(len(benign["mutations"]), 1)
        self.assertEqual(
            (benign["mutations"][0]["object"], benign["mutations"][0]["field"],
             benign["mutations"][0]["before"], benign["mutations"][0]["after"]),
            ("R4", "x", 220, 240),
        )
        damaged = fresh["revisions"]["damaged"]
        self.assertEqual(damaged["changed_files_vs_initial"], ["pcb/PCB1.epcb2"])
        self.assertEqual(
            [(m["record_type"], m["record_id"], m["field"], m["before"], m["after"]) for m in damaged["mutations"]],
            [
                ("COMPONENT", "57492103ba51e62b", "x", 220, 270),
                ("LINE", "synth_track_gnd_a", "width", 10, 4),
                ("LINE", "synth_track_gnd_b", "width", 10, 4),
                ("PAD_NET", '["PAD_NET","57492103ba51e62b","1","e1"]', "padNet", "VCC", "GND"),
            ],
        )
        restored = fresh["revisions"]["restored"]
        self.assertEqual(restored["changed_files_vs_initial"], [])
        self.assertIs(restored["files_match_initial"], True)
        self.assertEqual(benign["expected_overall_status"], "PASS")
        self.assertEqual(damaged["expected_overall_status"], "FAIL")
        self.assertEqual(restored["expected_overall_status"], "PASS")

        # 正向：初始、无关改版、恢复后都是 5 条 PASS，且 I05 的 10 条规则都被真实执行。
        expected_relied = ["E001", "E002", "E003", "E004", "E005", "E006", "W001", "W002", "W003", "W004"]
        for phase_id in ("03-initial-test", "04-benign-regression", "06-restored-regression", "07-restored-final-test"):
            phase = self._phase(fresh, phase_id)
            self.assertEqual(phase["overall_status"], "PASS", phase_id)
            self.assertEqual(phase["counts"], PASS_COUNTS, phase_id)
            self.assertTrue(all(r["status"] == "PASS" for r in phase["results"]), phase_id)
            by_id = {r["id"]: r for r in phase["results"]}
            self.assertEqual(sorted(by_id["I05-NO-NEW-FINDINGS"]["actual"]["relied_rules"]), expected_relied)

        # 负向：被破坏的 4 条分别命中具体断言、对象与数值；未被破坏的 U1 仍 PASS。
        damaged_phase = self._phase(fresh, "05-damaged-regression")
        self.assertEqual(damaged_phase["overall_status"], "FAIL")
        self.assertEqual(damaged_phase["counts"], DAMAGED_COUNTS)
        self.assertEqual(damaged_phase["coverage_status"], "FULL")
        by_id = {r["id"]: r for r in damaged_phase["results"]}
        self.assertEqual(
            {rid: (r["status"], r["reason"]) for rid, r in by_id.items()},
            {
                "I01-J1-ANCHOR": ("FAIL", "position_out_of_tolerance"),
                "I02-U1-ANCHOR": ("PASS", "position_within_tolerance"),
                "I03-GND-WIDTH": ("FAIL", "track_width_below_min"),
                "I04-J1-VCC": ("FAIL", "pad_net_changed"),
                "I05-NO-NEW-FINDINGS": ("FAIL", "new_findings"),
            },
        )
        j1 = by_id["I01-J1-ANCHOR"]
        self.assertEqual(j1["assertion"], "position_unchanged")
        self.assertAlmostEqual(j1["actual"]["displacement_mm"], 1.27)
        self.assertAlmostEqual(j1["expected"]["max_displacement_mm"], 0.05)
        self.assertEqual(j1["location"]["file"], "pcb/PCB1.epcb2")
        self.assertEqual(j1["location"]["object_id"], "57492103ba51e62b")

        width = by_id["I03-GND-WIDTH"]
        self.assertEqual(width["assertion"], "track_width_min")
        self.assertAlmostEqual(width["actual"]["min_width_mm"], 0.1016)
        self.assertEqual(width["actual"]["track_count"], 2)
        self.assertAlmostEqual(width["expected"]["min_width_mm"], 0.25)
        self.assertEqual(width["expected"]["net"], "GND")
        violations = {v["id"]: v for v in width["actual"]["violations"]}
        self.assertEqual(set(violations), {"synth_track_gnd_a", "synth_track_gnd_b"})
        self.assertTrue(all(abs(v["width_mm"] - 0.1016) < 1e-9 for v in violations.values()))

        net = by_id["I04-J1-VCC"]
        self.assertEqual(net["assertion"], "preserve_pad_net")
        self.assertEqual(net["expected"]["net"], "VCC")
        self.assertEqual(net["actual"]["net"], "GND")
        self.assertEqual(net["location"]["object_id"], "57492103ba51e62b")

        findings = by_id["I05-NO-NEW-FINDINGS"]
        self.assertEqual(findings["assertion"], "no_new_findings")
        new = findings["actual"]["new"]
        self.assertEqual(len(new), 2)
        self.assertIs(findings["actual"]["config_changed"], False)
        self.assertTrue(all(f["rule_id"] == "E004" and f["severity"] == "error" for f in new))
        self.assertEqual(
            {f["fid"] for f in new},
            {"E004:-:synth_track_gnd_a", "E004:-:synth_track_gnd_b"},
        )

    def test_committed_evidence_manifest_and_environment_are_intact(self):
        self.assertIsNotNone(self.fresh, "重放未写出 summary.json")
        self._verify_manifest(EVIDENCE, self.committed)
        self._verify_manifest(self.fresh_dir, self.fresh)
        summary = self.committed
        self.assertEqual(summary["schema_version"], SUMMARY_SCHEMA)
        self.assertEqual(summary["demo"]["kind"], "deterministic-offline-revision-replay")
        self.assertIs(summary["demo"]["uses_ai"], False)
        self.assertEqual(summary["tool"]["backend"], "working-tree-source")
        self.assertIs(summary["tool"]["working_tree_source_injected"], True)
        for key in ("python", "implementation", "system", "release", "machine", "platform"):
            self.assertIsInstance(summary["environment"].get(key), str, f"environment.{key} 缺失")
            self.assertTrue(summary["environment"][key], f"environment.{key} 为空")
        self.assertRegex(summary["generated_at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        self.assertTrue(summary["revisions"]["restored"]["files_match_initial"])
        self.assertTrue(all(summary["baseline"]["checks"].values()))
        for phase in summary["phases"]:
            # 原始 stderr 文件真实存在且为空；非空的 stderr 会破坏确定性 JSON 日志契约。
            self.assertEqual(phase["stderr"]["bytes"], 0, f"{phase['id']} 有意外 stderr")
            self.assertGreater(phase["stdout"]["bytes"], 0)

    def test_committed_evidence_matches_fresh_real_cli_replay(self):
        self.assertIsNotNone(self.fresh, "重放未写出 summary.json")
        self.assertEqual(self.proc.returncode, 0)
        for key in ("schema_version", "demo", "tool", "sample", "baseline", "revisions", "outcomes", "phases"):
            self.assertEqual(
                self.committed[key],
                self.fresh[key],
                f"仓内 evidence 的 {key} 与一次新的真实 CLI 重放不一致；请重跑 scripts/demo_declarative.py 更新证据",
            )
        for phase in self.committed["phases"]:
            for direction in ("stdout", "stderr"):
                rel = phase[direction]["path"]
                self.assertEqual(
                    (EVIDENCE / rel).read_bytes(),
                    (self.fresh_dir / rel).read_bytes(),
                    f"仓内原始日志 {rel} 与真实 CLI 重跑输出不一致",
                )
        committed_files = {p.relative_to(EVIDENCE).as_posix() for p in EVIDENCE.rglob("*") if p.is_file()}
        fresh_files = {p.relative_to(self.fresh_dir).as_posix() for p in self.fresh_dir.rglob("*") if p.is_file()}
        self.assertEqual(committed_files, fresh_files, "仓内证据文件集合与重放不一致")
        self.assertEqual(
            set(self.committed["environment"]),
            {"python", "implementation", "system", "release", "machine", "platform"},
        )


if __name__ == "__main__":
    unittest.main()
