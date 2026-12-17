#!/usr/bin/env python3
"""Machine-readable license/provenance ledger and hard gate (v0.2.2 §4).

Standard-library only; Python 3.10+; Linux/Windows compatible.

Commands
--------
Default / ``--all-tree``:
    Scan every tracked and untracked-but-not-ignored file in the current tree,
    verify the ledger, approved MIT roots, explicit first-party roots, legacy
    unlicensed hashes and same-origin fingerprints.  Exit 0 only on PASS.

``--write-audit``:
    Explicitly refresh ``evidence/license_fixture_audit.json``: recompute file
    manifests, hashes and ``unresolved_content`` from the live tree.  It never
    invents or auto-adds approvals.  New roots require an explicit flag:
        --write-audit --approve-mit-root tests/fixtures/<name>
        --write-audit --approve-first-party-root tests/fixtures/<name> \
                      --first-party-basis "why this is project-original"
        --write-audit --revoke-root tests/fixtures/<old-name>
    Unrelated untracked/ignored files (e.g. __pycache__) are not part of the
    audited tree.

``--release-zips [ARTIFACT ...]``:
    Also verify release artifacts.  Without positional arguments, discover
    ``dist/*.whl``, ``dist/*.tar.gz``, ``dist/*.tgz``, ``dist/*.zip`` and
    unpacked ``dist/EPRJ3-Doctor-Studio-Windows*`` directories.  Explicit
    positional arguments may be wheel/zip/tar(.gz/.tgz/.bz2/.xz) files or
    unpacked directories.  Archives are hashed, extracted to a temporary
    directory (never modified) and rescanned with the same policy.  Finding
    no artifact is a failure.

``--json`` prints the machine-readable result.  ``--ledger``, ``--blocklist``
and ``--root`` exist for tests and alternate checkouts.

Authority
---------
* ``evidence/license_legacy_blocklist.json`` is the static record of the old
  easyeda/eprj3-format@211ebee... example (13 files) recovered from the
  historical v0.2.0 tag.  This script never rewrites it.
* ``approved_roots`` in the ledger are third-party MIT fixtures backed by a
  verified NOTICE/license full text and a pinned per-file SHA256 manifest.
* ``first_party_roots`` are explicit project-owned original/synthetic fixtures
  (project MIT), also pinned per-file.  They are not listed in
  ``approved_roots``.
* A listed ``unresolved_content`` item that is still present fails the gate;
  unlisted legacy hashes / same-origin modifications also fail.  A stale
  ledger must be refreshed explicitly.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

SCHEMA_VERSION = "eprj3-doctor.license-fixture-audit/v1"
BLOCKLIST_SCHEMA_VERSION = "eprj3-doctor.license-legacy-blocklist/v1"
SOURCE_SNAPSHOT = "easyeda/eprj3-format@211ebee8cb269a7c7b05950e4f9f1d443b293859"
SOURCE_LICENSE = "NO_LICENSE_DECLARED"
LEDGER_REL = "evidence/license_fixture_audit.json"
BLOCKLIST_REL = "evidence/license_legacy_blocklist.json"

# Project-design artifacts that can carry copied/modified EDA project bytes.
PROJECT_SUFFIXES = {".eprj3", ".epcb2", ".esch2", ".epan2", ".ecfg", ".evar"}
PROJECT_BASENAMES = {"eprj3-intro.md"}
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
TOKEN_RE = re.compile(rb"(?<![0-9A-Fa-f])[0-9A-Fa-f]{16,32}(?![0-9A-Fa-f])")
HEX_LETTER_RE = re.compile(rb"[a-f]")
GLOB_CHARS = set("*?[]{}")
IGNORED_DIR_NAMES = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
IGNORED_FILE_SUFFIXES = {".pyc", ".pyo"}
WINDOWS_UNPACKED_PREFIX = "EPRJ3-Doctor-Studio-Windows"
APPROVAL_KIND_MIT = "explicit-reviewed-license"
APPROVAL_KIND_FIRST_PARTY = "explicit-first-party-declaration"

VALID_MATCH = {"identical", "modified_same_origin"}
VALID_ORIGINS = {"upstream-mit", "mit-fixture-derived"}


class AuditError(Exception):
    """Operational/refusal error for --write-audit or unreadable inputs."""


# ---------------------------------------------------------------------------
# Primitive helpers
# ---------------------------------------------------------------------------

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_safe_rel(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    if "\\" in value or value.startswith("/") or re.match(r"^[A-Za-z]:", value):
        return False
    parts = value.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return False
    return True


def _is_safe_root(value: Any) -> bool:
    """An explicit direct child path: tests/fixtures/<name> (no globs)."""
    if not _is_safe_rel(value):
        return False
    if any(ch in GLOB_CHARS for ch in value):
        return False
    parts = value.split("/")
    return len(parts) == 3 and parts[0] == "tests" and parts[1] == "fixtures"


def _is_project_artifact(rel: str) -> bool:
    p = PurePosixPath(rel)
    return p.suffix.lower() in PROJECT_SUFFIXES or p.name.lower() in PROJECT_BASENAMES


def _path_under(rel: str, root: str) -> bool:
    return rel.startswith(root + "/")


def _read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8", errors="replace")


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise AuditError(f"file not found: {path}") from exc
    except Exception as exc:  # noqa: BLE001
        raise AuditError(f"invalid JSON in {path}: {exc}") from exc


def dump_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# File enumeration
# ---------------------------------------------------------------------------

def list_tree_files(root: Path, *, archive: bool = False) -> list[str]:
    """Tracked + untracked non-ignored files (git), or a filesystem walk.

    Archive/external trees have no trustworthy git index; walk every file.
    Temporary synthetic repositories without git use a conservative fallback
    ignoring only VCS/cache artifacts.  Returns sorted POSIX-style relpaths.
    """
    root = root.resolve()
    if not archive and (root / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                capture_output=True,
                check=False,
            )
            if proc.returncode == 0:
                raw = proc.stdout.decode("utf-8", errors="surrogateescape")
                out: list[str] = []
                for rel in raw.split("\0"):
                    if not rel or not _is_safe_rel(rel):
                        continue
                    if (root / rel).is_file():
                        out.append(rel)
                return sorted(set(out))
        except OSError:
            pass
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        if archive:
            dirnames[:] = sorted(d for d in dirnames if d != ".git")
        else:
            dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIR_NAMES)
        for name in sorted(filenames):
            p = Path(dirpath) / name
            if not p.is_file() or p.is_symlink():
                continue
            if not archive and p.suffix.lower() in IGNORED_FILE_SUFFIXES:
                continue
            rel = p.relative_to(root).as_posix()
            if _is_safe_rel(rel):
                out.append(rel)
    return sorted(set(out))


# ---------------------------------------------------------------------------
# License evidence
# ---------------------------------------------------------------------------

def check_mit_evidence(text: str) -> tuple[bool, str]:
    """Accept full MIT license text (current NOTICE.md has no SPDX line).

    An SPDX line is honored when present, but must be MIT; a conflicting SPDX
    line fails even if other text happens to contain MIT phrases.
    """
    normalized = " ".join(text.split())
    required = (
        "MIT License",
        "Permission is hereby granted, free of charge",
        'THE SOFTWARE IS PROVIDED "AS IS"',
        "WITHOUT WARRANTY OF ANY KIND",
    )
    full_mit = all(marker in normalized for marker in required)
    spdx_lines = re.findall(r"(?im)^\s*SPDX-License-Identifier:\s*([^\s]+)\s*$", text)
    if spdx_lines and not any(v.upper().startswith("MIT") for v in spdx_lines):
        return False, f"conflicting SPDX-License-Identifier: {spdx_lines!r}"
    if spdx_lines and any(v.upper() not in {"MIT", "MIT-0"} for v in spdx_lines):
        return False, f"non-MIT SPDX-License-Identifier: {spdx_lines!r}"
    if not full_mit:
        return False, "full MIT license text not found"
    return True, "MIT full text present" + (" (+ SPDX MIT)" if spdx_lines else "")


def parse_notice_hash_claims(text: str) -> list[tuple[str, str]]:
    """Parse markdown table rows: | `relative/path` ... | `64-hex-sha` |."""
    claims: list[tuple[str, str]] = []
    for line in text.splitlines():
        if "|" not in line or "`" not in line:
            continue
        m = re.search(r"`([^`]+)`[^|\n]*\|\s*`([0-9a-fA-F]{64})`", line)
        if not m:
            continue
        rel, digest = m.group(1).strip(), m.group(2).lower()
        if _is_safe_rel(rel):
            claims.append((rel, digest))
    return claims


def _notice_candidate(root_path: Path, files_under_root: dict[str, str]) -> str | None:
    preferred = ("NOTICE.md", "NOTICE", "LICENSE", "LICENSE.md", "LICENSE.txt")
    by_lower = {rel.lower(): rel for rel in files_under_root}
    for name in preferred:
        if name.lower() in by_lower:
            return by_lower[name.lower()]
    return None


def _detect_upstream(text: str) -> dict[str, str]:
    info: dict[str, str] = {}
    if "linxi27667/agent-eda-flow" in text or "agent-eda-flow" in text or "linxi27667" in text:
        info["upstream_project"] = "linxi27667/agent-eda-flow"
        info["upstream_url"] = "https://github.com/linxi27667/agent-eda-flow"
    m = re.search(r"(?im)(?:revision|修订|commit)[^0-9a-f]{0,24}([0-9a-f]{40})", text)
    if m:
        info["upstream_revision"] = m.group(1)
    else:
        m = re.search(r"\b(fb441236815e7c0d1c26ed79307064250c25a8cc)\b", text)
        if m:
            info["upstream_revision"] = m.group(1)
    return info


def _detect_derived_from(root_rel: str, text: str) -> str:
    own = PurePosixPath(root_rel).name
    hits = [m for m in re.findall(r"tests/fixtures/([A-Za-z0-9._-]+)", text) if m != own]
    # Prefer a repo MIT fixture explicitly named in the notice.
    for name in ("typec-breath-led", "mit-example"):
        if name in hits:
            return f"tests/fixtures/{name}"
    return ""


def _looks_first_party(text: str) -> bool:
    low = text.lower()
    markers = ("first-party", "original synthesis", "原创合成", "原创最小", "project-owned original")
    return any(m in low for m in markers)


def make_approval_from_notice(root_rel: str, root_path: Path, hashes: dict[str, str]) -> dict:
    files_under = {rel[len(root_rel) + 1:]: h for rel, h in hashes.items() if _path_under(rel, root_rel)}
    if not files_under:
        raise AuditError(f"cannot approve empty/missing root: {root_rel}")
    base = root_path / root_rel
    notice = _notice_candidate(base, files_under)
    if not notice:
        raise AuditError(f"{root_rel}: NOTICE/LICENSE with MIT text not found")
    text = _read_text(base / notice)
    ok, msg = check_mit_evidence(text)
    if not ok:
        raise AuditError(f"{root_rel}: license evidence rejected: {msg}")
    if _looks_first_party(text):
        raise AuditError(f"{root_rel}: notice declares original first-party synthesis; use --approve-first-party-root")
    derived_from = _detect_derived_from(root_rel, text)
    upstream = _detect_upstream(text)
    if not derived_from and not (upstream.get("upstream_project") and upstream.get("upstream_revision")):
        raise AuditError(f"{root_rel}: notice lacks identifiable MIT upstream source/revision")
    if not upstream.get("upstream_project") or not upstream.get("upstream_revision"):
        raise AuditError(f"{root_rel}: notice lacks identifiable MIT upstream project/revision")
    claims = parse_notice_hash_claims(text)
    for rel, digest in claims:
        if rel not in files_under:
            raise AuditError(f"{root_rel}: NOTICE hash claim references missing file: {rel}")
        if files_under[rel] != digest:
            raise AuditError(f"{root_rel}: NOTICE hash claim mismatch for {rel}")
    entry: dict[str, Any] = {
        "root": root_rel,
        "spdx": "MIT",
        "approval": APPROVAL_KIND_MIT,
        "notice": notice,
        "origin": "mit-fixture-derived" if derived_from else "upstream-mit",
    }
    entry.update(upstream)
    if derived_from:
        entry["derived_from"] = derived_from
    entry["files"] = dict(sorted(files_under.items()))
    return entry


def make_first_party_entry(
    root_rel: str, root_path: Path, hashes: dict[str, str], basis: str, repo_root: Path | None = None
) -> dict:
    files_under = {rel[len(root_rel) + 1:]: h for rel, h in hashes.items() if _path_under(rel, root_rel)}
    if not files_under:
        raise AuditError(f"cannot approve empty/missing first-party root: {root_rel}")
    base = root_path / root_rel
    notice = _notice_candidate(base, files_under)
    entry: dict[str, Any] = {
        "root": root_rel,
        "spdx": "MIT",
        "approval": APPROVAL_KIND_FIRST_PARTY,
        "license_source": "LICENSE",
    }
    reason = basis.strip()
    if notice:
        text = _read_text(base / notice)
        ok, msg = check_mit_evidence(text)
        if not ok:
            raise AuditError(f"{root_rel}: first-party notice rejected: {msg}")
        if re.search(r"linxi27667|agent-eda-flow", text, re.IGNORECASE):
            raise AuditError(f"{root_rel}: notice names upstream third-party author; use --approve-mit-root")
        if not _looks_first_party(text) and not reason:
            raise AuditError(f"{root_rel}: first-party notice does not declare original synthesis; pass --first-party-basis")
        for rel, digest in parse_notice_hash_claims(text):
            if rel not in files_under:
                raise AuditError(f"{root_rel}: NOTICE hash claim references missing file: {rel}")
            if files_under[rel] != digest:
                raise AuditError(f"{root_rel}: NOTICE hash claim mismatch for {rel}")
        entry["notice"] = notice
        entry["license_source"] = notice
        if not reason:
            reason = "project-owned original synthetic fixture; project MIT (see NOTICE.md)"
    else:
        if not reason:
            raise AuditError(f"{root_rel}: no NOTICE.md; pass explicit --first-party-basis for original project-owned fixture")
        if repo_root is not None:
            license_base = repo_root
        elif len(root_path.parents) > 2:
            license_base = root_path.parents[2]
        else:
            license_base = root_path
        license_path = license_base / "LICENSE"
        if not license_path.is_file():
            raise AuditError(f"{root_rel}: no NOTICE.md and repository LICENSE missing")
        ok, msg = check_mit_evidence(_read_text(license_path))
        if not ok:
            raise AuditError(f"{root_rel}: repository LICENSE is not MIT: {msg}")
    entry["basis"] = reason
    entry["files"] = dict(sorted(files_under.items()))
    return entry


# ---------------------------------------------------------------------------
# Blocklist / ledger validation
# ---------------------------------------------------------------------------

def load_blocklist(path: Path) -> tuple[dict, str]:
    data = load_json(path)
    actual_sha = sha256_file(path)
    if data.get("schema_version") != BLOCKLIST_SCHEMA_VERSION:
        raise AuditError(f"unsupported blocklist schema: {data.get('schema_version')!r}")
    if data.get("source_snapshot") != SOURCE_SNAPSHOT or data.get("source_license") != SOURCE_LICENSE:
        raise AuditError("blocklist source_snapshot/source_license mismatch")
    files = data.get("files")
    if not isinstance(files, list) or not files:
        raise AuditError("blocklist.files must be a non-empty list")
    seen = set()
    for item in files:
        if not isinstance(item, dict) or not _is_safe_rel(item.get("path")) or not HEX64_RE.match(str(item.get("sha256", ""))):
            raise AuditError(f"invalid blocklist file entry: {item!r}")
        if item["sha256"] in seen:
            raise AuditError("duplicate blocklist sha256")
        seen.add(item["sha256"])
    tokens = data.get("origin_fingerprint_tokens", [])
    if not isinstance(tokens, list) or any(not isinstance(t, str) or not re.fullmatch(r"[0-9a-f]{16,32}", t) for t in tokens):
        raise AuditError("invalid blocklist.origin_fingerprint_tokens")
    return data, actual_sha


def validate_ledger_declarations(ledger: dict, blocklist_sha: str) -> tuple[list[dict], dict]:
    """Validate structure/approval semantics (not current-tree hashes)."""
    v: list[dict] = []

    def bad(code: str, detail: str, path: str = "") -> None:
        v.append({"code": code, "path": path, "detail": detail})

    if not isinstance(ledger, dict):
        bad("ledger_invalid", "ledger root must be an object")
        return v, {"approvals": {}, "first_party": {}}
    if ledger.get("schema_version") != SCHEMA_VERSION:
        bad("ledger_schema", f"unsupported schema_version {ledger.get('schema_version')!r}")
    if ledger.get("source_snapshot") != SOURCE_SNAPSHOT:
        bad("ledger_source_snapshot", f"must be {SOURCE_SNAPSHOT!r}")
    if ledger.get("source_license") != SOURCE_LICENSE:
        bad("ledger_source_license", f"must be {SOURCE_LICENSE!r}")
    lb = ledger.get("legacy_blocklist")
    if not isinstance(lb, dict) or lb.get("path") != BLOCKLIST_REL:
        bad("ledger_blocklist_path", f"legacy_blocklist.path must be {BLOCKLIST_REL!r}")
    elif lb.get("sha256") != blocklist_sha:
        bad("ledger_blocklist_hash", "legacy blocklist sha256 pin mismatch; static blocklist must not be silently rewritten")

    approved_roots = ledger.get("approved_roots")
    if not isinstance(approved_roots, list) or any(not isinstance(x, str) for x in approved_roots):
        bad("approved_roots_invalid", "approved_roots must be a list of explicit paths")
        approved_roots = []
    if len(set(approved_roots)) != len(approved_roots):
        bad("approved_roots_duplicate", "duplicate approved_roots entries")
    for r in approved_roots:
        if not _is_safe_root(r):
            bad("approved_root_not_explicit", "approved root must be explicit tests/fixtures/<name> without wildcards", str(r))

    approvals: dict[str, dict] = {}
    raw_approvals = ledger.get("approvals")
    if not isinstance(raw_approvals, list):
        bad("approvals_invalid", "approvals must be a list")
        raw_approvals = []
    for e in raw_approvals:
        if not isinstance(e, dict):
            bad("approval_invalid", "approval entry must be an object")
            continue
        root = e.get("root")
        if not _is_safe_root(root):
            bad("approval_root_not_explicit", "approval root must be explicit tests/fixtures/<name> without wildcards", str(root))
            continue
        if root in approvals:
            bad("approval_duplicate", "duplicate approval root", root)
            continue
        if e.get("spdx") != "MIT" or e.get("approval") != APPROVAL_KIND_MIT:
            bad("approval_semantics", f"requires spdx=MIT and approval={APPROVAL_KIND_MIT}", root)
        notice = e.get("notice")
        if not _is_safe_rel(notice):
            bad("approval_notice_invalid", "notice must be an explicit relative file inside the root", root)
        if e.get("origin") not in VALID_ORIGINS:
            bad("approval_origin", f"origin must be one of {sorted(VALID_ORIGINS)}", root)
        if e.get("origin") == "mit-fixture-derived" and not _is_safe_root(e.get("derived_from")):
            bad("approval_derived_from", "mit-fixture-derived approval requires derived_from=tests/fixtures/<name>", root)
        files = e.get("files")
        if not isinstance(files, dict) or not files:
            bad("approval_files_invalid", "files manifest must be a non-empty object", root)
        else:
            for rel, digest in files.items():
                if not _is_safe_rel(rel) or not HEX64_RE.match(str(digest)):
                    bad("approval_file_entry_invalid", f"invalid manifest entry {rel!r}", root)
        approvals[root] = e

    forbidden_globs_in_roots = [r for r in approved_roots if isinstance(r, str) and any(ch in GLOB_CHARS for ch in r)]
    if forbidden_globs_in_roots:
        bad("approved_root_glob", f"wildcard roots are not explicit approvals: {forbidden_globs_in_roots}")

    first: dict[str, dict] = {}
    raw_first = ledger.get("first_party_roots")
    if not isinstance(raw_first, list):
        bad("first_party_roots_invalid", "first_party_roots must be a list")
        raw_first = []
    for e in raw_first:
        if not isinstance(e, dict):
            bad("first_party_entry_invalid", "first-party entry must be an object")
            continue
        root = e.get("root")
        if not _is_safe_root(root):
            bad("first_party_root_not_explicit", "first-party root must be explicit tests/fixtures/<name> without wildcards", str(root))
            continue
        if root in first:
            bad("first_party_duplicate", "duplicate first-party root", root)
            continue
        if root in approvals:
            bad("root_category_conflict", "root cannot be both approved third-party MIT and first-party", root)
        if e.get("spdx") != "MIT" or e.get("approval") != APPROVAL_KIND_FIRST_PARTY:
            bad("first_party_semantics", f"requires spdx=MIT (project-owned) and approval={APPROVAL_KIND_FIRST_PARTY}", root)
        if not isinstance(e.get("basis"), str) or not e.get("basis", "").strip():
            bad("first_party_basis", "explicit non-empty basis required", root)
        if e.get("license_source") not in {"LICENSE", "NOTICE.md", "NOTICE", "LICENSE.md", "LICENSE.txt"}:
            bad("first_party_license_source", "license_source must be LICENSE or a NOTICE file", root)
        if "notice" in e and not _is_safe_rel(e.get("notice")):
            bad("first_party_notice_invalid", "notice must be a safe relative path", root)
        files = e.get("files")
        if not isinstance(files, dict) or not files:
            bad("first_party_files_invalid", "files manifest must be a non-empty object", root)
        else:
            for rel, digest in files.items():
                if not _is_safe_rel(rel) or not HEX64_RE.match(str(digest)):
                    bad("first_party_file_entry_invalid", f"invalid manifest entry {rel!r}", root)
        first[root] = e

    if set(approved_roots) != set(approvals):
        missing = sorted(set(approvals) - set(approved_roots))
        extra = sorted(set(approved_roots) - set(approvals))
        bad("approved_roots_mismatch", f"approved_roots must exactly equal approvals roots; missing={missing} extra={extra}")

    unresolved = ledger.get("unresolved_content")
    if not isinstance(unresolved, list):
        bad("unresolved_invalid", "unresolved_content must be a list")
        unresolved = []
    seen_paths = set()
    for item in unresolved:
        if not isinstance(item, dict) or not {"path", "sha256", "match"}.issubset(item):
            bad("unresolved_entry_invalid", f"entry needs path/sha256/match: {item!r}")
            continue
        p = item.get("path")
        if not _is_safe_rel(p) or not HEX64_RE.match(str(item.get("sha256", ""))) or item.get("match") not in VALID_MATCH:
            bad("unresolved_entry_invalid", f"invalid unresolved entry: {item!r}")
            continue
        if p in seen_paths:
            bad("unresolved_duplicate", "duplicate unresolved path", p)
        seen_paths.add(p)
    return v, {"approvals": approvals, "first_party": first}


# ---------------------------------------------------------------------------
# Live inventory
# ---------------------------------------------------------------------------

def compute_inventory(root: Path, blocklist: dict, *, archive: bool = False) -> dict:
    root = root.resolve()
    files = list_tree_files(root, archive=archive)
    hashes: dict[str, str] = {}
    for rel in files:
        hashes[rel] = sha256_file(root / rel)
    legacy_by_hash = {str(f["sha256"]): f for f in blocklist["files"]}
    origin_tokens = {t.encode("ascii") for t in blocklist.get("origin_fingerprint_tokens", [])}

    index_dirs: set[str] = set()
    for rel in files:
        p = PurePosixPath(rel)
        if p.suffix.lower() == ".eprj3" or p.name.lower() in PROJECT_BASENAMES:
            parent = str(p.parent)
            if parent != ".":
                index_dirs.add(parent)

    def project_root_for(rel: str) -> str | None:
        parts = PurePosixPath(rel).parts
        for i in range(len(parts) - 1, 0, -1):
            d = "/".join(parts[:i])
            name = parts[i - 1]
            if name == "project" or name.endswith("-project"):
                return d
        for i in range(len(parts) - 1, 0, -1):
            d = "/".join(parts[:i])
            if d in index_dirs:
                return d
        return None

    project_root_cache = {rel: project_root_for(rel) for rel in files}
    contaminated: set[str] = set()
    for rel in files:
        if hashes[rel] in legacy_by_hash:
            pr = project_root_cache[rel]
            if pr:
                contaminated.add(pr)

    unresolved: list[dict] = []
    for rel in files:
        h = hashes[rel]
        if h in legacy_by_hash:
            unresolved.append({"path": rel, "sha256": h, "match": "identical"})
            continue
        if not _is_project_artifact(rel):
            continue
        pr = project_root_cache[rel]
        modified = bool(pr and pr in contaminated)
        if not modified and origin_tokens:
            data = (root / rel).read_bytes()
            for match in TOKEN_RE.findall(data):
                low = match.lower()
                if HEX_LETTER_RE.search(low) and low in origin_tokens:
                    modified = True
                    break
        if modified:
            unresolved.append({"path": rel, "sha256": h, "match": "modified_same_origin"})
    unresolved.sort(key=lambda e: e["path"])
    return {
        "root": root,
        "files": files,
        "hashes": hashes,
        "legacy_by_hash": legacy_by_hash,
        "unresolved": unresolved,
        "contaminated_project_roots": sorted(contaminated),
    }


def _unresolved_group(rel: str) -> str:
    parts = rel.split("/")
    if rel.startswith("tests/fixtures/") and len(parts) >= 3:
        return "/".join(parts[:3])
    if len(parts) >= 3 and (parts[2] == "before-project" or parts[2] == "after-project"):
        return "/".join(parts[:3])
    return "/".join(parts[:-1])


def _group_unresolved(unresolved: list[dict]) -> list[dict]:
    groups: dict[str, dict[str, int]] = {}
    for e in unresolved:
        key = _unresolved_group(e["path"])
        g = groups.setdefault(key, {"identical": 0, "modified_same_origin": 0})
        g[e["match"]] += 1
    return [
        {"root": k, "identical": groups[k]["identical"], "modified_same_origin": groups[k]["modified_same_origin"]}
        for k in sorted(groups)
    ]


# ---------------------------------------------------------------------------
# Ledger validation against an inventory (tree or archive)
# ---------------------------------------------------------------------------

def validate_inventory(
    ledger: dict,
    blocklist: dict,
    blocklist_sha: str,
    inv: dict,
    *,
    mode: str,
) -> list[dict]:
    v, decl = validate_ledger_declarations(ledger, blocklist_sha)
    approvals: dict[str, dict] = decl["approvals"]
    first: dict[str, dict] = decl["first_party"]
    declared = set(approvals) | set(first)
    root = inv["root"]
    files: list[str] = inv["files"]
    file_set = set(files)
    hashes: dict[str, str] = inv["hashes"]
    unresolved: list[dict] = inv["unresolved"]
    comp_map = {e["path"]: e for e in unresolved}

    def bad(code: str, path: str, detail: str) -> None:
        v.append({"code": code, "path": path, "detail": detail})

    # -- unresolved / legacy / same-origin content -------------------------
    for e in unresolved:
        if e["match"] == "identical":
            old = inv["legacy_by_hash"].get(e["sha256"], {}).get("path", "?")
            bad("legacy_unlicensed_hash", e["path"], f"sha256 byte-identical to old unlicensed file {old}")
        else:
            bad("unresolved_modified_same_origin", e["path"], "unapproved same-origin modification detected")

    ledger_unresolved: dict[str, dict] = {}
    if isinstance(ledger.get("unresolved_content"), list):
        for item in ledger["unresolved_content"]:
            if isinstance(item, dict) and isinstance(item.get("path"), str):
                ledger_unresolved[item["path"]] = item
    if mode == "tree":
        for p, item in sorted(ledger_unresolved.items()):
            if p in file_set:
                bad("listed_unresolved_present", p, f"ledger lists unresolved {item.get('match')} content; file is still present")
                comp = comp_map.get(p)
                if comp and (comp["sha256"] != item.get("sha256") or comp["match"] != item.get("match")):
                    bad("ledger_unresolved_mismatch", p, "ledger sha256/match differs from live scan")
            else:
                bad("ledger_unresolved_stale", p, "ledger lists unresolved content no longer present in tree; refresh with --write-audit")
        for p, comp in sorted(comp_map.items()):
            if p not in ledger_unresolved:
                bad("unlisted_unresolved", p, f"live {comp['match']} content is not recorded in unresolved_content")
    else:
        for p in sorted(comp_map):
            bad("unresolved_in_release_artifact", p, f"release artifact contains {comp_map[p]['match']} legacy-derived project content")
        for p in sorted(ledger_unresolved):
            if p in file_set and p not in comp_map:
                bad("listed_unresolved_in_release_artifact", p, "release artifact contains a path listed as unresolved in the ledger")

    # -- every fixture directory must be explicitly declared ----------------
    fixture_dirs: set[str] = set()
    for rel in files:
        parts = rel.split("/")
        if len(parts) >= 4 and parts[0] == "tests" and parts[1] == "fixtures":
            fixture_dirs.add("/".join(parts[:3]))
        elif len(parts) == 3 and parts[0] == "tests" and parts[1] == "fixtures" and _is_project_artifact(rel):
            bad("unapproved_fixture_file", rel, "project artifact directly under tests/fixtures is not in a declared root")
    for fr in sorted(fixture_dirs):
        if fr not in declared:
            bad("unapproved_fixture_directory", fr, "directory is not an explicit approved MIT or first-party root")

    # -- approved MIT roots: manifest + NOTICE license evidence -------------
    for root_rel, e in sorted(approvals.items()):
        present = [rel for rel in files if _path_under(rel, root_rel)]
        present_keys = {rel[len(root_rel) + 1:]: hashes[rel] for rel in present}
        manifest: dict[str, str] = e.get("files", {}) if isinstance(e.get("files"), dict) else {}
        if mode == "tree":
            if not present:
                bad("approved_root_missing", root_rel, "approved root absent from tree; refresh/revoke explicitly")
            else:
                for key in sorted(manifest):
                    if key not in present_keys:
                        bad("approved_root_file_missing", f"{root_rel}/{key}", "manifest file missing")
                    elif present_keys[key] != manifest[key]:
                        bad("approved_root_file_modified", f"{root_rel}/{key}", "sha256 does not match approved manifest")
                for key in sorted(present_keys):
                    if key not in manifest:
                        bad("approved_root_unexpected_file", f"{root_rel}/{key}", "file is not in approved manifest")
        elif present:
            for key, digest in sorted(present_keys.items()):
                if key not in manifest:
                    bad("approved_root_unexpected_file", f"{root_rel}/{key}", "archive file is not in approved manifest")
                elif digest != manifest[key]:
                    bad("approved_root_file_modified", f"{root_rel}/{key}", "sha256 does not match approved manifest")
        notice_rel = f"{root_rel}/{e.get('notice', 'NOTICE.md')}"
        check_license = (mode == "tree" and bool(present)) or (mode == "archive" and bool(present))
        if check_license:
            if notice_rel not in file_set:
                bad("missing_license_notice", notice_rel, "approved MIT root is present without its NOTICE/license evidence")
            else:
                text = _read_text(root / notice_rel)
                ok, msg = check_mit_evidence(text)
                if not ok:
                    bad("missing_mit_license_evidence", notice_rel, msg)
                for claim_rel, claim_sha in parse_notice_hash_claims(text):
                    crel = f"{root_rel}/{claim_rel}"
                    if crel in file_set:
                        if hashes[crel] != claim_sha:
                            bad("notice_hash_claim_mismatch", crel, "NOTICE SHA256 claim does not match actual file")
                    elif mode == "tree":
                        bad("notice_hash_claim_missing", crel, "NOTICE SHA256 claim references missing file")

    # -- first-party roots: manifest + optional project MIT notice ----------
    for root_rel, e in sorted(first.items()):
        present = [rel for rel in files if _path_under(rel, root_rel)]
        present_keys = {rel[len(root_rel) + 1:]: hashes[rel] for rel in present}
        manifest = e.get("files", {}) if isinstance(e.get("files"), dict) else {}
        if mode == "tree":
            if not present:
                bad("first_party_root_missing", root_rel, "declared first-party root absent from tree; refresh/revoke explicitly")
            else:
                for key in sorted(manifest):
                    if key not in present_keys:
                        bad("first_party_file_missing", f"{root_rel}/{key}", "manifest file missing")
                    elif present_keys[key] != manifest[key]:
                        bad("first_party_file_modified", f"{root_rel}/{key}", "sha256 does not match first-party manifest")
                for key in sorted(present_keys):
                    if key not in manifest:
                        bad("first_party_unexpected_file", f"{root_rel}/{key}", "file is not in first-party manifest")
        elif present:
            for key, digest in sorted(present_keys.items()):
                if key not in manifest:
                    bad("first_party_unexpected_file", f"{root_rel}/{key}", "archive file is not in first-party manifest")
                elif digest != manifest[key]:
                    bad("first_party_file_modified", f"{root_rel}/{key}", "sha256 does not match first-party manifest")
        notice_name = e.get("notice")
        if notice_name:
            notice_rel = f"{root_rel}/{notice_name}"
            if mode == "tree" or present:
                if notice_rel not in file_set:
                    bad("missing_first_party_notice", notice_rel, "declared first-party NOTICE is missing")
                else:
                    text = _read_text(root / notice_rel)
                    ok, msg = check_mit_evidence(text)
                    if not ok:
                        bad("missing_mit_license_evidence", notice_rel, msg)
                    for claim_rel, claim_sha in parse_notice_hash_claims(text):
                        crel = f"{root_rel}/{claim_rel}"
                        if crel in file_set:
                            if hashes[crel] != claim_sha:
                                bad("notice_hash_claim_mismatch", crel, "NOTICE SHA256 claim does not match actual file")
                        elif mode == "tree":
                            bad("notice_hash_claim_missing", crel, "NOTICE SHA256 claim references missing file")
    return v


def validate_tree(root: Path, ledger: dict, blocklist: dict, blocklist_sha: str) -> tuple[list[dict], dict]:
    inv = compute_inventory(root, blocklist)
    return validate_inventory(ledger, blocklist, blocklist_sha, inv, mode="tree"), inv


# ---------------------------------------------------------------------------
# Explicit ledger refresh
# ---------------------------------------------------------------------------

def _new_ledger_skeleton() -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_by": "scripts/verify_provenance.py --write-audit",
        "source_snapshot": SOURCE_SNAPSHOT,
        "source_license": SOURCE_LICENSE,
        "legacy_blocklist": {"path": BLOCKLIST_REL, "sha256": ""},
        "approved_roots": [],
        "approvals": [],
        "first_party_roots": [],
        "unresolved_content": [],
        "scan_summary": {},
    }


def write_audit(
    root: Path,
    ledger_path: Path,
    blocklist_path: Path,
    *,
    approve_mit: list[str],
    approve_first_party: list[str],
    first_party_basis: str,
    revoke: list[str],
) -> dict:
    root = root.resolve()
    ledger_path = ledger_path.resolve()
    blocklist, blocklist_sha = load_blocklist(blocklist_path.resolve())
    if ledger_path.is_file():
        ledger = load_json(ledger_path)
        existing_errors, _ = validate_ledger_declarations(ledger, blocklist_sha)
        if existing_errors:
            first_errors = "; ".join(f"{e['code']}:{e['detail']}" for e in existing_errors[:5])
            raise AuditError(f"existing ledger is structurally invalid; refusing to rewrite: {first_errors}")
    else:
        ledger = _new_ledger_skeleton()

    inv = compute_inventory(root, blocklist)
    hashes: dict[str, str] = inv["hashes"]
    files = set(inv["files"])

    # Normalize declared roots from existing ledger.
    approvals: dict[str, dict] = {e["root"]: dict(e) for e in ledger.get("approvals", [])}
    first: dict[str, dict] = {e["root"]: dict(e) for e in ledger.get("first_party_roots", [])}
    for r in revoke:
        if not _is_safe_root(r):
            raise AuditError(f"--revoke-root requires explicit tests/fixtures/<name>: {r!r}")
        approvals.pop(r, None)
        first.pop(r, None)

    for r in approve_mit:
        if not _is_safe_root(r):
            raise AuditError(f"--approve-mit-root requires explicit tests/fixtures/<name> (no wildcards): {r!r}")
        if not any(_path_under(f, r) for f in files):
            raise AuditError(f"cannot approve missing/empty root: {r}")
        approvals[r] = make_approval_from_notice(r, root, hashes)
        first.pop(r, None)
    for r in approve_first_party:
        if not _is_safe_root(r):
            raise AuditError(f"--approve-first-party-root requires explicit tests/fixtures/<name> (no wildcards): {r!r}")
        if not any(_path_under(f, r) for f in files):
            raise AuditError(f"cannot approve missing/empty first-party root: {r}")
        first[r] = make_first_party_entry(r, root, hashes, first_party_basis, repo_root=root)
        approvals.pop(r, None)

    # Refresh manifests of existing declarations; never silently approve new roots.
    refreshed_approvals: list[dict] = []
    for r, e in approvals.items():
        files_under = {rel[len(r) + 1:]: hashes[rel] for rel in inv["files"] if _path_under(rel, r)}
        if not files_under:
            raise AuditError(f"declared approved root is missing/empty in tree: {r}; use --revoke-root after review")
        refreshed = dict(e)
        # Re-validate notice evidence and hash claims from the live tree.
        live = make_approval_from_notice(r, root, hashes)
        # Preserve explicit source metadata already recorded when detection is ambiguous;
        # but notice evidence + manifest are always rechecked.
        for key in ("origin", "derived_from", "upstream_project", "upstream_url", "upstream_revision", "notice"):
            if live.get(key) is not None:
                refreshed[key] = live[key]
            elif key in refreshed and key in ("derived_from",):
                refreshed.pop(key, None)
        refreshed["files"] = dict(sorted(files_under.items()))
        refreshed_approvals.append(refreshed)
    refreshed_first: list[dict] = []
    for r, e in first.items():
        files_under = {rel[len(r) + 1:]: hashes[rel] for rel in inv["files"] if _path_under(rel, r)}
        if not files_under:
            raise AuditError(f"declared first-party root is missing/empty in tree: {r}; use --revoke-root after review")
        live = make_first_party_entry(r, root, hashes, str(e.get("basis", "")), repo_root=root)
        refreshed = dict(e)
        for key in ("spdx", "approval", "license_source", "notice", "basis"):
            if live.get(key) is not None:
                refreshed[key] = live[key]
        if "notice" not in live:
            refreshed.pop("notice", None)
        refreshed["files"] = dict(sorted(files_under.items()))
        refreshed_first.append(refreshed)

    declared_roots = {e["root"] for e in refreshed_approvals} | {e["root"] for e in refreshed_first}
    # Never write an approval over identified legacy-derived content.
    overlap = [e["path"] for e in inv["unresolved"] if any(_path_under(e["path"], r) for r in declared_roots)]
    if overlap:
        raise AuditError("refusing to write: declared root contains legacy-derived/unresolved content: " + ", ".join(overlap[:8]))

    computed = inv["unresolved"]
    fixture_dirs: set[str] = set()
    for rel in inv["files"]:
        parts = rel.split("/")
        if len(parts) >= 4 and parts[0] == "tests" and parts[1] == "fixtures":
            fixture_dirs.add("/".join(parts[:3]))
    groups = _group_unresolved(computed)
    ledger = {
        "schema_version": SCHEMA_VERSION,
        "generated_by": "scripts/verify_provenance.py --write-audit",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_snapshot": SOURCE_SNAPSHOT,
        "source_license": SOURCE_LICENSE,
        "legacy_blocklist": {"path": BLOCKLIST_REL, "sha256": blocklist_sha},
        "approved_roots": [e["root"] for e in refreshed_approvals],
        "approvals": refreshed_approvals,
        "first_party_roots": refreshed_first,
        "unresolved_content": computed,
        "scan_summary": {
            "files_scanned": len(inv["files"]),
            "legacy_blocklist_entries": len(blocklist["files"]),
            "approved_root_count": len(refreshed_approvals),
            "first_party_root_count": len(refreshed_first),
            "unresolved_total": len(computed),
            "unresolved_identical": sum(1 for e in computed if e["match"] == "identical"),
            "unresolved_modified_same_origin": sum(1 for e in computed if e["match"] == "modified_same_origin"),
            "unresolved_group_count": len(groups),
            "unresolved_groups": groups,
            "fixture_dirs_not_declared": sorted(fixture_dirs - declared_roots),
        },
    }
    dump_json(ledger_path, ledger)
    return {
        "ledger": str(ledger_path),
        "files_scanned": len(inv["files"]),
        "unresolved_total": len(computed),
        "unresolved_identical": sum(1 for e in computed if e["match"] == "identical"),
        "unresolved_modified_same_origin": sum(1 for e in computed if e["match"] == "modified_same_origin"),
        "unresolved_group_count": len(groups),
        "approved_roots": [e["root"] for e in refreshed_approvals],
        "first_party_roots": [e["root"] for e in refreshed_first],
        "fixture_dirs_not_declared": sorted(fixture_dirs - declared_roots),
    }


# ---------------------------------------------------------------------------
# Release archives
# ---------------------------------------------------------------------------

def _safe_archive_name(name: str) -> str | None:
    name = name.replace("\\", "/")
    while name.startswith("./"):
        name = name[2:]
    if not name or name.endswith("/"):
        return None
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        raise AuditError(f"unsafe absolute archive member: {name!r}")
    p = PurePosixPath(name)
    if ".." in p.parts or any(part in ("", ".") for part in p.parts):
        raise AuditError(f"unsafe archive member path: {name!r}")
    return p.as_posix()


def _extract_zip(path: Path, dest: Path) -> None:
    seen: set[str] = set()
    with zipfile.ZipFile(path) as zf:
        for info in zf.infolist():
            rel = _safe_archive_name(info.filename)
            if rel is None:
                continue
            key = rel.casefold()
            if key in seen:
                raise AuditError(f"duplicate archive member (possible shadowed payload): {rel}")
            seen.add(key)
            if info.is_dir():
                continue
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)


def _extract_tar(path: Path, dest: Path) -> None:
    seen: set[str] = set()
    with tarfile.open(path, "r:*") as tf:
        for member in tf.getmembers():
            rel = _safe_archive_name(member.name)
            if rel is None:
                if member.isdir():
                    continue
                continue
            # Real PEP 517 sdists commonly materialize directory entries before
            # their files. They carry no payload; skip them after validating the
            # path, but never extract links, devices or other special members.
            if member.isdir():
                continue
            if not member.isfile():
                raise AuditError(f"unsafe non-regular tar member: {member.name!r}")
            key = rel.casefold()
            if key in seen:
                raise AuditError(f"duplicate archive member (possible shadowed payload): {rel}")
            seen.add(key)
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(member)
            if src is None:
                raise AuditError(f"cannot read tar member: {member.name!r}")
            with src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)


def _unwrap_single_dir(base: Path) -> Path:
    entries = list(base.iterdir())
    dirs = [e for e in entries if e.is_dir()]
    files = [e for e in entries if e.is_file()]
    if len(dirs) == 1 and not files:
        # A wrapper directory such as ``eprj3-doctor-0.2.2/`` or the Windows
        # COLLECT directory is unwrapped.  Do not unwrap a legitimate top-level
        # ``tests/`` / ``src/`` directory of a package that only contains it.
        known_top = {"tests", "src", "docs", "scripts", "evidence", "extensions", "packaging", "dist", "build"}
        if dirs[0].name not in known_top:
            return dirs[0]
    return base


def discover_release_artifacts(root: Path) -> list[Path]:
    root = root.resolve()
    found: list[Path] = []
    dist = root / "dist"
    if dist.is_dir():
        for pattern in ("*.whl", "*.tar.gz", "*.tgz", "*.zip"):
            found.extend(p for p in dist.glob(pattern) if p.is_file())
        for p in dist.iterdir():
            if p.is_dir() and p.name.startswith(WINDOWS_UNPACKED_PREFIX):
                found.append(p)
    return sorted({p.resolve() for p in found}, key=lambda p: p.as_posix())


def scan_release_artifact(
    artifact: Path, root: Path, ledger: dict, blocklist: dict, blocklist_sha: str
) -> tuple[dict, list[dict]]:
    artifact = artifact.resolve() if artifact.is_absolute() else (Path.cwd() / artifact).resolve()
    meta: dict[str, Any] = {"path": str(artifact), "exists": artifact.exists()}
    violations: list[dict] = []
    if not artifact.exists():
        violations.append({"code": "release_artifact_missing", "path": str(artifact), "detail": "artifact path does not exist"})
        return meta, violations
    if artifact.is_dir():
        meta["kind"] = "unpacked-directory"
        meta["sha256"] = None
        meta["size"] = None
        scan_root = _unwrap_single_dir(artifact)
        inv = compute_inventory(scan_root, blocklist, archive=True)
        meta["files_scanned"] = len(inv["files"])
        violations.extend(validate_inventory(ledger, blocklist, blocklist_sha, inv, mode="archive"))
        return meta, violations
    if not artifact.is_file():
        violations.append({"code": "release_artifact_unsupported", "path": str(artifact), "detail": "not a regular file or directory"})
        return meta, violations
    meta["sha256"] = sha256_file(artifact)
    meta["size"] = artifact.stat().st_size
    suffix = artifact.name.lower()
    with tempfile.TemporaryDirectory(prefix="eprj3-provenance-") as td:
        temp = Path(td)
        try:
            if suffix.endswith(".whl") or suffix.endswith(".zip") or zipfile.is_zipfile(artifact):
                meta["kind"] = "zip/wheel"
                _extract_zip(artifact, temp)
            elif suffix.endswith((".tar.gz", ".tgz", ".tar", ".tar.bz2", ".tar.xz", ".txz")) or tarfile.is_tarfile(artifact):
                meta["kind"] = "tar"
                _extract_tar(artifact, temp)
            else:
                violations.append({"code": "release_artifact_unsupported", "path": str(artifact), "detail": "unsupported archive format"})
                return meta, violations
        except (AuditError, zipfile.BadZipFile, tarfile.TarError, OSError) as exc:
            violations.append({"code": "release_artifact_unreadable", "path": str(artifact), "detail": str(exc)})
            return meta, violations
        scan_root = _unwrap_single_dir(temp)
        inv = compute_inventory(scan_root, blocklist, archive=True)
        meta["files_scanned"] = len(inv["files"])
        violations.extend(validate_inventory(ledger, blocklist, blocklist_sha, inv, mode="archive"))
    return meta, violations


# ---------------------------------------------------------------------------
# Reporting / CLI
# ---------------------------------------------------------------------------

def _print_result(
    *, files_scanned: int, inv: dict | None, ledger: dict | None, violations: list[dict],
    artifacts: list[dict], json_mode: bool, max_print: int = 40
) -> int:
    ledger_summary = {}
    if isinstance(ledger, dict) and isinstance(ledger.get("scan_summary"), dict):
        ledger_summary = ledger["scan_summary"]
    payload = {
        "files_scanned": files_scanned,
        "unresolved_total": len(inv["unresolved"]) if inv else None,
        "unresolved_identical": sum(1 for e in inv["unresolved"] if e["match"] == "identical") if inv else None,
        "unresolved_modified_same_origin": sum(1 for e in inv["unresolved"] if e["match"] == "modified_same_origin") if inv else None,
        "approved_root_count": len(ledger.get("approved_roots", [])) if isinstance(ledger, dict) else 0,
        "first_party_root_count": len(ledger.get("first_party_roots", [])) if isinstance(ledger, dict) and isinstance(ledger.get("first_party_roots"), list) else 0,
        "ledger_scan_summary": ledger_summary,
        "artifacts": artifacts,
        "violations": violations,
        "result": "PASS" if not violations else "FAIL",
    }
    if json_mode:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if not violations else 1
    if inv:
        print(
            f"[PROVENANCE] files_scanned={files_scanned} unresolved={payload['unresolved_total']} "
            f"identical={payload['unresolved_identical']} modified_same_origin={payload['unresolved_modified_same_origin']} "
            f"approved_roots={payload['approved_root_count']} first_party_roots={payload['first_party_root_count']}",
            flush=True,
        )
    for a in artifacts:
        print(
            f"[ARTIFACT] {a.get('path')} kind={a.get('kind')} size={a.get('size')} sha256={a.get('sha256')} "
            f"files_scanned={a.get('files_scanned')}",
            flush=True,
        )
    for item in violations[:max_print]:
        print(f"[FAIL] {item['code']} {item.get('path', '')} — {item.get('detail', '')}", flush=True)
    if len(violations) > max_print:
        print(f"[FAIL] ... (+{len(violations) - max_print} more violations)", flush=True)
    print(f"[PROVENANCE] RESULT: {'PASS' if not violations else 'FAIL'} violations={len(violations)}", flush=True)
    return 0 if not violations else 1


def _resolve_root_and_paths(args: argparse.Namespace) -> tuple[Path, Path, Path]:
    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    ledger_path = Path(args.ledger).resolve() if args.ledger else (root / LEDGER_REL)
    blocklist_path = Path(args.blocklist).resolve() if args.blocklist else (root / BLOCKLIST_REL)
    return root, ledger_path, blocklist_path


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default="", help="repository root (default: this script's repository)")
    ap.add_argument("--ledger", default="", help="ledger path (default: <root>/evidence/license_fixture_audit.json)")
    ap.add_argument("--blocklist", default="", help="static legacy blocklist JSON (default: <root>/evidence/license_legacy_blocklist.json)")
    ap.add_argument("--all-tree", action="store_true", help="scan the full tracked + untracked-nonignored tree (also the default)")
    ap.add_argument("--write-audit", action="store_true", help="explicitly refresh the ledger (does not auto-add approvals)")
    ap.add_argument("--approve-mit-root", action="append", default=[], metavar="ROOT", help="explicitly approve a third-party MIT fixture root (requires --write-audit)")
    ap.add_argument("--approve-first-party-root", action="append", default=[], metavar="ROOT", help="explicitly declare an original project-owned MIT fixture root (requires --write-audit)")
    ap.add_argument("--first-party-basis", default="", help="explicit rationale for newly approved first-party roots in this --write-audit run")
    ap.add_argument("--revoke-root", action="append", default=[], metavar="ROOT", help="explicitly revoke a declared root (requires --write-audit)")
    ap.add_argument("--release-zips", action="store_true", help="also hash, extract to temp, and rescan release artifacts")
    ap.add_argument("--json", action="store_true", help="machine-readable JSON output")
    ap.add_argument("artifacts", nargs="*", help="release artifacts (wheel/zip/tar.gz or unpacked directories) for --release-zips")
    args = ap.parse_args(argv)

    approval_flags_used = bool(args.approve_mit_root or args.approve_first_party_root or args.revoke_root or args.first_party_basis)
    if approval_flags_used and not args.write_audit:
        ap.error("approval/revoke flags require --write-audit (explicit refresh)")
    if args.artifacts and not args.release_zips:
        ap.error("release artifact arguments require --release-zips")
    root, ledger_path, blocklist_path = _resolve_root_and_paths(args)

    if args.write_audit:
        try:
            result = write_audit(
                root,
                ledger_path,
                blocklist_path,
                approve_mit=args.approve_mit_root,
                approve_first_party=args.approve_first_party_root,
                first_party_basis=args.first_party_basis,
                revoke=args.revoke_root,
            )
        except AuditError as exc:
            print(f"[WRITE-FAIL] {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(
                f"[WRITE] {result['ledger']} files_scanned={result['files_scanned']} "
                f"unresolved={result['unresolved_total']} (identical={result['unresolved_identical']}, "
                f"modified_same_origin={result['unresolved_modified_same_origin']}, groups={result['unresolved_group_count']}) "
                f"approved_roots={len(result['approved_roots'])} first_party_roots={len(result['first_party_roots'])}",
                flush=True,
            )
            if result["fixture_dirs_not_declared"]:
                print(f"[WARN] undeclared fixture dirs remain: {result['fixture_dirs_not_declared']}", flush=True)
        return 0

    try:
        ledger = load_json(ledger_path)
        blocklist, blocklist_sha = load_blocklist(blocklist_path)
    except AuditError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 2

    violations, inv = validate_tree(root, ledger, blocklist, blocklist_sha)
    artifacts_meta: list[dict] = []
    if args.release_zips:
        targets = [Path(a) for a in args.artifacts] if args.artifacts else discover_release_artifacts(root)
        if not targets:
            violations.append({
                "code": "no_release_artifacts",
                "path": str(root / "dist"),
                "detail": "no release artifacts discovered; pass explicit wheel/zip/tar.gz/unpacked paths",
            })
        for target in targets:
            meta, av = scan_release_artifact(target, root, ledger, blocklist, blocklist_sha)
            artifacts_meta.append(meta)
            violations.extend(av)
    return _print_result(
        files_scanned=len(inv["files"]),
        inv=inv,
        ledger=ledger,
        violations=violations,
        artifacts=artifacts_meta,
        json_mode=args.json,
    )


if __name__ == "__main__":
    raise SystemExit(main())
