# -*- coding: utf-8 -*-
"""rc3-win3 真实 GUI 回归：规格变更全入口失效 + 导出绑定当前已应用规格（无需写盘）。

覆盖：仅应用未保存 / 未保存但已重跑 / 保存后未重跑 / 取消编辑 / 反向修改 /
断言增删编辑·生成·锁定失效 / 迟到结果 / 构建追溯 / FAIL FAIL 重复文字消除 / 八视图 / 退出清理。
全部从打包产物经真实 WebView2 DOM 驱动与读取。
"""
from __future__ import annotations
import json, os, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acceptance_run as A          # noqa: E402
import regression_win2 as R2        # noqa: E402  复用 dom/goto_studio/launch/embedded

REPO, PKG, DATA = A.REPO, A.PKG, A.DATA
EVID = A.EVID_ROOT / "regression-win3-evidence"
EXPECT_TAG = os.environ.get("EPRJ3_WIN_EXPECT_TAG", "rc3-win3")
SHOTS = EVID / "screenshots"
RESULTS = []
REPORTS = DATA / "reports"


def rec(item, name, status, detail="", evidence=None):
    RESULTS.append({"item": item, "name": name, "status": status, "detail": detail,
                    "evidence": evidence or [], "at": time.strftime("%H:%M:%S")})
    print(f"  [{'✓' if status == 'PASS' else '✗'}] {item} {name} — {detail[:170]}", flush=True)


