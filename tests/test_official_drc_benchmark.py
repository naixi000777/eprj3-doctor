"""Offline tests for the official DRC × eprj3-doctor benchmark.

No network, official client, or model calls are needed. Synthetic raw payloads
are used only to test metric arithmetic and failure semantics; the public
sample evidence is checked separately against committed raw/ files.
"""

from __future__ import annotations

import copy
import gzip
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import benchmark_official_drc as bench  # noqa: E402


def _case(cid: str = "case-a", tier: str = "primary_independent") -> dict:
    return {
        "id": cid,
        "title": cid,
        "tier": tier,
        "type": "unit-test",
        "source": {
            "url": "https://example.invalid/repo",
            "repository": "example/repo",
            "commit": "a" * 40,
            "subdir": ".",
            "license": "未声明",
        },
        "project_tree_sha256": "b" * 64,
    }


def _outer(
    *,
    state: str = "passed",
    violations: list | None = None,
    failed_items: int = 0,
    total: int | None = None,
    pcb_count: int = 1,
    api_error=None,
    outer_ok: bool = True,
    cfg_value: float | None = 0.102,
    unit: str = "mm",
    cfg_name: str = "Test Profile",
) -> dict:
    violations = [] if violations is None else violations
    if total is None:
        total = len(violations)
    value = {
        "project": {"name": "/test", "uuid": "p" * 8},
        "projectReady": True,
        "pcbCount": pcb_count,
        "pcbs": [{"uuid": f"pcb{i}", "name": f"PCB{i}"} for i in range(1, pcb_count + 1)],
        "openedPcb": "PCB1",
        "docReady": True,
        "activated": True,
        "cfgName": cfg_name,
        "cfgErr": None,
        "error": api_error,
        "result": {
            "state": state,
            "totalCount": total,
            "failedItems": failed_items,
            "violations": violations,
            "groups": [],
        },
    }
    if cfg_value is not None:
        value["cfg"] = {
            "name": cfg_name,
            "config": {
                "Spacing": {
                    "Safe Spacing": {
                        "copperThickness1oz": {
                            "isSetDefault": True,
                            "unit": unit,
                            "status": 0,
                            "tables": {"1": {"status": 1, "content": [[cfg_value]]}},
                        }
                    }
                },
                "Physics": {
                    "Via Size": {
                        "viaSize": {
                            "form": {
                                "viaOuterdiameterMin": 0.5,
                                "viaInnerdiameterMin": 0.3,
                                "viaOuterdiameterMax": 10,
                                "viaInnerdiameterMax": 6.3,
                            }
                        }
                    }
                },
            },
        }
    return {"ok": outer_ok, "value": value}


def _violation(error_type: str, rule: str, t1: str, t2: str, a: str, b: str | None = None) -> dict:
    return {
        "errorType": error_type,
        "ruleName": rule,
        "obj1Type": t1,
        "obj2Type": t2,
        "obj1": a,
        "obj2": b,
        "layerIds": [1],
        "position": {"x": 0, "y": 0},
        "explanation": rule,
        "globalIndex": "err0",
    }


def _finding(pair: list[str], distance: float, threshold: float, *, rule_id: str = "E006",
             extra_override: dict | None = None) -> dict:
    extra = {
        "pair_ids": pair,
        "distance_mm": distance,
        "threshold_mm": threshold,
        "net_a": "A",
        "net_b": "B",
        "layer_id": 1,
        "file_a": "pcb/PCB1.epcb2",
        "line_a": 1,
        "file_b": "pcb/PCB1.epcb2",
        "line_b": 2,
    }
    if extra_override:
        extra.update(extra_override)
    return {"rule_id": rule_id, "rule_key": "clearance" if rule_id == "E006" else "annular_ring",
            "severity": "error" if rule_id == "E006" else "warning", "message": "test", "extra": extra}


