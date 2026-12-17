#!/usr/bin/env python3
"""model-matrix 共享库：复用既有 run_compat_matrix 判定逻辑 + 厂商去重 + 状态机 + 预算 + 证据哈希。

设计约束（整合决定 / 文件所有权）：
- 本目录提供独立 CLI 入口；统一质量门入口不得在模块加载期 import 本目录（惰性调用）。
- 复用 scripts/run_compat_matrix.py 的 classify_ai_call / expected_static_exit / run_one（import，不重写模型网关）。
- 证据只写入本框架输出范围（整合实验目录 test-results/model-matrix/ 或 docs/final/compatibility/），绝不写 docs/ai-runs。
- 密钥仅按环境变量名做存在性检查；绝不读取/打印/复制密钥值（--live 真实调用时由产品 CLI 自行从环境读取）。
- 版本绑定：runner 必须运行绑定候选源码（PYTHONPATH 钉住 <repo>/src + 源身份预检），杜绝误用全局已安装包。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]          # scripts/competition/model-matrix -> repo
LAB = REPO.parent / "final-integration-lab"
MM_DIR = HERE
DOCS_DIR = REPO / "docs" / "final" / "compatibility"
DEFAULT_OUT_ROOT = LAB / "test-results" / "model-matrix"
CORE_GATE_PATH = LAB / "integration" / "CORE_GATE.json"

MODES = ("DRYRUN", "SELFTEST", "MOCK", "LIVE")
COUNTED_MODES = ("LIVE",)       # 只有 LIVE 且最终版本绑定+下游核验后才可能计入；SELFTEST/MOCK/DRYRUN 永不计入

STATES = (
    "NOT_RUN", "PENDING", "RUNNING", "PASS", "FAIL", "RETRY_WAIT", "RATE_LIMITED",
    "SKIP_NO_CREDENTIAL", "SKIP_PENDING_CHANNEL", "BLOCKED_BUDGET", "BLOCKED_VERSION",
    "BLOCKED_GATE", "ERROR",
)
# 状态机转移（文档化；runner 据此推进）
TRANSITIONS = {
    "NOT_RUN": ["PENDING", "SKIP_NO_CREDENTIAL", "SKIP_PENDING_CHANNEL", "BLOCKED_VERSION", "BLOCKED_GATE", "BLOCKED_BUDGET"],
    "PENDING": ["RUNNING", "BLOCKED_BUDGET", "SKIP_NO_CREDENTIAL"],
    "RUNNING": ["PASS", "FAIL", "RETRY_WAIT", "RATE_LIMITED", "ERROR"],
    "RETRY_WAIT": ["RUNNING", "FAIL"],
    "RATE_LIMITED": ["RETRY_WAIT", "FAIL"],
    "FAIL": [], "PASS": [], "ERROR": [],
    "SKIP_NO_CREDENTIAL": [], "SKIP_PENDING_CHANNEL": [],
    "BLOCKED_BUDGET": [], "BLOCKED_VERSION": [], "BLOCKED_GATE": [],
}
TERMINAL_OK = {"PASS"}
TERMINAL_BAD = {"FAIL", "ERROR"}
# 可重试的瞬时失败原因（限流/网络/超时/5xx）；模型不匹配/空响应/事实越界不重试（非瞬时）
RETRYABLE_REASONS = {"ai_error_or_degraded", "model_error", "archive_unreadable", "no_archive", "rate_limited", "timeout", "network_error"}
NON_RETRYABLE_REASONS = {"model_mismatch", "empty_response", "empty_content", "unparseable_response", "archive_invalid", "fact_check_fail", "static_exit_mismatch"}


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def load_json(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p: Path, obj: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_task_spec() -> dict:
    return load_json(MM_DIR / "task_spec.json")


def load_vendors() -> dict:
    return load_json(MM_DIR / "vendors.json")


_ORIG = None


def orig_runner():
    """惰性 import 既有 scripts/run_compat_matrix.py（复用判定逻辑，不触发其 main/归档写入）。"""
    global _ORIG
    if _ORIG is None:
        path = REPO / "scripts" / "run_compat_matrix.py"
        spec = importlib.util.spec_from_file_location("rcm_orig", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _ORIG = mod
    return _ORIG


def classify_ai_call(archive: Any, expected_model: str) -> tuple[bool, str]:
    return orig_runner().classify_ai_call(archive, expected_model)


def expected_static_exit(fixture: str) -> int:
    return orig_runner().expected_static_exit(fixture)


# ---------------------------------------------------------------------------
# 厂商去重
# ---------------------------------------------------------------------------

def vendor_index(vendors_doc: dict) -> dict[str, dict]:
    return {v["id"]: v for v in vendors_doc["vendors"]}


def canonical_vendor(vendor_id: str, vendors_doc: dict) -> str:
    v = vendor_index(vendors_doc).get(vendor_id)
    if v:
        return v["canonical_vendor"]
    # 未知 id：尝试用别名/前缀匹配
    for entry in vendors_doc["vendors"]:
        if vendor_id in entry.get("aliases", []) or vendor_id.lower() == entry["id"]:
            return entry["canonical_vendor"]
    return vendor_id  # 兜底：原样（不合并未知厂商）


def dedup_vendor_count(passing_runs: list[dict], vendors_doc: dict) -> dict:
    """同一 canonical_vendor 多渠道/多模型只计一次。返回 {vendor: {models, channels, runs}}。"""
    by: dict[str, dict] = {}
    for r in passing_runs:
        cv = canonical_vendor(r["vendor"], vendors_doc)
        e = by.setdefault(cv, {"models": set(), "channels": set(), "runs": 0})
        e["models"].add(r["model"])
        e["channels"].add(r.get("channel_type") or r.get("channel") or "unknown")
        e["runs"] += 1
    return {k: {"models": sorted(v["models"]), "channels": sorted(v["channels"]), "runs": v["runs"]} for k, v in sorted(by.items())}


# ---------------------------------------------------------------------------
# 预算控制
# ---------------------------------------------------------------------------

class Budget:
    def __init__(self, max_calls: int = 40, per_vendor_cap: int = 12, max_retries: int = 2, budget_cny: float | None = None):
        self.max_calls = int(max_calls)
        self.per_vendor_cap = int(per_vendor_cap)
        self.max_retries = min(int(max_retries), 2)   # 硬上限 ≤2（授权纪律）
        self.budget_cny = budget_cny
        self.calls_used = 0
        self.per_vendor_used: dict[str, int] = {}

    def can_call(self, vendor_id: str) -> tuple[bool, str]:
        if self.calls_used >= self.max_calls:
            return False, "max_calls_reached"
        if self.per_vendor_used.get(vendor_id, 0) >= self.per_vendor_cap:
            return False, "per_vendor_cap_reached"
        return True, "ok"

    def record_call(self, vendor_id: str) -> None:
        self.calls_used += 1
        self.per_vendor_used[vendor_id] = self.per_vendor_used.get(vendor_id, 0) + 1

    def plan(self, vendor_ids: list[str], n_tasks: int) -> dict:
        """dry-run 计划：最坏调用数 = 组数 ×(1+max_retries)，与上限比较。"""
        groups = len(vendor_ids) * n_tasks
        worst = groups * (1 + self.max_retries)
        return {
            "vendors": vendor_ids, "tasks_per_vendor": n_tasks, "groups": groups,
            "max_retries_per_group": self.max_retries,
            "planned_calls_nominal": groups, "planned_calls_worst_case": worst,
            "max_calls": self.max_calls, "per_vendor_cap": self.per_vendor_cap,
            "within_total_cap": worst <= self.max_calls,
            "within_per_vendor_cap": (n_tasks * (1 + self.max_retries)) <= self.per_vendor_cap,
            "budget_cny": self.budget_cny,
        }


# ---------------------------------------------------------------------------
# 密钥存在性（绝不读取值）
# ---------------------------------------------------------------------------

def credential_present(env_name: str | None) -> bool:
    if not env_name:
        return False
    return env_name in os.environ   # 成员检查，不访问值


def is_loopback_base(base: str | None) -> bool:
    return bool(base) and ("127.0.0.1" in base or "localhost" in base or "::1" in base)


# ---------------------------------------------------------------------------
# 源身份预检：确保运行绑定候选源码而非全局已安装包
# ---------------------------------------------------------------------------

def source_identity_preflight() -> dict:
    env = {**os.environ, "PYTHONPATH": str(REPO / "src") + os.pathsep + os.environ.get("PYTHONPATH", ""),
           "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    code = "import eprj3_doctor, json; print(json.dumps({'file': eprj3_doctor.__file__, 'version': getattr(eprj3_doctor,'__version__','?')}))"
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          encoding="utf-8", cwd=str(REPO), env=env)
    info: dict = {"ok": False, "repo_src": str(REPO / "src")}
    if proc.returncode == 0 and proc.stdout.strip():
        try:
            d = json.loads(proc.stdout.strip().splitlines()[-1])
            f = Path(d["file"]).resolve()
            info["module_file"] = str(f)
            info["version"] = d.get("version")
            info["ok"] = str(f).startswith(str((REPO / "src").resolve()))
        except (ValueError, KeyError):
            info["error"] = "unparseable_preflight"
    else:
        info["error"] = (proc.stderr or proc.stdout or "")[-400:]
    return info


def git_fingerprint() -> dict:
    def _git(*args: str) -> str:
        p = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
        return p.stdout.strip() if p.returncode == 0 else ""
    return {"head_commit": _git("rev-parse", "HEAD"), "src_tree": _git("rev-parse", "HEAD:src"),
            "branch": _git("rev-parse", "--abbrev-ref", "HEAD")}


def core_gate_status() -> dict:
    if CORE_GATE_PATH.is_file():
        try:
            return load_json(CORE_GATE_PATH)
        except (ValueError, OSError):
            return {"status": "UNREADABLE"}
    return {"status": "ABSENT"}


# 门禁批准状态（核心独立技术复验通过并授权整合）
GATE_APPROVED_STATUSES = ("APPROVED", "APPROVED_FOR_INTEGRATION")


def gate_approved(gate: dict) -> bool:
    return (gate.get("status") in GATE_APPROVED_STATUSES
            and bool(gate.get("approved_snapshot"))
            and bool(gate.get("approved_fingerprint")))


# ---------------------------------------------------------------------------
# 证据密钥扫描（模式匹配，不引用真实密钥值）
# ---------------------------------------------------------------------------

_SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9_\-\.]{16,}"),
    re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\b\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{12,}"),
    re.compile(r"EPRJ3_KEY_[A-Z]+\s*[:=]\s*\S{6,}"),
]
# 证据中合法的长哈希字段（sha256），扫描时豁免
_HASH_FIELD_HINT = re.compile(r'"(sha256|files_sha256|sample_sha256|recipe_sha256|sample_set_fingerprint|final_fingerprint|evidence_sha256|prompt_sha12)"\s*:\s*"[0-9a-f]{12,64}"')


def scan_secrets(text: str) -> list[str]:
    hits: list[str] = []
    masked = _HASH_FIELD_HINT.sub('"__HASH__":"__OK__"', text)
    for pat in _SECRET_PATTERNS:
        for m in pat.finditer(masked):
            hits.append(m.group(0)[:6] + "…[REDACTED]")
    return hits


# ---------------------------------------------------------------------------
# 证据记录构造
# ---------------------------------------------------------------------------

def run_record(*, task_id: str, vendor: str, model: str, channel: str, channel_type: str,
               requested_at: str, status: str, reason: str, mode: str,
               static_check_pass: bool | None, ai_call_pass: bool | None,
               response_model: str | None, request_id: str | None,
               evidence_path: str | None, evidence_sha256: str | None,
               retry_count: int = 0, tokens: int | None = None,
               exit_code: int | None = None, extra: dict | None = None) -> dict:
    rec = {
        "task_id": task_id, "vendor": vendor, "canonical_vendor": None,  # 填充于汇总
        "requested_model": model, "response_model": response_model,
        "channel": channel, "channel_type": channel_type,
        "requested_at": requested_at, "status": status, "reason": reason,
        "mode": mode, "counted": mode in COUNTED_MODES and status == "PASS",
        "static_check_pass": static_check_pass, "ai_call_pass": ai_call_pass,
        "model_identity_match": (response_model == model) if (response_model and model) else None,
        "request_id": request_id, "exit_code": exit_code,
        "retry_count": retry_count, "tokens": tokens,
        "evidence_path": evidence_path, "evidence_sha256": evidence_sha256,
    }
    if extra:
        rec.update(extra)
    return rec


def utc_now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def build_manifest(evidence_dir: Path) -> dict:
    """对证据目录下所有文件计算 SHA256（相对路径排序），形成防篡改清单。"""
    files = []
    for p in sorted(evidence_dir.rglob("*")):
        if p.is_file() and p.name != "manifest.json":
            files.append({"path": p.relative_to(evidence_dir).as_posix(), "sha256": sha256_file(p), "bytes": p.stat().st_size})
    blob = canonical_json(files).encode("utf-8")
    return {"algo": "sha256", "root": evidence_dir.name, "files": files,
            "manifest_fingerprint": sha256_bytes(blob), "file_count": len(files)}
