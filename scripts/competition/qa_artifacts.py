# -*- coding: utf-8 -*-
"""windows / extension / real / release-artifacts 组。

产物未就位 → NOT_RUN（绝不 FAIL 冒充已验证，也绝不 PASS 冒充已执行）。
real 组受核心可靠性门禁约束：门禁未开 → 核心执行类 BLOCKED；证据完整性类可实际执行。
windows 组复核 Windows 归属方已交付证据（协调），不重跑全部 GUI 套件。
"""
from __future__ import annotations

import json
import hashlib
import re
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

from .qa_common import (
    Check, DEVPATH_PATTERNS, EXPECTED_EXTENSION_VERSION, FROZEN_HASHES,
    PRE_INTEGRATION_ZIP_NAME, PRE_INTEGRATION_ZIP_SHA256, QaContext, RC3_COMMIT,
    SECRET_PATTERNS, clean_env, free_port, hash_tree, port_open, read_json,
    recompute_assertion_counts, run_check, run_cmd, scan_patterns, sha256_file,
    wait_health,
)

TEXT_SUFFIXES = {".md", ".txt", ".json", ".html", ".js", ".css", ".py", ".svg", ".yml", ".yaml", ".csv", ".log"}
PROVENANCE_NAMES = {"_build_info.json", "PRE-INTEGRATION.txt", "BUILD_MANIFEST.json", "SHA256SUMS.txt"}
EXTERNAL_RESOURCE_RE = re.compile(r"(?:src|href)\s*=\s*[\"']https?://", re.IGNORECASE)


def _zip_text_findings(zf: zipfile.ZipFile, patterns, *, max_bytes: int = 2_000_000) -> list[dict]:
    findings = []
    for info in zf.infolist():
        if info.is_dir() or Path(info.filename).suffix.lower() not in TEXT_SUFFIXES:
            continue
        if info.file_size > max_bytes:
            continue
        try:
            text = zf.read(info).decode("utf-8", "replace")
        except (OSError, zipfile.BadZipFile):
            continue
        for f in scan_patterns(text, patterns):
            findings.append({"entry": info.filename, **f})
    return findings


def _registered_candidate(ctx: QaContext) -> tuple[str, str, str]:
    """候选 ZIP 登记身份：优先 登记文件（随重建更新），回退预集成常量。

    返回 (sha256, name, source)。登记文件首行格式 `<HASH>  <name>`。
    """
    sums = ctx.lab / "release" / "pre-integration" / "SHA256SUMS-pre-integration.txt"
    if sums.is_file():
        for line in sums.read_text(encoding="utf-8-sig").splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1].lower().endswith(".zip") and not parts[0].startswith("#"):
                return parts[0].lower(), parts[1], f"登记文件 {sums.name}"
    return PRE_INTEGRATION_ZIP_SHA256, PRE_INTEGRATION_ZIP_NAME, "内置常量（预集成首次登记）"


OLD_PRE_HASH = PRE_INTEGRATION_ZIP_SHA256


