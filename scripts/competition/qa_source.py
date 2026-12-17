# -*- coding: utf-8 -*-
"""A 源码身份组（offline 组一部分）：基线核对 / 指纹 / 未提交枚举 / 生成物排除 / 版本追溯。"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .qa_toml import load_path
from .qa_common import (
    ALLOWED_CHANGE_FILES, ALLOWED_CHANGE_PREFIXES, Check, D1_SHARED_FILES,
    D25_AUTHORIZED_FILES, EXCLUDE_DIRS, GENERATED_DIR_NAMES, QaContext, RC3_COMMIT, RC3_SRC_TREE,
    BUILD_EXTRA_FILES, BUILD_EXTRA_ROOTS, SAMPLE_ROOTS, fingerprint_walk, git, hash_tree, product_fingerprint, read_json, run_check, run_cmd,
    sha256_file,
)


def _in_allowed_scope(path: str) -> bool:
    p = path.replace("\\", "/")
    return p in ALLOWED_CHANGE_FILES or any(p.startswith(pre) for pre in ALLOWED_CHANGE_PREFIXES)


def _parse_porcelain(text: str) -> list[dict]:
    entries = []
    for line in text.splitlines():
        if not line.strip():
            continue
        xy, rest = line[:2], line[3:]
        if " -> " in rest:
            rest = rest.split(" -> ", 1)[1]
        entries.append({"xy": xy, "path": rest.strip().strip('"')})
    return entries


def run(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence

    # 第二阶段授权合入范围：批准清单文件 + docs/reliability 公开精选 + MCP 文档。
    from .qa_common import gate_approved, read_json
    merge_files: set[str] = set()
    merge_prefixes: tuple = ()
    if ctx.phase == "final-candidate" and gate_approved(ctx.core_gate):
        try:
            manifest = read_json(ctx.core_gate["external_manifest"])
            merge_files = {f["path"] for f in manifest["files"]}
        except (OSError, KeyError, json.JSONDecodeError):
            merge_files = set()
        merge_prefixes = ("docs/reliability/",)
        merge_files.add("docs/MCP.md")

    def _allowed(path: str) -> bool:
        return (_in_allowed_scope(path) or path in merge_files
                or any(path.startswith(p) for p in merge_prefixes))

    def a1():
        head = git(ctx.repo, "rev-parse", "HEAD")["stdout"].strip()
        src_tree = git(ctx.repo, "rev-parse", "HEAD:src")["stdout"].strip()
        ok = head == RC3_COMMIT and src_tree == RC3_SRC_TREE
        return Check("A1", "基线 commit 与提交态 src tree 核对", "PASS" if ok else "FAIL",
                     f"HEAD={head} (期望 {RC3_COMMIT[:7]}), HEAD:src={src_tree[:7]} (期望 {RC3_SRC_TREE[:7]})",
                     reproduce=f"git -C {ctx.repo} rev-parse HEAD HEAD:src")

    run_check(ctx, checks, "A1", "基线 commit 与提交态 src tree 核对", a1)

    def a2():
        r = git(ctx.repo, "status", "--porcelain=v1", "-uall")
        entries = _parse_porcelain(r["stdout"])
        ev("git-status.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
        out_of_scope = [e for e in entries if not _allowed(e["path"])]
        deletions = [e for e in entries if "D" in e["xy"]]
        problems = []
        if out_of_scope:
            problems.append(f"范围外改动 {len(out_of_scope)}: {[e['path'] for e in out_of_scope][:10]}")
        if deletions:
            problems.append(f"存在删除 {len(deletions)}: {[e['path'] for e in deletions][:10]}")
        status = "FAIL" if problems else "PASS"
        return Check("A2", "git 未提交状态枚举与所有权范围核对", status,
                     "; ".join(problems) if problems else f"未提交条目 {len(entries)} 全部在 OWNERSHIP 授权范围内（清单见证据）",
                     [str(ev("git-status.json"))], f"git -C {ctx.repo} status --porcelain=v1")

    run_check(ctx, checks, "A2", "git 未提交状态枚举与所有权范围核对", a2)

    def a3():
        fp, files = product_fingerprint(ctx.repo)
        # 信息性记录 build/samples 指纹（统一口径）；预集成阶段因 QA/文档/测试新增
        # 必然偏离 RC3 锚，不做 FAIL 判定，仅记录差异来源。
        build_files = fingerprint_walk(ctx.repo, BUILD_EXTRA_ROOTS, BUILD_EXTRA_FILES)
        from .qa_common import fingerprint_aggregate
        build_all = dict(sorted({**files, **build_files}.items()))
        build_fp = fingerprint_aggregate(build_all)
        sample_files = fingerprint_walk(ctx.repo, SAMPLE_ROOTS, [])
        samples_fp = fingerprint_aggregate(sample_files)
        ev("product-fingerprint.json").write_text(
            json.dumps({"product_source_fingerprint": fp,
                        "build_inputs_fingerprint": build_fp,
                        "verification_samples_fingerprint": samples_fp,
                        "files": files}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        ctx.facts["product_source_fingerprint"] = fp
        ctx.facts["build_inputs_fingerprint"] = build_fp
        ctx.facts["verification_samples_fingerprint"] = samples_fp
        baseline_path = ctx.lab / "integration" / "fingerprint-rc3-baseline.json"
        detail = f"当前 product_source_fingerprint={fp}（{len(files)} 文件，统一兼容算法，排除生成物/缓存/自引用清单）"
        if not baseline_path.is_file():
            return Check("A3", "源码输入指纹（哈希树）", "PASS",
                         detail + "；RC3 基线指纹文件缺失，差异比对 NOT_RUN",
                         [str(ev("product-fingerprint.json"))])
        baseline = read_json(baseline_path)
        base_files = baseline.get("product_files", {})
        changed = sorted(k for k in files if k in base_files and files[k]["sha256"] != base_files[k]["sha256"])
        added = sorted(k for k in files if k not in base_files)
        removed = sorted(k for k in base_files if k not in files)
        unexpected_changed = [k for k in changed if k not in D1_SHARED_FILES
                              and k not in D25_AUTHORIZED_FILES and k not in merge_files]
        unexpected_removed = removed  # 产品文件不允许消失
        diff = {"changed": changed, "added": added, "removed": removed,
                "baseline_fingerprint": baseline.get("product_source_fingerprint"),
                "build_inputs_fingerprint": build_fp,
                "verification_samples_fingerprint": samples_fp,
                "build_samples_note": "build/samples 指纹相对 RC3 锚的偏离来源：scripts/competition 质量门、docs/final 草稿、tests/competition 新增（均属授权范围）；核心合入后必须重算"}
        ev("fingerprint-diff.json").write_text(json.dumps(diff, ensure_ascii=False, indent=2), encoding="utf-8")
        problems = []
        if unexpected_changed:
            problems.append(f"授权范围之外的产品源码变化: {unexpected_changed}")
        if unexpected_removed:
            problems.append(f"产品文件缺失: {unexpected_removed}")
        status = "FAIL" if problems else "PASS"
        return Check("A3", "源码输入指纹（哈希树）与 RC3 基线差异归因", status,
                     "; ".join(problems) if problems else
                     f"{detail}；相对 RC3 基线 changed={changed} added={len(added)} removed={len(removed)}"
                     "（变化均属 共享层=Win5 字节、授权 cli.py 最小修复或已授权迁移根 packaging/windows、extensions/lceda）",
                     [str(ev("product-fingerprint.json")), str(ev("fingerprint-diff.json"))])

    run_check(ctx, checks, "A3", "源码输入指纹（哈希树）与 RC3 基线差异归因", a3)

    def a4():
        # 未跟踪文件中不得出现生成物/大体积产物（它们只能进 lab）。
        r = git(ctx.repo, "status", "--porcelain=v1", "-uall")
        entries = _parse_porcelain(r["stdout"])
        untracked = [e["path"] for e in entries if e["xy"] == "??"]
        bad = []
        for p in untracked:
            pp = p.replace("\\", "/").rstrip("/")
            parts = pp.split("/")
            name = parts[-1]
            if any(part in GENERATED_DIR_NAMES for part in parts) or name.endswith(".egg-info"):
                bad.append(p)
            elif Path(pp).suffix.lower() in {".whl", ".exe", ".eext", ".zip"}:
                bad.append(p)
        # 已忽略的本地构建缓存：记录但要求 .gitignore 覆盖。
        caches = []
        for cand in ("build", "dist", "src/eprj3_doctor.egg-info", "eprj3_doctor.egg-info"):
            if (ctx.repo / cand).exists():
                ign = git(ctx.repo, "check-ignore", "-q", cand)
                caches.append({"path": cand, "git_ignored": ign["returncode"] == 0})
        gitignore = (ctx.repo / ".gitignore").read_text(encoding="utf-8")
        covered = all(tok in gitignore for tok in ("__pycache__", "build/", "dist/", ".venv/", "*.egg-info"))
        ev("generated-artifacts.json").write_text(
            json.dumps({"untracked_artifacts": bad, "local_caches": caches, "gitignore_covers": covered},
                       ensure_ascii=False, indent=2), encoding="utf-8")
        problems = []
        if bad:
            problems.append(f"未跟踪生成物/大产物进入源码树: {bad}")
        if not covered:
            problems.append(".gitignore 未完整覆盖生成物模式")
        not_ignored = [c["path"] for c in caches if not c["git_ignored"]]
        if not_ignored:
            problems.append(f"本地构建缓存未被 git 忽略: {not_ignored}")
        status = "FAIL" if problems else "PASS"
        return Check("A4", "新增文件完整性与生成物排除检查", status,
                     "; ".join(problems) if problems else
                     f"未跟踪条目 {len(untracked)} 无生成物；本地缓存 {len(caches)} 处均被 git 忽略（指纹已排除）",
                     [str(ev("generated-artifacts.json"))])

    run_check(ctx, checks, "A4", "新增文件完整性与生成物排除检查", a4)

    def a5():
        pyproject = load_path(ctx.repo / "pyproject.toml")
        ver = pyproject["project"]["version"]
        init_text = (ctx.repo / "src" / "eprj3_doctor" / "__init__.py").read_text(encoding="utf-8")
        m = re.search(r"__version__\s*=\s*[\"']([^\"']+)[\"']", init_text)
        init_ver = m.group(1) if m else None
        problems = []
        if ver != init_ver:
            problems.append(f"pyproject {ver} != __init__ {init_ver}")
        index = ctx.repo / "src" / "eprj3_doctor" / "studio_static" / "index.html"
        static_notes = []
        if index.is_file():
            html = index.read_text(encoding="utf-8")
            app_js = (index.parent / "app.js")
            app_text = app_js.read_text(encoding="utf-8") if app_js.is_file() else ""
            for asset in ("app.js", "style.css"):
                if asset not in html:
                    problems.append(f"index.html 未引用 {asset}")
            # canvas.js 可由 index.html 直接引用，或由 app.js ES module import（Win5 形态）。
            if "canvas.js" not in html and "canvas.js" not in app_text:
                problems.append("index.html/app.js 均未引用 canvas.js")
            for asset in ("app.js", "canvas.js", "style.css"):
                if not (index.parent / asset).is_file():
                    problems.append(f"studio_static 缺 {asset}")
            static_notes.append("index.html→app.js/style.css、app.js→canvas.js（ES module）引用与文件齐备")
        else:
            problems.append("studio_static/index.html 缺失")
        optional = []
        build_info = ctx.repo / "packaging" / "windows" / "_build_info.json"
        if build_info.is_file():
            try:
                bi = json.loads(build_info.read_text(encoding="utf-8"))
                optional.append(f"packaging/windows/_build_info.json 存在（动态构建信息，指纹按 统一口径排除）keys={sorted(bi)[:6]}")
            except json.JSONDecodeError:
                problems.append("_build_info.json 非法 JSON")
        else:
            optional.append("packaging/windows/_build_info.json 未就位（构建时生成，NOT_RUN）")
        ext_pkg = ctx.repo / "extensions" / "lceda" / "package.json"
        if ext_pkg.is_file():
            pkg = json.loads(ext_pkg.read_text(encoding="utf-8"))
            optional.append(f"extensions/lceda package.json version={pkg.get('version')}")
        else:
            optional.append("extensions/lceda/package.json 未就位（NOT_RUN）")
        status = "FAIL" if problems else "PASS"
        return Check("A5", "配置/资源/前端/启动层版本追溯", status,
                     "; ".join(problems) if problems else
                     f"pyproject=__init__={ver}；" + "；".join(static_notes + optional),
                     reproduce=(
                         "python -c \"import sys; "
                         f"sys.path.insert(0, {str(ctx.repo / 'scripts')!r}); "
                         "from competition.qa_toml import load_path; "
                         f"print(load_path({str(ctx.repo / 'pyproject.toml')!r})['project']['version'])\""
                     ))

    run_check(ctx, checks, "A5", "配置/资源/前端/启动层版本追溯", a5)
    return checks
