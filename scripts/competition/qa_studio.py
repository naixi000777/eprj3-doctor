# -*- coding: utf-8 -*-
"""C 用户体验 — Studio HTTP 实测（integration 组）。

用全新 venv 的安装态 CLI 启动真实 Studio 服务（仅 127.0.0.1），经 HTTP 接口
驱动并断言；GUI-only 项标 INCONCLUSIVE/MANUAL。所有写操作只发生在 lab 工作目录。
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path

from .qa_common import (
    Check, QaContext, clean_env, free_port, hash_tree, http_json, port_open,
    run_check, run_cmd, wait_health,
)

EMBED_RE = re.compile(r'<script type="application/json" id="eprj3-result">(.*?)</script>', re.DOTALL)


class StudioSession:
    def __init__(self, ctx: QaContext, project: Path, *, spec: Path | None,
                 baseline: Path | None, port: int, label: str):
        self.ctx = ctx
        self.label = label
        self.port = port
        self.base = f"http://127.0.0.1:{port}"
        self.transcript: list[dict] = []
        outside = ctx.work("outside-cwd")
        outside.mkdir(parents=True, exist_ok=True)
        cmd = [str(ctx.venv_python), "-m", "eprj3_doctor.cli", "studio", str(project),
               "--port", str(port), "--no-browser"]
        if spec:
            cmd += ["--spec", str(spec)]
        if baseline:
            cmd += ["--baseline", str(baseline)]
        self.cmd = cmd
        self.proc = subprocess.Popen(cmd, cwd=str(outside), env=clean_env(),
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, encoding="utf-8", errors="replace")
        self.health = wait_health(self.base, timeout_s=40)

    def get(self, path: str):
        code, body = http_json(self.base, path)
        self.transcript.append({"method": "GET", "path": path, "code": code, "body": body})
        return code, body

    def post(self, path: str, body: dict):
        code, resp = http_json(self.base, path, method="POST", body=body)
        self.transcript.append({"method": "POST", "path": path, "request": body,
                                "code": code, "body": resp})
        return code, resp

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=10)
        out, err = self.proc.communicate()
        p = self.ctx.evidence(f"studio-{self.label}-transcript.json")
        p.write_text(json.dumps({"cmd": self.cmd, "http": self.transcript,
                                 "stdout": out, "stderr": err, "returncode": self.proc.returncode},
                                ensure_ascii=False, indent=2), encoding="utf-8")
        return str(p)


def _extract_embed(html: str) -> dict | None:
    m = EMBED_RE.search(html)
    if not m:
        return None
    try:
        return json.loads(m.group(1).replace("<\\/", "</"))
    except json.JSONDecodeError:
        return None


def run(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence
    repo = ctx.repo
    good = repo / "tests" / "fixtures" / "good-board" / "project"
    silk = repo / "tests" / "fixtures" / "silk-over-pad" / "project"

    def need_venv(cid, name):
        return Check(cid, name, "NOT_RUN", "前置 wheel/venv 未就绪（offline 组 B3/B4）")

    if not ctx.venv_python:
        for cid, name in (
            ("C5", "Studio 裸启动（无规格/基线）与健康检查"),
            ("C6", "真实画布数据（IR 焊盘/走线/板框）"),
            ("C7", "体检真实 findings 与 CLI 一致"),
            ("C8", "生成规格→运行→计数与判定一致"),
            ("C9", "导出 HTML 与 JSON 结果一致"),
            ("C10", "修改规格后旧结果失效"),
            ("C11", "外层校验/取消编辑无副作用"),
            ("C12", "切换工程不残留旧结果"),
            ("C13", "退出后端口释放"),
            ("C14", "Studio 全程原工程哈希不变"),
        ):
            run_check(ctx, checks, cid, name, lambda c=cid, n=name: need_venv(c, n))
        run_check(ctx, checks, "C15", "GUI-only 体验项（画布渲染/点击交互/WebView2）",
                  lambda: Check("C15", "", "INCONCLUSIVE",
                                "MANUAL：本质量门不做 GUI 断言；以 Windows 归属方的真实 DOM 回归与截图证据为准"
                                "（lab/test-results/windows/、lab/evidence/screenshots/）"))
        return checks

    # 基线：用安装态 CLI 从 good-board 生成（写入 lab，不触碰仓库）。
    baseline_path = ctx.work("good-board-baseline.json")
    rb = run_cmd([str(ctx.venv_python), "-m", "eprj3_doctor.cli", "baseline", "create",
                  str(good), "--out", str(baseline_path)],
                 cwd=ctx.work("outside-cwd"), env=clean_env(), timeout=120,
                 evidence=ev("studio-baseline-create.json"))
    baseline_ok = rb["returncode"] == 0 and baseline_path.is_file()

    spec1 = ctx.work("studio-spec-1.json")
    port = free_port()
    s1 = StudioSession(ctx, good, spec=spec1, baseline=baseline_path if baseline_ok else None,
                       port=port, label="good-board")
    if s1.health is None:  # 端口竞态重试一次
        s1.stop()
        port = free_port()
        s1 = StudioSession(ctx, good, spec=spec1, baseline=baseline_path if baseline_ok else None,
                           port=port, label="good-board")
    ev1 = None

    def c5():
        if s1.health is None:
            return Check("C5", "", "FAIL", "Studio 40s 内未就绪（/api/health 不可达）")
        code, st = s1.get("/api/state")
        ok = (code == 200 and s1.health.get("ok")
              and st.get("results") is None and st.get("spec") is None
              and st.get("meta", {}).get("mode") == "single")
        return Check("C5", "", "PASS" if ok else "FAIL",
                     f"health={s1.health} mode={st.get('meta', {}).get('mode')} "
                     f"spec_null={st.get('spec') is None} results_null={st.get('results') is None}",
                     reproduce=" ".join(s1.cmd))
    run_check(ctx, checks, "C5", "Studio 裸启动（无规格/基线）与健康检查", c5)

    def c6():
        code, st = s1.get("/api/state")
        pcb = (st.get("before") or {}).get("pcb", {})
        pads, tracks = len(pcb.get("pads", [])), len(pcb.get("tracks", []))
        outlines = len(pcb.get("board_outlines", []))
        docs = pcb.get("documents", [])
        doc_counts = docs[0].get("pad_count", 0) if docs else 0
        sch = (st.get("before") or {}).get("schematics")
        ok = code == 200 and pads > 0 and tracks > 0 and outlines > 0 and doc_counts > 0 and bool(sch)
        return Check("C6", "", "PASS" if ok else "FAIL",
                     f"pads={pads} tracks={tracks} outlines={outlines} doc0.pad_count={doc_counts} schematics={'有' if sch else '无'}")
    run_check(ctx, checks, "C6", "真实画布数据（IR 焊盘/走线/板框）", c6)

    def c7():
        code, st = s1.get("/api/state")
        insp = st.get("inspection")
        if not insp:
            return Check("C7", "", "NOT_RUN", "当前 studio.py 无 inspection 载荷（RC3 形态）；以 CLI 对照为准")
        r = run_cmd([str(ctx.venv_python), "-m", "eprj3_doctor.cli", "check", str(good), "--format", "json"],
                    cwd=ctx.work("outside-cwd"), env=clean_env(), timeout=120,
                    evidence=ev("studio-cli-compare.json"))
        cli_rep = json.loads(r["stdout"]) if r["returncode"] == 0 else {}
        cli_n = cli_rep.get("summary", {}).get("total_findings")
        insp_n = len(insp.get("findings", []))
        ok = cli_n is not None and insp_n == cli_n and insp.get("summary", {}).get("total_findings") == cli_n
        return Check("C7", "", "PASS" if ok else "FAIL",
                     f"Studio inspection findings={insp_n} == CLI total_findings={cli_n}")
    run_check(ctx, checks, "C7", "体检真实 findings 与 CLI 一致", c7)

    run_result: dict = {}

    def c8():
        code, gen = s1.post("/api/spec/generate", {})
        if code != 200 or not gen.get("tests"):
            return Check("C8", "", "FAIL", f"spec/generate 失败 code={code}")
        code, val = s1.post("/api/spec/validate", {"spec": gen})
        if not val.get("ok"):
            return Check("C8", "", "FAIL", f"生成的规格未通过校验: {val}")
        code, res = s1.post("/api/run", {"spec": gen})
        run_result.update(res)
        counts = res.get("counts", {})
        overall = res.get("overall_status")
        # 一致性：计数↔总判定的确定性关系
        consistent = (
            (counts.get("error", 0) > 0 and overall == "ERROR")
            or (counts.get("fail", 0) > 0 and overall == "FAIL")
            or (counts.get("fail", 0) == 0 and counts.get("error", 0) == 0
                and counts.get("inconclusive", 0) > 0 and overall == "INCONCLUSIVE")
            or (counts.get("fail", 0) == 0 and counts.get("error", 0) == 0
                and counts.get("inconclusive", 0) == 0 and counts.get("pass", 0) > 0 and overall == "PASS")
        )
        # good-board 对自家基线：期望 PASS（基线就绪时）
        expect_pass = baseline_ok and overall == "PASS"
        ok = code == 200 and counts.get("total", 0) > 0 and consistent and (expect_pass or not baseline_ok)
        detail = (f"overall={overall} counts={counts} baseline_ok={baseline_ok} "
                  f"计数↔判定一致={'是' if consistent else '否'}")
        if baseline_ok and overall != "PASS":
            detail += "；期望 good-board 对自家基线 PASS"
        return Check("C8", "", "PASS" if ok else "FAIL", detail,
                     reproduce=f"POST {s1.base}/api/run (spec 由 /api/spec/generate 生成)")
    run_check(ctx, checks, "C8", "生成规格→运行→计数与判定一致", c8)

    def c9():
        if not run_result:
            return Check("C9", "", "NOT_RUN", "依赖 C8 的运行结果")
        code, exp = s1.post("/api/export/html", {})
        html = exp.get("html", "") if isinstance(exp, dict) else ""
        embed = _extract_embed(html)
        if code != 200 or not html or embed is None:
            return Check("C9", "", "FAIL", f"export/html 失败或无嵌入 JSON code={code} embed={'有' if embed else '无'}")
        kind = embed.get("kind") or exp.get("kind")
        if kind == "design_test":
            emb_res = embed.get("result", {})
            same_counts = emb_res.get("counts") == run_result.get("counts")
            same_overall = emb_res.get("overall_status") == run_result.get("overall_status")
            emb_rows = [(t.get("id"), t.get("status")) for t in emb_res.get("results", [])]
            run_rows = [(t.get("id"), t.get("status")) for t in run_result.get("results", [])]
            ok = same_counts and same_overall and emb_rows == run_rows
            detail = f"kind=design_test counts一致={same_counts} overall一致={same_overall} 逐条id/status一致={emb_rows == run_rows}"
        else:
            insp = embed.get("inspection", {})
            code2, st = s1.get("/api/state")
            ok = insp.get("summary") == (st.get("inspection") or {}).get("summary")
            detail = f"kind={kind}（无运行结果时导出体检报告）summary一致={ok}"
        ev("studio-export.html").write_text(html, encoding="utf-8")
        return Check("C9", "", "PASS" if ok else "FAIL", detail, [str(ev("studio-export.html"))])
    run_check(ctx, checks, "C9", "导出 HTML 与 JSON 结果一致", c9)

    def c10():
        if not run_result:
            return Check("C10", "", "NOT_RUN", "依赖 C8 的运行结果")
        code, gen = s1.post("/api/spec/generate", {})
        if code != 200 or not gen.get("tests"):
            return Check("C10", "", "FAIL", "无法重新生成规格")
        modified = json.loads(json.dumps(gen))
        modified["tests"][0]["name"] = "QA-修改后的测试名"
        spec_before = spec1.read_bytes() if spec1.is_file() else None
        code, sv = s1.post("/api/spec/save", {"spec": modified})
        if not sv.get("ok"):
            return Check("C10", "", "FAIL", f"spec/save 失败: {sv}")
        code, st = s1.get("/api/state")
        results_null = st.get("results") is None
        spec_updated = st.get("spec", {}).get("tests", [{}])[0].get("name") == "QA-修改后的测试名"
        ok = results_null and spec_updated
        return Check("C10", "", "PASS" if ok else "FAIL",
                     f"保存修改规格后 results_null={results_null}（旧结果必须失效）spec已更新={spec_updated}",
                     reproduce=f"POST {s1.base}/api/spec/save → GET /api/state")
    run_check(ctx, checks, "C10", "修改规格后旧结果失效", c10)

    def c11():
        spec_bytes = spec1.read_bytes() if spec1.is_file() else None
        code, val = s1.post("/api/spec/validate", {"spec": {"schema_version": "9.9", "tests": []}})
        rejected = code == 200 and val.get("ok") is False and val.get("errors")
        spec_after = spec1.read_bytes() if spec1.is_file() else None
        unchanged = spec_bytes == spec_after
        code, st = s1.get("/api/state")
        results_still_null = st.get("results") is None
        ok = rejected and unchanged and results_still_null
        return Check("C11", "", "PASS" if ok else "FAIL",
                     f"非法规格被拒={rejected} 规格文件未变={unchanged} 未产生结果={results_still_null}（外层校验/取消编辑无副作用）")
    run_check(ctx, checks, "C11", "外层校验/取消编辑无副作用", c11)

    ev1 = s1.stop()

    def c12():
        spec2 = ctx.work("studio-spec-2.json")
        s2 = StudioSession(ctx, silk, spec=spec2, baseline=None, port=port, label="silk-over-pad")
        try:
            if s2.health is None:
                return Check("C12", "", "FAIL", "切换工程后 Studio 未就绪")
            code, st = s2.get("/api/state")
            root = (st.get("before") or {}).get("project", {}).get("root_dir", "")
            switched = root.replace("\\", "/").endswith("silk-over-pad/project")
            results_null = st.get("results") is None
            spec_null = st.get("spec") is None
            insp = st.get("inspection") or {}
            warn = insp.get("summary", {}).get("warning", 0)
            ok = code == 200 and switched and results_null and spec_null and warn >= 1
            return Check("C12", "", "PASS" if ok else "FAIL",
                         f"root已切换={switched} results_null={results_null} spec_null={spec_null} "
                         f"silk-over-pad inspection.warning={warn}（期望≥1，W001）")
        finally:
            s2.stop()
    run_check(ctx, checks, "C12", "切换工程不残留旧结果", c12)

    def c13():
        time.sleep(0.5)
        released = not port_open(port)
        return Check("C13", "", "PASS" if released else "FAIL",
                     f"端口 {port} 退出后 connect_ex {'拒绝（已释放）' if released else '仍可连接（未释放）'}")
    run_check(ctx, checks, "C13", "退出后端口释放", c13)

    def c14():
        before = ctx.facts.get("fixture_hashes_before")
        if before is None:
            return Check("C14", "", "NOT_RUN", "offline 组未先行采集哈希基准")
        after = {n: hash_tree(repo / "tests" / "fixtures" / n / "project")
                 for n in ("good-board", "silk-over-pad")}
        ev("fixture-hashes-after-studio.json").write_text(json.dumps(after, ensure_ascii=False, indent=2), encoding="utf-8")
        changed = [n for n in after if before.get(n) != after[n]]
        return Check("C14", "", "FAIL" if changed else "PASS",
                     f"变化工程: {changed}" if changed else "Studio 全程 good-board/silk-over-pad 工程树哈希不变",
                     [str(ev("fixture-hashes-after-studio.json"))])
    run_check(ctx, checks, "C14", "Studio 全程原工程哈希不变", c14)

    def c15():
        return Check("C15", "", "INCONCLUSIVE",
                     "MANUAL：画布渲染/点击交互/WebView2 外壳为 GUI-only；以 Windows 归属方的真实 DOM 回归"
                     "（regression_win5.py 等）与 lab/evidence/screenshots/ 截图为准，本门不做假 PASS")
    run_check(ctx, checks, "C15", "GUI-only 体验项（画布渲染/点击交互/WebView2）", c15)

    def c16():
        r = run_cmd([str(ctx.venv_python), "-m", "eprj3_doctor.cli", "studio"],
                    cwd=ctx.work("outside-cwd"), env=clean_env(), timeout=60,
                    evidence=ev("studio-no-target.json"))
        ok = r["returncode"] == 2 and "target" in (r["stderr"] or "")
        return Check("C16", "", "PASS" if ok else "FAIL",
                     f"无工程参数启动: exit={r['returncode']}（期望 2，argparse 明确报错）",
                     [str(ev("studio-no-target.json"))])
    run_check(ctx, checks, "C16", "无工程参数启动明确报错", c16)

    return checks