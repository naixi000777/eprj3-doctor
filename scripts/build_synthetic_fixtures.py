#!/usr/bin/env python3
"""Build the v0.2.2 authorized fixture set deterministically (standard library only).

The ten board-shaped fixtures are freshly generated derivatives of the
repository's explicitly MIT-licensed ``tests/fixtures/mit-example`` (whose
upstream is Jeason Liu / linxi27667, MIT).  No legacy easyeda/eprj3-format
fixture bytes are read by this script.  The twelve DRC cases are original,
minimal synthetic log projects written from scratch; they contain only the
geometry each case needs.

Usage:
    python scripts/build_synthetic_fixtures.py
    python scripts/build_synthetic_fixtures.py --only good-board silk-over-pad

Running the script is idempotent.  It never commits and never writes outside
``tests/fixtures`` and the audit report path named below.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any, Callable

REPO = Path(__file__).resolve().parents[1]
FX = REPO / "tests" / "fixtures"
SOURCE = FX / "mit-example"

BOARD_CASES = [
    "good-board",
    "dfm-annular",
    "dfm-clearance",
    "dfm-testpoint",
    "sch-pcb-mismatch",
    "silk-over-pad",
    "no-outline",
    "dup-refdes",
    "floating-net",
    "multiboard-scope",
]
DRC_CASES = [
    "01-same-layer-diffnet-violation",
    "02-same-layer-diffnet-ok",
    "03-same-net-close",
    "04-diff-layer-projection-cross",
    "05-below-threshold",
    "06-at-threshold",
    "07-above-threshold",
    "08-crossing-tracks",
    "09-parallel-tracks",
    "10-endpoint-near",
    "11-unsupported-arc",
    "12-unsupported-pad-pad",
]
ALL_CASES = [*BOARD_CASES, "drc-cases"]

# Stable identifiers visible to the test suite.  They are deliberately new and
# independent from the withdrawn legacy fixtures.
GOOD = {
    "pcb_title": "PCB1",
    "sch_title": "Schematic1",
    "track_a": "synth_track_gnd_a",
    "track_b": "synth_track_gnd_b",
    "gnd_tp": "synth_gnd_testpoint",
    "ctrl_tp": "synth_ctrl_testpoint",
}
MB = {
    "board2": "b0a2d00000000002",
    "sch2": "5c42d00000000002",
    "page2": "e2a2d00000000002",
    "pcb2": "d0c2f00000000002",
}


def _dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_records(path: Path) -> list[tuple[dict[str, Any], Any]]:
    records: list[tuple[dict[str, Any], Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        head_s, sep, rest = line.partition("||")
        if not sep:
            # The authorized source is entirely V3 log lines; fail loudly if not.
            raise ValueError(f"unexpected non-V3 line in {path}: {line[:80]!r}")
        if not rest.endswith("|"):
            raise ValueError(f"missing record terminator in {path}")
        body = rest[:-1]
        records.append((json.loads(head_s), json.loads(body) if body else None))
    return records


def _write_records(path: Path, records: list[tuple[dict[str, Any], Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out: list[str] = []
    for head, payload in records:
        out.append(_dump(head) + "||" + ("|" if payload is None else _dump(payload) + "|"))
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def _map(obj: Any, fn: Callable[[Any], Any]) -> Any:
    if isinstance(obj, dict):
        return {k: _map(v, fn) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_map(v, fn) for v in obj]
    return fn(obj)


def _replace_string(value: Any, old: str, new: str) -> Any:
    return new if value == old else value


def _rename_designator(obj: Any, old: str, new: str, *, text: bool) -> Any:
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            if k in ("Designator", "value") and v == old:
                # ATTR records carry key=Designator/value=...; embedded attrs
                # use the direct Designator key.  Never touch unrelated values.
                if k == "Designator" or obj.get("key") == "Designator":
                    out[k] = new
                    continue
            if text and k == "text" and v == old:
                out[k] = new
                continue
            out[k] = _rename_designator(v, old, new, text=text)
        return out
    if isinstance(obj, list):
        return [_rename_designator(v, old, new, text=text) for v in obj]
    return obj


def _record(record_type: str, record_id: str, payload: dict[str, Any], ticket: int) -> tuple[dict[str, Any], dict[str, Any]]:
    return {"type": record_type, "ticket": ticket, "id": record_id}, payload


def _line(record_type: str, record_id: str, payload: dict[str, Any], ticket: int) -> str:
    head, body = _record(record_type, record_id, payload, ticket)
    return _dump(head) + "||" + _dump(body) + "|"


def _standalone_pad(record_id: str, *, net: str, x: float, y: float,
                    outer_mil: float, hole_mil: float, plated: bool, ticket: int) -> str:
    payload = {
        "partitionId": "",
        "groupId": 0,
        "netName": net,
        "layerId": 1,
        "num": "1",
        "centerX": x,
        "centerY": y,
        "padAngle": 0,
        "hole": {"holeType": "ROUND", "width": hole_mil, "height": hole_mil},
        "defaultPad": {"padType": "ELLIPSE", "width": outer_mil, "height": outer_mil},
        "specialPad": [],
        "padOffsetX": 0,
        "padOffsetY": 0,
        "relativeAngle": 0,
        "plated": plated,
        "padType": "NORMAL",
        "locked": False,
        "zIndex": -1,
    }
    return _line("PAD", record_id, payload, ticket)


def _copper_line(record_id: str, *, net: str, layer: int, x1: float, y1: float,
                 x2: float, y2: float, width: float, ticket: int) -> str:
    payload = {
        "partitionId": "",
        "groupId": 0,
        "netName": net,
        "layerId": layer,
        "startX": x1,
        "startY": y1,
        "endX": x2,
        "endY": y2,
        "width": width,
        "locked": False,
        "zIndex": -1,
    }
    return _line("LINE", record_id, payload, ticket)


def _copy_source(dst: Path) -> None:
    """Copy only the MIT sample's five project files into a fresh directory."""
    if dst.exists():
        resolved = dst.resolve()
        if resolved.parent.parent != FX.resolve() or resolved.name != "project" or resolved.parent.name not in BOARD_CASES:
            raise RuntimeError(f"refusing to remove unexpected path: {resolved}")
        shutil.rmtree(resolved)
    (dst / "pcb").mkdir(parents=True)
    (dst / "sch" / "Schematic1").mkdir(parents=True)
    for source_rel, dest_rel in (
        ("pcb/PCB1.epcb2", "pcb/PCB1.epcb2"),
        ("sch/Schematic1/P1.esch2", "sch/Schematic1/P1.esch2"),
        # Keep the historical lowercase spelling used by the project's fixture
        # paths, independent of the case-insensitive Windows source listing.
        ("sch/Schematic1/Schematic1.ecfg", "sch/Schematic1/schematic1.ecfg"),
        ("sch/Schematic1/Schematic1.evar", "sch/Schematic1/Schematic1.evar"),
    ):
        shutil.copyfile(SOURCE / source_rel, dst / dest_rel)


