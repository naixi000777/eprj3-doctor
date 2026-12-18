#!/usr/bin/env python3
"""随包分发的声明式验收 + 基线回归确定性离线重放器（不调用模型接口）。

安装后：
    eprj3-doctor demo
    eprj3-doctor demo --evidence-dir <目录>
    eprj3-doctor demo --doctor <同版本的 eprj3-doctor 可执行文件>

仓库根目录的 ``python scripts/demo_declarative.py`` 仍可用，并显式使用当前工作树
``src/``（不是全局环境里的旧包）。安装后的 ``eprj3-doctor demo`` 使用随 wheel
分发的样例，通过当前安装的同版本 CLI 真实子进程重放：

    复制样例 → spec validate → baseline create 并核对固定绑定 → 初始 test PASS
    → 独立副本做无关改版（R4 平移）→ regression PASS（证明不是冻结整板）
    → 独立副本做破坏性改版 → regression FAIL（输出断言、对象、阈值与位置）
    → 从原始样例恢复 → regression PASS → 最终 test PASS

输出到 --evidence-dir（源码模式默认 examples/declarative-acceptance/evidence/；
安装模式默认当前目录的 eprj3-doctor-demo-evidence/）：
summary.json、各步骤原始 stdout/stderr、SHA256SUMS.json。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from typing import Any

from . import __version__


PACKAGE_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = PACKAGE_DIR / "examples" / "declarative-acceptance"
_candidate_repo = Path(__file__).resolve().parents[2]
REPO: Path | None = _candidate_repo if (_candidate_repo / "src" / "eprj3_doctor").is_dir() else None
def default_evidence_dir() -> Path:
    """Source tree keeps generated evidence in-repo; installed wheel writes to the caller's cwd."""
    if REPO is not None:
        return REPO / "examples" / "declarative-acceptance" / "evidence"
    return Path.cwd() / "eprj3-doctor-demo-evidence"

SUMMARY_SCHEMA = "eprj3-doctor.declarative-replay/v1"
MANIFEST_SCHEMA = "eprj3-doctor.declarative-evidence-manifest/v1"
DEMO_KIND = "deterministic-offline-revision-replay"

SPEC_REL = "sample/acceptance/design-tests.json"
BASELINE_REL = "sample/acceptance/baseline.json"
GENERATED_BASELINE_REL = "generated/baseline.json"
INITIAL_PROJECT_REL = "sample/project"
BENIGN_PROJECT_REL = "revisions/benign/project"
DAMAGED_PROJECT_REL = "revisions/damaged/project"
RESTORED_PROJECT_REL = "revisions/restored/project"
PCB_REL = "pcb/PCB1.epcb2"

# tests/fixtures/good-board 与 examples/declarative-acceptance/project 的固定标识。
J1_COMPONENT_ID = "57492103ba51e62b"
U1_COMPONENT_ID = "a95eab486f736860"
R4_COMPONENT_ID = "5184ec1b14f26999"
J1_PAD_1_NET_RECORD_ID = '["PAD_NET","57492103ba51e62b","1","e1"]'

TEST_IDS = (
    "I01-J1-ANCHOR",
    "I02-U1-ANCHOR",
    "I03-GND-WIDTH",
    "I04-J1-VCC",
    "I05-NO-NEW-FINDINGS",
)
PASS_COUNTS = {"total": 5, "pass": 5, "fail": 0, "inconclusive": 0, "error": 0, "skip": 0}
DAMAGED_COUNTS = {"total": 5, "pass": 1, "fail": 4, "inconclusive": 0, "error": 0, "skip": 0}

CLI_ENTRY = "from eprj3_doctor.cli import main; import sys; raise SystemExit(main(sys.argv[1:]))"


class DemoError(RuntimeError):
    """演示的预期序列没有被真实 CLI 复现。"""


def _require(condition: Any, message: str) -> None:
    if not condition:
        raise DemoError(message)


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _dump_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _repo_version() -> str:
    return __version__


def _project_file_hashes(project_dir: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for path in sorted(p for p in project_dir.rglob("*") if p.is_file()):
        rel = path.relative_to(project_dir).as_posix()
        hashes[rel] = _sha256_file(path)
    return dict(sorted(hashes.items()))


def _tree_digest(file_hashes: dict[str, str]) -> str:
    canonical = json.dumps(sorted(file_hashes.items()), ensure_ascii=False, separators=(",", ":"))
    return _sha256_bytes(canonical.encode("utf-8"))


def _changed_files(before: dict[str, str], after: dict[str, str]) -> list[str]:
    return sorted(
        rel for rel in set(before) | set(after) if before.get(rel) != after.get(rel)
    )


def _prepare_evidence_dir(evidence_dir: Path) -> None:
    """只清空本演示生成的证据目录；拒绝覆盖其他非空目录。"""
    if evidence_dir.exists():
        _require(evidence_dir.is_dir(), f"证据输出路径不是目录: {evidence_dir}")
        entries = list(evidence_dir.iterdir())
        if entries:
            marker_ok = False
            summary_path = evidence_dir / "summary.json"
            if summary_path.is_file():
                try:
                    marker = _read_json(summary_path)
                    marker_ok = (
                        isinstance(marker, dict)
                        and marker.get("schema_version") == SUMMARY_SCHEMA
                        and (marker.get("demo") or {}).get("generator") == "scripts/demo_declarative.py"
                    )
                except (OSError, ValueError, AttributeError):
                    marker_ok = False
            _require(
                marker_ok,
                "证据输出目录非空且不是本演示生成的目录；为避免误删，未写入: "
                + str(evidence_dir),
            )
            for entry in entries:
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
    else:
        evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "logs").mkdir(exist_ok=True)