def _doctor(error: int = 0, findings: list | None = None, warning: int = 0) -> dict:
    findings = [] if findings is None else findings
    by_rule: dict[str, int] = {}
    for f in findings:
        by_rule[f["rule_id"]] = by_rule.get(f["rule_id"], 0) + 1
    return {
        "schema_version": "eprj3-doctor.report/v1",
        "project": {"name": "test"},
        "summary": {
            "total_findings": len(findings), "error": error, "warning": warning, "info": 0,
            "unknown_severity": 0, "by_severity": {"error": error, "warning": warning},
            "by_rule": by_rule, "passed": error == 0,
        },
        "findings": findings,
        "coverage": {"schema_version": "eprj3-doctor.coverage/v1", "coverage_status": "FULL",
                     "effective_config": {"profile": None, "sources": ["default"]}},
    }


def _write_case_raw(raw_root: Path, case: dict, *, outer: dict | None = None,
                    doctor: dict | None = None, doctor_default: dict | None = None,
                    line_ids: list[str] | None = None, pcb_docs: int = 1,
                    aligned_threshold: float | None = 0.102) -> Path:
    d = raw_root / case["id"]
    d.mkdir(parents=True, exist_ok=True)
    if outer is not None:
        bench.write_json(d / "official.json", {
            "schema_version": "eprj3-doctor.official-drc-benchmark.official-raw/v1",
            "case_id": case["id"],
            "invoke_response": outer,
            "run": {"ok": bool(outer and outer.get("ok")), "attempts": []},
        })
    if doctor is not None:
        bench.write_json(d / "doctor.json", doctor)
    if doctor_default is not None:
        bench.write_json(d / "doctor-default.json", doctor_default)
    bench.write_json(d / "project_features.json", {
        "schema_version": "eprj3-doctor.official-drc-benchmark.project-features/v1",
        "summary": {"pcb_documents": pcb_docs},
        "line_track_ids": line_ids or [],
        "arc_track_ids": [],
        "via_track_ids": [],
        "pcb_track_counts": {"LINE": len(line_ids or [])},
    })
    bench.write_json(d / "run.json", {
        "schema_version": "eprj3-doctor.official-drc-benchmark.run/v1",
        "case_id": case["id"],
        "doctor_aligned_threshold_mm": aligned_threshold,
    })
    return d


class WilsonAndRateTests(unittest.TestCase):
    def test_wilson_known_values(self):
        lo, hi = bench.wilson_interval(8, 12)
        self.assertAlmostEqual(lo, 0.390622, places=6)
        self.assertAlmostEqual(hi, 0.861880, places=6)
        lo0, hi0 = bench.wilson_interval(0, 47)
        self.assertEqual(lo0, 0.0)
        self.assertAlmostEqual(hi0, 0.075558, places=5)
        lo_all, hi_all = bench.wilson_interval(47, 47)
        self.assertAlmostEqual(lo_all, 0.924442, places=6)
        self.assertEqual(hi_all, 1.0)
        self.assertIsNone(bench.wilson_interval(0, 0))
        with self.assertRaises(ValueError):
            bench.wilson_interval(2, 1)

    def test_rate_zero_denominator_is_na_not_zero_or_hundred_percent(self):
        r = bench.rate_obj(0, 0, label="empty")
        self.assertIsNone(r["estimate"])
        self.assertIsNone(r["ci95"])
        self.assertEqual(r["denominator"], 0)
        r2 = bench.rate_obj(3, 10, label="x")
        self.assertAlmostEqual(r2["estimate"], 0.3)
        self.assertEqual(len(r2["ci95"]), 2)
        self.assertLess(r2["ci95"][0], r2["estimate"])
        self.assertGreater(r2["ci95"][1], r2["estimate"])


