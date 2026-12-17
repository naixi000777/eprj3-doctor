# -*- coding: utf-8 -*-
"""offline 组 M 检查：model-matrix 兼容性准备的真实状态核验（整合协调决定）。

**惰性 subprocess 调用** scripts/competition/model-matrix/ 脚本，绝不在模块加载期
import 该子目录。SELFTEST/MOCK 永不计入实测；--live 必须拒绝（exit 3，零付费调用）；
兼容性真实状态 NOT_RUN_FINAL_VERSION。
"""
from __future__ import annotations

import json
import sys

from .qa_common import Check, QaContext, clean_env, read_json, run_check, run_cmd


def _no_key_env() -> dict:
    env = clean_env()
    for k in list(env):
        if any(tok in k.upper() for tok in ("API_KEY", "TOKEN", "SECRET", "ANTHROPIC", "OPENAI", "DEEPSEEK", "MOONSHOT", "GLM", "MINIMAX", "QWEN", "DASHSCOPE")):
            env.pop(k, None)
    return env


def run(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence
    mm = ctx.repo / "scripts" / "competition" / "model-matrix"

    def m1():
        script = mm / "hash_samples.py"
        if not script.is_file():
            return Check("M1", "", "NOT_RUN", "model-matrix/hash_samples.py 未就位")
        r = run_cmd([sys.executable, str(script), "--verify"], cwd=ctx.repo, env=_no_key_env(),
                    timeout=180, evidence=ev("mm-hash-verify.json"))
        ok = r["returncode"] == 0
        return Check("M1", "", "PASS" if ok else "FAIL",
                     f"hash_samples.py --verify exit={r['returncode']}；{(r['stdout'] or '').strip()[-200:]}",
                     [str(ev("mm-hash-verify.json"))],
                     f"python {script} --verify")
    run_check(ctx, checks, "M1", "固定样例哈希核验（hash_samples --verify）", m1)

    def m2():
        script = mm / "run_matrix.py"
        if not script.is_file():
            return Check("M2", "", "NOT_RUN", "model-matrix/run_matrix.py 未就位")
        r = run_cmd([sys.executable, str(script), "--selftest"], cwd=ctx.repo, env=_no_key_env(),
                    timeout=300, evidence=ev("mm-selftest.json"))
        out = (r["stdout"] or "") + (r["stderr"] or "")
        ok = r["returncode"] == 0 and ("SELFTEST" in out or "MOCK" in out or "selftest" in out.lower())
        tail = out.strip().splitlines()[-3:]
        return Check("M2", "", "PASS" if ok else "FAIL",
                     f"run_matrix.py --selftest exit={r['returncode']}；{' | '.join(tail)[:240]}；"
                     "口径：SELFTEST/MOCK 离线自测，永不计入真实模型实测",
                     [str(ev("mm-selftest.json"))],
                     f"python {script} --selftest")
    run_check(ctx, checks, "M2", "离线 mock 全链路自测（SELFTEST/MOCK，不计实测）", m2)

    def m3():
        script = mm / "run_matrix.py"
        if not script.is_file():
            return Check("M3", "", "NOT_RUN", "model-matrix/run_matrix.py 未就位")
        # 安全前提：已审阅 run_matrix.py --live 在 blockers 非空时先 return 3（零网络调用）；
        # 环境再剥离全部密钥类变量，双保险。
        r = run_cmd([sys.executable, str(script), "--live"], cwd=ctx.repo, env=_no_key_env(),
                    timeout=180, evidence=ev("mm-live-refusal.json"))
        out = (r["stdout"] or "") + (r["stderr"] or "")
        ok = r["returncode"] == 3
        return Check("M3", "", "PASS" if ok else "FAIL",
                     f"run_matrix.py --live exit={r['returncode']}（期望 3=门禁拒绝，零付费调用）；{out.strip()[-240:]}",
                     [str(ev("mm-live-refusal.json"))],
                     f"python {script} --live  # 必须被拒绝")
    run_check(ctx, checks, "M3", "--live 拒绝路径（exit 3，零付费调用）", m3)

    def m4():
        candidates = [ctx.repo / "docs" / "final" / "compatibility" / "STATUS.json", mm / "STATUS.json"]
        status = next((p for p in candidates if p.is_file()), None)
        if status is not None:
            try:
                d = read_json(status)
                live_allowed = d.get("live_allowed")
                state = d.get("final_status") or d.get("status") or d.get("state")
                detail = (f"{status.relative_to(ctx.repo)} final_status={state} live_allowed={live_allowed}；"
                        "真实兼容性实测=NOT_RUN_FINAL_VERSION（需最终冻结+门禁批准+重绑定+用户预算授权+实际 --live）")
            except (json.JSONDecodeError, OSError) as exc:
                detail = f"STATUS.json 不可读: {exc}；真实兼容性实测=NOT_RUN_FINAL_VERSION"
        else:
            detail = "STATUS.json 未就位；真实兼容性实测=NOT_RUN_FINAL_VERSION（历史 RC2/RC3 结果一律标注历史，不计入最终）"
        return Check("M4", "", "NOT_RUN", detail)
    run_check(ctx, checks, "M4", "兼容性真实实测状态（NOT_RUN_FINAL_VERSION）", m4)

    return checks