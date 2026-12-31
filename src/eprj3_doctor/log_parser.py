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
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .pad_geometry import MALFORMED, UNSUPPORTED_NATIVE_VARIANT, analyze_pad_path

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
    # JSON 可解码但不符合该记录类型的最小结构约束；同时写入 payload_error/parse_error。
    payload_schema_error: str | None = None
    # 合法原生写法但超出当前解析/几何能力（例如曲线 POLYGON path）：同样隔离，
    # 但不归入 MALFORMED，建议是升级/提交兼容样本而非“源文件损坏”。
    unsupported_native_variant: str | None = None
    # 统一问题分类：MALFORMED / UNSUPPORTED_NATIVE_VARIANT；无 parse_error 时为 None。
    issue_kind: str | None = None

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


def _schema_actual_type(value: Any) -> str:
    """返回 schema 错误信息中稳定、可读的 JSON 值类型。"""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "dict"
    return type(value).__name__


def _is_finite_number(value: Any) -> bool:
    """校验 V3 数值字段；bool 是 int 子类，但绝不应当作坐标/尺寸。

    官方真实样例中存在 uint/浮点混用，历史调用方也接受可完整解析的有限数值字符串
    （例如 PORT.x == "12.5"）。因此接受有限数值及其字符串表示，拒绝 bool、NaN、
    Infinity 与任意对象/数组。非有限值绝不能被安全地当成 0 参与几何判定。
    """
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        try:
            return math.isfinite(value)
        except OverflowError:
            return False
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return False
        try:
            return math.isfinite(float(text))
        except (ValueError, OverflowError):
            return False
    return False


class _PayloadValidator:
    """收集一条载荷的全部最小 schema 错误，不在首个错误处短路。"""

    def __init__(self, type_name: str, data: dict[str, Any], prefix: str | None = None) -> None:
        self.type_name = type_name
        self.prefix = prefix or type_name
        self.data = data
        self.errors: list[str] = []
        self.unsupported_error: str | None = None

    def add_error(self, field: str, expected: str, value: Any, *, missing: bool = False) -> None:
        if missing:
            actual = "missing（字段缺失）"
            preview = ""
        else:
            actual = _schema_actual_type(value)
            try:
                rendered = repr(value)
            except Exception:  # pragma: no cover - JSON 解码产物总有稳定 repr
                rendered = "<unrepresentable>"
            preview = rendered if len(rendered) <= 80 else rendered[:77] + "..."
        suffix = f"（值={preview}）" if preview else ""
        self.errors.append(f"{field}: 期望 {expected}，实际 {actual}{suffix}")

    @staticmethod
    def _matches(value: Any, kind: Any) -> bool:
        kinds = kind if isinstance(kind, tuple) else (kind,)
        for item in kinds:
            if item == "str" and isinstance(value, str):
                return True
            if item == "number" and _is_finite_number(value):
                return True
            if item == "zindex" and (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
            ):
                return True
            if item == "int" and isinstance(value, int) and not isinstance(value, bool):
                return True
            if item == "bool" and isinstance(value, bool):
                return True
            if item == "dict" and isinstance(value, dict):
                return True
            if item == "list" and isinstance(value, list):
                return True
        return False

    def check(
        self,
        key: str,
        kind: Any,
        *,
        required: bool = False,
        allow_none: bool = False,
        expected: str | None = None,
    ) -> None:
        field = f"{self.prefix}.{key}"
        label = expected or ("|".join(kind) if isinstance(kind, tuple) else kind)
        if kind == "number":
            label = expected or "number（有限数值，非 bool）"
        if key not in self.data:
            if required:
                self.add_error(field, label, None, missing=True)
            return
        value = self.data[key]
        if value is None and allow_none:
            return
        if not self._matches(value, kind):
            self.add_error(field, label, value)

    def absorb(self, nested: "_PayloadValidator") -> None:
        self.errors.extend(nested.errors)
        if nested.unsupported_error is not None and self.unsupported_error is None:
            self.unsupported_error = nested.unsupported_error

    def finish(self) -> str | None:
        if not self.errors:
            return None
        return "payload_schema_error: " + "; ".join(self.errors)


