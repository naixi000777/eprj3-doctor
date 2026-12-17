#!/usr/bin/env python3
"""归档证据完整性校验：sha256 清单生成、核对与变更对账（RC2 P0-2 / FIX-10）。

    python scripts/verify_evidence.py           # 核对；缺失/篡改/未登记/重复/矩阵/对账失败 → 非零退出
    python scripts/verify_evidence.py --write   # 仅在既有清单的每项变更都有对账记录时更新清单

受管证据分两类（见 evidence/README.md）：
- 原始证据（固定哈希，不得篡改）：RC1 verify-evidence/ai-runs/eda-evidence/closed-loop；
  RC2 rc2-closed-loop 运行日志、rc2-drc-crosscheck 原始 DRC、rc2-inspector-* 宿主输出、
  benchmarks/agent_blind/results 真实 Agent 记录与评分；以及 evidence/archive 下为
  对账保留的旧版原件与版本锚、docs/rc3/evidence/model-matrix-rc3.json 版本锚。
- 可再生成产物（哈希跟踪，重生成后需 --write 更新并说明）：rc2-html-sample、rc2-real-projects、
  script_simulation 汇总。

对账原则（FIX-10）：
- sha256 只证明文件未变化，不能单独证明来自真实运行；真实性由原始命令、客户端输出、
  版本、CI 记录与视频共同支撑（见 docs/VERIFICATION.md）。
- 既有文件被覆盖/脱敏后，旧哈希不得被静默替换：evidence/reconciliation.json 必须逐项记录
  旧哈希、新哈希、原始件归档位置与版本锚；--write 遇到未登记改动会拒绝更新。
- v0.2.2 之后的显式修复另记入 `subsequent_repairs`（`repair_*` 类别），不混入 31 项历史对账；
  每项须保留归档的旧损坏字节、当前新字节、两者哈希及原因，同样受 --write/完整性门禁约束。
- 旧 RC2 运行结果不覆盖历史真实结果；被 RC3 重跑原位覆盖的原始字节另存于 evidence/archive。
- 隐私撤回例外（v0.2.1 起；v0.2.2 覆盖全部 7 份脱敏前 raw）：仅当账本条目显式声明
  `privacy_withheld: true` 且 `original_bytes_available: false`、给出非空
  `privacy_reason` 时，才允许其 `archived_original` 历史原件缺失；该路径必须确实不存在，
  其旧摘要不得匹配当前受管树内任何文件，且只有该路径可从当前清单移除。已脱敏的当前副本
  仍是受管证据，单独绑定 `new_sha256` 与当前清单；其余原件缺失/篡改/未登记仍失败。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "evidence" / "checksums.sha256"
RECONCILIATION = REPO / "evidence" / "reconciliation.json"
COMPAT_MANIFEST = REPO / "docs" / "compat-manifest.json"
AI_RUNS = REPO / "docs" / "ai-runs"
_ARCHIVE_RAW_PREFIX = "evidence/archive/"

# 受管证据目标（RC1 历史 + RC2 新增 + FIX-10 对账归档/版本锚）。
TARGETS = [
    # --- RC1 历史证据（保留） ---
    "docs/verify-evidence",
    "docs/ai-runs",
    "docs/eda-evidence",
    "docs/closed-loop/run-log.json",
    "docs/closed-loop/REPLAY.md",
    "docs/closed-loop/after-project.apply-manifest.json",
    # --- RC2 原始证据（固定哈希） ---
    "docs/rc2-closed-loop/run-log.json",
    "docs/rc2-closed-loop/REPLAY.md",
    "docs/rc2-drc-crosscheck",
    "docs/rc2-inspector-tools-list.txt",
    "docs/rc2-inspector-check-compact.txt",
    "docs/rc2-inspector-verify-compare.txt",
    "benchmarks/agent_blind/results",
    # --- RC2 可再生成产物（哈希跟踪） ---
    "docs/rc2-html-sample",
    "docs/rc2-real-projects",
    # --- FIX-10：旧原件归档 + 矩阵版本锚 ---
    "evidence/archive",
    "docs/rc3/evidence/model-matrix-rc3.json",
]

# 可再生成产物前缀（重生成后哈希会变，需 --write 更新；区别于不可篡改的原始证据）。
REGENERABLE_PREFIXES = (
    "docs/rc2-html-sample/",
    "docs/rc2-real-projects/",
    "benchmarks/agent_blind/results/script_simulation/",
)

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_HEX40 = re.compile(r"^[0-9a-f]{40}$")


def is_regenerable(rel: str) -> bool:
    return any(rel.startswith(p) for p in REGENERABLE_PREFIXES)


def iter_files(repo: Path = REPO, targets: list[str] | None = None):
    for t in (targets if targets is not None else TARGETS):
        p = repo / t
        if p.is_file():
            yield p
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file():
                    yield f


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_duplicate_paths(rels: list[str]) -> list[str]:
    """重复路径检测：同一路径登记多次 → 报告（避免清单歧义/覆盖）。"""
    seen: set[str] = set()
    dups: set[str] = set()
    for r in rels:
        if r in seen:
            dups.add(r)
        seen.add(r)
    return [f"DUPLICATE_PATH {r}" for r in sorted(dups)]


def _safe_rel(rel: object) -> bool:
    """清单/对账中的路径必须是仓库内 POSIX 相对路径。"""
    if not isinstance(rel, str) or not rel or "\\" in rel or "\x00" in rel:
        return False
    if ":" in rel or rel.startswith("/"):
        return False
    parts = rel.split("/")
    return all(part not in ("", ".", "..") for part in parts)


def parse_manifest(manifest: Path) -> tuple[dict[str, str], list[str], list[str]]:
    """解析清单，返回 (checksums, rels, issues)。坏行不抛异常，转为可诊断问题。"""
    if not manifest.is_file():
        return {}, [], ["MANIFEST_ABSENT"]
    try:
        text = manifest.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return {}, [], [f"MANIFEST_UNREADABLE {exc}"]
    checksums: dict[str, str] = {}
    rels: list[str] = []
    issues: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        if "  " not in line:
            issues.append(f"MALFORMED_MANIFEST line {lineno}")
            continue
        digest, rel = line.split("  ", 1)
        if not _safe_rel(rel):
            issues.append(f"UNSAFE_PATH line {lineno} {rel!r}")
            continue
        if not _HEX64.fullmatch(digest):
            issues.append(f"MALFORMED_DIGEST line {lineno} {rel}")
        rels.append(rel)
        checksums[rel] = digest
    return checksums, rels, issues


def evaluate(repo: Path, manifest: Path, targets: list[str] | None = None) -> list[str]:
    """文件级完整性核对：MISSING/MISMATCH/UNTRACKED/DUPLICATE_PATH。返回问题列表（空=OK）。"""
    checksums, rels, bad = parse_manifest(manifest)
    if "MANIFEST_ABSENT" in bad:
        return bad
    for rel in rels:
        p = repo / rel
        if not p.is_file():
            bad.append(f"MISSING {rel}")
        elif sha256(p) != checksums[rel]:
            bad.append(f"MISMATCH {rel}")
    bad.extend(detect_duplicate_paths(rels))
    seen = set(rels)
    for f in iter_files(repo, targets):
        rel = f.relative_to(repo).as_posix()
        if rel not in seen:
            bad.append(f"UNTRACKED {rel}")
    return bad


def _actual_run_metadata(path: Path) -> dict:
    """从真实归档提取矩阵行的可独立重算字段（不依赖 compat-manifest）。"""
    d = json.loads(path.read_text(encoding="utf-8"))
    resp = d.get("response_body") or {}
    rid = d.get("request_id")
    if not rid and isinstance(resp, dict):
        if resp.get("id"):
            rid = str(resp["id"])
        else:
            meta = resp.get("adapter_meta") or {}
            if meta.get("conversation_id"):
                rid = str(meta["conversation_id"])
    messages = (d.get("request_body") or {}).get("messages") or []
    prompt_sha12 = hashlib.sha256(
        json.dumps(messages, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()[:12]
    model = str(d.get("model") or (d.get("request_body") or {}).get("model") or "")
    return {
        "model": model,
        "requested_at": d.get("requested_at"),
        "request_id": str(rid) if rid else None,
        "prompt_sha12": prompt_sha12,
    }


def check_matrix(
    checksums: dict[str, str],
    bad: list[str],
    repo: Path = REPO,
    compat_manifest: Path | None = None,
    ai_runs: Path | None = None,
) -> None:
    """兼容矩阵完整性：登记运行可溯源、无悬浮/缺格/未登记、计数由真实行复算。

    - 文件存在、已校验、哈希匹配；
    - 有 archive_sha256/逐行元数据时，与当前真实归档独立重算值匹配（捕获历史矩阵漂移）；
    - 结构校验：无重复登记/重复格/未知 fixture，厂商×fixture 无缺格，totals 可从行复算。
    """
    if compat_manifest is None:
        compat_manifest = repo / "docs" / "compat-manifest.json"
    if ai_runs is None:
        ai_runs = repo / "docs" / "ai-runs"
    if not compat_manifest.is_file():
        bad.append(f"MATRIX manifest absent: {compat_manifest.relative_to(repo).as_posix()} (run scripts/build_compat_manifest.py)")
        return
    try:
        m = json.loads(compat_manifest.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        bad.append(f"MATRIX manifest unreadable: {exc}")
        return
    if not isinstance(m, dict):
        bad.append("MATRIX manifest root is not an object")
        return
    vendors = m.get("vendors")
    if not isinstance(vendors, list):
        bad.append("MATRIX vendors is not a list")
        return
    fixtures_raw = m.get("fixtures")
    if not isinstance(fixtures_raw, list) or not all(isinstance(x, str) and x for x in fixtures_raw):
        bad.append("MATRIX fixtures is not a non-empty string list")
        return
    fixtures = set(fixtures_raw)
    if len(fixtures) != len(fixtures_raw):
        for fx in sorted({x for x in fixtures_raw if fixtures_raw.count(x) > 1}):
            bad.append(f"MATRIX DUPLICATE_FIXTURE {fx}")

    vendor_names: list[str] = []
    vendor_runs: list[tuple[str, list]] = []
    run_records: list[tuple[str, dict]] = []
    for vi, vendor in enumerate(vendors):
        if not isinstance(vendor, dict):
            bad.append(f"MATRIX INVALID_VENDOR index={vi}")
            continue
        name = vendor.get("name")
        if not isinstance(name, str) or not name:
            bad.append(f"MATRIX INVALID_VENDOR index={vi} name={name!r}")
            continue
        vendor_names.append(name)
        vruns = vendor.get("runs")
        if not isinstance(vruns, list):
            bad.append(f"MATRIX INVALID_VENDOR name={name} runs is not a list")
            continue
        vendor_runs.append((name, vruns))
        for run in vruns:
            if not isinstance(run, dict):
                bad.append(f"MATRIX INVALID_RUN vendor={name}")
                continue
            run_records.append((name, run))
    if len(set(vendor_names)) != len(vendor_names):
        for name in sorted({x for x in vendor_names if vendor_names.count(x) > 1}):
            bad.append(f"MATRIX DUPLICATE_VENDOR {name}")

    registered: list[str] = []
    valid_records: list[tuple[str, dict, str]] = []
    for name, run in run_records:
        rel = run.get("file")
        if not _safe_rel(rel):
            bad.append(f"MATRIX INVALID_RUN vendor={name} file={rel!r}")
            continue
        registered.append(rel)
        valid_records.append((name, run, rel))
        fx = run.get("fixture")
        if fx not in fixtures:
            bad.append(f"MATRIX UNKNOWN_FIXTURE {rel} fixture={fx!r}")
        model = run.get("model")
        if not isinstance(model, str) or not model:
            bad.append(f"MATRIX MISSING_MODEL {rel}")

    for dup in detect_duplicate_paths(registered):
        bad.append("MATRIX DUPLICATE_RUN " + dup.split(" ", 1)[1])
    checked: set[str] = set()
    for _name, run, rel in valid_records:
        if rel in checked:
            continue
        checked.add(rel)
        p = repo / rel
        if not p.is_file():
            bad.append(f"MATRIX MISSING {rel}")
        elif rel not in checksums:
            bad.append(f"MATRIX UNCHECKSUMMED {rel}")
        else:
            actual_digest = sha256(p)
            if actual_digest != checksums[rel]:
                bad.append(f"MATRIX MISMATCH {rel}")
            if "archive_sha256" in run and run.get("archive_sha256") != actual_digest:
                bad.append(f"MATRIX ARCHIVE_HASH_MISMATCH {rel}")
            try:
                actual = _actual_run_metadata(p)
            except Exception as exc:  # noqa: BLE001
                bad.append(f"MATRIX RUN_UNREADABLE {rel}: {exc}")
            else:
                for key in ("requested_at", "request_id", "model", "prompt_sha12"):
                    if key in run and run.get(key) != actual[key]:
                        bad.append(f"MATRIX ROW_MISMATCH {rel} field={key}")

    registered_set = set(registered)
    if ai_runs.is_dir():
        archive = {
            p.relative_to(repo).as_posix()
            for p in ai_runs.glob("*.json")
            if p.is_file()
        }
    else:
        archive = set()
        bad.append(f"MATRIX archive dir absent: {ai_runs}")
    for rel in sorted(archive - registered_set):
        bad.append(f"MATRIX UNREGISTERED_RUN {rel}")
    for rel in sorted(registered_set - archive):
        bad.append(f"MATRIX PHANTOM_RUN {rel}")
    if len(run_records) != len(archive):
        bad.append(f"MATRIX RUN_COUNT {len(run_records)} != archive {len(archive)}")

    if not fixtures or not vendors:
        bad.append("MATRIX empty fixtures/vendors")
        return

    for name, vruns in vendor_runs:
        cov = {r.get("fixture") for r in vruns if isinstance(r, dict)}
        gap = fixtures - cov
        if gap:
            bad.append(f"MATRIX GRID_GAP vendor={name} missing={sorted(gap)}")

    cells: dict[tuple[str, object, object], str] = {}
    for name, run, rel in valid_records:
        key = (name, run.get("model"), run.get("fixture"))
        if key in cells:
            bad.append(
                "MATRIX DUPLICATE_CELL vendor={} model={} fixture={}".format(*key)
            )
        else:
            cells[key] = rel

    all_rows_valid = len(valid_records) == len(run_records) and all(
        isinstance(run.get("model"), str) and run.get("model") and run.get("fixture") in fixtures
        for _name, run, _rel in valid_records
    )
    if not all_rows_valid:
        return
    model_coverage: dict[tuple[str, str], set] = defaultdict(set)
    for name, run, _rel in valid_records:
        model_coverage[(name, run["model"])].add(run["fixture"])
    full_models = {k for k, cov in model_coverage.items() if fixtures <= cov}
    common_count = sum(
        1 for name, run, _rel in valid_records if (name, run["model"]) in full_models
    )
    extra_count = len(valid_records) - common_count
    expected = {
        "vendors": len(vendor_names),
        "models": len({run["model"] for _name, run, _rel in valid_records}),
        "common_benchmark_runs": common_count,
        "extra_model_runs": extra_count,
        "total_runs": len(run_records),
    }
    totals = m.get("totals")
    if not isinstance(totals, dict):
        bad.append("MATRIX totals is not an object")
        return
    labels = {
        "vendors": "VENDOR_COUNT",
        "models": "MODEL_COUNT",
        "common_benchmark_runs": "COMMON_COUNT",
        "extra_model_runs": "EXTRA_COUNT",
        "total_runs": "TOTAL_COUNT",
    }
    for key, want in expected.items():
        have = totals.get(key)
        if have != want:
            extra = ""
            if key == "common_benchmark_runs":
                extra = (
                    f" (expected grid {len(vendor_names)}x{len(fixtures)}="
                    f"{len(vendor_names) * len(fixtures)}, recomputed {common_count})"
                )
            bad.append(f"MATRIX {labels[key]} {have!r} != {want}{extra}")


def check_reconciliation(
    repo: Path = REPO,
    reconciliation: Path = RECONCILIATION,
    targets: list[str] | None = None,
) -> list[str]:
    """核对 FIX-10 对账账本：旧哈希=归档原件（或显式隐私撤回）、新哈希=当前文件、31 变更无遗漏。

    对显式隐私撤回条目：
    - 必须同时满足 privacy_withheld is True、original_bytes_available is False、reason 非空；
    - archived_original 不得以文件、目录或 symlink 形式出现；
    - 不得有任何受管当前文件（targets，默认 TARGETS）的 SHA-256 等于其旧原件摘要；
    - 脱敏后的当前副本仍必须是普通文件且哈希等于 new_sha256/当前清单，不使用旧哈希代替。
    `redaction_*` 类别的条目必须保持 privacy_withheld=true，不能用去掉隐私标记、重新登记为
    普通历史原件的方式把 raw 放回当前树。
    """
    if not reconciliation.is_file():
        return [f"RECONCILIATION absent: {reconciliation} (every legacy hash change needs an archived original)"]
    try:
        data = json.loads(reconciliation.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [f"RECONCILIATION unreadable: {exc}"]
    if not isinstance(data, dict):
        return ["RECONCILIATION root is not an object"]
    bad: list[str] = []
    withheld_entries: list[dict] = []

    legacy = data.get("legacy_manifest")
    if not isinstance(legacy, dict):
        return ["RECONCILIATION legacy_manifest missing"]
    legacy_rel = legacy.get("path")
    legacy_manifest = repo / legacy_rel if _safe_rel(legacy_rel) else None
    if legacy_manifest is None or not str(legacy_rel).startswith(_ARCHIVE_RAW_PREFIX):
        return ["RECONCILIATION legacy_manifest.path must be inside evidence/archive/"]
    if not legacy_manifest.is_file():
        return [f"RECONCILIATION legacy manifest missing: {legacy_rel}"]
    if _HEX64.fullmatch(str(legacy.get("sha256", ""))) and sha256(legacy_manifest) != legacy["sha256"]:
        bad.append("RECONCILIATION LEGACY_MANIFEST_SHA_MISMATCH")
    legacy_checksums, _legacy_rels, legacy_issues = parse_manifest(legacy_manifest)
    bad.extend(f"RECONCILIATION LEGACY_{x}" for x in legacy_issues if x != "MANIFEST_ABSENT")

    entries = data.get("entries")
    if not isinstance(entries, list):
        bad.append("RECONCILIATION entries missing/not-a-list")
        entries = []
    elif not entries:
        bad.append("RECONCILIATION entries empty")
    index: dict[str, dict] = {}
    for i, entry in enumerate(entries):
        label = f"entries[{i}]"
        if not isinstance(entry, dict):
            bad.append(f"RECONCILIATION INVALID_ENTRY {label}")
            continue
        rel = entry.get("path")
        if not _safe_rel(rel):
            bad.append(f"RECONCILIATION INVALID_PATH {label}")
            continue
        if rel in index:
            bad.append(f"RECONCILIATION DUPLICATE_ENTRY {rel}")
            continue
        index[rel] = entry
        for key in ("old_sha256", "new_sha256", "archived_original", "anchor_commit", "category", "explanation"):
            if not isinstance(entry.get(key), str) or not entry[key].strip():
                bad.append(f"RECONCILIATION MISSING_FIELD {rel} {key}")
        old = entry.get("old_sha256")
        new = entry.get("new_sha256")
        if rel not in legacy_checksums:
            bad.append(f"RECONCILIATION ENTRY_NOT_IN_LEGACY {rel}")
        elif old != legacy_checksums[rel]:
            bad.append(f"RECONCILIATION OLD_SHA_NOT_LEGACY {rel}")
        current = repo / rel
        if not current.is_file():
            bad.append(f"RECONCILIATION CURRENT_MISSING {rel}")
        elif isinstance(new, str) and sha256(current) != new:
            bad.append(f"RECONCILIATION NEW_SHA_MISMATCH {rel}")
        withheld = entry.get("privacy_withheld", False)
        if not isinstance(withheld, bool):
            bad.append(f"RECONCILIATION PRIVACY_FLAG_INVALID {rel} privacy_withheld")
            withheld = False
        requires_withheld = isinstance(entry.get("category"), str) and entry["category"].startswith("redaction_")
        if requires_withheld and not withheld:
            bad.append(f"RECONCILIATION PRIVACY_WITHHELD_REQUIRED {rel}")
        available = entry.get("original_bytes_available")
        if "original_bytes_available" in entry and not isinstance(available, bool):
            bad.append(f"RECONCILIATION PRIVACY_FLAG_INVALID {rel} original_bytes_available")
        if withheld:
            if available is not False:
                bad.append(f"RECONCILIATION PRIVACY_FLAG_INVALID {rel} original_bytes_available")
            reason = entry.get("privacy_reason")
            if not isinstance(reason, str) or not reason.strip():
                bad.append(f"RECONCILIATION PRIVACY_REASON_MISSING {rel}")
            else:
                withheld_entries.append(entry)
        elif available is False:
            bad.append(f"RECONCILIATION PRIVACY_FLAG_INVALID {rel} original_bytes_available")
        archived = entry.get("archived_original")
        if not isinstance(archived, str) or not _safe_rel(archived) or not archived.startswith(_ARCHIVE_RAW_PREFIX):
            bad.append(f"RECONCILIATION ORIGINAL_OUTSIDE_ARCHIVE {rel}")
        else:
            ap = repo / archived
            present = ap.exists() or ap.is_symlink()
            if withheld:
                # 显式隐私撤回：原始字节不应存在；即使意外存在且哈希仍正确也必须失败。
                if present:
                    bad.append(f"RECONCILIATION PRIVACY_WITHHELD_BUT_PRESENT {rel} -> {archived}")
                    if ap.is_file() and isinstance(old, str) and sha256(ap) != old:
                        bad.append(f"RECONCILIATION ORIGINAL_SHA_MISMATCH {rel}")
            elif not ap.is_file():
                bad.append(f"RECONCILIATION MISSING_ORIGINAL {rel} -> {archived}")
            elif isinstance(old, str) and sha256(ap) != old:
                bad.append(f"RECONCILIATION ORIGINAL_SHA_MISMATCH {rel}")
        anchor = entry.get("anchor_commit", "")
        if not isinstance(anchor, str) or not _HEX40.fullmatch(anchor):
            bad.append(f"RECONCILIATION BAD_ANCHOR {rel}")

    # 旧清单之后的显式修复单独入账，不混入 v0.2.2 的 31 项历史对账计数。
    # 每项必须同时给出：旧/新摘要、仍在档的旧字节（位于 evidence/archive/）、
    # 当前文件、合法锚点与修复原因。唯一允许的类别前缀是 repair_。
    repairs = data.get("subsequent_repairs", [])
    repair_index: dict[str, dict] = {}
    if not isinstance(repairs, list):
        bad.append("RECONCILIATION subsequent_repairs not-a-list")
        repairs = []
    for i, entry in enumerate(repairs):
        label = f"subsequent_repairs[{i}]"
        if not isinstance(entry, dict):
            bad.append(f"RECONCILIATION INVALID_REPAIR_ENTRY {label}")
            continue
        rel = entry.get("path")
        category = entry.get("category")
        if not _safe_rel(rel):
            bad.append(f"RECONCILIATION INVALID_REPAIR_PATH {label}")
            continue
        if rel in index or rel in repair_index:
            bad.append(f"RECONCILIATION DUPLICATE_REPAIR_ENTRY {rel}")
            continue
        repair_index[rel] = entry
        if not isinstance(category, str) or not category.startswith("repair_"):
            bad.append(f"RECONCILIATION REPAIR_CATEGORY_INVALID {rel}")
        for key in ("old_sha256", "new_sha256", "archived_original", "anchor_commit", "category", "explanation"):
            if not isinstance(entry.get(key), str) or not entry[key].strip():
                bad.append(f"RECONCILIATION REPAIR_MISSING_FIELD {rel} {key}")
        old = entry.get("old_sha256")
        new = entry.get("new_sha256")
        if not isinstance(old, str) or not _HEX64.fullmatch(old) or not isinstance(new, str) or not _HEX64.fullmatch(new):
            bad.append(f"RECONCILIATION REPAIR_BAD_SHA {rel}")
        elif old == new:
            bad.append(f"RECONCILIATION REPAIR_NO_CHANGE {rel}")
        current = repo / rel
        if not current.is_file():
            bad.append(f"RECONCILIATION REPAIR_CURRENT_MISSING {rel}")
        elif isinstance(new, str) and sha256(current) != new:
            bad.append(f"RECONCILIATION REPAIR_NEW_SHA_MISMATCH {rel}")
        archived = entry.get("archived_original")
        if not isinstance(archived, str) or not _safe_rel(archived) or not archived.startswith(_ARCHIVE_RAW_PREFIX):
            bad.append(f"RECONCILIATION REPAIR_ORIGINAL_OUTSIDE_ARCHIVE {rel}")
        else:
            ap = repo / archived
            if not ap.is_file() or ap.is_symlink():
                bad.append(f"RECONCILIATION REPAIR_MISSING_ORIGINAL {rel} -> {archived}")
            elif isinstance(old, str) and sha256(ap) != old:
                bad.append(f"RECONCILIATION REPAIR_ORIGINAL_SHA_MISMATCH {rel}")
        if isinstance(entry.get("anchor_commit"), str) and not _HEX40.fullmatch(entry["anchor_commit"]):
            bad.append(f"RECONCILIATION REPAIR_BAD_ANCHOR {rel}")

    # 以归档旧清单为基线：任何现存旧受管文件若已变化，必须逐项入账。
    covered = set(index) | set(repair_index)
    for rel, old in sorted(legacy_checksums.items()):
        p = repo / rel
        if not p.is_file():
            if rel not in covered:
                bad.append(f"RECONCILIATION UNDOCUMENTED_MISSING {rel}")
            continue
        if sha256(p) != old and rel not in covered:
            bad.append(f"RECONCILIATION UNDOCUMENTED_CHANGE {rel}")

    # 根路径出现检查之外，再按旧原件摘要扫描受管当前树：把 raw 改名/移到受管目录的另一路径
    # 同样失败。这里只保存摘要和归档位置，不读取或恢复旧历史字节。
    by_digest = {
        entry["old_sha256"]: entry
        for entry in withheld_entries
        if isinstance(entry.get("old_sha256"), str) and _HEX64.fullmatch(entry["old_sha256"])
    }
    if by_digest:
        for managed in iter_files(repo, targets):
            managed_rel = managed.relative_to(repo).as_posix()
            try:
                digest = sha256(managed)
            except OSError as exc:
                bad.append(f"RECONCILIATION PRIVACY_SCAN_UNREADABLE {managed_rel}: {exc}")
                continue
            entry = by_digest.get(digest)
            if entry is not None:
                bad.append(
                    f"RECONCILIATION PRIVACY_ORIGINAL_BYTES_PRESENT {entry['path']} -> {managed_rel}"
                )
    return bad


def _pending_manifest_changes(
    old_checksums: dict[str, str], desired: dict[str, str], entries: list[dict] | None
) -> list[str]:
    by_path = {
        e.get("path"): e for e in (entries or []) if isinstance(e, dict) and isinstance(e.get("path"), str)
    }
    by_archived = {
        e.get("archived_original"): e
        for e in (entries or [])
        if isinstance(e, dict) and isinstance(e.get("archived_original"), str)
    }
    issues: list[str] = []
    for rel in sorted(set(old_checksums) | set(desired)):
        old = old_checksums.get(rel)
        new = desired.get(rel)
        if old == new or old is None:
            continue  # 新登记文件不是掩盖旧哈希
        entry = by_path.get(rel)
        if new is None and entry is None:
            # 清单移除项指向账本条目的 archived_original（历史 raw 路径），不是当前 docs 路径。
            entry = by_archived.get(rel)
        if entry is None:
            issues.append(f"UNDOCUMENTED_CHANGE {rel} (archive old bytes and add evidence/reconciliation.json entry before --write)")
            continue
        if entry.get("old_sha256") != old:
            issues.append(f"RECONCILIATION_OLD_SHA_MISMATCH {rel}")
        if new is None:
            # 唯一允许的清单移除：显式隐私撤回条目所指的历史原件，且旧 digest 正是账本旧锚。
            # check_reconciliation/write_manifest 已先验证该路径实际不存在、标志/原因齐全。
            if (
                entry.get("privacy_withheld") is True
                and entry.get("original_bytes_available") is False
                and isinstance(entry.get("privacy_reason"), str)
                and bool(entry["privacy_reason"].strip())
                and entry.get("archived_original") == rel
                and entry.get("old_sha256") == old
            ):
                continue
            issues.append(f"DELETION_NOT_SUPPORTED {rel} (keep evidence; do not silently drop tracked files)")
        elif entry.get("new_sha256") != new:
            issues.append(f"RECONCILIATION_NEW_SHA_MISMATCH {rel}")
    return issues


def write_manifest(
    repo: Path = REPO, manifest: Path = MANIFEST, targets: list[str] | None = None,
    reconciliation: Path | None = None,
) -> int:
    if reconciliation is None:
        reconciliation = repo / "evidence" / "reconciliation.json"
    files = list(iter_files(repo, targets))
    rels = [f.relative_to(repo).as_posix() for f in files]
    dups = detect_duplicate_paths(rels)
    if dups:
        print("\n".join(dups))
        return 1
    desired = {rel: sha256(f) for f, rel in zip(files, rels)}
    if manifest.is_file():
        old_checksums, _old_rels, old_issues = parse_manifest(manifest)
        if old_issues:
            print("\n".join(old_issues))
            return 1
        gate = check_reconciliation(repo, reconciliation, targets)
        try:
            rec = json.loads(reconciliation.read_text(encoding="utf-8"))
            entries = rec.get("entries") if isinstance(rec, dict) else None
            repairs = rec.get("subsequent_repairs", []) if isinstance(rec, dict) else None
        except Exception:  # noqa: BLE001
            entries = None
            repairs = None
        accounted = (entries + repairs) if isinstance(entries, list) and isinstance(repairs, list) else None
        gate.extend(_pending_manifest_changes(old_checksums, desired, accounted))
        if gate:
            print("\n".join(gate))
            return 1
    manifest.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{desired[rel]}  {rel}" for rel in rels]
    tmp = manifest.with_suffix(manifest.suffix + ".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(manifest)
    raw = sum(1 for r in rels if not is_regenerable(r))
    print(f"wrote {manifest} ({len(lines)} files; raw={raw} regenerable={len(lines) - raw}; reconciliation checked)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    if args.write:
        return write_manifest()

    if not MANIFEST.is_file():
        print("checksums manifest absent; run --write first")
        return 2
    bad = evaluate(REPO, MANIFEST)
    checksums: dict[str, str] = {}
    if not any(issue.startswith("MANIFEST_UNREADABLE") for issue in bad):
        checksums, _rels, _issues = parse_manifest(MANIFEST)
    check_matrix(checksums, bad)
    bad.extend(check_reconciliation())
    if bad:
        print("\n".join(dict.fromkeys(bad)))
        return 1
    print(f"evidence integrity OK ({len(checksums)} files; compat matrix coverage/rows verified; reconciliation OK)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
