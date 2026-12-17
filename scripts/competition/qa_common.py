# -*- coding: utf-8 -*-
"""Project FINAL 竞赛发行质量门 — 共享基础设施（仅 Python 标准库）。

状态语义（绝不把 SKIP / NOT_RUN / INCONCLUSIVE / BLOCKED 混入 PASS）：
    PASS         真实执行且断言全部成立
    FAIL         真实执行且断言失败（含未处理异常）
    SKIP         环境缺失（如无 Node.js），未执行
    NOT_RUN      前置产物未就位 / 未选择该组，未执行
    INCONCLUSIVE 执行了但无法裁决（GUI-only、需人工、证据不足）
    BLOCKED      门禁/政策阻断（核心可靠性门禁未开等）

退出码：0 = 无 FAIL 且必需组无 BLOCKED；1 = 存在 FAIL；2 = 必需组 BLOCKED
或 final-candidate 阶段被门禁拒绝；3 = 用法/环境错误。
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import platform
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

STATUSES = ("PASS", "FAIL", "SKIP", "NOT_RUN", "INCONCLUSIVE", "BLOCKED")

RC3_COMMIT = "027030790f47238a6ea4ee0c93398bfb267fe8b6"
RC3_SRC_TREE = "799e7b03f987052ca19a9c63fa86daef99050c6a"
CANDIDATE_ID = "competition-candidate-1"
EXPECTED_VERSION = "0.1.0"
EXPECTED_EXTENSION_VERSION = "0.3.1"
FROZEN_HASHES = {
    "rc3-win5-zip": "67b9e1e8f0b0480ca663c0019c6f8b2cbd25fd65fcc685ac78d39b351afe96ba",
    "eext-v0.3.1": "762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39",
    "real-v2.1-zip": "ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137",
}
# 登记的预集成 ZIP（绝不混入最终附件集）。
PRE_INTEGRATION_ZIP_SHA256 = "b7885a99379636ecfd748bfffadaccb603a9b878fbefc1b85b477200ab8109a1"
PRE_INTEGRATION_ZIP_NAME = "EPRJ3-Doctor-Studio-Windows-x64-PRE-INTEGRATION.zip"
GROUPS = ("offline", "integration", "windows", "extension", "real", "documentation", "release-artifacts")
REQUIRED_PRE_INTEGRATION = ("offline", "integration", "documentation")
REQUIRED_FINAL_CANDIDATE = GROUPS

# 与 lab/integration/compute_fingerprint.py 完全一致的指纹算法（统一口径）。
EXCLUDE_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build",
                ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".vscode"}
EXCLUDE_FILES = {"_build_info.json", "BUILD_MANIFEST.json", "SOURCE_FINGERPRINT.json", "SHA256SUMS.txt"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".log"}
PRODUCT_ROOTS = ["src", "templates", "packaging/windows", "extensions/lceda"]
PRODUCT_FILES = ["pyproject.toml", "LICENSE", "THIRD_PARTY_NOTICES.md", ".gitattributes"]
BUILD_EXTRA_ROOTS = ["scripts", ".github", "docs/final"]
BUILD_EXTRA_FILES = ["README.md", "ACCEPTANCE.md", ".gitignore"]
SAMPLE_ROOTS = ["tests"]

# 整合阶段允许出现未提交改动的范围（OWNERSHIP.md 所有权映射）。
ALLOWED_CHANGE_PREFIXES = (
    "README.md", "docs/final/", "docs/project-real/", "packaging/windows/",
    "scripts/windows/", "scripts/competition/", "extensions/lceda/", "tests/competition/",
)
ALLOWED_CHANGE_FILES = {
    "src/eprj3_doctor/studio.py",
    "src/eprj3_doctor/html_design_report.py",
    "src/eprj3_doctor/studio_static/app.js",
    "src/eprj3_doctor/cli.py",
    "scripts/verify_competition_release.py",
}
# 共享层三文件允许内容变化（Win5 字节）；cli.py 最小中文错误提示修复（授权，
# 退出码/判定逻辑零改动，由 C1/C2 重跑验证）；其余 src 变化必须经仲裁。
D1_SHARED_FILES = {
    "src/eprj3_doctor/studio.py",
    "src/eprj3_doctor/html_design_report.py",
    "src/eprj3_doctor/studio_static/app.js",
}
D25_AUTHORIZED_FILES = {"src/eprj3_doctor/cli.py"}

DEVPATH_PATTERNS = [
    ("dev-path-dshwork", re.compile(r"D:[\\/]dshwork", re.IGNORECASE)),
    ("dev-path-cusers", re.compile(r"C:[\\/]Users[\\/]", re.IGNORECASE)),
]
# 公开文档中性化口径：内部角色名/决定编号/内部验收对话/内部过程词不得进入公开文档。
ROLE_PATTERNS = [
    ("internal-role-lead", re.compile(r"\bLead\b")),
    ("internal-role-agent", re.compile(r"\bAgent\s?[1-7]\b")),
    ("internal-role-swarm", re.compile(r"\b(win-integration|eda-extension|product-docs|real-evidence|model-matrix|first-run-review|release-qa)\b")),
    ("internal-decision-number", re.compile(r"\bD(?:[1-9]|[12]\d|3[01])\b")),
    ("internal-principal", re.compile(r"\b(YG|GPT)\b")),
    ("internal-process-word", re.compile(r"恢复执行提示词|蜂群|小代码酱|Little Code Sauce")),
]
SECRET_PATTERNS = [
    ("openai-style-key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\b(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("literal-password-assign", re.compile(r"(?i)(password|passwd|api_key|apikey)\s*[=:]\s*['\"][^'\"]{8,}['\"]")),
]
GENERATED_DIR_NAMES = {"node_modules", ".venv", "venv", "dist", "build", "__pycache__",
                       ".pytest_cache", ".mypy_cache", ".ruff_cache"}
GENERATED_FILE_SUFFIXES = {".whl", ".exe", ".eext", ".pyc", ".egg-info"}


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def read_json(p: Path | str):
    """读 JSON 文件，兼容 lab 内 PowerShell 写出的 UTF-8 BOM（协调提示）。"""
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


# 扩展洁净度跟进：扩展公开洁净度跟进范围（脱敏/证据迁移进行中）。
# 该范围内扫到的开发机路径/断链记"已知跟进中"→ INCONCLUSIVE，不永久 FAIL，也不提前 PASS。
KNOWN_FOLLOWUP_PREFIXES = ("docs/final/extension/",)


def is_known_followup(relpath: str) -> bool:
    return relpath.replace("\\", "/").startswith(KNOWN_FOLLOWUP_PREFIXES)


def gate_approved(gate: dict) -> bool:
    """核心门禁是否批准合入（APPROVED / APPROVED_FOR_INTEGRATION + 批准指纹）。"""
    return (gate.get("status") in ("APPROVED", "APPROVED_FOR_INTEGRATION")
            and bool(gate.get("approved_fingerprint")))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_tree(root: Path, *, exclude_dirs: set[str] | None = None) -> dict[str, str]:
    """目录内全部文件的相对路径→SHA256（原始字节）。排除缓存目录。"""
    ex = EXCLUDE_DIRS if exclude_dirs is None else exclude_dirs
    out: dict[str, str] = {}
    if not root.exists():
        return out
    stack = [root]
    while stack:
        d = stack.pop()
        for child in sorted(d.iterdir()):
            if child.is_dir():
                if child.name not in ex:
                    stack.append(child)
            elif child.is_file():
                out[child.relative_to(root).as_posix()] = sha256_file(child)
    return dict(sorted(out.items()))


def fingerprint_walk(repo: Path, roots: list[str], files: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for root in roots:
        base = repo / root
        if not base.exists():
            continue
        candidates: list[Path] = []
        if base.is_file():
            candidates = [base]
        else:
            stack = [base]
            while stack:
                d = stack.pop()
                for child in sorted(d.iterdir()):
                    if child.is_dir():
                        if child.name not in EXCLUDE_DIRS:
                            stack.append(child)
                    elif child.is_file():
                        candidates.append(child)
        for p in candidates:
            if p.name in EXCLUDE_FILES or p.suffix.lower() in EXCLUDE_SUFFIXES:
                continue
            rel = p.relative_to(repo).as_posix()
            out[rel] = {"sha256": sha256_file(p), "size": p.stat().st_size}
    for rel in files:
        p = repo / rel
        if p.is_file() and p.name not in EXCLUDE_FILES:
            out[rel] = {"sha256": sha256_file(p), "size": p.stat().st_size}
    return dict(sorted(out.items()))


def fingerprint_aggregate(files: dict[str, dict]) -> str:
    h = hashlib.sha256()
    for rel, meta in sorted(files.items()):
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(meta["sha256"].encode("ascii"))
        h.update(b"\n")
    return h.hexdigest()


def product_fingerprint(repo: Path) -> tuple[str, dict[str, dict]]:
    files = fingerprint_walk(repo, PRODUCT_ROOTS, PRODUCT_FILES)
    return fingerprint_aggregate(files), files


def recompute_assertion_counts(runs: list[dict], group: str | None = None) -> dict:
    """从 runs[].assertions[].status 独立重算断言计数（PASS/FAIL/INCONCLUSIVE/ERROR/SKIP）。"""
    counts = {"total": 0, "pass": 0, "fail": 0, "inconclusive": 0, "error": 0, "skip": 0}
    for r in runs:
        if group is not None and r.get("group") != group:
            continue
        for a in r.get("assertions", []):
            s = (a.get("status") or "").lower()
            counts["total"] += 1
            if s in counts:
                counts[s] += 1
    return counts


def clean_env(*, drop_pythonpath: bool = True, extra: dict | None = None,
              minimal_path: bool = False) -> dict:
    """隔离子进程环境：清空 PYTHONPATH、禁 user-site、强制 UTF-8。

    minimal_path=True 时 PATH 仅保留 System32（本机最小 PATH 模拟，
    不等于干净 Windows 实证——见 ENVIRONMENT_BOUNDARIES.md）。
    """
    env = dict(os.environ)
    if drop_pythonpath:
        env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    for k in list(env):
        if k.startswith("EPRJ3_"):
            env.pop(k, None)
    if minimal_path:
        sysroot = env.get("SYSTEMROOT", r"C:\Windows")
        env["PATH"] = str(Path(sysroot) / "System32")
    if extra:
        env.update(extra)
    return env


def run_cmd(cmd: list[str], *, cwd: Path | str | None = None, env: dict | None = None,
            timeout: float = 300, evidence: Path | None = None,
            input_text: str | None = None) -> dict:
    """真实执行子进程并记录完整转录。返回 dict（不抛异常，超时记为 returncode=None）。"""
    started = now_iso()
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            [str(c) for c in cmd], cwd=str(cwd) if cwd else None, env=env,
            input=input_text, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout,
        )
        rc, out, err = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        rc = None
        out = (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = (exc.stderr or b"").decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        err += f"\n[qa] TIMEOUT after {timeout}s"
    except OSError as exc:
        rc = None
        out, err = "", f"[qa] OSError: {exc}"
    duration = round(time.monotonic() - t0, 3)
    result = {"cmd": [str(c) for c in cmd], "cwd": str(cwd) if cwd else None,
              "returncode": rc, "stdout": out, "stderr": err,
              "duration_s": duration, "started_at": started, "ended_at": now_iso()}
    if evidence:
        evidence.parent.mkdir(parents=True, exist_ok=True)
        evidence.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def git(repo: Path, *args: str, timeout: float = 120) -> dict:
    return run_cmd(["git", "-C", str(repo), *args], cwd=repo, timeout=timeout)


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def port_open(port: int, timeout: float = 1.0) -> bool:
    s = socket.socket()
    s.settimeout(timeout)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def http_json(base: str, path: str, *, method: str = "GET", body: dict | None = None,
              timeout: float = 30) -> tuple[int, dict | str]:
    url = base + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8")
            try:
                return r.status, json.loads(raw)
            except json.JSONDecodeError:
                return r.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, raw


def wait_health(base: str, timeout_s: float = 30) -> dict | None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            code, body = http_json(base, "/api/health", timeout=3)
            if code == 200 and isinstance(body, dict) and body.get("ok"):
                return body
        except (urllib.error.URLError, OSError, TimeoutError):
            pass
        time.sleep(0.25)
    return None


MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
MD_IMG_SRC_RE = re.compile(r"<img[^>]+src=[\"']([^\"']+)[\"']", re.IGNORECASE)


def md_links(text: str) -> list[tuple[str, str, int]]:
    """提取 Markdown 链接/图片目标（kind, target, line）。"""
    out: list[tuple[str, str, int]] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for m in MD_LINK_RE.finditer(line):
            target = m.group(1)
            kind = "image" if m.group(0).startswith("!") else "link"
            out.append((kind, target, lineno))
        for m in MD_IMG_SRC_RE.finditer(line):
            out.append(("image", m.group(1), lineno))
    return out


def scan_patterns(text: str, patterns: list[tuple[str, re.Pattern]]) -> list[dict]:
    findings = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for name, pat in patterns:
            for m in pat.finditer(line):
                findings.append({"pattern": name, "line": lineno,
                                 "match": m.group(0)[:120]})
    return findings


def import_roots(py_file: Path) -> set[str]:
    """AST 提取顶层 import 根模块名（相对导入记为 '.'）。"""
    try:
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return {"<parse-error>"}
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                roots.add(a.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                roots.add(".")
            elif node.module:
                roots.add(node.module.split(".")[0])
    return roots


def classify_third_party(roots: set[str]) -> set[str]:
    allowed = set(sys.stdlib_module_names) | {"eprj3_doctor", ".", "__future__"}
    return {r for r in roots if r not in allowed and r != "<parse-error>"}


@dataclass
class Check:
    id: str
    name: str
    status: str
    detail: str = ""
    evidence: list[str] = field(default_factory=list)
    reproduce: str = ""
    started_at: str = ""
    ended_at: str = ""

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "status": self.status,
                "detail": self.detail, "evidence": self.evidence,
                "reproduce": self.reproduce, "started_at": self.started_at,
                "ended_at": self.ended_at}


@dataclass
class QaContext:
    repo: Path
    lab: Path
    phase: str
    run_id: str
    evidence_dir: Path
    work_dir: Path
    core_gate: dict
    facts: dict = field(default_factory=dict)
    wheel_path: Path | None = None
    venv_dir: Path | None = None
    venv_python: Path | None = None
    wheel_error: str = ""

    def evidence(self, name: str) -> Path:
        return self.evidence_dir / name

    def work(self, name: str) -> Path:
        return self.work_dir / name


def run_check(ctx: QaContext, checks: list[Check], cid: str, name: str, fn) -> Check:
    """执行单个检查；未捕获异常 → FAIL（真实失败，不吞）。"""
    started = now_iso()
    try:
        check = fn()
        if not isinstance(check, Check):
            check = Check(cid, name, "FAIL", f"内部错误：检查函数返回 {type(check)}")
    except Exception as exc:  # noqa: BLE001
        import traceback
        check = Check(cid, name, "FAIL", f"未处理异常: {exc}\n{traceback.format_exc()[-1500:]}")
    check.id = cid
    check.name = name
    check.started_at = started
    check.ended_at = now_iso()
    checks.append(check)
    mark = {"PASS": "✓", "FAIL": "✗", "SKIP": "⊘", "NOT_RUN": "…",
            "INCONCLUSIVE": "?", "BLOCKED": "⛔"}.get(check.status, " ")
    print(f"  [{check.status:>12}] {mark} {cid} {name}" + (f" — {check.detail[:200]}" if check.detail else ""), flush=True)
    return check


def aggregate_group_status(checks: list[Check]) -> str:
    states = {c.status for c in checks}
    if not checks:
        return "NOT_RUN"
    if "FAIL" in states:
        return "FAIL"
    if "BLOCKED" in states:
        return "BLOCKED"
    if "INCONCLUSIVE" in states:
        return "INCONCLUSIVE"
    if "PASS" not in states:
        return "NOT_RUN" if "NOT_RUN" in states else "SKIP"
    return "PASS"


def status_counts(checks: list[Check]) -> dict:
    return {s: sum(1 for c in checks if c.status == s) for s in STATUSES}


def compute_verdict(phase: str, group_results: dict, all_selected: bool = True) -> tuple[str, int, list[str]]:
    """返回 (overall, exit_code, notes)。必需组按阶段定义。

    退出码仅由 FAIL（1）与必需组 BLOCKED / 阶段拒绝（2）驱动；
    SKIP/NOT_RUN/INCONCLUSIVE 永不冒充 PASS，也永不单独驱动非零退出码，
    但会如实反映在 overall 裁决与 notes 中。部分选组时未选必需组只记 note。
    """
    required = REQUIRED_PRE_INTEGRATION if phase == "pre-integration" else REQUIRED_FINAL_CANDIDATE
    notes: list[str] = []
    any_fail = any(g["status"] == "FAIL" for g in group_results.values())
    required_blocked = [g for g in required if g in group_results and group_results[g]["status"] == "BLOCKED"]
    required_inconclusive = [g for g in required if g in group_results
                             and group_results[g]["status"] in ("INCONCLUSIVE", "NOT_RUN", "SKIP")]
    unselected_required = [g for g in required if g not in group_results]
    optional_gaps = [g for g, r in group_results.items()
                     if g not in required and r["status"] in ("NOT_RUN", "SKIP", "BLOCKED", "INCONCLUSIVE")]
    if any_fail:
        overall, code = "FAIL", 1
        notes.append("存在 FAIL 检查，见失败详情")
    elif required_blocked:
        overall, code = "BLOCKED", 2
        notes.append(f"必需组 BLOCKED: {', '.join(required_blocked)}")
    elif required_inconclusive:
        overall, code = "INCONCLUSIVE", 0
        notes.append(f"必需组无法完全裁决: {', '.join(required_inconclusive)}")
    elif unselected_required:
        overall, code = "PASS_PARTIAL", 0
        notes.append(f"部分选组运行，未选必需组: {', '.join(unselected_required)}（本裁决不构成完整放行）")
    elif optional_gaps:
        overall, code = "PASS_WITH_GAPS", 0
        notes.append(f"可选组存在缺口（不影响退出码，但不得视为最终放行）: {', '.join(optional_gaps)}")
    else:
        overall, code = "PASS", 0
    if not all_selected and not unselected_required:
        notes.append("部分选组运行")
    if phase == "pre-integration":
        notes.append("PRE-INTEGRATION 裁决仅覆盖 RC3 + 已验收 Windows/扩展共享层；核心可靠性门禁未开，real 组 BLOCKED 为预期状态")
    return overall, code, notes


def capture_environment(ctx: QaContext) -> dict:
    env = {
        "gate_python": sys.version.split()[0],
        "gate_python_executable": sys.executable,
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "machine": platform.machine(),
        "cwd": os.getcwd(),
        "repo": str(ctx.repo),
        "lab_dir": str(ctx.lab),
        "candidate_id": CANDIDATE_ID,
        "phase": ctx.phase,
    }
    for tool, cmd in (("pip", [sys.executable, "-m", "pip", "--version"]),
                      ("node", ["node", "--version"]),
                      ("npm", ["npm.cmd", "--version"]),
                      ("git", ["git", "--version"])):
        r = run_cmd(cmd, timeout=30)
        env[tool] = (r["stdout"] or r["stderr"] or "").strip().splitlines()[0] if (r["stdout"] or r["stderr"]) else "ABSENT"
    head = git(ctx.repo, "rev-parse", "HEAD")
    env["git_head"] = head["stdout"].strip()
    env["git_branch"] = git(ctx.repo, "rev-parse", "--abbrev-ref", "HEAD")["stdout"].strip()
    env["git_core_autocrlf"] = git(ctx.repo, "config", "core.autocrlf")["stdout"].strip() or "(unset)"
    studio_py = ctx.repo / "src" / "eprj3_doctor" / "studio.py"
    if studio_py.is_file():
        env["studio_py_sha256"] = sha256_file(studio_py)
        env["studio_py_bytes"] = studio_py.stat().st_size
    if ctx.venv_python:
        r = run_cmd([str(ctx.venv_python), "--version"], timeout=30)
        env["qa_venv_python"] = (r["stdout"] or r["stderr"]).strip()
        env["qa_venv"] = str(ctx.venv_dir)
    return env


BOUNDARIES = [
    "本机最小 PATH 模拟（PATH=System32）不等于干净 Windows 实证；未安装虚拟机、未重装系统、未改用户系统配置。",
    "Studio GUI 画布渲染/点击交互/WebView2 行为为 GUI-only，本质量门标 INCONCLUSIVE/MANUAL，以 Windows 归属方的真实 DOM 回归证据为准。",
    "核心可靠性新实现门禁 WAITING_INDEPENDENT_ACCEPTANCE：real 组（核心可信度用例 + 真实工程回归）BLOCKED，未执行任何可靠性新代码。",
    "外部 http(s) 链接仅记录不联网验证存在性；真实模型调用不在本质量门范围（禁止新增付费调用）。",
    "wheel/venv 隔离验证在本机 Python 3.11.9 上进行；跨 Python 3.10/3.12 矩阵以 CI 为准，本机未重复执行。",
]