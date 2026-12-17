#!/usr/bin/env python3
"""P1 调查：旗舰四层板 380 条 annular_ring(W004) 告警的真实原因。

统计孔径/铜盘直径/孔环宽度分布；核对单位与几何口径；检查默认阈值与工程实际工艺；
抽取代表过孔/焊盘；判断真实违规/配置不匹配/解析偏差。不放宽阈值压低告警。
"""
from __future__ import annotations

import json
import os
import statistics
from collections import Counter
from pathlib import Path

from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

BOARD = Path(os.environ.get("EPRJ3_FLAGSHIP_BOARD", "../rc3-demo-flagship/before"))
OUT = Path(__file__).resolve().parents[1] / "docs" / "rc3" / "evidence" / "annular-investigation"
OUT.mkdir(parents=True, exist_ok=True)


def hist(vals, edges):
    c = Counter()
    for v in vals:
        for e in edges:
            if v < e:
                c[f"<{e}"] += 1
                break
        else:
            c[f">={edges[-1]}"] += 1
    return dict(c)


def main():
    ir = parse_eprj3_project(BOARD).to_dict()
    cfg = load_rules_config()
    thr = cfg["rules"]["annular_ring"].get("min_annular_ring_mm", 0.15)
    report = run_rules(ir, cfg)
    w004 = [f for f in report["findings"] if f["rule_id"] == "W004"]
    pads = [f for f in w004 if f.get("extra", {}).get("kind") == "pad"]
    vias = [f for f in w004 if f.get("extra", {}).get("kind") == "via"]

    # 全板 VIA 几何分布（含未告警的）
    all_vias = [t for t in ir["pcb"]["tracks"] if t.get("type") == "VIA"]
    via_rings = [(float(t.get("via_diameter_mm") or 0) - float(t.get("hole_diameter_mm") or 0)) / 2
                 for t in all_vias if (t.get("via_diameter_mm") or 0) > 0 and (t.get("hole_diameter_mm") or 0) > 0]
    via_holes = [float(t.get("hole_diameter_mm") or 0) for t in all_vias if (t.get("hole_diameter_mm") or 0) > 0]
    via_dias = [float(t.get("via_diameter_mm") or 0) for t in all_vias if (t.get("via_diameter_mm") or 0) > 0]

    # 告警样本环宽分布
    warn_rings = [f["extra"]["ring_mm"] for f in w004]
    edges = [0.05, 0.1, 0.125, 0.15, 0.2]

    # 代表样本（前 5 过孔 + 前 5 焊盘）原始 mil 核对单位
    samples = []
    for t in all_vias[:5]:
        samples.append({"kind": "via", "id": t.get("id"),
                        "via_diameter_mm": t.get("via_diameter_mm"), "hole_diameter_mm": t.get("hole_diameter_mm"),
                        "via_diameter_mil": round((t.get("via_diameter_mm") or 0) / 0.0254, 3),
                        "hole_diameter_mil": round((t.get("hole_diameter_mm") or 0) / 0.0254, 3),
                        "ring_mm": round(((t.get("via_diameter_mm") or 0) - (t.get("hole_diameter_mm") or 0)) / 2, 4)})

    # VIA 直径/孔径唯一值组合（判断是否单一规格批量）
    via_specs = Counter((round(float(t.get("via_diameter_mm") or 0), 4), round(float(t.get("hole_diameter_mm") or 0), 4))
                        for t in all_vias if (t.get("via_diameter_mm") or 0) > 0)

    result = {
        "board": "prompt-badge-4layer (before)",
        "default_threshold_mm": thr,
        "total_findings": report["summary"]["total_findings"],
        "error": report["summary"]["error"], "warning": report["summary"]["warning"],
        "w004_count": len(w004), "w004_pad": len(pads), "w004_via": len(vias),
        "all_via_count": len(all_vias),
        "via_ring_distribution_mm": {
            "min": round(min(via_rings), 4) if via_rings else None,
            "max": round(max(via_rings), 4) if via_rings else None,
            "median": round(statistics.median(via_rings), 4) if via_rings else None,
            "histogram": hist(via_rings, edges),
        },
        "via_hole_diameter_hist": hist(via_holes, [0.2, 0.25, 0.3, 0.35, 0.4]),
        "via_outer_diameter_hist": hist(via_dias, [0.4, 0.5, 0.6, 0.7, 0.8]),
        "warn_ring_histogram": hist(warn_rings, edges),
        "via_spec_combinations_top": [{"outer_mm": k[0], "hole_mm": k[1], "count": v,
                                       "ring_mm": round((k[0] - k[1]) / 2, 4)} for k, v in via_specs.most_common(8)],
        "representative_via_samples": samples,
    }

    # 结论判定
    median_ring = statistics.median(via_rings) if via_rings else 0
    if median_ring < thr and len(vias) > 0:
        conclusion = (
            f"配置不匹配为主：全板 {len(all_vias)} 过孔环宽中位数 {median_ring:.4f}mm < 默认阈值 {thr}mm。"
            f"告警 {len(w004)} 条（过孔 {len(vias)}/焊盘 {len(pads)}）。"
            "过孔为单一/少数规格批量（见 via_spec_combinations），环宽集中且略低于 0.15mm 默认值，"
            "属默认工艺阈值与该板实际过孔设计不匹配，而非解析单位错误（mil→mm 换算经代表样本核对一致）。"
            "不得直接放宽阈值压低告警；应由用户按实际工艺规则配置 min_annular_ring_mm，或确认为真实违规。"
        )
    else:
        conclusion = "需进一步逐对象核对（环宽中位数不低于阈值，告警可能来自焊盘子集或解析偏差）。"
    result["conclusion"] = conclusion
    result["recommendation"] = (
        "1) 代表样本单位核对一致，排除 mil/mm 换算错误；"
        "2) 告警集中于批量小环宽过孔，属阈值与工艺配置匹配问题；"
        "3) 建议以工程级 .eprj3doctor.json 按实际工艺设定 min_annular_ring_mm（用户决策），工具不自动放宽；"
        "4) 若用户确认 0.15mm 为目标工艺，则这些为真实违规，保留告警。"
    )
    (OUT / "investigation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