def _base_project(case: str) -> Path:
    """MIT-derived clean board with fresh project identity, VCC net, C3, TP and tracks."""
    dst = FX / case / "project"
    _copy_source(dst)
    old_index = SOURCE / "typec_555_breath_led.eprj3"
    index = json.loads(old_index.read_text(encoding="utf-8"))
    index["name"] = f"mit-derived-{case}"
    # Keep profile UUIDs: they are copied from the licensed source as part of
    # this authorized derivative.  The project name and generated bytes differ.
    (dst / f"{case}.eprj3").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    pcb = dst / "pcb" / "PCB1.epcb2"
    recs = _read_records(pcb)
    changed: list[tuple[dict[str, Any], Any]] = []
    for head, payload in recs:
        if payload is not None:
            p = _map(payload, lambda v: _replace_string(v, "VBUS5V", "VCC"))
            p = _rename_designator(p, "C2", "C3", text=True)
            payload = p
        changed.append((head, payload))
    _write_records(pcb, changed)
    pcb.write_text(
        pcb.read_text(encoding="utf-8")
        + _copper_line(GOOD["track_a"], net="GND", layer=1, x1=520, y1=760, x2=820, y2=760, width=10, ticket=88001) + "\n"
        + _copper_line(GOOD["track_b"], net="GND", layer=1, x1=820, y1=760, x2=1000, y2=760, width=10, ticket=88002) + "\n"
        + _standalone_pad(GOOD["gnd_tp"], net="GND", x=1450, y=850, outer_mil=60, hole_mil=24, plated=True, ticket=88003) + "\n"
        + _standalone_pad(GOOD["ctrl_tp"], net="CTRL_CAP", x=1320, y=850, outer_mil=60, hole_mil=24, plated=True, ticket=88004) + "\n",
        encoding="utf-8",
    )

    sch = dst / "sch" / "Schematic1" / "P1.esch2"
    recs = _read_records(sch)
    out = []
    for head, payload in recs:
        if payload is not None:
            payload = _map(payload, lambda v: _replace_string(v, "VBUS5V", "VCC"))
            payload = _rename_designator(payload, "C2", "C3", text=False)
        out.append((head, payload))
    _write_records(sch, out)
    ecfg = dst / "sch" / "Schematic1" / "schematic1.ecfg"
    recs = _read_records(ecfg)
    out = []
    for head, payload in recs:
        if payload is not None:
            payload = _map(payload, lambda v: _replace_string(v, "VBUS5V", "VCC"))
        out.append((head, payload))
    _write_records(ecfg, out)
    return dst


