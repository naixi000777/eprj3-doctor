# -*- coding: utf-8 -*-
"""开发模式快速冒烟（进程内，不打包、不开窗口）：整合迁移后的启动层+核心联动。

验证：首页/健康/无工程409/错误目录400/正常工程findings/八视图/无规格导出inspection
+ HTML内嵌JSON与伴随JSON一致。打包前快速失败用；正式证据以 scripts/windows/
acceptance_run.py 与 regression_win2..5.py 对打包产物的结果为准。
运行：python scripts/windows/smoke_dev.py
"""
from __future__ import annotations

import json
import re
import sys
import threading
import time
import http.client
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "packaging" / "windows"))

from launcher.server import AppContext, make_server  # noqa: E402
from launcher.state import StateHolder  # noqa: E402
from launcher import demos  # noqa: E402

RESULTS = []


def rec(name, ok, detail=""):
    RESULTS.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})
    print(f"  [{'✓' if ok else '✗'}] {name} — {detail[:160]}", flush=True)


def api(port, method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    try:
        payload = json.dumps(body).encode() if body is not None else None
        conn.request(method, path, body=payload, headers={"Content-Type": "application/json"})
        r = conn.getresponse()
        raw = r.read().decode("utf-8")
        try:
            return r.status, json.loads(raw)
        except json.JSONDecodeError:
            return r.status, raw
    finally:
        conn.close()


def embedded(html):
    m = re.search(r'<script type="application/json" id="eprj3-result">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace("<\\/", "</"))


def main():
    holder = StateHolder()
    ctx = AppContext(holder)
    httpd, port = make_server(holder, ctx, 0)
    th = threading.Thread(target=httpd.serve_forever, daemon=True)
    th.start()
    try:
        s, home = api(port, "GET", "/")
        rec("首页200中文", s == 200 and "工程" in home, f"status={s}")
        s, h = api(port, "GET", "/launch/api/health")
        rec("健康检查", s == 200 and h.get("ok"), f"version={h.get('version')}")
        s, r = api(port, "GET", "/api/state")
        rec("无工程API→409", s == 409 and r.get("error") == "no_project", f"status={s}")
        s, r = api(port, "POST", "/launch/api/open", {"path": str(REPO / "docs")})
        rec("错误目录→400", s == 400 and r.get("error") == "unsupported_format", f"{r.get('error')}")
        fx = REPO / "tests" / "fixtures" / "typec-breath-led"
        s, r = api(port, "POST", "/launch/api/open", {"path": str(fx)})
        rec("正常工程导入", s == 200 and r.get("ok"), f"name={r.get('meta', {}).get('project_name')}")
        s, st = api(port, "GET", "/api/state")
        n = len(st.get("inspection", {}).get("findings", []))
        rec("普通工程真实findings", s == 200 and n >= 1, f"findings={n}")
        views = [("material", "error", "FAIL"), ("material", "fixed", "PASS"), ("material", "compare", "PASS"),
                 ("connector", "compare", "FAIL"), ("connector", "before", "PASS"),
                 ("fakefix", "deleted", "FAIL"), ("fakefix", "ruleoff", "INCONCLUSIVE"), ("fakefix", "moved", "FAIL")]
        allok = True
        for case, view, expect in views:
            s, r = api(port, "POST", "/launch/api/demo/open", {"case": case, "view": view, "autorun": True})
            got = r.get("results", {}).get("overall_status")
            if got != expect:
                allok = False
                rec(f"八视图 {case}/{view}", False, f"expect {expect} got {got}")
        if allok:
            rec("三案例八视图实时判定", True, "全部符合预期")
        # 无规格普通工程导出 inspection
        proj = REPO / "tests" / "fixtures" / "sch-pcb-mismatch" / "project"
        api(port, "POST", "/launch/api/open", {"path": str(proj)})
        s, exp = api(port, "POST", "/launch/api/report/export", {})
        rp = Path(exp["path"])
        pay = embedded(rp.read_text(encoding="utf-8"))
        comp = json.loads(rp.with_suffix(".json").read_text(encoding="utf-8"))
        ok = (exp["kind"] == "inspection" and pay["kind"] == "inspection"
              and pay["design_tests"]["status"] == "not_run" and comp == pay
              and len(pay["inspection"]["findings"]) == 2)
        rec("无规格导出inspection+伴随JSON一致", ok,
            f"kind={exp['kind']} findings={len(pay['inspection']['findings'])} comp==pay={comp == pay}")
        # 探针默认关闭
        s, r = api(port, "POST", "/launch/api/debug/dom", {"script": "1+1"})
        rec("DOM探针默认关闭403", s == 403 and r.get("error") == "debug_disabled", f"status={s}")
    finally:
        httpd.shutdown()
        httpd.server_close()
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    print(f"\n== dev smoke: {len(RESULTS)} 项, FAIL {len(fails)} ==", flush=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
