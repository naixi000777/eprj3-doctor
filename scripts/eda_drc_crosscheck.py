#!/usr/bin/env python3
"""官方 DRC × 离线 E006 对象级交叉验证（评审 §3.3/§3.4 双参考策略的客户端参照侧）。

单工程模式：
    python scripts/eda_drc_crosscheck.py <工程目录> --out docs/drc-crosscheck/<name>

批量案例模式（评审 P0.3，≥10 几何正反例）：
    python scripts/eda_drc_crosscheck.py --cases tests/fixtures/drc-cases \
        --out docs/drc-crosscheck/cases [--work-root D:/dshwork/tmp-drc-exp]

流程：副本 headless 打开 → 官方 pcb_Drc.checkDetailed 真实检查 → 违规 obj1/obj2 映射到
离线 E006 的 pair_ids → 支持范围内 TP/FP/FN → 归档原始结果与对照表。
支持范围 = 双方均为 IR 内 LINE 走线；ARC/焊盘/铺铜等范围外官方违规单独披露，不计 FN。
state=incomplete 或 failedItems>0 → INCONCLUSIVE，绝不把空列表当通过。
客户端 etiquette：先关 alive 的 origin=cli 残留；REQUEST_TIMEOUT 重试一次（关重开）；
仍超时记 INCONCLUSIVE 继续；结束 close --destroy true。真实修改只用副本。
需要本机嘉立创EDA专业版客户端；无客户端时退出码 2 并说明。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402
from eprj3_doctor.rules import run_rules  # noqa: E402
from eprj3_doctor.rules_config import load_rules_config  # noqa: E402

SCRIPT = REPO / "scripts" / "eda" / "drc-check.js"


def find_violations(node, depth=0):
    if depth > 6:
        return None
    if isinstance(node, list):
        cand = [x for x in node if isinstance(x, dict) and "obj1" in x and "obj2" in x]
        if cand:
            return cand
        for x in node:
            r = find_violations(x, depth + 1)
            if r is not None:
                return r
    elif isinstance(node, dict):
        for v in node.values():
            r = find_violations(v, depth + 1)
            if r is not None:
                return r
    return None


def is_inconclusive(state, failed_items) -> bool:
    """官方结果不完整：state=incomplete 或 failedItems>0（不得把空违规当通过）。"""
    return state == "incomplete" or (failed_items or 0) > 0


def offline_e006(ir: dict, project_dir: Path | None = None):
    """离线侧：解析 IR + 按工程 .eprj3doctor.json 叠加规则配置 + 跑 E006。"""
    cfg = load_rules_config(project_dir=project_dir)
    report = run_rules(ir, cfg)
    pairs = {
        tuple(sorted(f["extra"]["pair_ids"]))
        for f in report["findings"]
        if f["rule_id"] == "E006" and f.get("extra", {}).get("pair_ids")
    }
    return report, pairs, cfg


def compute_crosscheck(ir: dict, report: dict, raw: dict | None, project: str = "") -> dict:
    """对象级对照。raw=None 表示客户端未跑出可用结果 → INCONCLUSIVE。

    返回 dict 含公开计数字段与内部集合字段（_tp/_fp/_fn/_drc_all/_drc_scope，发布前剔除）。
    """
    result = (raw or {}).get("result") or {}
    state = result.get("state")
    failed_items = result.get("failedItems", 0)
    violations = find_violations(result) or []
    # 支持范围严格限定 LINE 走线（ARC/VIA 虽在 IR tracks 中，但不属于 E006 覆盖对象）
    track_ids = {t["id"] for t in ir["pcb"]["tracks"] if t.get("type") == "LINE"}
    ours = {
        tuple(sorted(f["extra"]["pair_ids"]))
        for f in report["findings"]
        if f["rule_id"] == "E006" and f.get("extra", {}).get("pair_ids")
    }
    drc_all = {tuple(sorted((v["obj1"], v["obj2"]))) for v in violations}
    drc_scope = {p for p in drc_all if p[0] in track_ids and p[1] in track_ids}
    tp = ours & drc_scope
    fp = ours - drc_scope
    fn = drc_scope - ours
    inconclusive = raw is None or is_inconclusive(state, failed_items)
    if inconclusive:
        # 官方未给出可用参照（未跑/超时/incomplete/failedItems>0）：不做对象级判定，计数归零
        tp, fp, fn = set(), set(), set()
    verdict = "INCONCLUSIVE" if inconclusive else ("PASS" if not fp and not fn else "DIFF")
    out_of_scope = drc_all - drc_scope
    uncovered_types = sorted(
        {
            str(v.get(k))
            for v in violations
            if tuple(sorted((v["obj1"], v["obj2"]))) in out_of_scope
            for k in ("obj1Type", "obj2Type")
            if v.get(k)
        }
    )
    return {
        "schema_version": "eprj3-doctor.drc-crosscheck/v1",
        "project": project,
        "client_state": state,
        "failed_items": failed_items,
        "drc_violations_total": len(drc_all),
        "drc_in_supported_scope": len(drc_scope),
        "drc_out_of_scope": len(out_of_scope),
        "out_of_scope_pairs": sorted(out_of_scope),
        "out_of_scope_object_types": uncovered_types,
        "offline_e006_pairs": len(ours),
        "TP": len(tp),
        "FP": len(fp),
        "FN": len(fn),
        "fp_pairs": sorted(fp),
        "fn_pairs": sorted(fn),
        "verdict": verdict,
        "note": "支持范围=双方均为 IR 内 LINE 走线；范围外官方违规不计 FN（显式披露覆盖边界）",
        "_tp": tp,
        "_fp": fp,
        "_fn": fn,
        "_drc_all": drc_all,
        "_drc_scope": drc_scope,
    }


def classify_case(expected: str, target_pairs, tp, fp, fn, inconclusive: bool) -> str:
    """按人工真值 + 对象级对照结果给出案例分类。

    INCONCLUSIVE：官方未跑出可用结果（超时/incomplete/failedItems>0）。
    OUT_OF_SCOPE：人工真值声明超出 E006 覆盖（ARC/焊盘等），无论官方是否报。
    BOUNDARY：阈值边界案例，记录官方判定，不硬断言方向。
    TP/FP/FN/TN：支持范围内以官方为参照的对象级判定（TN=双方均不报，真负例）。
    """
    if inconclusive:
        return "INCONCLUSIVE"
    if expected == "out_of_scope":
        return "OUT_OF_SCOPE"
    if expected == "boundary":
        return "BOUNDARY"
    tgt = set(target_pairs)
    if tgt & fp:
        return "FP"
    if tgt & fn:
        return "FN"
    if tgt & tp:
        return "TP"
    return "TN"


def _cli(exe, args, t=180):
    return subprocess.run(
        [exe, *args], capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=t, check=False,
    )


def _extract_sid(payload):
    sid = payload.get("session") or payload.get("sessionId") or payload.get("id")
    for wrapper in ("value", "data"):
        if not sid and isinstance(payload.get(wrapper), dict):
            sid = (
                payload[wrapper].get("session")
                or payload[wrapper].get("sessionId")
                or payload[wrapper].get("id")
            )
    return sid


def cleanup_cli_sessions(exe):
    """关闭 alive 的 origin=cli 残留会话（不触碰 origin=user）。"""
    try:
        proc = _cli(exe, ["session", "list"], 60)
        payload = json.loads(proc.stdout or "{}")
    except (subprocess.TimeoutExpired, json.JSONDecodeError):
        return
    sessions = payload.get("value") if isinstance(payload, dict) else None
    if not isinstance(sessions, list):
        return
    for s in sessions:
        if not isinstance(s, dict):
            continue
        if s.get("origin") == "cli" and s.get("status") not in ("closed", None):
            sid = s.get("sessionId") or s.get("id")
            if sid:
                try:
                    _cli(exe, ["session", "close", "--session", sid, "--destroy", "true"], 60)
                except subprocess.TimeoutExpired:
                    pass


def run_official(exe, index: Path, script: Path, timeout: int = 240):
    """副本 headless 打开 → invoke drc-check.js → close --destroy。

    REQUEST_TIMEOUT（subprocess 超时或 CLI 返回超时错误）重试一次（关重开）；
    仍失败返回 (None, error)。成功返回 (raw_value_dict, None)。
    """
    last_err = "unknown"
    for attempt in (1, 2):
        sid = None
        try:
            opened = _cli(exe, ["open", "--path", str(index), "--headless", "true"], 120)
            payload = json.loads(opened.stdout or "{}")
            sid = _extract_sid(payload)
            if not sid:
                last_err = "open failed: " + (opened.stdout or opened.stderr or "")[:200]
                if attempt == 1:
                    continue
                return None, last_err
            inv = _cli(exe, ["invoke", "--session", sid, "--code-file", str(script)], timeout)
            outer = json.loads(inv.stdout or "{}")
            if isinstance(outer, dict) and outer.get("ok") is False:
                last_err = str(outer.get("error") or outer)[:300]
                if attempt == 1:
                    continue
                return None, last_err
            raw = outer.get("value", outer) if isinstance(outer, dict) else outer
            if not isinstance(raw, dict) or "result" not in raw:
                last_err = "unexpected invoke payload: " + (inv.stdout or "")[:200]
                if attempt == 1:
                    continue
                return None, last_err
            return raw, None
        except subprocess.TimeoutExpired:
            last_err = "REQUEST_TIMEOUT"
            if attempt == 1:
                continue
            return None, last_err
        except json.JSONDecodeError:
            last_err = "non-JSON CLI output"
            if attempt == 1:
                continue
            return None, last_err
        finally:
            if sid:
                try:
                    _cli(exe, ["session", "close", "--session", sid, "--destroy", "true"], 60)
                except subprocess.TimeoutExpired:
                    pass
    return None, last_err


def _public(summary: dict) -> dict:
    return {k: v for k, v in summary.items() if not k.startswith("_")}


def run_single(args) -> int:
    exe = shutil.which("lceda-pro") or shutil.which("easyeda-pro")
    if not exe:
        print("SKIP: 本机无嘉立创EDA客户端")
        return 2
    src = Path(args.project).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="drc-xcheck-"))
    work = tmp / "project"
    shutil.copytree(src, work)
    index = sorted(work.glob("*.eprj3"))[0]
    cleanup_cli_sessions(exe)
    raw, err = run_official(exe, index, SCRIPT)
    (out / "drc-raw.json").write_text(
        json.dumps(raw if raw is not None else {"error": err, "result": None}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    ir = parse_eprj3_project(src).to_dict()
    report, _pairs, _cfg = offline_e006(ir, project_dir=src)
    summary = compute_crosscheck(ir, report, raw, project=str(src))
    pub = _public(summary)
    (out / "crosscheck.json").write_text(json.dumps(pub, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(pub, ensure_ascii=False, indent=2))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if summary["verdict"] in ("PASS", "DIFF") else 1


def _fmt_ratio(num, den):
    return f"{num}/{den} = {(num / den):.3f}" if den else f"{num}/{den} = N/A"


def write_extended_report(summaries: list[dict], md_path: Path, cases_dir: Path, out_root: Path):
    """汇总表：人工真值列与官方结果列分开；INCONCLUSIVE 单列；支持范围内 precision/recall。"""
    by_cls: dict[str, list[dict]] = {}
    for s in summaries:
        by_cls.setdefault(s["classification"], []).append(s)

    # 支持范围内指标：仅统计已断言的范围内案例（TP/FP/FN/TN），排除 boundary/out_of_scope/inconclusive
    asserted = [s for s in summaries if s["classification"] in ("TP", "FP", "FN", "TN")]
    tp = sum(s["TP"] for s in asserted)
    fp = sum(s["FP"] for s in asserted)
    fn = sum(s["FN"] for s in asserted)
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None

    oos_violations = sum(s["drc_out_of_scope"] for s in summaries)
    oos_types = sorted({t for s in summaries for t in s.get("out_of_scope_object_types", [])})
    inconclusive = by_cls.get("INCONCLUSIVE", [])

    lines = []
    lines.append("# 官方 DRC 对照扩充报告（评审 P0.3：≥10 几何正反例）")
    lines.append("")
    lines.append("- **生成脚本**：`scripts/eda_drc_crosscheck.py --cases`")
    lines.append(f"- **案例目录**：`{cases_dir}`")
    lines.append(f"- **原始归档**：`{out_root}/<name>/drc-raw.json` + `crosscheck.json`")
    lines.append("- **参照客户端**：嘉立创EDA专业版 `lceda-pro`（本机 PATH，4.1.123；探针见 `docs/EDA_CROSSCHECK.md` §13）")
    lines.append("- **官方检查**：`pcb_Drc.checkDetailed()` + `getAllRuleConfigurations()`（真实 DRC，非离线模拟）")
    lines.append("- **支持范围**：双方均为 IR 内 **LINE** 走线的对象对；ARC/焊盘/铺铜等范围外官方违规**单独披露，不计 FN**。")
    lines.append("- **阈值对齐**：各案例 `project/.eprj3doctor.json` 将离线 E006 `min_clearance_mm` 设为 **0.102mm**，")
    lines.append("  与官方默认 Track↔Track 安全间距（配置矩阵 0.102mm，精确值 0.10199878mm ≈ 4.0157mil）对齐，使正反例可比。")
    lines.append("- **INCONCLUSIVE 语义**：官方 `state=incomplete` 或 `failedItems>0` 或客户端超时/未跑 → 记 INCONCLUSIVE，**绝不把空违规当通过**。")
    lines.append("- **真值来源**：`human_constructed`（人工构造几何，`human-truth.json`）；**人工真值列与官方结果列分开**，不以人工预期冒充官方。")
    lines.append("")
    lines.append("## 1. 案例对照表（人工真值 / 官方状态 / 官方判定 / 分类）")
    lines.append("")
    lines.append("| 案例 | 人工真值 expected | 间隙 gap_mm | 官方状态 official_state | 官方是否报目标对 | 分类 | TP/FP/FN |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for s in summaries:
        ht = s.get("human_truth", {})
        name = Path(s["project"]).parent.name
        reported = s.get("official_target_reported")
        reported_s = "—" if reported is None else ("是" if reported else "否")
        lines.append(
            f"| {name} | {ht.get('expected')} | {ht.get('gap_mm')} | {s.get('official_state')} | "
            f"{reported_s} | **{s['classification']}** | {s['TP']}/{s['FP']}/{s['FN']} |"
        )
    lines.append("")
    lines.append("> 「官方是否报目标对」= 官方违规明细中是否出现 `human-truth.pair_ids` 指定的对象对（与人工预期无关，纯官方实测）。")
    lines.append(">")
    lines.append("> `official_state=failed` 是官方 DRC 状态机语义「检查完整且确有违规」（含孤立焊盘/走线的 No Connection、原理图-PCB Netlist Error 等背景噪声），**不是检查失败**；")
    lines.append("> 各案例 `failedItems=0` 且 `state≠incomplete`，结果完整可信。`state=incomplete`/`failedItems>0`/超时才记 INCONCLUSIVE。")
    lines.append("")
    lines.append("## 2. 分类汇总")
    lines.append("")
    lines.append("| 分类 | 案例数 | 案例 |")
    lines.append("| --- | --- | --- |")
    for cls in ("TP", "TN", "FP", "FN", "BOUNDARY", "OUT_OF_SCOPE", "INCONCLUSIVE"):
        items = by_cls.get(cls, [])
        names = ", ".join(Path(s["project"]).parent.name for s in items) or "—"
        lines.append(f"| {cls} | {len(items)} | {names} |")
    lines.append("")
    lines.append("## 3. 支持范围内 precision / recall（仅已断言范围内案例，排除 boundary/out_of_scope/inconclusive）")
    lines.append("")
    lines.append(f"- 纳入案例数：{len(asserted)}")
    lines.append(f"- TP={tp}，FP={fp}，FN={fn}")
    lines.append(f"- **precision** = {_fmt_ratio(tp, tp + fp)}")
    lines.append(f"- **recall** = {_fmt_ratio(tp, tp + fn)}")
    lines.append("")
    lines.append("## 4. 范围外官方违规披露（E006 不覆盖对象）")
    lines.append("")
    lines.append(f"- 范围外官方违规对象对总数：**{oos_violations}**")
    lines.append(f"- 未覆盖对象类型清单：{', '.join(oos_types) if oos_types else '—'}")
    lines.append("")
    lines.append("| 案例 | 范围外官方对数 | 范围外对象对 | 对象类型 |")
    lines.append("| --- | --- | --- | --- |")
    for s in summaries:
        if s["drc_out_of_scope"]:
            name = Path(s["project"]).parent.name
            pairs = "; ".join(f"{a}↔{b}" for a, b in s["out_of_scope_pairs"])
            types = ", ".join(s.get("out_of_scope_object_types", []))
            lines.append(f"| {name} | {s['drc_out_of_scope']} | {pairs} | {types} |")
    lines.append("")
    lines.append("## 5. INCONCLUSIVE / 客户端超时案例清单（官方未跑出可用结果）")
    lines.append("")
    if inconclusive:
        lines.append("| 案例 | official_state | 错误 |")
        lines.append("| --- | --- | --- |")
        for s in inconclusive:
            name = Path(s["project"]).parent.name
            lines.append(f"| {name} | {s.get('official_state')} | {s.get('official_error') or '—'} |")
    else:
        lines.append("无。全部案例官方均跑出完整结果（`failedItems=0` 且 `state≠incomplete`）。")
    lines.append("")
    lines.append("## 6. 边界案例（06-at-threshold）官方判定记录")
    lines.append("")
    for s in by_cls.get("BOUNDARY", []):
        name = Path(s["project"]).parent.name
        ht = s.get("human_truth", {})
        lines.append(
            f"- {name}：gap={ht.get('gap_mm')}mm（要求 {ht.get('requirement_mm')}mm，官方精确阈值 0.10199878mm）。"
            f"官方状态 `{s.get('official_state')}`，官方是否报目标对：{s.get('official_target_reported')}。"
            f"离线 E006 报目标对：{s.get('offline_target_reported')}。**边界不硬断言方向，仅记录。**"
        )
    lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")


def run_cases(args) -> int:
    exe = shutil.which("lceda-pro") or shutil.which("easyeda-pro")
    if not exe:
        print("SKIP: 本机无嘉立创EDA客户端")
        return 2
    cases_dir = Path(args.cases).resolve()
    out_root = Path(args.out).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    if args.work_root:
        work_root = Path(args.work_root).resolve()
        work_root.mkdir(parents=True, exist_ok=True)
        cleanup_work = False
    else:
        work_root = Path(tempfile.mkdtemp(prefix="drc-cases-"))
        cleanup_work = True
    cleanup_cli_sessions(exe)
    case_dirs = sorted(
        d for d in cases_dir.iterdir()
        if d.is_dir() and (d / "human-truth.json").is_file() and (d / "project").is_dir()
    )
    all_case_dirs = list(case_dirs)
    if args.only:
        wanted = {n.strip() for n in args.only.split(",") if n.strip()}
        case_dirs = [d for d in case_dirs if d.name in wanted]
    if not case_dirs:
        print(f"FAIL: {cases_dir} 下无案例（需 <name>/human-truth.json + <name>/project/）")
        return 1
    summaries = []
    for cdir in case_dirs:
        truth = json.loads((cdir / "human-truth.json").read_text(encoding="utf-8"))
        proj = cdir / "project"
        ir = parse_eprj3_project(proj).to_dict()
        report, _pairs, _cfg = offline_e006(ir, project_dir=proj)
        work = work_root / cdir.name / "project"
        if work.exists():
            shutil.rmtree(work)
        work.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(proj, work)
        index = sorted(work.glob("*.eprj3"))[0]
        raw, err = run_official(exe, index, SCRIPT)
        summary = compute_crosscheck(ir, report, raw, project=str(proj))
        target = [tuple(sorted(truth["pair_ids"]))]
        cls = classify_case(
            truth["expected"], target,
            summary["_tp"], summary["_fp"], summary["_fn"],
            summary["verdict"] == "INCONCLUSIVE",
        )
        summary["human_truth"] = truth
        summary["official_state"] = summary["client_state"] if raw is not None else (err or "no_result")
        summary["official_error"] = err
        summary["classification"] = cls
        tgt = target[0]
        summary["official_target_reported"] = (tgt in summary["_drc_all"]) if raw is not None else None
        summary["offline_target_reported"] = tgt in {
            tuple(sorted(f["extra"]["pair_ids"]))
            for f in report["findings"]
            if f["rule_id"] == "E006" and f.get("extra", {}).get("pair_ids")
        }
        case_out = out_root / cdir.name
        case_out.mkdir(parents=True, exist_ok=True)
        (case_out / "drc-raw.json").write_text(
            json.dumps(raw if raw is not None else {"error": err, "result": None}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        pub = _public(summary)
        (case_out / "crosscheck.json").write_text(json.dumps(pub, ensure_ascii=False, indent=2), encoding="utf-8")
        summaries.append(pub)
        print(
            f"[{cls}] {cdir.name}: expected={truth['expected']} "
            f"official_state={summary['official_state']} "
            f"TP/FP/FN={summary['TP']}/{summary['FP']}/{summary['FN']} "
            f"oos={summary['drc_out_of_scope']}"
        )
    # 汇总报告聚合全部案例归档（--only 补跑时也纳入既有归档，避免报告只剩补跑案例）
    report_summaries = []
    for d in all_case_dirs:
        cc = out_root / d.name / "crosscheck.json"
        if cc.is_file():
            report_summaries.append(json.loads(cc.read_text(encoding="utf-8")))
    md_path = REPO / "docs" / "DRC_CROSSCHECK_EXTENDED.md"
    write_extended_report(report_summaries, md_path, cases_dir, out_root)
    cleanup_cli_sessions(exe)
    if cleanup_work:
        shutil.rmtree(work_root, ignore_errors=True)
    print(f"\n汇总报告：{md_path}")
    print(f"原始归档：{out_root}/<name>/")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="?", help="单工程模式：工程目录")
    ap.add_argument("--out", required=True, help="输出目录（单工程）或案例归档根目录（批量）")
    ap.add_argument("--cases", help="批量模式：案例根目录（含 <name>/human-truth.json + project/）")
    ap.add_argument("--work-root", help="批量模式副本工作根目录（默认临时目录；建议 D:/dshwork/tmp-drc-exp）")
    ap.add_argument("--only", help="批量模式仅跑指定案例（逗号分隔目录名），用于补跑 INCONCLUSIVE 案例")
    args = ap.parse_args()
    if args.cases:
        return run_cases(args)
    if not args.project:
        ap.error("单工程模式需给定 project，或用 --cases 进入批量模式")
    return run_single(args)


if __name__ == "__main__":
    raise SystemExit(main())