def _edit_pcb_record(
    pcb_path: Path,
    record_type: str,
    record_id: str,
    field: str,
    old_literal: str,
    new_literal: str,
    *,
    label: str,
    why: str,
) -> dict[str, Any]:
    """在 V3 原始日志中只替换一条目标记录的单个 JSON 字段，其余字节保持不变。"""
    raw = pcb_path.read_bytes()
    has_bom = raw.startswith(b"\xef\xbb\xbf")
    body = raw[3:] if has_bom else raw
    text = body.decode("utf-8")
    lines = text.splitlines(keepends=True)

    old_value = json.loads(old_literal)
    new_value = json.loads(new_literal)
    old_token = f'"{field}":{old_literal}'
    new_token = f'"{field}":{new_literal}'
    hits = 0

    for index, line in enumerate(lines):
        if "||" not in line:
            continue
        head, rest = line.split("||", 1)
        try:
            header = json.loads(head)
        except json.JSONDecodeError:
            continue
        if not isinstance(header, dict):
            continue
        if header.get("type") != record_type or str(header.get("id")) != record_id:
            continue

        stripped = rest.rstrip("\r\n")
        ending = rest[len(stripped):]
        _require(stripped.endswith("|"), f"目标记录 payload 不以 | 结束: {record_type}/{record_id}")
        try:
            payload = json.loads(stripped[:-1])
        except json.JSONDecodeError as exc:
            raise DemoError(f"目标记录 payload 不是合法 JSON: {record_type}/{record_id}: {exc}") from exc
        _require(
            isinstance(payload, dict) and payload.get(field) == old_value,
            f"目标记录字段与预期不符: {record_type}/{record_id}.{field}",
        )
        _require(
            rest.count(old_token) == 1,
            f"字段片段在目标记录中不唯一: {record_type}/{record_id}.{field} {old_token}",
        )
        new_rest = rest.replace(old_token, new_token, 1)
        new_payload_text = new_rest.rstrip("\r\n")
        _require(new_payload_text.endswith("|"), "替换后 payload 末尾异常")
        new_payload = json.loads(new_payload_text[:-1])
        _require(new_payload.get(field) == new_value, "替换后字段校验失败")
        lines[index] = head + "||" + new_rest + ending
        hits += 1

    _require(hits == 1, f"目标原始记录命中次数应为 1，实际 {hits}: {record_type}/{record_id}")
    encoded = "".join(lines).encode("utf-8")
    pcb_path.write_bytes((b"\xef\xbb\xbf" if has_bom else b"") + encoded)
    return {
        "file": PCB_REL,
        "record_type": record_type,
        "record_id": record_id,
        "object": label,
        "field": field,
        "before": old_value,
        "after": new_value,
        "why": why,
    }


def _apply_benign_revision(project_dir: Path) -> list[dict[str, Any]]:
    """只移动未被声明保护的 R4，其余设计对象不动。"""
    return [
        _edit_pcb_record(
            project_dir / PCB_REL,
            "COMPONENT",
            R4_COMPONENT_ID,
            "x",
            "220",
            "240",
            label="R4",
            why=(
                "无关改版：把未受本 spec 保护的电阻 R4 沿 X 正向移动 20 mil（0.508 mm），"
                "模拟布局工程师正常调整去耦/限流电阻位置；J1、U1、GND 干线和 J1.1 网络均未触碰。"
            ),
        )
    ]


