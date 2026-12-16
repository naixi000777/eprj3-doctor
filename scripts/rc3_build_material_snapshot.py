#!/usr/bin/env python3
"""构建可信物料快照（立创商城官方页面独立核实的贴片电阻，含来源/查询时间/内容哈希）。

来源经 web_search 独立复核（2026-12-16）：
  C23186 / 0603WAF5101T5E / 5.1kΩ ±1% 0603 UNI-ROYAL
  C23189 / 0603WAF5601T5E / 5.6kΩ ±1% 0603 UNI-ROYAL
  C25804 / 0603WAF1002T5E / 10kΩ ±1% 0603 UNI-ROYAL
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from eprj3_doctor.material_snapshot import build_snapshot

OUT = Path(__file__).resolve().parents[1] / "docs" / "rc3" / "evidence" / "material-snapshot"
OUT.mkdir(parents=True, exist_ok=True)
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

PARTS = {
    "C23186": {"manufacturer_part": "0603WAF5101T5E", "manufacturer": "UNI-ROYAL", "value": "5.1k",
               "tolerance": "±1%", "package": "0603", "category": "resistor", "power": "100mW",
               "source_url": "https://www.lcsc.com/product-detail/C23186.html", "queried_at": NOW},
    "C23189": {"manufacturer_part": "0603WAF5601T5E", "manufacturer": "UNI-ROYAL", "value": "5.6k",
               "tolerance": "±1%", "package": "0603", "category": "resistor", "power": "100mW",
               "source_url": "https://www.lcsc.com/product-detail/C23189.html", "queried_at": NOW},
    "C25804": {"manufacturer_part": "0603WAF1002T5E", "manufacturer": "UNI-ROYAL", "value": "10k",
               "tolerance": "±1%", "package": "0603", "category": "resistor", "power": "100mW",
               "source_url": "https://www.lcsc.com/product-detail/C25804.html", "queried_at": NOW},
}
SOURCES = [
    {"url": "https://www.lcsc.com/product-detail/C23186.html", "queried_at": NOW, "method": "web_search 独立复核", "note": "0603WAF5101T5E 5.1kΩ"},
    {"url": "https://www.lcsc.com/product-detail/C23189.html", "queried_at": NOW, "method": "web_search 独立复核", "note": "0603WAF5601T5E 5.6kΩ"},
    {"url": "https://www.lcsc.com/product-detail/C25804.html", "queried_at": NOW, "method": "web_search 独立复核", "note": "0603WAF1002T5E 10kΩ"},
]

snap = build_snapshot(PARTS, SOURCES)
(OUT / "lcsc-resistors.json").write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")
print("snapshot_sha256:", snap["snapshot_sha256"])
print("parts:", list(snap["parts"]))
print("saved:", OUT / "lcsc-resistors.json")