def _validate_payload_schema(record_type: str, data: Any) -> tuple[str | None, str | None]:
    """对非空且 JSON 可解码的载荷做按记录类型的最小结构校验。

    约束故意保持最小但覆盖实际会被 project_parser 消费的几何/文档关键字段：
    - 所有记录载荷都必须是 JSON 对象（dict）；null/数组/数字/字符串等标量均非法；
    - 坐标/尺寸/角度必须是有限数值（历史有限数值字符串兼容），bool/NaN/Infinity 非法；
    - 关键字段缺失同样拒绝，避免在好板副本上删除字段让解析器退回 0/空值而假绿。

    不约束未来新增字段；未知记录类型只要是 JSON 对象即可（仍由 coverage 披露未知类型）。
    """
    t = record_type or "<unknown>"
    if not isinstance(data, dict):
        return (
            (
                f"payload_schema_error: {t}.载荷: 期望 dict（JSON 对象），"
                f"实际 {_schema_actual_type(data)}（值={repr(data)[:80]}）"
            ),
            None,
        )

    v = _PayloadValidator(t, data)
    # zIndex 是显示层叠元数据，不是几何量：所有图元统一接受有限 JSON 数值或 null。
    # 保留 bool / 字符串 / NaN / Infinity 的拒收保护，避免把坏元数据当合法记录放行。
    if "zIndex" in data:
        v.check(
            "zIndex",
            "zindex",
            allow_none=True,
            expected="有限数（非 bool/NaN/Infinity）|null",
        )

    if record_type == "ATTR":
        # project_parser._index_attrs_by_parent / 丝印 ATTR：缺 parentId/key 会让键值/位号
        # 静默消失；value 在真实器件 ATTR 中允许 null，但不允许数组/对象等伪值。
        v.check("parentId", "str", required=True)
        v.check("key", "str", required=True)
        v.check("value", "str", required=True, allow_none=True, expected="str|null")
        for key in ("x", "y", "rotation", "fontSize", "angle"):
            v.check(key, "number", allow_none=True)
        v.check("layerId", "int", allow_none=True)
        for key in ("valueVisible", "keyVisible", "locked"):
            v.check(key, "bool", allow_none=True)
        v.check("origin", "str", allow_none=True)

    elif record_type == "COMPONENT":
        # 原理图读 x/y/rotation/isMirror；PCB 读 x/y/angle/attrs/layerId。
        v.check("x", "number", required=True)
        v.check("y", "number", required=True)
        v.check("rotation", "number", allow_none=True)
        v.check("angle", "number", allow_none=True)
        v.check("attrs", "dict")
        v.check("isMirror", "bool")
        v.check("layerId", "int", allow_none=True)
        for key in ("locked", "pinSwap", "footprintPrimitives"):
            v.check(key, "bool")
        v.check("partId", "str")
        v.check("yAxisDirection", "str")

    elif record_type == "PAD":
        # 坐标与 defaultPad/hole 尺寸直接决定焊盘几何承载与清空间距规则。
        # defaultPad 按原生 padType 分支：尺寸型必须有 width/height；POLYGON
        # 合法地没有宽高，必须校验并保留 path 几何，不能以 0 尺寸代入规则。
        v.check("centerX", "number", required=True)
        v.check("centerY", "number", required=True)
        if "defaultPad" not in data:
            v.add_error(
                "PAD.defaultPad",
                "dict（含 padType 与对应 width/height 或 POLYGON.path）",
                None,
                missing=True,
            )
        elif not isinstance(data["defaultPad"], dict):
            v.add_error("PAD.defaultPad", "dict", data["defaultPad"])
        else:
            nested = _PayloadValidator(t, data["defaultPad"], prefix="PAD.defaultPad")
            pad_type = data["defaultPad"].get("padType")
            if not isinstance(pad_type, str) or not pad_type.strip():
                nested.add_error(
                    "padType",
                    "非空 str（ELLIPSE|RECT|OVAL|POLYGON）",
                    pad_type,
                    missing="padType" not in data["defaultPad"],
                )
                # 兼容历史坏样本的诊断信息：缺少 padType 时仍指出已存在 width/height
                # 的类型错误，但不擅自猜测形状继续放行。
                if "width" in data["defaultPad"]:
                    nested.check("width", "number")
                if "height" in data["defaultPad"]:
                    nested.check("height", "number")
                nested.check("radius", "number", allow_none=True)
            elif pad_type in ("ELLIPSE", "RECT", "OVAL"):
                nested.check("width", "number", required=True)
                nested.check("height", "number", required=True)
                nested.check("radius", "number", allow_none=True)
            elif pad_type == "POLYGON":
                if "path" not in data["defaultPad"]:
                    nested.add_error(
                        "PAD.defaultPad.path",
                        "非空合法数组（CIRCLE 或起点+L 指令序列）",
                        None,
                        missing=True,
                    )
                else:
                    rule_path = analyze_pad_path(data["defaultPad"]["path"])
                    if rule_path.issue_kind == MALFORMED:
                        nested.errors.append(
                            f"PAD.defaultPad.path: 不是合法 POLYGON path：{rule_path.message}"
                        )
                    elif rule_path.issue_kind == UNSUPPORTED_NATIVE_VARIANT:
                        nested.unsupported_error = (
                            "unsupported_native_variant: PAD.defaultPad.path "
                            f"{rule_path.message}。该合法原生变体已隔离；请升级解析器或提交兼容性样本，"
                            "不会以近似的零尺寸/外接框冒充几何支持。"
                        )
            else:
                nested.unsupported_error = (
                    f"unsupported_native_variant: PAD.defaultPad.padType={pad_type!r} "
                    "是当前版本未支持的原生焊盘形状，无法确定其尺寸字段与几何语义；"
                    "已 fail-closed 隔离。建议升级解析器或提交兼容性样本，申报时请保留该限制。"
                )
            v.absorb(nested)
        hole = data.get("hole")
        if hole is not None:
            if not isinstance(hole, dict):
                v.add_error("PAD.hole", "dict|null", hole)
            else:
                nested = _PayloadValidator(t, hole, prefix="PAD.hole")
                nested.check("width", "number", required=True)
                nested.check("height", "number", required=True)
                nested.check("holeType", "str", allow_none=True)
                nested.check("cornerRadius", "number", allow_none=True)
                v.absorb(nested)
        v.check("netName", "str", allow_none=True)
        v.check("layerId", "int", allow_none=True)
        v.check("num", "str", allow_none=True)
        v.check("padType", "str", allow_none=True)
        v.check("specialPad", "list")
        for key in ("padAngle", "padOffsetX", "padOffsetY", "relativeAngle"):
            v.check(key, "number", allow_none=True)
        for key in ("plated", "locked"):
            v.check(key, "bool")

    elif record_type == "LINE":
        # 原理图 LINE 用 lineGroup；PCB LINE 另读 width/netName/layerId。四端点必填。
        for key in ("startX", "startY", "endX", "endY"):
            v.check(key, "number", required=True)
        v.check("width", "number")
        v.check("layerId", "int", allow_none=True)
        v.check("netName", "str", allow_none=True)
        v.check("lineGroup", "str", allow_none=True)
        v.check("yAxisDirection", "str")

    elif record_type == "ARC":
        for key in ("startX", "startY", "endX", "endY"):
            v.check(key, "number", required=True)
        v.check("width", "number")
        v.check("angle", "number", allow_none=True)
        v.check("layerId", "int", allow_none=True)
        v.check("netName", "str", allow_none=True)
        v.check("arcType", "str", allow_none=True)

    elif record_type == "VIA":
        for key in ("centerX", "centerY", "holeDiameter", "viaDiameter"):
            v.check(key, "number", required=True)
        v.check("netName", "str", allow_none=True)
        v.check("layerId", "int", allow_none=True)

    elif record_type == "POLY":
        # 真实格式有四种合法分支：PCB/原理图 path 型、图元 points 型、面板 ploys 型。
        if any(key in data for key in ("path", "polyType", "layerId")):
            v.check("path", "list", required=True, allow_none=True)
            v.check("polyType", "str", required=True)
            v.check("layerId", "int", required=True)
            v.check("width", "number", required=True)
            v.check("netName", "str", allow_none=True)
            v.check("groupId", ("int", "str"), allow_none=True, expected="int|str|null")
        elif "ploys" in data:
            v.check("ploys", "list", required=True)
            v.check("layer", "int", allow_none=True)
            v.check("rotation", "number", allow_none=True)
            v.check("strokeWidth", "number", allow_none=True)
            v.check("matrix", "list")
        elif "points" in data:
            v.check("points", "list", required=True)
            v.check("closed", "bool", allow_none=True)
            v.check("strokeWidth", "number", allow_none=True)
            points = data.get("points")
            if isinstance(points, list):
                for i, point in enumerate(points):
                    if not isinstance(point, dict):
                        v.add_error(f"POLY.points[{i}]", "dict（含 number 类型 x/y）", point)
                        continue
                    nested = _PayloadValidator(t, point, prefix=f"POLY.points[{i}]")
                    nested.check("x", "number", required=True)
                    nested.check("y", "number", required=True)
                    v.absorb(nested)
        else:
            v.add_error(
                "POLY.几何字段",
                "非空几何结构（path|points|ploys 及其类型字段）",
                None,
                missing=True,
            )

    elif record_type == "NET":
        for key in ("netType", "specialColor", "differentialName", "equalLengthGroupName"):
            v.check(key, "str", allow_none=True)
        for key in ("retLine", "isPositiveNet"):
            v.check(key, "bool", allow_none=True)

    elif record_type in ("NETLABEL", "PORT"):
        name_keys = ("net", "name", "text") if record_type == "NETLABEL" else ("net", "name")
        has_name = False
        for key in name_keys:
            if key not in data:
                continue
            value = data[key]
            if value is None:
                continue
            if not isinstance(value, str):
                v.add_error(f"{t}.{key}", "str|null", value)
            elif value.strip():
                has_name = True
        if not has_name:
            v.add_error(
                f"{t}.{name_keys[0]}",
                f"非空 str（{'/'.join(name_keys)} 至少一项）",
                None,
                missing=True,
            )
        v.check("x", "number", required=True)
        v.check("y", "number", required=True)
        v.check("rotation", "number", allow_none=True)
        v.check("angle", "number", allow_none=True)
        v.check("layerId", "int", allow_none=True)

    elif record_type == "PIN":
        v.check("x", "number", required=True)
        v.check("y", "number", required=True)
        v.check("length", "number")
        v.check("rotation", "number")
        v.check("partId", "str")
        v.check("groupId", "str", allow_none=True)
        v.check("display", "bool")
        v.check("locked", "bool")
        v.check("pinShape", "str", allow_none=True)
        v.check("color", "str", allow_none=True)
        v.check("yAxisDirection", "str")

    elif record_type == "META":
        # 真实 META 载荷是文档元数据对象，不是字符串；核心 title 必须为 str。
        v.check("title", "str", required=True)
        v.check("attributes", "dict", allow_none=True)
        v.check("tags", "list", allow_none=True)
        v.check("images", ("list", "str"), allow_none=True, expected="list|str|null")
        v.check("docType", ("int", "str"), allow_none=True, expected="int|str|null")
        for key in ("parent", "source", "board", "folder", "description", "schematic", "simSchematic"):
            v.check(key, "str", allow_none=True)

    elif record_type == "STRING":
        # 丝印文本对象：清空 text 或坐标类型错误会直接抹掉规则输入，必须拒绝。
        v.check("text", "str", required=True)
        v.check("x", "number", required=True)
        v.check("y", "number", required=True)
        for key in ("fontSize", "angle", "rotation", "strokeWidth"):
            v.check(key, "number", allow_none=True)
        v.check("layerId", "int", allow_none=True)
        v.check("fontFamily", "str", allow_none=True)
        v.check("origin", "str", allow_none=True)

    elif record_type == "WIRE":
        # WIRE 本身真实样例可为空对象（仅作 LINE.lineGroup 的标识）；{} 是合法载荷。
        v.check("netName", "str", allow_none=True)
        v.check("yAxisDirection", "str")

    elif record_type == "DOCHEAD":
        v.check("docType", "str", required=True)
        for key in ("uuid", "client", "editVersion"):
            v.check(key, "str", allow_none=True)
        v.check("version", ("str", "number"), allow_none=True, expected="str|number|null")
        v.check("user", "dict", allow_none=True)

    elif record_type == "DELETE_DOC":
        # 仅严格 bool 的 isDelete 才能改变最终删除态；1/0/"true" 等不得强转。
        v.check("isDelete", "bool", required=True)

    elif record_type == "CANVAS":
        for key in ("originX", "originY"):
            v.check(key, "number", allow_none=True)
        for key in ("unit", "gridType", "multiGridType", "layerBrightness", "yAxisDirection"):
            v.check(key, "str", allow_none=True)
        for key in ("gridXSize", "gridYSize", "snapXSize", "snapYSize", "highlightValue"):
            v.check(key, "number", allow_none=True)
        v.check("multiGridRatio", "number", allow_none=True)

    elif record_type == "TEXT":
        for key in ("x", "y", "rotation"):
            v.check(key, "number", allow_none=True)
        v.check("value", "str", allow_none=True)
        v.check("partId", "str", allow_none=True)

    elif record_type == "RECT":
        for key in ("dotX1", "dotY1", "dotX2", "dotY2", "radiusX", "radiusY", "rotation"):
            v.check(key, "number")
        v.check("strokeWidth", "number", allow_none=True)
        v.check("fillStyle", "str", allow_none=True)
        v.check("strokeStyle", "str", allow_none=True)
        v.check("text", "dict", allow_none=True)

    elif record_type == "PART":
        v.check("title", "str", allow_none=True)
        v.check("BBOX", "list", allow_none=True)
        v.check("Footprints", "list", allow_none=True)

    elif record_type == "OBJ":
        for key in ("startX", "startY", "width", "height", "rotation"):
            v.check(key, "number")
        v.check("isMirror", "bool")
        v.check("fileName", "str", allow_none=True)
        v.check("content", "str", allow_none=True)
        v.check("locked", "bool")
        v.check("partId", "str", allow_none=True)

    elif record_type == "TABLE":
        for key in ("startX", "startY", "rotation"):
            v.check(key, "number", allow_none=True)
        for key in ("rowSizes", "colSizes", "rowLocked", "colLocked", "tableCell"):
            v.check(key, "list")
        v.check("partId", "str", allow_none=True)

    elif record_type == "PAD_NET":
        v.check("padNet", "str", allow_none=True)
        v.check("padLen", "number", allow_none=True)
        v.check("propagationDelay", "number", allow_none=True)
        v.check("attrsMap", "dict", allow_none=True)

    elif record_type in ("FILL", "POUR"):
        v.check("netName", "str", allow_none=True)
        v.check("layerId", "int", allow_none=True)
        v.check("width", "number", allow_none=True)
        v.check("path", "list")

    elif record_type == "POURED":
        v.check("pourFill", "list", required=True)

    elif record_type == "BLOB":
        v.check("filename", "str", allow_none=True)
        v.check("content", "str", allow_none=True)

    elif record_type == "LAYER":
        v.check("layerId", "int", allow_none=True)
        v.check("layerName", "str", allow_none=True)
        v.check("layerType", "str", allow_none=True)
        for key in ("use", "show", "locked"):
            v.check(key, "bool", allow_none=True)

    elif record_type == "LAYER_PHYS":
        for key in ("thickness", "permittivity", "lossTangent"):
            v.check(key, "number", allow_none=True)
        v.check("isKeepIsland", "bool", allow_none=True)

    elif record_type == "ACTIVE_LAYER":
        v.check("layerId", "int", allow_none=True)

    schema_error = v.finish()
    unsupported_error = None if v.errors else v.unsupported_error
    return schema_error, unsupported_error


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
    payload_schema_error: str | None = None
    unsupported_native_variant: str | None = None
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
        else:
            payload_schema_error, unsupported_native_variant = _validate_payload_schema(rec_type, data)
            if payload_schema_error is not None:
                # 结构错误归入载荷错误，现有 coverage/project_parser 无需新增字段即可计数；
                # parse_error 触发 _resolve_section_atoms 的 fail-closed 隔离路径。
                payload_error = payload_schema_error
            elif unsupported_native_variant is not None:
                # 合法原生但尚未支持：与结构损坏共用 fail-closed 隔离路径，但保留
                # 独立的错误类别和建议，不把变体误报为源文件 MALFORMED。
                payload_error = unsupported_native_variant

    errors = [e for e in (head_error, payload_error, malformed_error) if e]
    parse_error = "; ".join(errors) if errors else None
    if parse_error is None:
        issue_kind = None
    elif (
        unsupported_native_variant is not None
        and payload_error == unsupported_native_variant
        and head_error is None
        and malformed_error is None
    ):
        issue_kind = UNSUPPORTED_NATIVE_VARIANT
    else:
        issue_kind = MALFORMED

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
        payload_schema_error=payload_schema_error,
        unsupported_native_variant=unsupported_native_variant,
        issue_kind=issue_kind,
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
    # DELETE_DOC 与普通图元共用最终一致性优先级：ticket 大者胜；同 ticket 取文档头
    # （或记录自身）client 更小者。只保留通过 schema 的最佳候选，重复/非法候选不覆盖。
    best_delete: LogRecord | None = None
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
            if best_delete is None or _is_preferred(rec, best_delete, doc_client):
                best_delete = rec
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

    doc_deleted = bool(best_delete is not None and best_delete.data["isDelete"])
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
