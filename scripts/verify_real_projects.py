#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P0 真实板发布门禁：11 个 pinned 上游工程的解析/检查/只读回归。

用法（任意已安装本版本的 Python 环境）：
    python scripts/verify_real_projects.py --samples-root D:\\new\\eprj3-doctor-real-samples
    python scripts/verify_real_projects.py --samples-root <DIR> --out <JSON>

门禁对每个样本检查：
- 输入工程树哈希等于本轮记录的上游 pin 值，解析/检查前后原件字节未变；
- parse_error_records == unsupported_native_variant_records == malformed_payload_records == 0；
- coverage_status == FULL 且 PARSE findings == 0；
- 关键对象计数、规则 error/warning 总数符合本版本冻结预期。

样本目录结构沿用 docs/real-projects-manifest.json 对应的上游克隆布局。没有样本时
本脚本明确失败，不把“未运行”混成 PASS；离线合成回归由 scripts/verify.py 负责。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from eprj3_doctor.coverage import build_coverage
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.rules_config import load_rules_config

# name -> (relative target path under --samples-root, pinned project-tree sha256,
#          expected summary subset, expected rule error/warning counts)
CASES: dict[str, dict[str, Any]] = {
    "RealPassKeyBand": {
        "target": "RealPassKeyBand/RealPassKeyBand.eprj3",
        "tree_sha256": "4fcb26d95387a21ef73d788b474acaa7ff364f2a4b60f28baeaa4c49b591887d",
        "summary": {"schematic_pages": 1, "schematic_device_components": 50, "pcb_pads": 219, "pcb_tracks": 734, "pcb_nets": 42},
        "errors": 175, "warnings": 63,
    },
    "prompt-badge-4layer": {
        "target": "prompt-badge-4layer/board/rev3-4layer/prompt-badge-4layer.eprj3",
        "tree_sha256": "30e03e68c352c4333e3378012fd8042a3f1758d561503c5f29fa75cf7a55f101",
        "summary": {"schematic_pages": 1, "schematic_device_components": 294, "pcb_pads": 719, "pcb_tracks": 2855, "pcb_nets": 75},
        "errors": 68, "warnings": 380,
    },
    "STM32Ruler": {
        "target": "STM32Ruler/STM32Ruler_Demo.eprj3",
        "tree_sha256": "3b70380e16425e980456889df85688001877a2417893ea31da7c0245f57b2bb9",
        "summary": {"schematic_pages": 1, "schematic_device_components": 32, "pcb_pads": 181, "pcb_tracks": 509, "pcb_nets": 50},
        "errors": 26, "warnings": 25,
    },
    "case1-555": {
        "target": "case1-555/examples/case1-555-typec-breath-led/board_eprj3/typec_555_breath_led.eprj3",
        "tree_sha256": "be6d745c6a206b1380c372b311c66538554e18c4f88818ae8e922fb9e6c350b8",
        "summary": {"schematic_pages": 1, "schematic_device_components": 10, "pcb_pads": 26, "pcb_tracks": 0, "pcb_nets": 8},
        "errors": 0, "warnings": 9,
    },
    "KicadConv": {
        "target": "KicadConv/example/easyeda/easyeda-eprj3-project/easyeda-eprj3-project.eprj3",
        "tree_sha256": "c4f864d4110f0b5627c71fa480935bf7ccd3e4364bdaaaa83b73923c8f15657c",
        "summary": {"schematic_pages": 3, "schematic_device_components": 17, "pcb_pads": 12, "pcb_tracks": 18, "pcb_nets": 4},
        "errors": 33, "warnings": 18,
    },
    "emc-faulty": {
        "target": "case1-555/examples/case2-4layer-mcu-emc-audit/faulty_board/mcu_4layer_emc_faulty.eprj3",
        "tree_sha256": "316043b69a6944075a8a7a32d3c486073a39695915192d8a0a399c68ff590bd2",
        "summary": {"schematic_pages": 1, "schematic_device_components": 12, "pcb_pads": 28, "pcb_tracks": 6, "pcb_nets": 8},
        "errors": 0, "warnings": 13,
    },
    "emc-fixed": {
        "target": "case1-555/examples/case2-4layer-mcu-emc-audit/fixed_board/mcu_4layer_emc_fixed.eprj3",
        "tree_sha256": "c95ede3eaff7aed091680cbdef5a219eae5f24192e7bb83ce73f6cf9f2b78c20",
        "summary": {"schematic_pages": 1, "schematic_device_components": 13, "pcb_pads": 30, "pcb_tracks": 169, "pcb_nets": 8},
        "errors": 0, "warnings": 12,
    },
    "io-rev-a": {
        "target": "case1-555/examples/case3-industrial-io-spice-handoff/rev_a/open_io_module_rev_a.eprj3",
        "tree_sha256": "654a4bcc8e5d5986bfaad673bbc54b96999dee3d0bf1a6a7a912e4cec77b2668",
        "summary": {"schematic_pages": 1, "schematic_device_components": 6, "pcb_pads": 18, "pcb_tracks": 2, "pcb_nets": 6},
        "errors": 7, "warnings": 5,
    },
    "io-rev-b": {
        "target": "case1-555/examples/case3-industrial-io-spice-handoff/rev_b/open_io_module_rev_b.eprj3",
        "tree_sha256": "2b9e00774903f942b69dfa496faf5ef383322a9029ca696310baefbfd53e8427",
        "summary": {"schematic_pages": 1, "schematic_device_components": 7, "pcb_pads": 20, "pcb_tracks": 5, "pcb_nets": 8},
        "errors": 3, "warnings": 6,
    },
    "signoff-before": {
        "target": "case1-555/examples/case4-4layer-industrial-signoff/before_signoff/open_4layer_iot_signoff_before.eprj3",
        "tree_sha256": "f66f0a5a7a66cabca66a24d1e7aa3264e36bd624723d0e6cdb1fb7720cbd5877",
        "summary": {"schematic_pages": 1, "schematic_device_components": 9, "pcb_pads": 28, "pcb_tracks": 10, "pcb_nets": 10},
        "errors": 0, "warnings": 18,
    },
    "signoff-after": {
        "target": "case1-555/examples/case4-4layer-industrial-signoff/after_signoff/open_4layer_iot_signoff_after.eprj3",
        "tree_sha256": "3cd4a973a803221f5c01a302c5867dadb81fbfd1c90801e55c3df97aac10693e",
        "summary": {"schematic_pages": 1, "schematic_device_components": 9, "pcb_pads": 28, "pcb_tracks": 10, "pcb_nets": 10},
        "errors": 0, "warnings": 16,
    },
}