def _apply_damaging_revision(project_dir: Path) -> list[dict[str, Any]]:
    """模拟一次“看起来在优化，实际破坏多项冻结意图”的改版。"""
    pcb = project_dir / PCB_REL
    return [
        _edit_pcb_record(
            pcb,
            "COMPONENT",
            J1_COMPONENT_ID,
            "x",
            "220",
            "270",
            label="J1",
            why=(
                "破坏位置冻结：把 5V 输入连接器 J1 沿 X 正向挪动 50 mil（1.27 mm），"
                "超过 0.05 mm 冻结容差，结构/外壳开口可能对不上。"
            ),
        ),
        _edit_pcb_record(
            pcb,
            "LINE",
            "synth_track_gnd_a",
            "width",
            "10",
            "4",
            label="GND 干线 A (synth_track_gnd_a)",
            why=(
                "破坏线宽下限：GND 干线 A 从 10 mil（0.254 mm）被削为 4 mil（0.1016 mm），"
                "低于声明下限 0.25 mm，也低于默认 E004 规则要求的 0.150 mm。"
            ),
        ),
        _edit_pcb_record(
            pcb,
            "LINE",
            "synth_track_gnd_b",
            "width",
            "10",
            "4",
            label="GND 干线 B (synth_track_gnd_b)",
            why=(
                "破坏线宽下限：GND 干线 B 同样从 10 mil（0.254 mm）被削为 4 mil（0.1016 mm）。"
            ),
        ),
        _edit_pcb_record(
            pcb,
            "PAD_NET",
            J1_PAD_1_NET_RECORD_ID,
            "padNet",
            '"VCC"',
            '"GND"',
            label="J1.1 PAD_NET",
            why=(
                "破坏供电网络意图：把 J1 的 1 号焊盘从 VCC 误改为 GND；"
                "即使其它地方看起来“更整洁”，接口供电定义已错。"
            ),
        ),
    ]


@dataclass
class CliRun:
    phase: str
    cli_args: list[str]
    exit_code: int
    stdout: str
    stderr: str
    stdout_rel: str
    stderr_rel: str


