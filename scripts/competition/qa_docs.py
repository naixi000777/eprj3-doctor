# -*- coding: utf-8 -*-
"""documentation 组（F 公开质量）：链接/图片存在性、开发机路径、密钥模式、许可声明。

扫描范围：根 README.md + docs/final/**（qa/ 子目录除外——内部 QA 文档合法含本机
复现路径）+ docs/project-real/**。历史 RC3 文档不在公开面扫描范围。
外部 http(s) 链接只计数不联网验证。未就位的草稿 → NOT_RUN。

两条已记录约定：
- README_DRAFT.md 是根 README 草稿（根草稿约定）：其相对链接按"放置到仓库根"校验
  （同时允许文件相对解析），避免把根相对链接误判断链。
- 扩展洁净度跟进：docs/final/extension/** 的开发机路径/断链属 扩展公开洁净度
  已知跟进（脱敏+证据迁移进行中）→ INCONCLUSIVE"已知跟进中"，待
  lab/test-results/extension/public-clean-rescan.json 出来后复核归零；不永久 FAIL，
  也不提前 PASS。
"""
from __future__ import annotations

import json
from pathlib import Path

from .qa_common import (
    Check, DEVPATH_PATTERNS, QaContext, ROLE_PATTERNS, SECRET_PATTERNS,
    is_known_followup, md_links, read_json, run_check, scan_patterns,
)

ROOT_DRAFT = "docs/final/product/README_DRAFT.md"


def _public_md_files(ctx: QaContext) -> tuple[list[Path], list[str]]:
    files: list[Path] = []
    notes: list[str] = []
    readme = ctx.repo / "README.md"
    if readme.is_file():
        files.append(readme)
    final = ctx.repo / "docs" / "final"
    if final.is_dir():
        for p in sorted(final.rglob("*.md")):
            rel = p.relative_to(ctx.repo).as_posix()
            if rel.startswith("docs/final/qa/"):
                continue
            files.append(p)
        if not any(p.relative_to(ctx.repo).as_posix().startswith("docs/final/") for p in files):
            notes.append("docs/final 已就位但暂无公开 md 草稿")
    else:
        notes.append("docs/final 未就位")
    real = ctx.repo / "docs" / "project-real"
    if real.is_dir():
        files.extend(sorted(real.rglob("*.md")))
    else:
        notes.append("docs/project-real 未就位")
    return files, notes


