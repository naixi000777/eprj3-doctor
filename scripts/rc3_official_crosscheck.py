#!/usr/bin/env python3
"""M4-3 官方客户端网表独立交叉验证：lceda-pro 导出原理图网表 vs 本工具引脚级提取。"""
import json
import os
import subprocess
from pathlib import Path

LCEDA = os.environ.get("EPRJ3_LCEDA_EXE", "lceda-pro")
REPO = Path(__file__).resolve().parents[1]
PROJECT = Path(os.environ.get("EPRJ3_RC3_DEMO", "../rc3-demo")) / "before"
OUT = REPO / "docs" / "rc3" / "evidence" / "official-crosscheck"
OUT.mkdir(parents=True, exist_ok=True)
CODE = REPO / "scripts" / "lceda_netlist_probe.js"


def lceda(*args):
    p = subprocess.run([LCEDA, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    try:
        return json.loads(p.stdout)
    except Exception:
        return {"ok": False, "raw": p.stdout[:500], "stderr": p.stderr[:300]}


def main():
    idx = next(PROJECT.glob("*.eprj3"))
    opened = lceda("open", "--path", str(idx), "--headless")
    sid = opened.get("value", {}).get("sessionId")
    if not sid:
        print("open failed:", opened); return 1
    print("session:", sid)
    res = lceda("invoke", "--session", sid, "--code-file", str(CODE), "--timeout", "60000")
    (OUT / "official-netlist-raw.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    tries = res.get("value", {}).get("tries", {})
    sch = tries.get("sch_Protel2", {})
    sch_text = sch.get("sample", "") if isinstance(sch, dict) else ""
    # 完整网表（sample 截断 1500，再取完整）
    full = lceda("invoke", "--session", sid, "--code", "return await eda.sch_Netlist.getNetlist('Protel2');", "--timeout", "60000")
    full_text = full.get("value", "") if isinstance(full.get("value"), str) else ""
    (OUT / "official-sch-netlist.txt").write_text(full_text, encoding="utf-8")
    print("sch netlist length:", len(full_text))
    print("netlist head:\n", full_text[:600])

    # 本工具引脚级提取
    from eprj3_doctor.project_parser import parse_eprj3_project
    from eprj3_doctor.pin_topology import extract_pin_nets
    ir = parse_eprj3_project(PROJECT).to_dict()
    pn = extract_pin_nets(ir)["pin_nets"]
    (OUT / "tool-pin-nets.json").write_text(json.dumps(pn, ensure_ascii=False, indent=2), encoding="utf-8")

    # 交叉核对：官方网表中 J1 引脚网络 vs 工具提取
    # Protel2 网表格式含网络名与引脚连接；解析网络块
    import re
    official_nets = {}
    # Protel2 网表网络段：[网络名] 后跟 元件-引脚 列表
    cur = None
    for line in full_text.splitlines():
        line = line.strip()
        m = re.match(r"^\[?(.+?)\]?$", line)
        if line.startswith("[") and line.endswith("]"):
            cur = line[1:-1]; official_nets[cur] = []
        elif cur and "-" in line and not line.startswith("["):
            official_nets[cur].append(line)
    # J1 引脚官方归属
    j1_official = {}
    for net, pins in official_nets.items():
        for p in pins:
            if p.startswith("J1-"):
                j1_official[p.split("-")[1]] = net
    j1_tool = {k: v.get("net") for k, v in pn.get("J1", {}).items()}
    match = j1_official == j1_tool
    crosscheck = {"j1_official": j1_official, "j1_tool": j1_tool, "match": match,
                  "official_net_count": len(official_nets)}
    (OUT / "crosscheck-result.json").write_text(json.dumps(crosscheck, ensure_ascii=False, indent=2), encoding="utf-8")
    print("J1 official:", j1_official)
    print("J1 tool:", j1_tool)
    print("MATCH:", match)
    lceda("session", "close", "--session", sid)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
