# -*- coding: utf-8 -*-
"""B 安装分发 + C CLI 用户体验（offline 组）：真实 wheel 构建 / 全新 venv 隔离 /
仓库外执行 / MCP stdio JSON-RPC / 静态资源 / 中文空格路径 / fixture 三案例 / 错误输入。"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from .qa_common import (
    Check, EXPECTED_VERSION, QaContext, clean_env, hash_tree, read_json, run_check, run_cmd,
    sha256_file,
)

FIXTURES = ("good-board", "sch-pcb-mismatch", "silk-over-pad")


def ensure_wheel_venv(ctx: QaContext, checks: list[Check] | None = None) -> bool:
    """构建 wheel + 全新 venv（幂等；成功后缓存到 ctx）。返回是否可用。"""
    if ctx.venv_python and ctx.venv_python.is_file():
        return True
    ev = ctx.evidence
    wheelhouse = ctx.lab / "wheelhouse"
    wheelhouse.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pip", "wheel", "--no-deps", "-w", str(wheelhouse), str(ctx.repo)]
    r = run_cmd(cmd, cwd=ctx.repo, timeout=600, evidence=ev("wheel-build.json"))
    if r["returncode"] != 0:
        # 记录真实失败；不安装 build 模块，不改用户系统配置。
        ctx.wheel_error = (r["stderr"] or r["stdout"] or "")[-800:]
        if checks is not None:
            run_check(ctx, checks, "B3", "wheel 实际构建（pip wheel --no-deps）",
                      lambda: Check("B3", "", "FAIL", f"pip wheel 退出码 {r['returncode']}：{ctx.wheel_error}",
                                    [str(ev("wheel-build.json"))], " ".join(cmd)))
        return False
    wheels = sorted(wheelhouse.glob("eprj3_doctor-*.whl"), key=lambda p: p.stat().st_mtime)
    if not wheels:
        ctx.wheel_error = "wheelhouse 中未找到 eprj3_doctor wheel"
        return False
    ctx.wheel_path = wheels[-1]
    ctx.facts["wheel_sha256"] = sha256_file(ctx.wheel_path)
    ctx.facts["wheel_name"] = ctx.wheel_path.name
    # 清理 pip 在源码树留下的生成物（仅验证过的固定路径）。
    for gen in (ctx.repo / "build", ctx.repo / "src" / "eprj3_doctor.egg-info",
                ctx.repo / "eprj3_doctor.egg-info"):
        if gen.exists() and gen.resolve().is_relative_to(ctx.repo.resolve()):
            shutil.rmtree(gen, ignore_errors=True)
    venv_dir = ctx.lab / "venvs" / "qa-wheel"
    if venv_dir.exists():
        resolved = venv_dir.resolve()
        if resolved.is_relative_to((ctx.lab / "venvs").resolve()) and resolved.name == "qa-wheel":
            shutil.rmtree(resolved, ignore_errors=True)
    r = run_cmd([sys.executable, "-m", "venv", str(venv_dir)], timeout=300,
                evidence=ev("venv-create.json"))
    if r["returncode"] != 0:
        ctx.wheel_error = f"venv 创建失败: {(r['stderr'] or '')[-400:]}"
        return False
    vpy = venv_dir / "Scripts" / "python.exe"
    if not vpy.is_file():
        vpy = venv_dir / "bin" / "python"
    r = run_cmd([str(vpy), "-m", "pip", "install", "--no-index", "--no-deps", str(ctx.wheel_path)],
                timeout=300, evidence=ev("venv-install.json"))
    if r["returncode"] != 0:
        ctx.wheel_error = f"venv 安装失败: {(r['stderr'] or '')[-400:]}"
        return False
    ctx.venv_dir = venv_dir
    ctx.venv_python = vpy
    return True


def _cli(ctx: QaContext, args: list[str], *, evidence_name: str, cwd: Path | None = None,
         timeout: float = 120) -> dict:
    outside = cwd or ctx.work("outside-cwd")
    outside.mkdir(parents=True, exist_ok=True)
    return run_cmd([str(ctx.venv_python), "-m", "eprj3_doctor.cli", *args],
                   cwd=outside, env=clean_env(), timeout=timeout,
                   evidence=ctx.evidence(evidence_name))


def _mcp_session(ctx: QaContext, requests: list[dict], evidence_name: str,
                 cwd: Path | None = None) -> dict:
    """最小 stdio JSON-RPC 客户端：批量发送→关闭 stdin→按 id 匹配响应。"""
    import subprocess
    outside = cwd or ctx.work("outside-cwd")
    outside.mkdir(parents=True, exist_ok=True)
    payload = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in requests)
    proc = subprocess.Popen(
        [str(ctx.venv_python), "-m", "eprj3_doctor.cli", "mcp"],
        cwd=str(outside), env=clean_env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
    )
    try:
        out, err = proc.communicate(input=payload, timeout=120)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        rc = None
    responses = {}
    bad_lines = []
    for line in (out or "").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and "id" in obj:
                responses[obj["id"]] = obj
            else:
                bad_lines.append(line[:200])
        except json.JSONDecodeError:
            bad_lines.append(line[:200])
    transcript = {"requests": requests, "stdout": out, "stderr": err, "returncode": rc,
                  "non_json_stdout_lines": bad_lines}
    p = ctx.evidence(evidence_name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"responses": responses, "returncode": rc, "bad_lines": bad_lines,
            "stderr": err, "evidence": str(p)}


def run(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence
    repo = ctx.repo

    # 任何 CLI/MCP 执行之前，先快照原工程哈希（C4/C10 只读性对照基准）。
    if "fixture_hashes_before" not in ctx.facts:
        before = {n: hash_tree(repo / "tests" / "fixtures" / n / "project") for n in FIXTURES}
        ctx.facts["fixture_hashes_before"] = before
        ev("fixture-hashes-before.json").write_text(
            json.dumps(before, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- B1 声明核对 ----
    def b1():
        import tomllib
        pp = tomllib.loads((repo / "pyproject.toml").read_text(encoding="utf-8"))
        req = pp["project"]["requires-python"]
        deps = pp["project"]["dependencies"]
        ok = req == ">=3.10" and deps == []
        return Check("B1", "Python 3.10+ 声明与零第三方运行时依赖声明", "PASS" if ok else "FAIL",
                     f"requires-python={req!r}, dependencies={deps!r}",
                     reproduce=f"type {repo}\\pyproject.toml")
    run_check(ctx, checks, "B1", "Python 3.10+ 声明与零第三方运行时依赖声明", b1)

    # ---- B2 实际 import 扫描（核心=src 必须零第三方；packaging/windows 为构建/宿主层，
    #      其依赖须在 requirements-build.txt 声明或为本地模块，否则 FAIL）----
    def b2():
        from .qa_common import classify_third_party, import_roots
        # 核心运行时：src/**
        core_third: dict[str, list[str]] = {}
        core_count = 0
        for py in sorted((repo / "src").rglob("*.py")):
            if any(part in EXCLUDE_SET for part in py.parts):
                continue
            core_count += 1
            tp = classify_third_party(import_roots(py))
            if tp:
                core_third[str(py.relative_to(repo))] = sorted(tp)
        # 构建/宿主层：packaging/windows（若就位）
        layer_notes = []
        layer_undeclared: dict[str, list[str]] = {}
        layer_count = 0
        pkg_win = repo / "packaging" / "windows"
        if pkg_win.is_dir():
            local_roots = {p.stem for p in pkg_win.rglob("*.py")} | {
                d.name for d in pkg_win.iterdir() if d.is_dir() and (d / "__init__.py").is_file()}
            declared = set()
            req = pkg_win / "requirements-build.txt"
            if req.is_file():
                for line in req.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if line and not line.startswith("#"):
                        declared.add(line.split("==")[0].split(">=")[0].strip().lower())
            import_to_dist = {"pil": "pillow", "webview": "pywebview", "pyinstaller": "pyinstaller",
                              "tkinterdnd2": "tkinterdnd2", "clr_loader": "clr_loader",
                              "pythonnet": "pythonnet", "clr": "pythonnet"}
            for py in sorted(pkg_win.rglob("*.py")):
                if any(part in EXCLUDE_SET for part in py.parts):
                    continue
                layer_count += 1
                tp = classify_third_party(import_roots(py))
                for r in sorted(tp):
                    rl = r.lower()
                    if r in local_roots:
                        continue  # 本地模块（如 launcher）
                    if rl in declared or import_to_dist.get(rl) in declared:
                        layer_notes.append(f"{py.relative_to(repo)}: {r}（requirements-build.txt 已声明构建/宿主依赖）")
                    else:
                        layer_undeclared.setdefault(str(py.relative_to(repo)), []).append(r)
        ev("import-scan.json").write_text(json.dumps(
            {"core_scanned": core_count, "core_third_party": core_third,
             "layer_scanned": layer_count, "layer_declared_notes": layer_notes,
             "layer_undeclared": layer_undeclared}, ensure_ascii=False, indent=2), encoding="utf-8")
        problems = []
        if core_third:
            problems.append(f"核心 src 第三方 import: {core_third}")
        if layer_undeclared:
            problems.append(f"packaging/windows 未声明第三方: {layer_undeclared}")
        status = "FAIL" if problems else "PASS"
        return Check("B2", "核心零第三方运行时依赖（实际 import 扫描）", status,
                     "; ".join(problems) if problems else
                     f"核心 src {core_count} 个 .py 零第三方；packaging/windows {layer_count} 个 .py 的依赖均为本地模块或"
                     f"requirements-build.txt 声明的构建/宿主依赖（{len(layer_notes)} 处，PyInstaller 冻结打包，非核心运行时）",
                     [str(ev("import-scan.json"))])
    EXCLUDE_SET = {"__pycache__", ".venv", "venv", "build", "dist", "node_modules", ".git"}
    run_check(ctx, checks, "B2", "核心零第三方运行时依赖（实际 import 扫描）", b2)

    # ---- B3/B4 wheel + venv ----
    def b3():
        if ctx.wheel_path:
            return Check("B3", "wheel 实际构建（pip wheel --no-deps）", "PASS",
                         f"{ctx.wheel_path.name} sha256={ctx.facts.get('wheel_sha256')}",
                         [str(ev("wheel-build.json"))],
                         f"python -m pip wheel --no-deps -w {ctx.lab}\\wheelhouse {repo}")
        ok = ensure_wheel_venv(ctx, checks=None)
        if ok or ctx.wheel_path:
            return Check("B3", "wheel 实际构建（pip wheel --no-deps）", "PASS",
                         f"{ctx.wheel_path.name} sha256={ctx.facts.get('wheel_sha256')}",
                         [str(ev("wheel-build.json"))])
        return Check("B3", "wheel 实际构建（pip wheel --no-deps）", "FAIL",
                     f"构建失败：{ctx.wheel_error}", [str(ev("wheel-build.json"))])
    run_check(ctx, checks, "B3", "wheel 实际构建（pip wheel --no-deps）", b3)

    def b4():
        if not ctx.venv_python:
            if ctx.wheel_path:
                ensure_wheel_venv(ctx)
        if not ctx.venv_python:
            return Check("B4", "全新 venv 隔离安装（--no-index --no-deps）", "NOT_RUN",
                         f"前置 wheel/venv 未就绪：{ctx.wheel_error or 'wheel 构建失败'}")
        r = run_cmd([str(ctx.venv_python), "-m", "pip", "list", "--format", "json"],
                    timeout=120, evidence=ev("venv-pip-list.json"))
        pkgs = json.loads(r["stdout"]) if r["returncode"] == 0 else []
        names = {p["name"].lower() for p in pkgs}
        allowed = {"pip", "setuptools", "wheel", "eprj3-doctor"}
        extra = names - allowed
        ok = "eprj3-doctor" in names and not extra
        return Check("B4", "全新 venv 隔离安装（--no-index --no-deps）", "PASS" if ok else "FAIL",
                     f"venv={ctx.venv_dir}；已装包={sorted(names)}；额外运行时依赖={sorted(extra) if extra else '无'}",
                     [str(ev("venv-create.json")), str(ev("venv-install.json")), str(ev("venv-pip-list.json"))],
                     f"{ctx.venv_python} -m pip list")
    run_check(ctx, checks, "B4", "全新 venv 隔离安装（--no-index --no-deps）", b4)

    venv_ready = ctx.venv_python is not None

    def _not_run(cid, name, why="前置 wheel/venv 未就绪"):
        return Check(cid, name, "NOT_RUN", why)

    # ---- B5 仓库外 + 清空 PYTHONPATH 的 CLI ----
    def b5():
        if not venv_ready:
            return _not_run("B5", "仓库外工作目录 + 清空 PYTHONPATH 的 CLI 版本")
        r = _cli(ctx, ["--version"], evidence_name="cli-version.json")
        expect = f"eprj3-doctor {EXPECTED_VERSION}"
        ok = r["returncode"] == 0 and r["stdout"].strip() == expect
        # 系统 site-packages 存在全局 eprj3_doctor——必须断言 import 位置在全新 venv 内，
        # 否则"安装成功"可能是全局包冒充。
        r2 = run_cmd([str(ctx.venv_python), "-c",
                      "import eprj3_doctor,sys;print(eprj3_doctor.__version__);print(eprj3_doctor.__file__)"],
                     cwd=ctx.work("outside-cwd"), env=clean_env(), timeout=60,
                     evidence=ev("cli-import-location.json"))
        lines = (r2["stdout"] or "").strip().splitlines()
        import_path = lines[1] if len(lines) > 1 else ""
        loc_ok = (r2["returncode"] == 0 and import_path
                  and Path(import_path).resolve().is_relative_to(ctx.venv_dir.resolve()))
        ctx.facts["venv_import_path"] = import_path
        exe = ctx.venv_dir / "Scripts" / "eprj3-doctor.exe"
        r3 = run_cmd([str(exe), "--version"], cwd=ctx.work("outside-cwd"), env=clean_env(),
                     timeout=60, evidence=ev("cli-exe-version.json")) if exe.is_file() else None
        exe_ok = r3 is not None and r3["returncode"] == 0 and r3["stdout"].strip() == expect
        status = "PASS" if (ok and loc_ok and exe_ok) else "FAIL"
        return Check("B5", "仓库外工作目录 + 清空 PYTHONPATH 的 CLI 版本", status,
                     f"module 入口={r['stdout'].strip()!r}(期望 {expect!r})；"
                     f"import 位置={import_path!r} 位于全新 venv 内={loc_ok}（全局包冒充防护）；"
                     f"Scripts exe={'OK' if exe_ok else ('缺失' if r3 is None else 'FAIL')}",
                     [str(ev("cli-version.json")), str(ev("cli-import-location.json")), str(ev("cli-exe-version.json"))],
                     f"cd {ctx.work('outside-cwd')} && {ctx.venv_python} -m eprj3_doctor.cli --version")
    run_check(ctx, checks, "B5", "仓库外工作目录 + 清空 PYTHONPATH 的 CLI 版本", b5)

    # ---- B6 MCP stdio ----
    def b6():
        if not venv_ready:
            return _not_run("B6", "MCP stdio 启动与工具枚举（最小 JSON-RPC 客户端）")
        good = str(repo / "tests" / "fixtures" / "good-board" / "project")
        bad = str(repo / "tests" / "fixtures" / "sch-pcb-mismatch" / "project")
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                        "clientInfo": {"name": "competition-qa-gate", "version": "1.0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "check_project", "arguments": {"project_path": good}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
             "params": {"name": "check_project", "arguments": {"project_path": bad, "strict": True}}},
            {"jsonrpc": "2.0", "id": 5, "method": "ping"},
            {"jsonrpc": "2.0", "id": 6, "method": "no_such_method"},
        ]
        s = _mcp_session(ctx, reqs, "mcp-session.json")
        resp = s["responses"]
        problems = []
        init = resp.get(1, {}).get("result", {})
        if init.get("protocolVersion") != "2024-11-05":
            problems.append(f"initialize 协议协商异常: {init}")
        if init.get("serverInfo", {}).get("version") != EXPECTED_VERSION:
            problems.append(f"serverInfo.version != {EXPECTED_VERSION}")
        tools_list = resp.get(2, {}).get("result", {}).get("tools", [])
        tools = {t["name"] for t in tools_list}
        expect_tools = {"check_project", "parse_project", "validate_project", "list_rules"}
        if not expect_tools.issubset(tools):
            problems.append(f"tools/list 缺必需工具: 期望⊆{sorted(expect_tools)} 实际={sorted(tools)}")
        no_schema = [t["name"] for t in tools_list if not t.get("inputSchema")]
        if no_schema:
            problems.append(f"缺 inputSchema: {no_schema}")
        ctx.facts["mcp_tools"] = sorted(tools)
        good_text = resp.get(3, {}).get("result", {}).get("content", [{}])[0].get("text", "{}")
        good_rep = json.loads(good_text)
        if resp.get(3, {}).get("result", {}).get("isError") is not False or not good_rep.get("summary", {}).get("passed"):
            problems.append("good-board check_project 未 PASS")
        bad_res = resp.get(4, {}).get("result", {})
        bad_rep = json.loads(bad_res.get("content", [{}])[0].get("text", "{}"))
        if bad_res.get("isError") is not True or "E005" not in {f.get("rule_id") for f in bad_rep.get("findings", [])}:
            problems.append("sch-pcb-mismatch check_project 未正确 FAIL(E005)")
        if resp.get(5, {}).get("result") != {}:
            problems.append("ping 响应异常")
        if resp.get(6, {}).get("error", {}).get("code") != -32601:
            problems.append("未知 method 未返回 -32601")
        if s["returncode"] != 0:
            problems.append(f"stdin EOF 后退出码 {s['returncode']} != 0")
        if s["bad_lines"]:
            problems.append(f"stdout 出现非 JSON 行: {s['bad_lines'][:3]}")
        status = "FAIL" if problems else "PASS"
        mcp_doc = repo / "docs" / "MCP.md"
        doc_note = ""
        if mcp_doc.is_file():
            dt = mcp_doc.read_text(encoding="utf-8")
            if "4 个工具" in dt and "13 个工具" not in dt:
                doc_note = "；注意 docs/MCP.md 仍写 4 工具（文档漂移，需协调更新）"
        return Check("B6", "MCP stdio 启动与工具枚举（最小 JSON-RPC 客户端）", status,
                     "; ".join(problems) if problems else
                     f"initialize/tools/list({len(tools)}工具，必需4工具齐备，含设计测试扩展)/check_project 好坏板/"
                     "ping/-32601/EOF 退出0 全部符合协议" + doc_note,
                     [s["evidence"]],
                     f"{ctx.venv_python} -m eprj3_doctor.cli mcp  # 逐行 JSON-RPC，见证据转录")
    run_check(ctx, checks, "B6", "MCP stdio 启动与工具枚举（最小 JSON-RPC 客户端）", b6)

    # ---- B7 静态资源 ----
    def b7():
        if not venv_ready:
            return _not_run("B7", "Studio 静态资源完整（安装态）")
        r = run_cmd([str(ctx.venv_python), "-c",
                     "import eprj3_doctor,pathlib;print(pathlib.Path(eprj3_doctor.__file__).parent)"],
                    cwd=ctx.work("outside-cwd"), env=clean_env(), timeout=60)
        pkg_dir = Path(r["stdout"].strip())
        static = pkg_dir / "studio_static"
        problems = []
        hashes = {}
        for asset in ("index.html", "app.js", "canvas.js", "style.css"):
            inst, src = static / asset, repo / "src" / "eprj3_doctor" / "studio_static" / asset
            if not inst.is_file() or inst.stat().st_size == 0:
                problems.append(f"安装态缺 {asset}")
                continue
            hashes[asset] = sha256_file(inst)
            if src.is_file() and sha256_file(src) != hashes[asset]:
                problems.append(f"{asset} 安装态与源码不一致")
        ev("installed-static.json").write_text(json.dumps(hashes, ensure_ascii=False, indent=2), encoding="utf-8")
        return Check("B7", "Studio 静态资源完整（安装态）", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else f"4 项静态资源齐备且与源码哈希一致（{static}）",
                     [str(ev("installed-static.json"))])
    run_check(ctx, checks, "B7", "Studio 静态资源完整（安装态）", b7)

    # ---- B8 中文空格路径 ----
    def b8():
        if not venv_ready:
            return _not_run("B8", "中文及空格路径兼容")
        cn_dir = ctx.work("中文 空格工程")
        proj = cn_dir / "project"
        if proj.exists():
            shutil.rmtree(proj)
        shutil.copytree(repo / "tests" / "fixtures" / "good-board" / "project", proj)
        r = _cli(ctx, ["check", str(proj), "--format", "json"], evidence_name="cli-cn-path.json")
        ok = r["returncode"] == 0
        summary = {}
        if ok:
            try:
                summary = json.loads(r["stdout"])["summary"]
                ok = summary.get("error") == 0 and summary.get("warning") == 0 and summary.get("passed")
            except (json.JSONDecodeError, KeyError):
                ok = False
        reqs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize",
                 "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                            "clientInfo": {"name": "qa-cn", "version": "1.0"}}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                 "params": {"name": "check_project", "arguments": {"project_path": str(proj)}}}]
        s = _mcp_session(ctx, reqs, "mcp-cn-path.json")
        mcp_ok = s["responses"].get(2, {}).get("result", {}).get("isError") is False
        status = "PASS" if (ok and mcp_ok) else "FAIL"
        return Check("B8", "中文及空格路径兼容", status,
                     f"CLI({'OK' if ok else 'FAIL'}) MCP({'OK' if mcp_ok else 'FAIL'}) @ {proj}",
                     [str(ev("cli-cn-path.json")), str(ev("mcp-cn-path.json"))],
                     f"{ctx.venv_python} -m eprj3_doctor.cli check \"{proj}\" --format json")
    run_check(ctx, checks, "B8", "中文及空格路径兼容", b8)

    # ---- B9 MCP 真实 stdio 信任绑定（正常 PASS / 错误绑定 ERROR）----
    def b9():
        if not venv_ready:
            return _not_run("B9", "MCP 真实 stdio 信任绑定（正常 PASS/错误绑定 ERROR）")
        good = repo / "tests" / "fixtures" / "good-board" / "project"
        silk = repo / "tests" / "fixtures" / "silk-over-pad" / "project"
        gb_base, gb_spec, silk_base = ctx.work("gb.base.json"), ctx.work("gb.spec.json"), ctx.work("silk.base.json")
        outside = ctx.work("outside-cwd"); outside.mkdir(parents=True, exist_ok=True)
        env = clean_env()
        steps = [
            (["baseline", "create", str(good), "--out", str(gb_base)], "b9-base-good.json"),
            (["spec", "init", str(good), "-o", str(gb_spec), "--designator", "R1", "--lock", "position", "--baseline", str(gb_base)], "b9-spec.json"),
            (["baseline", "create", str(silk), "--out", str(silk_base)], "b9-base-silk.json"),
        ]
        for args, evname in steps:
            r = run_cmd([str(ctx.venv_python), "-m", "eprj3_doctor.cli", *args],
                        cwd=outside, env=env, timeout=180, evidence=ev(evname))
            if r["returncode"] != 0:
                return Check("B9", "", "FAIL", f"绑定资产准备失败 {args[0]}: {(r['stderr'] or '')[-200:]}")
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                        "clientInfo": {"name": "qa-binding", "version": "1.0"}}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "run_design_tests",
                        "arguments": {"project_path": str(good), "spec_path": str(gb_spec)}}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "run_design_tests",
                        "arguments": {"project_path": str(good), "spec_path": str(gb_spec),
                                      "baseline_path": str(silk_base)}}},
        ]
        s = _mcp_session(ctx, reqs, "mcp-binding.json")
        resp = s["responses"]
        problems = []
        r2 = resp.get(2, {}).get("result", {})
        t2 = json.loads(r2.get("content", [{}])[0].get("text", "{}"))
        if r2.get("isError") is not False or t2.get("overall_status") != "PASS":
            problems.append(f"正常绑定未 PASS: isError={r2.get('isError')} overall={t2.get('overall_status')}")
        r3 = resp.get(3, {}).get("result", {})
        t3 = json.loads(r3.get("content", [{}])[0].get("text", "{}"))
        if t3.get("overall_status") != "ERROR":
            problems.append(f"错误绑定未 ERROR: overall={t3.get('overall_status')} warnings={t3.get('baseline_warnings')}")
        return Check("B9", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"正常绑定 overall=PASS；错误绑定 overall=ERROR warnings={t3.get('baseline_warnings')}（真实 stdio，与独立复验 mcp 语义一致）",
                     [str(ev("mcp-binding.json"))])
    run_check(ctx, checks, "B9", "MCP 真实 stdio 信任绑定（正常 PASS/错误绑定 ERROR）", b9)

    # ---- C1 fixture 三案例（安装态 CLI）----
    def c1():
        if not venv_ready:
            return _not_run("C1", "三案例预期结果（安装态 CLI + expected.json）")
        problems = []
        details = []
        for name in FIXTURES:
            fx = repo / "tests" / "fixtures" / name
            expected = read_json(fx / "expected.json")
            args = ["check", str(fx / "project"), "--format", "json"]
            if expected.get("strict"):
                args.append("--strict")
            r = _cli(ctx, args, evidence_name=f"fixture-{name}.json")
            if r["returncode"] != expected["expected_exit_code"]:
                problems.append(f"{name}: exit {r['returncode']} != {expected['expected_exit_code']}")
                continue
            try:
                rep = json.loads(r["stdout"])
                s = rep["summary"]
                rules = sorted({f["rule_id"] for f in rep["findings"]})
                if s["error"] != expected["expected_error"] or s["warning"] != expected["expected_warning"]:
                    problems.append(f"{name}: summary {s} != 期望")
                if rules != sorted(expected["expected_rule_ids"]):
                    problems.append(f"{name}: rules {rules} != {expected['expected_rule_ids']}")
                details.append(f"{name}: exit={r['returncode']} err={s['error']} warn={s['warning']} rules={rules}")
            except (json.JSONDecodeError, KeyError) as exc:
                problems.append(f"{name}: 报告解析失败 {exc}")
        return Check("C1", "三案例预期结果（安装态 CLI + expected.json）", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else "；".join(details),
                     [str(ev(f"fixture-{n}.json")) for n in FIXTURES])
    run_check(ctx, checks, "C1", "三案例预期结果（安装态 CLI + expected.json）", c1)

    # ---- C2 错误输入安全（不得假 PASS）----
    def c2():
        if not venv_ready:
            return _not_run("C2", "错误目录/空工程/损坏工程不得假 PASS")
        missing = ctx.work("does-not-exist")
        empty = ctx.work("empty-project"); empty.mkdir(parents=True, exist_ok=True)
        corrupt = ctx.work("corrupt-project"); corrupt.mkdir(parents=True, exist_ok=True)
        (corrupt / "broken.eprj3").write_text('{"broken": ', encoding="utf-8")  # 无 BOM 的真实损坏 JSON
        problems = []
        tails = []
        for label, target in (("missing", missing), ("empty", empty), ("corrupt", corrupt)):
            r = _cli(ctx, ["check", str(target), "--format", "json"], evidence_name=f"err-{label}.json")
            if r["returncode"] == 0:
                problems.append(f"{label}: 退出码 0（假 PASS）")
            if r["stdout"].strip():
                try:
                    rep = json.loads(r["stdout"])
                    if rep.get("summary", {}).get("passed"):
                        problems.append(f"{label}: 输出了 passed 报告")
                except json.JSONDecodeError:
                    pass
            tail = (r["stderr"] or "").strip().splitlines()
            tails.append(f"{label}: exit={r['returncode']} tail={tail[-1][:120] if tail else ''}")
        return Check("C2", "错误目录/空工程/损坏工程不得假 PASS", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else "；".join(tails),
                     [str(ev(f"err-{l}.json")) for l in ("missing", "empty", "corrupt")])
    run_check(ctx, checks, "C2", "错误目录/空工程/损坏工程不得假 PASS", c2)

    # ---- C3 错误输入 UX（未处理 traceback = 体验缺陷，如实 FAIL）----
    def c3():
        if not venv_ready:
            return _not_run("C3", "错误输入优雅报错（无未处理 traceback）")
        problems = []
        for label in ("missing", "empty", "corrupt"):
            p = ev(f"err-{label}.json")
            if not p.is_file():
                return _not_run("C3", "错误输入优雅报错（无未处理 traceback）", "依赖 C2 先执行")
            r = json.loads(p.read_text(encoding="utf-8"))
            if "Traceback (most recent call last)" in (r["stderr"] or ""):
                tail = (r["stderr"] or "").strip().splitlines()[-1][:160]
                problems.append(f"{label}: 未处理 traceback（{tail}）")
        return Check("C3", "错误输入优雅报错（无未处理 traceback）", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     "三类错误输入均输出可识别错误信息，无未处理 traceback",
                     [str(ev(f"err-{l}.json")) for l in ("missing", "empty", "corrupt")])
    run_check(ctx, checks, "C3", "错误输入优雅报错（无未处理 traceback）", c3)

    # ---- C4 原工程哈希不变（CLI/MCP 全程）----
    def c4():
        before = ctx.facts["fixture_hashes_before"]
        after = {n: hash_tree(repo / "tests" / "fixtures" / n / "project") for n in FIXTURES}
        ev("fixture-hashes-after-cli.json").write_text(json.dumps(after, ensure_ascii=False, indent=2), encoding="utf-8")
        changed = [n for n in FIXTURES if before[n] != after[n]]
        return Check("C4", "原工程文件哈希不变（CLI/MCP 只读）", "FAIL" if changed else "PASS",
                     f"变化工程: {changed}" if changed else f"{len(FIXTURES)} 个 fixture 工程树 SHA256 全部不变",
                     [str(ev("fixture-hashes-before.json")), str(ev("fixture-hashes-after-cli.json"))])
    run_check(ctx, checks, "C4", "原工程文件哈希不变（CLI/MCP 只读）", c4)

    return checks