def _append_pcb(path: Path, lines: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(text + "\n".join(lines) + "\n", encoding="utf-8")


def _expected(case: str, description: str, *, strict: bool = False,
              exit_code: int = 0, errors: int = 0, warnings: int = 0,
              rules: list[str] | None = None, findings: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {
        "case": case,
        "description": description,
        "strict": strict,
        "expected_exit_code": exit_code,
        "expected_error": errors,
        "expected_warning": warnings,
        "expected_rule_ids": rules or [],
    }
    if findings is not None:
        out["findings"] = findings
    return out


def _build_board_case(case: str) -> None:
    dst = _base_project(case)
    pcb = dst / "pcb" / "PCB1.epcb2"
    sch = dst / "sch" / "Schematic1" / "P1.esch2"
    exp_dir = FX / case
    if case == "good-board":
        expected = _expected(case, "MIT 派生自创干净对照板：VCC/GND、C3、显式 GND 测试点、两条同网 GND 走线；standard 档 0 findings", findings=[])
    elif case == "silk-over-pad":
        recs = _read_records(pcb)
        out = []
        for head, payload in recs:
            if head.get("type") == "ATTR" and head.get("id") == "1de0f43175bc7d3ee18" and payload is not None:
                payload = {**payload, "x": 860, "y": 520}
            out.append((head, payload))
        _write_records(pcb, out)
        expected = _expected(case, "MIT 派生：C1 丝印移动到焊盘位置，strict 下仅 W001 silk_on_pad", strict=True,
                             exit_code=1, warnings=1, rules=["W001"],
                             findings=[{"rule_id": "W001", "designator": "C1", "kind": "silk_on_pad"}])
    elif case == "sch-pcb-mismatch":
        recs = _read_records(pcb)
        out = []
        for head, payload in recs:
            if payload is not None:
                payload = _rename_designator(payload, "C3", "C99", text=True)
            out.append((head, payload))
        _write_records(pcb, out)
        expected = _expected(case, "MIT 派生：PCB 的 C3 改为 C99 → E005 missing_in_pcb C3 与 extra_in_pcb C99", exit_code=1,
                             errors=2, rules=["E005"], findings=[
                                 {"rule_id": "E005", "designator": "C3", "kind": "missing_in_pcb"},
                                 {"rule_id": "E005", "designator": "C99", "kind": "extra_in_pcb"},
                             ])
    elif case == "no-outline":
        recs = _read_records(pcb)
        out = []
        for head, payload in recs:
            if head.get("type") == "POLY" and isinstance(payload, dict) and payload.get("polyType") == "BOARD_OUTLINE":
                continue
            out.append((head, payload))
        _write_records(pcb, out)
        expected = _expected(case, "MIT 派生：移除唯一 BOARD_OUTLINE → W003", warnings=1, rules=["W003"],
                             findings=[{"rule_id": "W003", "designator": None, "kind": "-"}])
    elif case == "dup-refdes":
        recs = _read_records(sch)
        out = []
        for head, payload in recs:
            if payload is not None:
                payload = _rename_designator(payload, "R2", "R1", text=False)
            out.append((head, payload))
        _write_records(sch, out)
        expected = _expected(case, "MIT 派生：原理图 R2→R1 重复位号 → E002×2 + E005 extra_in_pcb R2", exit_code=1, errors=3,
                             rules=["E002", "E005"], findings=[
                                 {"rule_id": "E002", "designator": "R1", "kind": "schematic"},
                                 {"rule_id": "E002", "designator": "R1", "kind": "schematic"},
                                 {"rule_id": "E005", "designator": "R2", "kind": "extra_in_pcb"},
                             ])
    elif case == "floating-net":
        recs = _read_records(sch)
        out = []
        for head, payload in recs:
            if head.get("type") == "COMPONENT" and head.get("id") == "eb1ae846ee83c62c" and payload is not None:
                payload = {**payload, "x": 760}
            out.append((head, payload))
        _write_records(sch, out)
        expected = _expected(case, "MIT 派生：原理图 R1 移离导线 → E001 两引脚悬空", exit_code=1, errors=2, rules=["E001"],
                             findings=[
                                 {"rule_id": "E001", "designator": "R1", "kind": "pin"},
                                 {"rule_id": "E001", "designator": "R1", "kind": "pin"},
                             ])
    elif case == "dfm-annular":
        _append_pcb(pcb, [
            _standalone_pad("synth_thin_annulus_plated", net="GND", x=1350, y=150,
                            outer_mil=60, hole_mil=58.4252, plated=True, ticket=88101),
            _standalone_pad("synth_thin_annulus_npth", net="", x=1480, y=150,
                            outer_mil=60, hole_mil=58.4252, plated=False, ticket=88102),
        ])
        expected = _expected(case, "MIT 派生：追加电镀同心圆孔环 0.02mm 焊盘；同尺寸 NPTH 不报 → W004×1", warnings=1,
                             rules=["W004"], findings=[{"rule_id": "W004", "designator": None, "kind": "pad"}])
    elif case == "dfm-clearance":
        _append_pcb(pcb, [
            _copper_line("synth_gap_vcc", net="VCC", layer=1, x1=1200, y1=500, x2=1400, y2=500, width=40, ticket=88201),
            _copper_line("synth_gap_gnd", net="GND", layer=1, x1=1200, y1=541.9685, x2=1400, y2=541.9685, width=40, ticket=88202),
            _copper_line("synth_same_vcc_a", net="VCC", layer=1, x1=1200, y1=600, x2=1400, y2=600, width=40, ticket=88203),
            _copper_line("synth_same_vcc_b", net="VCC", layer=1, x1=1200, y1=641.9685, x2=1400, y2=641.9685, width=40, ticket=88204),
        ])
        expected = _expected(case, "MIT 派生：VCC/GND 平行线铜边间距 0.05mm；同网近线不报 → E006×1", exit_code=1, errors=1,
                             rules=["E006"])
    elif case == "dfm-testpoint":
        (dst / ".eprj3doctor.json").write_text(json.dumps({"rules": {"testpoint_coverage": {"enabled": True}}}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        expected = _expected(case, "MIT 派生：项目配置开启 W005；VCC 无独立测试点、GND 有独立焊盘 → 仅 VCC info", rules=["W005"])
    elif case == "multiboard-scope":
        _finish_multiboard(dst)
        expected = _expected(case, "MIT 派生双板：两板共享图元 ID/位号；Board1 内 R2→R1 同板重复 → E002×2 + E005 extra_in_pcb R2", exit_code=1,
                             errors=3, rules=["E002", "E005"], findings=[
                                 {"rule_id": "E002", "designator": "R1", "kind": "schematic"},
                                 {"rule_id": "E002", "designator": "R1", "kind": "schematic"},
                                 {"rule_id": "E005", "designator": "R2", "kind": "extra_in_pcb"},
                             ])
    else:
        raise AssertionError(case)
    (exp_dir / "expected.json").write_text(json.dumps(expected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _finish_multiboard(dst: Path) -> None:
    """Clone the licensed board into an original two-board scoped fixture."""
    index_path = next(dst.glob("*.eprj3"))
    idx = json.loads(index_path.read_text(encoding="utf-8"))
    prof = idx["profile"]
    old_board = next(iter(prof["boards"]))
    old_sch = next(iter(prof["schematics"]))
    old_pcb = next(iter(prof["pcbs"]))
    old_page = next(iter(prof["sheets"]))
    mapping = {
        old_board: MB["board2"],
        old_sch: MB["sch2"],
        old_page: MB["page2"],
        old_pcb: MB["pcb2"],
    }
    # Copy the schematic tree and rewrite only document identities in log/JSON.
    sch_src = dst / "sch" / "Schematic1"
    sch_dst = dst / "sch" / "Schematic2"
    shutil.copytree(sch_src, sch_dst)
    for path in sch_dst.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for a, b in mapping.items():
            text = text.replace(a, b)
        path.write_text(text, encoding="utf-8")
    pcb_src = dst / "pcb" / "PCB1.epcb2"
    pcb_dst = dst / "pcb" / "PCB2.epcb2"
    text = pcb_src.read_text(encoding="utf-8")
    for a, b in mapping.items():
        text = text.replace(a, b)
    text = text.replace('"title":"PCB1"', '"title":"PCB2"')
    pcb_dst.write_text(text, encoding="utf-8")
    prof["boards"][MB["board2"]] = {"uuid": MB["board2"], "title": "Board2", "zIndex": 2}
    prof["schematics"][MB["sch2"]] = {**prof["schematics"][old_sch], "uuid": MB["sch2"], "name": "Schematic2", "board": MB["board2"]}
    prof["sheets"][MB["page2"]] = {**prof["sheets"][old_page], "uuid": MB["page2"], "schematic_uuid": MB["sch2"]}
    prof["pcbs"][MB["pcb2"]] = {**prof["pcbs"][old_pcb], "uuid": MB["pcb2"], "title": "PCB2", "board": MB["board2"]}
    idx["name"] = "mit-derived-multiboard-scope"
    index_path.write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Board1 schematic R2→R1: the single deliberate same-board duplicate.
    p1 = sch_src / "P1.esch2"
    recs = _read_records(p1)
    out = []
    for head, payload in recs:
        if payload is not None:
            payload = _rename_designator(payload, "R2", "R1", text=False)
        out.append((head, payload))
    _write_records(p1, out)


def _drc_project(case: str, records: list[str], title: str) -> tuple[Path, list[str]]:
    d = FX / "drc-cases" / case
    if d.exists():
        resolved = d.resolve()
        if resolved.parent != (FX / "drc-cases").resolve() or resolved.name not in DRC_CASES:
            raise RuntimeError(f"refusing to remove unexpected path: {resolved}")
        shutil.rmtree(resolved)
    proj = d / "project"
    (proj / "pcb").mkdir(parents=True)
    index = {
        "name": f"original-synthetic-{case}",
        "format": "folder",
        "boards": [],
        "profile": {"boards": {}, "schematics": {}, "sheets": {}, "pcbs": {}, "panels": {}, "simSchematics": {}, "simulations": {}},
    }
    (proj / f"{case}.eprj3").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (proj / ".eprj3doctor.json").write_text(json.dumps({"rules": {"clearance": {"min_clearance_mm": 0.102}}}, indent=2) + "\n", encoding="utf-8")
    doc_uuid = hashlib.sha256(("docs:" + case).encode()).hexdigest()[:16]
    header = _dump({"type": "DOCHEAD", "ticket": 1}) + "||" + _dump({
        "docType": "PCB", "client": "synthetic-local", "uuid": doc_uuid,
        "updateTime": 1800000000000, "version": "1800000000000", "editVersion": "2.3.0", "user": {},
    }) + "|"
    meta = _line("META", "META", {"title": title}, 1)
    canvas = _line("CANVAS", "CANVAS", {"originX": 0, "originY": 0}, 1)
    (proj / "pcb" / "PCB1.epcb2").write_text("\n".join([header, meta, canvas, *records]) + "\n", encoding="utf-8")
    return d, []


def _build_drc_cases() -> None:
    base = FX / "drc-cases"
    definitions: list[tuple[str, str, str, list[str], list[str], dict[str, Any]]] = []
    L = _copper_line
    P = _standalone_pad

    def add(case: str, expected: str, note: str, ids: list[str], records: list[str], **extra: Any) -> None:
        definitions.append((case, expected, note, ids, records, extra))

    add("01-same-layer-diffnet-violation", "violation", "层1 异网 VCC/GND 平行走线，线宽10mil，中心距12mil，铜边间隙2mil=0.0508mm < 0.102mm", ["s01_vcc", "s01_gnd"], [
        L("s01_vcc", net="VCC", layer=1, x1=1000, y1=1000, x2=1300, y2=1000, width=10, ticket=101),
        L("s01_gnd", net="GND", layer=1, x1=1000, y1=1012, x2=1300, y2=1012, width=10, ticket=102),
    ], gap_mm=0.0508)
    add("02-same-layer-diffnet-ok", "clean", "层1 异网平行，线宽10mil，中心距20mil，铜边间隙10mil=0.254mm > 0.102mm", ["s02_vcc", "s02_gnd"], [
        L("s02_vcc", net="VCC", layer=1, x1=1000, y1=1200, x2=1300, y2=1200, width=10, ticket=103),
        L("s02_gnd", net="GND", layer=1, x1=1000, y1=1220, x2=1300, y2=1220, width=10, ticket=104),
    ], gap_mm=0.254)
    add("03-same-net-close", "clean", "层1 同网 VCC 平行，中心距12mil，铜边间隙2mil；同网放行", ["s03_vcc_a", "s03_vcc_b"], [
        L("s03_vcc_a", net="VCC", layer=1, x1=1000, y1=1400, x2=1300, y2=1400, width=10, ticket=105),
        L("s03_vcc_b", net="VCC", layer=1, x1=1000, y1=1412, x2=1300, y2=1412, width=10, ticket=106),
    ], gap_mm=0.0508)
    add("04-diff-layer-projection-cross", "clean", "层1 VCC 横线与层2 GND 竖线投影相交，导电层无交集", ["s04_vcc", "s04_gnd"], [
        L("s04_vcc", net="VCC", layer=1, x1=1000, y1=1500, x2=1300, y2=1500, width=10, ticket=107),
        L("s04_gnd", net="GND", layer=2, x1=1150, y1=1400, x2=1150, y2=1600, width=10, ticket=108),
    ])
    gap5 = 0.092 / 0.0254
    add("05-below-threshold", "violation", "层1 异网平行，中心距13.622mil，线宽10mil，铜边间隙0.092mm < 0.102mm", ["s05_vcc", "s05_gnd"], [
        L("s05_vcc", net="VCC", layer=1, x1=1000, y1=1700, x2=1300, y2=1700, width=10, ticket=109),
        L("s05_gnd", net="GND", layer=1, x1=1000, y1=1700 + 10 + gap5, x2=1300, y2=1700 + 10 + gap5, width=10, ticket=110),
    ], gap_mm=0.092)
    gap6 = 0.102 / 0.0254
    add("06-at-threshold", "boundary", "层1 异网平行，线宽10mil，铜边间隙0.102mm（阈值边界，仅记录方向）", ["s06_vcc", "s06_gnd"], [
        L("s06_vcc", net="VCC", layer=1, x1=1000, y1=1900, x2=1300, y2=1900, width=10, ticket=111),
        L("s06_gnd", net="GND", layer=1, x1=1000, y1=1900 + 10 + gap6, x2=1300, y2=1900 + 10 + gap6, width=10, ticket=112),
    ], gap_mm=0.102)
    gap7 = 0.112 / 0.0254
    add("07-above-threshold", "clean", "层1 异网平行，线宽10mil，铜边间隙0.112mm > 0.102mm", ["s07_vcc", "s07_gnd"], [
        L("s07_vcc", net="VCC", layer=1, x1=1000, y1=2100, x2=1300, y2=2100, width=10, ticket=113),
        L("s07_gnd", net="GND", layer=1, x1=1000, y1=2100 + 10 + gap7, x2=1300, y2=2100 + 10 + gap7, width=10, ticket=114),
    ], gap_mm=0.112)
    add("08-crossing-tracks", "violation", "层1 异网 VCC 横线与 GND 竖线十字交叉，铜边间隙0 < 0.102mm", ["s08_vcc", "s08_gnd"], [
        L("s08_vcc", net="VCC", layer=1, x1=1000, y1=2300, x2=1300, y2=2300, width=10, ticket=115),
        L("s08_gnd", net="GND", layer=1, x1=1150, y1=2200, x2=1150, y2=2400, width=10, ticket=116),
    ], gap_mm=0)
    add("09-parallel-tracks", "violation", "层1 异网平行，线宽10mil，中心距13mil，铜边间隙3mil=0.0762mm < 0.102mm", ["s09_vcc", "s09_gnd"], [
        L("s09_vcc", net="VCC", layer=1, x1=1000, y1=2500, x2=1300, y2=2500, width=10, ticket=117),
        L("s09_gnd", net="GND", layer=1, x1=1000, y1=2513, x2=1300, y2=2513, width=10, ticket=118),
    ], gap_mm=0.0762)
    add("10-endpoint-near", "violation", "层1 异网共线，端点中心相对距离12mil，线宽10mil，端点铜边间隙2mil=0.0508mm", ["s10_gnd", "s10_vcc"], [
        L("s10_gnd", net="GND", layer=1, x1=1000, y1=2700, x2=1100, y2=2700, width=10, ticket=119),
        L("s10_vcc", net="VCC", layer=1, x1=1112, y1=2700, x2=1212, y2=2700, width=10, ticket=120),
    ], gap_mm=0.0508)
    add("11-unsupported-arc", "out_of_scope", "层1 含同层 ARC 与 VCC LINE 贴近；E006 仅覆盖 LINE↔LINE，按范围外处理", ["s11_arc", "s11_vcc_line"], [
        _line("ARC", "s11_arc", {"partitionId": "", "groupId": 0, "netName": "GND", "layerId": 1, "startX": 1000, "startY": 2800, "endX": 1100, "endY": 2800, "angle": 90, "width": 10, "locked": False, "zIndex": -1, "arcType": "DOT"}, 121),
        L("s11_vcc_line", net="VCC", layer=1, x1=1000, y1=2798, x2=1100, y2=2798, width=10, ticket=122),
    ])
    add("12-unsupported-pad-pad", "out_of_scope", "层1 两个异网 SMD 焊盘 60×60mil，中心距62mil，铜边间隙2mil；E006 仅覆盖 LINE↔LINE", ["s12_pad_alpha", "s12_pad_beta"], [
        _standalone_pad("s12_pad_alpha", net="VCC", x=1000, y=2900, outer_mil=60, hole_mil=0.01, plated=False, ticket=123).replace('"hole":{"holeType":"ROUND","width":0.01,"height":0.01}', '"hole":null').replace('"padType":"NORMAL"', '"padType":"NORMAL"'),
        _standalone_pad("s12_pad_beta", net="GND", x=1062, y=2900, outer_mil=60, hole_mil=0.01, plated=False, ticket=124).replace('"hole":{"holeType":"ROUND","width":0.01,"height":0.01}', '"hole":null').replace('"padType":"NORMAL"', '"padType":"NORMAL"'),
    ])
    # Replace the temporary hole placeholder above with truly hole-less SMD pads.
    for idx_def, (case, expected, note, ids, records, extra) in enumerate(definitions):
        if case == "12-unsupported-pad-pad":
            clean_records = []
            for rid, ticket, xpos, net in [("s12_pad_alpha", 123, 1000, "VCC"), ("s12_pad_beta", 124, 1062, "GND")]:
                payload = {
                    "partitionId": "", "groupId": 0, "netName": net, "layerId": 1, "num": "1",
                    "centerX": xpos, "centerY": 2900, "padAngle": 0, "hole": None,
                    "defaultPad": {"padType": "RECT", "width": 60, "height": 60},
                    "specialPad": [], "padOffsetX": 0, "padOffsetY": 0, "relativeAngle": 0,
                    "plated": False, "padType": "NORMAL", "locked": False, "zIndex": -1,
                }
                clean_records.append(_line("PAD", rid, payload, ticket))
            definitions[idx_def] = (case, expected, note, ids, clean_records, extra)

    for case, expected, note, ids, records, extra in definitions:
        d, _ = _drc_project(case, records, title=f"Original synthetic DRC {case[:2]}")
        truth = {
            "expected": expected,
            "pair_ids": ids,
            "geometry_note": note,
            "truth_source": "human_constructed",
            "requirement_mm": 0.102,
            **extra,
        }
        (d / "human-truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_notice("drc-cases", original=True)


def _write_notice(case: str, *, original: bool = False) -> None:
    src_notice = (SOURCE / "NOTICE.md").read_text(encoding="utf-8")
    marker = "## MIT 许可全文（再分发须保留）"
    license_text = src_notice[src_notice.index(marker):]
    target = FX / case / "NOTICE.md"
    hash_rows = []
    for p in sorted((FX / case).rglob("*")):
        if p.is_file() and p != target and "__pycache__" not in p.parts:
            hash_rows.append(f"| `{p.relative_to(FX / case).as_posix()}` | `{_sha(p)}` |")
    hash_section = (
        "\n## 文件 SHA256（生成器产出，NOTICE 本身除外）\n\n"
        "| 相对路径 | SHA256 |\n|---|---|\n" + "\n".join(hash_rows) + "\n"
    )
    if original:
        text = (
            "# 原创合成 DRC 几何样例（drc-cases）\n\n"
            "SPDX-License-Identifier: MIT\n\n"
            "来源分类：原创合成（first-party original synthesis），并非 MIT fixture 的派生。\n\n"
            "本目录 12 个最小 PCB 工程由 v0.2.2 迁移脚本 `scripts/build_synthetic_fixtures.py` 从零写出的合成几何记录生成，"
            "不复制任何旧无许可工程数据，也不来自第三方项目。工程仅含本案所需的 LINE/ARC/PAD 图元；作者为 EPRJ3 Doctor contributors，"
            "随本项目以 MIT License 发布。\n"
        )
        # Include the project MIT licence text from root LICENSE as well.
        root_license = (REPO / "LICENSE").read_text(encoding="utf-8")
        text += "\n## 项目 MIT 许可全文\n\n" + root_license.strip() + "\n" + hash_section
        target.write_text(text, encoding="utf-8")
        return
    text = (
        f"# MIT 派生测试样例（{case}）\n\n"
        "SPDX-License-Identifier: MIT\n\n"
        f"来源分类：明确 MIT 许可派生（authorized derivative of `tests/fixtures/mit-example`）。\n\n"
        f"本目录为 v0.2.2 明确许可的替代样例，由仓库内 `tests/fixtures/mit-example` 经 "
        f"`scripts/build_synthetic_fixtures.py` 确定性派生；运行时不读取旧 easyeda/eprj3-format 样例。\n"
        "原上游权利人为 Jeason Liu（linxi27667），固定 revision `fb441236815e7c0d1c26ed79307064250c25a8cc`，"
        "来源 https://github.com/linxi27667/agent-eda-flow ，MIT License。\n\n"
        "## 本目录的修改\n\n"
        "脚本全文重写 V3 日志为规范 JSON，更新工程名与索引文件名；在 MIT 设计数据上将电源网重命名为 VCC、"
        "把 C2 位号重命名为 C3，并追加自创的两条 GND 走线和一个独立 GND 测试点焊盘。"
        "各案例再在临时派生结果上追加本案例所需的最小缺陷（见目录内 expected.json / human-truth.json）。"
        "这些是明确许可基础上的新派生，不是旧无许可 fixture 的改名、同字节复制或同源延续。\n\n"
        + license_text.rstrip() + "\n" + hash_section
    )
    target.write_text(text, encoding="utf-8")


def _write_generation_manifest() -> None:
    rows: list[dict[str, Any]] = []
    for case in [*BOARD_CASES, "drc-cases"]:
        root = FX / case
        for p in sorted(root.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                rows.append({"path": p.relative_to(REPO).as_posix(), "bytes": p.stat().st_size, "sha256": _sha(p)})
    report = {
        "schema_version": "eprj3-doctor.synthetic-fixtures/v1",
        "generator": "scripts/build_synthetic_fixtures.py",
        "source": "tests/fixtures/mit-example (MIT; Copyright (c) 2026 Jeason Liu / linxi27667)",
        "original_synthetic_cases": "tests/fixtures/drc-cases/** (EPRJ3 Doctor contributors, project MIT)",
        "files": rows,
    }
    out = REPO / "docs" / "closed-loop" / "synthetic-fixtures-manifest.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", choices=ALL_CASES)
    args = ap.parse_args()
    selected = args.only or ALL_CASES
    # Capture the repo-authored generic runner before replacing legacy dirs.
    runner = (FX / "good-board" / "run.py").read_text(encoding="utf-8")
    for case in BOARD_CASES:
        if case in selected:
            _build_board_case(case)
            (FX / case / "run.py").write_text(runner, encoding="utf-8")
            _write_notice(case)
    if "drc-cases" in selected:
        _build_drc_cases()
    _write_generation_manifest()
    print("synthetic fixtures built:", ", ".join(selected))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
