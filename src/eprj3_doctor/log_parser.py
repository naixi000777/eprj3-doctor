"""V3 日志文档逐行解析与最终一致性状态还原引擎。

每条记录由 `||` 分隔外层一致性元数据与内层图元载荷，行尾通常带一个记录终止 `|`：
    {"type":"TYPE","id":"ID","ticket":1}||{"key":"value"}|
当内层为空字符串时表示删除该图元。官方落盘同时存在两种等价墓碑形态：
`{"type":"ATTR","id":"e1","ticket":2}|||`（空载荷 + 记录终止符）以及
`{"type":"ATTR","id":"e1","ticket":2}||`（空载荷，无记录终止符）。
因此必须先识别外层 `||`，再仅消费一个记录终止 `|`，不能把 `head||` 末尾的
分隔符误当成记录终止符剥离，否则会把合法墓碑误报为坏 JSON 头。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# 记录类型别名归一（与官方 V3 格式演进保持一致）
_TYPE_ALIASES: dict[str, str] = {
    "X_SIGNALS": "X_NET",
    "X_SIGNAL_GROUP": "X_NET_GROUP",
    "X_SIGNALS_GROUP": "X_NET_GROUP",
}


def normalize_record_type(raw_type: str) -> str:
    """归一化记录类型名称。"""
    return _TYPE_ALIASES.get(raw_type, raw_type)


@dataclass(slots=True)
class LogRecord:
    """单行 V3 日志记录。"""

    index: int
    file_line: int
    head: dict[str, Any] | None
    type: str
    id: str
    ticket: int | None
    client: str | None
    data_raw: str
    data: Any
    has_separator: bool
    parse_error: str | None = None
    # 分项错误（均同时汇总到 parse_error）；coverage 需要分别披露头/载荷/畸形行。
    head_error: str | None = None
    payload_error: str | None = None
    malformed_error: str | None = None

    @property
    def is_deleted(self) -> bool:
        """内层为空字符串视为删除。"""
        return self.has_separator and self.data_raw == ""


@dataclass(slots=True)
class ResolvedAtom:
    """最终一致性归并后的单个有效/已删除图元。"""

    key: tuple[str, str]
    type: str
    id: str
    data: Any
    deleted: bool
    winner: LogRecord
    history_count: int = 1
    # 仅出现带 parse_error 的候选、没有任何合法版本时：对象隔离，不参与规则检查。
    quarantined: bool = False
    # 被拒绝的带错候选（不覆盖上一合法 winner），供追溯。
    rejected_records: list[LogRecord] = field(default_factory=list)


@dataclass(slots=True)
class DocumentSection:
    """按 DOCHEAD 切分的文档段。"""

    index: int
    doc_type: str
    uuid: str
    client: str
    header: LogRecord | None
    records: list[LogRecord] = field(default_factory=list)
    atoms: list[ResolvedAtom] = field(default_factory=list)
    deleted: bool = False
    orphan: bool = False

    def active_atoms(self, atom_type: str | None = None) -> list[ResolvedAtom]:
        """返回未被删除的最终有效图元列表，可按 type 过滤。"""
        result: list[ResolvedAtom] = []
        for atom in self.atoms:
            if atom.deleted or atom.quarantined:
                continue
            if atom_type is not None and atom.type != atom_type:
                continue
            result.append(atom)
        return result


def parse_log_line(raw_line: str, index: int, file_line: int) -> LogRecord | None:
    """解析单行 V3 日志记录。空行返回 None。"""
    line = raw_line.rstrip("\r\n")
    if not line.strip():
        return None

    # 先定位外层分隔符 `||`，再仅从内层尾部消费一个记录终止 `|`。
    # 这样 `head||` 与 `head|||` 都得到 data_raw == ""，且不会破坏 `head||` 的外层头。
    sep_idx = line.find("||")
    has_separator = sep_idx >= 0
    if has_separator:
        head_str = line[:sep_idx]
        payload_with_terminator = line[sep_idx + 2 :]
        data_raw = payload_with_terminator[:-1] if payload_with_terminator.endswith("|") else payload_with_terminator
    else:
        head_str = line
        data_raw = ""

    head_error: str | None = None
    payload_error: str | None = None
    malformed_error: str | None = None
    head: dict[str, Any] | None = None
    try:
        parsed_head = json.loads(head_str)
        if isinstance(parsed_head, dict):
            head = parsed_head
        else:
            head_error = "外层记录头不是 JSON 对象"
    except json.JSONDecodeError as exc:
        head_error = f"外层记录头 JSON 解析失败: {exc.msg}"

    if not has_separator:
        malformed_error = "记录缺少外层分隔符 ||"

    raw_type = head.get("type") if head is not None else None
    if head is not None and (not isinstance(raw_type, str) or not raw_type.strip()):
        malformed_error = (
            f"{malformed_error}; 外层记录头缺少有效 type" if malformed_error else "外层记录头缺少有效 type"
        )
    rec_type = normalize_record_type(raw_type) if isinstance(raw_type, str) else ""
    rec_id = head.get("id") if head is not None and isinstance(head.get("id"), str) else ""
    raw_ticket = head.get("ticket") if head is not None else None
    ticket = raw_ticket if isinstance(raw_ticket, int) and not isinstance(raw_ticket, bool) else None
    client = head.get("client") if head is not None and isinstance(head.get("client"), str) else None

    data: Any = None
    if data_raw != "":
        try:
            data = json.loads(data_raw)
        except json.JSONDecodeError as exc:
            payload_error = f"内层载荷 JSON 解析失败: {exc.msg}"

    errors = [e for e in (head_error, payload_error, malformed_error) if e]
    parse_error = "; ".join(errors) if errors else None

    return LogRecord(
        index=index,
        file_line=file_line,
        head=head,
        type=rec_type,
        id=rec_id,
        ticket=ticket,
        client=client,
        data_raw=data_raw,
        data=data,
        has_separator=has_separator,
        parse_error=parse_error,
        head_error=head_error,
        payload_error=payload_error,
        malformed_error=malformed_error,
    )


def _is_preferred(candidate: LogRecord, current: LogRecord, doc_client: str) -> bool:
    """比较两份同 (type, id) 记录的最终一致性优先级：

    1. ticket 更大者胜出；
    2. ticket 相同时，保留文档头（或记录自身）client 更小者。
    """
    cand_ticket = candidate.ticket if candidate.ticket is not None else 0
    curr_ticket = current.ticket if current.ticket is not None else 0
    if cand_ticket != curr_ticket:
        return cand_ticket > curr_ticket

    cand_client = candidate.client if candidate.client is not None else doc_client
    curr_client = current.client if current.client is not None else doc_client
    return cand_client < curr_client


def _resolve_section_atoms(records: list[LogRecord], doc_client: str) -> tuple[list[ResolvedAtom], bool]:
    """对单个文档段执行最终一致性归并，并检查 DELETE_DOC 状态。

    fail-closed 候选规则：
    - 带 parse_error 的候选绝不成为可用 winner，也不覆盖上一合法版本；
    - 只有非法候选时原子标记 quarantined，active_atoms() 不返回它；
    - 后续出现合法候选时可替换隔离态（低 ticket 的合法旧版本也比坏候选可靠）；
    - 被拒绝的非法候选保留在 rejected_records，记录本身仍由 coverage 计入错误。
    """
    doc_deleted = False
    ordered_keys: list[tuple[str, str]] = []
    atoms_by_key: dict[tuple[str, str], ResolvedAtom] = {}

    for rec in records:
        if rec.parse_error is not None:
            atom_id = rec.id if rec.id else f"__invalid_{rec.index}"
            key = (rec.type or "__invalid__", atom_id)
            existing = atoms_by_key.get(key)
            if existing is None:
                atoms_by_key[key] = ResolvedAtom(
                    key=key,
                    type=rec.type or "__invalid__",
                    id=atom_id,
                    data=None,
                    deleted=False,
                    winner=rec,
                    history_count=1,
                    quarantined=True,
                    rejected_records=[rec],
                )
                ordered_keys.append(key)
            else:
                existing.history_count += 1
                existing.rejected_records.append(rec)
                # 坏候选永远不替换 winner（即使 ticket 更高）；原状态保持。
            continue
        if rec.type == "DOCHEAD" or rec.type == "EDIT_HEAD":
            continue
        if rec.type == "DELETE_DOC":
            if isinstance(rec.data, dict) and isinstance(rec.data.get("isDelete"), bool):
                doc_deleted = rec.data["isDelete"]
            continue

        atom_id = rec.id if rec.id else f"__noid_{rec.index}"
        key = (rec.type, atom_id)

        existing = atoms_by_key.get(key)
        if existing is None:
            atoms_by_key[key] = ResolvedAtom(
                key=key,
                type=rec.type,
                id=atom_id,
                data=rec.data,
                deleted=rec.is_deleted,
                winner=rec,
                history_count=1,
            )
            ordered_keys.append(key)
        else:
            existing.history_count += 1
            if existing.quarantined:
                existing.winner = rec
                existing.data = rec.data
                existing.deleted = rec.is_deleted
                existing.quarantined = False
                continue
            if _is_preferred(rec, existing.winner, doc_client):
                existing.winner = rec
                existing.data = rec.data
                existing.deleted = rec.is_deleted

    return [atoms_by_key[k] for k in ordered_keys], doc_deleted


def parse_log_text(text: str) -> list[DocumentSection]:
    """解析完整 V3 日志文本，按 DOCHEAD 分段并完成最终一致性去重。"""
    if text.startswith("\ufeff"):
        text = text[1:]

    records: list[LogRecord] = []
    for file_line, raw_line in enumerate(text.splitlines(), start=1):
        rec = parse_log_line(raw_line, index=len(records), file_line=file_line)
        if rec is not None:
            records.append(rec)

    sections: list[DocumentSection] = []
    current: DocumentSection | None = None
    pending_edit_heads: list[LogRecord] = []

    for rec in records:
        if rec.type == "DOCHEAD" and rec.parse_error is None:
            payload = rec.data if isinstance(rec.data, dict) else {}
            doc_type = payload.get("docType") if isinstance(payload.get("docType"), str) else ""
            uuid = payload.get("uuid") if isinstance(payload.get("uuid"), str) else ""
            client = payload.get("client") if isinstance(payload.get("client"), str) else ""
            current = DocumentSection(
                index=len(sections),
                doc_type=doc_type,
                uuid=uuid,
                client=client,
                header=rec,
                records=[rec],
            )
            sections.append(current)
            pending_edit_heads.clear()
            continue

        if current is None:
            if rec.type == "EDIT_HEAD" and rec.parse_error is None:
                pending_edit_heads.append(rec)
                continue
            current = DocumentSection(
                index=len(sections),
                doc_type="",
                uuid="",
                client="",
                header=None,
                records=[*pending_edit_heads],
                orphan=True,
            )
            sections.append(current)
            pending_edit_heads.clear()

        current.records.append(rec)

    if pending_edit_heads:
        sections.append(
            DocumentSection(
                index=len(sections),
                doc_type="",
                uuid="",
                client="",
                header=None,
                records=pending_edit_heads,
                orphan=True,
            )
        )

    for sec in sections:
        atoms, deleted = _resolve_section_atoms(sec.records, sec.client)
        sec.atoms = atoms
        sec.deleted = deleted

    return sections


def parse_log_file(path: str | Path) -> list[DocumentSection]:
    """从磁盘文件读取并解析 V3 日志文档。"""
    content = Path(path).read_text(encoding="utf-8")
    return parse_log_text(content)
