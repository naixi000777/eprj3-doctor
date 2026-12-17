#!/usr/bin/env python3
"""在已渲染的可见 lceda-pro 会话导出官方网表并交叉验证引脚网络。"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

L = os.environ.get("EPRJ3_LCEDA_EXE", "lceda-pro")
DEMO = Path(os.environ.get("EPRJ3_RC3_DEMO", "../rc3-demo"))
REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "docs" / "rc3" / "evidence" / "official-crosscheck"
OUT.mkdir(parents=True, exist_ok=True)


def lc(*a, t=150):
    p = subprocess.run([L, *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=t)
    try:
        return json.loads(p.stdout)
    except Exception:
        return {"raw": p.stdout[:400], "err": p.stderr[:200]}


def main():
    sid = sys.argv[1] if len(sys.argv) > 1 else None
    if not sid:
        sessions = lc("session", "list").get("value", [])
        alive = [s for s in sessions if s.get("status") == "alive" and not s.get("headless")]
        if not alive:
            o = lc("open", "--path", str(DEMO / "before" / "typec_555_breath_led.eprj3"))
            sid = o.get("value", {}).get("sessionId")
        else:
            sid = alive[0]["sessionId"]
    print("session:", sid)
    code = "return await eda.sch_Netlist.getNetlist('Protel2');"
    r = lc("invoke", "--session", sid, "--code", code, "--timeout", "90000")
    v = r.get("value", "")
    print("ok:", r.get("ok"), "type:", type(v).__name__, "len:", len(v) if isinstance(v, str) else "n/a")
    if isinstance(v, str) and v:
        (OUT / "official-sch-netlist-visible.txt").write_text(v, encoding="utf-8")
        print("HEAD:\n", v[:600])
        # 解析 Protel2 网表网络块，交叉核对 J1
        official = {}
        cur = None
        for line in v.splitlines():
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                cur = line[1:-1]; official[cur] = []
            elif cur and re.match(r"^[A-Za-z]+\d*-\d+", line):
                official[cur].append(line)
        j1 = {}
        for net, pins in official.items():
            for p in pins:
                if p.startswith("J1-"):
                    j1[p.split("-")[1]] = net
        from eprj3_doctor.project_parser import parse_eprj3_project
        from eprj3_doctor.pin_topology import extract_pin_nets
        ir = parse_eprj3_project(DEMO / "before").to_dict()
        tool = {k: e.get("net") for k, e in extract_pin_nets(ir)["pin_nets"].get("J1", {}).items()}
        cross = {"j1_official": j1, "j1_tool": tool, "match": j1 == tool, "official_net_count": len(official)}
        (OUT / "crosscheck-visible.json").write_text(json.dumps(cross, ensure_ascii=False, indent=2), encoding="utf-8")
        print("J1 official:", j1, "tool:", tool, "MATCH:", j1 == tool)
    else:
        print("empty/error:", json.dumps(r, ensure_ascii=False)[:400])
        (OUT / "visible-attempt.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
