#!/usr/bin/env python3
"""P1 分阶段性能剖析：旗舰四层板（295器件/2855走线）解析/规则/覆盖/Diff/验收耗时。"""
import json
import os
import time
from pathlib import Path

from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config
from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.fix_contract import semantic_diff, verify_fix
from eprj3_doctor.baseline import build_semantic_snapshot
from eprj3_doctor.design_tests import run_design_tests, generate_candidate_tests

BOARD = Path(os.environ.get("EPRJ3_FLAGSHIP_BOARD", "../rc3-demo-flagship/before"))
AFTER = Path(os.environ.get("EPRJ3_FLAGSHIP_AFTER", "../rc3-demo-flagship/after-moved"))


def timed(label, fn):
    t = time.perf_counter()
    r = fn()
    dt = (time.perf_counter() - t) * 1000
    print(f"{label:32s} {dt:8.1f} ms")
    return r, dt


def main():
    timings = {}
    cfg = load_rules_config()
    ir, timings["parse"] = timed("parse_eprj3_project", lambda: parse_eprj3_project(BOARD).to_dict())
    rep, timings["run_rules"] = timed("run_rules", lambda: run_rules(ir, cfg))
    cov, timings["build_coverage"] = timed("build_coverage", lambda: build_coverage(ir, cfg, rep))
    snap, timings["semantic_snapshot"] = timed("build_semantic_snapshot", lambda: build_semantic_snapshot(ir, cfg, rep, cov))
    ir2, timings["parse_after"] = timed("parse_after", lambda: parse_eprj3_project(AFTER).to_dict())
    rep2, _ = timed("run_rules_after", lambda: run_rules(ir2, cfg))
    cov2, _ = timed("build_coverage_after", lambda: build_coverage(ir2, cfg, rep2))
    sd, timings["semantic_diff"] = timed("semantic_diff", lambda: semantic_diff(ir, ir2))
    vf, timings["verify_fix"] = timed("verify_fix", lambda: verify_fix(rep, rep2, before_ir=ir, after_ir=ir2))
    spec = generate_candidate_tests(ir, designators=["J1"], locks=["position", "no_delete"])
    r, timings["run_design_tests"] = timed("run_design_tests", lambda: run_design_tests(spec, ir2, before_ir=ir))
    # 重复验收（缓存潜力）
    r2, timings["run_design_tests_repeat"] = timed("run_design_tests_repeat", lambda: run_design_tests(spec, ir2, before_ir=ir))
    total_first = timings["parse"] + timings["run_rules"] + timings["build_coverage"] + timings["semantic_snapshot"]
    print(f"\n首次核心计算合计 ≈ {total_first:.0f} ms")
    print(f"IR JSON 大小 ≈ {len(json.dumps(ir, ensure_ascii=False))/1e6:.2f} MB")
    out = Path(__file__).resolve().parents[1] / "docs" / "rc3" / "evidence" / "perf-profile.json"
    out.write_text(json.dumps({"board": "prompt-badge-4layer", "timings_ms": timings,
                               "ir_mb": round(len(json.dumps(ir, ensure_ascii=False))/1e6, 2)}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved", out)


if __name__ == "__main__":
    main()
