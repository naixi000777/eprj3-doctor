# -*- coding: utf-8 -*-
"""integration 组：官方校验器集成（调用既有 scripts/verify.py，不重复堆砌）+
Studio HTTP 用户体验实测 + 外层校验无副作用。"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from .qa_common import Check, QaContext, clean_env, hash_tree, run_check, run_cmd
from . import qa_install, qa_studio


def _resolve_validator(ctx: QaContext) -> tuple[Path | None, str]:
    src = str(ctx.repo / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    try:
        from eprj3_doctor.validator import resolve_validate_source_js
        return resolve_validate_source_js(), ""
    except Exception as exc:  # noqa: BLE001
        return None, str(exc)


def run(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence

    def i1():
        node = shutil.which("node")
        if not node:
            return Check("I1", "", "SKIP", "环境缺失：node 不在 PATH")
        r = run_cmd([node, "--version"], timeout=30)
        validator, err = _resolve_validator(ctx)
        if validator is None:
            return Check("I1", "", "SKIP", f"环境缺失：官方 validate-source.js 不可解析（{err[:200]}）")
        ctx.facts["node_version"] = r["stdout"].strip()
        ctx.facts["validator_script"] = str(validator)
        return Check("I1", "", "PASS", f"node={r['stdout'].strip()} validator={validator}")
    run_check(ctx, checks, "I1", "Node.js 与官方校验器可用性", i1)

    def i2():
        validator = ctx.facts.get("validator_script")
        if not validator:
            return Check("I2", "", "SKIP", "环境缺失：Node/官方校验器不可用（见 I1）")
        # 系统全局存在旧版 eprj3_doctor；verify.py 的 MCP 子进程测试默认从全局
        # site-packages 取包（旧版）会污染结果。此处把 PYTHONPATH 钉住候选 src，
        # 等价于 CI 的 `pip install .`（安装当前候选），不触碰全局安装。已如实披露。
        env = clean_env(extra={"EPRJ3_VALIDATE_SOURCE_JS": validator,
                               "PYTHONPATH": str(ctx.repo / "src")})
        cmd = [sys.executable, str(ctx.repo / "scripts" / "verify.py"), "--integration"]
        r = run_cmd(cmd, cwd=ctx.repo, env=env, timeout=1800, evidence=ev("verify-integration.json"))
        suites = [l for l in (r["stdout"] or "").splitlines() if l.startswith("[SUITE]")]
        fails = [l for l in (r["stdout"] or "").splitlines() if l.startswith("[FAIL]")]
        ok = r["returncode"] == 0
        return Check("I2", "", "PASS" if ok else "FAIL",
                     f"scripts/verify.py --integration exit={r['returncode']}（PYTHONPATH 钉住候选 src，防全局旧包污染，等价 CI pip install .）；"
                     + " | ".join(suites)
                     + (f"；FAIL 行: {fails[:8]}" if fails else ""),
                     [str(ev("verify-integration.json"))],
                     f"set EPRJ3_VALIDATE_SOURCE_JS={validator} && set PYTHONPATH={ctx.repo}\\src && python scripts/verify.py --integration")
    run_check(ctx, checks, "I2", "RC3 统一回归（既有 verify.py --integration，含官方校验器）", i2)

    # Studio HTTP 套件（安装态 venv；必要时就地构建 wheel/venv）
    if not ctx.venv_python:
        qa_install.ensure_wheel_venv(ctx)

    def i0():
        if not ctx.venv_python:
            return Check("I0", "", "NOT_RUN", "前置 wheel/venv 未就绪")
        r = run_cmd([str(ctx.venv_python), "-c",
                     "import eprj3_doctor;print(eprj3_doctor.__file__)"],
                    cwd=ctx.work("outside-cwd"), env=clean_env(), timeout=60,
                    evidence=ev("integration-import-location.json"))
        path = (r["stdout"] or "").strip()
        ok = r["returncode"] == 0 and path and Path(path).resolve().is_relative_to(ctx.venv_dir.resolve())
        return Check("I0", "", "PASS" if ok else "FAIL",
                     f"integration 组复用 venv 的 import 位置={path!r} 位于 venv 内={ok}"
                     "（系统全局安装不得冒充；Studio/CLI 全部用 venv 绝对路径）",
                     [str(ev("integration-import-location.json"))])
    run_check(ctx, checks, "I0", "安装态隔离断言（全局包冒充防护）", i0)

    checks.extend(qa_studio.run(ctx))

    def i3():
        if not ctx.venv_python:
            return Check("I3", "", "NOT_RUN", "前置 wheel/venv 未就绪")
        validator = ctx.facts.get("validator_script")
        if not validator:
            return Check("I3", "", "SKIP", "环境缺失：Node/官方校验器不可用")
        good = ctx.repo / "tests" / "fixtures" / "good-board" / "project"
        before = hash_tree(good)
        env = clean_env(extra={"EPRJ3_VALIDATE_SOURCE_JS": validator})
        r = run_cmd([str(ctx.venv_python), "-m", "eprj3_doctor.cli", "validate", str(good)],
                    cwd=ctx.work("outside-cwd"), env=env, timeout=300,
                    evidence=ev("validate-no-side-effect.json"))
        after = hash_tree(good)
        hash_ok = before == after
        report = None
        try:
            report = json.loads(r["stdout"])
        except (json.JSONDecodeError, AttributeError):
            pass
        # 断言性质：无副作用 + 退出码↔ok 语义一致 + 报告结构有效。
        # good-board 并非官方格式零错误 fixture（独立验收已记录格式边界：需另补
        # 格式干净最小 fixture）；ok=False 且退出码 1 是校验器的正确行为，不据此 FAIL。
        problems = []
        if not hash_ok:
            problems.append("工程哈希发生变化（有副作用）")
        if report is None:
            problems.append("validate 未输出可解析 JSON 报告")
        else:
            expected_exit = 0 if report.get("ok") else 1
            if r["returncode"] != expected_exit:
                problems.append(f"退出码 {r['returncode']} 与 ok={report.get('ok')} 语义不一致（期望 {expected_exit}）")
            if "total_errors" not in report or "files" not in report:
                problems.append("报告缺 total_errors/files 结构")
        status = "FAIL" if problems else "PASS"
        detail = (f"validate exit={r['returncode']} ok={report.get('ok') if report else '?'} "
                  f"errors={report.get('total_errors') if report else '?'} warnings={report.get('total_warnings') if report else '?'} "
                  f"工程哈希不变={hash_ok}")
        if report and not report.get("ok"):
            detail += "；注：good-board 非官方格式零错误 fixture（与独立验收格式边界一致，格式干净 fixture 属可靠性阶段交付，待裁决项）"
        return Check("I3", "", status, "; ".join(problems) if problems else detail,
                     [str(ev("validate-no-side-effect.json"))])
    run_check(ctx, checks, "I3", "外层校验（官方 validate）无副作用且语义一致", i3)

    return checks