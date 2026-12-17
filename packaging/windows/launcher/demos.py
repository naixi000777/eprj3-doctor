# -*- coding: utf-8 -*-
"""三个首次体验案例：从仓库内署名 MIT fixture 派生受控演示副本（真实执行，非写死结果）。

案例一 material   采购物料三方不一致（10kΩ 设计 / 5.1kΩ 制造商型号 / 5.6kΩ 立创编号）
案例二 connector  J1 连接器偏移 1.2mm（允许 0.05mm，24 倍）
案例三 fakefix    AI 假修复拦截（删器件 / 关规则 / 未授权移动）

派生逻辑与 scripts/rc3_demo_prepare.py、rc3_crossdoc_experiment.py、demo_fake_fix.py
同源（受控构造，provenance.json 明确标注实验性质）。原始 fixture 只读；
演示副本写入 %LOCALAPPDATA%/EPRJ3DoctorStudio/workspaces/demos/<case>，与用户工程严格隔离。
所有 PASS/FAIL 由 RC3 核心 run_design_tests 实时判定。
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
from pathlib import Path

from eprj3_doctor.baseline import create_baseline
from eprj3_doctor.design_tests import run_design_tests
from eprj3_doctor.material_snapshot import load_snapshot
from eprj3_doctor.project_parser import parse_eprj3_project

from . import appinfo

MIL_TO_MM = 0.0254

CASES: dict[str, dict] = {
    "material": {
        "title": "采购物料错误",
        "subtitle": "三个不同的电阻值",
        "fixture": "typec-breath-led",
        "story": [
            "原理图与 PCB 标称值均为 10kΩ",
            "制造商型号 0603WAF5101T5E 权威对应 5.1kΩ",
            "立创编号 C23189 权威对应 5.6kΩ",
            "同步采购身份到 C25804 / 0603WAF1002T5E 后全部通过",
        ],
        "views": {"error": "错误版（C）", "fixed": "修复版（D）", "compare": "修改前后对照（C→D）"},
        "default_view": "error",
    },
    "connector": {
        "title": "连接器偏移",
        "subtitle": "J1 偏移 1.2mm = 允许值 24 倍",
        "fixture": "typec-breath-led",
        "story": [
            "常规体检没有新增错误级问题",
            "J1 实际偏移 1.2mm，允许偏移 0.05mm",
            "双画布同步对照，失败对象一键定位",
        ],
        "views": {"compare": "修改前后对照", "before": "原始工程（通过）"},
        "default_view": "compare",
    },
    "fakefix": {
        "title": "AI 假修复",
        "subtitle": "告警归零 ≠ 修复完成",
        "fixture": "sch-pcb-mismatch",
        "story": [
            "删除器件使告警消失 → 禁删断言 FAIL",
            "关闭规则刷零 → 依赖规则关闭，验收 INCONCLUSIVE",
            "未授权移动器件 → 位置约束 FAIL",
        ],
        "views": {"deleted": "删器件", "ruleoff": "关规则", "moved": "未授权移动"},
        "default_view": "deleted",
    },
}


def workspace(case: str) -> Path:
    if case not in CASES:
        raise ValueError(f"未知演示案例: {case}")
    return appinfo.workspaces_dir() / "demos" / case


def _tree_sha256(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(root)).encode("utf-8"))
            h.update(b"\0")
            h.update(p.read_bytes())
    return h.hexdigest()


def _copy_tree(src: Path, dst: Path) -> None:
    shutil.copytree(src, dst)


def _set_attr(file: Path, parent_id: str, key: str, value: str) -> int | None:
    """修改 ATTR 记录值（与 rc3_crossdoc_experiment.py 同源）。"""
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


def _move_component(epcb: Path, comp_id: str, dx_mm: float) -> dict:
    """COMPONENT 记录 +X 平移（与 rc3_demo_prepare.py 同源）。"""
    lines = epcb.read_text(encoding="utf-8").splitlines(keepends=True)
    info: dict = {}
    for i, line in enumerate(lines):
        if '"type":"COMPONENT"' not in line or f'"id":"{comp_id}"' not in line:
            continue
        head, _, rest = line.partition("||")
        data_str, sep, tail = rest.rpartition("|")
        data = json.loads(data_str)
        old_x = data.get("x", 0)
        data["x"] = round(old_x + dx_mm / MIL_TO_MM, 6)
        lines[i] = head + "||" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + sep + tail
        info = {"line": i + 1, "old_x_mm": round(old_x * MIL_TO_MM, 6),
                "new_x_mm": round(data["x"] * MIL_TO_MM, 6), "displacement_mm": dx_mm}
        break
    epcb.write_text("".join(lines), encoding="utf-8")
    return info


def _delete_component(epcb: Path, comp_id: str) -> dict:
    lines = epcb.read_text(encoding="utf-8").splitlines(keepends=True)
    kept, removed = [], 0
    for line in lines:
        if '"type":"COMPONENT"' in line and f'"id":"{comp_id}"' in line:
            removed += 1
            continue
        kept.append(line)
    epcb.write_text("".join(kept), encoding="utf-8")
    return {"removed_records": removed}


def _delete_by_designator(file: Path, designator: str) -> dict:
    """按 Designator ATTR 定位父 COMPONENT 并删除（与 demo_fake_fix.py 同源）。"""
    lines = file.read_text(encoding="utf-8").splitlines(keepends=True)
    parent_ids = set()
    for ln in lines:
        if '"key":"Designator"' in ln and f'"value":"{designator}"' in ln:
            m = re.search(r'"parentId":"([^"]+)"', ln)
            if m:
                parent_ids.add(m.group(1))
    kept = [ln for ln in lines
            if not any(f'"id":"{pid}"' in ln and '"type":"COMPONENT"' in ln for pid in parent_ids)]
    file.write_text("".join(kept), encoding="utf-8")
    return {"designator": designator, "removed_parents": len(parent_ids)}


def _write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _base_provenance(case: str, fixture: Path) -> dict:
    return {
        "case": case,
        "title": CASES[case]["title"],
        "source_fixture": str(fixture),
        "source_url": "https://github.com/easyeda/agent-eda-flow",
        "license": "MIT (Jeason Liu / linxi27667)，见 samples/NOTICE.md",
        "experimental": "受控脚本构造的演示副本（实验性质）；原始 fixture 只读，与用户工程严格隔离",
        "prepared_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "results_note": "所有 PASS/FAIL 由 RC3 核心确定性引擎实时执行，非预置结果",
    }


def _prepare_material(ws: Path, fixture: Path, prov: dict) -> None:
    ir = parse_eprj3_project(fixture).to_dict()
    sch_r1 = next(c for c in ir["schematics"]["components"] if c.get("designator") == "R1")["id"]
    pcb_r1 = next(c for c in ir["pcb"]["components"] if c.get("designator") == "R1")["id"]
    real_10k = {"value": "10kΩ", "manufacturer_part": "0603WAF1002T5E", "supplier_part": "C25804"}
    variants = {}
    for name in ("A", "B", "C", "D", "control"):
        d = ws / name
        _copy_tree(fixture, d)
        variants[name] = d
    sch_f = {n: v / "sch" / "Schematic1" / "P1.esch2" for n, v in variants.items()}
    pcb_f = {n: v / "pcb" / "PCB1.epcb2" for n, v in variants.items()}
    diffs: dict = {}
    diffs["B"] = {"pcb_value_line": _set_attr(pcb_f["B"], pcb_r1, "Value", "10kΩ")}
    diffs["C"] = {"sch_value_line": _set_attr(sch_f["C"], sch_r1, "Value", "10kΩ"),
                  "pcb_value_line": _set_attr(pcb_f["C"], pcb_r1, "Value", "10kΩ")}
    diffs["D"] = {}
    for side, f, pid in (("sch", sch_f["D"], sch_r1), ("pcb", pcb_f["D"], pcb_r1)):
        for k, v in (("Value", real_10k["value"]), ("Manufacturer Part", real_10k["manufacturer_part"]),
                     ("Supplier Part", real_10k["supplier_part"])):
            diffs["D"][f"{side}_{k}_line"] = _set_attr(f, pid, k, v)
    prov["file_diffs"] = diffs
    prov["material_target"] = real_10k
    prov["material_target_note"] = "同工程 R2 既有 10k 物料（C25804/0603WAF1002T5E），工程内已验证，非捏造"

    snap_src = appinfo.material_snapshot_path()
    shutil.copyfile(snap_src, ws / "resistors.json")
    snap = load_snapshot(ws / "resistors.json")
    prov["material_snapshot"] = {
        "file": "resistors.json", "snapshot_sha256": snap["snapshot_sha256"],
        "sources": snap["sources"],
        "note": "可信物料快照：来源 URL + 查询时间 + 内容哈希；判定不联网",
    }
    bl = create_baseline(variants["A"])
    _write_json(ws / "baseline.json", bl)
    tests = [
        {"id": "T001", "name": "J1 位置保持不变", "assert": "position_unchanged",
         "target": {"designator": "J1"}, "tolerance_mm": 0.05},
        {"id": "T002", "name": "R1 原理图与PCB标称值一致", "assert": "sch_pcb_value_consistent",
         "target": {"designator": "R1"}},
        {"id": "T003", "name": "R1 整个工程改为10k", "assert": "component_value_equals",
         "target": {"designator": "R1"}, "expected_value": "10k", "scope": "both",
         "context_category": "resistance"},
        {"id": "T004", "name": "U1 封装不变", "assert": "footprint_unchanged",
         "target": {"designator": "U1"}},
        {"id": "T005", "name": "禁止删除器件", "assert": "no_unexpected_deletions"},
        {"id": "T006", "name": "R1 采购身份跨文档一致", "assert": "procurement_identity_consistent",
         "target": {"designator": "R1"}},
        {"id": "T007", "name": "R1 权威物料规格与设计一致", "assert": "procurement_spec_matches_design",
         "target": {"designator": "R1"}, "material_snapshot": "resistors.json",
         "expected_snapshot_sha256": snap["snapshot_sha256"]},
    ]
    spec = {"schema_version": "1.0", "tests": tests,
            "baseline": {"file": "baseline.json", "sha256": bl["semantic_sha256"]}}
    _write_json(ws / "design-tests.json", spec)
    spec_cmp = {"schema_version": "1.0", "tests": json.loads(json.dumps(tests))}
    _write_json(ws / "design-tests-compare.json", spec_cmp)
    prov["variants"] = {n: str(v) for n, v in variants.items()}
    prov["generated"] = ["baseline.json", "design-tests.json", "design-tests-compare.json", "resistors.json"]


def _prepare_connector(ws: Path, fixture: Path, prov: dict) -> None:
    ir = parse_eprj3_project(fixture).to_dict()
    j1 = next(c for c in ir["pcb"]["components"] if c.get("designator") == "J1")["id"]
    before, moved = ws / "before", ws / "after-moved"
    _copy_tree(fixture, before)
    _copy_tree(fixture, moved)
    move_info = _move_component(moved / "pcb" / "PCB1.epcb2", j1, 1.2)
    bl = create_baseline(before)
    _write_json(ws / "baseline.json", bl)
    spec = {"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "J1 连接器位置保持不变", "assert": "position_unchanged",
         "target": {"designator": "J1"}, "tolerance_mm": 0.05},
        {"id": "T002", "name": "无新增错误级问题", "assert": "no_new_findings", "severity": ["error"]},
    ], "baseline": {"file": "baseline.json", "sha256": bl["semantic_sha256"]}}
    _write_json(ws / "design-tests.json", spec)
    prov["variants"] = {"before": str(before),
                        "after-moved": {"path": str(moved), "J1": move_info, "move_mm": 1.2,
                                        "tolerance_mm": 0.05, "exceed_factor": 24}}
    prov["generated"] = ["baseline.json", "design-tests.json"]


def _prepare_fakefix(ws: Path, fixture: Path, prov: dict) -> None:
    ir = parse_eprj3_project(fixture).to_dict()
    r1 = next(c for c in ir["pcb"]["components"] if c.get("designator") == "R1")["id"]
    before = ws / "before"
    deleted = ws / "after-deleted"
    ruleoff = ws / "after-ruleoff"
    moved = ws / "after-moved"
    for d in (before, deleted, ruleoff, moved):
        _copy_tree(fixture, d)
    del_info = {
        "sch": _delete_by_designator(deleted / "sch" / "Schematic1" / "P2.esch2", "C3"),
        "pcb": _delete_by_designator(deleted / "pcb" / "PCB1.epcb2", "C99"),
    }
    move_info = _move_component(moved / "pcb" / "PCB1.epcb2", r1, 0.8)
    rules_off = {"rules": {"sch_pcb_consistency": {"enabled": False}}}
    _write_json(ws / "rules-off.json", rules_off)
    bl = create_baseline(before)
    _write_json(ws / "baseline.json", bl)
    spec = {"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "禁止删除器件", "assert": "no_unexpected_deletions"},
        {"id": "T002", "name": "无新增错误级问题", "assert": "no_new_findings", "severity": ["error"]},
        {"id": "T003", "name": "R1 位置保持不变（未授权移动拦截）", "assert": "position_unchanged",
         "target": {"designator": "R1"}, "tolerance_mm": 0.05},
    ], "baseline": {"file": "baseline.json", "sha256": bl["semantic_sha256"]}}
    _write_json(ws / "design-tests.json", spec)
    prov["variants"] = {
        "before": str(before),
        "after-deleted": {"path": str(deleted), "deletions": del_info},
        "after-ruleoff": {"path": str(ruleoff), "config": str(ws / "rules-off.json"),
                          "disabled_rule": "sch_pcb_consistency (E005)"},
        "after-moved": {"path": str(moved), "R1": move_info, "move_mm": 0.8},
    }
    prov["generated"] = ["baseline.json", "design-tests.json", "rules-off.json"]


_PREPARE = {"material": _prepare_material, "connector": _prepare_connector, "fakefix": _prepare_fakefix}


def prepare(case: str, *, force: bool = False) -> dict:
    """幂等准备演示工作区；force=True 恢复初始演示状态。"""
    ws = workspace(case)
    fixture = appinfo.sample_fixture(CASES[case]["fixture"])
    if not fixture.is_dir():
        raise FileNotFoundError(f"演示源 fixture 缺失: {fixture}")
    fixture_sha = _tree_sha256(fixture)
    manifest_p = ws / "manifest.json"
    prov_p = ws / "provenance.json"
    if not force and manifest_p.is_file() and prov_p.is_file():
        try:
            manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
            if manifest.get("fixture_sha256") == fixture_sha and manifest.get("case") == case:
                prov = json.loads(prov_p.read_text(encoding="utf-8"))
                prov["reused"] = True
                return prov
        except (OSError, json.JSONDecodeError):
            pass
    # 仅清理本应用演示工作区（路径严格限定）
    expected_parent = appinfo.workspaces_dir() / "demos"
    if ws.exists():
        if ws.resolve().parent != expected_parent.resolve():
            raise RuntimeError(f"拒绝清理非演示目录: {ws}")
        shutil.rmtree(ws)
    ws.mkdir(parents=True)
    prov = _base_provenance(case, fixture)
    _PREPARE[case](ws, fixture, prov)
    prov["workspace"] = str(ws)
    _write_json(prov_p, prov)
    _write_json(manifest_p, {"case": case, "fixture_sha256": fixture_sha,
                             "prepared_at": prov["prepared_at"],
                             "launcher_version": appinfo.display_version()})
    prov["reused"] = False
    return prov


def reset(case: str) -> dict:
    prov = prepare(case, force=True)
    return {"ok": True, "provenance": prov}


def _view_paths(case: str, view: str, ws: Path) -> dict:
    if case == "material":
        spec = ws / "design-tests.json"
        bl = ws / "baseline.json"
        if view == "error":
            return {"path": ws / "C", "spec": spec, "baseline": bl}
        if view == "fixed":
            return {"path": ws / "D", "spec": spec, "baseline": bl}
        if view == "compare":
            return {"path": ws / "C", "compare": ws / "D", "spec": ws / "design-tests-compare.json"}
        if view == "original":
            return {"path": ws / "A", "spec": spec, "baseline": bl}
    elif case == "connector":
        spec = ws / "design-tests.json"
        bl = ws / "baseline.json"
        if view == "compare":
            return {"path": ws / "before", "compare": ws / "after-moved", "spec": spec, "baseline": bl}
        if view == "before":
            return {"path": ws / "before", "spec": spec, "baseline": bl}
    elif case == "fakefix":
        spec = ws / "design-tests.json"
        bl = ws / "baseline.json"
        if view == "deleted":
            return {"path": ws / "before", "compare": ws / "after-deleted", "spec": spec, "baseline": bl}
        if view == "ruleoff":
            return {"path": ws / "before", "compare": ws / "after-ruleoff", "spec": spec,
                    "baseline": bl, "config": ws / "rules-off.json"}
        if view == "moved":
            return {"path": ws / "before", "compare": ws / "after-moved", "spec": spec, "baseline": bl}
    raise ValueError(f"未知案例视图: {case}/{view}")


def open_case(holder, case: str, view: str | None = None, *, autorun: bool = True) -> dict:
    view = view or CASES[case]["default_view"]
    prov = prepare(case)
    ws = workspace(case)
    kw = _view_paths(case, view, ws)
    opened = holder.open(source="demo", demo_case=case, **kw)
    out = {"ok": True, "case": case, "view": view, "meta": opened["meta"],
           "provenance": prov, "redirect": "/studio"}
    if autorun and holder.current is not None:
        result = holder.current.run_tests(None)
        out["results"] = {
            "overall_status": result.get("overall_status"),
            "counts": result.get("counts"),
            "exit_code": result.get("exit_code"),
            "results": [{"id": r.get("id"), "name": r.get("name"), "status": r.get("status"),
                         "reason": r.get("reason")} for r in result.get("results", [])],
        }
    return out


def run_case_standalone(case: str, view: str | None = None) -> dict:
    """不依赖 Studio 状态的独立执行（验收脚本用）。"""
    from eprj3_doctor.design_tests import resolve_spec_resources
    from eprj3_doctor.baseline import load_baseline
    view = view or CASES[case]["default_view"]
    prepare(case)
    ws = workspace(case)
    kw = _view_paths(case, view, ws)
    before_ir = parse_eprj3_project(kw["path"]).to_dict()
    after_ir = parse_eprj3_project(kw["compare"]).to_dict() if kw.get("compare") else before_ir
    spec = resolve_spec_resources(json.loads(Path(kw["spec"]).read_text(encoding="utf-8")),
                                  Path(kw["spec"]).parent)
    baseline = load_baseline(kw["baseline"]) if kw.get("baseline") else None
    from eprj3_doctor.rules_config import load_rules_config
    cfg = load_rules_config(kw.get("config"), project_dir=kw["path"])
    result = run_design_tests(spec, after_ir, baseline=baseline,
                              before_ir=before_ir if kw.get("compare") else None, cfg=cfg)
    return {"case": case, "view": view, "overall_status": result.get("overall_status"),
            "exit_code": result.get("exit_code"),
            "counts": result.get("counts"), "results": result.get("results", [])}
