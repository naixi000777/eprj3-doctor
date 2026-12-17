"""RC3 MCP 设计测试只读工具：把硬件自动化测试框架暴露给 AI Agent 宿主。

新增 5 个独立只读工具（与原六工具契约兼容，不改动其语义）：
- inspect_baseline      查看工程基线摘要
- validate_test_spec    校验声明式测试规格
- run_design_tests      对工程执行设计测试
- compare_designs       修改前后语义 Diff + Verified Fix + 设计测试
- explain_test_failure  结构化解释失败测试（确定性，无模型）

全部只读，绝不写盘；工程文本一律按数据解析。复用 mcp_server 的允许根/64MB 护栏。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .baseline import inspect_baseline, load_baseline
from .design_tests import _load_config_for_ir, load_spec_file, loads_spec_json, run_design_tests, validate_spec
from .fix_contract import semantic_diff, verify_fix
from .project_parser import parse_eprj3_project
from .coverage import build_coverage
from .rules import run_rules


def _guard(path_str: Any) -> Path:
    from .mcp_server import _guard_project_path
    return _guard_project_path(path_str)


def _ok(structured: dict[str, Any]) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(structured, ensure_ascii=False)}],
        "isError": False,
        "structuredContent": structured,
    }


def _load_spec(arguments: dict[str, Any]) -> dict[str, Any]:
    spec = arguments.get("spec")
    if isinstance(spec, dict):
        # 宿主可能已用宽松 JSON 解析过请求；这里再做一次严格常量检查，拒绝 NaN/Infinity。
        return loads_spec_json(json.dumps(spec, ensure_ascii=False))
    sp = arguments.get("spec_path")
    if isinstance(sp, str) and sp.strip():
        return load_spec_file(_guard(sp))
    raise ValueError("必须提供 spec（对象）或 spec_path（文件路径）")


def _resource_root(arguments: dict[str, Any]) -> str | None:
    """MCP 内联规格资源根：显式 resource_root 优先，否则 spec_path 所在目录。"""
    rr = arguments.get("resource_root")
    if isinstance(rr, str) and rr.strip():
        return str(_guard(rr))
    sp = arguments.get("spec_path")
    if isinstance(sp, str) and sp.strip():
        return str(_guard(sp).parent)
    return None


def _validate_relative_snapshot_ref(raw: Any) -> str:
    """MCP 物料快照只接受资源根内的相对路径；拒绝绝对/盘符/UNC/设备/..。"""
    if not isinstance(raw, str) or not raw.strip() or "\x00" in raw:
        raise ValueError("material_snapshot 必须是非空相对路径")
    normalized = raw.replace("\\", "/")
    if (normalized.startswith("/") or normalized.startswith("//")
            or (len(normalized) >= 2 and normalized[1] == ":" and normalized[0].isalpha())
            or normalized.startswith("??/")):
        raise ValueError("MCP 物料快照拒绝绝对路径、UNC 或设备路径")
    if any(part == ".." for part in normalized.split("/")):
        raise ValueError("MCP 物料快照拒绝包含 '..' 的路径穿越")
    return raw


def _prepare_spec(arguments: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """加载/规范化 MCP 规格并校验物料快照引用；解析后仍由 load_snapshot(allowed_roots) 再守。"""
    from .design_tests import resolve_spec_resources
    spec = _load_spec(arguments)
    root = _resource_root(arguments)
    tests = spec.get("tests") if isinstance(spec, dict) else None
    refs = [t.get("material_snapshot") for t in (tests or [])
            if isinstance(t, dict) and t.get("material_snapshot") is not None]
    if refs:
        if not isinstance(root, str) or not root:
            raise ValueError("内联规格使用 material_snapshot 时必须显式提供 resource_root")
        for ref in refs:
            _validate_relative_snapshot_ref(ref)
        spec = resolve_spec_resources(spec, root)
    return spec, root


def _load_baseline_for(arguments: dict[str, Any], spec: dict | None) -> dict | None:
    bp = arguments.get("baseline_path")
    if isinstance(bp, str) and bp.strip():
        return load_baseline(_guard(bp))
    if spec:
        b = spec.get("baseline") or {}
        if b.get("file"):
            cand = Path(b["file"])
            if not cand.is_absolute() and arguments.get("spec_path"):
                cand = Path(arguments["spec_path"]).resolve().parent / cand
            if cand.is_file():
                return load_baseline(_guard(str(cand)))
    return None


# ---------------------------------------------------------------------------
# 处理器
# ---------------------------------------------------------------------------

def _tool_inspect_baseline(arguments: dict[str, Any]) -> dict[str, Any]:
    return _ok(inspect_baseline(_guard(arguments["baseline_path"])))


def _tool_validate_test_spec(arguments: dict[str, Any]) -> dict[str, Any]:
    spec = _load_spec(arguments)
    ok, errors = validate_spec(spec)
    return _ok({"ok": ok, "errors": errors, "test_count": len(spec.get("tests", [])) if isinstance(spec.get("tests"), list) else 0})


def _tool_run_design_tests(arguments: dict[str, Any]) -> dict[str, Any]:
    project = _guard(arguments["project_path"])
    spec, root = _prepare_spec(arguments)
    if arguments.get("strict"):
        spec = {**spec, "strict": True}
    baseline = _load_baseline_for(arguments, spec)
    ir = parse_eprj3_project(project).to_dict()
    result = run_design_tests(spec, ir, baseline=baseline, profile=arguments.get("profile"),
                              expected_baseline_sha256=arguments.get("expected_baseline_sha256"),
                              expected_baseline_full_sha256=arguments.get("expected_baseline_full_sha256"),
                              allowed_material_roots=[root] if root else None)
    return _ok(result)


def _tool_compare_designs(arguments: dict[str, Any]) -> dict[str, Any]:
    before = _guard(arguments["before_path"])
    after = _guard(arguments["after_path"])
    b_ir = parse_eprj3_project(before).to_dict()
    a_ir = parse_eprj3_project(after).to_dict()
    profile = arguments.get("profile")
    b_cfg = _load_config_for_ir(b_ir, profile=profile, config_path=None)
    a_cfg = _load_config_for_ir(a_ir, profile=profile, config_path=None)
    b_rep = run_rules(b_ir, b_cfg)
    a_rep = run_rules(a_ir, a_cfg)
    b_cov = build_coverage(b_ir, b_cfg, b_rep, profile=profile)
    a_cov = build_coverage(a_ir, a_cfg, a_rep, profile=profile)
    ctx_b = {"config_sha256": b_cov["effective_config"].get("sha256"),
             "enabled_rules": sorted(k for k, v in b_cov["rules"].items() if v.get("status") == "executed"),
             "documents_parsed": b_cov["documents_parsed"], "rules_executed": len(b_cov["rules"])}
    ctx_a = {"config_sha256": a_cov["effective_config"].get("sha256"),
             "enabled_rules": sorted(k for k, v in a_cov["rules"].items() if v.get("status") == "executed"),
             "documents_parsed": a_cov["documents_parsed"], "rules_executed": len(a_cov["rules"])}
    sd = semantic_diff(b_ir, a_ir)
    vf = verify_fix(b_rep, a_rep, before_ir=b_ir, after_ir=a_ir, context_before=ctx_b, context_after=ctx_a)
    out: dict[str, Any] = {"semantic_diff": sd, "verified_fix": vf}
    if arguments.get("spec") or arguments.get("spec_path"):
        spec, root = _prepare_spec(arguments)
        baseline = _load_baseline_for(arguments, spec)
        out["design_tests"] = run_design_tests(spec, a_ir, baseline=baseline, before_ir=b_ir, profile=arguments.get("profile"),
                                               expected_baseline_sha256=arguments.get("expected_baseline_sha256"),
                                               expected_baseline_full_sha256=arguments.get("expected_baseline_full_sha256"),
                                               allowed_material_roots=[root] if root else None)
    return _ok(out)


_REASON_ZH = {
    "position_out_of_tolerance": "器件位移超过允许容差",
    "component_missing": "指定器件不存在（可能被删除或位号错误）",
    "component_deleted": "器件相对基线被删除",
    "ambiguous_designator": "同名器件跨板歧义，需指定 target.board",
    "baseline_required": "该断言需要绑定基线",
    "baseline_target_missing": "基线中不存在该目标",
    "value_mismatch": "器件标称值与预期不符",
    "value_uninterpretable": "器件值无法可靠归一化",
    "footprint_changed": "封装身份或焊盘关联发生变化",
    "pad_net_changed": "焊盘网络映射发生变化",
    "pad_net_lost": "焊盘失去网络连接",
    "pad_not_found": "指定焊盘不存在",
    "unexpected_deletions": "存在未获授权的对象删除",
    "new_findings": "出现新增体检问题",
    "relied_rule_disabled": "依赖的检查规则被关闭",
    "config_changed": "修改前后规则配置不一致",
    "outline_geometry_changed": "板框几何发生变化",
    "outline_curve_or_unknown": "板框含曲线/未知轮廓，无法精确判定",
    "count_out_of_range": "器件数量超出约束范围",
    "component_changed": "器件选定属性相对基线发生变化",
}


def _tool_explain_test_failure(arguments: dict[str, Any]) -> dict[str, Any]:
    result = arguments.get("result")
    if not isinstance(result, dict):
        project = _guard(arguments["project_path"])
        spec, root = _prepare_spec(arguments)
        baseline = _load_baseline_for(arguments, spec)
        ir = parse_eprj3_project(project).to_dict()
        result = run_design_tests(spec, ir, baseline=baseline,
                                  allowed_material_roots=[root] if root else None)
    results = result.get("results", [])
    tid = arguments.get("test_id")
    target = None
    if tid:
        target = next((r for r in results if r.get("id") == tid), None)
    if target is None:
        target = next((r for r in results if r.get("status") == "FAIL"), None)
    if target is None:
        target = next((r for r in results if r.get("status") in ("INCONCLUSIVE", "ERROR")), None)
    if target is None:
        return _ok({"found": False, "message": "无失败/未知/错误测试可解释", "overall_status": result.get("overall_status")})
    reason = target.get("reason")
    explanation = {
        "found": True,
        "id": target.get("id"),
        "assertion": target.get("assertion"),
        "status": target.get("status"),
        "target": target.get("target"),
        "reason_code": reason,
        "reason_zh": _REASON_ZH.get(reason, reason),
        "expected": target.get("expected"),
        "actual": target.get("actual"),
        "location": target.get("location"),
        "evidence": target.get("evidence"),
        "suggestion": target.get("suggestion"),
    }
    return _ok(explanation)


def _tool_analyze_impact(arguments: dict[str, Any]) -> dict[str, Any]:
    from .impact import analyze_impact, net_presence_crosscheck
    ir = parse_eprj3_project(_guard(arguments["project_path"])).to_dict()
    out: dict[str, Any] = {"net_presence": net_presence_crosscheck(ir)}
    if arguments.get("designator"):
        out["impact"] = analyze_impact(ir, arguments["designator"], arguments.get("board"))
    return _ok(out)


def _tool_review_component(arguments: dict[str, Any]) -> dict[str, Any]:
    from .component_review import review_component, attach_bom
    ir = parse_eprj3_project(_guard(arguments["project_path"])).to_dict()
    cfg = _load_config_for_ir(ir, profile=arguments.get("profile"), config_path=None)
    rep = run_rules(ir, cfg)
    baseline_ir = None
    if arguments.get("baseline_project_path"):
        baseline_ir = parse_eprj3_project(_guard(arguments["baseline_project_path"])).to_dict()
    rev = review_component(attach_bom(ir, rep.get("bom", [])), arguments["designator"],
                           arguments.get("board"), baseline_ir=baseline_ir)
    snapshot_ref = arguments.get("material_snapshot")
    if snapshot_ref is not None:
        _validate_relative_snapshot_ref(snapshot_ref)
    if snapshot_ref and rev.get("found"):
        try:
            from .material_snapshot import load_snapshot, lookup_part, evaluate_material_spec
            rr = arguments.get("resource_root")
            if isinstance(rr, str) and rr.strip():
                root = _guard(rr)
            else:
                proj = _guard(arguments["project_path"])
                root = proj if proj.is_dir() else proj.parent
            snap = load_snapshot(_guard(str(root / snapshot_ref)), allowed_roots=[root])
            supplier = rev["pcb"].get("supplier_part") or rev["schematic"].get("supplier_part")
            manufacturer = rev["pcb"].get("manufacturer_part") or rev["schematic"].get("manufacturer_part")
            design_value = rev["pcb"].get("value") or rev["schematic"].get("value")
            rev["material_spec"] = evaluate_material_spec(supplier, manufacturer, design_value, lookup_part(snap, supplier))
            rev["material_spec"]["snapshot_sha256"] = snap.get("_verified_sha256")
        except (ValueError, OSError) as exc:
            rev["material_spec"] = {"overall": "error", "reason": str(exc)}
    return _ok(rev)


# ---------------------------------------------------------------------------
# 工具定义（inputSchema 均 additionalProperties=False，含 required）
# ---------------------------------------------------------------------------

_SPEC_INPUT = {
    "spec": {"type": "object", "description": "声明式测试规格对象（与 spec_path 二选一）"},
    "spec_path": {"type": "string", "description": "测试规格 JSON 文件路径（与 spec 二选一）"},
    "baseline_path": {"type": "string", "description": "基线文件路径（覆盖 spec.baseline.file）"},
    "profile": {"type": "string", "description": "工艺配置档预设"},
    "expected_baseline_sha256": {"type": "string", "description": "调用方/CI 独立指定的预期基线语义摘要（覆盖 spec 绑定）"},
    "expected_baseline_full_sha256": {"type": "string", "description": "调用方/CI 独立指定的预期基线完整语义摘要（覆盖 effective_identity/pcb_uuid，抗合法基线替换）"},
    "resource_root": {"type": "string", "description": "内联规格相对资源（material_snapshot/baseline.file）解析根目录"},
}

DESIGN_TOOLS: list[dict[str, Any]] = [
    {
        "name": "inspect_baseline",
        "description": "查看工程基线摘要（语义哈希/计数/配置/覆盖/限制），只读。",
        "inputSchema": {"type": "object", "additionalProperties": False,
                        "properties": {"baseline_path": {"type": "string", "description": "基线 JSON 文件路径"}},
                        "required": ["baseline_path"]},
        "outputSchema": {"type": "object", "properties": {
            "schema_version": {"type": "string"}, "semantic_sha256": {"type": "string"},
            "counts": {"type": "object"}, "config": {"type": "object"}, "coverage": {"type": "object"}}},
    },
    {
        "name": "validate_test_spec",
        "description": "校验声明式硬件测试规格格式与语义约束，返回 ok 与 errors，只读。",
        "inputSchema": {"type": "object", "additionalProperties": False,
                        "properties": {"spec": _SPEC_INPUT["spec"], "spec_path": _SPEC_INPUT["spec_path"]},
                        "required": []},
        "outputSchema": {"type": "object", "properties": {
            "ok": {"type": "boolean"}, "errors": {"type": "array", "items": {"type": "string"}},
            "test_count": {"type": "integer"}}},
    },
    {
        "name": "run_design_tests",
        "description": "对真实工程执行声明式设计测试，返回逐断言 PASS/FAIL/INCONCLUSIVE/ERROR/SKIP 与聚合退出码，只读。",
        "inputSchema": {"type": "object", "additionalProperties": False,
                        "properties": {"project_path": {"type": "string", "description": ".eprj3 工程目录或索引文件"},
                                       "strict": {"type": "boolean", "description": "严格模式：INCONCLUSIVE/ERROR 亦退出 1"},
                                       **_SPEC_INPUT},
                        "required": ["project_path"]},
        "outputSchema": {"type": "object", "properties": {
            "overall_status": {"type": "string"}, "exit_code": {"type": "integer"},
            "counts": {"type": "object"}, "results": {"type": "array", "items": {"type": "object"}}}},
    },
    {
        "name": "compare_designs",
        "description": "修改前后工程语义 Diff + 四态 Verified Fix；可选叠加设计测试。只读。",
        "inputSchema": {"type": "object", "additionalProperties": False,
                        "properties": {"before_path": {"type": "string", "description": "修改前工程"},
                                       "after_path": {"type": "string", "description": "修改后工程"},
                                       **_SPEC_INPUT},
                        "required": ["before_path", "after_path"]},
        "outputSchema": {"type": "object", "properties": {
            "semantic_diff": {"type": "object"}, "verified_fix": {"type": "object"},
            "design_tests": {"type": "object"}}},
    },
    {
        "name": "explain_test_failure",
        "description": "结构化解释失败/未知测试：目标/位置/预期/实际/中文原因/证据/建议（确定性，无模型）。只读。",
        "inputSchema": {"type": "object", "additionalProperties": False,
                        "properties": {"result": {"type": "object", "description": "run_design_tests 结果对象（可选）"},
                                       "test_id": {"type": "string", "description": "指定测试 id（省略取首个 FAIL）"},
                                       "project_path": {"type": "string", "description": "无 result 时用于运行测试"},
                                       **_SPEC_INPUT},
                        "required": []},
        "outputSchema": {"type": "object", "properties": {
            "found": {"type": "boolean"}, "id": {"type": "string"}, "reason_code": {"type": "string"},
            "reason_zh": {"type": "string"}, "expected": {"type": "object"}, "actual": {"type": "object"},
            "location": {"type": "object"}, "suggestion": {"type": "string"}}},
    },
    {
        "name": "analyze_impact",
        "description": "修改影响分析：指定器件的关联网络/共网器件/走线过孔统计 + 板级网络存在性 sch/PCB 对照（可靠子集）。只读。",
        "inputSchema": {"type": "object", "additionalProperties": False,
                        "properties": {"project_path": {"type": "string", "description": ".eprj3 工程"},
                                       "designator": {"type": "string", "description": "目标器件位号（省略仅返回网络存在性对照）"},
                                       "board": {"type": "string", "description": "板级作用域（多板工程）"}},
                        "required": ["project_path"]},
        "outputSchema": {"type": "object", "properties": {
            "impact": {"type": "object"}, "net_presence": {"type": "object"}}},
    },
    {
        "name": "review_component",
        "description": "跨文档器件一致性审查：原理图/PCB/BOM 三方有效属性 + 逐项一致性 + 采购风险 + 基线物料变更风险 + 权威物料规格。只读。",
        "inputSchema": {"type": "object", "additionalProperties": False,
                        "properties": {"project_path": {"type": "string"},
                                       "designator": {"type": "string"},
                                       "board": {"type": "string"},
                                       "profile": {"type": "string"},
                                       "baseline_project_path": {"type": "string", "description": "基线工程（计算物料变更风险）"},
                                       "material_snapshot": {"type": "string", "description": "资源根内的可信物料快照相对路径（拒绝绝对路径与..）"},
                                       "resource_root": {"type": "string", "description": "物料快照相对路径的允许资源根（默认取 project_path 目录）"}},
                        "required": ["project_path", "designator"]},
        "outputSchema": {"type": "object", "properties": {
            "found": {"type": "boolean"}, "schematic": {"type": "object"}, "pcb": {"type": "object"},
            "bom": {"type": "object"}, "consistency": {"type": "object"}, "procurement_risk": {"type": "boolean"}}},
    },
]

DESIGN_HANDLERS = {
    "inspect_baseline": _tool_inspect_baseline,
    "validate_test_spec": _tool_validate_test_spec,
    "run_design_tests": _tool_run_design_tests,
    "compare_designs": _tool_compare_designs,
    "explain_test_failure": _tool_explain_test_failure,
    "analyze_impact": _tool_analyze_impact,
    "review_component": _tool_review_component,
}
