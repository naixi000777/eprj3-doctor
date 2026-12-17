# -*- coding: utf-8 -*-
"""rc3-win5 最终单行同步回归：外层校验按钮（btn-spec-validate）无副作用。

无规格工程：外层校验/编辑器取消前后四份报告均 inspection，findings==CLI，S.spec 始终 null。
保留已有规格与未保存导出路径。全部从打包产物经真实 WebView2 DOM 驱动/读取。
"""
from __future__ import annotations
import json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acceptance_run as A          # noqa: E402
import regression_win2 as R2        # noqa: E402

REPO, PKG, DATA, CLI = A.REPO, A.PKG, A.DATA, A.CLI
EVID = A.EVID_ROOT / "regression-win5-evidence"
EXPECT_TAG = os.environ.get("EPRJ3_WIN_EXPECT_TAG", "rc3-win5")
SHOTS = EVID / "screenshots"
REPORTS = DATA / "reports"
RESULTS = []


def rec(item, name, status, detail="", evidence=None):
    RESULTS.append({"item": item, "name": name, "status": status, "detail": detail,
                    "evidence": evidence or [], "at": time.strftime("%H:%M:%S")})
    print(f"  [{'✓' if status == 'PASS' else '✗'}] {item} {name} — {detail[:170]}", flush=True)


def newest_report():
    files = sorted(REPORTS.glob("report-*.html"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def gui_export(port):
    before = newest_report()
    R2.dom(port, "document.getElementById('btn-export').click()")
    for _ in range(40):
        time.sleep(0.3)
        now = newest_report()
        if now and now != before:
            return now
    raise RuntimeError("no new report")


def cli_findings(proj):
    p = subprocess.run([str(CLI), "check", str(proj), "--format", "json"], env=A.clean_env(),
                       capture_output=True, text=True, encoding="utf-8", cwd=str(PKG))
    return json.loads(p.stdout)["summary"]["total_findings"]


def spec_null(port):
    return R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())") == "null"


def main():
    EVID.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    A.SHOTS = SHOTS
    proj = REPO / "tests" / "fixtures" / "sch-pcb-mismatch" / "project"
    cli_n = cli_findings(proj)

    proc, port = R2.launch([])
    A.api(port, "POST", "/launch/api/open", {"path": str(proj)})
    R2.goto_studio(port)
    time.sleep(1.5)

    reports = []
    nulls = []
    # 报告1：初始无规格导出
    reports.append(R2.embedded(gui_export(port).read_text(encoding="utf-8")))
    nulls.append(spec_null(port))
    # 外层校验按钮（btn-spec-validate）→ 不得创建空规格
    R2.dom(port, "document.getElementById('btn-spec-validate').click()")
    time.sleep(0.6)
    nulls.append(spec_null(port))
    reports.append(R2.embedded(gui_export(port).read_text(encoding="utf-8")))
    # 打开 JSON 编辑器查看后取消
    R2.dom(port, "document.getElementById('btn-spec-json').click()")
    time.sleep(0.4)
    R2.dom(port, "document.querySelector('#modal-spec .modal-close').click()")
    time.sleep(0.4)
    nulls.append(spec_null(port))
    reports.append(R2.embedded(gui_export(port).read_text(encoding="utf-8")))
    # 再次外层校验
    R2.dom(port, "document.getElementById('btn-spec-validate').click()")
    time.sleep(0.6)
    nulls.append(spec_null(port))
    reports.append(R2.embedded(gui_export(port).read_text(encoding="utf-8")))

    all_inspection = all(p["kind"] == "inspection" and p["design_tests"]["status"] == "not_run" for p in reports)
    all_findings = all(len(p["inspection"]["findings"]) == cli_n for p in reports)
    ok = all_inspection and all_findings and all(nulls)
    ev = A.shot("win5-outer-validate-no-spec.png", proc.pid)
    rec("P1", "外层校验/取消前后四份报告均 inspection 且 findings==CLI", "PASS" if ok else "FAIL",
        f"kinds={[p['kind'] for p in reports]} findings={[len(p['inspection']['findings']) for p in reports]} CLI={cli_n} spec_null={nulls}", [ev])
    A.exit_app(port, proc.pid)

    # 保留：已有规格外层校验不改规格/徽标
    p0, pt0 = R2.launch([])
    A.api(pt0, "POST", "/launch/api/demo/reset", {"case": "connector"})
    A.exit_app(pt0, p0.pid)
    proc, port = R2.launch(["--demo", "connector", "--view", "studio"])
    time.sleep(3)
    R2.dom(port, "document.getElementById('btn-run').click()")
    time.sleep(2)
    b0 = R2.dom(port, "document.getElementById('run-badge').innerText")
    s0 = R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())")
    R2.dom(port, "document.getElementById('btn-spec-validate').click()")
    time.sleep(0.6)
    b1 = R2.dom(port, "document.getElementById('run-badge').innerText")
    s1 = R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())")
    rec("保留", "已有规格外层校验→规格/徽标不变", "PASS" if b0 == b1 and s0 == s1 and "FAIL" in b1 else "FAIL",
        f"badge {b0!r}->{b1!r} spec不变={s0 == s1}")

    # 保留：未保存应用 → 失效 + 导出绑定
    ws = DATA / "workspaces" / "demos" / "connector"
    spec = json.loads((ws / "design-tests.json").read_text(encoding="utf-8"))
    spec2 = json.loads(json.dumps(spec)); spec2["tests"][0]["tolerance_mm"] = 2.0
    R2.dom(port, "document.getElementById('btn-spec-json').click()")
    R2.dom(port, "document.getElementById('spec-json').value = " + json.dumps(json.dumps(spec2, ensure_ascii=False)))
    R2.dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(1)
    b2 = R2.dom(port, "document.getElementById('run-badge').innerText")
    pay = R2.embedded(gui_export(port).read_text(encoding="utf-8"))
    rec("保留", "未保存应用→失效+导出绑定2.0 PASS", "PASS" if "未运行" in b2 and pay["result"]["overall_status"] == "PASS" and pay["spec"]["tests"][0]["tolerance_mm"] == 2.0 else "FAIL",
        f"badge={b2!r} export={pay['result']['overall_status']} tol={pay['spec']['tests'][0]['tolerance_mm']}")
    A.exit_app(port, proc.pid)

    # 构建追溯
    proc, port = R2.launch([])
    b = A.api(port, "GET", "/launch/api/health")[1].get("build", {})
    dirty_src = sorted(x["path"] for x in b.get("dirty_files", []) if x["status"] == "M" and x["path"].startswith("src/"))
    expect = ["src/eprj3_doctor/cli.py", "src/eprj3_doctor/html_design_report.py", "src/eprj3_doctor/studio.py", "src/eprj3_doctor/studio_static/app.js"]  # cli.py 错误输入 UX 修复加入修改集
    rec("追溯", "dirty_files三文件+指纹+tag", "PASS" if all(e in dirty_src for e in expect) and len(str(b.get("input_fingerprint"))) == 64 and b.get("build_tag") == EXPECT_TAG else "FAIL",
        f"dirty_src={dirty_src} fp={str(b.get('input_fingerprint'))[:16]} tag={b.get('build_tag')}")
    ok_exit = A.exit_app(port, proc.pid)
    rec("退出", "退出清理", "PASS" if ok_exit else "FAIL")

    out = {"results": RESULTS, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    (EVID / "regression-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    print(f"\n== rc3-win5 回归: {len(RESULTS)} 项, FAIL {len(fails)} ==\n证据: {EVID}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
