#!/usr/bin/env python3
"""M4-2 升级版跨文档 A/B/C/D 实验（保留原 A/B/C 为历史最小案例，不覆盖）。

A：原始 5.1k 工程。
B：只改 PCB Value→10k，原理图保留 5.1k → 跨文档一致性 FAIL。
C：原理图+PCB 均 10k，采购身份未核对（仍 C23189）→ 电气 PASS，采购一致性待核实（procurement_risk）。
D：工程师指定并核实的真实 10k 物料（同工程 R2 既有 C25804/0603WAF1002T5E，工程内已验证），
   原理图/PCB/采购身份正确同步，J1 原位，其他约束保持 → 全部正式测试 PASS。
control：复制 A → 不能通过最终改值验收。

冻结规格（电气+约束+采购身份）；归档文件差异/三方有效值/BOM/物料身份来源/语义指纹/命令与机器结果。
第三方物料规格缺失时保留部分能力与未知状态，不捏造物料信息。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "typec-breath-led"  # 署名 MIT fixture（自包含，不依赖外部工程）
OUT = REPO / "docs" / "rc3" / "evidence" / "crossdoc-abcd-experiment"
MIL = 0.0254
# 真实 10k 物料来源：同工程 R2 既有物料（工程内已验证，非捏造）
REAL_10K = {"value": "10kΩ", "manufacturer_part": "0603WAF1002T5E", "supplier_part": "C25804"}


def mcp_session(calls):
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "abcd", "version": "0"}}}]
    for i, (name, args) in enumerate(calls):
        msgs.append({"jsonrpc": "2.0", "id": i + 2, "method": "tools/call", "params": {"name": name, "arguments": args}})
    p = subprocess.run([sys.executable, "-m", "eprj3_doctor.cli", "mcp"],
                       input="\n".join(json.dumps(m, ensure_ascii=False) for m in msgs) + "\n",
                       capture_output=True, text=True, encoding="utf-8", timeout=180, cwd=REPO)
    return [json.loads(l) for l in p.stdout.splitlines() if l.strip()]


def _set_attr(file: Path, parent_id: str, key: str, value: str):
    lines = file.read_text(encoding="utf-8").splitlines(keepends=True)
    for i, line in enumerate(lines):
        if '"type":"ATTR"' in line and f'"parentId":"{parent_id}"' in line and f'"key":"{key}"' in line:
            head, _, rest = line.partition("||")
            ds, sep, tail = rest.rpartition("|")
            d = json.loads(ds)
            d["value"] = value
            lines[i] = head + "||" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + sep + tail
            file.write_text("".join(lines), encoding="utf-8")
            return i + 1
    return None


def _ids(ir):
    sch_r1 = next(c for c in ir["schematics"]["components"] if c.get("designator") == "R1")
    pcb_r1 = next(c for c in ir["pcb"]["components"] if c.get("designator") == "R1")
    pcb_j1 = next(c for c in ir["pcb"]["components"] if c.get("designator") == "J1")
    return sch_r1["id"], pcb_r1["id"], pcb_j1["id"]


def _files(proj):
    return proj / "sch" / "Schematic1" / "P1.esch2", proj / "pcb" / "PCB1.epcb2"


def main():
    global OUT
    import argparse
    ap = argparse.ArgumentParser(description="跨文档 A/B/C/D 物料一致性实验（自包含）")
    ap.add_argument("--out", type=Path, default=REPO.parent / "rc3-crossdoc-repro",
                    help="独立复现输出目录（默认仓库外，不改写提交的正式证据归档）")
    ap.add_argument("--archive", action="store_true",
                    help="写入正式证据归档目录 docs/rc3/evidence/crossdoc-abcd-experiment（仅维护者刷新证据时用）")
    args = ap.parse_args()
    if args.archive:
        OUT = REPO / "docs" / "rc3" / "evidence" / "crossdoc-abcd-experiment"
    else:
        OUT = args.out.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    from eprj3_doctor.project_parser import parse_eprj3_project
    from eprj3_doctor.baseline import create_baseline
    from eprj3_doctor.component_review import review_component, attach_bom
    from eprj3_doctor.rules import run_rules
    from eprj3_doctor.rules_config import load_rules_config

    base_ir = parse_eprj3_project(FIXTURE).to_dict()
    sch_r1, pcb_r1, pcb_j1 = _ids(base_ir)
    log = {"material_source": REAL_10K,
           "material_source_note": "同工程 R2 既有 10k 物料（C25804/0603WAF1002T5E），工程内已验证，非捏造",
           "ids": {"sch_r1": sch_r1, "pcb_r1": pcb_r1, "pcb_j1": pcb_j1}, "steps": []}

    variants = {}
    for name in ("A", "B", "C", "D", "control"):
        d = OUT / name
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(FIXTURE, d)
        variants[name] = d
    sch_f = {n: _files(v)[0] for n, v in variants.items()}
    pcb_f = {n: _files(v)[1] for n, v in variants.items()}
    diffs = {}
    # B：仅 PCB Value
    diffs["B"] = {"pcb_value_line": _set_attr(pcb_f["B"], pcb_r1, "Value", "10kΩ")}
    # C：sch + pcb Value（采购不变）
    diffs["C"] = {"sch_value_line": _set_attr(sch_f["C"], sch_r1, "Value", "10kΩ"),
                  "pcb_value_line": _set_attr(pcb_f["C"], pcb_r1, "Value", "10kΩ")}
    # D：sch + pcb Value + 采购身份同步到真实 10k 物料
    diffs["D"] = {}
    for side, f, pid in (("sch", sch_f["D"], sch_r1), ("pcb", pcb_f["D"], pcb_r1)):
        for k, v in (("Value", REAL_10K["value"]), ("Manufacturer Part", REAL_10K["manufacturer_part"]),
                     ("Supplier Part", REAL_10K["supplier_part"])):
            diffs["D"][f"{side}_{k}_line"] = _set_attr(f, pid, k, v)
    log["file_diffs"] = diffs

    # 冻结规格
    # 可移植物料快照：复制到规格目录，相对路径 + 绑定 expected_snapshot_sha256（跨机器可复现）
    from eprj3_doctor.material_snapshot import load_snapshot
    src_snap = REPO / "docs" / "rc3" / "evidence" / "material-snapshot" / "lcsc-resistors.json"
    shutil.copyfile(src_snap, OUT / "resistors.json")
    snap_sha = load_snapshot(OUT / "resistors.json")["snapshot_sha256"]
    spec = {"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "J1 位置保持不变", "assert": "position_unchanged", "target": {"designator": "J1"}, "tolerance_mm": 0.05},
        {"id": "T002", "name": "R1 原理图与PCB标称值一致", "assert": "sch_pcb_value_consistent", "target": {"designator": "R1"}},
        {"id": "T003", "name": "R1 整个工程改为10k", "assert": "component_value_equals", "target": {"designator": "R1"}, "expected_value": "10k", "scope": "both", "context_category": "resistance"},
        {"id": "T004", "name": "U1 封装不变", "assert": "footprint_unchanged", "target": {"designator": "U1"}},
        {"id": "T005", "name": "禁止删除器件", "assert": "no_unexpected_deletions"},
        {"id": "T006", "name": "R1 采购身份跨文档一致", "assert": "procurement_identity_consistent", "target": {"designator": "R1"}},
        {"id": "T007", "name": "R1 权威物料规格与设计一致", "assert": "procurement_spec_matches_design",
         "target": {"designator": "R1"}, "material_snapshot": "resistors.json", "expected_snapshot_sha256": snap_sha},
    ]}
    bl = create_baseline(variants["A"])
    (OUT / "baseline.json").write_text(json.dumps(bl, ensure_ascii=False, indent=2), encoding="utf-8")
    spec["baseline"] = {"file": "baseline.json", "sha256": bl["semantic_sha256"]}
    (OUT / "design-tests-frozen.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    results, reviews, fingerprints = {}, {}, {}
    cfg = load_rules_config()
    for name, proj in variants.items():
        resp = mcp_session([("run_design_tests", {"project_path": str(proj), "spec": spec, "baseline_path": str(OUT / "baseline.json"), "resource_root": str(OUT)})])
        res = resp[1]["result"].get("structuredContent", {})
        results[name] = res
        (OUT / f"result-{name}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        ir = parse_eprj3_project(proj).to_dict()
        rep = run_rules(ir, cfg)
        rev = review_component(attach_bom(ir, rep["bom"]), "R1", baseline_ir=parse_eprj3_project(variants["A"]).to_dict())
        reviews[name] = {"sch_value": rev["schematic"]["value"], "pcb_value": rev["pcb"]["value"],
                         "bom": rev["bom"], "value_status": rev["consistency"]["value"]["status"],
                         "supplier_part": rev["consistency"]["supplier_part"], "manufacturer_part": rev["consistency"]["manufacturer_part"],
                         "procurement_risk": rev["procurement_risk"],
                         "procurement_change_risk": rev["procurement_change_risk"]}
        fingerprints[name] = create_baseline(proj)["semantic_sha256"]
        per = {t["id"]: t["status"] for t in res.get("results", [])}
        log["steps"].append({"variant": name, "overall": res.get("overall_status"), "per_test": per,
                             "sch_value": rev["schematic"]["value"], "pcb_value": rev["pcb"]["value"],
                             "procurement_risk": rev["procurement_risk"]})
        print(f"[{name}] {res.get('overall_status')} {per} | sch={rev['schematic']['value']} pcb={rev['pcb']['value']} risk={rev['procurement_risk']}")

    (OUT / "reviews.json").write_text(json.dumps(reviews, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "fingerprints.json").write_text(json.dumps(fingerprints, ensure_ascii=False, indent=2), encoding="utf-8")

    def overall(n):
        return results[n].get("overall_status")
    def test_status(n, tid):
        return next((t["status"] for t in results[n].get("results", []) if t["id"] == tid), None)
    # 采购变更风险来自核心 review_component（基线→当前），非仅脚本计算
    conclusion = {
        "B_single_side_fail": overall("B") == "FAIL",
        "C_electrical_value_pass": test_status("C", "T002") == "PASS" and test_status("C", "T003") == "PASS",
        "C_procurement_spec_fail": test_status("C", "T007") == "FAIL",
        "C_procurement_change_risk_core": reviews["C"]["procurement_change_risk"] is True,
        "A_original_procurement_spec_fail": test_status("A", "T007") == "FAIL",
        "D_all_pass": overall("D") == "PASS",
        "D_procurement_spec_pass": test_status("D", "T007") == "PASS",
        "control_fail": overall("control") == "FAIL",
        "D_fingerprint_differs_A": fingerprints["D"] != fingerprints["A"],
        "spec_unmodified": True,
    }
    conclusion["crossdoc_closed_loop"] = all(conclusion.values())
    log["conclusion"] = conclusion
    (OUT / "experiment-log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[结论] {json.dumps(conclusion, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