class CliSession:
    """真实子进程调用 CLI，并把 stdout/stderr 原样落盘到 evidence/logs。"""

    def __init__(self, work_dir: Path, evidence_dir: Path, prefix: list[str], env: dict[str, str]):
        self.work_dir = work_dir
        self.evidence_dir = evidence_dir
        self.prefix = prefix
        self.env = env

    def run(
        self,
        phase: str,
        cli_args: list[str],
        *,
        ext: str = "json",
        expect_codes: tuple[int, ...] = (0,),
    ) -> CliRun:
        proc = subprocess.run(
            [*self.prefix, *cli_args],
            cwd=str(self.work_dir),
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        stdout_rel = f"logs/{phase}.stdout.{ext}"
        stderr_rel = f"logs/{phase}.stderr.txt"
        (self.evidence_dir / stdout_rel).write_bytes(proc.stdout.encode("utf-8"))
        (self.evidence_dir / stderr_rel).write_bytes(proc.stderr.encode("utf-8"))
        if proc.returncode not in expect_codes:
            raise DemoError(
                f"{phase}: CLI 退出码 {proc.returncode}，期望 {list(expect_codes)}；"
                f"stderr={proc.stderr.strip()[:600]!r}；stdout={proc.stdout.strip()[:600]!r}"
            )
        return CliRun(
            phase=phase,
            cli_args=list(cli_args),
            exit_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            stdout_rel=stdout_rel,
            stderr_rel=stderr_rel,
        )


def _log_entry(evidence_dir: Path, run: CliRun, *, kind: str, description: str) -> dict[str, Any]:
    def file_info(rel: str) -> dict[str, Any]:
        path = evidence_dir / rel
        data = path.read_bytes()
        return {"path": rel, "bytes": len(data), "sha256": _sha256_bytes(data)}

    return {
        "id": run.phase,
        "kind": kind,
        "description": description,
        "cli_args": run.cli_args,
        "exit_code": run.exit_code,
        "stdout": file_info(run.stdout_rel),
        "stderr": file_info(run.stderr_rel),
    }


def _add_design_result(entry: dict[str, Any], raw: dict[str, Any]) -> None:
    entry["overall_status"] = raw.get("overall_status")
    entry["strict"] = raw.get("strict")
    entry["counts"] = raw.get("counts")
    entry["coverage_status"] = raw.get("coverage_status")
    entry["after_summary"] = raw.get("after_summary")
    keep = ("id", "name", "assertion", "status", "reason", "expected", "actual", "location")
    entry["results"] = [
        {key: result[key] for key in keep if key in result}
        for result in raw.get("results", [])
        if isinstance(result, dict)
    ]


def _results_by_id(raw: dict[str, Any], phase: str) -> dict[str, dict[str, Any]]:
    results = raw.get("results")
    _require(isinstance(results, list), f"{phase}: 结果缺少 results 数组")
    by_id: dict[str, dict[str, Any]] = {}
    for result in results:
        _require(isinstance(result, dict), f"{phase}: result 不是对象")
        rid = result.get("id")
        _require(isinstance(rid, str) and rid not in by_id, f"{phase}: 断言 id 缺失或重复: {rid!r}")
        by_id[rid] = result
    _require(set(by_id) == set(TEST_IDS), f"{phase}: 断言 ID 集合不符: {sorted(by_id)}")
    return by_id


def _expect_design(
    raw: dict[str, Any],
    *,
    phase: str,
    overall: str,
    counts: dict[str, int],
    statuses: dict[str, tuple[str, str]],
) -> dict[str, dict[str, Any]]:
    _require(raw.get("overall_status") == overall, f"{phase}: overall_status 应为 {overall}，实际 {raw.get('overall_status')!r}")
    _require(raw.get("counts") == counts, f"{phase}: counts 应为 {counts}，实际 {raw.get('counts')!r}")
    by_id = _results_by_id(raw, phase)
    for rid, (status, reason) in statuses.items():
        result = by_id[rid]
        _require(
            (result.get("status"), result.get("reason")) == (status, reason),
            f"{phase}: {rid} 应为 {status}/{reason}，实际 {result.get('status')}/{result.get('reason')}",
        )
    return by_id


def _validate_common_pass(raw: dict[str, Any], phase: str) -> dict[str, dict[str, Any]]:
    by_id = _expect_design(
        raw,
        phase=phase,
        overall="PASS",
        counts=PASS_COUNTS,
        statuses={
            "I01-J1-ANCHOR": ("PASS", "position_within_tolerance"),
            "I02-U1-ANCHOR": ("PASS", "position_within_tolerance"),
            "I03-GND-WIDTH": ("PASS", "track_width_satisfied"),
            "I04-J1-VCC": ("PASS", "pad_net_preserved"),
            "I05-NO-NEW-FINDINGS": ("PASS", "no_new_findings"),
        },
    )
    relied = (by_id["I05-NO-NEW-FINDINGS"].get("actual") or {}).get("relied_rules") or []
    expected_rules = ["E001", "E002", "E003", "E004", "E005", "E006", "W001", "W002", "W003", "W004"]
    _require(sorted(relied) == expected_rules, f"{phase}: no_new_findings 依赖规则覆盖不符: {relied!r}")
    return by_id


def _validate_damaged(raw: dict[str, Any]) -> None:
    by_id = _expect_design(
        raw,
        phase="damaged_regression",
        overall="FAIL",
        counts=DAMAGED_COUNTS,
        statuses={
            "I01-J1-ANCHOR": ("FAIL", "position_out_of_tolerance"),
            "I02-U1-ANCHOR": ("PASS", "position_within_tolerance"),
            "I03-GND-WIDTH": ("FAIL", "track_width_below_min"),
            "I04-J1-VCC": ("FAIL", "pad_net_changed"),
            "I05-NO-NEW-FINDINGS": ("FAIL", "new_findings"),
        },
    )

    j1 = by_id["I01-J1-ANCHOR"]
    j1_actual = j1.get("actual") or {}
    j1_expected = j1.get("expected") or {}
    j1_location = j1.get("location") or {}
    _require(abs(float(j1_actual.get("displacement_mm", -1)) - 1.27) < 1e-9, "J1 位移应实测为 1.27 mm")
    _require(abs(float(j1_expected.get("max_displacement_mm", -1)) - 0.05) < 1e-9, "J1 容差应披露为 0.05 mm")
    _require(j1_location.get("object_id") == J1_COMPONENT_ID, "J1 失败位置未指向 J1 对象")
    _require(j1_location.get("file") == PCB_REL, "J1 失败位置未指向 PCB1 原始文件")

    width = by_id["I03-GND-WIDTH"]
    width_actual = width.get("actual") or {}
    width_expected = width.get("expected") or {}
    violations = width_actual.get("violations") or []
    _require(abs(float(width_actual.get("min_width_mm", -1)) - 0.1016) < 1e-9, "GND 最小线宽应实测为 0.1016 mm")
    _require(width_actual.get("track_count") == 2, "GND 线宽断言应检查 2 段走线")
    _require(
        width_expected.get("min_width_mm") == 0.25 and width_expected.get("net") == "GND",
        "GND 线宽期望应披露阈值 0.25 mm 与网络 GND",
    )
    _require(
        {v.get("id") for v in violations if isinstance(v, dict)} == {"synth_track_gnd_a", "synth_track_gnd_b"},
        "GND 线宽失败应定位两段具体走线",
    )
    _require(
        all(abs(float(v.get("width_mm", -1)) - 0.1016) < 1e-9 for v in violations if isinstance(v, dict)),
        "GND 线宽违例对象应报告 0.1016 mm",
    )

    net = by_id["I04-J1-VCC"]
    _require((net.get("expected") or {}).get("net") == "VCC", "J1.1 期望网络应为 VCC")
    _require((net.get("actual") or {}).get("net") == "GND", "J1.1 实际网络应为 GND")
    _require((net.get("location") or {}).get("object_id") == J1_COMPONENT_ID, "J1.1 网络失败未指向 J1 对象")

    findings = by_id["I05-NO-NEW-FINDINGS"]
    finding_actual = findings.get("actual") or {}
    new = finding_actual.get("new") or []
    _require(finding_actual.get("config_changed") is False, "未改配置时 config_changed 应为 false")
    _require(len(new) == 2, f"应新增 2 条 E004 finding，实际 {len(new)}")
    _require(all(item.get("rule_id") == "E004" and item.get("severity") == "error" for item in new), "新增 finding 应均为 E004 error")
    _require(
        {item.get("fid") for item in new} == {"E004:-:synth_track_gnd_a", "E004:-:synth_track_gnd_b"},
        "新增 E004 finding 应定位两段被削细的 GND 走线",
    )


def _make_backend(doctor: str | None) -> tuple[str, list[str], str | None, str]:
    if doctor:
        candidate = Path(doctor)
        if not candidate.exists():
            found = shutil.which(doctor)
            _require(found is not None, f"找不到 --doctor 指定的可执行文件: {doctor}")
            candidate = Path(found)
        candidate = candidate.resolve()
        _require(candidate.is_file(), f"--doctor 不是文件: {candidate}")
        return "external-cli", [str(candidate)], None, candidate.name
    if REPO is not None:
        return "working-tree-source", [sys.executable, "-X", "utf8", "-c", CLI_ENTRY], str(REPO / "src"), "python"
    if getattr(sys, "frozen", False):
        # PyInstaller's sys.executable is the packaged console EXE itself.  The
        # Python -X/-c bootstrap used for a wheel is not a valid CLI invocation
        # there, so replay through the real bundled ``eprj3-doctor`` executable.
        return "frozen-cli", [sys.executable], None, PureWindowsPath(sys.executable).name
    return "installed-cli", [sys.executable, "-X", "utf8", "-c", CLI_ENTRY], None, "python"


def _write_manifest(evidence_dir: Path, generated_at: str) -> None:
    files: dict[str, dict[str, Any]] = {}
    for path in sorted(p for p in evidence_dir.rglob("*") if p.is_file()):
        if path.name == "SHA256SUMS.json":
            continue
        rel = path.relative_to(evidence_dir).as_posix()
        data = path.read_bytes()
        files[rel] = {"bytes": len(data), "sha256": _sha256_bytes(data)}
    _dump_json(
        evidence_dir / "SHA256SUMS.json",
        {
            "schema_version": MANIFEST_SCHEMA,
            "generated_at": generated_at,
            "algorithm": "sha256",
            "excludes": ["SHA256SUMS.json"],
            "files": dict(sorted(files.items())),
        },
    )


def run_demo(
    evidence_dir: Path,
    *,
    doctor: str | None = None,
    generator: str = "scripts/demo_declarative.py",
) -> dict[str, Any]:
    """执行完整重放，写出证据并返回 summary。任何一步不符合预期即抛 DemoError。"""
    evidence_dir = Path(evidence_dir).resolve()
    _prepare_evidence_dir(evidence_dir)

    generated_at = _utc_now()
    repo_version = _repo_version()
    sample_spec = _read_json(SAMPLE_DIR / "acceptance" / "design-tests.json")
    pinned_baseline = _read_json(SAMPLE_DIR / "acceptance" / "baseline.json")
    _require(
        sample_spec.get("baseline", {}).get("sha256") == pinned_baseline.get("semantic_sha256"),
        "样例 spec 的 baseline.sha256 与固定 baseline 不一致",
    )
    _require(
        sample_spec.get("baseline", {}).get("full_sha256") == pinned_baseline.get("full_semantic_sha256"),
        "样例 spec 的 baseline.full_sha256 与固定 baseline 不一致",
    )

    cli_backend, prefix, source_path, executable_label = _make_backend(doctor)
    child_env = os.environ.copy()
    child_env["PYTHONIOENCODING"] = "utf-8"
    child_env["PYTHONUTF8"] = "1"
    if source_path:
        old_pythonpath = child_env.get("PYTHONPATH", "")
        child_env["PYTHONPATH"] = source_path + (os.pathsep + old_pythonpath if old_pythonpath else "")

    initial_hashes = _project_file_hashes(SAMPLE_DIR / "project")

    with tempfile.TemporaryDirectory(prefix="eprj3-declarative-") as tmp:
        work_dir = Path(tmp)
        sample_copy = work_dir / "sample"
        shutil.copytree(SAMPLE_DIR / "project", sample_copy / "project")
        shutil.copytree(SAMPLE_DIR / "acceptance", sample_copy / "acceptance")
        (work_dir / "generated").mkdir()
        (work_dir / "revisions").mkdir()

        session = CliSession(work_dir, evidence_dir, prefix, child_env)
        phases: list[dict[str, Any]] = []

        # 00 — 真实 CLI 版本与环境自证
        run_version = session.run("00-version", ["--version"], ext="txt")
        expected_version_line = f"eprj3-doctor {repo_version}"
        _require(
            run_version.stdout.strip() == expected_version_line,
            f"CLI 版本应为工作树版本 {expected_version_line!r}，实际 {run_version.stdout.strip()!r}",
        )
        entry = _log_entry(
            evidence_dir,
            run_version,
            kind="cli_version",
            description="确认真实 CLI 报告的版本与当前工作树版本一致。",
        )
        entry["version_output"] = run_version.stdout.strip()
        phases.append(entry)

        # 01 — 规格静态校验
        run_validate = session.run(
            "01-spec-validate",
            ["spec", "validate", SPEC_REL],
            ext="json",
        )
        validate_raw = json.loads(run_validate.stdout)
        _require(validate_raw == {"ok": True, "errors": []}, f"spec validate 应返回 ok=true 且无错误: {validate_raw!r}")
        entry = _log_entry(
            evidence_dir,
            run_validate,
            kind="spec_validation",
            description="通过真实 CLI 校验声明式 spec 的 schema、字段、阈值与基线绑定格式。",
        )
        entry["output"] = validate_raw
        phases.append(entry)

        # 02 — 从复制后的样例重新生成基线，并核对冻结绑定
        run_baseline = session.run(
            "02-baseline-create",
            ["baseline", "create", INITIAL_PROJECT_REL, "-o", GENERATED_BASELINE_REL],
            ext="txt",
        )
        generated_baseline = _read_json(work_dir / GENERATED_BASELINE_REL)
        binding_checks = {
            "semantic_matches_pinned": generated_baseline.get("semantic_sha256") == pinned_baseline.get("semantic_sha256"),
            "full_matches_pinned": generated_baseline.get("full_semantic_sha256") == pinned_baseline.get("full_semantic_sha256"),
            "semantic_matches_spec": generated_baseline.get("semantic_sha256") == sample_spec["baseline"]["sha256"],
            "full_matches_spec": generated_baseline.get("full_semantic_sha256") == sample_spec["baseline"]["full_sha256"],
            "snapshot_equals_pinned": generated_baseline.get("snapshot") == pinned_baseline.get("snapshot"),
            "source_project_tree_matches_pinned": (
                (generated_baseline.get("source") or {}).get("project_tree_sha256")
                == (pinned_baseline.get("source") or {}).get("project_tree_sha256")
            ),
        }
        _require(all(binding_checks.values()), f"重新生成的基线与固定绑定不一致: {binding_checks!r}")
        entry = _log_entry(
            evidence_dir,
            run_baseline,
            kind="baseline_generation",
            description="对复制后的原始工程运行 baseline create；新基线的语义快照与仓内固定 baseline/spec 绑定逐项一致。",
        )
        entry["binding_checks"] = binding_checks
        phases.append(entry)

        # 03 — 初始 test 必须 PASS
        run_initial = session.run(
            "03-initial-test",
            [
                "test", INITIAL_PROJECT_REL,
                "--spec", SPEC_REL,
                "--baseline", GENERATED_BASELINE_REL,
                "-f", "json",
            ],
            ext="json",
        )
        initial_raw = json.loads(run_initial.stdout)
        _validate_common_pass(initial_raw, "initial_test")
        entry = _log_entry(
            evidence_dir,
            run_initial,
            kind="initial_test",
            description="复制出的初始工程对新生成基线执行声明式 test：5 条全 PASS。",
        )
        _add_design_result(entry, initial_raw)
        phases.append(entry)

        # 04 — 独立副本：无关改版（R4 平移），应仍然 PASS
        benign_project = work_dir / BENIGN_PROJECT_REL
        shutil.copytree(work_dir / INITIAL_PROJECT_REL, benign_project)
        benign_mutations = _apply_benign_revision(benign_project)
        benign_hashes = _project_file_hashes(benign_project)
        benign_changed = _changed_files(initial_hashes, benign_hashes)
        _require(benign_changed == [PCB_REL], f"无关改版应只改动 {PCB_REL}，实际 {benign_changed}")

        run_benign = session.run(
            "04-benign-regression",
            [
                "regression", INITIAL_PROJECT_REL, BENIGN_PROJECT_REL,
                "--spec", SPEC_REL,
                "--baseline", GENERATED_BASELINE_REL,
                "-f", "json",
            ],
            ext="json",
        )
        benign_raw = json.loads(run_benign.stdout)
        _validate_common_pass(benign_raw, "benign_regression")
        entry = _log_entry(
            evidence_dir,
            run_benign,
            kind="benign_regression",
            description="未受保护的 R4 平移 20 mil 后执行 regression：5 条仍全 PASS，证明约束只作用在声明的设计意图上，不是冻结整板。",
        )
        entry["revision"] = "benign"
        _add_design_result(entry, benign_raw)
        phases.append(entry)

        # 05 — 另一独立副本：破坏性改版，应 FAIL 且定位到断言/对象
        damaged_project = work_dir / DAMAGED_PROJECT_REL
        shutil.copytree(work_dir / INITIAL_PROJECT_REL, damaged_project)
        damaging_mutations = _apply_damaging_revision(damaged_project)
        damaged_hashes = _project_file_hashes(damaged_project)
        damaged_changed = _changed_files(initial_hashes, damaged_hashes)
        _require(damaged_changed == [PCB_REL], f"破坏性改版应只改动 {PCB_REL}，实际 {damaged_changed}")

        run_damaged = session.run(
            "05-damaged-regression",
            [
                "regression", INITIAL_PROJECT_REL, DAMAGED_PROJECT_REL,
                "--spec", SPEC_REL,
                "--baseline", GENERATED_BASELINE_REL,
                "-f", "json",
            ],
            ext="json",
            expect_codes=(1,),
        )
        damaged_raw = json.loads(run_damaged.stdout)
        _validate_damaged(damaged_raw)
        entry = _log_entry(
            evidence_dir,
            run_damaged,
            kind="damaged_regression",
            description="挪动 J1、把两段 GND 干线削到 4 mil、将 J1.1 从 VCC 改成 GND 后执行 regression：FAIL，1 条无关意图仍 PASS、4 条被破坏意图分别 FAIL。",
        )
        entry["revision"] = "damaged"
        _add_design_result(entry, damaged_raw)
        phases.append(entry)

        # 06 — 恢复：复制坏改版，只用原始 PCB 文件回滚，然后 regression 再 PASS
        restored_project = work_dir / RESTORED_PROJECT_REL
        shutil.copytree(damaged_project, restored_project)
        shutil.copyfile(work_dir / INITIAL_PROJECT_REL / PCB_REL, restored_project / PCB_REL)
        restored_hashes = _project_file_hashes(restored_project)
        restored_changed = _changed_files(initial_hashes, restored_hashes)
        _require(restored_changed == [], f"恢复后工程文件应与初始逐字节一致，差异: {restored_changed}")

        run_restored_regression = session.run(
            "06-restored-regression",
            [
                "regression", INITIAL_PROJECT_REL, RESTORED_PROJECT_REL,
                "--spec", SPEC_REL,
                "--baseline", GENERATED_BASELINE_REL,
                "-f", "json",
            ],
            ext="json",
        )
        restored_regression_raw = json.loads(run_restored_regression.stdout)
        _validate_common_pass(restored_regression_raw, "restored_regression")
        entry = _log_entry(
            evidence_dir,
            run_restored_regression,
            kind="restored_regression",
            description="用原始工程 PCB 文件覆盖回滚坏改版后执行 regression：5 条恢复全 PASS，工程文件哈希回到初始。",
        )
        entry["revision"] = "restored"
        _add_design_result(entry, restored_regression_raw)
        phases.append(entry)

        # 07 — 恢复后的独立最终 test 再 PASS
        run_restored_test = session.run(
            "07-restored-final-test",
            [
                "test", RESTORED_PROJECT_REL,
                "--spec", SPEC_REL,
                "--baseline", GENERATED_BASELINE_REL,
                "-f", "json",
            ],
            ext="json",
        )
        restored_test_raw = json.loads(run_restored_test.stdout)
        _validate_common_pass(restored_test_raw, "restored_final_test")
        entry = _log_entry(
            evidence_dir,
            run_restored_test,
            kind="restored_final_test",
            description="回滚后的工程作为独立目标再次执行 test：5 条全 PASS。",
        )
        _add_design_result(entry, restored_test_raw)
        phases.append(entry)

    outcomes = {
        phase["id"]: {
            "exit_code": phase["exit_code"],
            "overall_status": phase.get("overall_status"),
            "counts": phase.get("counts"),
        }
        for phase in phases
        if phase["kind"] in {
            "initial_test",
            "benign_regression",
            "damaged_regression",
            "restored_regression",
            "restored_final_test",
        }
    }

    summary: dict[str, Any] = {
        "schema_version": SUMMARY_SCHEMA,
        "generated_at": generated_at,
        "demo": {
            "kind": DEMO_KIND,
            "generator": generator,
            "uses_ai": False,
            "description": (
                "确定性离线重放：脚本直接修改原始 PCB 日志来模拟一次无关改版和一次破坏性改版，"
                "不是 AI/模型生成的改版，也不是官方 EDA 客户端交互录像。"
            ),
        },
        "tool": {
            "name": "eprj3-doctor",
            "version": repo_version,
            "version_output": "eprj3-doctor " + repo_version,
            "backend": cli_backend,
            "executable_label": executable_label,
            "working_tree_source_injected": bool(source_path),
            "entry": "eprj3_doctor.cli:main",
        },
        "environment": {
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "platform": platform.platform(),
        },
        "sample": {
            "root": "examples/declarative-acceptance",
            "project": "project",
            "spec": "acceptance/design-tests.json",
            "pinned_baseline": "acceptance/baseline.json",
            "spec_sha256": _sha256_file(SAMPLE_DIR / "acceptance" / "design-tests.json"),
            "pinned_baseline_file_sha256": _sha256_file(SAMPLE_DIR / "acceptance" / "baseline.json"),
            "project_files_sha256": initial_hashes,
            "project_tree_digest_sha256": _tree_digest(initial_hashes),
        },
        "baseline": {
            "pinned": {
                "semantic_sha256": pinned_baseline.get("semantic_sha256"),
                "full_semantic_sha256": pinned_baseline.get("full_semantic_sha256"),
                "source_project_tree_sha256": (pinned_baseline.get("source") or {}).get("project_tree_sha256"),
            },
            "regenerated": {
                "semantic_sha256": generated_baseline.get("semantic_sha256"),
                "full_semantic_sha256": generated_baseline.get("full_semantic_sha256"),
                "source_project_tree_sha256": (generated_baseline.get("source") or {}).get("project_tree_sha256"),
            },
            "spec_binding": dict(sample_spec.get("baseline") or {}),
            "checks": binding_checks,
        },
        "revisions": {
            "benign": {
                "kind": "unprotected_change",
                "summary": "独立的初始工程副本：只移动未受声明保护的 R4，其他约束对象不变。",
                "mutations": benign_mutations,
                "changed_files_vs_initial": benign_changed,
                "expected_overall_status": "PASS",
            },
            "damaged": {
                "kind": "intent_violation",
                "summary": "独立的初始工程副本：模拟一次同时破坏位置、线宽、焊盘网络意图的改版。",
                "mutations": damaging_mutations,
                "changed_files_vs_initial": damaged_changed,
                "expected_overall_status": "FAIL",
            },
            "restored": {
                "kind": "rollback_to_pinned_design",
                "summary": "复制 damaged 副本后，用初始工程的 PCB1.epcb2 原始字节覆盖恢复；工程文件哈希回到初始。",
                "restored_files": [PCB_REL],
                "changed_files_vs_initial": restored_changed,
                "files_match_initial": restored_hashes == initial_hashes,
                "expected_overall_status": "PASS",
            },
        },
        "outcomes": outcomes,
        "phases": phases,
        "manifest": {
            "path": "SHA256SUMS.json",
            "note": "manifest 记录 evidence 下除自身外全部文件（含 summary.json 与 logs/）的 SHA256；脚本写 summary 后生成。",
        },
    }

    _dump_json(evidence_dir / "summary.json", summary)
    _write_manifest(evidence_dir, generated_at)
    return summary


def _print_result(summary: dict[str, Any], evidence_dir: Path) -> None:
    labels = {
        "03-initial-test": "初始 test",
        "04-benign-regression": "无关改版 regression",
        "05-damaged-regression": "破坏性改版 regression",
        "06-restored-regression": "恢复后 regression",
        "07-restored-final-test": "恢复后最终 test",
    }
    print(f"确定性地离线重放（非 AI 改版）；CLI 后端={summary['tool']['backend']}，版本={summary['tool']['version']}")
    for phase_id, label in labels.items():
        phase = next(p for p in summary["phases"] if p["id"] == phase_id)
        counts = phase["counts"]
        print(
            f"- {label}: {phase['overall_status']} / exit {phase['exit_code']} / "
            f"通过 {counts['pass']}、失败 {counts['fail']}、未知 {counts['inconclusive']}、错误 {counts['error']}"
        )
        if phase_id == "05-damaged-regression":
            for result in phase["results"]:
                if result["status"] == "FAIL":
                    print(f"    FAIL {result['id']} [{result['assertion']}] 原因={result['reason']}")
        elif phase_id in {"04-benign-regression", "03-initial-test"}:
            pass
    print(f"证据目录: {evidence_dir}")
    print("SHA256: SHA256SUMS.json 覆盖 summary.json 与 logs/ 原始输出")


def main(argv: list[str] | None = None, *, generator: str = "eprj3-doctor demo") -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass
    parser = argparse.ArgumentParser(
        description="EPRJ3 Doctor 声明式验收 + 基线回归：确定性离线重放并归档真实 CLI 证据。",
    )
    parser.add_argument(
        "--evidence-dir",
        default=None,
        help="证据输出目录（源码模式默认 examples/declarative-acceptance/evidence；安装模式默认 ./eprj3-doctor-demo-evidence）",
    )
    parser.add_argument(
        "--doctor",
        default=None,
        help="可选：用已安装的同版本 eprj3-doctor 可执行文件执行；省略时默认用当前工作树源码（PYTHONPATH=src）",
    )
    args = parser.parse_args(argv)
    try:
        evidence_dir = Path(args.evidence_dir) if args.evidence_dir else default_evidence_dir()
        summary = run_demo(evidence_dir, doctor=args.doctor, generator=generator)
    except (DemoError, OSError, ValueError, KeyError) as exc:
        sys.stderr.write(f"[demo_declarative] 失败: {exc}\n")
        return 1
    _print_result(summary, evidence_dir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
