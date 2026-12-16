#!/usr/bin/env python3
"""RC3 发布净室冒烟：从公开 rc3 标签全新克隆→新 venv→正式 wheel→仓外验证 + 评委一键入口逐字复现。"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "docs" / "rc3" / "evidence" / "release-smoke"
OUT.mkdir(parents=True, exist_ok=True)
REMOTE = "https://github.com/naixi000777/eprj3-doctor.git"
VALIDATOR = r"D:\dshwork\easyeda-format-skill\skill_zh-cn\validate-source.js"


def run(cmd, cwd=None, env=None, timeout=600):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd, env=env, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def main():
    work = Path(tempfile.mkdtemp(prefix="rc3-release-smoke-"))
    clone = work / "eprj3-doctor"
    res = {"work": str(work)}
    code, out, err = run(["git", "clone", "--branch", "rc3", "--single-branch", REMOTE, str(clone)])
    res["clone"] = {"exit": code, "head": run(["git", "rev-parse", "HEAD"], cwd=str(clone))[1].strip(),
                    "src_tree": run(["git", "rev-parse", "HEAD:src"], cwd=str(clone))[1].strip()}
    print("clone @rc3:", res["clone"])
    venv = work / "venv"
    run([sys.executable, "-m", "venv", str(venv)])
    vpy = str(venv / "Scripts" / "python.exe")
    vcli = str(venv / "Scripts" / "eprj3-doctor.exe")
    dist = work / "dist"
    run([vpy, "-m", "pip", "wheel", str(clone), "--no-deps", "-w", str(dist)])
    wheel = list(dist.glob("*.whl"))[0]
    run([vpy, "-m", "pip", "install", str(wheel), "--no-deps", "--force-reinstall"])
    res["cli_version"] = run([vcli, "--version"])[1].strip()
    res["import_path"] = run([vpy, "-c", "import eprj3_doctor; print(eprj3_doctor.__file__)"])[1].strip()
    env = dict(os.environ); env.pop("PYTHONPATH", None); env["EPRJ3_VALIDATE_SOURCE_JS"] = VALIDATOR
    outside = work / "outside"; outside.mkdir()
    # 全量回归
    code, out, err = run([vpy, str(clone / "scripts" / "verify.py"), "--integration"], cwd=str(outside), env=env)
    res["verify"] = {"exit": code, "summary": [l for l in out.splitlines() if "discovered=" in l or "verification:" in l]}
    (OUT / "verify.txt").write_text(out, encoding="utf-8")
    print("verify exit:", code)
    for l in res["verify"]["summary"]: print("  ", l)
    # 评委一键入口逐字复现：rc3_demo_prepare --out ../review-demo（独立目录）+ test 链
    demo_out = work / "review-demo"
    code, out, err = run([vpy, str(clone / "scripts" / "rc3_demo_prepare.py"), "--out", str(demo_out)], cwd=str(outside), env=env)
    res["demo_prepare"] = {"exit": code}
    spec, bl = demo_out / "design-tests.json", demo_out / "baseline.json"
    c_pass, o_pass, _ = run([vcli, "test", str(demo_out / "before"), "--spec", str(spec), "--baseline", str(bl), "-f", "json"], cwd=str(outside), env=env)
    c_fail, o_fail, _ = run([vcli, "test", str(demo_out / "after-moved"), "--spec", str(spec), "--baseline", str(bl), "-f", "json"], cwd=str(outside), env=env)
    import json as J
    res["demo_before"] = {"exit": c_pass, "overall": J.loads(o_pass).get("overall_status")}
    res["demo_after_moved"] = {"exit": c_fail, "overall": J.loads(o_fail).get("overall_status")}
    print("demo before:", res["demo_before"], "| after-moved:", res["demo_after_moved"])
    res["all_pass"] = (res["clone"]["exit"] == 0 and res["verify"]["exit"] == 0
                       and res["demo_before"]["overall"] == "PASS" and res["demo_after_moved"]["overall"] == "FAIL"
                       and "site-packages" in res["import_path"]
                       and res["clone"]["src_tree"] == "799e7b03f987052ca19a9c63fa86daef99050c6a")
    (OUT / "smoke-results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL_PASS:", res["all_pass"])
    return 0 if res["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())