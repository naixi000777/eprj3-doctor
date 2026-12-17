#!/usr/bin/env python3
"""评审 P0-1 两个基线反例修复后的真实结果（CLI 共用 run_design_tests 逻辑）。"""
import copy
import json
import os
from pathlib import Path

from eprj3_doctor.baseline import create_baseline, semantic_sha256
from eprj3_doctor.design_tests import generate_candidate_tests, run_design_tests
from eprj3_doctor.project_parser import parse_eprj3_project

DEMO = Path(os.environ.get("EPRJ3_RC3_DEMO", "../rc3-demo"))
OUT = Path(__file__).resolve().parents[1] / "docs" / "rc3" / "evidence" / "p0-1-baseline-fix"
OUT.mkdir(parents=True, exist_ok=True)

before_ir = parse_eprj3_project(DEMO / "before").to_dict()
moved_ir = parse_eprj3_project(DEMO / "after-moved").to_dict()
bl = create_baseline(DEMO / "before")
spec = generate_candidate_tests(before_ir, designators=["J1", "U1"], locks=["position", "footprint", "no_delete"],
                                baseline_sha=bl["semantic_sha256"])

results = {}

# 正常：真实位移 → FAIL（信任校验通过）
r_valid = run_design_tests(spec, moved_ir, baseline=bl)
results["valid_baseline_real_violation"] = {"overall": r_valid["overall_status"], "exit": r_valid["exit_code"],
                                            "counts": r_valid["counts"]}

# 反例 A：绑定 sha 改 64 零，strict=true
spec_a = copy.deepcopy(spec)
spec_a["baseline"]["sha256"] = "0" * 64
spec_a["strict"] = True
r_a = run_design_tests(spec_a, moved_ir, baseline=bl)
results["repro_a_wrong_binding_strict"] = {"overall": r_a["overall_status"], "exit": r_a["exit_code"],
                                           "trust_errors": r_a.get("baseline_trust_errors"),
                                           "blocked": r_a["overall_status"] != "PASS" and r_a["exit_code"] != 0}

# 反例 B：篡改基线 snapshot J1 x_mm，保留旧 semantic_sha256
bl_b = copy.deepcopy(bl)
for c in bl_b["snapshot"]["components"]:
    if c["designator"] == "J1":
        c["x_mm"] = 6.788
recomputed = semantic_sha256(bl_b["snapshot"])
r_b = run_design_tests(spec, moved_ir, baseline=bl_b)
results["repro_b_tampered_snapshot"] = {"overall": r_b["overall_status"], "exit": r_b["exit_code"],
                                        "registered_sha": bl_b["semantic_sha256"][:16],
                                        "recomputed_sha": recomputed[:16],
                                        "content_differs": recomputed != bl_b["semantic_sha256"],
                                        "trust_errors": r_b.get("baseline_trust_errors"),
                                        "blocked": r_b["overall_status"] != "PASS" and r_b["exit_code"] != 0}

# CI 独立锚定：正确摘要 → 真实 FAIL；错误摘要 → 阻断
r_ci_ok = run_design_tests(spec, moved_ir, baseline=bl, expected_baseline_sha256=bl["semantic_sha256"])
r_ci_bad = run_design_tests(spec, moved_ir, baseline=bl, expected_baseline_sha256="0" * 64)
results["ci_expected_sha_correct"] = {"overall": r_ci_ok["overall_status"], "exit": r_ci_ok["exit_code"]}
results["ci_expected_sha_wrong"] = {"overall": r_ci_bad["overall_status"], "exit": r_ci_bad["exit_code"],
                                    "blocked": r_ci_bad["overall_status"] != "PASS" and r_ci_bad["exit_code"] != 0}

(OUT / "repro-results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(results, ensure_ascii=False, indent=2))
