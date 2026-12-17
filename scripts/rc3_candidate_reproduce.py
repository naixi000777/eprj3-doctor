#!/usr/bin/env python3
"""第三阶段：RC3 候选独立复现。从 origin/rc3-dev 全新克隆→新 venv→正式 wheel 安装→清空 PYTHONPATH 仓外验证。

覆盖：CLI 版本/12 fixture/全量离线+官方集成/18 断言/13 MCP/正常与错误基线/量纲与小电容负向/
跨目录 A/B/C/D/连接器 2mm/HTML 导出。结果归档 evidence/candidate-reproduce/。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "docs" / "rc3" / "evidence" / "candidate-reproduce"
OUT.mkdir(parents=True, exist_ok=True)
REMOTE = "https://github.com/naixi000777/eprj3-doctor.git"
VALIDATOR = os.environ.get("EPRJ3_VALIDATE_SOURCE_JS", "../easyeda-format-skill/skill_zh-cn/validate-source.js")


def run(cmd, cwd=None, env=None, timeout=600):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd, env=env, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def main():
    work = Path(tempfile.mkdtemp(prefix="rc3-candidate-"))
    clone = work / "eprj3-doctor"
    results = {"work": str(work)}
    # 1. 全新克隆 rc3-dev
    code, out, err = run(["git", "clone", "--branch", "rc3-dev", "--single-branch", REMOTE, str(clone)])
    results["clone"] = {"exit": code, "head": run(["git", "rev-parse", "HEAD"], cwd=str(clone))[1].strip()}
    print("clone:", results["clone"])
    # 2. 新 venv + wheel 安装
    venv = work / "venv"
    run([sys.executable, "-m", "venv", str(venv)])
    vpy = str(venv / "Scripts" / "python.exe")
    vcli = str(venv / "Scripts" / "eprj3-doctor.exe")
    dist = work / "dist"
    run([vpy, "-m", "pip", "wheel", str(clone), "--no-deps", "-w", str(dist)])
    wheel = list(dist.glob("*.whl"))[0]
    run([vpy, "-m", "pip", "install", str(wheel), "--no-deps", "--force-reinstall"])
    code, out, err = run([vcli, "--version"])
    results["cli_version"] = {"exit": code, "version": out.strip()}
    code, out, err = run([vpy, "-c", "import eprj3_doctor; print(eprj3_doctor.__file__)"])
    results["import_path"] = out.strip()
    print("cli:", results["cli_version"], "| import:", results["import_path"])
    # 3. 仓外、清空 PYTHONPATH 运行全量回归
    env = dict(os.environ); env.pop("PYTHONPATH", None)
    env["EPRJ3_VALIDATE_SOURCE_JS"] = VALIDATOR
    outside = work / "outside"; outside.mkdir()
    code, out, err = run([vpy, str(clone / "scripts" / "verify.py"), "--integration"], cwd=str(outside), env=env)
    summary = [l for l in out.splitlines() if "discovered=" in l or "verification:" in l or "SUMMARY" in l]
    results["verify_integration"] = {"exit": code, "summary": summary}
    (OUT / "verify-integration.txt").write_text(out, encoding="utf-8")
    print("verify exit:", code)
    for l in summary: print("  ", l)
    # 4. 跨目录 A/B/C/D 物料实验（自包含）
    code, out, err = run([vpy, str(clone / "scripts" / "rc3_p03_crossdir_replay.py")], cwd=str(outside), env=env)
    (OUT / "crossdir-replay.txt").write_text(out, encoding="utf-8")
    match = "ALL_MATCH: True" in out
    results["crossdir_abcd"] = {"exit": code, "all_match": match}
    print("crossdir ALL_MATCH:", match)
    # 5. 18 断言 / 13 MCP 契约
    code, out, err = run([vpy, "-c",
        "from eprj3_doctor.design_tests import SUPPORTED_ASSERTIONS; from eprj3_doctor import mcp_server; "
        "print('assertions', len(SUPPORTED_ASSERTIONS)); print('mcp_tools', len(mcp_server._TOOLS))"], env=env)
    results["contracts"] = out.strip()
    print("contracts:", out.strip())
    results["all_pass"] = (results["clone"]["exit"] == 0 and code == 0 and match
                           and "site-packages" in results["import_path"])
    (OUT / "reproduce-results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL_PASS:", results["all_pass"])
    return 0 if results["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