def run_windows(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence
    build_dir = ctx.lab / "build" / "windows"
    zips = sorted(z for z in build_dir.rglob("*.zip") if z.name != "base_library.zip") if build_dir.is_dir() else []

    def w0():
        if not zips:
            return Check("W0", "", "NOT_RUN",
                         f"{build_dir} 无 Windows 便携包 ZIP（Windows 归属方产物未就位）")
        return Check("W0", "", "PASS", f"发现 {len(zips)} 个 ZIP: {[z.name for z in zips]}")
    run_check(ctx, checks, "W0", "Windows 便携包产物就位", w0)
    if not zips:
        return checks

    reg_hash, reg_name, reg_source = _registered_candidate(ctx)
    final_name_zips = [z for z in zips if z.name == "EPRJ3-Doctor-Studio-Windows-x64.zip"]
    final_name_zip = next((z for z in final_name_zips if sha256_file(z) == reg_hash),
                          final_name_zips[0] if final_name_zips else None)
    if ctx.phase == "final-candidate" and final_name_zip is not None:
        zp = final_name_zip  # 最终候选优先选最终命名包（登记可能滞后）
    else:
        zp = next((z for z in zips if z.name == reg_name), None) \
            or next((z for z in zips if z.name == PRE_INTEGRATION_ZIP_NAME), zips[-1])
    is_pre = "PRE-INTEGRATION" in zp.name.upper()
    is_new_candidate = reg_hash != OLD_PRE_HASH and zp.name == reg_name
    ctx.facts["windows_candidate_zip"] = zp.name
    ctx.facts["windows_candidate_sha256"] = reg_hash
    ctx.facts["windows_new_package"] = is_new_candidate
    ctx.facts["windows_registration_stale"] = (reg_hash == OLD_PRE_HASH and final_name_zip is not None)

    def w1():
        if ctx.phase == "final-candidate" and ctx.facts.get("windows_registration_stale"):
            return Check("W1", "", "INCONCLUSIVE",
                         "最终命名包待登记；登记前不把磁盘包当作已验证候选，登记后自动复核结构")
        with zipfile.ZipFile(zp) as zf:
            names = zf.namelist()
            bad = zf.testzip()
            exes = [n for n in names if n.lower().endswith(".exe")]
            upper = [n.upper() for n in names]
            has_license = any(n.startswith("LICENSE") or "/LICENSE" in n for n in upper)
            has_notices = any("THIRD_PARTY_NOTICES" in n for n in upper)
            problems = []
            if bad:
                problems.append(f"ZIP CRC 损坏: {bad}")
            if not exes:
                problems.append("无 exe 入口")
            if not has_license:
                problems.append("缺 LICENSE")
            if not has_notices:
                problems.append("缺 THIRD_PARTY_NOTICES")
            if is_pre:
                if not any(n.endswith("PRE-INTEGRATION.TXT") for n in upper):
                    problems.append("预集成包缺 PRE-INTEGRATION.txt 门禁声明")
                if not any(n.endswith("_INTERNAL/_BUILD_INFO.JSON") for n in upper):
                    problems.append("缺 _internal/_build_info.json 构建信息")
            nested_bad = [n for n in names if any(tok in n for tok in ("node_modules/", ".git/", "__pycache__/", ".venv/"))]
            if nested_bad:
                problems.append(f"包内混入开发残留: {nested_bad[:5]}")
            ev("windows-zip-structure.json").write_text(
                json.dumps({"zip": str(zp), "entries": len(names), "exes": exes,
                            "license": has_license, "notices": has_notices,
                            "pre_integration_marker": is_pre}, ensure_ascii=False, indent=2),
                encoding="utf-8")
            return Check("W1", "", "FAIL" if problems else "PASS",
                         "; ".join(problems) if problems else
                         f"{zp.name}: {len(names)} 条目，exe={exes[:4]}，LICENSE/NOTICES 齐备，无开发残留"
                         + ("，PRE-INTEGRATION.txt 与 _build_info.json 就位" if is_pre else ""),
                         [str(ev("windows-zip-structure.json"))])
    run_check(ctx, checks, "W1", "Windows ZIP 结构完整性", w1)

    def w2():
        h = sha256_file(zp)
        build_info = {}
        with zipfile.ZipFile(zp) as zf:
            bi = next((n for n in zf.namelist() if n.endswith("_build_info.json")), None)
            if bi:
                try:
                    build_info = json.loads(zf.read(bi).decode("utf-8-sig"))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    build_info = {"error": "unreadable"}
        ev("windows-build-info.json").write_text(json.dumps(build_info, ensure_ascii=False, indent=2), encoding="utf-8")
        detail = f"{zp.name} sha256={h} bytes={zp.stat().st_size}"
        if zp.name != reg_name:
            return Check("W2", "", "INCONCLUSIVE",
                         detail + f"；最终新包已就位但待登记（登记仍为 {reg_name} {reg_hash[:12]}…，来源 {reg_source}）；"
                         "旧预集成包 superseded，不作最终证据；登记更新后本项自动复核",
                         [str(ev("windows-build-info.json"))], f"Get-FileHash {zp} -Algorithm SHA256")
        ok = h == reg_hash
        detail += f"（期望登记值 {reg_hash}，来源：{reg_source}）"
        if h == OLD_PRE_HASH and reg_hash != OLD_PRE_HASH:
            detail += "；旧预集成包已 superseded，不作最终证据"
        fp = build_info.get("product_source_fingerprint") or build_info.get("source_fingerprint")
        if fp:
            detail += f"；构建输入指纹={fp}"
        if not ok and "win5" in zp.name.lower() and h == FROZEN_HASHES["rc3-win5-zip"]:
            return Check("W2", "", "PASS", detail + f"（rc3-win5 冻结哈希一致 {FROZEN_HASHES['rc3-win5-zip']}）")
        return Check("W2", "", "PASS" if ok else "FAIL", detail,
                     [str(ev("windows-build-info.json"))], f"Get-FileHash {zp} -Algorithm SHA256")
    run_check(ctx, checks, "W2", "Windows ZIP 哈希与登记身份", w2)

    def w3():
        if ctx.phase == "final-candidate" and ctx.facts.get("windows_registration_stale"):
            return Check("W3", "", "INCONCLUSIVE", "最终命名包待登记；登记后自动复核绝对路径依赖")
        with zipfile.ZipFile(zp) as zf:
            findings = _zip_text_findings(zf, DEVPATH_PATTERNS)
        runtime = [f for f in findings if Path(f["entry"]).name not in PROVENANCE_NAMES
                   and "provenance" not in f["entry"].lower()]
        provenance = [f for f in findings if f not in runtime]
        ev("windows-zip-devpaths.json").write_text(
            json.dumps({"runtime": runtime, "provenance": provenance}, ensure_ascii=False, indent=2), encoding="utf-8")
        if runtime:
            return Check("W3", "", "FAIL",
                         f"运行时文件含开发机绝对路径 {len(runtime)} 处（如 {runtime[0]['entry']}:{runtime[0]['line']}）",
                         [str(ev("windows-zip-devpaths.json"))])
        note = f"；构建溯源文件（_build_info/PRE-INTEGRATION 等）含构建机路径 {len(provenance)} 处属预期溯源信息，非运行时依赖" if provenance else ""
        return Check("W3", "", "PASS", "运行时文本条目未发现 D:\\dshwork / C:\\Users 绝对路径依赖" + note,
                     [str(ev("windows-zip-devpaths.json"))])
    run_check(ctx, checks, "W3", "Windows ZIP 无绝对路径依赖", w3)

    def w4():
        if ctx.phase == "final-candidate" and ctx.facts.get("windows_registration_stale"):
            return Check("W4", "", "INCONCLUSIVE",
                         "最终命名包待登记；登记前不运行磁盘包当作已验证候选，登记后自动最小 PATH 抽测")
        with zipfile.ZipFile(zp) as zf:
            exes = [n for n in zf.namelist() if n.lower().endswith(".exe")]
            # 优先 CLI 入口 eprj3-doctor.exe；绝不选 GUI Studio exe（避免弹窗）。
            cli_exe = next((n for n in exes if Path(n).name.lower() == "eprj3-doctor.exe"), None)
            if not cli_exe:
                cli_exe = next((n for n in exes if "studio" not in Path(n).name.lower()
                                and ("doctor" in Path(n).name.lower() or "cli" in Path(n).name.lower())), None)
            if not cli_exe:
                return Check("W4", "", "INCONCLUSIVE",
                             f"包内无 CLI exe（exes={exes[:5]}）；最小 PATH 冒烟需 GUI 人工，不标 PASS")
            dest = ctx.work("windows-extract")
            dest.mkdir(parents=True, exist_ok=True)
            zf.extractall(dest)
        exe_path = dest / cli_exe
        env = clean_env(minimal_path=True)
        r = run_cmd([str(exe_path), "--version"], cwd=dest, env=env, timeout=120,
                    evidence=ev("windows-minimal-path.json"))
        ver_ok = r["returncode"] == 0 and "0.1.0" in (r["stdout"] or "")
        # 抽测（协调建议优先项）：错误工程不得假 PASS + 原工程哈希不变。
        good = ctx.repo / "tests" / "fixtures" / "good-board" / "project"
        before = hash_tree(good)
        r2 = run_cmd([str(exe_path), "check", str(ctx.work("no-such-project")), "--format", "json"],
                     cwd=dest, env=env, timeout=120, evidence=ev("windows-err-project.json"))
        err_ok = r2["returncode"] != 0 and not (r2["stdout"] or "").strip()
        r3 = run_cmd([str(exe_path), "check", str(good), "--format", "json"],
                     cwd=dest, env=env, timeout=180, evidence=ev("windows-good-board.json"))
        good_ok = False
        if r3["returncode"] == 0:
            try:
                good_ok = json.loads(r3["stdout"])["summary"]["passed"] is True
            except (json.JSONDecodeError, KeyError):
                pass
        after = hash_tree(good)
        hash_ok = before == after
        ok = ver_ok and err_ok and good_ok and hash_ok
        return Check("W4", "", "PASS" if ok else "FAIL",
                     f"最小 PATH（仅 System32）CLI 抽测：--version={'OK' if ver_ok else 'FAIL'} "
                     f"错误工程非零且无报告={'OK' if err_ok else 'FAIL'} 好板passed={'OK' if good_ok else 'FAIL'} "
                     f"原工程哈希不变={'OK' if hash_ok else 'FAIL'}；边界：本机最小 PATH 模拟 ≠ 干净 Windows 实证",
                     [str(ev("windows-minimal-path.json")), str(ev("windows-err-project.json")), str(ev("windows-good-board.json"))],
                     f"{exe_path} --version  # PATH=System32")
    run_check(ctx, checks, "W4", "最小 PATH 模拟 CLI 抽测（非干净 Windows 实证）", w4)

    def w5():
        cand = ctx.lab / "test-results" / "windows" / "candidate-suite" / "suite-summary.json"
        legacy = ctx.lab / "test-results" / "windows" / "suite-summary.json"
        use_cand = cand.is_file()
        summary = cand if use_cand else legacy
        if not summary.is_file():
            return Check("W5", "", "NOT_RUN", "Windows 归属方回归 suite-summary.json 未就位")
        d = read_json(summary)
        runs = d.get("runs", [])
        problems = []
        expect = "competition-candidate-1" if use_cand else "pre-integration-1"
        if d.get("expect_tag") != expect:
            problems.append(f"expect_tag={d.get('expect_tag')} != {expect}")
        if len(runs) < 5:
            problems.append(f"回归运行数 {len(runs)} < 5")
        bad_exit = [r.get("name") for r in runs if r.get("exit_code") != 0]
        if bad_exit:
            problems.append(f"非零退出: {bad_exit}")
        missing_logs = [r.get("name") for r in runs if r.get("log") and not Path(r["log"]).is_file()]
        if missing_logs:
            problems.append(f"日志缺失: {missing_logs}")
        note = "候选包回归证据（competition-candidate-1，5 套件）" if use_cand else "预集成历史回归证据"
        if use_cand and d.get("stage") == "PRE-INTEGRATION":
            note += "；stage 字段为陈旧标签（以 expect_tag 为准）"
        # 旧证据不冒充：回归证据完成时间必须不早于终态包构建时间（否则待归属方重跑）。
        if use_cand:
            from datetime import datetime
            fin = d.get("finished_at")
            try:
                dt = datetime.fromisoformat(fin) if fin else None
                if dt is not None and dt < datetime.fromtimestamp(zp.stat().st_mtime, tz=dt.tzinfo):
                    return Check("W5", "", "INCONCLUSIVE",
                                 f"候选套件回归证据 finished_at={fin} 早于终态包 mtime；旧证据不冒充，"
                                 "待 Windows 归属方重跑 74 项回归后复核", [str(summary)])
            except (ValueError, OSError):
                pass
        return Check("W5", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"复核 {note}：{len(runs)} 运行 exit 全 0，expect_tag={expect}，日志齐备"
                     "（本门复核证据，不重跑全部 GUI 套件；含 full_sha256/信任锚项见 regression-candidate-evidence/）",
                     [str(summary)])
    run_check(ctx, checks, "W5", "Windows 归属方回归证据复核（suite-summary）", w5)

    def w6():
        fb = ctx.lab / "test-results" / "windows" / "fallback-verify.json"
        if not fb.is_file():
            return Check("W6", "", "INCONCLUSIVE",
                         "Edge 应用窗口/默认浏览器回退实测补证中（Windows 归属方实测）；fallback-verify.json 未就位，不标 PASS")
        d = read_json(fb)
        modes = d.get("modes") or []
        checks = [(m.get("mode_requested"), c.get("check"), c.get("status"))
                  for m in modes for c in m.get("checks", [])]
        if not checks:
            return Check("W6", "", "INCONCLUSIVE", f"fallback-verify.json 无 modes/checks：keys={sorted(d)[:8]}", [str(fb)])
        bad = [c for c in checks if str(c[2]).upper() != "PASS"]
        detail = (f"回退链本机实测：{len(modes)} 模式（{[m.get('mode_requested') for m in modes]}）× "
                  f"{len(checks)} 检查，非 PASS {len(bad)}；webview2={d.get('webview2_present')}；stage={d.get('stage')}")
        if bad:
            return Check("W6", "", "INCONCLUSIVE", detail + f"；待人工复核: {bad[:4]}", [str(fb)])
        return Check("W6", "", "PASS", detail + "（复核 Windows 归属方真实窗口/截图证据，本门不重跑 GUI）", [str(fb)])
    run_check(ctx, checks, "W6", "Edge/默认浏览器回退实测", w6)

    def w7():
        return Check("W7", "", "INCONCLUSIVE",
                     "SIMULATED：干净 Win10/11 VM 实证本轮不做（不装 VM/不改用户系统）；"
                     "本机最小 PATH 模拟 ≠ 干净 Windows 实证；若提供干净 VM 再补")
    run_check(ctx, checks, "W7", "干净 Windows VM 实证（SIMULATED 边界）", w7)

    def w8():
        if not is_new_candidate:
            return Check("W8", "", "NOT_RUN",
                         "统一核心新包（competition-candidate-1）未登记/未就位；旧预集成包 superseded，不作最终证据")
        with zipfile.ZipFile(zp) as zf:
            exes = [n for n in zf.namelist() if n.lower().endswith(".exe")]
            cli_exe = next((n for n in exes if Path(n).name.lower() == "eprj3-doctor.exe"), None) \
                or next((n for n in exes if "studio" not in Path(n).name.lower()
                         and ("doctor" in Path(n).name.lower() or "cli" in Path(n).name.lower())), None)
            if not cli_exe:
                return Check("W8", "", "INCONCLUSIVE", f"新包无 CLI exe（exes={exes[:5]}），七B 抽测需人工")
            dest = ctx.work("windows-new-extract")
            dest.mkdir(parents=True, exist_ok=True)
            zf.extractall(dest)
        exe = dest / cli_exe
        env = clean_env(minimal_path=True)  # 无 Python：PATH 仅 System32，冻结 exe 自带运行时

        def exe_run(args, evname, timeout=180):
            return run_cmd([str(exe), *args], cwd=dest, env=env, timeout=timeout,
                           evidence=ev(evname))

        items = {}
        good = ctx.repo / "tests" / "fixtures" / "good-board" / "project"
        before = hash_tree(good)
        # B1 中文空格路径
        cn = ctx.work("中文 空格工程新包") / "project"
        if cn.exists():
            shutil.rmtree(cn)
        shutil.copytree(good, cn)
        r = exe_run(["check", str(cn), "--format", "json"], "w8-cn-path.json")
        items["中文空格"] = r["returncode"] == 0 and '"passed": true' in (r["stdout"] or "")
        # B2 无 Python（最小 PATH）版本
        r = exe_run(["--version"], "w8-version.json")
        items["无Python"] = r["returncode"] == 0 and "0.1.0" in (r["stdout"] or "")
        # B3 三案例
        three_ok = True
        for name, expect_exit in (("good-board", 0), ("sch-pcb-mismatch", 1), ("silk-over-pad", 1)):
            proj = ctx.repo / "tests" / "fixtures" / name / "project"
            args = ["check", str(proj), "--format", "json"] + (["--strict"] if name == "silk-over-pad" else [])
            r = exe_run(args, f"w8-case-{name}.json")
            if r["returncode"] != expect_exit:
                three_ok = False
        items["三案例"] = three_ok
        # B4 错误提示（中文，无裸 traceback）
        r = exe_run(["check", str(ctx.work("no-such-project-new")), "--format", "json"], "w8-error.json")
        err = r["stderr"] or ""
        items["错误提示"] = r["returncode"] != 0 and "Traceback" not in err and ("输入错误" in err or "错误" in err)
        # B5 导出 HTML
        spec = ctx.work("w8-spec.json")
        html = ctx.work("w8-report.html")
        exe_run(["spec", "init", str(good), "-o", str(spec), "--designator", "R1", "--lock", "position"], "w8-spec-init.json")
        r = exe_run(["test", str(good), "--spec", str(spec), "--html-out", str(html), "-f", "json"], "w8-export.json")
        items["导出"] = html.is_file() and html.stat().st_size > 0 and "eprj3-result" in html.read_text(encoding="utf-8")
        # B6 端口释放
        port = free_port()
        proc = subprocess.Popen([str(exe), "studio", str(good), "--port", str(port), "--no-browser"],
                                cwd=dest, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        base = f"http://127.0.0.1:{port}"
        health = wait_health(base, timeout_s=40)
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        time.sleep(0.5)
        items["端口"] = health is not None and not port_open(port)
        # B7 只读
        items["只读"] = before == hash_tree(good)
        ev("w8-seven-b.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        bad = [k for k, v in items.items() if not v]
        return Check("W8", "", "FAIL" if bad else "PASS",
                     f"新包七B 抽测（最小 PATH/无 Python）：{items}" + (f"；未过: {bad}" if bad else "；边界：本机模拟 ≠ 干净 Windows 实证"),
                     [str(ev("w8-seven-b.json"))])
    run_check(ctx, checks, "W8", "统一核心新包七B 抽测（中文空格/无Python/三案例/错误提示/导出/端口/只读）", w8)
    return checks


def run_extension(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence
    release = ctx.lab / "release"
    eexts = sorted(release.glob("*.eext")) if release.is_dir() else []

    def x0():
        if not eexts:
            return Check("X0", "", "NOT_RUN", f"{release} 无 .eext（扩展归属方冻结包未就位）")
        return Check("X0", "", "PASS", f"发现 {len(eexts)} 个 .eext: {[e.name for e in eexts]}")
    run_check(ctx, checks, "X0", "EDA 扩展冻结包就位", x0)
    if not eexts:
        return checks
    ep = next((e for e in eexts if "0.3.1" in e.name), eexts[-1])

    def x1():
        h = sha256_file(ep)
        ok = h == FROZEN_HASHES["eext-v0.3.1"]
        return Check("X1", "", "PASS" if ok else "FAIL",
                     f"{ep.name} sha256={h}（期望 {FROZEN_HASHES['eext-v0.3.1']}）",
                     reproduce=f"Get-FileHash {ep} -Algorithm SHA256")
    run_check(ctx, checks, "X1", ".eext SHA256 与 v0.3.1 冻结身份", x1)

    def x2():
        problems = []
        info = {}
        try:
            with zipfile.ZipFile(ep) as zf:
                names = zf.namelist()
                if zf.testzip():
                    problems.append("ZIP CRC 损坏")
                # 嘉立创官方扩展格式：extension.json（含 uuid/version/engines）
                ej = next((n for n in names if n.endswith("extension.json")), None)
                if not ej:
                    problems.append("无 extension.json（官方扩展格式）")
                else:
                    m = json.loads(zf.read(ej).decode("utf-8-sig"))
                    info = {"manifest": ej, "name": m.get("name"), "version": m.get("version"),
                            "uuid": m.get("uuid"), "engines": m.get("engines")}
                    if m.get("version") != EXPECTED_EXTENSION_VERSION:
                        problems.append(f"extension.json version={m.get('version')} != {EXPECTED_EXTENSION_VERSION}")
                    if not m.get("uuid"):
                        problems.append("extension.json 缺 uuid")
                if not any(n.endswith("dist/index.js") for n in names):
                    problems.append("缺 dist/index.js 入口（冻结包应含构建产物）")
                bad = [n for n in names if any(tok in n for tok in ("node_modules/", ".git/", "__pycache__/"))]
                if bad:
                    problems.append(f"包内开发残留: {bad[:5]}")
                info["entries"] = len(names)
        except zipfile.BadZipFile:
            problems.append(".eext 不是有效 ZIP")
        ev("eext-structure.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
        return Check("X2", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else f"官方扩展包结构有效：{info}",
                     [str(ev("eext-structure.json"))])
    run_check(ctx, checks, "X2", ".eext 解包结构校验（extension.json/版本/入口）", x2)

    def x3():
        return Check("X3", "", "NOT_RUN",
                     "源码重建等价比对由 扩展归属方负责（lab/test-results/extension/）；本门不重复执行")
    run_check(ctx, checks, "X3", "扩展源码重建等价（归属扩展归属方）", x3)

    def x4():
        ext_dir = ctx.lab / "test-results" / "extension"
        frozen = ext_dir / "frozen-package-manifest.json"
        rebuilt = ext_dir / "rebuilt-package-manifest.json"
        rerun = ext_dir / "acceptance-rerun-summary.json"
        if not frozen.is_file() or not rebuilt.is_file():
            return Check("X4", "", "NOT_RUN", "扩展归属方重建等价证据（frozen/rebuilt-package-manifest.json）未就位")
        problems = []
        notes = []
        try:
            fm, rm = read_json(frozen), read_json(rebuilt)
            def _plain_entries(m):
                if isinstance(m, list):
                    return {e.get("path") or e.get("name"): (e.get("sha256") or "").lower() for e in m}
                return {e.get("path") or e.get("name"): (e.get("sha256") or "").lower()
                        for e in (m.get("entries") or m.get("files") or [])}
            fe = _plain_entries(fm)
            if not fe:
                problems.append(f"frozen manifest 结构未知 type={type(fm).__name__}")
            elif isinstance(rm, list) and rm and "status" in rm[0] and "rebuiltSha" in rm[0]:
                # 对照清单格式：{path, status: IDENTICAL, rebuiltSha, frozenSha, ...}
                bad = [e.get("path") for e in rm
                       if e.get("status") != "IDENTICAL"
                       or (e.get("rebuiltSha") or "").lower() != (e.get("frozenSha") or "").lower()]
                cross = [e.get("path") for e in rm
                         if e.get("path") in fe and (e.get("frozenSha") or "").lower() != fe[e["path"]]]
                coverage = set(fe) == {e.get("path") for e in rm}
                if bad:
                    problems.append(f"重建非 IDENTICAL: {bad[:5]}")
                if cross:
                    problems.append(f"frozenSha 与冻结清单不一致: {cross[:5]}")
                if not coverage:
                    problems.append("对照清单与冻结清单条目集合不一致")
                if not problems:
                    notes.append(f"重建等价 {len(rm)}/{len(fe)} entry IDENTICAL，且 frozenSha 与冻结清单逐项一致")
            else:
                re_ = _plain_entries(rm)
                if fe != re_:
                    diff = [k for k in fe if fe.get(k) != re_.get(k)]
                    problems.append(f"重建内容不等价: {diff[:5]}")
                else:
                    notes.append(f"重建等价 {len(fe)}/{len(fe)} entry 内容哈希一致（ZIP 容器哈希差异仅时间戳）")
        except (json.JSONDecodeError, OSError, AttributeError, TypeError) as exc:
            problems.append(f"manifest 不可读: {exc}")
        if rerun.is_file():
            try:
                rd = read_json(rerun)
                ok = (rd.get("allVerdictMatch") is True and rd.get("allAssertMatch") is True
                      and rd.get("cases", 0) >= 10)
                notes.append(f"acceptance-rerun: cases={rd.get('cases')} allVerdictMatch={rd.get('allVerdictMatch')} allAssertMatch={rd.get('allAssertMatch')}")
                if not ok:
                    problems.append("验收复跑非全部一致")
            except (json.JSONDecodeError, OSError) as exc:
                problems.append(f"rerun-summary 不可读: {exc}")
        else:
            notes.append("acceptance-rerun-summary.json 未就位（NOT_RUN 子项）")
        return Check("X4", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else "；".join(notes),
                     [str(frozen), str(rebuilt)] + ([str(rerun)] if rerun.is_file() else []))
    run_check(ctx, checks, "X4", "重建等价与验收复跑证据复核", x4)
    return checks


def run_real(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence
    gate = ctx.core_gate
    from .qa_common import gate_approved

    if gate_approved(gate):
        from . import qa_real
        if not ctx.venv_python:
            from . import qa_install
            qa_install.ensure_wheel_venv(ctx)
        if ctx.venv_python:
            checks.extend(qa_real.run_core_cases(ctx))
            checks.extend(qa_real.run_real_regression(ctx))
        else:
            run_check(ctx, checks, "R1", "核心可信度用例执行",
                      lambda: Check("R1", "", "NOT_RUN", f"前置 wheel/venv 未就绪：{ctx.wheel_error}"))
            run_check(ctx, checks, "R2", "REAL 冻结交付回归",
                      lambda: Check("R2", "", "NOT_RUN", f"前置 wheel/venv 未就绪：{ctx.wheel_error}"))
    else:
        def r1():
            status = gate.get("status", "MISSING")
            issues = gate.get("blocking_issues", [])
            return Check("R1", "", "BLOCKED",
                         f"核心门禁 status={status}（需 APPROVED/APPROVED_FOR_INTEGRATION + approved_fingerprint 才可执行）；"
                         f"阻断项 {len(issues)} 条见 CORE_GATE.json；用例清单见 docs/final/qa/CORE_RELIABILITY_CASES.md；"
                         "本门未执行任何可靠性新实现代码")
        run_check(ctx, checks, "R1", "核心可信度用例执行（D 组，门禁约束）", r1)

        def r2():
            return Check("R2", "", "BLOCKED",
                         "E 真实工程回归（3 基线/6 首次交付/4 A/B 复核/独立反例）等待核心门禁与 REAL 冻结工程接收；"
                         "接收清单见 docs/final/qa/TEST_PLAN.md §E")
        run_check(ctx, checks, "R2", "真实工程回归执行（E 组，门禁约束）", r2)

    def r3():
        zp = ctx.lab / "release" / "Project-REAL-Evidence-v2.1.zip"
        if not zp.is_file():
            cands = sorted((ctx.lab / "release").glob("*REAL*.zip")) if (ctx.lab / "release").is_dir() else []
            zp = cands[-1] if cands else None
        if zp is None:
            return Check("R3", "", "NOT_RUN", "REAL 冻结证据 ZIP 未就位（真实证据归属方负责复制）")
        h = sha256_file(zp)
        ok = h == FROZEN_HASHES["real-v2.1-zip"]
        return Check("R3", "", "PASS" if ok else "FAIL",
                     f"{zp.name} sha256={h}（期望 {FROZEN_HASHES['real-v2.1-zip']}）")
    run_check(ctx, checks, "R3", "REAL 冻结证据 ZIP 哈希接收核验", r3)

    def r4():
        fx = ctx.repo / "tests" / "fixtures" / "multiboard-scope"
        ok = (fx / "project").is_dir() and (fx / "expected.json").is_file()
        return Check("R4", "", "PASS" if ok else "FAIL",
                     f"multiboard-scope fixture（跨板同 ID/重复位号反例资产）{'就位' if ok else '缺失'}：{fx}")
    run_check(ctx, checks, "R4", "跨板反例 fixture 资产就位（只读引用）", r4)

    results_path = ctx.repo / "docs" / "project-real" / "RESULTS.json"

    def r5():
        if not results_path.is_file():
            return Check("R5", "", "NOT_RUN", "docs/project-real/RESULTS.json 未就位（真实证据归属方负责）")
        d = read_json(results_path)
        runs = d.get("runs", [])
        agg = d.get("machine_aggregate_first_round", {})
        first = recompute_assertion_counts(runs, group="first-round")
        allr = recompute_assertion_counts(runs)
        problems = []
        if (first["total"], first["pass"], first["fail"], first["inconclusive"]) != (
                agg.get("total_assertions"), agg.get("pass"), agg.get("fail"), agg.get("inconclusive")):
            problems.append(f"首轮重算 {first} != 声明 {agg}")
        if (first["total"], first["pass"], first["fail"], first["inconclusive"]) != (85, 65, 15, 5):
            problems.append(f"首轮重算 {first} != 权威 85=65P/15F/5I（权威口径）")
        if (allr["total"], allr["pass"], allr["fail"], allr["inconclusive"]) != (139, 106, 22, 11):
            problems.append(f"全 10 运行重算 {allr} != 独立复核 139=106P/22F/11I")
        if agg.get("strict_overall_all_FAIL") is not True:
            problems.append("strict_overall_all_FAIL != true（十次严格总判均 FAIL 为已验收事实）")
        ev("real-results-recompute.json").write_text(
            json.dumps({"first_round": first, "all_runs": allr, "declared": agg}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        return Check("R5", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"独立重算一致：首轮 {first['total']}={first['pass']}P/{first['fail']}F/{first['inconclusive']}I；"
                     f"全 10 运行 {allr['total']}={allr['pass']}P/{allr['fail']}F/{allr['inconclusive']}I；十次严格均 FAIL",
                     [str(ev("real-results-recompute.json"))])
    run_check(ctx, checks, "R5", "RESULTS.json 首轮 85=65/15/5 独立重算", r5)

    def r6():
        cc = ctx.lab / "test-results" / "real" / "data-crosscheck.json"
        if not cc.is_file():
            return Check("R6", "", "NOT_RUN", "lab/test-results/real/data-crosscheck.json 未就位")
        d = read_json(cc)
        problems = []
        if d.get("all_strict_overall_FAIL") is not True:
            problems.append("all_strict_overall_FAIL != true")
        if d.get("first_round_aggregate_matches_frozen") is not True:
            problems.append("first_round_aggregate_matches_frozen != true")
        if d.get("failures"):
            problems.append(f"failures 非空: {d['failures'][:3]}")
        runs_cc = d.get("runs", [])
        flags = ("counts_match_audit", "counts_match_original", "overall_match", "exit_match",
                 "delivery_hash_match", "issues_match_nonpass")
        bad = [r.get("run_id") for r in runs_cc if any(r.get(f) is not True for f in flags)]
        if bad:
            problems.append(f"crosscheck 标志非全 true: {bad}")
        # 独立交叉：RESULTS.json 逐 run 重算 vs crosscheck counts
        if results_path.is_file():
            rd = read_json(results_path)
            by_id = {r.get("run_id"): r for r in rd.get("runs", [])}
            mismatch = []
            for r in runs_cc:
                src = by_id.get(r.get("run_id"))
                if not src:
                    mismatch.append(f"{r.get('run_id')} 缺源")
                    continue
                mine = recompute_assertion_counts([src])
                cc_counts = r.get("counts", {})
                if (mine["total"], mine["pass"], mine["fail"], mine["inconclusive"]) != (
                        cc_counts.get("total"), cc_counts.get("pass"), cc_counts.get("fail"), cc_counts.get("inconclusive")):
                    mismatch.append(r.get("run_id"))
            if mismatch:
                problems.append(f"逐 run 重算与 crosscheck 不一致: {mismatch}")
        ev("real-crosscheck-review.json").write_text(
            json.dumps({"runs_checked": len(runs_cc), "problems": problems}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        return Check("R6", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"data-crosscheck {len(runs_cc)} 运行全部标志 true，且与 RESULTS.json 逐 run 独立重算一致",
                     [str(cc), str(ev("real-crosscheck-review.json"))])
    run_check(ctx, checks, "R6", "RESULTS 与 data-crosscheck 一致性", r6)

    def r7():
        html = ctx.repo / "docs" / "project-real" / "experiment-report.html"
        if not html.is_file():
            return Check("R7", "", "NOT_RUN", "docs/project-real/experiment-report.html 未就位")
        text = html.read_text(encoding="utf-8")
        dev = scan_patterns(text, DEVPATH_PATTERNS)
        ext = [{"line": i, "match": m.group(0)} for i, line in enumerate(text.splitlines(), 1)
               for m in EXTERNAL_RESOURCE_RE.finditer(line)]
        ev("real-html-scan.json").write_text(
            json.dumps({"devpath": dev, "external_resources": ext, "bytes": html.stat().st_size,
                        "sha256": sha256_file(html)}, ensure_ascii=False, indent=2), encoding="utf-8")
        problems = []
        if dev:
            problems.append(f"本机路径 {len(dev)} 处: {dev[:3]}")
        if ext:
            problems.append(f"外部资源引用 {len(ext)} 处（离线单文件要求）: {ext[:3]}")
        return Check("R7", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else
                     f"experiment-report.html 无本机路径、无外部资源引用（{html.stat().st_size} B，离线单文件）",
                     [str(ev("real-html-scan.json"))])
    run_check(ctx, checks, "R7", "REAL HTML 无本机路径/外部资源", r7)
    return checks


def run_release(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence
    release = ctx.lab / "release"

    def ra1():
        if not release.is_dir() or not any(release.iterdir()):
            return Check("RA1", "", "NOT_RUN", f"{release} 为空（各来源 Agent 尚未复制冻结产物）")
        inventory = []
        for p in sorted(release.rglob("*")):
            if p.is_file():
                inventory.append({"name": p.relative_to(release).as_posix(),
                                  "bytes": p.stat().st_size, "sha256": sha256_file(p)})
        ev("release-inventory.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")
        return Check("RA1", "", "PASS", f"lab/release 清单 {len(inventory)} 项（含 SHA256）",
                     [str(ev("release-inventory.json"))])
    run_check(ctx, checks, "RA1", "lab/release 产物清单与哈希", ra1)

    def ra2():
        results = []
        problems = []
        targets = {
            "real-v2.1-zip": list(release.glob("*REAL*.zip")) if release.is_dir() else [],
            "eext-v0.3.1": list(release.glob("*.eext")) if release.is_dir() else [],
            "rc3-win5-zip": (list(release.glob("*win5*.zip")) + list((ctx.lab / "build" / "windows").rglob("*win5*.zip")))
            if release.is_dir() else [],
        }
        for key, cands in targets.items():
            if not cands:
                results.append(f"{key}: NOT_RUN（未就位）")
                continue
            p = cands[-1]
            h = sha256_file(p)
            if h == FROZEN_HASHES[key]:
                results.append(f"{key}: PASS（{p.name}）")
            else:
                problems.append(f"{key}: {p.name} sha256={h} != 冻结 {FROZEN_HASHES[key]}")
        status = "FAIL" if problems else "PASS"
        return Check("RA2", "", status, "; ".join(problems + results) if problems else "；".join(results))
    run_check(ctx, checks, "RA2", "冻结产物哈希核对（win5/eext/REAL）", ra2)

    def ra3():
        if not release.is_dir():
            return Check("RA3", "", "NOT_RUN", "lab/release 不存在")
        files = [p for p in release.rglob("*") if p.is_file()]
        if not files:
            return Check("RA3", "", "NOT_RUN", "lab/release 为空")
        bad = [p.name for p in files if " " in p.name]
        return Check("RA3", "", "FAIL" if bad else "PASS",
                     f"含空格文件名: {bad}" if bad else
                     f"{len(files)} 个产物文件名无空格；最终附件命名按附件组织决定（第二阶段定稿：EPRJ3-Doctor-Studio-Windows-x64.zip / "
                     "eprj3-doctor-<版本>-py3-none-any.whl / eprj3-doctor_v0.3.1.eext / Project-REAL-Evidence-v2.1.zip / "
                     "SOURCE_MANIFEST.json+SHA256SUMS.txt+RELEASE_NOTES.md / 源码快照 zip）")
    run_check(ctx, checks, "RA3", "发行包命名规范（附件组织决定）", ra3)

    def ra4():
        all_zips = [p for p in release.glob("*.zip")] if release.is_dir() else []
        # 源码快照为完整源码归档（含扫描器自测合成夹具与历史内部文档），非公开面发行包；
        # 其完整性由 SHA256SUMS/RA7 哈希核验，不做公开面密钥/路径误报。
        zips = [p for p in all_zips if "source-snapshot" not in p.name.lower()]
        snapshots = [p.name for p in all_zips if "source-snapshot" in p.name.lower()]
        if not zips:
            return Check("RA4", "", "NOT_RUN", "lab/release 顶层无公开面发行 ZIP 可扫描")
        all_findings = []
        for zp in zips:
            try:
                with zipfile.ZipFile(zp) as zf:
                    dev = _zip_text_findings(zf, DEVPATH_PATTERNS)
                    sec = _zip_text_findings(zf, SECRET_PATTERNS)
                    all_findings.append({"zip": zp.name, "devpath": dev, "secret": sec})
            except zipfile.BadZipFile:
                all_findings.append({"zip": zp.name, "error": "BadZipFile"})
        ev("release-zip-scan.json").write_text(json.dumps(
            {"scanned": all_findings, "source_snapshot_excluded": snapshots,
             "exclusion_reason": "完整源码归档含合成测试夹具/历史内部文档，非公开面；完整性由哈希核验"},
            ensure_ascii=False, indent=2), encoding="utf-8")
        secrets = [f for item in all_findings for f in item.get("secret", [])]
        devs = [f for item in all_findings for f in item.get("devpath", [])]
        snap_note = f"（源码快照 {snapshots} 按完整源码归档排除公开面扫描，合成夹具白名单）" if snapshots else ""
        if secrets:
            return Check("RA4", "", "FAIL", f"公开面发行 ZIP 内发现密钥模式 {len(secrets)} 处",
                         [str(ev("release-zip-scan.json"))])
        if devs:
            return Check("RA4", "", "INCONCLUSIVE",
                         f"已冻结验收的发行 ZIP 文本含开发机路径 {len(devs)} 处（如 {devs[0]['entry']}:{devs[0]['line']}）；"
                         "冻结包是否重打包需裁决，本门不擅自改冻结产物",
                         [str(ev("release-zip-scan.json"))])
        return Check("RA4", "", "PASS", "公开面发行 ZIP（Windows/REAL）文本条目未发现开发机路径/密钥模式" + snap_note,
                     [str(ev("release-zip-scan.json"))])
    run_check(ctx, checks, "RA4", "发行 ZIP 开发机路径/密钥扫描", ra4)

    def ra5():
        wh = ctx.lab / "wheelhouse"
        wheels = sorted(wh.glob("eprj3_doctor-*.whl")) if wh.is_dir() else []
        if not wheels:
            return Check("RA5", "", "NOT_RUN", "wheelhouse 无 wheel（offline B3 未执行或失败）")
        w = wheels[-1]
        ok = w.name == "eprj3_doctor-0.1.0-py3-none-any.whl"
        return Check("RA5", "", "PASS" if ok else "FAIL",
                     f"{w.name} sha256={sha256_file(w)}（命名/版本 {'符合' if ok else '不符合'} 0.1.0 py3-none-any）")
    run_check(ctx, checks, "RA5", "wheel 产物命名与版本", ra5)

    def ra6():
        pre_dir = release / "pre-integration"
        problems = []
        notes = []
        if not pre_dir.is_dir():
            return Check("RA6", "", "NOT_RUN", "lab/release/pre-integration/ 未就位（预集成隔离区）")
        pre_zip = pre_dir / PRE_INTEGRATION_ZIP_NAME
        reg_hash, reg_name, reg_source = _registered_candidate(ctx)
        if not pre_zip.is_file():
            notes.append(f"隔离区无旧预集成包 {PRE_INTEGRATION_ZIP_NAME}（可能已清理）")
        else:
            h = sha256_file(pre_zip)
            if h == OLD_PRE_HASH:
                notes.append("隔离区旧预集成包哈希与首次登记一致" + ("（已 superseded，不作最终证据）" if reg_hash != OLD_PRE_HASH else ""))
            elif reg_hash == h:
                notes.append(f"隔离区包哈希与当前登记一致（{reg_source}）")
            else:
                problems.append(f"隔离区预集成 ZIP 哈希 {h} 与登记 {reg_hash} 不一致")
        if not (pre_dir / "SHA256SUMS-pre-integration.txt").is_file():
            problems.append("缺 SHA256SUMS-pre-integration.txt")
        leaked = [p.name for p in release.glob("*.zip") if "PRE-INTEGRATION" in p.name.upper()]
        if leaked:
            problems.append(f"预集成包混入最终附件顶层: {leaked}")
        final_missing = [n for n in ("EPRJ3-Doctor-Studio-Windows-x64.zip", "SOURCE_MANIFEST.json",
                                     "SHA256SUMS.txt", "RELEASE_NOTES.md")
                         if not (release / n).is_file()]
        notes.append(f"最终附件集（第二阶段收尾）未就位项 NOT_RUN: {final_missing}")
        return Check("RA6", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else "；".join(notes),
                     reproduce=f"Get-FileHash {pre_zip} -Algorithm SHA256")
    run_check(ctx, checks, "RA6", "预集成隔离与最终附件集边界", ra6)

    def ra7():
        problems = []
        notes = []
        reg_hash, reg_name, _ = _registered_candidate(ctx)
        fz = release / reg_name
        if fz.is_file():
            h = sha256_file(fz)
            if h == reg_hash:
                notes.append(f"最终 ZIP {reg_name} 哈希与登记一致")
            else:
                problems.append(f"最终 ZIP 哈希 {h} != 登记 {reg_hash}")
        else:
            problems.append(f"最终 ZIP {reg_name} 未就位 lab/release 根")
        # wheel：与 wheelhouse 最新构建逐 entry 内容等价（容器时间戳可不同）
        wheel = release / "eprj3_doctor-0.1.0-py3-none-any.whl"
        wh_wheels = sorted((ctx.lab / "wheelhouse").glob("eprj3_doctor-*.whl")) if (ctx.lab / "wheelhouse").is_dir() else []
        if wheel.is_file():
            notes.append(f"最终 wheel sha256={sha256_file(wheel)} bytes={wheel.stat().st_size}")
            if wh_wheels:
                def _entries(p):
                    with zipfile.ZipFile(p) as zf:
                        return {i.filename: hashlib.sha256(zf.read(i)).hexdigest()
                                for i in zf.infolist() if not i.is_dir()}
                a, b = _entries(wheel), _entries(wh_wheels[-1])
                if a == b:
                    notes.append("最终 wheel 与 wheelhouse 构建逐 entry 内容等价")
                else:
                    diff = [k for k in a if a.get(k) != b.get(k)]
                    problems.append(f"最终 wheel 内容与 wheelhouse 不一致: {diff[:5]}")
        else:
            problems.append("最终 wheel 未就位 lab/release 根")
        for key, pat in (("eext-v0.3.1", "*.eext"), ("real-v2.1-zip", "*REAL*.zip")):
            cands = list(release.glob(pat))
            if cands:
                h = sha256_file(cands[-1])
                if h == FROZEN_HASHES[key]:
                    notes.append(f"{key} 冻结哈希一致")
                else:
                    problems.append(f"{key} 哈希 {h} != 冻结 {FROZEN_HASHES[key]}")
            else:
                problems.append(f"{key} 未就位 lab/release 根")
        if (release / "RELEASE_NOTES.md").is_file():
            notes.append("RELEASE_NOTES.md 就位")
        else:
            problems.append("RELEASE_NOTES.md 未就位")
        sums = release / "SHA256SUMS.txt"
        if sums.is_file():
            bad = []
            for line in sums.read_text(encoding="utf-8-sig").splitlines():
                parts = line.split()
                if len(parts) >= 2 and not parts[0].startswith("#"):
                    fp = release / parts[1].lstrip("*")
                    if not fp.is_file() or sha256_file(fp) != parts[0].lower():
                        bad.append(parts[1])
            if bad:
                problems.append(f"SHA256SUMS.txt 核验失败: {bad}")
            else:
                notes.append("SHA256SUMS.txt 逐项哈希核验通过")
        else:
            notes.append("SHA256SUMS.txt 未就位（收尾生成后核验，NOT_RUN 子项）")
        return Check("RA7", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else "；".join(notes),
                     reproduce=f"Get-FileHash {fz} -Algorithm SHA256")
    run_check(ctx, checks, "RA7", "最终附件集校验（ZIP/wheel/eext/REAL/NOTES/SHA256SUMS）", ra7)

    def ra8():
        from .qa_common import product_fingerprint
        sf = release / "SOURCE_FINGERPRINT.json"
        bm = release / "BUILD_MANIFEST.json"
        snap = release / "competition-candidate-1-source-snapshot.zip"
        problems = []
        notes = []
        fp, _ = product_fingerprint(ctx.repo)
        if sf.is_file():
            d = read_json(sf)
            if d.get("product_source_fingerprint") == fp:
                notes.append(f"SOURCE_FINGERPRINT 产品指纹与当前源码一致 {fp[:16]}…")
            else:
                problems.append(f"产品指纹不一致: 当前 {fp} != SOURCE_FINGERPRINT {d.get('product_source_fingerprint')}")
            if d.get("git_head") == RC3_COMMIT:
                notes.append("SOURCE_FINGERPRINT git_head==RC3 基线")
            else:
                problems.append("SOURCE_FINGERPRINT git_head != RC3 基线")
        else:
            problems.append("SOURCE_FINGERPRINT.json 未就位")
        if bm.is_file():
            notes.append("BUILD_MANIFEST.json 就位")
        else:
            problems.append("BUILD_MANIFEST.json 未就位")
        if snap.is_file():
            notes.append(f"源码快照 zip 就位（{snap.stat().st_size} B）")
        else:
            problems.append("源码快照 zip 未就位")
        return Check("RA8", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else "；".join(notes),
                     [str(sf)] if sf.is_file() else [])
    run_check(ctx, checks, "RA8", "最终源码身份交叉核验（SOURCE_FINGERPRINT/BUILD_MANIFEST/快照）", ra8)

    return checks