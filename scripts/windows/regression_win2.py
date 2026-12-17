# -*- coding: utf-8 -*-
"""rc3-win2 打包产物真实回归：GUI 真实 DOM ↔ CLI 交叉对照 + 导出 HTML/JSON 解析一致性。

禁止仅凭接口成功/页面打开/文件生成/规则执行数判定通过。
运行：python scripts/windows/regression_win2.py（路径经 EPRJ3_WIN_* 环境变量参数化）
"""
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acceptance_run as A  # noqa: E402  复用启动/截图/进程 helpers

REPO, PKG, EXE, CLI = A.REPO, A.PKG, A.EXE, A.CLI
EVID = A.EVID_ROOT / "regression-win2-evidence"
SHOTS = EVID / "screenshots"
DATA = A.DATA
RESULTS = []


def rec(item, name, status, detail="", evidence=None):
    RESULTS.append({"item": item, "name": name, "status": status, "detail": detail,
                    "evidence": evidence or [], "at": time.strftime("%H:%M:%S")})
    print(f"  [{'✓' if status == 'PASS' else '✗' if status == 'FAIL' else '≈'}] {item} {name} — {detail[:170]}", flush=True)


def debug_env():
    env = A.clean_env()
    env["EPRJ3_STUDIO_DEBUG"] = "1"
    return env


def launch(args):
    proc = subprocess.Popen([str(EXE)] + args, cwd=str(PKG), env=debug_env())
    inst = A.wait_instance(proc.pid)
    if not inst:
        raise RuntimeError("launch failed")
    A.wait_health(inst["port"])
    return proc, inst["port"]


def dom(port, script):
    s, r = A.api(port, "POST", "/launch/api/debug/dom", {"script": script}, timeout=60)
    if s != 200 or r.get("error"):
        raise RuntimeError(f"dom probe failed: {r}")
    return r.get("result")


def goto_studio(port):
    dom(port, "location.href='/studio'")
    for _ in range(40):
        time.sleep(0.5)
        try:
            v = dom(port, "document.getElementById('issue-count') ? document.getElementById('issue-count').textContent : null")
            if v is not None:
                return
        except Exception:
            pass
    raise RuntimeError("studio DOM not ready")


def cli_check(proj):
    p = subprocess.run([str(CLI), "check", str(proj), "--format", "json"], env=A.clean_env(),
                       capture_output=True, text=True, encoding="utf-8", cwd=str(PKG))
    return json.loads(p.stdout)


