#!/usr/bin/env python3
"""P0-3 跨机器复现：全新 wheel 安装 + 独立目录（中文+空格）+ 异 cwd 重放 A/B/C/D/control。

证明评委克隆后无需手改绝对路径：规格 material_snapshot="resistors.json" 相对路径以规格目录解析，
expected_snapshot_sha256 绑定生效。从 C:\\ cwd 运行 wheel 安装的 CLI。
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
EXP = REPO / "docs" / "rc3" / "evidence" / "crossdoc-abcd-experiment"
OUT = REPO / "docs" / "rc3" / "evidence" / "p0-rectification" / "crossdir-wheel"
OUT.mkdir(parents=True, exist_ok=True)


def run(cmd, cwd=None, timeout=300):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def main():
    work = Path(tempfile.mkdtemp(prefix="rc3-p03-"))
    # 1. 全新 venv + 构建 wheel + 安装（非 editable）
    venv = work / "venv"
    run([sys.executable, "-m", "venv", str(venv)])
    vpy = venv / "Scripts" / "python.exe"
    vcli = venv / "Scripts" / "eprj3-doctor.exe"
    dist = work / "dist"
    code, out, err = run([str(vpy), "-m", "pip", "wheel", str(REPO), "--no-deps", "-w", str(dist)])
    wheel = list(dist.glob("*.whl"))[0]
    run([str(vpy), "-m", "pip", "install", str(wheel), "--no-deps", "--force-reinstall"])
    # 确认导入来自 site-packages
    code, out, err = run([str(vpy), "-c", "import eprj3_doctor; print(eprj3_doctor.__file__)"])
    import_path = out.strip()
    print("wheel:", wheel.name, "| import:", import_path)

    # 2. 独立目录（中文+空格），复制规格+快照+基线+五个工程
    indep = work / "中文 空格 独立目录"
    indep.mkdir()
    for f in ["design-tests-frozen.json", "resistors.json", "baseline.json"]:
        shutil.copyfile(EXP / f, indep / f)
    # 从署名 MIT fixture 自包含派生五个工程（不依赖 evidence 内完整副本）
    sys.path.insert(0, str(REPO / "tests"))
    from abcd_fixture import build_variants
    build_variants(indep)
    spec_path = indep / "design-tests-frozen.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    t007 = next(t for t in spec["tests"] if t["id"] == "T007")
    binding = {"material_snapshot": t007.get("material_snapshot"),
               "expected_snapshot_sha256": t007.get("expected_snapshot_sha256")}
    print("T007 binding:", binding)

    # 3. 从 C:\ cwd 运行 wheel CLI（异 cwd），相对资源以规格目录解析
    results = {}
    for v in ["A", "B", "C", "D", "control"]:
        code, out, err = run([str(vcli), "test", str(indep / v), "--spec", str(spec_path),
                              "--baseline", str(indep / "baseline.json"), "-f", "json"], cwd="C:\\")
        try:
            j = json.loads(out)
            results[v] = {"exit": code, "overall": j.get("overall_status"),
                          "per_test": {t["id"]: t["status"] for t in j.get("results", [])}}
        except Exception:
            results[v] = {"exit": code, "raw": out[:300], "err": err[:200]}
        print(f"[{v}] exit={code} {results[v].get('overall')} {results[v].get('per_test')}")

    expected = {"A": "FAIL", "B": "FAIL", "C": "FAIL", "D": "PASS", "control": "FAIL"}
    match = all(results[v].get("overall") == expected[v] for v in expected)
    summary = {"wheel": wheel.name, "import_path": import_path, "independent_dir": str(indep),
               "cwd": "C:\\", "t007_binding": binding, "results": results,
               "expected": expected, "all_match": match,
               "site_packages_install": "site-packages" in import_path}
    (OUT / "crossdir-replay.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL_MATCH:", match, "| site-packages:", "site-packages" in import_path)
    return 0 if match else 1


if __name__ == "__main__":
    raise SystemExit(main())
