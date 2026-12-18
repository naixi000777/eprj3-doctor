#!/usr/bin/env python3
"""公开原生 .eprj3 工程上的官方 DRC × eprj3-doctor 可审计基准。

子命令：
  fetch       按 manifest 的 URL + 完整 commit SHA 拉取工程子目录并校验文件树 SHA256
  run         在一次性副本上实跑 Doctor（默认/对齐阈值）和官方 DRC，保存脱敏原始结果
  summarize   只读 raw/ 与 manifest，离线重算 summary.json 与报告（不联网、不启动客户端）
  report      从既有 summary.json 重新生成 Markdown 报告

固定口径：
  * Doctor 使用当前工作树 src（PYTHONPATH=<repo>/src）的 `python -m eprj3_doctor.cli`，
    不调用可能滞后的 pip console script。
  * 官方客户端只打开本脚本创建的 headless 会话；结束仅 close --destroy 自己的 sessionId。
  * 官方检查 API 为 `eda.pcb_Drc.checkDetailed({includeGroups: true})`；完整结果要求
    outer.ok=true、value.result 为对象、state in {passed,failed}、failedItems==0、
    totalCount==len(violations)。failed/incomplete/超时绝不当作 pass。
  * Doctor 的 E006 阈值按每个工程官方 `getCurrentRuleConfiguration()` 返回的当前矩阵值
    动态对齐（含 unit 换算 mil→mm），不假定所有工程都是默认 Two Layers 配置。
  * 可比域主指标仅 E006（LINE↔LINE 安全间距）对官方 `Safe Spacing` 且双方 objType 均为
    `Track`、且两个 ID 都在 Doctor IR 的 LINE 集合内的对象对。其他对象对（焊盘/板框等）
    属于官方 DRC 范围外，不算 Doctor 漏报或误报。
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

REPO = Path(__file__).resolve().parents[1]
BENCH_REL = Path("benchmarks") / "official-drc-vs-doctor"
DEFAULT_MANIFEST = REPO / BENCH_REL / "manifest.json"
DEFAULT_RAW = REPO / BENCH_REL / "raw"
DEFAULT_SUMMARY = REPO / BENCH_REL / "summary.json"
DEFAULT_CONFIG = REPO / BENCH_REL / "doctor-official-threshold.json"
DEFAULT_REPORT = REPO / "docs" / "OFFICIAL_DRC_BENCHMARK.md"
DEFAULT_BENCH_README = REPO / BENCH_REL / "README.md"
DEFAULT_ADJUDICATIONS = REPO / BENCH_REL / "adjudications.json"
OFFICIAL_THRESHOLD_MM = 0.10199878
BOUNDARY_BAND_MM = 0.001

OFFICIAL_JS = r"""
async function run() {
  async function sleep(ms) {
    await new Promise(r => eda.sys_Timer.setTimeoutTimer('drcbench-' + Math.random(), ms, r));
  }
  let cur = null;
  for (let i = 0; i < 30; i++) {
    cur = await eda.dmt_Project.getCurrentProjectInfo();
    if (cur) break;
    await sleep(500);
  }
  if (!cur) throw new Error('no current project');
  const projectReady = await eda.dmt_Project.waitForReady(cur.uuid, 60000);
  let pcbs = [];
  for (let i = 0; i < 30; i++) {
    pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
    if (pcbs && pcbs.length) break;
    await sleep(500);
  }
  if (!pcbs || !pcbs.length) throw new Error('no pcb');
  const pcb = pcbs[0];
  const tab = await eda.dmt_EditorControl.openDocument(pcb.uuid);
  const docReady = await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
  if (!docReady) throw new Error('pcb not ready');
  const activated = await eda.dmt_EditorControl.activateDocument(tab);
  let cfgName = null, cfg = null, cfgErr = null;
  try {
    cfgName = await eda.pcb_Drc.getCurrentRuleConfigurationName();
    cfg = await eda.pcb_Drc.getCurrentRuleConfiguration();
  } catch (e) {
    cfgErr = String(e);
  }
  let allConfigNames = null;
  try {
    const all = await eda.pcb_Drc.getAllRuleConfigurations();
    if (Array.isArray(all)) allConfigNames = all.map(x => x && x.name);
  } catch (e) {}
  let result = null, err = null;
  try {
    result = await eda.pcb_Drc.checkDetailed({includeGroups: true});
  } catch (e) {
    err = {
      name: e && e.name,
      message: String(e),
      code: e && e.code,
      cause: e && e.cause
    };
  }
  return {
    project: {name: cur.name || null, uuid: cur.uuid || null},
    projectReady: projectReady,
    pcbCount: pcbs.length,
    pcbs: pcbs.map(p => ({uuid: p.uuid, name: p.name})),
    openedPcb: pcb.name || null,
    tab: tab,
    docReady: docReady,
    activated: activated,
    cfgName: cfgName,
    cfg: cfg,
    cfgErr: cfgErr,
    allConfigNames: allConfigNames,
    result: result,
    error: err
  };
}
return await run();
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_sha256(root: Path) -> str:
    """与 fetch_real_projects.py 同式：相对路径 + 文件内容 SHA256 聚合（跳过 .git）。"""
    h = hashlib.sha256()
    for f in sorted(root.rglob("*")):
        if f.is_file() and ".git" not in f.relative_to(root).parts:
            h.update(f.relative_to(root).as_posix().encode("utf-8"))
            h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_doctor_raw(path: Path, obj: Any) -> None:
    """保存 Doctor 原始 JSON；大数组（如数万 findings）用确定性 gzip 无损压缩，避免仓库膨胀。"""
    data = (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    gz_path = path.with_name(path.name + ".gz")
    if len(data) > 5_000_000:
        gz_path.write_bytes(gzip.compress(data, compresslevel=9, mtime=0))
        if path.exists():
            path.unlink()
    else:
        path.write_bytes(data)
        if gz_path.exists():
            gz_path.unlink()


def load_manifest(path: Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    data = read_json(path)
    if data.get("schema_version") != "eprj3-doctor.official-drc-benchmark.manifest/v1":
        raise ValueError("unexpected manifest schema_version")
    cases = data.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("manifest has no cases")
    seen: set[str] = set()
    for c in cases:
        cid = c.get("id")
        if not cid or cid in seen:
            raise ValueError(f"missing/duplicate case id: {cid!r}")
        seen.add(cid)
        src = c.get("source") or {}
        for key in ("url", "commit", "subdir"):
            if not src.get(key):
                raise ValueError(f"{cid}: missing source.{key}")
        if not re.fullmatch(r"[0-9a-f]{40}", src.get("commit", "")):
            raise ValueError(f"{cid}: source.commit must be full 40-char SHA")
        if not re.fullmatch(r"[0-9a-f]{64}", c.get("project_tree_sha256", "")):
            raise ValueError(f"{cid}: missing/invalid project_tree_sha256")
    return data


def safe_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_") or "x"


def _run(cmd: list[str], *, timeout: int = 180, cwd: Path | None = None,
         env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd, cwd=str(cwd) if cwd else None, env=env, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False,
    )


def _extract_tar_bytes(data: bytes, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    root = target.resolve()
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as tf:
        for m in tf.getmembers():
            if m.issym() or m.islnk() or m.isdev() or m.isfifo():
                continue
            p = PurePosixPath(m.name)
            if p.is_absolute() or ".." in p.parts:
                continue
            dest = (target / Path(*p.parts)).resolve()
            if root != dest and root not in dest.parents:
                continue
            if m.isdir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(m)
            if src is not None:
                dest.write_bytes(src.read())


def fetch_case(case: dict[str, Any], work_root: Path, *, fetch: bool = True) -> tuple[Path, str]:
    """按固定 SHA 取工程子目录；返回 (project_dir, status)。离线命中时不联网。"""
    cid = case["id"]
    expected = case["project_tree_sha256"]
    project = work_root / "cases" / cid / "project"
    if project.is_dir():
        actual = tree_sha256(project)
        if actual != expected:
            raise ValueError(f"{cid}: existing checked-out tree hash mismatch {actual} != {expected}")
        return project, "reused_verified"
    if not fetch:
        raise RuntimeError(f"{cid}: project not fetched and --no-fetch was given")
    src = case["source"]
    mirror = work_root / "_mirrors" / safe_name(src["repository"])
    if not (mirror / ".git").exists():
        mirror.parent.mkdir(parents=True, exist_ok=True)
        r = _run(
            ["git", "clone", "--filter=blob:none", "--no-checkout", "--depth", "1", src["url"], str(mirror)],
            timeout=180,
        )
        if r.returncode:
            raise RuntimeError(f"{cid}: git clone failed: {(r.stderr or r.stdout)[-500:]}")
    has = _run(["git", "-C", str(mirror), "cat-file", "-e", src["commit"] + "^{commit}"], timeout=30)
    if has.returncode:
        fr = _run(["git", "-C", str(mirror), "fetch", "--depth=1", "origin", src["commit"]], timeout=180)
        if fr.returncode:
            raise RuntimeError(f"{cid}: pinned commit fetch failed: {(fr.stderr or fr.stdout)[-500:]}")
    treeish = src["commit"] if src["subdir"] == "." else f"{src['commit']}:{src['subdir']}"
    ar = subprocess.run(
        ["git", "-C", str(mirror), "archive", "--format=tar", treeish],
        capture_output=True, timeout=300, check=False,
    )
    if ar.returncode:
        raise RuntimeError(f"{cid}: git archive failed: {ar.stderr.decode('utf-8', 'replace')[-500:]}")
    project.parent.mkdir(parents=True, exist_ok=True)
    tmp = project.parent / f"project.tmp-{os.getpid()}"
    if tmp.exists():
        shutil.rmtree(tmp)
    _extract_tar_bytes(ar.stdout, tmp)
    actual = tree_sha256(tmp)
    if actual != expected:
        shutil.rmtree(tmp, ignore_errors=True)
        raise ValueError(f"{cid}: fetched tree hash mismatch {actual} != {expected}")
    if project.exists():
        shutil.rmtree(project)
    os.replace(tmp, project)
    return project, "fetched_verified"


def doctor_env() -> dict[str, str]:
    env = os.environ.copy()
    src = str(REPO / "src")
    old = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = src + (os.pathsep + old if old else "")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _replacements(work_root: Path | None) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    roots: list[tuple[Path, str]] = [(REPO, "<REPO>")]
    if work_root is not None:
        roots.append((work_root, "<WORK_ROOT>"))
    roots.append((Path.home(), "<HOME>"))
    for p, token in roots:
        try:
            s = str(p.resolve())
        except OSError:
            s = str(p)
        for variant in {s, s.replace("\\", "/"), s.replace("/", "\\")}:
            if variant and len(variant) > 3:
                pairs.append((variant, token))
    # longest first, so nested work-root replaces before parent workspace
    pairs.sort(key=lambda x: len(x[0]), reverse=True)
    return pairs


def sanitize_obj(obj: Any, replacements: list[tuple[str, str]]) -> Any:
    if isinstance(obj, str):
        out = obj
        for old, new in replacements:
            out = out.replace(old, new)
        return out
    if isinstance(obj, list):
        return [sanitize_obj(x, replacements) for x in obj]
    if isinstance(obj, dict):
        return {str(k): sanitize_obj(v, replacements) for k, v in obj.items()}
    return obj


def collect_doctor_environment(python_exe: str) -> dict[str, Any]:
    env = doctor_env()
    code = (
        "import json,sys,eprj3_doctor;"
        "print(json.dumps({'version':getattr(eprj3_doctor,'__version__',None),"
        "'module':eprj3_doctor.__file__,'python_version':platform.python_version(),"
        "'python_executable':sys.executable},ensure_ascii=False))"
    )
    # platform is imported inside the child to keep this snippet explicit
    code = code.replace("import json,sys,eprj3_doctor", "import json,sys,platform,eprj3_doctor")
    r = _run([python_exe, "-c", code], timeout=60, cwd=REPO, env=env)
    if r.returncode:
        raise RuntimeError(f"failed to query Doctor source version: {r.stderr[-500:]}")
    data = json.loads(r.stdout)
    src_dir = REPO / "src" / "eprj3_doctor"
    h = hashlib.sha256()
    files = sorted(p for p in src_dir.rglob("*.py") if "__pycache__" not in p.parts)
    for p in files:
        h.update(p.relative_to(src_dir).as_posix().encode("utf-8"))
        h.update(hashlib.sha256(p.read_bytes()).digest())
    head = _run(["git", "-C", str(REPO), "rev-parse", "HEAD"], timeout=20).stdout.strip()
    dirty = _run(["git", "-C", str(REPO), "status", "--porcelain", "--", "src"], timeout=20).stdout.strip()
    return {
        "version": data.get("version"),
        "python_version": data.get("python_version"),
        "python_executable": sanitize_obj(data.get("python_executable"), _replacements(None)),
        "git_head": head or None,
        "src_dirty": dirty,
        "source_tree_sha256": h.hexdigest(),
        "source_py_files": len(files),
    }


def collect_official_environment(client_exe: str) -> dict[str, Any]:
    help_r = _run([client_exe, "--help"], timeout=60)
    first_line = next((ln.strip() for ln in (help_r.stdout or "").splitlines() if ln.strip()), "")
    doctor_r = _run([client_exe, "doctor"], timeout=60)
    mode_r = _run([client_exe, "mode", "query"], timeout=60)
    out: dict[str, Any] = {"version_header": first_line}
    try:
        out["doctor"] = json.loads(doctor_r.stdout or "{}")
    except json.JSONDecodeError:
        out["doctor_raw"] = (doctor_r.stdout or doctor_r.stderr or "")[:500]
    try:
        out["mode"] = json.loads(mode_r.stdout or "{}")
    except json.JSONDecodeError:
        out["mode_raw"] = (mode_r.stdout or mode_r.stderr or "")[:500]
    return out


def extract_project_features(project: Path) -> dict[str, Any]:
    src = str(REPO / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from eprj3_doctor.project_parser import parse_eprj3_project  # local, current worktree

    parsed = parse_eprj3_project(project)
    ir = parsed.to_dict() if hasattr(parsed, "to_dict") else parsed
    pcb = ir.get("pcb") or {}
    tracks = pcb.get("tracks") or []
    by_type: dict[str, list[str]] = defaultdict(list)
    for t in tracks:
        if isinstance(t, dict) and t.get("id"):
            by_type[str(t.get("type") or "UNKNOWN").upper()].append(str(t["id"]))
    return {
        "schema_version": "eprj3-doctor.official-drc-benchmark.project-features/v1",
        "summary": ir.get("summary") or {},
        "pcb_track_counts": {k: len(v) for k, v in sorted(by_type.items())},
        "line_track_ids": sorted(set(by_type.get("LINE", []))),
        "arc_track_ids": sorted(set(by_type.get("ARC", []))),
        "via_track_ids": sorted(set(by_type.get("VIA", []))),
    }


def run_doctor_cli(python_exe: str, project: Path, config_path: Path | None,
                   *, timeout: int = 300) -> dict[str, Any]:
    cmd = [python_exe, "-m", "eprj3_doctor.cli", "check", str(project), "--format", "json"]
    if config_path is not None:
        cmd += ["--config", str(config_path)]
    t0 = time.perf_counter()
    try:
        r = _run(cmd, timeout=timeout, cwd=REPO, env=doctor_env())
    except subprocess.TimeoutExpired:
        return {"valid": False, "returncode": None, "error": "timeout", "duration_ms": int(timeout * 1000),
                "report": None}
    dur = int((time.perf_counter() - t0) * 1000)
    report = None
    err = None
    try:
        report = json.loads((r.stdout or "").lstrip("\ufeff"))
    except json.JSONDecodeError as exc:
        err = f"invalid_json: {exc}"
    valid = (
        r.returncode in (0, 1) and isinstance(report, dict)
        and isinstance(report.get("summary"), dict)
        and isinstance(report.get("findings"), list)
        and isinstance(report.get("coverage"), dict)
    )
    if not valid and err is None:
        err = f"unexpected_returncode_or_schema: rc={r.returncode}"
    return {
        "valid": valid, "returncode": r.returncode, "error": err, "duration_ms": dur,
        "report": report,
        "stderr_head": (r.stderr or "")[:800],
        "stdout_head": (r.stdout or "")[:400] if report is None else None,
    }


def _extract_session_id(stdout: str) -> str | None:
    try:
        payload = json.loads((stdout or "").lstrip())
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict) or payload.get("ok") is not True:
        return None
    val = payload.get("value")
    if isinstance(val, dict):
        return val.get("sessionId") or val.get("session") or val.get("id")
    return None


def _close_session(client_exe: str, sid: str) -> dict[str, Any]:
    try:
        r = _run([client_exe, "session", "close", "--session", sid, "--destroy", "true"], timeout=60)
        try:
            p = json.loads((r.stdout or "").lstrip())
            return {"ok": bool(p.get("ok")), "status": (p.get("value") or {}).get("status")}
        except Exception:
            return {"ok": False, "status": None, "stderr": (r.stderr or "")[:300]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "status": "close_timeout"}


def _judge_official_usable(outer: dict[str, Any] | None) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if not isinstance(outer, dict):
        return False, ["no_invoke_response"]
    if outer.get("ok") is not True:
        reasons.append("outer_ok_false")
    value = outer.get("value")
    if not isinstance(value, dict):
        return False, reasons + ["value_not_object"]
    if value.get("error") is not None:
        reasons.append("api_error")
    result = value.get("result")
    if not isinstance(result, dict):
        return False, reasons + ["result_not_object"]
    state = result.get("state")
    if state not in ("passed", "failed"):
        reasons.append(f"state={state!r}")
    failed = result.get("failedItems")
    if failed != 0:
        reasons.append(f"failedItems={failed!r}")
    viol = result.get("violations")
    total = result.get("totalCount")
    if not isinstance(viol, list):
        reasons.append("violations_not_list")
    elif not isinstance(total, int) or isinstance(total, bool):
        reasons.append(f"totalCount_not_int:{total!r}")
    elif total != len(viol):
        reasons.append(f"totalCount_mismatch totalCount={total!r} len={len(viol)}")
    elif state == "failed" and total == 0:
        reasons.append("failed_with_zero_totalCount")
    elif state == "passed" and total != 0:
        reasons.append("passed_with_nonzero_totalCount")
    return (len(reasons) == 0), reasons


def run_official_case(client_exe: str, case_id: str, project: Path, work_root: Path,
                      js_path: Path, *, timeout: int = 300, max_attempts: int = 3) -> dict[str, Any]:
    """打开自建 headless 会话并调用官方 DRC；只关闭自己的 sid。"""
    cp_root = work_root / "_official_copies" / case_id
    if cp_root.exists():
        shutil.rmtree(cp_root)
    shutil.copytree(project, cp_root)
    indexes = sorted(cp_root.glob("*.eprj3"))
    if len(indexes) != 1:
        return {
            "schema_version": "eprj3-doctor.official-drc-benchmark.official-raw/v1",
            "case_id": case_id, "collected_at": utc_now(),
            "api": "eda.pcb_Drc.checkDetailed({includeGroups:true})",
            "run": {"ok": False, "attempts": []},
            "invoke_response": None, "error": f"expected 1 index at project root, got {len(indexes)}",
        }
    index = str(indexes[0]).replace("\\", "/")
    attempts: list[dict[str, Any]] = []
    last_outer: dict[str, Any] | None = None
    last_err = "unknown"
    for attempt in range(1, max_attempts + 1):
        rec: dict[str, Any] = {"attempt": attempt}
        sid: str | None = None
        try:
            t0 = time.perf_counter()
            op = _run([client_exe, "open", "--path", index, "--headless", "true"], timeout=120)
            rec["open_ms"] = int((time.perf_counter() - t0) * 1000)
            sid = _extract_session_id(op.stdout)
            if not sid:
                rec["ok"] = False
                rec["error"] = "open_failed"
                rec["stdout_head"] = (op.stdout or "")[:300]
                rec["stderr_head"] = (op.stderr or "")[:300]
                last_err = "open_failed"
                attempts.append(rec)
                time.sleep(min(2 * attempt, 6))
                continue
            t1 = time.perf_counter()
            try:
                inv = _run(
                    [client_exe, "invoke", "--session", sid, "--code-file", str(js_path),
                     "--timeout", str(timeout * 1000)],
                    timeout=timeout + 30,
                )
            except subprocess.TimeoutExpired:
                rec["ok"] = False
                rec["error"] = "invoke_timeout"
                last_err = "invoke_timeout"
                attempts.append(rec)
                time.sleep(min(2 * attempt, 6))
                continue
            rec["invoke_ms"] = int((time.perf_counter() - t1) * 1000)
            try:
                outer = json.loads((inv.stdout or "").lstrip())
            except json.JSONDecodeError as exc:
                rec["ok"] = False
                rec["error"] = f"non_json_invoke_output: {exc}"
                rec["stdout_head"] = (inv.stdout or "")[:400]
                rec["stderr_head"] = (inv.stderr or "")[:400]
                last_outer = None
                last_err = rec["error"]
                attempts.append(rec)
                time.sleep(min(2 * attempt, 6))
                continue
            last_outer = outer
            rec["outer_ok"] = outer.get("ok")
            if outer.get("ok") is not True:
                rec["ok"] = False
                rec["error"] = str(outer.get("error"))[:500]
                last_err = rec["error"]
                attempts.append(rec)
                time.sleep(min(2 * attempt, 6))
                continue
            value = outer.get("value") or {}
            rec["api_error"] = value.get("error")
            rec["ok"] = True
            rec["result_state"] = ((value.get("result") or {}) if isinstance(value.get("result"), dict) else {}).get("state")
            rec["usable"] = _judge_official_usable(outer)[0]
            attempts.append(rec)
            if rec["usable"]:
                break
            # API business error / incomplete result: preserve raw, retry only if transport-ish error
            last_err = "official_result_incomplete_or_invalid"
            time.sleep(min(2 * attempt, 6))
        finally:
            if sid:
                close = _close_session(client_exe, sid)
                rec["session_closed_destroyed"] = bool(close.get("ok") and close.get("status") == "closed")
                if not rec.get("session_closed_destroyed"):
                    rec["close_detail"] = close
        if last_outer is not None:
            usable = _judge_official_usable(last_outer)[0]
            if usable:
                break
    usable = _judge_official_usable(last_outer)[0] if last_outer is not None else False
    wrapper = {
        "schema_version": "eprj3-doctor.official-drc-benchmark.official-raw/v1",
        "case_id": case_id,
        "collected_at": utc_now(),
        "api": "eda.pcb_Drc.checkDetailed({includeGroups:true})",
        "run": {
            "ok": bool(last_outer is not None),
            "usable_by_semantics": usable,
            "attempts": attempts,
        },
        "invoke_response": last_outer,
        "error": None if usable else last_err,
    }
    return wrapper


def probe_dfm_availability(client_exe: str, project: Path, work_root: Path) -> dict[str, Any]:
    """探测官方 DFM API 可用性；只读探测，不修改工程。"""
    cp = work_root / "_dfm_probe_copy"
    if cp.exists():
        shutil.rmtree(cp)
    shutil.copytree(project, cp)
    idx = sorted(cp.glob("*.eprj3"))
    if not idx:
        return {"ok": False, "error": "no_index"}
    js = work_root / "_dfm_probe.js"
    js.write_text("return await eda.pcb_Dfm.getDfmAvailability();\n", encoding="utf-8")
    sid = None
    try:
        op = _run([client_exe, "open", "--path", str(idx[0]).replace("\\", "/"), "--headless", "true"], timeout=120)
        sid = _extract_session_id(op.stdout)
        if not sid:
            return {"ok": False, "error": "open_failed", "stdout_head": (op.stdout or "")[:300]}
        inv = _run([client_exe, "invoke", "--session", sid, "--code-file", str(js)], timeout=90)
        try:
            payload = json.loads((inv.stdout or "").lstrip())
        except json.JSONDecodeError:
            return {"ok": False, "error": "non_json", "stdout_head": (inv.stdout or "")[:400]}
        return payload
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout"}
    finally:
        if sid:
            _close_session(client_exe, sid)


def norm_pair(a: str, b: str) -> tuple[str, str]:
    return (a, b) if a <= b else (b, a)


def wilson_interval(k: int, n: int, z: float = 1.959963984540054) -> list[float] | None:
    """Wilson score 95% interval for k successes out of n Bernoulli trials."""
    if n <= 0:
        return None
    if k < 0 or k > n:
        raise ValueError("k must be between 0 and n")
    p = k / n
    z2 = z * z
    den = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / den
    half = z * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / den
    return [round(max(0.0, center - half), 6), round(min(1.0, center + half), 6)]


def rate_obj(numerator: int, denominator: int, *, label: str) -> dict[str, Any]:
    if denominator <= 0:
        return {
            "label": label, "numerator": numerator, "denominator": denominator,
            "estimate": None, "ci95": None,
            "note": "分母为 0，不可估计；不使用 0/0 或补 0 伪装。",
        }
    return {
        "label": label, "numerator": numerator, "denominator": denominator,
        "estimate": round(numerator / denominator, 6),
        "ci95": wilson_interval(numerator, denominator),
        "ci_method": "Wilson score interval, 95% (naive Bernoulli over pooled items; ignores within-project clustering)",
    }


def _extract_official_config(value: dict[str, Any] | None) -> dict[str, Any]:
    value = value if isinstance(value, dict) else {}
    cfg_wrap = value.get("cfg") or {}
    cfg = cfg_wrap.get("config") if isinstance(cfg_wrap, dict) else None
    if not isinstance(cfg, dict):
        cfg = {}
    sp = (((cfg.get("Spacing") or {}).get("Safe Spacing") or {}).get("copperThickness1oz") or {})
    matrix = None
    tables = sp.get("tables")
    if isinstance(tables, dict):
        for k in ("1", 1, "copperThickness1oz"):
            t = tables.get(k)
            if isinstance(t, dict) and isinstance(t.get("content"), list):
                matrix = t["content"]
                break
    if matrix is None and isinstance(sp.get("table"), list):
        matrix = sp.get("table")
    tt_raw = None
    try:
        if matrix and matrix[0] and matrix[0][0] is not None:
            tt_raw = float(matrix[0][0])
    except (TypeError, ValueError, IndexError):
        tt_raw = None
    unit = str(sp.get("unit") or "").strip().lower()
    tt = None
    if tt_raw is not None:
        if unit in ("mm", "millimeter", "millimeters"):
            tt = tt_raw
        elif unit in ("mil", "mils"):
            tt = tt_raw * 0.0254
        elif unit in ("in", "inch", "inches"):
            tt = tt_raw * 25.4
        elif unit in ("um", "micron", "microns"):
            tt = tt_raw / 1000.0
    via_form = ((((cfg.get("Physics") or {}).get("Via Size") or {}).get("viaSize") or {}).get("form") or {})
    return {
        "name": (cfg_wrap.get("name") if isinstance(cfg_wrap, dict) else None) or value.get("cfgName"),
        "track_track_clearance_mm": tt,
        "track_track_clearance_raw": tt_raw,
        "track_track_clearance_unit": unit or None,
        "copperThickness1oz_isSetDefault": sp.get("isSetDefault"),
        "safe_spacing_status": sp.get("status"),
        "matrix_status": ((tables.get("1") or {}).get("status") if isinstance(tables, dict) and isinstance(tables.get("1"), dict) else None),
        "via_outer_min_mm": via_form.get("viaOuterdiameterMin"),
        "via_inner_min_mm": via_form.get("viaInnerdiameterMin"),
        "via_outer_max_mm": via_form.get("viaOuterdiameterMax"),
        "via_inner_max_mm": via_form.get("viaInnerdiameterMax"),
        "config_retrieved": bool(cfg),
    }


def normalize_case(case: dict[str, Any], raw_dir: Path) -> dict[str, Any]:
    """从 raw/<id>/ 的原始 JSON 规范化单工程结果（离线纯函数）。"""
    cid = case["id"]
    base = {
        "id": cid, "title": case.get("title"), "tier": case.get("tier"),
        "source": case.get("source"), "status": "ok",
        "official_complete": False, "doctor_valid": False,
        "comparable_single_pcb": False, "exclusion_reasons": [],
    }
    official_path = raw_dir / "official.json"
    if not official_path.is_file():
        base["status"] = "raw_missing"
        base["exclusion_reasons"] = ["official_raw_missing"]
        return base
    official = read_json(official_path)
    outer = official.get("invoke_response")
    value = outer.get("value") if isinstance(outer, dict) and outer.get("ok") is True else None
    api_result = value.get("result") if isinstance(value, dict) and isinstance(value.get("result"), dict) else None
    violations = api_result.get("violations") if isinstance(api_result, dict) and isinstance(api_result.get("violations"), list) else []
    state = api_result.get("state") if isinstance(api_result, dict) else None
    failed_items = api_result.get("failedItems") if isinstance(api_result, dict) else None
    total_count = api_result.get("totalCount") if isinstance(api_result, dict) else None
    official_complete, official_invalid_reasons = _judge_official_usable(outer)
    # judge requires outer.ok=true; also keep any transport failure reason
    if not official_complete and not official_invalid_reasons:
        official_invalid_reasons = ["unknown"]

    features_path = raw_dir / "project_features.json"
    features = read_json(features_path) if features_path.is_file() else {}
    run_meta_path = raw_dir / "run.json"
    run_meta = read_json(run_meta_path) if run_meta_path.is_file() else {}
    line_ids = set(str(x) for x in (features.get("line_track_ids") or []))
    pcb_count_official = value.get("pcbCount") if isinstance(value, dict) else None
    if not isinstance(pcb_count_official, int) and isinstance(value, dict) and isinstance(value.get("pcbs"), list):
        pcb_count_official = len(value["pcbs"])
    pcb_documents_doctor = (features.get("summary") or {}).get("pcb_documents")

    # Doctor aligned + default raw
    def load_doctor(name: str) -> tuple[dict[str, Any] | None, bool]:
        candidates = [raw_dir / name, raw_dir / (name + ".gz")]
        p = next((x for x in candidates if x.is_file()), None)
        if p is None:
            return None, False
        if p.name.endswith(".gz"):
            try:
                d = json.loads(gzip.decompress(p.read_bytes()).decode("utf-8"))
            except Exception:
                return None, False
        else:
            d = read_json(p)
        if isinstance(d, dict) and isinstance(d.get("summary"), dict) and isinstance(d.get("findings"), list) and isinstance(d.get("coverage"), dict):
            return d, True
        return None, False

    doctor, doctor_valid = load_doctor("doctor.json")
    doctor_default, doctor_default_valid = load_doctor("doctor-default.json")
    if not doctor_valid:
        official_invalid_reasons = official_invalid_reasons  # keep separately below

    # ---- Official categories / Track↔Track pairs ----
    categories: Counter[str] = Counter()
    tt_pairs_all: set[tuple[str, str]] = set()
    tt_pairs_line: set[tuple[str, str]] = set()
    tt_non_line: set[tuple[str, str]] = set()
    via_size_ids: set[str] = set()
    for v in violations:
        if not isinstance(v, dict):
            continue
        et = str(v.get("errorType") or "")
        rn = str(v.get("ruleName") or "")
        t1 = str(v.get("obj1Type") or "")
        t2 = str(v.get("obj2Type") or "")
        categories[f"{et} / {rn} / {t1}↔{t2}"] += 1
        if et == "Safe Spacing" and t1 == "Track" and t2 == "Track" and v.get("obj1") and v.get("obj2"):
            p = norm_pair(str(v["obj1"]), str(v["obj2"]))
            tt_pairs_all.add(p)
            if str(v["obj1"]) in line_ids and str(v["obj2"]) in line_ids:
                tt_pairs_line.add(p)
            else:
                tt_non_line.add(p)
        if et == "Via Size" or rn == "viaSize":
            if v.get("obj1"):
                via_size_ids.add(str(v["obj1"]))

    # ---- Doctor aligned E006 candidates ----
    doctor_pairs: set[tuple[str, str]] = set()
    pair_info: dict[tuple[str, str], dict[str, Any]] = {}
    e006_raw_count = 0
    if doctor_valid and doctor is not None:
        for f in doctor.get("findings", []):
            if not isinstance(f, dict) or f.get("rule_id") != "E006":
                continue
            e006_raw_count += 1
            ex = f.get("extra") or {}
            ids = ex.get("pair_ids") or []
            if not isinstance(ids, list) or len(ids) < 2:
                continue
            p = norm_pair(str(ids[0]), str(ids[1]))
            doctor_pairs.add(p)
            info = {
                "distance_mm": ex.get("distance_mm"),
                "threshold_mm": ex.get("threshold_mm"),
                "net_a": ex.get("net_a"),
                "net_b": ex.get("net_b"),
                "layer_id": ex.get("layer_id"),
                "line_a": ex.get("line_a"),
                "line_b": ex.get("line_b"),
            }
            old = pair_info.get(p)
            if old is None or (info["distance_mm"] is not None and (old.get("distance_mm") is None or info["distance_mm"] < old["distance_mm"])):
                pair_info[p] = info
    tp = doctor_pairs & tt_pairs_line
    fp = doctor_pairs - tt_pairs_line
    fn = tt_pairs_line - doctor_pairs

    # boundary band classification (descriptive; main rate remains unmatched/doctor candidates)
    boundary_fp: set[tuple[str, str]] = set()
    substantive_fp: set[tuple[str, str]] = set()
    missing_distance: set[tuple[str, str]] = set()
    for p in sorted(fp):
        info = pair_info.get(p) or {}
        dist = info.get("distance_mm")
        thr = info.get("threshold_mm")
        if not isinstance(thr, (int, float)):
            thr = OFFICIAL_THRESHOLD_MM
        if isinstance(dist, (int, float)):
            if abs(float(thr) - float(dist)) <= BOUNDARY_BAND_MM + 1e-12:
                boundary_fp.add(p)
            else:
                substantive_fp.add(p)
        else:
            missing_distance.add(p)

    doctor_summary = (doctor or {}).get("summary") or {}
    doctor_default_summary = (doctor_default or {}).get("summary") or {}
    doctor_errors = doctor_summary.get("error")
    doctor_default_errors = doctor_default_summary.get("error")
    doctor_gate_pass = bool(doctor_valid and doctor_errors == 0)
    doctor_default_gate_pass = bool(doctor_default_valid and doctor_default_errors == 0)

    # W004 vs official Via Size: related physical rule only, NOT an equivalent comparable domain.
    w004_via_ids: set[str] = set()
    w004_pad_count = 0
    if doctor_valid and doctor is not None:
        for f in doctor.get("findings", []):
            if not isinstance(f, dict) or f.get("rule_id") != "W004":
                continue
            ex = f.get("extra") or {}
            if ex.get("kind") == "via" and ex.get("track_id"):
                w004_via_ids.add(str(ex["track_id"]))
            elif ex.get("kind") == "pad":
                w004_pad_count += 1

    no_conn = sum(1 for v in violations if isinstance(v, dict) and v.get("errorType") == "No Connection")
    netlist_err = sum(1 for v in violations if isinstance(v, dict) and v.get("errorType") == "Netlist Error")
    warnings = doctor_summary.get("warning")
    errors = doctor_summary.get("error")
    info_count = doctor_summary.get("info")

    single_pcb = (
        official_complete and doctor_valid and pcb_count_official == 1
        and pcb_documents_doctor == 1 and isinstance(pcb_documents_doctor, int)
    )
    exclusion_reasons: list[str] = []
    if not official_complete:
        exclusion_reasons.append("official_incomplete_or_invalid:" + ",".join(official_invalid_reasons))
    if not doctor_valid:
        exclusion_reasons.append("doctor_invalid")
    if official_complete and doctor_valid:
        if pcb_count_official != 1 or pcb_documents_doctor != 1:
            exclusion_reasons.append(
                f"not_single_pcb(official={pcb_count_official},doctor_docs={pcb_documents_doctor})"
            )
        elif pcb_count_official != pcb_documents_doctor:
            exclusion_reasons.append("pcb_count_mismatch")

    # threshold sanity (uses aligned raw if any E006 finding exists)
    observed_thresholds: list[float] = []
    for info in pair_info.values():
        t = info.get("threshold_mm")
        if isinstance(t, (int, float)):
            observed_thresholds.append(float(t))
    config_truth = _extract_official_config(value)
    aligned_threshold = run_meta.get("doctor_aligned_threshold_mm")
    if not isinstance(aligned_threshold, (int, float)):
        aligned_threshold = None
    official_threshold = config_truth.get("track_track_clearance_mm")
    threshold_aligned = bool(
        isinstance(aligned_threshold, (int, float)) and isinstance(official_threshold, (int, float))
        and abs(float(aligned_threshold) - float(official_threshold)) <= 1e-9
    )

    out = {
        **base,
        "status": "ok",
        "source": case.get("source"),
        "manifest_project_tree_sha256": case.get("project_tree_sha256"),
        "type": case.get("type"),
        "official": {
            "state": state,
            "failedItems": failed_items,
            "totalCount": total_count,
            "violations_len": len(violations),
            "complete": official_complete,
            "invalid_reasons": official_invalid_reasons if not official_complete else [],
            "gate_pass": bool(official_complete and state == "passed"),
            "gate_label": ("pass" if state == "passed" and official_complete else ("fail" if official_complete else "inconclusive")),
            "pcb_count": pcb_count_official,
            "pcbs": value.get("pcbs") if isinstance(value, dict) else None,
            "opened_pcb": value.get("openedPcb") if isinstance(value, dict) else None,
            "doc_ready": value.get("docReady") if isinstance(value, dict) else None,
            "activated": value.get("activated") if isinstance(value, dict) else None,
            "api_error": value.get("error") if isinstance(value, dict) else None,
            "cfg_error": value.get("cfgErr") if isinstance(value, dict) else None,
            "config": config_truth,
            "categories": dict(sorted(categories.items())),
            "no_connection_count": no_conn,
            "netlist_error_count": netlist_err,
            "safe_spacing_track_track_all_pairs": len(tt_pairs_all),
            "safe_spacing_track_track_line_pairs": len(tt_pairs_line),
            "safe_spacing_track_track_non_line_pairs": len(tt_non_line),
            "via_size_count": sum(1 for v in violations if isinstance(v, dict) and (v.get("errorType") == "Via Size" or v.get("ruleName") == "viaSize")),
            "via_size_ids": sorted(via_size_ids),
        },
        "doctor": {
            "valid": doctor_valid,
            "default_valid": doctor_default_valid,
            "gate_pass": doctor_gate_pass,
            "gate_label": ("pass" if doctor_gate_pass else ("fail" if doctor_valid else "invalid")),
            "default_gate_pass": doctor_default_gate_pass,
            "error": errors,
            "warning": warnings,
            "info": info_count,
            "total_findings": doctor_summary.get("total_findings"),
            "default_error": doctor_default_errors,
            "default_warning": doctor_default_summary.get("warning"),
            "default_total_findings": doctor_default_summary.get("total_findings"),
            "by_rule": doctor_summary.get("by_rule") or {},
            "default_by_rule": doctor_default_summary.get("by_rule") or {},
            "coverage_status": (doctor or {}).get("coverage", {}).get("coverage_status"),
            "effective_config": (doctor or {}).get("coverage", {}).get("effective_config"),
            "aligned_threshold_mm": aligned_threshold,
            "aligned_threshold_matches_official_config": threshold_aligned,
            "aligned_config_sha256": run_meta.get("doctor_aligned_config_sha256"),
            "e006_raw_findings": e006_raw_count,
            "e006_pairs": len(doctor_pairs),
            "e006_thresholds_observed_mm": sorted(set(observed_thresholds)),
            "e006_default_pairs": int((doctor_default_summary.get("by_rule") or {}).get("clearance", 0)) if doctor_default_valid else None,
            "w004_via_candidates": len(w004_via_ids),
            "w004_pad_candidates": w004_pad_count,
            "w004_via_ids": sorted(w004_via_ids),
        },
        "project_features": {
            "pcb_documents": pcb_documents_doctor,
            "pcb_track_counts": features.get("pcb_track_counts"),
            "summary": features.get("summary"),
            "line_track_ids_count": len(line_ids),
        },
        "comparison": {
            "single_pcb_counts_match": bool(single_pcb),
            "e006_comparable": bool(single_pcb and doctor_valid and doctor is not None and threshold_aligned),
            "doctor_candidates": len(doctor_pairs),
            "official_line_track_track_pairs": len(tt_pairs_line),
            "TP": len(tp),
            "FP_official_unmatched": len(fp),
            "FN_official_not_reported_by_doctor": len(fn),
            "TP_pairs": [list(x) for x in sorted(tp)],
            "FP_pairs": [list(x) for x in sorted(fp)],
            "FN_pairs": [list(x) for x in sorted(fn)],
            "boundary_band_mm": BOUNDARY_BAND_MM,
            "FP_within_boundary_band": len(boundary_fp),
            "FP_substantive_outside_band": len(substantive_fp),
            "FP_missing_distance": len(missing_distance),
            "FP_boundary_details": [
                {"pair": list(p), **pair_info.get(p, {})} for p in sorted(boundary_fp)
            ],
            "FP_substantive_details": [
                {"pair": list(p), **pair_info.get(p, {})} for p in sorted(substantive_fp)
            ],
            "w004_vs_official_via_size_overlap": len(w004_via_ids & via_size_ids),
            "w004_via_only": len(w004_via_ids - via_size_ids),
            "official_via_size_only": len(via_size_ids - w004_via_ids),
        },
        "official_complete": official_complete,
        "doctor_valid": doctor_valid,
        "doctor_default_valid": doctor_default_valid,
        "comparable_single_pcb": single_pcb,
        "doctor_gate_pass": doctor_gate_pass,
        "doctor_default_gate_pass": doctor_default_gate_pass,
        "exclusion_reasons": exclusion_reasons,
    }
    # sanity: no findings should never be silently treated as invalid DRC
    if not official_complete:
        out["comparison"].update({"TP": 0, "FP_official_unmatched": 0, "FN_official_not_reported_by_doctor": 0,
                                   "e006_comparable": False})
    if not threshold_aligned:
        out["doctor"]["alignment_note"] = "aligned_threshold_missing_or_not_equal_to_official_project_matrix"
    return out


def _aggregate(cases: list[dict[str, Any]], tiers: set[str], *, gate_key: str = "doctor_gate_pass") -> dict[str, Any]:
    selected = [c for c in cases if c.get("tier") in tiers and c.get("status") == "ok"]
    usable = [c for c in selected if c.get("comparable_single_pcb")]
    # Project-level gate (only conclusive single-PCB cases)
    both_pass = both_fail = doc_fail_off_pass = doc_pass_off_fail = 0
    gate_den = 0
    for c in usable:
        if not (c.get("official_complete") and c.get("doctor_valid")):
            continue
        gate_den += 1
        op = bool(c["official"]["gate_pass"])
        dp = bool(c.get(gate_key))
        if op and dp:
            both_pass += 1
        elif not op and not dp:
            both_fail += 1
        elif not op and dp:
            doc_pass_off_fail += 1
        else:
            doc_fail_off_pass += 1
    agree = both_pass + both_fail
    gate = {
        "n_cases": gate_den,
        "both_pass": both_pass,
        "both_fail": both_fail,
        "doctor_pass_official_fail": doc_pass_off_fail,
        "doctor_fail_official_pass": doc_fail_off_pass,
        "agreement": rate_obj(agree, gate_den, label="project-level binary gate agreement"),
        "official_pass_count": both_pass + doc_fail_off_pass,
        "doctor_pass_count": both_pass + doc_pass_off_fail,
        "official_fail_count": both_fail + doc_pass_off_fail,
        "doctor_fail_count": both_fail + doc_fail_off_pass,
        "definition": "official gate: complete result and state=='passed'; Doctor gate: valid JSON and summary.error==0; both require single-PCB count match",
    }
    # Object-level E006 comparable domain
    e006_cases = [c for c in usable if c.get("comparison", {}).get("e006_comparable")]
    D = sum(c["comparison"]["doctor_candidates"] for c in e006_cases)
    O = sum(c["comparison"]["official_line_track_track_pairs"] for c in e006_cases)
    TP = sum(c["comparison"]["TP"] for c in e006_cases)
    FP = sum(c["comparison"]["FP_official_unmatched"] for c in e006_cases)
    FN = sum(c["comparison"]["FN_official_not_reported_by_doctor"] for c in e006_cases)
    boundary_fp = sum(c["comparison"]["FP_within_boundary_band"] for c in e006_cases)
    substantive_fp = sum(c["comparison"]["FP_substantive_outside_band"] for c in e006_cases)
    missing_fp = sum(c["comparison"]["FP_missing_distance"] for c in e006_cases)
    union = TP + FP + FN
    object_metrics = {
        "n_cases": len(e006_cases),
        "case_ids": [c["id"] for c in e006_cases],
        "excluded_from_e006_domain": sorted(
            c["id"] for c in usable
            if c.get("comparison", {}).get("e006_comparable") is not True
        ),
        "doctor_candidates": D,
        "official_line_track_track_pairs": O,
        "TP": TP, "FP_official_unmatched": FP, "FN_official_not_reported_by_doctor": FN,
        "FP_within_boundary_band_0p001mm": boundary_fp,
        "FP_substantive_outside_band": substantive_fp,
        "FP_missing_distance": missing_fp,
        "official_reference_fp_rate": rate_obj(FP, D, label="official-unmatched Doctor candidates / all comparable Doctor candidates"),
        "precision_vs_official": rate_obj(TP, D, label="TP / all comparable Doctor candidates"),
        "recall_of_official_positives": rate_obj(TP, O, label="TP / official LINE↔LINE Track pairs"),
        "miss_rate_of_official_positives": rate_obj(FN, O, label="FN / official LINE↔LINE Track pairs"),
        "substantive_unmatched_rate_of_doctor_candidates": rate_obj(substantive_fp, D, label="unmatched Doctor candidates outside ±0.001mm threshold band / all comparable Doctor candidates"),
        "boundary_band_mm": BOUNDARY_BAND_MM,
        "jaccard_overlap": (round(TP / union, 6) if union else None),
        "jaccard_denominator_union": union,
        "definition": "E006 LINE↔LINE candidates vs official Safe Spacing where both obj types are Track and both IDs are in Doctor IR LINE track-id set; official DRC must be complete; single-PCB only; Doctor threshold aligned to official project matrix Track↔Track value",
    }
    # W004 vs Via Size descriptive
    w004_cases = [c for c in usable if c.get("doctor_valid")]
    w004 = {
        "n_cases": len(w004_cases),
        "doctor_w004_via_candidates": sum(c["doctor"]["w004_via_candidates"] for c in w004_cases),
        "doctor_w004_pad_candidates": sum(c["doctor"]["w004_pad_candidates"] for c in w004_cases),
        "official_via_size_violations": sum(c["official"]["via_size_count"] for c in w004_cases),
        "via_id_overlap": sum(c["comparison"]["w004_vs_official_via_size_overlap"] for c in w004_cases),
        "doctor_via_only": sum(c["comparison"]["w004_via_only"] for c in w004_cases),
        "official_via_size_only": sum(c["comparison"]["official_via_size_only"] for c in w004_cases),
        "comparable_for_fp_rate": False,
        "note": "官方 DRC 没有 annular-ring 谓词；Via Size 检查外径/孔径最小最大值，与 W004 的 (外径-孔径)/2 < 阈值不是同一规则，仅作相关物理规则重叠描述，不计误报率。",
    }
    return {
        "tiers": sorted(tiers),
        "selected_cases": len(selected),
        "excluded_or_incomplete_cases": sorted(c["id"] for c in selected if c["id"] not in {u["id"] for u in usable}),
        "gate": gate,
        "gate_doctor_default_sensitivity": {
            "n_cases": gate_den,
            "agreement": rate_obj(
                sum(1 for c in usable if bool(c["official"]["gate_pass"]) == bool(c.get("doctor_default_gate_pass"))),
                gate_den, label="project gate agreement using unmodified default Doctor config",
            ),
        },
        "e006_object": object_metrics,
        "w004_auxiliary": w004,
    }


def build_summary(manifest: dict[str, Any], raw_root: Path, manifest_path: Path | None = None) -> dict[str, Any]:
    cases_norm: list[dict[str, Any]] = []
    for case in manifest["cases"]:
        raw_dir = raw_root / case["id"]
        if not (raw_dir / "official.json").is_file():
            rec = {
                "id": case["id"], "title": case.get("title"), "tier": case.get("tier"),
                "source": case.get("source"), "status": "raw_missing",
                "official_complete": False, "doctor_valid": False, "comparable_single_pcb": False,
                "exclusion_reasons": ["official_raw_missing"],
            }
        else:
            try:
                rec = normalize_case(case, raw_dir)
            except Exception as exc:  # keep a case failure visible rather than crash whole summary
                rec = {
                    "id": case["id"], "title": case.get("title"), "tier": case.get("tier"),
                    "source": case.get("source"), "status": "normalize_error",
                    "normalize_error": f"{type(exc).__name__}: {exc}",
                    "official_complete": False, "doctor_valid": False, "comparable_single_pcb": False,
                    "exclusion_reasons": ["normalize_error"],
                }
        cases_norm.append(rec)
    tiers: Counter[str] = Counter(c.get("tier") for c in manifest["cases"])
    everything = set(tiers)
    primary = {"primary_independent"}
    reference = {"official_reference"}
    secondary = {"secondary_same_repo"}
    agg = {
        "primary_independent": _aggregate(cases_norm, primary),
        "primary_excluding_cube10_sensitivity": _aggregate(
            [c for c in cases_norm if c.get("id") != "cube10-usb-hub"], primary
        ),
        "official_reference": _aggregate(cases_norm, reference),
        "secondary_same_repo": _aggregate(cases_norm, secondary),
        "all_public_cases": _aggregate(cases_norm, everything),
        "primary_plus_reference": _aggregate(cases_norm, primary | reference),
    }
    # pooled all descriptors
    doctor_rule_totals: Counter[str] = Counter()
    doctor_default_rule_totals: Counter[str] = Counter()
    official_category_totals: Counter[str] = Counter()
    for c in cases_norm:
        if c.get("status") != "ok":
            continue
        for k, v in (c.get("doctor", {}).get("by_rule") or {}).items():
            if isinstance(v, int):
                doctor_rule_totals[k] += v
        for k, v in (c.get("doctor", {}).get("default_by_rule") or {}).items():
            if isinstance(v, int):
                doctor_default_rule_totals[k] += v
        for k, v in (c.get("official", {}).get("categories") or {}).items():
            if isinstance(v, int):
                official_category_totals[k] += v
    env_path = raw_root / "environment.json"
    environment = read_json(env_path) if env_path.is_file() else None
    config_path = DEFAULT_CONFIG
    summary = {
        "schema_version": "eprj3-doctor.official-drc-benchmark.summary/v1",
        "benchmark": manifest.get("name"),
        "generated_at": utc_now(),
        "manifest_path": "benchmarks/official-drc-vs-doctor/manifest.json",
        "manifest_sha256": sha256_file(manifest_path) if manifest_path and manifest_path.is_file() else None,
        "doctor_config_template_path": (config_path.relative_to(REPO).as_posix() if config_path.is_file() else None),
        "doctor_config_template_sha256": sha256_file(config_path) if config_path.is_file() else None,
        "doctor_config_policy": "每个工程实跑时按官方 getCurrentRuleConfiguration() 的当前 Safe Spacing.copperThickness1oz 值（含 unit 换算 mil→mm）生成 raw/<id>/doctor-config.json，再以 --config 覆盖 Doctor clearance.min_clearance_mm；doctor-official-threshold.json 仅作 0.10199878mm 默认 Two Layers 配置的参考模板。",
        "manifest_summary": {
            "total_cases": len(manifest["cases"]),
            "tiers": dict(tiers),
            "independent_source_repositories": len({
                c["source"].get("repository") or c["source"]["url"]
                for c in manifest["cases"] if c.get("tier") == "primary_independent"
            }),
            "primary_independent_cases": tiers.get("primary_independent", 0),
            "note": "主样本按独立公开仓库去重（每仓一案）；secondary_same_repo 的 6 案不增加独立来源数。",
        },
        "environment": environment,
        "constants": {
            "default_two_layer_track_track_threshold_mm": OFFICIAL_THRESHOLD_MM,
            "doctor_alignment": "per-project actual official current matrix value after unit conversion; see raw/<id>/doctor-config.json and case.doctor.aligned_threshold_mm",
            "boundary_band_mm": BOUNDARY_BAND_MM,
        },
        "metric_definitions": {
            "official_complete": "outer.ok==true 且 value.error 为空、value.result.state∈{passed,failed}、failedItems==0、violations 为数组、totalCount==len(violations)。failed 表示检查完整且存在违规，不是检查失败。",
            "official_gate": "official_complete 且 state=='passed' 才为 pass；incomplete/timeout/failedItems>0 为 inconclusive，不算 pass。",
            "doctor_gate": "Doctor JSON 有效且 summary.error==0 才为 pass；warning/info 不阻断。",
            "gate_agreement": "单 PCB 且双方有效的工程中，(双方 pass + 双方 fail)/N；Wilson 95% CI。所有工程皆 fail 时 100% 一致但无区分力，不能据此称准确率高。",
            "e006_comparable_domain": "Doctor E006 候选对象对 vs 官方 errorType=='Safe Spacing' 且双方 objType=='Track' 且两个 ID 均属于 Doctor IR 的 LINE 轨迹集合的对象对；排除焊盘/板框/铺铜等非 LINE↔LINE 对象；仅完整官方结果且单 PCB；Doctor min_clearance_mm 按项目当前官方矩阵值（含单位换算）逐案覆盖，要求对齐值在 1e-9mm 内等于官方值。",
            "official_reference_fp_rate": "官方未同报的 Doctor E006 可比候选对数 / 全部 Doctor E006 可比候选对数。这里把官方 DRC 当参照，不预设有绝对真值；另披露阈值边界带与人工裁决。",
            "precision_vs_official": "TP / 全部 Doctor E006 可比候选对数。",
            "recall_of_official_positives": "TP / 官方 LINE↔LINE Track 正例对数；官方正例总数为 0 时不可估计（null），不写 0% 或 100%。",
            "boundary_band": "Doctor 候选报告 distance_mm 与生效 threshold_mm 的差绝对值 ≤0.001mm；用于识别浮点/坐标精度/阈值边界型差异，不替代主口径 official_reference_fp_rate。",
            "wilson_ci": "二项比例 Wilson score 95% CI，pooled items 粒度；忽略工程内聚类，是保守/朴素区间，不应当成制造公差意义上的显著性检验。",
        },
        "aggregates": agg,
        "descriptive_totals": {
            "doctor_by_rule_aligned": dict(sorted(doctor_rule_totals.items())),
            "doctor_by_rule_default": dict(sorted(doctor_default_rule_totals.items())),
            "official_categories": dict(sorted(official_category_totals.items())),
        },
        "cases": cases_norm,
    }
    adj_path = raw_root.parent / "adjudications.json"
    if not adj_path.is_file():
        adj_path = DEFAULT_ADJUDICATIONS
    if adj_path.is_file():
        summary["adjudications"] = read_json(adj_path)
    return summary


# ---------------------------- Markdown report ----------------------------

def pct(num: int, den: int) -> str:
    return f"{100.0 * num / den:.1f}%" if den else "N/A"


def fmt_rate(rate: dict[str, Any] | None) -> str:
    if not rate:
        return "—"
    den = rate.get("denominator", 0)
    num = rate.get("numerator", 0)
    est = rate.get("estimate")
    if est is None:
        return f"{num}/{den}（N/A，分母 0）"
    lo, hi = rate.get("ci95") or [None, None]
    return f"{num}/{den} = {100*est:.1f}%（Wilson 95% CI {100*lo:.1f}%–{100*hi:.1f}%）"


def _short_sha(s: str | None) -> str:
    return (s or "")[:10]


def _tier_label(t: str) -> str:
    return {
        "primary_independent": "主样本·独立来源",
        "official_reference": "官方参考样例",
        "secondary_same_repo": "同仓库其它设计",
    }.get(t or "", t or "")


def render_report(summary: dict[str, Any], *, prefix: str = "") -> str:
    """生成中文 Markdown；prefix 用于从 docs/ 指向 benchmark raw 的相对前缀。"""
    def raw_link(cid: str, name: str) -> str:
        return f"{prefix}raw/{cid}/{name}"

    agg = summary["aggregates"]
    p = agg["primary_independent"]
    g = p["gate"]
    o = p["e006_object"]
    w = p["w004_auxiliary"]
    env = summary.get("environment") or {}
    doc = env.get("doctor") or {}
    off = env.get("official") or {}
    off_value = (((off.get("doctor") or {}).get("value")) if isinstance(off.get("doctor"), dict) else {}) or {}
    mode_val = (((off.get("mode") or {}).get("value")) if isinstance(off.get("mode"), dict) else {}) or {}
    ms = summary["manifest_summary"]
    lines: list[str] = []
    A = lines.append
    A("# EPRJ3 Doctor｜公开原生工程官方 DRC × Doctor 基准")
    A("")
    A(f"- **生成时间（UTC）**：{summary.get('generated_at')}")
    A(f"- **清单**：[`benchmarks/official-drc-vs-doctor/manifest.json`](../benchmarks/official-drc-vs-doctor/manifest.json)（SHA256 `{_short_sha(summary.get('manifest_sha256'))}…`，完整值见 `summary.json`）")
    A(f"- **机器可读汇总**：[`benchmarks/official-drc-vs-doctor/summary.json`](../benchmarks/official-drc-vs-doctor/summary.json)")
    A(f"- **原始数据目录**：[`benchmarks/official-drc-vs-doctor/raw/`](../benchmarks/official-drc-vs-doctor/raw/)（脱敏；每案 `official.json` / `doctor.json`（单案 >5MB 时无损存为 `doctor.json.gz`） / `doctor-default.json` / `project_features.json` / `run.json` / `doctor-config.json`）")
    A(f"- **测量对象**：eprj3-doctor 当前工作树 `src/`（{doc.get('version')}），嘉立创 EDA 专业版桌面客户端 4.1.123 内置 CLI，`eda.pcb_Drc.checkDetailed({{includeGroups:true}})`。")
    A("- **不含模型输出**：所有指标均来自固定版本客户端/Doctor 的实测 JSON；校准说明与人工复核单独列出，不混入原始 API 结果。")
    A("")
    A("## 1. 一页 headline（主样本 = 独立公开仓库，每仓一案）")
    A("")
    A(f"- **样本可用性**：清单 {ms['total_cases']} 案（独立仓库主样本 N={ms['primary_independent_cases']}；官方格式参考 1 案；同仓库其它设计 6 案）。主样本中单 PCB 且官方结果完整的可比工程 **{g['n_cases']} 个**；多 PCB 或失败/未就绪者在 §5 单列。其中 3 个工程官方当前配置不是默认 Two Layers（`esp32-weather-station` 表格 5 mil→0.127mm、`cube10-usb-hub` 0.09500108mm、`audio-eq` 0.3999992mm），已按各工程实际当前矩阵及单位换算逐案对齐 Doctor。")
    A(f"- **项目级门禁二分类一致率**：{fmt_rate(g['agreement'])}。其中双方 pass {g['both_pass']}，双方 fail {g['both_fail']}，Doctor pass/官方 fail {g['doctor_pass_official_fail']}，Doctor fail/官方 pass {g['doctor_fail_official_pass']}。这是粗粒度门禁方向指标：双方都有较多 fail 时，一致率本身不证明逐条规则正确、误报低或制造可签核。")
    A(f"- **可比对象域（仅 E006 LINE↔LINE vs 官方 Safe Spacing Track↔Track）**：纳入 {o['n_cases']} 个工程；Doctor 候选 **{o['doctor_candidates']}** 对，官方同口径正例 **{o['official_line_track_track_pairs']}** 对；TP={o['TP']}，官方未同报 FP={o['FP_official_unmatched']}，Doctor 未同报 FN={o['FN_official_not_reported_by_doctor']}。")
    if o['doctor_candidates'] == 0 and o['official_line_track_track_pairs'] == 0:
        A("  - **v0.3.2 校准结果：双方候选都为 0。** v0.3.1 基线在该域曾有 47 个 Doctor 未同报候选；v0.3.2 加入 0.0005mm 半显示步长容差，并过滤长度小于 0.002mm 的近零 LINE 源片段后重跑，上述 31 对舍入边界与 16 对涉及官方未加载极短 LINE 的候选均不再产生。这里没有官方正例可检验召回，不能把 0 候选解读为高准确率或与官方 DRC 等价。")
    A(f"  - 官方参照误报率（FP/Doctor 候选，主口径）：**{fmt_rate(o['official_reference_fp_rate'])}**。")
    A(f"  - 精确率 vs 官方：{fmt_rate(o['precision_vs_official'])}；官方正例召回率：{fmt_rate(o['recall_of_official_positives'])}；漏报率：{fmt_rate(o['miss_rate_of_official_positives'])}；Jaccard 重合：{o['jaccard_overlap'] if o['jaccard_overlap'] is not None else 'N/A'}（union={o['jaccard_denominator_union']}）。")
    A(f"  - 差异敏感计数：官方未同报候选 **{o['FP_official_unmatched']}** 对，其中边界带内 {o['FP_within_boundary_band_0p001mm']}、边界带外 {o['FP_substantive_outside_band']}；无候选时比例按 N/A，不把 0/0 写成 0%。v0.3.1 基线历史裁决与 v0.3.2 复核见 §4。")
    _sens = agg.get("primary_excluding_cube10_sensitivity")
    if _sens:
        so = _sens["e006_object"]
        A(f"  - 临时敏感性（仅作探索、非主口径）：若去掉自定义配置/超短线段争议案 `cube10-usb-hub`，E006 候选 {so['doctor_candidates']}、官方正例 {so['official_line_track_track_pairs']}、未同报 {so['FP_official_unmatched']}、边界带内 {so['FP_within_boundary_band_0p001mm']}、边界带外 {so['FP_substantive_outside_band']}；样本更小且为事后敏感性，不替代主数字。")
    A(f"- **W004 孔环（辅助、不是误报率）**：Doctor 报过孔候选 {w['doctor_w004_via_candidates']} 个、焊盘候选 {w['doctor_w004_pad_candidates']} 个；官方 Via Size 违规 {w['official_via_size_violations']} 个；按对象 ID 重叠 {w['via_id_overlap']}。官方 DRC 无 annular-ring 规则、官方 DFM API 在本机构建不可用（`EXECUTION_ERROR/UNSUPPORTED`），故 W004 **不计误报率**。")
    def agg_o(Agg: dict[str, Any], label: str) -> None:
        gg, oo = Agg["gate"], Agg["e006_object"]
        A(f"| {label} | {gg['n_cases']} | {gg['both_pass']}/{gg['both_fail']}/{gg['doctor_pass_official_fail']}/{gg['doctor_fail_official_pass']} | {fmt_rate(gg['agreement'])} | {oo['doctor_candidates']} | {oo['official_line_track_track_pairs']} | {oo['TP']} | {oo['FP_official_unmatched']} | {oo['FN_official_not_reported_by_doctor']} | {fmt_rate(oo['official_reference_fp_rate'])} |")
    A("")
    A("| 分层 | 可比工程 n | 门禁 双pass/双fail/Dr.pass&Off.fail/Dr.fail&Off.pass | 门禁一致率 | Dr E006 候选 | 官方 Track↔Track | TP | FP | FN | 官方参照 FP 率 |")
    A("|---|---:|---|---|---:|---:|---:|---:|---:|---|")
    agg_o(p, "主样本·独立仓库")
    agg_o(agg["official_reference"], "官方格式参考")
    agg_o(agg["secondary_same_repo"], "同仓库其它设计")
    agg_o(agg["all_public_cases"], "全部清单案（仅单 PCB 完整）")
    A("")
    A("> 主数字只取第一行（独立公开仓库、每仓一案、单 PCB、官方结果完整）。官方 `state=failed` 是“检查完整且有违规”的状态，不是检查失败；`failedItems=0` 才表示没有规则执行失败。")
    A("")
    A("## 2. 样本、版本与来源")
    A("")
    A("### 2.1 运行环境")
    A("")
    A("| 项目 | 实测 |")
    A("|---|---|")
    A(f"| Doctor 版本 | `{doc.get('version')}`（当前工作树 `src/`；不是旧 pip console script） |")
    A(f"| Python | `{doc.get('python_version')}`（venv，`{doc.get('python_executable')}`） |")
    A(f"| Doctor repo git HEAD | `{doc.get('git_head')}`；src dirty=`{doc.get('src_dirty') or '否'}`；src tree SHA256 `{doc.get('source_tree_sha256')}` |")
    A(f"| 官方客户端 | `{off.get('version_header')}`；bridge `{off_value.get('bridgeVersion')}`；versionMatch={off_value.get('versionMatch')}；mode `{mode_val.get('mode')}` |")
    A(f"| 官方 DRC API | `eda.pcb_Drc.checkDetailed({{includeGroups:true}})`（beta；返回 state/totalCount/failedItems/violations/groups） |")
    A(f"| DFM API 探针 | `{json.dumps((off.get('dfm_availability_probe') or {}).get('error') or {}, ensure_ascii=False)[:240]}`（不可用，未把 DFM 结果冒充 DRC） |")
    A(f"| Doctor 对齐配置 | 逐案 `raw/<id>/doctor-config.json`（SHA256 见各案 `run.json`），按官方当前矩阵值及单位动态生成，只覆盖 `clearance.min_clearance_mm`；`{summary.get('doctor_config_template_path')}`（SHA256 `{summary.get('doctor_config_template_sha256')}`）仅作默认 0.10199878mm 模板 |")
    A("")
    A("### 2.2 工程清单（全部为公开原生 `.eprj3` 文件夹工程；不 vendor 第三方源码）")
    A("")
    A("| 案 id | 层级 | 仓库（URL） | 固定 commit | subdir | 许可事实 | 文件树 SHA256（前 16） |")
    A("|---|---|---|---|---|---|---|")
    for c in summary["cases"]:
        src = c.get("source") or {}
        md = next((x for x in [] if False), None)
        A(f"| `{c['id']}` | {_tier_label(c.get('tier'))} | {src.get('url')} | `{src.get('commit')}` | `{src.get('subdir')}` | {src.get('license')} | `{_short_sha(c.get('manifest_project_tree_sha256'))}…` |")
    A("")
    A("- 许可列是来源仓库许可证的实测/未声明事实；**未声明不等于可再分发**，本仓只保存下载器、清单、派生测量结果与必要诊断摘录，不复制第三方工程内容。完整证据文字在 `manifest.json` 的 `license_evidence`。")
    A("- 独立样本定义：`primary_independent` 每仓一案；`linxi27667/agent-eda-flow` 只取 `case1-555` 计入独立来源，其余 6 个路径列 `secondary_same_repo` 不增加 N；`easyeda/easyeda-eprj3-format` 是官方格式样例，单列 `official_reference` 不计独立产品。")
    A("- 公开检索于 2026-12-18；先用 GitHub 仓库搜索、浅克隆 `--filter=blob:none --no-checkout` 枚举树，只保留 HEAD 中存在原生 `.eprj3` 且含实际 `.epcb2` 的工程。大量候选只含 `.epro2/.epro/.eprj` 或压缩包，未拿来充数；已见但不满足展开原生 `.eprj3` 的候选（如仅 `.zip` 的 `daiz95526-lang/cassell-college-pcb-card`、仅原理图无 PCB 的样例）不计入。")
    A("")
    A("## 3. 方法、口径与指标定义")
    A("")
    A("### 3.1 运行与完整性检查")
    A("")
    A("1. **可复现拉取**：按 URL + 40 位 commit SHA 以 `git archive` 导出 `subdir`，计算文件树 SHA256（相对路径 bytes‖文件 SHA256 再聚合，跳过 `.git`），与 manifest 比对；不修改原始克隆。实际测量再把工程复制到一次性工作目录。")
    A("2. **Doctor**：用 venv Python + `PYTHONPATH=<repo>/src` 执行 `python -m eprj3_doctor.cli check <copy> --format json`；`--config raw/<id>/doctor-config.json` 仅把 E006 `min_clearance_mm` 对齐到该工程官方当前矩阵换算后的 mm 值（默认 Two Layers 0.10199878mm；自定义配置按原表和 unit 换算），保存完整 `summary|findings|coverage` 原样 JSON；另跑未改默认配置作敏感性。Doctor 退出码 1 表示存在 error 级发现，不等于进程失败；JSON 无效才算测量无效。")
    A("3. **官方客户端**：`open --headless true` 打开一次性副本后，调用 JS 依次 `dmt_Project.getCurrentProjectInfo/waitForReady`、`dmt_Pcb.getAllPcbsInfo`、`dmt_EditorControl.openDocument/waitForDocumentReady/activateDocument`（打开并等待首个 PCB 文档就绪），读取 `getCurrentRuleConfigurationName/getCurrentRuleConfiguration/getAllRuleConfigurations` 名称列表，最后 `pcb_Drc.checkDetailed({includeGroups:true})`。保存实际规则矩阵、所有 groups 与 violations。")
    A("4. **会话礼仪**：只关闭本脚本创建的 `sessionId`（`session close --session <id> --destroy true`）；不执行 `stop/abort/activate`，不关闭 `origin=user` 或其他 runner 的会话；启动/调用竞争时等待重试，最多 3 次。")
    A("5. **失败语义**：`INCOMPLETE_RESULT`、`value.error` 非空、`state∈{notChecked,checking,incomplete}`、`failedItems>0`、`totalCount != len(violations)`、超时/非 JSON → `official_complete=false`，不当作 pass、不纳入工程门禁或对象指标。`state=failed && failedItems==0` 是完整结果。")
    A("6. **官方配置（重要）**：逐案读取 `getCurrentRuleConfigurationName()` 与 `getCurrentRuleConfiguration()`；17 案为 `JLCPCB Capability(Two Layers Board)`，当前 `Safe Spacing.copperThickness1oz.tables['1'].content[0][0]` = **0.10199878**（unit=mm）；但 `esp32-weather-station` 为 `自定义配置`（表格 5，unit=mil→**0.127mm**）、`cube10-usb-hub` 为 `自定义配置1`（**0.09500108**，unit=mm）、`audio-eq` 配置名空（**0.3999992**，unit=mm）。本基准不假定默认配置，不擅自切 profile，逐案按实际 unit 换算后生成 Doctor 对齐配置；W004/其它规则未改。")
    A("")
    A("### 3.2 规则映射：什么能比、什么绝不拿来算误报")
    A("")
    A("| Doctor 规则 | 官方 DRC 对应/相关项 | 是否进入本基准主误报率 | 说明 |")
    A("|---|---|---|---|")
    A("| E006 走线铜边间距（仅同导电层异网 LINE↔LINE） | `Safe Spacing`，且双方 `objType=='Track'` 且 ID 都在 Doctor IR LINE 集 | **是（唯一对象级主域）** | 阈值逐案对齐官方当前矩阵（默认 0.10199878mm；自定义配置按实际 unit 换算）。官方 `Track↔SMD Pad`、`Board Outline↔Line/铜线`、Via/Pad、Other Spacing 等不在 E006 范围，不计 FN/FP |")
    A("| W004 孔环不足（仅同心圆孔电镀焊盘/过孔） | 官方 DRC 无 annular-ring 规则；`Via Size` 仅查外径/内径上下限 | 否（仅辅助重叠） | `(外径-孔径)/2 < 0.15mm` 与 Via Size 上下限不是同一谓词；DFM API 本机不可用。W004 全部 warning 不纳入误报分母 |")
    A("| E001 未连接网络/悬空 | 官方 `No Connection` | 否（语义/粒度不同） | Doctor 含原理图悬空引脚与 PCB 未分配/单端网络；官方 No Connection 是连通性检查。只作描述 |")
    A("| E005 原理图-PCB 位号一致 | 官方 `Netlist Error / Import Changes` | 否 | Doctor 只比位号集合，官方比整网表；不能对象级对齐，只作工程信号描述 |")
    A("| E002/E003/E004/W001/W002/W003/W005 | 无同口径官方 DRC violation | 否 | 不在本基准对象域，不因官方未报而算误报；W005 默认 disabled；E004 电流启发与官方最小线宽不同义 |")
    A("")
    A("### 3.3 指标精确定义")
    A("")
    for k in ("official_complete", "official_gate", "doctor_gate", "gate_agreement", "e006_comparable_domain",
              "official_reference_fp_rate", "precision_vs_official", "recall_of_official_positives",
              "boundary_band", "wilson_ci"):
        A(f"- **{k}**：{summary['metric_definitions'][k]}")
    A("")
    A("- 不把不同范围差异叫误报：对官方 Safe Spacing 中焊盘/板框等违规，Doctor E006 不覆盖，既不记 FN，也不因 Doctor 未报而算漏检；对 Doctor 的 E001/E005/W004 等，官方未启用/规则不同义，不以官方为真值计误报。")
    A("- **主误报率是参照指标**：它定义为官方 DRC 同口径未同报比例；无候选时报告 N/A。v0.3.2 已按测量边界校准比较与加载过滤，仍不把有限 E006 外推为完整官方 DRC 或制造正确率。")
    A("")
    A("## 4. 对象级候选、校准与人工复核（E006 / 官方 Track↔Track）")
    A("")
    A("### 4.1 主样本中 Doctor-only 候选的逐案汇总")
    A("")
    A("| 案 id | Doctor E006 候选 | 官方 LINE↔LINE Track 对 | TP | FP(官方未同报) | FN | 边界带内 FP ≤0.001mm | 实质未同报 | W004过孔候选 / 官方ViaSize / ID重叠 |")
    A("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for c in summary["cases"]:
        if c.get("tier") != "primary_independent" or c.get("status") != "ok":
            continue
        cmp_ = c.get("comparison") or {}
        A(f"| `{c['id']}` | {cmp_.get('doctor_candidates', 0)} | {cmp_.get('official_line_track_track_pairs', 0)} | {cmp_.get('TP', 0)} | {cmp_.get('FP_official_unmatched', 0)} | {cmp_.get('FN_official_not_reported_by_doctor', 0)} | {cmp_.get('FP_within_boundary_band', 0)} | {cmp_.get('FP_substantive_outside_band', 0)} | {c['doctor'].get('w004_via_candidates')} / {c['official'].get('via_size_count')} / {cmp_.get('w004_vs_official_via_size_overlap')} |")
    A("")
    adj = summary.get("adjudications") or {}
    if adj:
        A("### 4.2 v0.3.2 复核与历史校准证据（来自 `adjudications.json`）")
        A("")
        if adj.get("summary"):
            A(adj.get("summary"))
            A("")
        A("| 案 id | 候选对数 | 边界带内数 | 实质未同报数 | 复核分类 | 复查证据/说明 |")
        A("|---|---:|---:|---:|---|---|")
        for r in adj.get("case_review") or []:
            A(f"| `{r.get('case_id')}` | {r.get('candidate_pairs', '—')} | {r.get('boundary_candidates', '—')} | {r.get('substantive_candidates', '—')} | {r.get('classification', '')} | {r.get('evidence', '')} |")
        A("")
        for note in adj.get("notes") or []:
            A(f"- {note}")
        A("")
    else:
        A("### 4.2 人工复核")
        A("")
        A("`adjudications.json` 未提供；本节为空，不以自动结果冒充人工裁决。")
        A("")
    A("### 4.3 官方违规构成（说明口径边界，不计入 E006 误报/漏报）")
    A("")
    A("| 案 id | 官方 state / failedItems / total | 官方违规分类计数 |")
    A("|---|---|---|")
    for c in summary["cases"]:
        if c.get("tier") != "primary_independent" or c.get("status") != "ok":
            continue
        o = c.get("official") or {}
        cats = "; ".join(f"{k}×{v}" for k, v in (o.get("categories") or {}).items()) or "—"
        A(f"| `{c['id']}` | {o.get('state')} / {o.get('failedItems')} / {o.get('totalCount')} | {cats} |")
    A("")
    A("## 5. 逐项目结果与可比性/排除清单")
    A("")
    A("| 案 id | 层 | 官方 state/failedItems/total | 官方 PCB 数/Doctor PCB 文档数 | 官方配置名 / 实际阈值mm (unit) | Doctor E006（对齐/默认） | Doctor error/warn/info | 单PCB完整可比 | 排除/失败原因 |")
    A("|---|---|---|---|---|---|---|---|---|")
    for c in summary["cases"]:
        if c.get("status") != "ok":
            A(f"| `{c['id']}` | {_tier_label(c.get('tier'))} | — | — | — | — | — | 否 | {c.get('status')}；{','.join(c.get('exclusion_reasons') or [])} |")
            continue
        o, d = c["official"], c["doctor"]
        reasons = "; ".join(c.get("exclusion_reasons") or []) or "—"
        cf = o.get("config") or {}
        A(f"| `{c['id']}` | {_tier_label(c.get('tier'))} | {o.get('state')} / {o.get('failedItems')} / {o.get('totalCount')} | {o.get('pcb_count')} / {c['project_features'].get('pcb_documents')} | {cf.get('name')!r} / {cf.get('track_track_clearance_mm')} ({cf.get('track_track_clearance_unit') or '?'}) | {d.get('e006_pairs')} / {d.get('e006_default_pairs')} | {d.get('error')}/{d.get('warning')}/{d.get('info')} | {'是' if c.get('comparable_single_pcb') else '否'} | {reasons} |")
    A("")
    A("- `state=failed` 且 `failedItems=0` 的案属于官方检查完整、确有违规；尤其 `Import Changes/Netlist Error` 说明原理图与 PCB 网表在官方眼中有差异，不等于工程已通过，也不等于 DRC 进程失败。")
    A("- 多 PCB 的 `kicadconv`：Doctor 聚合两个 PCB 文档，而官方 API 本次按约定只打开 `getAllPcbsInfo()[0]`（CBB1 或按项目枚举）；因此不可直接当单工程全板比较，保留 raw 但不计入主指标。")
    A("")
    A("## 6. 全部规则描述统计（覆盖边界，不作误报率）")
    A("")
    A("### 6.1 Doctor（对齐阈值；全部清单案汇总）")
    A("")
    A("| 规则 key | findings 总数 |")
    A("|---|---:|")
    for k, v in summary["descriptive_totals"]["doctor_by_rule_aligned"].items():
        A(f"| `{k}` | {v} |")
    A("")
    A("### 6.2 官方 DRC（全部清单案汇总）")
    A("")
    A("| errorType / ruleName / 对象对 | 违规条数 |")
    A("|---|---:|")
    for k, v in summary["descriptive_totals"]["official_categories"].items():
        A(f"| {k} | {v} |")
    A("")
    A("W004 的官方相关项 `Via Size` 与 Doctor 孔环不是等价规则；`No Connection` 与 E001、`Netlist Error` 与 E005 也不是对象级同义。上述全部仅作覆盖/背景披露，未计入主误报率。")
    A("")
    A("## 7. 已知限制与诚实披露")
    A("")
    A("1. **官方 DRC 不是绝对真值**：它受工程导入状态、网表变更、默认规则配置与实际加载影响。11 个先行探针案中 10 个含 Netlist Error；`state=failed` 多为这些非目标规则触发。本文严格只把官方作为参照并披露构成。")
    A("2. **主对象域很小/官方正例为 0**：本批官方 Track↔Track 正例为 0，v0.3.2 Doctor 候选亦为 0，所有比例分母为 0，返回 `null`/N/A，不得写成 0%或100%，也不得宣称无漏报。Doctor E006 是离线有限 LINE↔LINE 子集，不是官方完整 DRC；其默认阈值 0.15mm 与各项目官方当前阈值不同，所以主对比逐案按官方矩阵对齐，未对齐默认仅敏感性披露。")
    A("3. **阈值与未加载记录校准**：E006 仅在铜边距离比生效阈值低超过 0.0005mm 时报告（报告分辨率 0.001mm 的半显示步长）；短于 0.002mm 的近零 LINE 源片段不参与该规则。v0.3.1 的 47 个候选边界复核保留于 `adjudications-v0.3.1.json` 与原始 diagnostics；v0.3.2 原始 Doctor JSON 显示22对边界与16对极短线的对应工程 E006 均为0。校准只减少不可靠边界报告，不提供官方正例召回证据；其它工程/版本仍需实测。自定义配置单位不同（如 5 mil）必须先换算，不把 raw 表格数字直接当 mm。")
    A("4. **配置持久性/层数/项目自定义**：默认项目当前配置名为 Two Layers Board，但并非所有工程如此；`esp32-weather-station`、`cube10-usb-hub`、`audio-eq` 实测为自定义配置，且前两者 `copperThickness1oz.status=0`、`tables['1'].status=1` 等状态字段在默认配置中也存在；本基准保存原始配置全文并逐案对齐，不擅自 switch profile 或改工程规则。数据仅适用于 4.1.123 测量时点。")
    A("5. **DFM API**：本机 build `PCB_Dfm.getDfmAvailability()` 返回 `EXECUTION_ERROR / UNSUPPORTED`，故 W004 无官方同类结果；不能把 Via Size 当 annular ring。")
    A("6. **样本代表性**：公开 GitHub 原生 `.eprj3` 工程不是随机抽样，含艺术板/练习板/官方示例/AI 生成案例，不能外推到全部硬件工程或生产 DFM 准确率；独立公开仓库主样本仅 13 个（单 PCB 完整者更少），没有凑合成 fixture。")
    A("7. **Wilson CI 粒度**：对 pooled 对象/工程做朴素二项 Wilson 区间，忽略同一工程内对象相关性、设计异质性和测量不确定性；应视为描述性精度而非制造公差推断。")
    A("8. **许可/隐私**：第三方工程源码不入仓；raw 内仅客户端/Doctor API 返回（图元 UUID、网名、规则、违规/诊断摘录），已脱敏本机工作目录路径。未声明许可证项目仅供本地复现，不能从本仓再分发工程源码。")
    A("")
    A("## 8. 复现命令")
    A("")
    A("```powershell")
    A("$repo = '<REPO>'")
    A("$doctorPython = '<DOCTOR_VENV>/Scripts/python.exe'")
    A("$client = '<LCEDA_PRO_EXE>'")
    A("cd $repo")
    A("# 1) 拉取并校验 pinned 工程（缓存到仓库外工作目录，不改原始克隆）")
    A("& $doctorPython scripts/benchmark_official_drc.py fetch --work-root '<WORK_ROOT>'")
    A("# 2) 实跑官方 DRC + Doctor（副本；保存 raw/；结束时仅关闭自建会话）")
    A("& $doctorPython scripts/benchmark_official_drc.py run --work-root '<WORK_ROOT>' --doctor-python $doctorPython --client $client")
    A("# 3) 离线重算指标与报告（无需网络/客户端）")
    A("& $doctorPython scripts/benchmark_official_drc.py summarize")
    A("# 4) 离线单测：指标算术、Wilson、空/失败语义、manifest 哈希、仓内证据")
    A("& $doctorPython -m unittest tests.test_official_drc_benchmark -v")
    A("```")
    A("")
    A("环境备注：本次实际使用仓库同级的 `<REPO>-venv\\Scripts\\python.exe`（Python 3.11.9）并设置 `PYTHONPATH=<REPO>\\src`，报告 §2.1 记录版本与源码哈希；公开复现时用你自己的 `<REPO>/<DOCTOR_VENV>` 路径（脚本不依赖本机绝对路径，脱敏原始证据中不保留本机目录）。")
    A("")
    return "\n".join(lines) + "\n"


def write_reports(summary: dict[str, Any], *, out_report: Path, out_bench_readme: Path | None) -> None:
    # docs/OFFICIAL_DRC_BENCHMARK.md is one level below repo root -> ../benchmarks/...
    report = render_report(summary, prefix="../benchmarks/official-drc-vs-doctor/")
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(report, encoding="utf-8")
    if out_bench_readme is not None:
        ms = summary["manifest_summary"]
        p = summary["aggregates"]["primary_independent"]
        readme = [
            "# Official DRC vs EPRJ3 Doctor Benchmark",
            "",
            "本目录是公开原生 `.eprj3` 工程上的可审计对照基准。**完整中文报告**见",
            "[`../../docs/OFFICIAL_DRC_BENCHMARK.md`](../../docs/OFFICIAL_DRC_BENCHMARK.md)。",
            "",
            f"- 清单：[`manifest.json`](manifest.json)（{ms['total_cases']} 案；主样本独立仓库 {ms['primary_independent_cases']} 案）",
            "- 机器可读汇总：[`summary.json`](summary.json)",
            "- 原始 API/Doctor 结果：[`raw/`](raw/)（脱敏，逐案可审计）",
            "- 人工差异裁决：[`adjudications.json`](adjudications.json)",
            "- Doctor 阈值对齐：逐案 [`raw/<id>/doctor-config.json`](raw/)（按项目当前官方矩阵动态生成）；[`doctor-official-threshold.json`](doctor-official-threshold.json) 仅为默认 0.10199878mm 模板",
            "",
            "主样本摘要（仅单 PCB、官方完整结果；详见报告与 summary）：",
            "",
            f"- 项目级门禁一致率：{fmt_rate(p['gate']['agreement'])}",
            f"- E006 可比候选 {p['e006_object']['doctor_candidates']}，官方 Track↔Track 正例 {p['e006_object']['official_line_track_track_pairs']}，TP/FP/FN={p['e006_object']['TP']}/{p['e006_object']['FP_official_unmatched']}/{p['e006_object']['FN_official_not_reported_by_doctor']}",
            f"- 官方参照误报率（FP/Doctor候选）：{fmt_rate(p['e006_object']['official_reference_fp_rate'])}",
            "",
            "第三方工程源码不随本基准再分发。复现命令见完整报告 §8；离线重算：",
            "",
            "```powershell",
            "python scripts/benchmark_official_drc.py summarize",
            "python -m unittest tests.test_official_drc_benchmark -v",
            "```",
            "",
        ]
        out_bench_readme.write_text("\n".join(readme), encoding="utf-8")


# ---------------------------- CLI commands ----------------------------

def cmd_fetch(args: argparse.Namespace) -> int:
    manifest = load_manifest(Path(args.manifest))
    work_root = Path(args.work_root).resolve()
    only = {x.strip() for x in (args.only or "").split(",") if x.strip()}
    failures = 0
    for case in manifest["cases"]:
        if only and case["id"] not in only:
            continue
        try:
            project, status = fetch_case(case, work_root)
            print(f"[{status}] {case['id']} -> {project}")
        except Exception as exc:
            failures += 1
            print(f"[FAIL] {case['id']}: {type(exc).__name__}: {exc}", file=sys.stderr)
    return 1 if failures else 0


def cmd_run(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest).resolve()
    manifest = load_manifest(manifest_path)
    work_root = Path(args.work_root).resolve()
    raw_root = Path(args.raw_root).resolve()
    template_config = Path(args.config).resolve()
    client_exe = args.client or os.environ.get("LCEDA_PRO_EXE") or shutil.which("lceda-pro") or shutil.which("easyeda-pro")
    if not client_exe:
        print("ERROR: 未找到 lceda-pro/easyeda-pro；用 --client 指定官方客户端可执行文件", file=sys.stderr)
        return 2
    python_exe = args.doctor_python or sys.executable
    only = {x.strip() for x in (args.only or "").split(",") if x.strip()}
    raw_root.mkdir(parents=True, exist_ok=True)
    work_root.mkdir(parents=True, exist_ok=True)
    js_path = raw_root / "_official_drc_probe.js"
    js_path.write_text(OFFICIAL_JS, encoding="utf-8")

    # environment (updated at start; dfm probe added after first project is fetched)
    try:
        doc_env = collect_doctor_environment(python_exe)
        off_env = collect_official_environment(client_exe)
    except Exception as exc:
        print(f"ERROR: environment probe failed: {exc}", file=sys.stderr)
        return 2
    env_path = raw_root / "environment.json"
    environment = {"collected_at": utc_now(), "doctor": doc_env, "official": off_env,
                   "host": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()}}
    write_json(env_path, environment)
    print(f"Doctor {doc_env.get('version')} py {doc_env.get('python_version')} head {doc_env.get('git_head')}; client {off_env.get('version_header')}", flush=True)

    dfm_probed = False
    failures = 0
    for case in manifest["cases"]:
        cid = case["id"]
        if only and cid not in only:
            continue
        try:
            project, fetch_status = fetch_case(case, work_root)
            print(f"[{cid}] fetch={fetch_status}", flush=True)
            if not dfm_probed:
                probe = probe_dfm_availability(client_exe, project, work_root)
                environment["official"]["dfm_availability_probe"] = sanitize_obj(probe, _replacements(work_root))
                write_json(env_path, environment)
                dfm_probed = True
            case_raw = raw_root / cid
            case_raw.mkdir(parents=True, exist_ok=True)
            features = extract_project_features(project)
            write_json(case_raw / "project_features.json", features)
            # Official DRC first, so Doctor E006 threshold can be aligned to this project's
            # actual persisted official rule matrix (some projects use custom profiles/units).
            official = run_official_case(
                client_exe, cid, project, work_root, js_path,
                timeout=args.invoke_timeout, max_attempts=args.max_attempts,
            )
            official = sanitize_obj(official, _replacements(work_root))
            write_json(case_raw / "official.json", official)
            off_value = (official.get("invoke_response") or {}).get("value") or {}
            off_cfg = _extract_official_config(off_value)
            threshold_mm = off_cfg.get("track_track_clearance_mm")
            case_cfg_path: Path | None = None
            if isinstance(threshold_mm, (int, float)) and float(threshold_mm) > 0:
                case_cfg_path = case_raw / "doctor-config.json"
                write_json(case_cfg_path, {"rules": {"clearance": {"min_clearance_mm": float(threshold_mm)}}})
            else:
                case_cfg_path = template_config if template_config.is_file() else None
            # Doctor aligned
            aligned = run_doctor_cli(python_exe, project, case_cfg_path, timeout=args.doctor_timeout)
            rep = aligned.pop("report", None)
            if rep is not None:
                rep = sanitize_obj(rep, _replacements(work_root))
                write_doctor_raw(case_raw / "doctor.json", rep)
            # Doctor default
            default = run_doctor_cli(python_exe, project, None, timeout=args.doctor_timeout)
            rep_def = default.pop("report", None)
            if rep_def is not None:
                rep_def = sanitize_obj(rep_def, _replacements(work_root))
                write_doctor_raw(case_raw / "doctor-default.json", rep_def)
            run_meta = {
                "schema_version": "eprj3-doctor.official-drc-benchmark.run/v1",
                "case_id": cid, "fetched_at": utc_now(), "fetch_status": fetch_status,
                "doctor_python_version": doc_env.get("python_version"),
                "doctor_version": doc_env.get("version"),
                "doctor_git_head": doc_env.get("git_head"),
                "doctor_aligned_config_sha256": sha256_file(case_cfg_path) if case_cfg_path else None,
                "doctor_aligned_config_path": (case_cfg_path.relative_to(raw_root).as_posix() if case_cfg_path and case_cfg_path.is_relative_to(raw_root) else None),
                "doctor_aligned_threshold_mm": threshold_mm if isinstance(threshold_mm, (int, float)) else None,
                "official_effective_track_track_raw": off_cfg.get("track_track_clearance_raw"),
                "official_effective_track_track_unit": off_cfg.get("track_track_clearance_unit"),
                "official_config_name": off_cfg.get("name"),
                "doctor_aligned": aligned,
                "doctor_default": default,
                "official": {
                    "session_policy": "only benchmark-created session closed with --destroy true; never stop/abort/activate or touch other sessions",
                    "attempts": official["run"]["attempts"],
                    "usable_by_semantics": official["run"].get("usable_by_semantics"),
                    "error": official.get("error"),
                },
            }
            write_json(case_raw / "run.json", sanitize_obj(run_meta, _replacements(work_root)))
            # quick status line
            val = (official.get("invoke_response") or {}).get("value") or {}
            res = val.get("result") or {}
            print(
                f"[{cid}] doctor rc={aligned.get('returncode')} err={((rep or {}).get('summary') or {}).get('error')} "
                f"E006={((rep or {}).get('summary') or {}).get('by_rule', {}).get('clearance', 0)}; "
                f"official state={res.get('state')} failedItems={res.get('failedItems')} total={res.get('totalCount')} "
                f"usable={official['run'].get('usable_by_semantics')}",
                flush=True,
            )
        except Exception as exc:
            failures += 1
            print(f"[FAIL] {cid}: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
    # Remove local helper JS from raw public directory after run
    try:
        js_path.unlink()
    except OSError:
        pass
    summary = build_summary(manifest, raw_root, manifest_path)
    write_json(Path(args.summary_out).resolve(), summary)
    write_reports(summary, out_report=Path(args.report_out).resolve(),
                  out_bench_readme=Path(args.bench_readme).resolve() if args.bench_readme else None)
    print(f"summary -> {Path(args.summary_out).resolve()}")
    return 1 if failures else 0


def cmd_summarize(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest).resolve()
    raw_root = Path(args.raw_root).resolve()
    manifest = load_manifest(manifest_path)
    summary = build_summary(manifest, raw_root, manifest_path)
    out_summary = Path(args.summary_out).resolve()
    write_json(out_summary, summary)
    if not args.no_report:
        write_reports(
            summary, out_report=Path(args.report_out).resolve(),
            out_bench_readme=Path(args.bench_readme).resolve() if args.bench_readme else None,
        )
    print(f"offline summary -> {out_summary} (cases={len(summary['cases'])})")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    summary = read_json(Path(args.summary).resolve())
    write_reports(
        summary, out_report=Path(args.report_out).resolve(),
        out_bench_readme=Path(args.bench_readme).resolve() if args.bench_readme else None,
    )
    print(f"report -> {Path(args.report_out).resolve()}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("fetch", help="按 manifest 拉取/校验工程")
    p.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    p.add_argument("--work-root", required=True)
    p.add_argument("--only", default="")
    p.set_defaults(func=cmd_fetch)
    p = sub.add_parser("run", help="实跑官方 DRC 与 Doctor 并落 raw/")
    p.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    p.add_argument("--work-root", default=str(REPO.parent / "official-drc-benchmark-work"))
    p.add_argument("--raw-root", default=str(DEFAULT_RAW))
    p.add_argument("--config", default=str(DEFAULT_CONFIG))
    p.add_argument("--summary-out", default=str(DEFAULT_SUMMARY))
    p.add_argument("--report-out", default=str(DEFAULT_REPORT))
    p.add_argument("--bench-readme", default=str(DEFAULT_BENCH_README))
    p.add_argument("--doctor-python", default="")
    p.add_argument("--client", default="")
    p.add_argument("--only", default="")
    p.add_argument("--doctor-timeout", type=int, default=300)
    p.add_argument("--invoke-timeout", type=int, default=300)
    p.add_argument("--max-attempts", type=int, default=3)
    p.set_defaults(func=cmd_run)
    p = sub.add_parser("summarize", help="从 raw/ 离线重算 summary 与报告")
    p.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    p.add_argument("--raw-root", default=str(DEFAULT_RAW))
    p.add_argument("--summary-out", default=str(DEFAULT_SUMMARY))
    p.add_argument("--report-out", default=str(DEFAULT_REPORT))
    p.add_argument("--bench-readme", default=str(DEFAULT_BENCH_README))
    p.add_argument("--no-report", action="store_true")
    p.set_defaults(func=cmd_summarize)
    p = sub.add_parser("report", help="从 summary.json 重建 Markdown")
    p.add_argument("--summary", default=str(DEFAULT_SUMMARY))
    p.add_argument("--report-out", default=str(DEFAULT_REPORT))
    p.add_argument("--bench-readme", default=str(DEFAULT_BENCH_README))
    p.set_defaults(func=cmd_report)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
