#!/usr/bin/env python3
"""RC2 P0-3：把独立 Agent 盲测原始记录脱敏归档入仓库（可移植）。

将本机运行目录（--src，默认 <runs_root>）的 taskNN/record 原始记录
进行 JSON-aware 脱敏（解析对象/数组及内嵌 JSON 文本后，将字符串中的绝对路径→占位符）
并校验输出可被严格解析，再复制到 benchmarks/agent_blind/results/real_agent/records/taskNN/，
附 meta.json（宿主/模型/环境/独立性/已知限制，仅记录已知事实，不编造缺失元数据），
并把 graded 文件的 raw_evidence 改为仓库相对路径。

    python scripts/archive_blind_records.py [--src DIR] [--tasks 01,02,...]
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEST = REPO / "benchmarks" / "agent_blind" / "results" / "real_agent"
# 运行目录默认取仓库同级 agent_blind_runs，可用环境变量 EPRJ3_BLIND_RUNS 或 --src 覆盖（不硬编码本机路径）。
DEFAULT_SRC = Path(os.environ.get("EPRJ3_BLIND_RUNS", str(REPO.parent / "agent_blind_runs")))

# 已知运行环境事实（来自 lead 派发记录；不编造未知元数据）。
KNOWN_ENV = {
    "model_route": "teleagent-proxy/qwen4-max",
    "python": platform.python_version(),
    "platform": f"{platform.system()} {platform.release()}",
    "harness": "DeepSeek Harness subagent（独立会话）",
}
AGENT_BY_TASK = {"07": "blind-task07"}  # 其余由 blind-batch 批次执行


_WINDOWS_PATH_RE = re.compile(r"(?i)(?<![A-Za-z0-9_])[A-Z]:[\\/][^\s\"'<>|]+")


def _path_replacements(task: str, src: Path) -> list[tuple[str, str]]:
    """已知运行根优先、最长路径优先；同时覆盖本机分隔符与 JSON/POSIX 正斜杠写法。"""
    roots = [
        (src / f"task{task}", "<workdir>"),
        (src, "<runs_root>"),
        (REPO, "<repo>"),
        (Path.home(), "<userhome>"),
    ]
    replacements: list[tuple[str, str]] = []
    seen: set[str] = set()
    for root, placeholder in sorted(roots, key=lambda item: len(str(item[0])), reverse=True):
        for raw in (str(root), str(root).replace("\\", "/")):
            if raw and raw not in seen:
                replacements.append((raw, placeholder))
                seen.add(raw)
    return replacements


def _desensitize_string(text: str, task: str, src: Path) -> str:
    """对已经解码的单个字符串值脱敏；不得直接作用于外层 JSON 源文本。"""
    for old, new in _path_replacements(task, src):
        text = text.replace(old, new)
    # 兜底：已知根之外残留的盘符路径也替换。此时没有 JSON 转义层，不会吞掉引号前的反斜杠。
    return _WINDOWS_PATH_RE.sub("<abs_path>", text)


def _desensitize_value(value, task: str, src: Path, depth: int = 0):
    """递归处理对象/数组；对 MCP content[].text 这类内嵌 JSON 文本先解析再脱敏。"""
    if isinstance(value, dict):
        return {
            _desensitize_value(key, task, src, depth + 1): _desensitize_value(child, task, src, depth + 1)
            for key, child in value.items()
        }
    if isinstance(value, list):
        return [_desensitize_value(child, task, src, depth + 1) for child in value]
    if not isinstance(value, str):
        return value
    if depth < 12 and value.lstrip().startswith(("{", "[")):
        try:
            nested = json.loads(value)
        except json.JSONDecodeError:
            nested = None
        if isinstance(nested, (dict, list)):
            cleaned = _desensitize_value(nested, task, src, depth + 1)
            if cleaned == nested:
                # 属性值本身可能就是一段合法 JSON 文本；无路径替换时保留原字符串，
                # 避免把 {"a":1} 改写成 {"a": 1} 而改变工程字段的语义值。
                return value
            return json.dumps(cleaned, ensure_ascii=False)
    return _desensitize_string(value, task, src)


def desensitize(text: str, task: str, src: Path) -> str:
    """JSON-aware 脱敏并规范化输出；非 JSON 文本走纯文本兜底。

    旧实现对整份 JSON 源文本做正则，模板中用于转义内层引号的反斜杠会被一并吞掉。
    这里先严格解析外层；对解析后的字符串值替换路径，再统一序列化，因此外层与
    MCP 双重编码的 content[].text 都能保持可解析。
    """
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return _desensitize_string(text, task, src)
    if not isinstance(parsed, (dict, list)):
        return _desensitize_string(text, task, src)
    cleaned = _desensitize_value(parsed, task, src)
    return json.dumps(cleaned, ensure_ascii=False, indent=2) + "\n"


def read_text_robust(p: Path) -> str:
    """兼容 UTF-8 / UTF-8-BOM / UTF-16（PowerShell Out-File 可能写 UTF-16）。"""
    b = p.read_bytes()
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16")
    if b[:3] == b"\xef\xbb\xbf":
        return b.decode("utf-8-sig")
    return b.decode("utf-8")


def archive_task(task: str, src: Path) -> dict:
    rec_src = src / f"task{task}" / "record"
    if not rec_src.is_dir():
        return {"task": task, "status": "missing_source", "src": str(rec_src)}
    dest = DEST / "records" / f"task{task}"
    dest.mkdir(parents=True, exist_ok=True)
    copied = []
    for f in sorted(rec_src.glob("*.json")):
        raw = read_text_robust(f)
        cleaned = desensitize(raw, task, src)
        try:
            json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{f}: 脱敏结果不是有效 JSON，拒绝写入：{exc}") from exc
        (dest / f.name).write_text(cleaned, encoding="utf-8")
        copied.append(f.name)
    # meta.json：仅已知事实 + 文件时间戳（真实），不编造。
    concl = dest / "conclusion.json"
    mtime = datetime.fromtimestamp(concl.stat().st_mtime, tz=timezone.utc).isoformat() if concl.is_file() else None
    meta = {
        "task_id": task,
        "agent": AGENT_BY_TASK.get(task, "blind-batch"),
        "environment": KNOWN_ENV,
        "record_archived_at": datetime.now(timezone.utc).isoformat(),
        "source_record_mtime_utc": mtime,
        "independence": {
            "workdir_contents": "TASK.md + 工程 fixture（无 answers/expected.json）",
            "agent_reads": "仅 TASK.md + fixture + docs/AGENT_QUICKSTART.md；不读答案键",
            "fixture_modified": False,
            "grading": "harness 操作（setup/grade），结论来自真实工具调用",
        },
        "known_limitations": [
            "单一模型路由 qwen4-max（偶发 503）；未跨多宿主",
            "Agent 自主修正脚本字段命名/类型/编码计 0 人工干预（非人工介入）",
            "原始运行目录为本机临时目录，已脱敏归档；绝对路径以占位符表示",
            "路径脱敏为 JSON-aware 处理并校验可解析；归档仍含工具输出中来自公开测试夹具的衍生工程结构，不用于私有工程数据",
        ],
        "files": copied,
    }
    (dest / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"task": task, "status": "archived", "files": copied + ["meta.json"], "dest": str(dest.relative_to(REPO))}


def update_graded_relative() -> None:
    for f in sorted(DEST.glob("task_*_graded.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        tid = d.get("task_id")
        d["raw_evidence"] = f"records/task{tid}"
        d["raw_evidence_portable"] = True
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", default=str(DEFAULT_SRC))
    ap.add_argument("--tasks", default="01,02,03,04,05,06,07,08,09,10")
    args = ap.parse_args()
    src = Path(args.src)
    results = [archive_task(t.strip(), src) for t in args.tasks.split(",")]
    update_graded_relative()
    print(json.dumps(results, ensure_ascii=False, indent=2))
    ok = sum(1 for r in results if r["status"] == "archived")
    print(f"archived {ok}/{len(results)} tasks; graded raw_evidence → repo-relative")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
