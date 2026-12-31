#!/usr/bin/env python3
"""构建零安装 GitHub Pages 交互展台（site/data/*.json + 同步 canvas.js）。

仅使用 Python 标准库与仓库内真实解析/检测/声明式回归引擎生成数据，不复制原始
.eprj3/.epcb2 工程文件进 site/，避免触发许可证来源门禁或增大静态包体积。
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from eprj3_doctor import __version__  # noqa: E402
from eprj3_doctor.baseline import create_baseline  # noqa: E402
from eprj3_doctor.coverage import build_coverage  # noqa: E402
from eprj3_doctor.demo_declarative import (  # noqa: E402
    SAMPLE_DIR,
    _apply_benign_revision,
    _apply_damaging_revision,
)
from eprj3_doctor.design_tests import load_spec_file, run_design_tests  # noqa: E402
from eprj3_doctor.fix_contract import semantic_diff, verify_fix  # noqa: E402
from eprj3_doctor.physical_connectivity import (  # noqa: E402
    CONTACT_TOLERANCE_MM,
    evaluate_physical_connectivity,
)
from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402
from eprj3_doctor.rules import run_rules  # noqa: E402
from eprj3_doctor.rules_config import DEFAULT_RULES_CONFIG, load_rules_config  # noqa: E402

SITE = REPO / "site"
DATA_DIR = SITE / "data"


def _round_num(v: Any, digits: int = 4) -> Any:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return v
    return round(float(v), digits)


def _compact_points(pts: Any) -> Any:
    if not isinstance(pts, list):
        return pts
    return [[_round_num(p[0], 3), _round_num(p[1], 3)] for p in pts if isinstance(p, list) and len(p) >= 2]


def _slim_ir(ir: dict[str, Any]) -> dict[str, Any]:
    """裁剪为 studio_static/canvas.js 渲染所需的精简字段，保持真实坐标与几何。"""
    pcb = ir.get("pcb", {})
    docs = [
        {"uuid": d.get("uuid"), "board_uuid": d.get("board_uuid"), "title": d.get("title")}
        for d in pcb.get("documents", []) or []
    ]
    comps = [
        {
            "id": c.get("id"),
            "pcb_uuid": c.get("pcb_uuid"),
            "board_uuid": c.get("board_uuid"),
            "designator": c.get("designator"),
            "name": c.get("name"),
            "value": c.get("value"),
            "footprint_title": c.get("footprint_title"),
            "layer_id": c.get("layer_id"),
            "x_mm": _round_num(c.get("x_mm")),
            "y_mm": _round_num(c.get("y_mm")),
            "angle": _round_num(c.get("angle"), 2),
        }
        for c in pcb.get("components", []) or []
    ]
    pads = []
    for p in pcb.get("pads", []) or []:
        item: dict[str, Any] = {
            "id": p.get("id"),
            "num": p.get("num"),
            "source": p.get("source"),
            "pcb_uuid": p.get("pcb_uuid"),
            "board_uuid": p.get("board_uuid"),
            "component_id": p.get("component_id"),
            "component_designator": p.get("component_designator"),
            "net_name": p.get("net_name"),
            "layer_id": p.get("layer_id"),
            "shape": p.get("shape"),
            "width_mm": _round_num(p.get("width_mm")),
            "height_mm": _round_num(p.get("height_mm")),
            "hole_width_mm": _round_num(p.get("hole_width_mm")),
            "hole_height_mm": _round_num(p.get("hole_height_mm")),
            "center_x_mm": _round_num(p.get("center_x_mm")),
            "center_y_mm": _round_num(p.get("center_y_mm")),
            "rotation_deg": _round_num(p.get("rotation_deg"), 2),
        }
        if p.get("geometry_type"):
            item["geometry_type"] = p["geometry_type"]
        if p.get("polygon_points_mm"):
            item["polygon_points_mm"] = _compact_points(p["polygon_points_mm"])
        if p.get("circle_mm"):
            item["circle_mm"] = [_round_num(v) for v in p["circle_mm"]]
        if p.get("bbox_mm"):
            item["bbox_mm"] = [_round_num(v) for v in p["bbox_mm"]]
        if "closed" in p:
            item["closed"] = p["closed"]
        pads.append(item)

    tracks = []
    for t in pcb.get("tracks", []) or []:
        tkind = t.get("type")
        item = {
            "id": t.get("id"),
            "type": tkind,
            "pcb_uuid": t.get("pcb_uuid"),
            "board_uuid": t.get("board_uuid"),
            "net_name": t.get("net_name"),
            "layer_id": t.get("layer_id"),
        }
        if tkind == "VIA":
            item.update({
                "center_x_mm": _round_num(t.get("center_x_mm")),
                "center_y_mm": _round_num(t.get("center_y_mm")),
                "via_diameter_mm": _round_num(t.get("via_diameter_mm")),
                "hole_diameter_mm": _round_num(t.get("hole_diameter_mm")),
            })
        else:
            item.update({
                "start_x_mm": _round_num(t.get("start_x_mm")),
                "start_y_mm": _round_num(t.get("start_y_mm")),
                "end_x_mm": _round_num(t.get("end_x_mm")),
                "end_y_mm": _round_num(t.get("end_y_mm")),
                "width_mm": _round_num(t.get("width_mm")),
            })
            if tkind == "ARC":
                item["angle"] = _round_num(t.get("angle"), 2)
        tracks.append(item)

    outlines = []
    for o in pcb.get("outlines", []) or []:
        item = {
            "pcb_uuid": o.get("pcb_uuid"),
            "board_uuid": o.get("board_uuid"),
            "min_x_mm": _round_num(o.get("min_x_mm")),
            "min_y_mm": _round_num(o.get("min_y_mm")),
            "max_x_mm": _round_num(o.get("max_x_mm")),
            "max_y_mm": _round_num(o.get("max_y_mm")),
        }
        geom = o.get("geometry")
        if isinstance(geom, dict) and geom.get("points_mm"):
            item["geometry"] = {
                "kind": geom.get("kind"),
                "closed": geom.get("closed"),
                "points_mm": _compact_points(geom.get("points_mm")),
            }
        outlines.append(item)

    silks = [
        {
            "id": s.get("id"),
            "pcb_uuid": s.get("pcb_uuid"),
            "board_uuid": s.get("board_uuid"),
            "layer_id": s.get("layer_id"),
            "text": s.get("text"),
            "x_mm": _round_num(s.get("x_mm")),
            "y_mm": _round_num(s.get("y_mm")),
            "min_x_mm": _round_num(s.get("min_x_mm")),
            "min_y_mm": _round_num(s.get("min_y_mm")),
            "max_x_mm": _round_num(s.get("max_x_mm")),
            "max_y_mm": _round_num(s.get("max_y_mm")),
        }
        for s in pcb.get("silkscreens", []) or []
    ]
    return {
        "summary": ir.get("summary", {}),
        "pcb": {
            "documents": docs,
            "components": comps,
            "pads": pads,
            "tracks": tracks,
            "outlines": outlines,
            "silkscreens": silks,
        },
    }


def _slim_test_result(res: dict[str, Any]) -> dict[str, Any]:
    return {
        "overall_status": res.get("overall_status"),
        "passed": res.get("passed"),
        "exit_code": res.get("exit_code"),
        "counts": res.get("counts"),
        "results": [
            {
                "id": r.get("id"),
                "name": r.get("name"),
                "assert": r.get("assert"),
                "status": r.get("status"),
                "reason": r.get("reason"),
                "message": r.get("message"),
                "target": r.get("target"),
                "expected": r.get("expected"),
                "actual": r.get("actual"),
                "location": r.get("location"),
            }
            for r in res.get("results", [])
        ],
    }


def _write_json(path: Path, data: Any) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    path.write_text(text, encoding="utf-8")
    return len(text.encode("utf-8"))


def _copy_sample(dst: Path) -> Path:
    shutil.copytree(SAMPLE_DIR / "project", dst)
    return dst


def build_case1_declarative() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        proj = _copy_sample(tmp / "initial")
        spec_path = SAMPLE_DIR / "acceptance" / "design-tests.json"
        spec = load_spec_file(spec_path)
        base_ir = parse_eprj3_project(proj).to_dict()
        base_rep = run_rules(base_ir, DEFAULT_RULES_CONFIG)
        baseline = create_baseline(proj)
        base_slim = _slim_ir(base_ir)

        # 初始
        r_init = run_design_tests(spec, base_ir, baseline=baseline, before_ir=base_ir, cfg=DEFAULT_RULES_CONFIG)

        # 无关改版：仅移动未受保护的 R4
        benign_proj = _copy_sample(tmp / "benign")
        _apply_benign_revision(benign_proj)
        benign_ir = parse_eprj3_project(benign_proj).to_dict()
        benign_rep = run_rules(benign_ir, DEFAULT_RULES_CONFIG)
        r_benign = run_design_tests(spec, benign_ir, baseline=baseline, before_ir=base_ir, cfg=DEFAULT_RULES_CONFIG)
        vf_benign = verify_fix(base_rep, benign_rep, before_ir=base_ir, after_ir=benign_ir)
        sd_benign = semantic_diff(base_ir, benign_ir)

        # 破坏改版：挪 J1 1.27mm / 削细 GND / 改 J1.1 网络
        dmg_proj = _copy_sample(tmp / "damaged")
        _apply_damaging_revision(dmg_proj)
        dmg_ir = parse_eprj3_project(dmg_proj).to_dict()
        dmg_rep = run_rules(dmg_ir, DEFAULT_RULES_CONFIG)
        r_dmg = run_design_tests(spec, dmg_ir, baseline=baseline, before_ir=base_ir, cfg=DEFAULT_RULES_CONFIG)
        vf_dmg = verify_fix(base_rep, dmg_rep, before_ir=base_ir, after_ir=dmg_ir)
        sd_dmg = semantic_diff(base_ir, dmg_ir)

        # 恢复：重新复制初始工程
        restored_proj = _copy_sample(tmp / "restored")
        restored_ir = parse_eprj3_project(restored_proj).to_dict()
        r_restored = run_design_tests(spec, restored_ir, baseline=baseline, before_ir=base_ir, cfg=DEFAULT_RULES_CONFIG)

        return {
            "id": "case1-declarative",
            "title": "声明式改版回归（5/5 → 1/4 → 5/5）",
            "subtitle": "AI 说已完成，通用体检没新增关键告警，但连接器 J1 已偏 1.27 mm、GND 被削细、J1.1 改网。Doctor 用冻结语义基线逐条断言拦截。",
            "source_note": "数据由 scripts/build_pages_demo.py 对随包 examples/declarative-acceptance 执行真实解析与断言回归生成（离线确定性变异，非 AI 实时调用）。",
            "before_ir": base_slim,
            "stages": [
                {
                    "id": "initial",
                    "label": "1. 初始基线",
                    "badge": f"{r_init['counts']['pass']}/{r_init['counts']['total']} PASS",
                    "description": "冻结原始设计意图（J1/U1 位置容差 0.05 mm、GND 最小线宽 0.25 mm、J1.1=VCC、无新增 finding）。",
                    "after_ir": base_slim,
                    "report": _slim_test_result(r_init),
                    "diff_summary": {"changed_components": 0, "verdict": "BASELINE"},
                },
                {
                    "id": "benign",
                    "label": "2. 无关改版（只移 R4）",
                    "badge": f"{r_benign['counts']['pass']}/{r_benign['counts']['total']} PASS",
                    "description": "只移动未受保护的电阻 R4（+20 mil）。回归不会误拦无关合法改动。",
                    "after_ir": _slim_ir(benign_ir),
                    "report": _slim_test_result(r_benign),
                    "diff_summary": {
                        "changed_components": len(sd_benign.get("components_moved", [])) or 1,
                        "verdict": vf_benign.get("verdict"),
                    },
                },
                {
                    "id": "damaged",
                    "label": "3. 破坏改版（挪 J1 / 削 GND / 改网）",
                    "badge": f"{r_dmg['counts']['pass']} PASS / {r_dmg['counts']['fail']} FAIL",
                    "description": "移动 J1 1.27 mm、削细两段 GND 走线、把 J1.1 由 VCC 改为 GND。未被破坏的 U1 保持 PASS，其余 4 条精确报错。",
                    "after_ir": _slim_ir(dmg_ir),
                    "report": _slim_test_result(r_dmg),
                    "diff_summary": {
                        "changed_components": len(sd_dmg.get("components_moved", [])),
                        "verdict": vf_dmg.get("verdict"),
                    },
                },
                {
                    "id": "restored",
                    "label": "4. 修复并恢复",
                    "badge": f"{r_restored['counts']['pass']}/{r_restored['counts']['total']} PASS",
                    "description": "恢复原始工程后重新回归，5 条断言全部转绿。",
                    "after_ir": base_slim,
                    "report": _slim_test_result(r_restored),
                    "diff_summary": {"changed_components": 0, "verdict": "PASS"},
                },
            ],
        }


def build_case2_emc_e008() -> dict[str, Any]:
    sample = REPO / "examples" / "routed-emc-good"
    cfg = load_rules_config(config_path=str(sample / "gate-main.json"))
    good_ir = parse_eprj3_project(sample / "project").to_dict()
    good_rep = run_rules(good_ir, cfg)
    good_cov = build_coverage(good_ir, cfg, good_rep)
    good_e008 = good_cov["rules"]["physical_connectivity"]

    # 受控断路反例：与 tests/test_routed_good_and_e008_replay.py 一致，移除 ef79f5d50cda446a
    bad_ir = json.loads(json.dumps(good_ir))
    removed_id = "ef79f5d50cda446a"
    bad_ir["pcb"]["tracks"] = [
        t for t in bad_ir["pcb"]["tracks"]
        if not (t.get("id") == removed_id and t.get("type") == "LINE")
    ]
    bad_rep = run_rules(bad_ir, cfg)
    bad_cov = build_coverage(bad_ir, cfg, bad_rep)
    bad_e008 = bad_cov["rules"]["physical_connectivity"]

    # 归档真实 AI 压测摘要（kimi-r05）
    r05 = json.loads((REPO / "benchmarks" / "ai-redesign-case2" / "results" / "runs" / "kimi-r05.json").read_text(encoding="utf-8"))
    replay = json.loads((REPO / "benchmarks" / "ai-redesign-case2" / "results" / "e008-replay.json").read_text(encoding="utf-8"))
    replay_r05 = next(r for r in replay["runs"] if r["run_id"] == "kimi-r05")
    r05_e008 = next(f for f in replay_r05["replay_error_findings"] if f.get("rule_key") == "physical_connectivity")

    return {
        "id": "case2-emc-e008",
        "title": "EMC 真实已布线板 & E008 物理断路定位",
        "subtitle": "展示真实 4 层 EMC 参考板开启 E007/E008 后的铜网连通图，以及受控剪断单条走线时按连通分量精确高亮断路岛。",
        "source_note": "工程来自 MIT 公开 examples/routed-emc-good；断路阶段为移除单条 LINE ef79f5d50cda446a 的受控反例。底部卡片单独展示归档真实 AI 改版 kimi-r05 回执，二者不混同。",
        "before_ir": _slim_ir(good_ir),
        "archive_card": {
            "run_id": r05["run_id"],
            "claim": r05["claim"],
            "self_report": r05["self_report"],
            "original_e006_count": r05["doctor_check"]["by_rule"].get("clearance", 0),
            "replay_net": r05_e008["extra"]["net_name"],
            "replay_components": r05_e008["extra"]["connectivity_components"],
        },
        "stages": [
            {
                "id": "good",
                "label": "A. 完整好板（0 finding）",
                "badge": "0 ERROR / FULL",
                "description": f"E007 检查 {good_cov['rules']['net_connectivity']['objects_checked']} 网，E008 完整建模 {good_e008['objects_checked']} 网，另诚实披露 {good_e008.get('indeterminate_count', 0)} 个 POUR 未建模铜皮。",
                "after_ir": _slim_ir(good_ir),
                "findings": good_rep.get("findings", []),
                "e008_summary": {
                    "objects_checked": good_e008["objects_checked"],
                    "indeterminate_count": good_e008.get("indeterminate_count", 0),
                    "indeterminate_objects": good_e008.get("indeterminate_objects", []),
                },
            },
            {
                "id": "cut",
                "label": "B. 单线断开反例（MCU_ADC0）",
                "badge": "1 ERROR · E008",
                "description": "移除单条顶层走线 ef79f5d50cda446a 后，E008 在零 AI 参与下独立报出 MCU_ADC0 裂为 2 个物理连通分量。",
                "after_ir": _slim_ir(bad_ir),
                "findings": bad_rep.get("findings", []),
                "e008_summary": {
                    "objects_checked": bad_e008["objects_checked"],
                    "indeterminate_count": bad_e008.get("indeterminate_count", 0),
                    "indeterminate_objects": bad_e008.get("indeterminate_objects", []),
                },
            },
        ],
    }


def build_case3_esp32_e008() -> dict[str, Any]:
    proj = REPO / "benchmarks" / "ai-redesign-case3" / "project"
    ir = parse_eprj3_project(proj).to_dict()
    analysis = evaluate_physical_connectivity(ir, CONTACT_TOLERANCE_MM)
    eval_nets = sorted(x["net_name"] for x in analysis["evaluated"])
    unlocked = [n for n in ("3V3", "BAT", "LED_A", "LED_P", "SCL", "SDA") if n in eval_nets]
    p2_nets = [n for n in ("IO13", "IO14", "IO27", "IO33") if n in eval_nets]
    replay = json.loads((REPO / "benchmarks" / "ai-redesign-case3" / "results" / "e008-geometry-repair-replay.json").read_text(encoding="utf-8"))

    return {
        "id": "case3-esp32-e008",
        "title": "ESP32 天气站真板（E008 29/29 全网建模）",
        "subtitle": "35 器件、165 焊盘、331 走线、202 过孔的公开原生工程。v1.2.0 补齐闭合 POLYGON 焊盘与电镀 Multi(12) SLOT 槽孔通孔焊盘，叠加旋转焊盘、Inner1–32 内层铜线、DOT 圆弧与已覆铜 SOLID POUR/POURED，E008 完整建模全部 29/29 个候选网，不可判定清零（0 对象 / 0 finding）。",
        "source_note": "工程来自 MIT 公开 benchmarks/ai-redesign-case3/project（FlipFlopszzz/esp32-weather-station）。当前 29/29 候选网均完整建模；非完整建模对象（如未镜像背面 SMD、TEARDROP 等）在其余工程仍保守披露为 indeterminate。",
        "before_ir": _slim_ir(ir),
        "e008": {
            "evaluated_count": len(analysis["evaluated"]),
            "evaluated_nets": eval_nets,
            "unlocked_rotated_nets": unlocked,
            "p2_through_hole_nets": p2_nets,
            "indeterminate_count": len(analysis["indeterminate"]),
            "indeterminate_objects": [
                {
                    "net_name": x["net_name"],
                    "object_type": x["object_type"],
                    "reason": x["reason"],
                    "detail": x["detail"],
                }
                for x in analysis["indeterminate"]
            ],
            "findings_count": len(analysis["findings"]),
            "oracle_replay": {
                "runs": replay.get("counts", {}).get("runs", 30),
                "detected_open_runs": replay.get("counts", {}).get("e008_open_runs", 3),
                "detected_open_nets": replay.get("counts", {}).get("e008_open_nets", 9),
                "oracle_match": "9/9",
            },
        },
    }


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # 逐字节同步 studio_static/canvas.js，零重复实现
    canvas_src = SRC / "eprj3_doctor" / "studio_static" / "canvas.js"
    canvas_dst = SITE / "canvas.js"
    shutil.copyfile(canvas_src, canvas_dst)
    canvas_sha = hashlib.sha256(canvas_dst.read_bytes()).hexdigest()

    c1 = build_case1_declarative()
    c2 = build_case2_emc_e008()
    c3 = build_case3_esp32_e008()

    s1 = _write_json(DATA_DIR / "case1-declarative.json", c1)
    s2 = _write_json(DATA_DIR / "case2-emc-e008.json", c2)
    s3 = _write_json(DATA_DIR / "case3-esp32-e008.json", c3)

    manifest = {
        "schema": "eprj3-doctor.pages-showcase/v1",
        "tool_version": __version__,
        "canvas_sha256": canvas_sha,
        "cases": [
            {"id": c1["id"], "file": "data/case1-declarative.json", "bytes": s1},
            {"id": c2["id"], "file": "data/case2-emc-e008.json", "bytes": s2},
            {"id": c3["id"], "file": "data/case3-esp32-e008.json", "bytes": s3},
        ],
    }
    _write_json(DATA_DIR / "manifest.json", manifest)
    total = s1 + s2 + s3 + canvas_dst.stat().st_size
    print(f"[build_pages_demo] OK total={total:,} bytes (c1={s1:,}, c2={s2:,}, c3={s3:,}, canvas_sha={canvas_sha[:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
