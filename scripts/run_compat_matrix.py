#!/usr/bin/env python3
"""统一多厂商兼容性自动验证 runner（评审 P3：同版本/同样例/同口径）。

    python scripts/run_compat_matrix.py [--vendors deepseek,google,zhipu,moonshot,minimax,qwen] [--freeze <sha>]

凭证只从环境变量读取（绝不入档/入仓库）：
    EPRJ3_KEY_DEEPSEEK / EPRJ3_KEY_ZHIPU / EPRJ3_KEY_MOONSHOT / EPRJ3_KEY_MINIMAX（uuapi 通道）
    EPRJ3_KEY_QWEN + EPRJ3_QWEN_BASE（默认 https://dashscope.aliyuncs.com/compatible-mode/v1）
    google 走本机 agy CLI（无需密钥）
缺凭证的厂商记 SKIP（不计入兼容性结果）；开发模型使用记录不得计入（本 runner 仅作品 AI 层调用）。
每厂商跑同一组 4 fixture、temperature=0；结束后自动事实校验+manifest+checksums。
最终计分必须在同一冻结作品版本运行：--freeze 记录当前 HEAD 供归档核对。
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FIXTURES = ["good-board", "sch-pcb-mismatch", "client-native-minimal", "silk-over-pad"]

VENDORS = {
    "deepseek": {"model": "deepseek-v4.1-flash-1214", "base": "https://uuapi.io/v1", "key_env": "EPRJ3_KEY_DEEPSEEK", "channel": "openai-proxy(uuapi)"},
    "zhipu": {"model": "glm-5.4", "base": "https://uuapi.io/v1", "key_env": "EPRJ3_KEY_ZHIPU", "channel": "openai-proxy(uuapi)"},
    "moonshot": {"model": "kimi-k3.1-pro", "base": "https://uuapi.io/v1", "key_env": "EPRJ3_KEY_MOONSHOT", "channel": "openai-proxy(uuapi)"},
    "minimax": {"model": "minimax-m4", "base": "https://uuapi.io/v1", "key_env": "EPRJ3_KEY_MINIMAX", "channel": "openai-proxy(uuapi)"},
    "qwen": {"model": "qwen4-max", "base": os.environ.get("EPRJ3_QWEN_BASE", "https://dashscope.aliyuncs.com/compatible-mode/v1"), "key_env": "EPRJ3_KEY_QWEN", "channel": "openai-compatible"},
    "google": {"model": "gemini-4-hydrogen-high", "base": None, "key_env": None, "channel": "cli-adapter(agy)"},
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
    results = []
    for name in args.vendors.split(","):
        name = name.strip()
        v = VENDORS.get(name)
        if not v:
            print(f"[SKIP] {name}: unknown vendor")
            continue
        key = os.environ.get(v["key_env"]) if v["key_env"] else None
        loopback = v["base"] and ("127.0.0.1" in v["base"] or "localhost" in v["base"])
        if v["key_env"] and not key and not loopback:
            print(f"[SKIP] {name}: credential env {v['key_env']} absent（不计入兼容性结果）")
            results.append((name, "SKIP", 0))
            continue
        if not key and loopback:
            key = ""  # 本地反代免钥
            env_base["EPRJ3_AI_LOCAL_NO_KEY"] = "1"
        ok = 0
        for fx in FIXTURES:
            env = {**env_base}
            env.pop("EPRJ3_AI_PROVIDER", None)
            cmd = [sys.executable, "-m", "eprj3_doctor.cli", "check", str(REPO / "tests" / "fixtures" / fx / "project"),
                   "--ai-report", "--ai-model", v["model"], "--ai-timeout", "240",
                   "--ai-log", str(REPO / "docs" / "ai-runs" / f"{v['model']}-{fx}.json"),
                   "--format", "markdown", "--md-out", str(REPO / "docs" / "ai-runs" / f"{v['model']}-{fx}.md")]
            if name == "google":
                env["EPRJ3_AI_PROVIDER"] = "agy"
            else:
                if key:
                    env["EPRJ3_AI_API_KEY"] = key
                else:
                    env.pop("EPRJ3_AI_API_KEY", None)
                cmd += ["--ai-api-base", v["base"]]
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=env, cwd=REPO)
            expected = 0 if fx in ("good-board", "silk-over-pad") else 1
            good = r.returncode == expected
            ok += good
            print(f"[{'PASS' if good else 'FAIL'}] {name}/{v['model']} {fx} exit={r.returncode}")
        results.append((name, "DONE", ok))
    print("\n===== summary =====")
    for name, state, ok in results:
        print(f"{name}: {state} ({ok}/{len(FIXTURES)} exit-semantics correct)")
    for script in ("validate_ai_runs.py", "build_compat_manifest.py"):
        p = REPO / "scripts" / script
        if p.exists():
            subprocess.run([sys.executable, str(p)], cwd=REPO, check=False)
    subprocess.run([sys.executable, str(REPO / "scripts" / "verify_evidence.py"), "--write"], cwd=REPO, check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