def tree_hash(project_dir: Path) -> str:
    """与原实测脚本相同的确定性树哈希：相对路径 + 文件内容 SHA256。"""
    digest = hashlib.sha256()
    for path in sorted(project_dir.rglob("*")):
        if path.is_file():
            digest.update(path.relative_to(project_dir).as_posix().encode("utf-8"))
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def check_case(samples_root: Path, name: str, spec: dict[str, Any]) -> dict[str, Any]:
    target = samples_root / spec["target"]
    errors: list[str] = []
    result: dict[str, Any] = {"target": spec["target"], "passed": False, "errors": errors}
    if not target.is_file():
        errors.append(f"样本目标不存在: {target}")
        return result
    project_dir = target.parent
    before = tree_hash(project_dir)
    parsed = parse_eprj3_project(target)
    ir = parsed.to_dict()
    cfg = load_rules_config()
    report = run_rules(ir, cfg)
    coverage = build_coverage(ir, cfg, report)
    after = tree_hash(project_dir)
    stats = ir.get("parse_stats", {})
    summary = ir.get("summary", {})
    cov_summary = report.get("summary", {})
    if before != spec["tree_sha256"]:
        errors.append(f"输入树哈希与 pin 不符: before={before}")
    if after != before:
        errors.append(f"解析/检查改写了输入工程: after={after}")
    if stats.get("parse_error_records") != 0:
        errors.append(f"parse_error_records={stats.get('parse_error_records')}")
    for key in ("payload_parse_error_records", "unsupported_native_variant_records", "malformed_payload_records"):
        if stats.get(key) != 0:
            errors.append(f"{key}={stats.get(key)}")
    if coverage.get("coverage_status") != "FULL":
        errors.append(f"coverage_status={coverage.get('coverage_status')}")
    parse_findings = int(report.get("summary", {}).get("by_rule", {}).get("parse_integrity", 0))
    if parse_findings != 0:
        errors.append(f"PARSE findings={parse_findings}")
    for key, expected in spec["summary"].items():
        if summary.get(key) != expected:
            errors.append(f"summary.{key}={summary.get(key)}，期望 {expected}")
    if cov_summary.get("error") != spec["errors"]:
        errors.append(f"rule error={cov_summary.get('error')}，期望 {spec['errors']}")
    if cov_summary.get("warning") != spec["warnings"]:
        errors.append(f"rule warning={cov_summary.get('warning')}，期望 {spec['warnings']}")

    result.update(
        {
            "passed": not errors,
            "tree_sha256": before,
            "tree_unchanged": after == before,
            "parse_stats": {
                key: stats.get(key)
                for key in (
                    "documents_discovered", "documents_parsed", "records_encountered",
                    "records_recognized", "parse_error_records", "payload_parse_error_records",
                    "malformed_payload_records", "unsupported_native_variant_records",
                )
            },
            "summary": summary,
            "coverage_status": coverage.get("coverage_status"),
            "rule_indeterminate_objects_count": coverage.get("rule_indeterminate_objects_count"),
            "findings": {"error": cov_summary.get("error"), "warning": cov_summary.get("warning"), "total": cov_summary.get("total_findings"), "passed": cov_summary.get("passed")},
            "parse_findings": parse_findings,
        }
    )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples-root", required=True, help="包含 11 个上游工程克隆的本地目录")
    parser.add_argument("--out", help="可选：把机器可读结果写入 JSON")
    args = parser.parse_args(argv)
    root = Path(args.samples_root).expanduser().resolve()
    if not root.is_dir():
        print(f"[FAIL] samples root 不存在: {root}", file=sys.stderr)
        return 2
    cases: dict[str, Any] = {}
    print(f"EPRJ3 Doctor real-project release gate: {root}")
    for name, spec in CASES.items():
        result = check_case(root, name, spec)
        cases[name] = result
        status = "PASS" if result["passed"] else "FAIL"
        if result.get("parse_stats") is not None:
            print(
                f"[{status}] {name}: coverage={result['coverage_status']} "
                f"pads={result['summary']['pcb_pads']} records={result['parse_stats']['records_recognized']}/"
                f"{result['parse_stats']['records_encountered']} parse_errors={result['parse_stats']['parse_error_records']} "
                f"findings={result['findings']['error']}e/{result['findings']['warning']}w"
            )
        else:
            print(f"[{status}] {name}: {'; '.join(result['errors'])}")
        for message in result["errors"]:
            print(f"    - {message}")
    passed = sum(1 for item in cases.values() if item["passed"])
    total = len(cases)
    payload = {
        "schema_version": "eprj3-doctor.real-project-gate/v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "samples_root": str(root),
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "gate_passed": passed == total,
        "cases": cases,
    }
    print(f"[RESULT] {passed}/{total} passed; gate={'PASS' if passed == total else 'FAIL'}")
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[out] {out}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