class OfficialSemanticsTests(unittest.TestCase):
    def test_complete_failed_is_usable_not_failure(self):
        viol = [_violation("Netlist Error", "Import Changes", "Schematic Netlist", "PCB Netlist", "")]
        ok, reasons = bench._judge_official_usable(_outer(state="failed", violations=viol))
        self.assertTrue(ok, reasons)
        self.assertEqual(reasons, [])

    def test_complete_passed_empty_is_usable(self):
        ok, reasons = bench._judge_official_usable(_outer(state="passed", violations=[]))
        self.assertTrue(ok, reasons)

    def test_incomplete_and_failed_items_are_not_pass(self):
        cases = [
            _outer(state="incomplete", violations=[]),
            _outer(state="failed", violations=[], failed_items=2, total=0),
            _outer(state="checking", violations=[]),
            _outer(state="notChecked", violations=[]),
            _outer(state="failed", violations=[], failed_items=0, total=0),
            _outer(state="passed", violations=[], total=1),
            _outer(state="failed", violations=[_violation("No Connection", "Common", "Track", "", "t")],
                   failed_items=0, total=2),
            _outer(state="failed", violations=[_violation("No Connection", "Common", "Track", "", "t")],
                   api_error={"code": "INCOMPLETE_RESULT"}),
            _outer(state="failed", violations=[_violation("No Connection", "Common", "Track", "", "t")],
                   outer_ok=False),
        ]
        for outer in cases:
            ok, reasons = bench._judge_official_usable(outer)
            self.assertFalse(ok, f"unexpectedly usable: {outer}")
            self.assertTrue(reasons)
        self.assertFalse(bench._judge_official_usable(None)[0])

    def test_unit_conversion_in_official_config(self):
        v_mil = _outer(state="passed", cfg_value=5.0, unit="mil")["value"]
        c = bench._extract_official_config(v_mil)
        self.assertEqual(c["track_track_clearance_unit"], "mil")
        self.assertEqual(c["track_track_clearance_raw"], 5.0)
        self.assertAlmostEqual(c["track_track_clearance_mm"], 0.127, places=12)
        v_mm = _outer(state="passed", cfg_value=0.09500108, unit="mm")["value"]
        self.assertEqual(bench._extract_official_config(v_mm)["track_track_clearance_mm"], 0.09500108)
        v_none = _outer(state="passed", cfg_value=None, unit="")["value"]
        self.assertIsNone(bench._extract_official_config(v_none)["track_track_clearance_mm"])


