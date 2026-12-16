#!/usr/bin/env python3
"""P0-1/P0-2 真实工程级反例：D 副本 R1→10kF（量纲）/ C1→100pF（小容量）。

用法：python scripts/rc3_p0_repro.py <before|after>
构建反例工程→运行真实 CLI→归档输出到 evidence/p0-rectification/<phase>/。
before 阶段同时复现原始 math.isclose 公式的错误 PASS（如实记录整改前行为）。
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CLI = REPO / ".venv" / "Scripts" / "eprj3-doctor.exe"
D = REPO / "docs" / "rc3" / "evidence" / "crossdoc-abcd-experiment" / "D"
FROZEN = REPO / "docs" / "rc3" / "evidence" / "crossdoc-abcd-experiment" / "design-tests-frozen.json"
BASELINE = REPO / "docs" / "rc3" / "evidence" / "crossdoc-abcd-experiment" / "baseline.json"
PHASE = sys.argv[1] if len(sys.argv) > 1 else "before"
OUT = REPO / "docs" / "rc3" / "evidence" / "p0-rectification" / PHASE
OUT.mkdir(parents=True, exist_ok=True)
WORK = OUT / "projects"


def set_value(proj: Path, desig: str, value: str):
    """改 sch + pcb 中 desig 的 Value ATTR。"""
    from eprj3_doctor.project_parser import parse_eprj3_project
    ir = parse_eprj3_project(proj).to_dict()
    sch_id = next(c["id"] for c in ir["schematics"]["components"] if c.get("designator") == desig)
    pcb_id = next(c["id"] for c in ir["pcb"]["components"] if c.get("designator") == desig)
    for f, pid in [(proj / "sch" / "Schematic1" / "P1.esch2", sch_id), (proj / "pcb" / "PCB1.epcb2", pcb_id)]:
        lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
        for i, line in enumerate(lines):
            if '"type":"ATTR"' in line and f'"parentId":"{pid}"' in line and '"key":"Value"' in line:
                head, _, rest = line.partition("||")
                ds, sep, tail = rest.rpartition("|")
                d = json.loads(ds); d["value"] = value
                lines[i] = head + "||" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + sep + tail
                f.write_text("".join(lines), encoding="utf-8")
                break


def run_cli(*args):
    p = subprocess.run([str(CLI), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    return p.returncode, p.stdout, p.stderr


def main():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    # 自包含：从署名 MIT fixture 派生 D（不依赖 evidence 内完整副本）
    sys.path.insert(0, str(REPO / "tests"))
    from abcd_fixture import build_variants
    d_src = build_variants(WORK / "_variants")["D"]
    d_10kf = WORK / "D_R1_10kF"
    d_100pf = WORK / "D_C1_100pF"
    shutil.copytree(d_src, d_10kf)
    shutil.copytree(d_src, d_100pf)
    set_value(d_10kf, "R1", "10kF")
    set_value(d_100pf, "C1", "100pF")
    results = {}

    # P0-1：冻结 7 条规格验收 D_R1_10kF（10kF 不应通过 10kΩ 电阻规格）
    code, out, err = run_cli("test", str(d_10kf), "--spec", str(FROZEN), "--baseline", str(BASELINE), "-f", "json")
    (OUT / "p01_frozen_10kF.json").write_text(out, encoding="utf-8")
    try:
        j = json.loads(out)
        results["p01_10kF"] = {"exit": code, "overall": j.get("overall_status"),
                               "per_test": {t["id"]: t["status"] for t in j.get("results", [])}}
    except Exception:
        results["p01_10kF"] = {"exit": code, "raw": out[:300]}

    # P0-2：component_value_equals C1 470pF scope=both（100pF 不应 PASS）
    spec_c = {"schema_version": "1.0", "tests": [
        {"id": "C", "assert": "component_value_equals", "target": {"designator": "C1"},
         "scope": "both", "expected_value": "470pF"}]}
    spec_path = OUT / "spec_c1_470pF.json"
    spec_path.write_text(json.dumps(spec_c, ensure_ascii=False, indent=2), encoding="utf-8")
    code, out, err = run_cli("test", str(d_100pf), "--spec", str(spec_path), "-f", "json")
    (OUT / "p02_c1_100pF_vs_470pF.json").write_text(out, encoding="utf-8")
    try:
        j = json.loads(out)
        results["p02_100pF_vs_470pF"] = {"exit": code, "overall": j.get("overall_status"),
                                         "per_test": {t["id"]: {"status": t["status"], "reason": t["reason"]} for t in j.get("results", [])}}
    except Exception:
        results["p02_100pF_vs_470pF"] = {"exit": code, "raw": out[:300]}

    # before 阶段：复现原始 math.isclose 公式的错误 PASS（如实记录整改前比较逻辑）
    if PHASE == "before":
        import math
        from eprj3_doctor.design_tests import parse_component_value
        v100, _, _ = parse_component_value("100pF")
        v470, _, _ = parse_component_value("470pF")
        v10kf, c10kf, _ = parse_component_value("10kF")
        v10k, c10k, _ = parse_component_value("10k")
        results["original_formula_bug"] = {
            "isclose_100pF_470pF": math.isclose(v100, v470, rel_tol=1e-9, abs_tol=1e-9),
            "abs_tol_1e-9_F_in_pF": 1e-9 / 1e-12,
            "isclose_10kF_10k_numeric": math.isclose(v10kf, v10k, rel_tol=1e-9, abs_tol=1e-9),
            "category_10kF": c10kf, "category_10k": c10k,
            "note": "整改前 math.isclose(rel_tol=1e-9,abs_tol=1e-9)：abs_tol=1e-9F=1000pF 吞没小容量差异；量纲被丢弃",
        }

    (OUT / "repro-results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
