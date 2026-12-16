#!/usr/bin/env python3
"""RC2 P1-5：真实开源工程批量克隆 + 扫描 + 计时计内存 + manifest 条目生成。

    python scripts/scan_real_projects.py [--dest <workroot>/real-projects-rc2]
                                         [--only case2-emc-faulty,official-eprj3-example]
                                         [--no-clone] [--no-manifest]

对每个候选工程（pinned revision）：
  1. 克隆到仓库外临时目录（--dest，默认 ../real-projects-rc2），固定 checkout revision；
     第三方工程不 vendor 进本 MIT 仓库。
  2. parse_eprj3_project：tracemalloc 计解析峰值内存（Python 堆分配，非 RSS）；
     再不带 tracemalloc 复解析一次计干净解析耗时，并校验两次 summary 一致（确定性）。
  3. run_rules + build_coverage：记录 coverage_status / unknown_record_types /
     逐规则 executed|na|disabled / summary.by_rule / parse_warnings / skipped_objects。
  4. 结果写 docs/rc2-real-projects/<name>.json（保留已有人工分析字段：
     confirmed_false_positives / unverified_issues / client_spotcheck）。
  5. 向 docs/real-projects-manifest.json 追加新条目（保留旧条目，按 name 去重）。

纯标准库；解析失败如实记 status=failed 并继续，退出码反映失败数。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
import traceback
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# 新增候选（第六轮评审 P1-5）。旧 5 个工程见 fetch_real_projects.py，本脚本只追加。
CASES = [
    {
        "name": "case2-emc-faulty",
        "url": "https://github.com/linxi27667/agent-eda-flow",
        "revision": "fb441236815e7c0d1c26ed79307064250c25a8cc",
        "subdir": "examples/case2-4layer-mcu-emc-audit/faulty_board",
        "license": "MIT",
        "type": "四层 MCU EMC 故障注入板（faulty）",
    },
    {
        "name": "case2-emc-fixed",
        "url": "https://github.com/linxi27667/agent-eda-flow",
        "revision": "fb441236815e7c0d1c26ed79307064250c25a8cc",
        "subdir": "examples/case2-4layer-mcu-emc-audit/fixed_board",
        "license": "MIT",
        "type": "四层 MCU EMC 修复对照板（fixed）",
    },
    {
        "name": "case3-io-reva",
        "url": "https://github.com/linxi27667/agent-eda-flow",
        "revision": "fb441236815e7c0d1c26ed79307064250c25a8cc",
        "subdir": "examples/case3-industrial-io-spice-handoff/rev_a",
        "license": "MIT",
        "type": "工业 IO 模块 RevA（SPICE 交接）",
    },
    {
        "name": "case3-io-revb",
        "url": "https://github.com/linxi27667/agent-eda-flow",
        "revision": "fb441236815e7c0d1c26ed79307064250c25a8cc",
        "subdir": "examples/case3-industrial-io-spice-handoff/rev_b",
        "license": "MIT",
        "type": "工业 IO 模块 RevB（SPICE 交接）",
    },
    {
        "name": "case4-signoff-before",
        "url": "https://github.com/linxi27667/agent-eda-flow",
        "revision": "fb441236815e7c0d1c26ed79307064250c25a8cc",
        "subdir": "examples/case4-4layer-industrial-signoff/before_signoff",
        "license": "MIT",
        "type": "四层工业 IoT 签核前（before）",
    },
    {
        "name": "case4-signoff-after",
        "url": "https://github.com/linxi27667/agent-eda-flow",
        "revision": "fb441236815e7c0d1c26ed79307064250c25a8cc",
        "subdir": "examples/case4-4layer-industrial-signoff/after_signoff",
        "license": "MIT",
        "type": "四层工业 IoT 签核后（after）",
    },
    {
        "name": "official-eprj3-example",
        "url": "https://github.com/easyeda/easyeda-eprj3-format",
        "revision": "211ebee8cb269a7c7b05950e4f9f1d443b293859",
        "subdir": "example/eprj3-example",
        "license": "未声明（官方格式示例，仅 README）",
        "type": "官方格式 ground truth（含仿真文档/Panel）",
    },
    {
        "name": "skill-schematic-only",
        "url": "https://github.com/easyeda/easyeda-eprj3-skill",
        "revision": "98b4d198b55b7d5f4627a760e96bdfeb5ab7b121",
        "subdir": "workflows/naw-liangshun/05-tests/fixtures/eprj3/schematic-only-filter",
        "license": "MIT",
        "type": "纯原理图工程（无 PCB，含 Panel）",
    },
    {
        "name": "skill-blank-template",
        "url": "https://github.com/easyeda/easyeda-eprj3-skill",
        "revision": "98b4d198b55b7d5f4627a760e96bdfeb5ab7b121",
        "subdir": "templates",
        "license": "MIT",
        "type": "官方空白模板（MINIMAL 边界用例，非设计工程）",
    },
]

SCALE_KEYS = (
    "schematic_pages",
    "schematic_device_components",
    "pcb_pads",
    "pcb_tracks",
    "pcb_nets",
)

# 人工分析字段：重跑扫描时保留，不被覆盖。
ANALYSIS_KEYS = ("confirmed_false_positives", "unverified_issues", "client_spotcheck")


def tree_sha256(root: Path) -> str:
    """与 fetch_real_projects.py 相同的工程树哈希约定。"""
    h = hashlib.sha256()
    for f in sorted(root.rglob("*")):
        if f.is_file():
            h.update(f.relative_to(root).as_posix().encode())
            h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def _git(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=str(cwd) if cwd else None, capture_output=True, text=True
    )


def ensure_clone(case: dict, dest: Path, *, clone: bool) -> tuple[Path | None, str, str]:
    """克隆/固定 revision。返回 (clone_dir, head_full, error)。"""
    clone = dest / case["url"].rstrip("/").split("/")[-1]
    if not (clone / ".git").exists():
        if not clone:
            return None, "", f"克隆缺失且 --no-clone：{clone}"
        r = _git(["clone", "--depth", "1", case["url"], str(clone)])
        if r.returncode:
            return None, "", f"git clone 失败: {r.stderr.strip()[-300:]}"
    head = _git(["rev-parse", "HEAD"], cwd=clone).stdout.strip()
    if head != case["revision"]:
        r = _git(["fetch", "--depth", "1", "origin", case["revision"]], cwd=clone)
        if r.returncode:
            return clone, head, f"HEAD {head[:7]} != pinned {case['revision'][:7]} 且 fetch 失败: {r.stderr.strip()[-200:]}"
        r = _git(["checkout", case["revision"]], cwd=clone)
        if r.returncode:
            return clone, head, f"checkout pinned revision 失败: {r.stderr.strip()[-200:]}"
        head = _git(["rev-parse", "HEAD"], cwd=clone).stdout.strip()
    if head != case["revision"]:
        return clone, head, f"revision 不一致: head={head} pinned={case['revision']}"
    return clone, head, ""


def scan_case(case: dict, dest: Path, *, clone: bool) -> dict:
    """单工程：克隆固定 → 双解析（计时/计内存/确定性）→ 规则 → 覆盖率。"""
    from eprj3_doctor.coverage import build_coverage
    from eprj3_doctor.project_parser import parse_eprj3_project
    from eprj3_doctor.rules import run_rules
    from eprj3_doctor.rules_config import load_rules_config

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    result: dict = {
        "schema_version": "eprj3-doctor.real-project-scan/v1",
        "name": case["name"],
        "url": case["url"],
        "revision": case["revision"][:7],
        "source_revision_full": case["revision"],
        "license": case["license"],
        "type": case["type"],
        "subdir": case["subdir"],
        "scanned_at": now,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "src": str(REPO / "src"),
            "memory_method": "tracemalloc 峰值（Python 堆分配，非 RSS）",
            "timing_method": "time.perf_counter；第二次解析不带 tracemalloc",
        },
        "status": "ok",
    }

    clone_dir, head, err = ensure_clone(case, dest, clone=clone)
    if err:
        result["status"] = "failed"
        result["error"] = err
        return result
    result["retrieved_at"] = now
    result["source_revision_full"] = head

    proj = clone_dir / case["subdir"] if case["subdir"] != "." else clone_dir
    if not proj.is_dir():
        result["status"] = "failed"
        result["error"] = f"工程子目录不存在: {proj}"
        return result
    result["project_tree_sha256"] = tree_sha256(proj)

    try:
        # 第一遍：tracemalloc 计峰值内存。
        tracemalloc.start()
        t0 = time.perf_counter()
        parsed_traced = parse_eprj3_project(proj)
        traced_seconds = time.perf_counter() - t0
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        # 第二遍：干净计时 + 确定性校验。
        t0 = time.perf_counter()
        parsed = parse_eprj3_project(proj)
        parse_seconds = time.perf_counter() - t0
        deterministic = parsed_traced.data["summary"] == parsed.data["summary"]

        ir = parsed.data
        cfg = load_rules_config(project_dir=proj)
        t0 = time.perf_counter()
        report = run_rules(ir, cfg)
        rules_seconds = time.perf_counter() - t0
        t0 = time.perf_counter()
        cov = build_coverage(ir, cfg, report)
        coverage_seconds = time.perf_counter() - t0
    except Exception as exc:  # 解析/规则崩溃如实记录，不中断批量。
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        result["status"] = "failed"
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["traceback"] = traceback.format_exc()
        return result

    summary = ir.get("summary", {})
    result.update(
        {
            "scale": {k: summary.get(k, 0) for k in SCALE_KEYS},
            "summary_full": summary,
            "parse_seconds": round(parse_seconds, 4),
            "parse_seconds_traced": round(traced_seconds, 4),
            "parse_peak_memory_bytes": peak,
            "parse_peak_memory_mib": round(peak / 1048576, 3),
            "rules_seconds": round(rules_seconds, 4),
            "coverage_seconds": round(coverage_seconds, 4),
            "parse_deterministic": deterministic,
            "coverage_status": cov.get("coverage_status"),
            "unknown_record_types": cov.get("unknown_record_types", {}),
            "documents_discovered": cov.get("documents_discovered"),
            "documents_parsed": cov.get("documents_parsed"),
            "records_encountered": cov.get("records_encountered"),
            "records_recognized": cov.get("records_recognized"),
            "parse_warnings": ir.get("parse_warnings", []),
            "skipped_objects": cov.get("skipped_objects", []),
            "board_association_unknown": cov.get("board_association_unknown", []),
            "rules_status": cov.get("rules", {}),
            "effective_config": cov.get("effective_config", {}),
            "findings_summary": report.get("summary", {}),
            "by_rule": report.get("summary", {}).get("by_rule", {}),
            "findings": report.get("findings", []),
            "bom": report.get("bom", {}),
        }
    )
    return result


def merge_analysis(out_file: Path, result: dict) -> dict:
    """保留旧扫描 JSON 中的人工分析字段。"""
    if out_file.is_file():
        try:
            old = json.loads(out_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            old = {}
        for key in ANALYSIS_KEYS:
            if key in old:
                result[key] = old[key]
    for key in ANALYSIS_KEYS:
        result.setdefault(
            key,
            {"status": "pending", "note": "lceda-pro 客户端抽检留待最终统一复测"}
            if key == "client_spotcheck"
            else [],
        )
    return result


def update_manifest(results: list[dict], manifest_path: Path) -> int:
    """追加新条目（保留旧条目，按 name 去重）。返回 manifest 总条目数。"""
    manifest = {"schema_version": "eprj3-doctor.real-projects/v1", "cases": []}
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    existing = {c.get("name") for c in manifest.get("cases", [])}
    added = 0
    for r in results:
        if r.get("status") != "ok" or r["name"] in existing:
            continue
        short = r["source_revision_full"][:7]
        name = r["name"]
        subdir = r["subdir"]
        entry = {
            "name": name,
            "url": r["url"],
            "revision": short,
            "license": r["license"],
            "type": r["type"],
            "expected_summary": r["scale"],
            "source_revision_full": r["source_revision_full"],
            "subdir": subdir,
            "retrieved_at": r["retrieved_at"],
            "project_tree_sha256": r["project_tree_sha256"],
            "reproduction_command": (
                f"git clone {r['url']} {name} && git -C {name} checkout {short} "
                f"&& eprj3-doctor check {name}/{subdir}"
            ),
        }
        manifest["cases"].append(entry)
        existing.add(name)
        added += 1
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"manifest: {manifest_path} (+{added}, total {len(manifest['cases'])})")
    return len(manifest["cases"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dest", default=str(REPO.parent / "real-projects-rc2"))
    ap.add_argument("--src", default=str(REPO / "src"))
    ap.add_argument("--out-dir", default=str(REPO / "docs" / "rc2-real-projects"))
    ap.add_argument("--manifest", default=str(REPO / "docs" / "real-projects-manifest.json"))
    ap.add_argument("--only", default="", help="逗号分隔的工程名过滤")
    ap.add_argument("--no-clone", action="store_true", help="缺失克隆时不自动克隆")
    ap.add_argument("--no-manifest", action="store_true", help="不更新 manifest")
    args = ap.parse_args()

    sys.path.insert(0, args.src)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    dest = Path(args.dest)
    dest.mkdir(parents=True, exist_ok=True)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    only = {s.strip() for s in args.only.split(",") if s.strip()}
    cases = [c for c in CASES if not only or c["name"] in only]
    results = []
    for case in cases:
        r = scan_case(case, dest, clone=not args.no_clone)
        out_file = out_dir / f"{case['name']}.json"
        r = merge_analysis(out_file, r)
        out_file.write_text(
            json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        results.append(r)
        if r["status"] == "ok":
            s = r["scale"]
            print(
                f"OK {r['name']}: {s['schematic_pages']}p/{s['schematic_device_components']}dev/"
                f"{s['pcb_pads']}pad/{s['pcb_tracks']}trk/{s['pcb_nets']}net "
                f"parse={r['parse_seconds']}s peak={r['parse_peak_memory_mib']}MiB "
                f"cov={r['coverage_status']} findings={r['findings_summary'].get('total_findings', 0)}"
                f"(E{r['findings_summary'].get('error', 0)}/W{r['findings_summary'].get('warning', 0)})"
            )
        else:
            print(f"FAIL {r['name']}: {r.get('error', '?')}")

    if not args.no_manifest:
        update_manifest(results, Path(args.manifest))
    failed = sum(1 for r in results if r["status"] != "ok")
    print(f"done: {len(results) - failed}/{len(results)} ok, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())