def newest_report():
    files = sorted(REPORTS.glob("report-*.html"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def gui_export(port):
    before = newest_report()
    A.api(port, "POST", "/launch/api/debug/dom", {"script": "document.getElementById('btn-export').click()"})
    for _ in range(40):
        time.sleep(0.3)
        now = newest_report()
        if now and now != before:
            return now
    raise RuntimeError("export did not produce new report")


def badge(port):
    return R2.dom(port, "document.getElementById('run-badge').innerText")


def cur_spec(port):
    return R2.dom(port, "JSON.stringify(window.EPRJ3Studio.getSpec())")


def set_modal(port, spec):
    R2.dom(port, "document.getElementById('btn-spec-json').click()")
    R2.dom(port, "document.getElementById('spec-json').value = " + json.dumps(json.dumps(spec, ensure_ascii=False)))


def main():
    EVID.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    A.SHOTS = SHOTS
    # 恢复连接器演示 canonical 规格
    p0, pt0 = R2.launch([])
    A.api(pt0, "POST", "/launch/api/demo/reset", {"case": "connector"})
    A.exit_app(pt0, p0.pid)

    proc, port = R2.launch(["--demo", "connector", "--view", "studio"])
    time.sleep(3)
    ws = DATA / "workspaces" / "demos" / "connector"
    spec = json.loads((ws / "design-tests.json").read_text(encoding="utf-8"))
    spec2 = json.loads(json.dumps(spec)); spec2["tests"][0]["tolerance_mm"] = 2.0
    spec05 = json.loads(json.dumps(spec)); spec05["tests"][0]["tolerance_mm"] = 0.05

    # 基线：GUI 运行 spec2 → PASS
    set_modal(port, spec2)
    R2.dom(port, "document.getElementById('btn-json-run').click()")
    time.sleep(2)
    b_run2 = badge(port)
    rec("P0-2", "GUI 运行 tol2.0 → PASS", "PASS" if "PASS" in b_run2 else "FAIL", f"badge={b_run2!r}")

    # ── 仅应用未保存：apply 0.05 → 徽标失效；导出绑定 0.05 → FAIL ──
    set_modal(port, spec05)
    R2.dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(1)
    b_apply = badge(port)
    dirty = R2.dom(port, "window.EPRJ3Studio.isDirty()")
    cs = json.loads(cur_spec(port))
    srv_spec = A.api(port, "GET", "/api/state")[1]["spec"]
    rp = gui_export(port)
    pay = R2.embedded(rp.read_text(encoding="utf-8"))
    comp = json.loads(rp.with_suffix(".json").read_text(encoding="utf-8"))
    t = next(x for x in pay["result"]["results"] if x["id"] == "T001")
    ok = ("未运行" in b_apply and dirty is True and cs["tests"][0]["tolerance_mm"] == 0.05
          and pay["result"]["overall_status"] == "FAIL"
          and pay["spec"]["tests"][0]["tolerance_mm"] == 0.05
          and t["expected"]["max_displacement_mm"] == 0.05 and comp == pay
          and srv_spec["tests"][0]["tolerance_mm"] == 2.0)  # 服务端未写盘规格不被污染
    ev = A.shot("win3-apply-unsaved.png", proc.pid)
    rec("P0-2", "仅应用未保存→徽标失效+导出绑定0.05 FAIL", "PASS" if ok else "FAIL",
        f"badge={b_apply!r} dirty={dirty} cur_tol={cs['tests'][0]['tolerance_mm']} export={pay['result']['overall_status']} expected={t['expected']['max_displacement_mm']} srv_tol={srv_spec['tests'][0]['tolerance_mm']} 伴随==内嵌={comp == pay}", [ev])

    # ── 未保存但已重跑：直接运行当前 0.05 → FAIL ──
    R2.dom(port, "document.getElementById('btn-run').click()")
    time.sleep(2)
    b_rerun = badge(port)
    rp = gui_export(port)
    pay = R2.embedded(rp.read_text(encoding="utf-8"))
    rec("P0-2", "未保存直接重跑→FAIL+导出一致", "PASS" if "FAIL" in b_rerun and pay["result"]["overall_status"] == "FAIL" and pay["spec"]["tests"][0]["tolerance_mm"] == 0.05 else "FAIL",
        f"badge={b_rerun!r} export={pay['result']['overall_status']}")

    # ── 保存后未重跑：save → 徽标失效；导出重算 FAIL ──
    R2.dom(port, "document.getElementById('btn-spec-save').click()")
    time.sleep(1.2)
    b_save = badge(port)
    rp = gui_export(port)
    pay = R2.embedded(rp.read_text(encoding="utf-8"))
    srv_spec = A.api(port, "GET", "/api/state")[1]["spec"]
    rec("P0-2", "保存未重跑→徽标失效+导出FAIL", "PASS" if "未运行" in b_save and pay["result"]["overall_status"] == "FAIL" and srv_spec["tests"][0]["tolerance_mm"] == 0.05 else "FAIL",
        f"badge={b_save!r} export={pay['result']['overall_status']} srv_tol={srv_spec['tests'][0]['tolerance_mm']}")

    # ── 取消编辑：运行 0.05 FAIL，打开编辑器改 2.0 后关闭（不应用）→ 规格/徽标不变 ──
    R2.dom(port, "document.getElementById('btn-run').click()")
    time.sleep(2)
    b_before_cancel = badge(port)
    set_modal(port, spec2)
    R2.dom(port, "document.querySelector('#modal-spec .modal-close').click()")
    time.sleep(0.8)
    b_cancel = badge(port)
    cs = json.loads(cur_spec(port))
    rec("P0-2", "取消编辑→规格与徽标不变", "PASS" if b_cancel == b_before_cancel and cs["tests"][0]["tolerance_mm"] == 0.05 and "FAIL" in b_cancel else "FAIL",
        f"before={b_before_cancel!r} after={b_cancel!r} cur_tol={cs['tests'][0]['tolerance_mm']}")

    # ── 反向修改：apply 2.0 → 徽标失效；导出 PASS ──
    set_modal(port, spec2)
    R2.dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(1)
    b_rev = badge(port)
    rp = gui_export(port)
    pay = R2.embedded(rp.read_text(encoding="utf-8"))
    rec("P0-2", "反向由严改松→徽标失效+导出PASS", "PASS" if "未运行" in b_rev and pay["result"]["overall_status"] == "PASS" and pay["spec"]["tests"][0]["tolerance_mm"] == 2.0 else "FAIL",
        f"badge={b_rev!r} export={pay['result']['overall_status']}")

    # ── 断言新增/锁定/删除/编辑 全入口失效 ──
    R2.dom(port, "document.getElementById('btn-run').click()")  # 先有 FAIL 结果
    time.sleep(2)
    b_has = badge(port)
    R2.dom(port, "window.EPRJ3Studio.addLocks(['R1'], ['position'])")  # 新增锁定断言
    time.sleep(1.5)
    b_lock = badge(port)
    rec("失效", "新增锁定断言→旧结果失效", "PASS" if "未运行" not in b_has and "未运行" in b_lock else "FAIL",
        f"before={b_has!r} after_lock={b_lock!r}")
    # 删除一条断言（ia-del-test 需 selSpecIdx；用 JSON 应用 fewer tests 触发）
    fewer = json.loads(cur_spec(port)); fewer["tests"] = fewer["tests"][:-1]
    set_modal(port, fewer)
    R2.dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(0.8)
    b_del = badge(port)
    rec("失效", "删除断言（JSON应用）→失效", "PASS" if "未运行" in b_del else "FAIL", f"badge={b_del!r}")

    # ── 迟到结果：运行中再编辑，旧结果不得恢复 ──
    R2.dom(port, "document.getElementById('btn-run').click()")
    R2.dom(port, "window.EPRJ3Studio && (document.getElementById('btn-spec-json').click())")
    set_modal(port, spec2)
    R2.dom(port, "document.getElementById('btn-json-apply').click()")
    time.sleep(2.5)
    b_late = badge(port)
    rec("失效", "运行中再编辑→不恢复旧结论", "PASS" if "未运行" in b_late else "FAIL",
        f"badge={b_late!r}（规格已变更，迟到结果应被丢弃）")

    # ── FAIL FAIL / PASS PASS 重复文字消除 ──
    A.api(port, "POST", "/launch/api/open", {"path": str(REPO / "tests" / "fixtures" / "sch-pcb-mismatch" / "project")})
    R2.goto_studio(port)
    time.sleep(1.5)
    insp = R2.dom(port, "document.getElementById('inspector').innerText")
    rec("UI", "体检结论无 FAIL FAIL/PASS PASS 重复", "PASS" if "FAIL FAIL" not in insp and "PASS PASS" not in insp and "体检结论" in insp else "FAIL",
        f"含体检结论={'体检结论' in insp}")
    ev = A.shot("win3-inspector-no-dup.png", proc.pid)
    A.exit_app(port, proc.pid)

    # ── 构建追溯 ──
    proc, port = R2.launch([])
    h = A.api(port, "GET", "/launch/api/health")[1]
    b = h.get("build", {})
    ok = (b.get("base_commit") == "027030790f47238a6ea4ee0c93398bfb267fe8b6"
          and b.get("base_src_tree") == "799e7b03f987052ca19a9c63fa86daef99050c6a"
          and b.get("working_tree_dirty") is True
          and isinstance(b.get("input_fingerprint"), str) and len(b["input_fingerprint"]) == 64
          and b.get("build_tag") == EXPECT_TAG)
    rec("追溯", "base基线/工作树dirty/输入指纹", "PASS" if ok else "FAIL",
        f"base={b.get('base_commit','')[:12]} base_src={b.get('base_src_tree','')[:12]} dirty={b.get('working_tree_dirty')} fp={str(b.get('input_fingerprint'))[:16]} inputs={b.get('input_files')}")
    ev = A.shot("win3-about-traceability.png", proc.pid)
    A.exit_app(port, proc.pid)

    # ── 八视图 + 退出清理 ──
    proc, port = R2.launch([])
    for case in ("material", "connector", "fakefix"):
        A.api(port, "POST", "/launch/api/demo/reset", {"case": case})
    views = [("material", "error", "FAIL"), ("material", "fixed", "PASS"), ("material", "compare", "PASS"),
             ("connector", "compare", "FAIL"), ("connector", "before", "PASS"),
             ("fakefix", "deleted", "FAIL"), ("fakefix", "ruleoff", "INCONCLUSIVE"), ("fakefix", "moved", "FAIL")]
    allok = True
    for case, view, expect in views:
        r = A.api(port, "POST", "/launch/api/demo/open", {"case": case, "view": view, "autorun": True})[1]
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
           "note": "全部从打包产物经真实 WebView2 DOM 驱动/读取；导出经 GUI 按钮触发并解析 HTML 内嵌 JSON 与伴随 JSON。"}
    (EVID / "regression-results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    print(f"\n== rc3-win3 回归: {len(RESULTS)} 项, FAIL {len(fails)} ==\n证据: {EVID}", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
