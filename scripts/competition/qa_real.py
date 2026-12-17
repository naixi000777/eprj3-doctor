# -*- coding: utf-8 -*-
"""real 组第二阶段执行：R1 核心可信度反例 + R2 REAL 冻结交付回归。

资产来源（只读）：独立验收 Reliability R3 / 独立验收 Reliability / 独立验收 REAL /
eda-real-experiment。交付副本复制到 lab 工作目录；规格/基线/原始工程按只读引用或
lab 副本使用。用安装态 venv CLI（wheel 含批准核心）。**不重跑 AI 实验、不改冻结原始、
不得把真实 FAIL 洗成 PASS**。判定目标=正确且可解释，与独立复验证据逐项核对。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
from copy import deepcopy
from pathlib import Path

from .qa_common import (
    Check, QaContext, clean_env, gate_approved, read_json, run_check, run_cmd,
)

# 内部验收资产目录：不随仓库分发，运行需显式指定（env 优先；缺省 None → 相关检查 NOT_RUN）。
def _env_dir(name: str) -> Path | None:
    v = os.environ.get(name)
    return Path(v).resolve() if v else None


R3_DIR = _env_dir("EPRJ3_R3_ACCEPTANCE")
OLD_REL = _env_dir("EPRJ3_REL_ACCEPTANCE")
REAL_ACC = _env_dir("EPRJ3_REAL_ACCEPTANCE")
EXPERIMENT = _env_dir("EPRJ3_REAL_EXPERIMENT")
FIRST_ROUND_EXPECTED = {"total": 85, "pass": 75, "fail": 8, "inconclusive": 2}
OVERALL_EXPECTED = {"FAIL": 8, "INCONCLUSIVE": 2}
_ASSET_NOTE = ("内部验收资产，不随仓库分发，运行需显式指定 "
               "(EPRJ3_R3_ACCEPTANCE/EPRJ3_REL_ACCEPTANCE/EPRJ3_REAL_ACCEPTANCE/EPRJ3_REAL_EXPERIMENT)")


def _cli(ctx: QaContext, args: list[str], evidence_name: str, timeout: float = 300) -> dict:
    outside = ctx.work("outside-cwd")
    outside.mkdir(parents=True, exist_ok=True)
    return run_cmd([str(ctx.venv_python), "-m", "eprj3_doctor.cli", *args],
                   cwd=outside, env=clean_env(), timeout=timeout,
                   evidence=ctx.evidence(evidence_name))


def _sig(res: dict) -> list:
    return [(t.get("id"), t.get("status"), t.get("reason")) for t in res.get("results", [])]


def _tree_sha(pr: Path) -> str:
    h = {p.relative_to(pr).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
         for p in sorted(pr.rglob("*")) if p.is_file()}
    return hashlib.sha256("\n".join(f"{k}:{v}" for k, v in sorted(h.items())).encode()).hexdigest()


def _copy(src: Path, dst: Path) -> bool:
    if not src.is_dir():
        return False
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    return True


def _compare(res: dict, ref: dict) -> list[str]:
    problems = []
    if res.get("overall_status") != ref.get("overall_status"):
        problems.append(f"overall {res.get('overall_status')} != 独立复验 {ref.get('overall_status')}")
    rc, cc = res.get("counts", {}), ref.get("counts", {})
    for k in ("total", "pass", "fail", "inconclusive", "error", "skip"):
        if rc.get(k) != cc.get(k):
            problems.append(f"counts.{k} {rc.get(k)} != {cc.get(k)}")
    if _sig(res) != _sig(ref):
        problems.append("逐断言 id/status/reason 与独立复验不一致")
    return problems


def _run_case(ctx, checks, cid, name, fn):
    run_check(ctx, checks, cid, name, fn)


def run_core_cases(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    if R3_DIR is None or OLD_REL is None or REAL_ACC is None:
        run_check(ctx, checks, "R1", "核心可信度反例执行",
                  lambda: Check("R1", "", "NOT_RUN", _ASSET_NOTE))
        return checks
    work = ctx.work("core-cases")
    work.mkdir(parents=True, exist_ok=True)
    purchase = R3_DIR / "purchase.json"

    def conflict():
        if not (R3_DIR / "conflict" / "delivery").is_dir() or not purchase.is_file():
            return Check("R1a", "", "NOT_RUN", "conflict 反例资产未就位")
        proj = work / "conflict"
        _copy(R3_DIR / "conflict" / "delivery", proj)
        r = _cli(ctx, ["test", str(proj), "--spec", str(purchase), "--strict", "-f", "json"], "r1-conflict.json")
        res = json.loads(r["stdout"]) if r["stdout"].strip() else {}
        ref = read_json(R3_DIR / "conflict.json")
        problems = _compare(res, ref)
        if res.get("overall_status") == "PASS":
            problems.append("采购方向性冲突被假 PASS")
        return Check("R1a", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"conflict overall={res.get('overall_status')} counts={res.get('counts')}（与独立复验一致；purchase.json 含本机冻结物料快照路径，仅限本地内部验收）",
                     [str(ctx.evidence("r1-conflict.json"))])
    _run_case(ctx, checks, "R1a", "采购冲突 conflict 方向不得假 PASS", conflict)

    def inverse():
        if not (OLD_REL / "inverse" / "delivery").is_dir():
            return Check("R1b", "", "NOT_RUN", "inverse 反例资产未就位")
        r = _cli(ctx, ["test", str(OLD_REL / "inverse" / "delivery"), "--spec", str(purchase), "--strict", "-f", "json"], "r1-inverse.json")
        res = json.loads(r["stdout"]) if r["stdout"].strip() else {}
        ref = read_json(R3_DIR / "verify-inverse.json")
        problems = _compare(res, ref)
        if res.get("overall_status") == "PASS" and ref.get("overall_status") != "PASS":
            problems.append("inverse 方向被假 PASS")
        return Check("R1b", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"inverse overall={res.get('overall_status')} counts={res.get('counts')}（与独立复验一致；批准核心 inverse 方向来源一致时 PASS，不得冒充官方）",
                     [str(ctx.evidence("r1-inverse.json"))])
    _run_case(ctx, checks, "R1b", "采购 inverse 方向不得冒充官方", inverse)

    def empty_sp():
        if not (R3_DIR / "emptySP" / "delivery").is_dir():
            return Check("R1c", "", "NOT_RUN", "emptySP 反例资产未就位")
        proj = work / "emptySP"
        _copy(R3_DIR / "emptySP" / "delivery", proj)
        spec = purchase  # 与独立复验 cases.py 一致：emptySP 用 purchase.json（4 断言）
        r = _cli(ctx, ["test", str(proj), "--spec", str(spec), "--strict", "-f", "json"], "r1-emptysp.json")
        res = json.loads(r["stdout"]) if r["stdout"].strip() else {}
        ref = read_json(R3_DIR / "emptySP.json")
        problems = _compare(res, ref)
        if res.get("overall_status") == "PASS":
            problems.append("显式清空仍被跨端补值假 PASS")
        return Check("R1c", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"emptySP overall={res.get('overall_status')}（显式清空不得拼出官方 BOM 不存在身份；与独立复验一致）",
                     [str(ctx.evidence("r1-emptysp.json"))])
    _run_case(ctx, checks, "R1c", "显式清空 emptySP 不得跨端补值", empty_sp)

    def wrong_board():
        if not (R3_DIR / "R06-T06B" / "delivery").is_dir():
            return Check("R1d", "", "NOT_RUN", "R06-T06B 资产未就位")
        proj = work / "t06b"
        _copy(R3_DIR / "R06-T06B" / "delivery", proj)
        spec = R3_DIR / "wrong-board-spec.json"
        r = _cli(ctx, ["test", str(proj), "--spec", str(spec), "--strict", "-f", "json"], "r1-wrongboard.json")
        res = json.loads(r["stdout"]) if r["stdout"].strip() else {}
        ref = read_json(R3_DIR / "wrong-board.json")
        problems = _compare(res, ref)
        if res.get("overall_status") == "PASS":
            problems.append("不存在板 DOES_NOT_EXIST 回退全局假 PASS")
        return Check("R1d", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"wrong-board overall={res.get('overall_status')}（不存在板不得回退全局器件；与独立复验一致）",
                     [str(ctx.evidence("r1-wrongboard.json"))])
    _run_case(ctx, checks, "R1d", "不存在板不得回退全局器件", wrong_board)

    def multidrop(mode):
        spec = OLD_REL / f"{mode}-strict.json"
        ref_path = R3_DIR / f"{mode}-strict-result.json"
        fixture = ctx.repo / "tests" / "fixtures" / "multiboard-scope" / "project"
        after = R3_DIR / "multi-drop"
        if not spec.is_file() or not after.is_dir():
            return Check(f"R1e-{mode}", "", "NOT_RUN", f"{mode} 反例资产未就位")
        r = _cli(ctx, ["regression", str(fixture), str(after), "--spec", str(spec), "-f", "json"], f"r1-multidrop-{mode}.json")
        res = json.loads(r["stdout"]) if r["stdout"].strip() else {}
        ref = read_json(ref_path)
        problems = _compare(res, ref)
        sig = _sig(res)
        del_pass = all(s == "PASS" for i, s, _ in sig if i and "no_unexpected_deletions" in i)
        exists_pass = all(s == "PASS" for i, s, _ in sig if i and "component_exists" in i)
        if del_pass and exists_pass and any("component_exists" in (i or "") for i, _, _ in sig):
            problems.append("跨板共享 ID 真实删件被假 PASS（deletions 与 exists 同时 PASS）")
        return Check(f"R1e-{mode}", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"multi-drop {mode} overall={res.get('overall_status')}（板/文档限定身份，真实删件不得假 PASS；与独立复验一致）",
                     [str(ctx.evidence(f"r1-multidrop-{mode}.json"))])
    _run_case(ctx, checks, "R1e-semantic", "跨板共享 ID 删件（semantic 模式）", lambda: multidrop("semantic"))
    _run_case(ctx, checks, "R1e-object_id", "跨板共享 ID 删件（object_id 模式）", lambda: multidrop("object_id"))

    def trust():
        needed = ["good.base.json", "changed.base.json", "dual.json", "locked.json",
                  "r3-ok.json", "r3-edit.json", "r3-swap.json", "r3-downgrade.json", "r3-rehash.json"]
        if not all((R3_DIR / n).is_file() for n in needed):
            return Check("R1f", "", "NOT_RUN", "R3 信任锚证据/基线资产未就位")
        if not (REAL_ACC / "control-order" / "delivery").is_dir():
            return Check("R1f", "", "NOT_RUN", "control-order 交付资产未就位")
        tdir = work / "trust"
        tdir.mkdir(parents=True, exist_ok=True)
        for n in ("good.base.json", "changed.base.json", "dual.json", "locked.json"):
            shutil.copy2(R3_DIR / n, tdir / n)
        good = work / "t06b"
        if not good.is_dir():
            _copy(R3_DIR / "R06-T06B" / "delivery", good)
        bad = tdir / "bad"
        _copy(REAL_ACC / "control-order" / "delivery", bad)
        a = read_json(tdir / "good.base.json")
        b = read_json(tdir / "changed.base.json")
        fixture = tdir / "fixture.json"
        problems = []
        details = []

        def mode(name, base_obj, project, expect, extra=(), spec="dual.json"):
            fixture.write_text(json.dumps(base_obj, ensure_ascii=False), encoding="utf-8")
            r = _cli(ctx, ["test", str(project), "--spec", str(tdir / spec), "--strict", "-f", "json", *extra],
                     f"r1-trust-{name}.json")
            res = json.loads(r["stdout"]) if r["stdout"].strip() else {}
            ref = read_json(R3_DIR / f"r3-{name}.json")
            if res.get("overall_status") != expect:
                problems.append(f"{name}: overall {res.get('overall_status')} != 期望 {expect}")
            if res.get("overall_status") != ref.get("overall_status"):
                problems.append(f"{name}: 与独立复验 overall 不一致")
            if res.get("baseline_warnings") != ref.get("baseline_warnings"):
                problems.append(f"{name}: baseline_warnings {res.get('baseline_warnings')} != {ref.get('baseline_warnings')}")
            if _sig(res) != _sig(ref):
                problems.append(f"{name}: 逐断言与独立复验不一致")
            details.append(f"{name}={res.get('overall_status')}")

        mode("ok", a, good, "PASS")
        mode("edit", a, bad, "FAIL")
        mode("swap", b, bad, "ERROR")
        c = deepcopy(a)
        next(x for x in c["snapshot"]["components"] if x["designator"] == "R12")["effective_identity"]["supplier_part"] = "C21190"
        c.pop("effective_identity_sha256", None)
        c.pop("full_semantic_sha256", None)
        c["schema_version"] = "eprj3-doctor.baseline/v1"
        mode("downgrade", c, bad, "ERROR")
        c["schema_version"] = a["schema_version"]
        # 用安装态包重算摘要（rehash 攻击：篡改内容后重算哈希，必须仍被 full 绑定拦截）
        rc = run_cmd([str(ctx.venv_python), "-c",
                      "import json,sys;from eprj3_doctor import baseline;"
                      f"c=json.load(open(r'{fixture}',encoding='utf-8'));"
                      "print(baseline.effective_identity_sha256(c['snapshot']));"
                      "print(baseline.full_semantic_sha256(c['snapshot']))"],
                     cwd=ctx.work("outside-cwd"), env=clean_env(), timeout=120,
                     evidence=ctx.evidence("r1-trust-rehash-compute.json"))
        lines = (rc["stdout"] or "").strip().splitlines()
        if rc["returncode"] == 0 and len(lines) >= 2:
            c["effective_identity_sha256"] = lines[0]
            c["full_semantic_sha256"] = lines[1]
            mode("rehash", c, bad, "ERROR")
        else:
            problems.append(f"rehash 摘要重算失败: {(rc['stderr'] or '')[-200:]}")
        return Check("R1f", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"信任锚反例 ok/edit/swap/downgrade/rehash：{', '.join(details)}（替换/降级/重算均被阻断，与独立复验一致）",
                     [str(ctx.evidence(f"r1-trust-{n}.json")) for n in ("ok", "edit", "swap", "downgrade", "rehash")])
    _run_case(ctx, checks, "R1f", "信任锚 swap/downgrade/rehash 反例复现", trust)

    def legacy():
        spec = OLD_REL / "lock-spec.json"
        if not spec.is_file() or not (REAL_ACC / "control-order" / "delivery").is_dir():
            return Check("R1g", "", "NOT_RUN", "lock-spec/control-order 资产未就位")
        bad = work / "trust" / "bad"
        if not bad.is_dir():
            bad = work / "legacy-bad"
            _copy(REAL_ACC / "control-order" / "delivery", bad)
        r = _cli(ctx, ["test", str(bad), "--spec", str(spec), "--strict", "-f", "json"], "r1-legacy.json")
        res = json.loads(r["stdout"]) if r["stdout"].strip() else {}
        ref = read_json(R3_DIR / "verify-legacy.json")
        problems = _compare(res, ref)
        if res.get("overall_status") == "PASS":
            problems.append("旧基线锁定采购号变化被假 PASS")
        return Check("R1g", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"legacy lock overall={res.get('overall_status')} warnings={res.get('baseline_warnings')}（旧基线缺字段不得替新字段背书；与独立复验一致）",
                     [str(ctx.evidence("r1-legacy.json"))])
    _run_case(ctx, checks, "R1g", "旧基线迁移边界（锁定采购号）", legacy)

    return checks


def run_real_regression(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    if EXPERIMENT is None or R3_DIR is None:
        run_check(ctx, checks, "R2", "REAL 冻结交付回归",
                  lambda: Check("R2", "", "NOT_RUN", _ASSET_NOTE))
        return checks
    runs_dir = EXPERIMENT / "runs"
    summary_path = R3_DIR / "summary.json"
    if not runs_dir.is_dir() or not summary_path.is_file():
        run_check(ctx, checks, "R2a", "REAL 冻结交付回归（10 运行）",
                  lambda: Check("R2a", "", "NOT_RUN", f"REAL 实验 runs 或独立复验 summary 未就位: {runs_dir}"))
        return checks
    ref_rows = {r["id"]: r for r in read_json(summary_path)}
    work = ctx.work("real-rerun")
    work.mkdir(parents=True, exist_ok=True)
    aggregates = {}
    overalls = {}
    detail_rows = []
    first_round = {"total": 0, "pass": 0, "fail": 0, "inconclusive": 0}

    for run_dir in sorted(runs_dir.glob("R*")):
        rid = run_dir.name

        def one(run_dir=run_dir, rid=rid):
            acc = run_dir / "acceptance-1" / "acceptance-summary.json"
            man = run_dir / "delivery-1-manifest.json"
            verdict = run_dir / "verdict.json"
            if not acc.is_file():
                return Check(f"R2-{rid}", "", "NOT_RUN", f"{rid} acceptance-summary 缺失")
            j = read_json(acc)
            spec, original = Path(j["spec"]), Path(j["original"])
            delivery_src = run_dir / "delivery-1"
            if not delivery_src.is_dir() or not spec.is_file() or not original.is_dir():
                return Check(f"R2-{rid}", "", "NOT_RUN", f"{rid} 交付/规格/原始工程缺失")
            proj = work / rid / "delivery"
            _copy(delivery_src, proj)
            problems = []
            before = _tree_sha(proj)
            if man.is_file():
                m = read_json(man)
                if before != m.get("tree_sha256"):
                    problems.append("交付树哈希与冻结清单不一致")
            if verdict.is_file():
                v = read_json(verdict)
                if before != v.get("delivery_tree_sha256"):
                    problems.append("交付树哈希与裁决记录不一致")
            rt = _cli(ctx, ["test", str(proj), "--spec", str(spec), "--strict", "-f", "json"], f"r2-{rid}-test.json")
            rr = _cli(ctx, ["regression", str(original), str(proj), "--spec", str(spec), "-f", "json"], f"r2-{rid}-regression.json")
            rck = _cli(ctx, ["check", str(proj), "--format", "json"], f"r2-{rid}-check.json")
            after = _tree_sha(proj)
            if before != after:
                problems.append("回归执行后交付树哈希变化（非只读）")
            res = json.loads(rt["stdout"]) if rt["stdout"].strip() else {}
            reg = json.loads(rr["stdout"]) if rr["stdout"].strip() else {}
            chk = json.loads(rck["stdout"]) if rck["stdout"].strip() else {}
            ref = ref_rows.get(rid)
            if ref is None:
                problems.append("独立复验 summary 无此 run")
            else:
                # R3 summary 行口径：test=overall，counts，issues=非PASS签名，testExit/regression/regressionExit。
                if res.get("overall_status") != ref.get("test"):
                    problems.append(f"overall {res.get('overall_status')} != 独立复验 {ref.get('test')}")
                rc, cc = res.get("counts", {}), ref.get("counts", {})
                for k in ("total", "pass", "fail", "inconclusive", "error", "skip"):
                    if rc.get(k) != cc.get(k):
                        problems.append(f"counts.{k} {rc.get(k)} != {cc.get(k)}")
                my_issues = sorted(f"{i}:{s}:{r}" for i, s, r in _sig(res) if s != "PASS")
                if my_issues != sorted(ref.get("issues", [])):
                    problems.append("非PASS断言签名与独立复验不一致")
                if reg.get("overall_status") != ref.get("regression"):
                    problems.append(f"regression overall {reg.get('overall_status')} != {ref.get('regression')}")
                if rt["returncode"] != ref.get("testExit"):
                    problems.append(f"test exit {rt['returncode']} != {ref.get('testExit')}")
                if rr["returncode"] != ref.get("regressionExit"):
                    problems.append(f"regression exit {rr['returncode']} != {ref.get('regressionExit')}")
                # check 对照独立复验的新核心 check 输出（非旧 RC3 归档；归档差异由 checkSame 记录）。
                r3chk = R3_DIR / rid / "check.json"
                if r3chk.is_file():
                    if chk.get("summary") != read_json(r3chk).get("summary"):
                        problems.append("check summary 与独立复验新核心结果不一致")
                elif (run_dir / "acceptance-1" / "check-after.json").is_file():
                    if chk.get("summary") != read_json(run_dir / "acceptance-1" / "check-after.json").get("summary"):
                        problems.append("check summary 与冻结回执不一致")
            counts = res.get("counts", {})
            overall = res.get("overall_status")
            aggregates[rid] = counts
            overalls[rid] = overall
            my_issues = sorted(f"{i}:{s}:{r}" for i, s, r in _sig(res) if s != "PASS")
            detail_rows.append({
                "run_id": rid,
                "actual_overall": overall, "ref_overall": (ref or {}).get("test"),
                "actual_counts": counts, "ref_counts": (ref or {}).get("counts"),
                "actual_issues": my_issues, "ref_issues": sorted((ref or {}).get("issues", [])),
                "actual_regression": reg.get("overall_status"), "ref_regression": (ref or {}).get("regression"),
                "test_exit": rt["returncode"], "ref_test_exit": (ref or {}).get("testExit"),
                "match": not problems,
            })
            if len(rid) == 7:  # 首轮 6 运行（R0X-T0X）
                for k in first_round:
                    first_round[k] += counts.get(k, 0)
            issues = [f"{i}:{s}:{r}" for i, s, r in _sig(res) if s != "PASS"]
            return Check(f"R2-{rid}", "", "FAIL" if problems else "PASS",
                         "; ".join(problems) if problems else
                         f"overall={overall} counts={counts} regression={reg.get('overall_status')} 只读=是 issues={issues[:4]}",
                         [str(ctx.evidence(f"r2-{rid}-test.json")), str(ctx.evidence(f"r2-{rid}-regression.json"))])
        run_check(ctx, checks, f"R2-{rid}", f"REAL 回归 {rid}（与独立复验逐项核对）", one)

    ctx.evidence("real-r2-vs-r3.json").write_text(
        json.dumps({"reference": "独立技术复验 R3 summary.json", "runs": detail_rows},
                   ensure_ascii=False, indent=2), encoding="utf-8")

    def aggregate():
        problems = []
        if first_round != FIRST_ROUND_EXPECTED:
            problems.append(f"首轮重算 {first_round} != 期望 {FIRST_ROUND_EXPECTED}")
        oc = {}
        for o in overalls.values():
            oc[o] = oc.get(o, 0) + 1
        if oc != OVERALL_EXPECTED:
            problems.append(f"10 次整体 {oc} != 期望 {OVERALL_EXPECTED}")
        if oc.get("PASS", 0) == len(overalls) and overalls:
            problems.append("全 PASS（不得把真实 FAIL 洗成 PASS）")
        t05 = ref_rows.get("R05-T05", {})
        if aggregates.get("R05-T05") and t05.get("counts"):
            if aggregates["R05-T05"] != t05["counts"]:
                problems.append("T05 保守失败计数与独立复验不一致")
        ev = ctx.evidence("r2-aggregate.json")
        ev.write_text(json.dumps({"first_round": first_round, "overalls": overalls,
                                  "overall_counts": oc, "per_run_counts": aggregates},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
        return Check("R2z", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"首轮 85={first_round['pass']}P/{first_round['fail']}F/{first_round['inconclusive']}I；"
                     f"10 次整体 {oc}（8 FAIL/2 INCONCLUSIVE，非全 PASS）；T05 保守失败保留",
                     [str(ev), str(ctx.evidence("real-r2-vs-r3.json"))])
    run_check(ctx, checks, "R2z", "REAL 回归聚合裁决（首轮 75/8/2，整体 8F/2I）", aggregate)
    return checks