class NormalizeAndMetricSemanticsTests(unittest.TestCase):
    def test_object_mapping_ignores_out_of_scope_and_classifies_boundary(self):
        case = _case()
        pair = lambda a, b: [a, b]
        official_viol = [
            _violation("Safe Spacing", "copperThickness1oz", "Track", "Track", "A", "B"),
            _violation("Safe Spacing", "copperThickness1oz", "Track", "SMD Pad", "A", "PAD1"),
            _violation("Safe Spacing", "copperThickness1oz", "Board Outline", "Line", "OUT", "LINE1"),
            # Official Track↔Track but IDs are not LINE IDs in Doctor IR -> not in E006 domain.
            _violation("Safe Spacing", "copperThickness1oz", "Track", "Track", "ARC1", "ARC2"),
            _violation("No Connection", "Common", "SMD Pad", "", "PAD1"),
        ]
        findings = [
            _finding(pair("A", "B"), 0.05, 0.102),          # TP with official
            _finding(pair("C", "D"), 0.101999, 0.102),      # FP but within boundary band
            _finding(pair("G", "H"), 0.05, 0.102),          # FP substantive
        ]
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td)
            _write_case_raw(raw, case, outer=_outer(state="failed", violations=official_viol),
                            doctor=_doctor(error=3, findings=findings),
                            doctor_default=_doctor(error=3, findings=findings),
                            line_ids=["A", "B", "C", "D", "G", "H", "ARC2"], aligned_threshold=0.102)
            c = bench.normalize_case(case, raw / case["id"])
        self.assertTrue(c["official_complete"])
        self.assertTrue(c["doctor_valid"])
        self.assertTrue(c["comparable_single_pcb"])
        cmp_ = c["comparison"]
        self.assertEqual(cmp_["doctor_candidates"], 3)
        self.assertEqual(cmp_["official_line_track_track_pairs"], 1)
        self.assertEqual((cmp_["TP"], cmp_["FP_official_unmatched"], cmp_["FN_official_not_reported_by_doctor"]), (1, 2, 0))
        self.assertEqual(cmp_["FP_within_boundary_band"], 1)
        self.assertEqual(cmp_["FP_substantive_outside_band"], 1)
        self.assertEqual(c["official"]["safe_spacing_track_track_all_pairs"], 2)
        self.assertEqual(c["official"]["safe_spacing_track_track_non_line_pairs"], 1)
        self.assertEqual(c["official"]["no_connection_count"], 1)

    def test_alignment_mismatch_excludes_only_e006_domain(self):
        case = _case()
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td)
            _write_case_raw(raw, case, outer=_outer(state="failed",
                            violations=[_violation("No Connection", "Common", "Track", "", "t")]),
                            doctor=_doctor(error=0, findings=[]),
                            doctor_default=_doctor(error=0, findings=[]),
                            line_ids=["A", "B"], aligned_threshold=0.101)
            c = bench.normalize_case(case, raw / case["id"])
        self.assertTrue(c["comparable_single_pcb"])
        self.assertFalse(c["doctor"]["aligned_threshold_matches_official_config"])
        self.assertFalse(c["comparison"]["e006_comparable"])

    def test_incomplete_empty_result_not_counted_as_pass_or_negative(self):
        case = _case()
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td)
            _write_case_raw(raw, case, outer=_outer(state="incomplete", violations=[]),
                            doctor=_doctor(error=0), doctor_default=_doctor(error=0), aligned_threshold=0.102)
            c = bench.normalize_case(case, raw / case["id"])
        self.assertFalse(c["official_complete"])
        self.assertFalse(c["official"]["gate_pass"])
        self.assertFalse(c["comparable_single_pcb"])
        manifest = {"cases": [case]}
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td)
            _write_case_raw(raw, case, outer=_outer(state="incomplete", violations=[]),
                            doctor=_doctor(error=0), doctor_default=_doctor(error=0))
            s = bench.build_summary(manifest, raw)
        a = s["aggregates"]["primary_independent"]
        self.assertEqual(a["gate"]["n_cases"], 0)
        self.assertEqual(a["e006_object"]["n_cases"], 0)
        self.assertIsNone(a["gate"]["agreement"]["estimate"])
        self.assertIsNone(a["e006_object"]["official_reference_fp_rate"]["estimate"])

    def test_multi_pcb_and_missing_raw_excluded(self):
        case = _case("multi")
        case2 = _case("missing")
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td)
            _write_case_raw(raw, case, outer=_outer(state="passed", violations=[], pcb_count=2),
                            doctor=_doctor(error=0), doctor_default=_doctor(error=0), pcb_docs=2)
            c = bench.normalize_case(case, raw / case["id"])
            self.assertFalse(c["comparable_single_pcb"])
            self.assertIn("not_single_pcb", ",".join(c["exclusion_reasons"]))
            s = bench.build_summary({"cases": [case, case2]}, raw)
        a = s["aggregates"]["primary_independent"]
        self.assertEqual(a["gate"]["n_cases"], 0)
        self.assertEqual(a["e006_object"]["n_cases"], 0)
        missing = next(x for x in s["cases"] if x["id"] == "missing")
        self.assertEqual(missing["status"], "raw_missing")

    def test_gate_agreement_and_w004_overlap_are_separate(self):
        c1 = _case("c1")
        c2 = _case("c2")
        w004 = [_finding(["v1"], 0.4, 0.4, rule_id="W004",
                         extra_override={"kind": "via", "track_id": "v1", "ring_mm": 0.12, "threshold_mm": 0.15})]
        with tempfile.TemporaryDirectory() as td:
            raw = Path(td)
            _write_case_raw(raw, c1, outer=_outer(state="passed", violations=[]),
                            doctor=_doctor(error=0), doctor_default=_doctor(error=0))
            _write_case_raw(raw, c2, outer=_outer(state="failed",
                            violations=[_violation("Via Size", "viaSize", "", "", "v1")]),
                            doctor=_doctor(error=1, findings=w004), doctor_default=_doctor(error=1, findings=w004))
            s = bench.build_summary({"cases": [c1, c2]}, raw)
        a = s["aggregates"]["primary_independent"]
        self.assertEqual((a["gate"]["both_pass"], a["gate"]["both_fail"],
                          a["gate"]["doctor_pass_official_fail"], a["gate"]["doctor_fail_official_pass"]),
                         (1, 1, 0, 0))
        self.assertEqual(a["gate"]["agreement"]["estimate"], 1.0)
        w = a["w004_auxiliary"]
        self.assertEqual(w["doctor_w004_via_candidates"], 1)
        self.assertEqual(w["official_via_size_violations"], 1)
        self.assertEqual(w["via_id_overlap"], 1)
        self.assertFalse(w["comparable_for_fp_rate"])
        self.assertEqual(a["e006_object"]["doctor_candidates"], 0)