def embedded(html):
    m = re.search(r'<script type="application/json" id="eprj3-result">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    EVID.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    A.SHOTS = SHOTS  # 让 A.shot 输出到本证据目录
    ext = EVID / "包外工程"
    ext.mkdir(parents=True, exist_ok=True)
    fx = REPO / "tests" / "fixtures"

    # ── P0-1 单工程 GUI DOM ↔ CLI ───────────────────────────────
    cases = [("sch-pcb-mismatch", 2, "FAIL"), ("dup-refdes", 3, "FAIL"),
             ("good-board", 0, "PASS"), ("typec-breath-led", 9, "PASS")]
    for name, expect_count, expect_concl in cases:
        proj = ext / name
        if proj.exists():
            shutil.rmtree(proj)
        src = fx / name if name == "typec-breath-led" else fx / name / "project"
        shutil.copytree(src, proj)
        proc, port = launch([])
        s, r = A.api(port, "POST", "/launch/api/open", {"path": str(proj)})
        goto_studio(port)
        time.sleep(1.5)
        cli = cli_check(proj)
        cli_total = cli["summary"]["total_findings"]
        cli_concl = "PASS" if cli["summary"]["passed"] else "FAIL"
        dom_count = int(dom(port, "document.getElementById('issue-count').textContent"))
        insp_text = dom(port, "document.getElementById('inspector').innerText")
        api_state = A.api(port, "GET", "/api/state")[1]
        api_findings = len(api_state["inspection"]["findings"])
        ok = (dom_count == cli_total == expect_count and api_findings == cli_total
              and cli_concl == expect_concl and "体检结论" in insp_text
              and expect_concl in insp_text and "已执行" in insp_text)
        # 禁用/执行状态不得标 PASS：inspector 规则明细应含「已执行」而非 executed→PASS
        ev = A.shot(f"p01-{name}-gui.png", proc.pid)
        rec("P0-1", f"{name} GUI DOM↔CLI", "PASS" if ok else "FAIL",
            f"DOM问题数={dom_count} CLI={cli_total} API={api_findings} 结论={cli_concl} 含已执行/体检结论={'已执行' in insp_text}", [ev])
        if name == "sch-pcb-mismatch":
            # 位号/严重度交叉对照
            dom_rows = dom(port, "JSON.stringify(Array.from(document.querySelectorAll('#issues-list .i-msg')).map(e=>e.textContent))")
            cli_msgs = [f["message"] for f in cli["findings"]]
            hit = sum(1 for m in cli_msgs if any(m in row for row in json.loads(dom_rows)))
            rec("P0-1", f"{name} 问题描述逐条命中", "PASS" if hit == len(cli_msgs) else "FAIL",
                f"{hit}/{len(cli_msgs)}", [ev])
        A.exit_app(port, proc.pid)

    # ── P0-2 保存新规格后导出旧 PASS（连接器 compare，GUI 真实驱动） ──
    proc, port = launch(["--demo", "connector", "--view", "studio"])
    time.sleep(3)
    ws = DATA / "workspaces" / "demos" / "connector"
    spec = json.loads((ws / "design-tests.json").read_text(encoding="utf-8"))
    spec2 = json.loads(json.dumps(spec)); spec2["tests"][0]["tolerance_mm"] = 2.0
    spec05 = json.loads(json.dumps(spec)); spec05["tests"][0]["tolerance_mm"] = 0.05

    def set_modal(s):
        dom(port, "document.getElementById('btn-spec-json').click()")
        dom(port, "document.getElementById('spec-json').value = " + json.dumps(json.dumps(s, ensure_ascii=False)))

    # GUI 运行 tol=2.0 → PASS
    set_modal(spec2)
    dom(port, "document.getElementById('btn-json-run').click()")
    time.sleep(2)
    badge1 = dom(port, "document.getElementById('run-badge').innerText")
    # GUI 应用 tol=0.05（未保存）→ 保存 → 结果失效应显示未运行
    set_modal(spec05)
    dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(0.5)
    dom(port, "document.getElementById('btn-spec-save').click()")
    time.sleep(1.2)
    badge2 = dom(port, "document.getElementById('run-badge').innerText")
    # 导出（服务端按当前有效规格重算）
    s, exp = A.api(port, "POST", "/launch/api/report/export", {})
    html = Path(exp["path"]).read_text(encoding="utf-8")
    pay = embedded(html)
    comp = json.loads(Path(exp["path"]).with_suffix(".json").read_text(encoding="utf-8"))
    t001 = next(t for t in pay["result"]["results"] if t["id"] == "T001")
    ok = ("PASS" in badge1 and "未运行" in badge2
          and exp["overall_status"] == "FAIL" and pay["result"]["overall_status"] == "FAIL"
          and pay["spec"]["tests"][0]["tolerance_mm"] == 0.05
          and t001["expected"]["max_displacement_mm"] == 0.05
          and comp == pay)
    ev = A.shot("p02-connector-stale-export.png", proc.pid)
    rec("P0-2", "GUI改松PASS→改严保存→导出重算FAIL", "PASS" if ok else "FAIL",
        f"badge1={badge1!r} save后badge={badge2!r} export={exp['overall_status']} spec_tol={pay['spec']['tests'][0]['tolerance_mm']} expected={t001['expected']['max_displacement_mm']} 伴随==内嵌={comp == pay}", [ev])
    # 反向：由严改松保存后导出应 PASS
    set_modal(spec2)
    dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(0.3)
    dom(port, "document.getElementById('btn-spec-save').click()")
    time.sleep(1)
    s, exp2 = A.api(port, "POST", "/launch/api/report/export", {})
    pay2 = embedded(Path(exp2["path"]).read_text(encoding="utf-8"))
    rec("P0-2", "反向由严改松→导出PASS", "PASS" if exp2["overall_status"] == "PASS" and pay2["spec"]["tests"][0]["tolerance_mm"] == 2.0 else "FAIL",
        f"export={exp2['overall_status']}")
    # 连续导出一致性
    s, exp3 = A.api(port, "POST", "/launch/api/report/export", {})
    pay3 = embedded(Path(exp3["path"]).read_text(encoding="utf-8"))
    rec("P0-2", "连续导出结果一致", "PASS" if pay3["result"]["overall_status"] == pay2["result"]["overall_status"] else "FAIL")
    A.exit_app(port, proc.pid)

    # ── P0-3 无规格导出真实体检（GUI 体检页直出） ────────────────
    proj = ext / "sch-pcb-mismatch"
    proc, port = launch([])
    A.api(port, "POST", "/launch/api/open", {"path": str(proj)})
    goto_studio(port)
    time.sleep(1)
    s, exp = A.api(port, "POST", "/launch/api/report/export", {})
    html = Path(exp["path"]).read_text(encoding="utf-8")
    pay = embedded(html)
    comp = json.loads(Path(exp["path"]).with_suffix(".json").read_text(encoding="utf-8"))
    cli = cli_check(proj)
    ok = (exp["kind"] == "inspection" and pay["kind"] == "inspection"
          and len(pay["inspection"]["findings"]) == cli["summary"]["total_findings"] == 2
          and pay["design_tests"]["status"] == "not_run"
          and comp == pay and exp["overall_status"] is None
          and "未运行" in html and "问题明细" in html)
    ev = A.shot("p03-no-spec-inspection-gui.png", proc.pid)
    rec("P0-3", "无规格直出真实体检报告", "PASS" if ok else "FAIL",
        f"kind={exp['kind']} findings={len(pay['inspection']['findings'])} design={pay['design_tests']['status']} 伴随==内嵌={comp == pay}", [ev])
    # 从演示切回普通工程再导出
    A.api(port, "POST", "/launch/api/demo/open", {"case": "connector", "view": "compare", "autorun": True})
    A.api(port, "POST", "/launch/api/open", {"path": str(proj)})
    goto_studio(port)
    s, expb = A.api(port, "POST", "/launch/api/report/export", {})
    payb = embedded(Path(expb["path"]).read_text(encoding="utf-8"))
    rec("P0-3", "演示切回普通工程→体检报告", "PASS" if expb["kind"] == "inspection" and len(payb["inspection"]["findings"]) == 2 else "FAIL",
        f"kind={expb['kind']} findings={len(payb['inspection']['findings'])}")
    A.exit_app(port, proc.pid)

    # ── P1-4 同秒连续导出 + 双实例不覆盖 ─────────────────────────
    proc, port = launch(["--demo", "connector", "--view", "studio"])
    time.sleep(2)
    # 恢复连接器演示规格（P0-2 曾修改工作区），确保导出为 canonical FAIL
    A.api(port, "POST", "/launch/api/demo/reset", {"case": "connector"})
    A.api(port, "POST", "/launch/api/demo/open", {"case": "connector", "view": "compare", "autorun": True})
    time.sleep(1)
    exports = []
    paths = {}
    for _ in range(6):
        s, e = A.api(port, "POST", "/launch/api/report/export", {})
        exports.append(e)
        paths[e["filename"]] = e["path"]
    names = [e["filename"] for e in exports]
    hashes_before = {n: sha(p) for n, p in paths.items()}
    # 双实例同秒导出
    proc2, port2 = launch(["--demo", "connector", "--view", "studio"])
    time.sleep(2)
    s, e2 = A.api(port2, "POST", "/launch/api/report/export", {})
    exports.append(e2)
    hashes_after = {n: sha(p) for n, p in paths.items()}
    unique = len(set(names)) == len(names) and e2["filename"] not in names
    stable = hashes_before == hashes_after
    # 逐份解析内容有效
    parsed = all(embedded(Path(e["path"]).read_text(encoding="utf-8"))["result"]["overall_status"] == "FAIL" for e in exports)
    rec("P1-4", "同秒6次+双实例唯一且旧哈希不变", "PASS" if unique and stable and parsed else "FAIL",
        f"unique={unique} stable={stable} parsed={parsed} n={len(exports)}")
    A.exit_app(port2, proc2.pid)
    A.exit_app(port, proc.pid)

    # ── 八视图 + 退出清理复测 ───────────────────────────────────
    proc, port = launch([])
    for case in ("material", "connector", "fakefix"):
        A.api(port, "POST", "/launch/api/demo/reset", {"case": case})
    views = [("material", "error", "FAIL"), ("material", "fixed", "PASS"), ("material", "compare", "PASS"),
             ("connector", "compare", "FAIL"), ("connector", "before", "PASS"),
             ("fakefix", "deleted", "FAIL"), ("fakefix", "ruleoff", "INCONCLUSIVE"), ("fakefix", "moved", "FAIL")]
    allok = True
    for case, view, expect in views:
        s, r = A.api(port, "POST", "/launch/api/demo/open", {"case": case, "view": view, "autorun": True})
        got = r.get("results", {}).get("overall_status")
        if got != expect:
            allok = False
            rec("8视图", f"{case}/{view}", "FAIL", f"expect {expect} got {got}")
    if allok:
        rec("8视图", "内置八视图实时判定", "PASS", "全部符合预期")
    ok_exit = A.exit_app(port, proc.pid)
    residual = [json.loads(p.read_text(encoding="utf-8"))["pid"] for p in DATA.glob("run/instance-*.json")
                if A.pid_alive(json.loads(p.read_text(encoding="utf-8"))["pid"])]
    rec("退出", "退出清理无残留", "PASS" if ok_exit and not residual else "FAIL", f"residual={residual}")

    out = {"results": RESULTS, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "note": "全部从打包产物运行；GUI 经 EPRJ3_STUDIO_DEBUG=1 DOM 探针读取真实页面并与 CLI 交叉对照；导出 HTML 内嵌 JSON 与伴随 JSON 逐份解析比对。"}
    (EVID / "regression-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    print(f"\n== rc3-win2 回归: {len(RESULTS)} 项, FAIL {len(fails)} ==\n证据: {EVID}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