def run(ctx: QaContext) -> list[Check]:
    checks: list[Check] = []
    ev = ctx.evidence
    files, notes = _public_md_files(ctx)

    def f1():
        if not files:
            return Check("F1", "", "NOT_RUN", "无可扫描的公开 md（README 缺失且草稿未就位）")
        broken = []
        followup = []
        external = 0
        checked = 0
        for p in files:
            rel = p.relative_to(ctx.repo).as_posix()
            text = p.read_text(encoding="utf-8")
            root_draft = rel == ROOT_DRAFT
            for kind, target, line in md_links(text):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    external += 1
                    continue
                if target.startswith("data:"):
                    continue
                item = {"file": rel, "line": line, "kind": kind, "target": target}
                if target.startswith(("blob:", "file://")) or "://" in target:
                    item["reason"] = "不可解析 scheme（blob/file 等）"
                    (followup if is_known_followup(rel) else broken).append(item)
                    continue
                target_path = target.split("#", 1)[0]
                if not target_path:
                    continue
                checked += 1
                candidates = [(p.parent / target_path).resolve()]
                if root_draft:
                    candidates.append((ctx.repo / target_path).resolve())
                if not any(c.exists() for c in candidates):
                    item["reason"] = "相对目标不存在" + ("（根草稿按根放置校验亦不存在）" if root_draft else "")
                    (followup if is_known_followup(rel) else broken).append(item)
        ev("doc-links.json").write_text(json.dumps(
            {"scanned_files": [p.relative_to(ctx.repo).as_posix() for p in files],
             "relative_checked": checked, "external_not_fetched": external,
             "broken": broken, "known_followup_D18_D19": followup, "notes": notes,
             "root_draft_convention": ROOT_DRAFT}, ensure_ascii=False, indent=2), encoding="utf-8")
        if broken:
            status = "FAIL"
        elif followup:
            status = "INCONCLUSIVE"
        else:
            status = "PASS"
        return Check("F1", "", status,
                     f"{len(files)} 个公开 md；相对链接/图片 {checked} 处；断链 {len(broken)}；"
                     f"扩展洁净度跟进 已知跟进 {len(followup)}；外部链接 {external} 处（不联网验证）"
                     + (f"；{'; '.join(notes)}" if notes else "")
                     + (f"；断链样例: {broken[:5]}" if broken else "")
                     + (f"；跟进样例: {followup[:2]}" if followup else ""),
                     [str(ev("doc-links.json"))])
    run_check(ctx, checks, "F1", "README 与公开文档链接/图片存在性", f1)

    def f2():
        if not files:
            return Check("F2", "", "NOT_RUN", "无可扫描的公开 md")
        findings = []
        followup = []
        for p in files:
            rel = p.relative_to(ctx.repo).as_posix()
            text = p.read_text(encoding="utf-8")
            for f in scan_patterns(text, DEVPATH_PATTERNS):
                item = {"file": rel, **f}
                (followup if is_known_followup(rel) else findings).append(item)
        rescan = ctx.lab / "test-results" / "extension" / "public-clean-rescan.json"
        rescan_note = ""
        if rescan.is_file():
            try:
                rd = read_json(rescan)
                rescan_note = f"；public-clean-rescan.json 已就位: {json.dumps(rd, ensure_ascii=False)[:200]}"
            except (json.JSONDecodeError, OSError) as exc:
                rescan_note = f"；public-clean-rescan.json 不可读: {exc}"
        ev("doc-devpaths.json").write_text(json.dumps(
            {"new_findings": findings, "known_followup_D18_D19": followup},
            ensure_ascii=False, indent=2), encoding="utf-8")
        if findings:
            status = "FAIL"
        elif followup:
            status = "INCONCLUSIVE"
        else:
            status = "PASS"
        return Check("F2", "", status,
                     f"开发机路径（D:\\dshwork / C:\\Users）：新发现 {len(findings)} 处"
                     + (f"（{findings[:4]}）" if findings else "")
                     + f"；扩展洁净度跟进 已知跟进中 {len(followup)} 处（扩展归属方脱敏/迁移进行中，待 public-clean-rescan.json 复核归零，不提前 PASS）"
                     + rescan_note + "；docs/final/qa 内部文档按策略排除",
                     [str(ev("doc-devpaths.json"))])
    run_check(ctx, checks, "F2", "公开文档开发机路径扫描", f2)

    def f3():
        if not files:
            return Check("F3", "", "NOT_RUN", "无可扫描的公开 md")
        findings = []
        for p in files:
            text = p.read_text(encoding="utf-8")
            for f in scan_patterns(text, SECRET_PATTERNS):
                findings.append({"file": p.relative_to(ctx.repo).as_posix(), **f})
        ev("doc-secrets.json").write_text(json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8")
        status = "FAIL" if findings else "PASS"
        return Check("F3", "", status,
                     f"API 密钥/私钥/口令模式 {len(findings)} 处" + (f"：{findings[:5]}" if findings else ""),
                     [str(ev("doc-secrets.json"))])
    run_check(ctx, checks, "F3", "公开文档密钥模式扫描", f3)

    def f4():
        lic = ctx.repo / "LICENSE"
        notices = ctx.repo / "THIRD_PARTY_NOTICES.md"
        problems = []
        for p in (lic, notices):
            if not p.is_file() or p.stat().st_size == 0:
                problems.append(f"{p.name} 缺失/为空")
        return Check("F4", "", "FAIL" if problems else "PASS",
                     "; ".join(problems) if problems else "LICENSE 与 THIRD_PARTY_NOTICES.md 齐备非空")
    run_check(ctx, checks, "F4", "LICENSE / THIRD_PARTY_NOTICES 就位", f4)

    def f5():
        assets = ctx.repo / "docs" / "final" / "assets"
        if not assets.is_dir():
            return Check("F5", "", "NOT_RUN", "docs/final/assets 未就位（产品文档归属方负责）")
        imgs = [p for p in assets.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".svg", ".webp")]
        empty = [p.name for p in imgs if p.stat().st_size == 0]
        return Check("F5", "", "FAIL" if empty else "PASS",
                     f"展示图片 {len(imgs)} 张" + (f"，空文件: {empty}" if empty else "，均非空（真实性出处由 产品文档归属方核验）"))
    run_check(ctx, checks, "F5", "展示图片资产存在性", f5)

    def f6():
        if not files:
            return Check("F6", "", "NOT_RUN", "无可扫描的公开 md")
        findings = []
        for p in files:
            rel = p.relative_to(ctx.repo).as_posix()
            text = p.read_text(encoding="utf-8")
            for f in scan_patterns(text, ROLE_PATTERNS):
                # 技术路径中的目录名（如 scripts/competition/model-matrix/）不算角色名泄漏。
                if f["pattern"] == "internal-role-swarm":
                    line = text.splitlines()[f["line"] - 1]
                    idx = line.find(f["match"])
                    if idx > 0 and line[idx - 1] in "/\\":
                        continue
                findings.append({"file": rel, **f})
        ev("doc-roles.json").write_text(json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8")
        status = "FAIL" if findings else "PASS"
        return Check("F6", "", status,
                     f"内部角色名/决定编号/内部验收对话/过程词 {len(findings)} 处"
                     + (f"：{findings[:6]}" if findings else "（公开面中性化干净）"),
                     [str(ev("doc-roles.json"))])
    run_check(ctx, checks, "F6", "公开文档中性化（内部角色/决定编号/过程词）", f6)

    return checks