class ManifestAndCommittedEvidenceTests(unittest.TestCase):
    def test_tree_hash_algorithm_and_git_exclusion(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "sub").mkdir()
            (root / "a.txt").write_bytes(b"a")
            (root / "sub" / "b.txt").write_bytes(b"b")
            expected = hashlib.sha256()
            for rel, data in (("a.txt", b"a"), ("sub/b.txt", b"b")):
                expected.update(rel.encode())
                expected.update(hashlib.sha256(data).digest())
            self.assertEqual(bench.tree_sha256(root), expected.hexdigest())
            (root / ".git").mkdir()
            (root / ".git" / "config").write_text("secret", encoding="utf-8")
            self.assertEqual(bench.tree_sha256(root), expected.hexdigest())
            (root / "a.txt").write_bytes(b"changed")
            self.assertNotEqual(bench.tree_sha256(root), expected.hexdigest())

    def test_manifest_schema_counts_and_unique_primary_repositories(self):
        m = bench.load_manifest(bench.DEFAULT_MANIFEST)
        cases = m["cases"]
        self.assertEqual(len(cases), 20)
        counts = {}
        for c in cases:
            counts[c["tier"]] = counts.get(c["tier"], 0) + 1
        self.assertEqual(counts, {"primary_independent": 13, "official_reference": 1, "secondary_same_repo": 6})
        primary = [c for c in cases if c["tier"] == "primary_independent"]
        repos = [c["source"]["repository"] for c in primary]
        self.assertEqual(len(set(repos)), 13, "primary sample must not double count one repository")
        for c in cases:
            self.assertRegex(c["source"]["commit"], r"^[0-9a-f]{40}$")
            self.assertRegex(c["project_tree_sha256"], r"^[0-9a-f]{64}$")
            self.assertGreaterEqual(c["project_file_count"], 1)
            self.assertEqual(len(c["index_files"]), 1)
            self.assertTrue(c["source"]["license"])
        self.assertEqual(next(c for c in cases if c["id"] == "kicadconv")["tier"], "primary_independent")
        self.assertEqual(next(c for c in cases if c["id"] == "case1-555")["source"]["license"], "MIT")

    def test_committed_raw_evidence_and_summary_recompute_offline(self):
        m = bench.load_manifest(bench.DEFAULT_MANIFEST)
        raw = bench.DEFAULT_RAW
        for c in m["cases"]:
            d = raw / c["id"]
            for name in ("official.json", "project_features.json", "run.json", "doctor-config.json"):
                self.assertTrue((d / name).is_file(), f"{c['id']}: missing raw/{name}")
            for base in ("doctor.json", "doctor-default.json"):
                self.assertTrue((d / base).is_file() or (d / (base + ".gz")).is_file(),
                                f"{c['id']}: missing raw/{base}[.gz]")
            official = bench.read_json(d / "official.json")
            self.assertTrue(official["run"]["ok"])
            self.assertTrue(official["run"]["usable_by_semantics"])
            for attempt in official["run"]["attempts"]:
                if attempt.get("session_closed_destroyed") is not None:
                    self.assertTrue(attempt["session_closed_destroyed"],
                                    f"{c['id']}: benchmark-created session not closed/destroyed")
            outer = official["invoke_response"]
            res = outer["value"]["result"]
            self.assertIn(res["state"], ("passed", "failed"))
            self.assertEqual(res["failedItems"], 0)
            self.assertEqual(res["totalCount"], len(res["violations"]))
            self.assertEqual(res["totalCount"], len(outer["value"]["result"]["violations"]))
            # Doctor raw JSON keeps the key report sections.
            dp = d / "doctor.json"
            if dp.is_file():
                doc = bench.read_json(dp)
            else:
                doc = json.loads(gzip.decompress((d / "doctor.json.gz").read_bytes()).decode("utf-8"))
            self.assertTrue(all(k in doc for k in ("summary", "findings", "coverage")))
            # Per-project alignment equals actual official matrix after unit conversion.
            run_meta = bench.read_json(d / "run.json")
            cfg = bench._extract_official_config(outer["value"])
            self.assertIsNotNone(cfg["track_track_clearance_mm"], c["id"])
            self.assertAlmostEqual(run_meta["doctor_aligned_threshold_mm"],
                                   cfg["track_track_clearance_mm"], places=9, msg=c["id"])
            cfg_file = bench.read_json(d / "doctor-config.json")
            self.assertAlmostEqual(cfg_file["rules"]["clearance"]["min_clearance_mm"],
                                   cfg["track_track_clearance_mm"], places=9, msg=c["id"])
        # No third-party project source vendored in the benchmark tree.
        bench_dir = bench.DEFAULT_MANIFEST.parent
        for ext in ("*.epcb2", "*.esch2", "*.epan2", "*.eprj3"):
            self.assertEqual(list(bench_dir.rglob(ext)), [], f"unexpected vendored {ext}")
        # Saved summary exactly recomputes offline from raw + manifest.
        saved = bench.read_json(bench.DEFAULT_SUMMARY)
        computed = bench.build_summary(m, raw, bench.DEFAULT_MANIFEST)
        self.assertEqual(saved["manifest_sha256"], bench.sha256_file(bench.DEFAULT_MANIFEST))
        for tier in ("primary_independent", "official_reference", "secondary_same_repo", "all_public_cases"):
            sa = saved["aggregates"][tier]
            ca = computed["aggregates"][tier]
            self.assertEqual(sa["gate"], ca["gate"], tier)
            self.assertEqual(sa["e006_object"], ca["e006_object"], tier)
            self.assertEqual(sa["w004_auxiliary"], ca["w004_auxiliary"], tier)
        self.assertEqual(saved["cases"], computed["cases"])

    def test_published_headline_numbers_and_adjudication_arithmetic(self):
        s = bench.read_json(bench.DEFAULT_SUMMARY)
        p = s["aggregates"]["primary_independent"]
        g, o = p["gate"], p["e006_object"]
        self.assertEqual((g["n_cases"], g["both_pass"], g["both_fail"],
                          g["doctor_pass_official_fail"], g["doctor_fail_official_pass"]), (12, 2, 6, 1, 3))
        self.assertEqual((g["agreement"]["numerator"], g["agreement"]["denominator"]), (8, 12))
        self.assertEqual(g["agreement"]["ci95"], bench.wilson_interval(8, 12))
        self.assertEqual((o["n_cases"], o["doctor_candidates"], o["official_line_track_track_pairs"],
                          o["TP"], o["FP_official_unmatched"], o["FN_official_not_reported_by_doctor"],
                          o["FP_within_boundary_band_0p001mm"], o["FP_substantive_outside_band"]),
                         (12, 0, 0, 0, 0, 0, 0, 0))
        for rate in ("official_reference_fp_rate", "precision_vs_official",
                     "substantive_unmatched_rate_of_doctor_candidates"):
            self.assertEqual((o[rate]["numerator"], o[rate]["denominator"]), (0, 0))
            self.assertIsNone(o[rate]["estimate"])
            self.assertIsNone(o[rate]["ci95"])
        self.assertIsNone(o["jaccard_overlap"])
        self.assertIsNone(o["recall_of_official_positives"]["estimate"])
        self.assertIsNone(o["miss_rate_of_official_positives"]["estimate"])
        adj = bench.read_json(bench.DEFAULT_ADJUDICATIONS)
        rows = adj["case_review"]
        self.assertEqual(sum(r["candidate_pairs"] for r in rows), o["doctor_candidates"])
        self.assertEqual(sum(r["boundary_candidates"] for r in rows), o["FP_within_boundary_band_0p001mm"])
        self.assertEqual(sum(r["substantive_candidates"] for r in rows), o["FP_substantive_outside_band"])
        cube_adj = next(r for r in rows if r["case_id"] == "cube10-usb-hub")
        self.assertEqual((cube_adj["candidate_pairs"], cube_adj["substantive_candidates"]), (0, 0))
        archived = bench.read_json(bench.DEFAULT_MANIFEST.parent / "adjudications-v0.3.1.json")
        old_cube = next(r for r in archived["case_review"] if r["case_id"] == "cube10-usb-hub")
        self.assertEqual((old_cube["candidate_pairs"], old_cube["substantive_candidates"]), (16, 16))
        vis = bench.read_json(bench.DEFAULT_MANIFEST.parent / "diagnostics" / "cube10_object_visibility.json")
        self.assertEqual(vis["official_get_summary"]["queried_unique_ids"], 12)
        self.assertEqual(vis["official_get_summary"]["returned_objects"], 8)
        self.assertEqual(len(vis["official_get_summary"]["returned_null_ids"]), 4)
        self.assertEqual(vis["e006_unmatched_pair_count"], 16)
        self.assertEqual(vis["e006_unmatched_pairs_involving_null_id"], 16)
        self.assertEqual(len(vis["source_records_for_null_ids"]), 4)
        rp = bench.read_json(bench.DEFAULT_MANIFEST.parent / "diagnostics" / "realpasskeyband_line_probe.json")
        self.assertEqual(len(rp["returned_items"]), 6)
        nets = {(x["item"]["primitiveId"], x["item"]["net"]) for x in rp["returned_items"]}
        self.assertIn(("2c4f15ad571c2020", "$1N75"), nets)
        self.assertIn(("976ac040049e9aa7", "$1N86"), nets)

    def test_environment_and_reports_public_safe(self):
        env = bench.read_json(bench.DEFAULT_RAW / "environment.json")
        self.assertEqual(env["doctor"]["version"], "0.3.2")
        self.assertEqual(env["doctor"]["python_version"], "3.11.9")
        self.assertRegex(env["doctor"]["git_head"], r"^[0-9a-f]{40}$")
        self.assertRegex(env["doctor"]["source_tree_sha256"], r"^[0-9a-f]{64}$")
        self.assertIn("4.1.123", env["official"]["version_header"])
        self.assertEqual(env["official"]["doctor"]["value"]["bridgeVersion"], "4.1.123.e61f456f")
        self.assertTrue(env["official"]["doctor"]["value"]["versionMatch"])
        self.assertEqual(env["official"]["mode"]["value"]["mode"], "HALF_OFFLINE")
        dfm = env["official"]["dfm_availability_probe"]
        self.assertFalse(dfm["ok"])
        self.assertEqual(dfm["error"]["code"], "EXECUTION_ERROR")
        self.assertEqual(dfm["error"]["cause"]["code"], "UNSUPPORTED")
        # Public evidence in repo must not retain this machine's absolute workspace/user paths.
        forbidden = ["D:\\new", "D:/new", "C:\\Users", "C:/Users"]
        bench_dir = bench.DEFAULT_MANIFEST.parent
        files = [f for f in bench_dir.rglob("*") if f.is_file()]
        files += [bench.DEFAULT_REPORT]
        for f in files:
            text = f.read_text(encoding="utf-8", errors="replace")
            for token in forbidden:
                self.assertNotIn(token, text, f"{f}: leaked {token}")
        report = bench.DEFAULT_REPORT.read_text(encoding="utf-8")
        self.assertIn("0/0（N/A，分母 0）", report)
        self.assertIn("v0.3.2 校准结果", report)
        self.assertIn("47 个 Doctor 未同报候选", report)
        self.assertIn("8/12 = 66.7%", report)
        self.assertIn("Wilson 95% CI", report)
        self.assertIn("人工", report)
        self.assertIn("复现命令", report)
        self.assertTrue((bench_dir / "README.md").is_file())
        self.assertTrue((bench_dir / "summary.json").is_file())


if __name__ == "__main__":
    unittest.main()
