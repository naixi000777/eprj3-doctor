#!/usr/bin/env python3
"""统一多厂商兼容性自动验证 runner（RC2 修正：分离静态体检与 AI 调用语义，杜绝假 PASS）。

    python scripts/run_compat_matrix.py [--vendors deepseek,google,zhipu,moonshot,minimax,qwen] [--freeze <sha>]

凭证只从环境变量读取（绝不入档/入仓库）：
    EPRJ3_KEY_DEEPSEEK / EPRJ3_KEY_ZHIPU / EPRJ3_KEY_MOONSHOT / EPRJ3_KEY_MINIMAX（uuapi 通道）
    EPRJ3_KEY_QWEN + EPRJ3_QWEN_BASE（默认 https://dashscope.aliyuncs.com/compatible-mode/v1）
    google 走本机 agy CLI（无需密钥）
缺凭证的厂商记 SKIP（不计入兼容性结果）。

RC2 结果语义（第六轮最终评审整改）：
- 分离 static_check_pass（静态体检退出码符合预期）与 ai_call_pass（AI 调用真实成功）。
- AI 调用失败/降级/空响应/模型不匹配/无本轮有效归档 → 兼容性 FAIL，绝不因静态退出码正确而标 PASS。
  （产品 CLI 在 AI 失败时仍保留静态退出码的设计不变；本 runner 独立判定 AI 成败。）
- 每次运行写入独立临时目录（run-id 隔离），防止沿用历史成功文件误判本轮结果。
- 仅 PASS 的本轮归档才覆盖正式 docs/ai-runs；FAIL 调用保留在临时失败目录，不污染正式归档。
- 正式证据清单（manifest/checksums）仅在本轮全部有效结果通过下游核验后更新；任一 FAIL 则不更新并向上层传播非零退出码。
- 明确区分 PASS / FAIL / SKIP；校验各阶段退出码，失败向上层传播。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FIXTURES = ["good-board", "sch-pcb-mismatch", "client-native-minimal", "silk-over-pad"]

VENDORS = {
    "deepseek": {"model": "deepseek-v4.1-flash-1214", "base": os.environ.get("EPRJ3_DEEPSEEK_BASE", "https://uuapi.io/v1"), "key_env": "EPRJ3_KEY_DEEPSEEK", "channel": "openai-proxy(uuapi)"},
    "zhipu": {"model": "glm-5.4", "base": os.environ.get("EPRJ3_ZHIPU_BASE", "https://uuapi.io/v1"), "key_env": "EPRJ3_KEY_ZHIPU", "channel": "openai-proxy(uuapi)"},
    "moonshot": {"model": "kimi-k3.1-pro", "base": os.environ.get("EPRJ3_MOONSHOT_BASE", "https://uuapi.io/v1"), "key_env": "EPRJ3_KEY_MOONSHOT", "channel": "openai-proxy(uuapi)"},
    "minimax": {"model": "minimax-m4", "base": os.environ.get("EPRJ3_MINIMAX_BASE", "https://uuapi.io/v1"), "key_env": "EPRJ3_KEY_MINIMAX", "channel": "openai-proxy(uuapi)"},
    "qwen": {"model": "qwen4-max", "base": os.environ.get("EPRJ3_QWEN_BASE", "https://dashscope.aliyuncs.com/compatible-mode/v1"), "key_env": "EPRJ3_KEY_QWEN", "channel": "openai-compatible"},
    "google": {"model": "gemini-4-hydrogen-high", "base": None, "key_env": None, "channel": "cli-adapter(agy)"},
}


def classify_ai_call(d: object, expected_model: str) -> tuple[bool, str]:
    """判定单份本轮 AI 归档是否真实成功（独立于静态退出码）。

    返回 (ai_call_pass, reason)。失败/降级/空响应/模型不匹配/非法归档均判 False。
    """
    if not isinstance(d, dict):
        return False, "archive_invalid"
    if d.get("error"):
        return False, "ai_error_or_degraded"
    rb = d.get("response_body")
    if rb is None:
        return False, "empty_response"
    if isinstance(rb, str):
        try:
            rb = json.loads(rb)
        except (ValueError, TypeError):
            return False, "unparseable_response"
    if not isinstance(rb, dict):
        return False, "empty_response"
    if rb.get("error"):
        return False, "model_error"
    # agy CLI 适配器：returncode==0 且 raw.response 非空。
    if rb.get("provider") == "agy-cli" or d.get("provider") == "agy-cli":
        if rb.get("returncode") != 0:
            return False, "agy_nonzero_exit"
        raw = rb.get("raw")
        try:
            rawj = json.loads(raw) if isinstance(raw, str) else raw
        except (ValueError, TypeError):
            return False, "agy_unparseable"
        if not isinstance(rawj, dict) or not str(rawj.get("response") or "").strip():
            return False, "agy_empty_response"
        return True, "ok_agy"
    # OpenAI 兼容：choices 非空且 content 非空，返回模型名匹配。
    choices = rb.get("choices") or []
    if not choices:
        return False, "empty_response"
    content = (choices[0].get("message") or {}).get("content")
    if not str(content or "").strip():
        return False, "empty_content"
    returned = rb.get("model")
    if expected_model and returned and returned != expected_model:
        return False, "model_mismatch"
    return True, "ok_openai"


def expected_static_exit(fixture: str) -> int:
    return 0 if fixture in ("good-board", "silk-over-pad") else 1


def run_one(name: str, v: dict, fixture: str, env_base: dict, key: str | None, run_dir: Path) -> dict:
    """执行单组到独立临时目录，分离静态/AI 判定。返回结果记录（不直接写正式归档）。"""
    env = {**env_base}
    env.pop("EPRJ3_AI_PROVIDER", None)
    tmp_json = run_dir / f"{v['model']}-{fixture}.json"
    tmp_md = run_dir / f"{v['model']}-{fixture}.md"
    cmd = [sys.executable, "-m", "eprj3_doctor.cli", "check", str(REPO / "tests" / "fixtures" / fixture / "project"),
           "--ai-report", "--ai-model", v["model"], "--ai-timeout", "240",
           "--ai-log", str(tmp_json), "--format", "markdown", "--md-out", str(tmp_md)]
    if name == "google":
        env["EPRJ3_AI_PROVIDER"] = "agy"
    else:
        if key:
            env["EPRJ3_AI_API_KEY"] = key
        else:
            env.pop("EPRJ3_AI_API_KEY", None)
        cmd += ["--ai-api-base", v["base"]]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=env, cwd=REPO)
    static_pass = r.returncode == expected_static_exit(fixture)
    ai_pass, reason = False, "no_archive"
    if tmp_json.is_file():
        try:
            d = json.loads(tmp_json.read_text(encoding="utf-8"))
            ai_pass, reason = classify_ai_call(d, v["model"])
        except (ValueError, OSError):
            ai_pass, reason = False, "archive_unreadable"
    status = "PASS" if (static_pass and ai_pass) else "FAIL"
    return {
        "vendor": name, "model": v["model"], "fixture": fixture,
        "static_check_pass": static_pass, "ai_call_pass": ai_pass,
        "status": status, "reason": reason, "exit": r.returncode,
        "tmp_json": tmp_json, "tmp_md": tmp_md,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--vendors", default="deepseek,google,zhipu,moonshot,minimax,qwen")
    ap.add_argument("--freeze", default=None)
    args = ap.parse_args()
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    freeze = args.freeze or head
    print(f"code version: {head} (freeze record: {freeze})")
    env_base = {**os.environ, "EPRJ3_AI_TEMPERATURE": "0"}

    run_dir = Path(tempfile.mkdtemp(prefix=f"compat-run-{freeze[:12]}-"))
    fail_dir = run_dir / "failures"
    fail_dir.mkdir()
    print(f"run isolation dir: {run_dir}")

    results: list[dict] = []
    for name in args.vendors.split(","):
        name = name.strip()
        v = VENDORS.get(name)
        if not v:
            print(f"[SKIP] {name}: unknown vendor")
            results.append({"vendor": name, "status": "SKIP", "reason": "unknown_vendor"})
            continue
        key = os.environ.get(v["key_env"]) if v["key_env"] else None
        loopback = v["base"] and ("127.0.0.1" in v["base"] or "localhost" in v["base"])
        if v["key_env"] and not key and not loopback:
            print(f"[SKIP] {name}: credential env {v['key_env']} absent（不计入兼容性结果）")
            results.append({"vendor": name, "status": "SKIP", "reason": "credential_absent"})
            continue
        if not key and loopback:
            key = ""
            env_base["EPRJ3_AI_LOCAL_NO_KEY"] = "1"
        for fx in FIXTURES:
            rec = run_one(name, v, fx, env_base, key, run_dir)
            results.append(rec)
            print(f"[{rec['status']}] {name}/{v['model']} {fx} static={rec['static_check_pass']} ai={rec['ai_call_pass']} ({rec['reason']}) exit={rec['exit']}")
            if rec["status"] == "PASS":
                # 仅本轮有效成功归档覆盖正式证据。
                dst = REPO / "docs" / "ai-runs" / f"{v['model']}-{fx}.json"
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(rec["tmp_json"], dst)
                if rec["tmp_md"].is_file():
                    shutil.copyfile(rec["tmp_md"], dst.with_suffix(".md"))
            else:
                # 失败调用保留在临时失败目录，不污染正式归档。
                if rec["tmp_json"].is_file():
                    shutil.copyfile(rec["tmp_json"], fail_dir / rec["tmp_json"].name)

    n_pass = sum(1 for r in results if r.get("status") == "PASS")
    n_fail = sum(1 for r in results if r.get("status") == "FAIL")
    n_skip = sum(1 for r in results if r.get("status") == "SKIP")
    print("\n===== summary =====")
    print(f"PASS={n_pass} FAIL={n_fail} SKIP={n_skip}")
    for r in results:
        if r.get("status") == "FAIL":
            print(f"  FAIL {r.get('vendor')}/{r.get('model')} {r.get('fixture')} reason={r.get('reason')}")

    if n_fail:
        print(f"\n本轮存在 {n_fail} 组失败：不更新正式证据清单（保留已验证归档）。失败档案：{fail_dir}")
        return 1

    # 本轮全部有效（PASS/SKIP）→ 下游核验，退出码向上传播。
    for script in ("validate_ai_runs.py", "build_compat_manifest.py"):
        p = REPO / "scripts" / script
        if p.exists():
            rc = subprocess.run([sys.executable, str(p)], cwd=REPO).returncode
            if rc != 0:
                print(f"下游校验失败：{script} exit={rc}（不视为完成）")
                return rc
    rc = subprocess.run([sys.executable, str(REPO / "scripts" / "verify_evidence.py"), "--write"], cwd=REPO).returncode
    if rc != 0:
        print(f"证据清单更新失败：verify_evidence --write exit={rc}")
        return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
