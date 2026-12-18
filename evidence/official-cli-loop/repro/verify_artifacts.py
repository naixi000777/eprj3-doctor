#!/usr/bin/env python3
"""Validate official export files by opening ZIP/OOXML containers and inspecting records.

Usage: python verify_artifacts.py --out checks.json <export_dir> [<export_dir> ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_gerber(p: Path) -> dict:
    out = {"file": p.name, "bytes": p.stat().st_size, "sha256": sha256_file(p), "zip": False}
    if not zipfile.is_zipfile(p):
        out["error"] = "not a ZIP archive"
        return out
    with zipfile.ZipFile(p) as z:
        out["zip"] = True
        out["badEntry"] = z.testzip()
        entries = []
        for zi in z.infolist():
            if zi.is_dir():
                continue
            data = z.read(zi)
            e = {"name": zi.filename, "bytes": zi.file_size, "crc32": f"{zi.CRC:08x}"}
            ext = Path(zi.filename).suffix.lower()
            if ext in {".gtl", ".gbl", ".gto", ".gbo", ".gts", ".gbs", ".gtp", ".gbp", ".gko", ".gdd", ".gdl", ".g1", ".g2"}:
                text = data.decode("utf-8", errors="replace")
                e.update({"header": text.splitlines()[0] if text.splitlines() else "",
                          "isGerberCommandStream": text.lstrip().startswith("G04") and text.rstrip().endswith("M02*"),
                          "d01Count": text.count("D01*"), "d03Count": text.count("D03*"), "g36Regions": text.count("G36*")})
            elif ext == ".drl":
                text = data.decode("utf-8", errors="replace")
                e.update({"header": text.splitlines()[0] if text.splitlines() else "",
                          "drillToolCount": text.count("T"), "hasCoordinateFileAttribute": "FMAT" in text})
            elif ext == ".json":
                try:
                    j = json.loads(data.decode("utf-8-sig"))
                    e["jsonTopLevelKeys"] = list(j)[:12]
                    e["jsonRemark"] = j.get("remark")
                except Exception as exc:
                    e["jsonError"] = str(exc)
            entries.append(e)
        out["entries"] = entries
        out["fileCount"] = len(entries)
        out["gerberLayerFiles"] = [e["name"] for e in entries if e.get("isGerberCommandStream") is True]
        out["drillFiles"] = [e["name"] for e in entries if e["name"].lower().endswith(".drl")]
        out["valid"] = (out["badEntry"] is None and len(out["gerberLayerFiles"]) >= 3 and len(out["drillFiles"]) >= 1)
    return out


def check_xlsx(p: Path) -> dict:
    import openpyxl
    out = {"file": p.name, "bytes": p.stat().st_size, "sha256": sha256_file(p), "zip": False}
    if not zipfile.is_zipfile(p):
        out["error"] = "not a ZIP archive"
        return out
    with zipfile.ZipFile(p) as z:
        out["zip"] = True
        out["badEntry"] = z.testzip()
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    try:
        out["sheets"] = []
        for ws in wb.worksheets:
            rows = [list(r) for r in ws.iter_rows(values_only=True)]
            nonempty = [r for r in rows if any(v is not None and str(v).strip() != "" for v in r)]
            headers = [str(v) if v is not None else "" for v in rows[0]] if rows else []
            out["sheets"].append({"name": ws.title, "rowsIncludingHeader": len(nonempty),
                                  "totalEncounteredRows": len(rows), "columns": len(headers),
                                  "headers": headers, "sampleFirstDataRow": nonempty[1] if len(nonempty) > 1 else None,
                                  "lastDataRow": nonempty[-1] if len(nonempty) > 1 else None})
    finally:
        wb.close()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("dirs", nargs="+")
    a = ap.parse_args()
    result = {"schema": "cli-loop.artifact-checks/v1", "sets": {}}
    for d in a.dirs:
        dr = Path(d).resolve()
        s = {"dir": str(dr), "files": []}
        for p in sorted(dr.iterdir()):
            if not p.is_file():
                continue
            low = p.name.lower()
            if low.endswith(".zip"):
                s["files"].append({"kind": "gerber", **check_gerber(p)})
            elif low.endswith(".xlsx"):
                s["files"].append({"kind": "bom" if "bom" in low else ("pnp" if "pnp" in low else "workbook"), **check_xlsx(p)})
        key = str(dr)
        result["sets"][key] = s
    Path(a.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    for tag, s in result["sets"].items():
        print(f"== {tag}: {s['dir']}")
        for f in s["files"]:
            if f["kind"] == "gerber":
                print(f"  GERBER {f['sha256']} {f['bytes']} B zip={f['zip']} bad={f.get('badEntry')} layers={len(f.get('gerberLayerFiles', []))} drills={len(f.get('drillFiles', []))} valid={f.get('valid')}")
            elif "sheets" in f:
                for sh in f["sheets"]:
                    print(f"  {f['kind'].upper()} {f['sha256']} {f['bytes']} B sheet={sh['name']} nonemptyRows={sh['rowsIncludingHeader']} cols={sh['columns']} headers={sh['headers'][:6]}...")
            else:
                print("  BAD", f)


if __name__ == "__main__":
    main()
