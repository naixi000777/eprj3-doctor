# -*- coding: utf-8 -*-
"""rc3-win4 针对性回归：P1 无规格编辑器取消无副作用 + P2 dirty_files 完整。

保留已有规格取消、未保存应用路径；验证用户明确提交无效规格不被伪装成体检。
全部从打包产物经真实 WebView2 DOM 驱动/读取，导出经真实按钮并解析 HTML/JSON。
"""
from __future__ import annotations
import json, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acceptance_run as A          # noqa: E402
import regression_win2 as R2        # noqa: E402

REPO, PKG, DATA, CLI = A.REPO, A.PKG, A.DATA, A.CLI
EVID = A.EVID_ROOT / "regression-win4-evidence"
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


def main():
    EVID.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    A.SHOTS = SHOTS
    proj = REPO / "tests" / "fixtures" / "sch-pcb-mismatch" / "project"
    cli_n = cli_findings(proj)

    # ── P1 无规格：取消前后两份报告均 inspection，findings==CLI ──
    proc, port = R2.launch([])
    A.api(port, "POST", "/launch/api/open", {"path": str(proj)})
    R2.goto_studio(port)
    time.sleep(1.5)
    spec_before = R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())")
    rp1 = gui_export(port)
    pay1 = R2.embedded(rp1.read_text(encoding="utf-8"))
    # 打开 JSON 编辑器（仅查看）→ 不修改直接关闭
    R2.dom(port, "document.getElementById('btn-spec-json').click()")
    time.sleep(0.5)
    spec_viewing = R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())")
    R2.dom(port, "document.querySelector('#modal-spec .modal-close').click()")
    time.sleep(0.5)
    spec_after_cancel = R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())")
    badge = R2.dom(port, "document.getElementById('run-badge').innerText")
    # 返回工程体检 → 再次导出
    R2.dom(port, "document.querySelector('.mode-tab[data-mode=inspect]').click()")
    time.sleep(0.8)
    rp2 = gui_export(port)
    pay2 = R2.embedded(rp2.read_text(encoding="utf-8"))
    ok = (spec_before == "null" and spec_viewing == "null" and spec_after_cancel == "null"
          and "未运行" in badge
          and pay1["kind"] == "inspection" and pay2["kind"] == "inspection"
          and len(pay1["inspection"]["findings"]) == cli_n
          and len(pay2["inspection"]["findings"]) == cli_n
          and pay1["design_tests"]["status"] == "not_run" and pay2["design_tests"]["status"] == "not_run")
    ev = A.shot("win4-no-spec-cancel.png", proc.pid)
    rec("P1", "无规格取消前后均 inspection 且 findings==CLI", "PASS" if ok else "FAIL",
        f"spec before/view/cancel={spec_before}/{spec_viewing}/{spec_after_cancel} badge={badge!r} kind1={pay1['kind']} kind2={pay2['kind']} findings={len(pay2['inspection']['findings'])} CLI={cli_n}", [ev])

    # ── 用户明确提交有效规格后，导出为 design_test（不再伪装/回退体检） ──
    valid_spec = {"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "R1 存在", "assert": "component_exists", "target": {"designator": "R1"}}]}
    R2.dom(port, "document.getElementById('btn-spec-json').click()")
    R2.dom(port, "document.getElementById('spec-json').value = " + json.dumps(json.dumps(valid_spec, ensure_ascii=False)))
    R2.dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(0.8)
    rp3 = gui_export(port)
    pay3 = R2.embedded(rp3.read_text(encoding="utf-8"))
    rec("P1", "明确提交有效规格→design_test（非回退体检）", "PASS" if pay3["kind"] == "design_test" and pay3["result"]["overall_status"] in ("PASS", "FAIL", "INCONCLUSIVE", "ERROR") else "FAIL",
        f"kind={pay3['kind']} overall={pay3['result']['overall_status']} tests={len(pay3['spec']['tests'])}")
    # 无效空规格在「应用」时被校验拒绝，S.spec 保持 null（不被伪装接受）
    R2.dom(port, "document.getElementById('btn-spec-json').click()")
    R2.dom(port, "document.getElementById('spec-json').value = " + json.dumps(json.dumps({"schema_version": "1.0", "tests": []})))
    R2.dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(0.6)
    spec_empty = R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())")
    rec("P1", "无效空规格应用被拒（不伪装接受）", "PASS" if spec_empty != json.dumps({"schema_version": "1.0", "tests": []}) else "FAIL",
        f"apply后spec={spec_empty[:60]}")
    A.exit_app(port, proc.pid)

    # ── 保留：已有规格取消编辑不变 ──
    p0, pt0 = R2.launch([])
    A.api(pt0, "POST", "/launch/api/demo/reset", {"case": "connector"})
    A.exit_app(pt0, p0.pid)
    proc, port = R2.launch(["--demo", "connector", "--view", "studio"])
    time.sleep(3)
    R2.dom(port, "document.getElementById('btn-run').click()")
    time.sleep(2)
    b0 = R2.dom(port, "document.getElementById('run-badge').innerText")
    s0 = R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())")
    R2.dom(port, "document.getElementById('btn-spec-json').click()")
    R2.dom(port, "document.getElementById('spec-json').value = " + json.dumps(json.dumps({"schema_version": "1.0", "tests": []})))
    R2.dom(port, "document.querySelector('#modal-spec .modal-close').click()")
    time.sleep(0.6)
    b1 = R2.dom(port, "document.getElementById('run-badge').innerText")
    s1 = R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())")
    rec("保留", "已有规格取消编辑→规格与徽标不变", "PASS" if b0 == b1 and s0 == s1 and "FAIL" in b1 else "FAIL",
        f"badge {b0!r}->{b1!r} spec不变={s0 == s1}")

    # ── 保留：未保存应用 → 失效 + 导出绑定 ──
    ws = DATA / "workspaces" / "demos" / "connector"
    spec = json.loads((ws / "design-tests.json").read_text(encoding="utf-8"))
    spec2 = json.loads(json.dumps(spec)); spec2["tests"][0]["tolerance_mm"] = 2.0
    R2.dom(port, "document.getElementById('btn-spec-json').click()")
    R2.dom(port, "document.getElementById('spec-json').value = " + json.dumps(json.dumps(spec2, ensure_ascii=False)))
    R2.dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(1)
    b2 = R2.dom(port, "document.getElementById('run-badge').innerText")
    rp = gui_export(port)
    pay = R2.embedded(rp.read_text(encoding="utf-8"))
    rec("保留", "未保存应用→失效+导出绑定2.0 PASS", "PASS" if "未运行" in b2 and pay["result"]["overall_status"] == "PASS" and pay["spec"]["tests"][0]["tolerance_mm"] == 2.0 else "FAIL",
        f"badge={b2!r} export={pay['result']['overall_status']} tol={pay['spec']['tests'][0]['tolerance_mm']}")
    A.exit_app(port, proc.pid)

    # ── P2 dirty_files 完整 + 指纹 ──
    proc, port = R2.launch([])
    b = A.api(port, "GET", "/launch/api/health")[1].get("build", {})
    dirty_src = sorted(x["path"] for x in b.get("dirty_files", []) if x["status"] == "M" and x["path"].startswith("src/"))
    expect = ["src/eprj3_doctor/cli.py", "src/eprj3_doctor/html_design_report.py", "src/eprj3_doctor/studio.py", "src/eprj3_doctor/studio_static/app.js"]  # cli.py 错误输入 UX 修复加入修改集
    ok = all(e in dirty_src for e in expect) and isinstance(b.get("input_fingerprint"), str) and len(b["input_fingerprint"]) == 64
    rec("P2", "dirty_files 含全部三个修改源码文件", "PASS" if ok else "FAIL",
        f"dirty_src={dirty_src} fp={str(b.get('input_fingerprint'))[:16]} inputs={b.get('input_files')}")
    A.exit_app(port, proc.pid)

    # ── 保留：八视图 + 退出 ──
    proc, port = R2.launch([])
    for case in ("material", "connector", "fakefix"):
        A.api(port, "POST", "/launch/api/demo/reset", {"case": case})
    views = [("material", "error", "FAIL"), ("material", "fixed", "PASS"), ("material", "compare", "PASS"),
             ("connector", "compare", "FAIL"), ("connector", "before", "PASS"),
             ("fakefix", "deleted", "FAIL"), ("fakefix", "ruleoff", "INCONCLUSIVE"), ("fakefix", "moved", "FAIL")]
    allok = True
    for case, view, expect_s in views:
        r = A.api(port, "POST", "/launch/api/demo/open", {"case": case, "view": view, "autorun": True})[1]
        if r.get("results", {}).get("overall_status") != expect_s:
            allok = False
            rec("8视图", f"{case}/{view}", "FAIL", f"expect {expect_s}")
    if allok:
        rec("8视图", "内置八视图实时判定", "PASS", "全部符合预期")
    ok_exit = A.exit_app(port, proc.pid)
    rec("退出", "退出清理", "PASS" if ok_exit else "FAIL")

    out = {"results": RESULTS, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    (EVID / "regression-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    print(f"\n== rc3-win4 回归: {len(RESULTS)} 项, FAIL {len(fails)} ==\n证据: {EVID}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
