"""从署名 MIT fixture（tests/fixtures/typec-breath-led）派生 A/B/C/D/control 变体。

供测试与实验脚本共用，在临时目录构建，不 vendor 完整第三方工程副本进仓库。
A 原始 5.1k；B 仅 PCB 改 10k；C sch+pcb 改 10k（采购身份不变）；D 同步正确 C25804/0603WAF1002T5E；control 复制 A。
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "typec-breath-led"
REAL_10K = {"value": "10kΩ", "manufacturer_part": "0603WAF1002T5E", "supplier_part": "C25804"}


def _set_attr(file: Path, parent_id: str, key: str, value: str):
    lines = file.read_text(encoding="utf-8").splitlines(keepends=True)
    for i, line in enumerate(lines):
        if '"type":"ATTR"' in line and f'"parentId":"{parent_id}"' in line and f'"key":"{key}"' in line:
            head, _, rest = line.partition("||")
            ds, sep, tail = rest.rpartition("|")
            d = json.loads(ds); d["value"] = value
            lines[i] = head + "||" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + sep + tail
            file.write_text("".join(lines), encoding="utf-8")
            return
    raise ValueError(f"ATTR not found: {parent_id} {key}")


def _ids(proj: Path):
    from eprj3_doctor.project_parser import parse_eprj3_project
    ir = parse_eprj3_project(proj).to_dict()
    sch = next(c["id"] for c in ir["schematics"]["components"] if c.get("designator") == "R1")
    pcb = next(c["id"] for c in ir["pcb"]["components"] if c.get("designator") == "R1")
    return sch, pcb


def _files(proj: Path):
    return proj / "sch" / "Schematic1" / "P1.esch2", proj / "pcb" / "PCB1.epcb2"


def build_variants(dest: Path) -> dict:
    """在 dest 下构建 A/B/C/D/control，返回 {name: path}。"""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    variants = {}
    for name in ("A", "B", "C", "D", "control"):
        d = dest / name
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(FIXTURE, d)
        variants[name] = d
    sch_a, pcb_a = _ids(variants["A"])
    # B：仅 PCB Value→10kΩ
    _, pcb_b = _ids(variants["B"])
    _set_attr(_files(variants["B"])[1], pcb_b, "Value", "10kΩ")
    # C：sch+pcb Value→10kΩ（采购身份不变）
    sch_c, pcb_c = _ids(variants["C"])
    _set_attr(_files(variants["C"])[0], sch_c, "Value", "10kΩ")
    _set_attr(_files(variants["C"])[1], pcb_c, "Value", "10kΩ")
    # D：sch+pcb Value+采购身份同步到真实 10k 物料
    sch_d, pcb_d = _ids(variants["D"])
    for f, pid in [(_files(variants["D"])[0], sch_d), (_files(variants["D"])[1], pcb_d)]:
        _set_attr(f, pid, "Value", REAL_10K["value"])
        _set_attr(f, pid, "Manufacturer Part", REAL_10K["manufacturer_part"])
        _set_attr(f, pid, "Supplier Part", REAL_10K["supplier_part"])
    return variants


def frozen_spec(snapshot_path: str, snapshot_sha: str, baseline_sha: str) -> dict:
    return {"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "J1 位置保持不变", "assert": "position_unchanged", "target": {"designator": "J1"}, "tolerance_mm": 0.05},
        {"id": "T002", "name": "R1 原理图与PCB标称值一致", "assert": "sch_pcb_value_consistent", "target": {"designator": "R1"}},
        {"id": "T003", "name": "R1 整个工程改为10k", "assert": "component_value_equals", "target": {"designator": "R1"},
         "expected_value": "10k", "scope": "both", "context_category": "resistance"},
        {"id": "T004", "name": "U1 封装不变", "assert": "footprint_unchanged", "target": {"designator": "U1"}},
        {"id": "T005", "name": "禁止删除器件", "assert": "no_unexpected_deletions"},
        {"id": "T006", "name": "R1 采购身份跨文档一致", "assert": "procurement_identity_consistent", "target": {"designator": "R1"}},
        {"id": "T007", "name": "R1 权威物料规格与设计一致", "assert": "procurement_spec_matches_design",
         "target": {"designator": "R1"}, "material_snapshot": snapshot_path, "expected_snapshot_sha256": snapshot_sha},
    ], "baseline": {"file": "baseline.json", "sha256": baseline_sha}}