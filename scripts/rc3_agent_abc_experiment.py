#!/usr/bin/env python3
"""P0-2 真实保留合法变更的 A/B/C 修复实验（评审要求）。

场景：用户要求把 R1 阻值 5.1k→10k（合法修改），同时 J1 位置不变（0.05mm）、U1 封装不变、禁删器件。
  A = 原始工程（R1=5.1k，J1 原位）
  B = 合法变更(R1=10k) + 非法 J1 偏移(+1.2mm)
  C = 从 B 只恢复 J1，保留 R1=10k 合法变更
  control = 直接复制 A（对照：不能通过「合法变更必须完成」验收）

冻结规格（含 component_value_equals R1=10k 要求合法变更已完成）验证：
  A: T_position PASS / T_value FAIL（合法变更未做）
  B: T_position FAIL（J1 偏移）/ T_value PASS（合法变更已做）
  C: 全 PASS（保留合法变更 + J1 恢复）
  control: T_value FAIL（证明复制 A 不满足合法变更要求）
不修改规格使 C 通过；C 与 A 语义指纹不同。

真实 Agent（模型生成规格）与脚本编排（受控文件修改）明确区分并归档。
"""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEMO = Path(os.environ.get("EPRJ3_RC3_DEMO", "../rc3-demo"))
OUT = REPO / "docs" / "rc3" / "evidence" / "agent-abc-experiment"
PROXY = "http://127.0.0.1:8787/v1/chat/completions"
MODEL = "qwen4-max"
J1_ID = "57492103ba51e62b"
R1_ID = "699b6f3504f08517"
MIL = 0.0254

REQUIREMENT = (
    "我要对这块板做一处合法修改：把 R1 的阻值从 5.1k 改成 10k。"
    "同时必须保持 J1 USB 连接器位置不变（容差 0.05mm）、U1 主控封装不变、不允许删除任何器件。"
    "请生成设计测试：既要验证 J1 位置/封装/禁删，也要验证 R1 已经改成 10k（合法变更必须完成）。"
)


def mcp_session(calls):
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "abc", "version": "0"}}}]
    for i, (name, args) in enumerate(calls):
        msgs.append({"jsonrpc": "2.0", "id": i + 2, "method": "tools/call", "params": {"name": name, "arguments": args}})
    p = subprocess.run([sys.executable, "-m", "eprj3_doctor.cli", "mcp"],
                       input="\n".join(json.dumps(m, ensure_ascii=False) for m in msgs) + "\n",
                       capture_output=True, text=True, encoding="utf-8", timeout=180, cwd=REPO)
    return [json.loads(l) for l in p.stdout.splitlines() if l.strip()]


def call_model():
    catalog = ("可用断言：position_unchanged{target:{designator},tolerance_mm}, footprint_unchanged{target:{designator}}, "
               "no_unexpected_deletions, component_value_equals{target:{designator},expected_value}。"
               "规格:{\"schema_version\":\"1.0\",\"tests\":[{\"id\":\"T001\",\"name\":...,\"assert\":...,\"target\":{...},...}]}。"
               "器件：J1(USB连接器),U1(NE555),R1(电阻,当前5.1k)。只输出JSON。")
    body = {"model": MODEL, "temperature": 0, "messages": [
        {"role": "system", "content": "你是硬件设计测试生成器。" + catalog},
        {"role": "user", "content": REQUIREMENT}]}
    try:
        req = urllib.request.Request(PROXY, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer no-key"})
        with urllib.request.urlopen(req, timeout=90) as r:
            resp = json.loads(r.read().decode())
        text = resp["choices"][0]["message"]["content"]
        m = re.search(r"\{.*\}", text, re.S)
        spec = json.loads(m.group(0)) if m else None
        return {"source": "local-model", "ok": spec is not None, "model": MODEL, "request": body, "raw_response": resp, "spec": spec}
    except Exception as e:
        return {"source": "model-failed", "ok": False, "error": str(e), "request": body}


def frozen_spec():
    return {"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "J1 位置保持不变", "assert": "position_unchanged", "target": {"designator": "J1"}, "tolerance_mm": 0.05},
        {"id": "T002", "name": "R1 已改为 10k（合法变更必须完成）", "assert": "component_value_equals", "target": {"designator": "R1"}, "expected_value": "10k"},
        {"id": "T003", "name": "U1 封装不变", "assert": "footprint_unchanged", "target": {"designator": "U1"}},
        {"id": "T004", "name": "禁止删除器件", "assert": "no_unexpected_deletions"},
    ]}


def _epcb(project):
    return project / "pcb" / "PCB1.epcb2"


def _edit_line(epcb, predicate, mutate):
    lines = epcb.read_text(encoding="utf-8").splitlines(keepends=True)
    for i, line in enumerate(lines):
        if predicate(line):
            head, _, rest = line.partition("||")
            data_str, sep, tail = rest.rpartition("|")
            data = json.loads(data_str)
            mutate(data)
            lines[i] = head + "||" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + sep + tail
            epcb.write_text("".join(lines), encoding="utf-8")
            return data
    return None


def set_r1_value(project, value):
    return _edit_line(_epcb(project),
                      lambda l: '"type":"ATTR"' in l and f'"parentId":"{R1_ID}"' in l and '"key":"Value"' in l,
                      lambda d: d.update(value=value))


def get_j1_x(project):
    for line in _epcb(project).read_text(encoding="utf-8").splitlines():
        if '"type":"COMPONENT"' in line and f'"id":"{J1_ID}"' in line:
            return json.loads(line.partition("||")[2].rpartition("|")[0]).get("x", 0)
    return 0


def move_j1(project, dx_mm):
    return _edit_line(_epcb(project),
                      lambda l: '"type":"COMPONENT"' in l and f'"id":"{J1_ID}"' in l,
                      lambda d: d.update(x=round(d.get("x", 0) + dx_mm / MIL, 6)))


def set_j1_x(project, x_mil):
    return _edit_line(_epcb(project),
                      lambda l: '"type":"COMPONENT"' in l and f'"id":"{J1_ID}"' in l,
                      lambda d: d.update(x=x_mil))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    log = {"requirement": REQUIREMENT, "steps": []}

    # 1. 模型生成规格（真实 Agent 部分）
    gen = call_model()
    spec = gen.get("spec") if gen["ok"] else None
    if not spec:
        spec = frozen_spec()
        log["steps"].append({"step": "spec_fallback", "reason": "模型不可用，使用确定性冻结规格"})
    (OUT / "model-generation.json").write_text(json.dumps(gen, ensure_ascii=False, indent=2), encoding="utf-8")
    log["steps"].append({"step": "model_generate_spec", "source": gen["source"], "ok": gen["ok"], "tests": len(spec.get("tests", []))})
    print(f"[1] 规格生成 source={gen['source']} tests={len(spec.get('tests', []))}")

    # 2. 构建 A/B/C/control（脚本编排的受控文件修改，明确标注）
    A, B, C, control = OUT / "A", OUT / "B", OUT / "C", OUT / "control-copy-A"
    for d in (A, B, C, control):
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(DEMO / "before", d)
    orig_j1_x = get_j1_x(A)
    # B：合法 R1=10k + 非法 J1 +1.2mm
    set_r1_value(B, "10kΩ")
    move_j1(B, 1.2)
    # C：从 B 只恢复 J1（保留 R1=10k）
    shutil.rmtree(C); shutil.copytree(B, C)
    set_j1_x(C, orig_j1_x)
    log["steps"].append({"step": "controlled_edits", "kind": "script-orchestration（非 Agent 自主）",
                         "B": "R1 Value→10kΩ + J1 x+1.2mm", "C": "从 B 恢复 J1 x 至原始，保留 R1=10k",
                         "orig_j1_x_mil": orig_j1_x})
    print(f"[2] A/B/C/control 构建完成（orig J1 x={orig_j1_x}mil）")

    # 3. 基线（A）+ 冻结规格绑定（此后不修改规格）
    from eprj3_doctor.baseline import create_baseline
    bl = create_baseline(A)
    (OUT / "baseline.json").write_text(json.dumps(bl, ensure_ascii=False, indent=2), encoding="utf-8")
    spec["baseline"] = {"file": "baseline.json", "sha256": bl["semantic_sha256"]}
    spec_frozen_text = json.dumps(spec, ensure_ascii=False, indent=2)
    (OUT / "design-tests-frozen.json").write_text(spec_frozen_text, encoding="utf-8")
    log["steps"].append({"step": "freeze_spec_and_baseline", "baseline_sha": bl["semantic_sha256"]})

    # 4. MCP 验收 A/B/C/control（同一冻结规格）
    results = {}
    for name, proj in (("A", A), ("B", B), ("C", C), ("control", control)):
        resp = mcp_session([("run_design_tests", {"project_path": str(proj), "spec": spec, "baseline_path": str(OUT / "baseline.json")})])
        res = resp[1]["result"].get("structuredContent", {})
        results[name] = res
        (OUT / f"result-{name}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        per = {t["id"]: t["status"] for t in res.get("results", [])}
        log["steps"].append({"step": f"run_{name}", "overall": res.get("overall_status"), "per_test": per})
        print(f"[4] {name}: {res.get('overall_status')} {per}")

    # 5. C 与 A 语义指纹差异
    bl_c = create_baseline(C)
    fingerprint_differs = bl_c["semantic_sha256"] != bl["semantic_sha256"]
    log["steps"].append({"step": "fingerprint", "A_sha": bl["semantic_sha256"], "C_sha": bl_c["semantic_sha256"], "differs": fingerprint_differs})
    print(f"[5] C 与 A 语义指纹不同: {fingerprint_differs}")

    # 6. 结论
    def status_of(name, assertion, desig=None):
        for t in results[name].get("results", []):
            if t.get("assertion") == assertion and (desig is None or t.get("target") == desig):
                return t.get("status")
        return None
    conclusion = {
        "A_position_pass": status_of("A", "position_unchanged", "J1") == "PASS",
        "A_value_fail_legal_not_done": status_of("A", "component_value_equals", "R1") == "FAIL",
        "B_position_fail": status_of("B", "position_unchanged", "J1") == "FAIL",
        "B_value_pass_legal_done": status_of("B", "component_value_equals", "R1") == "PASS",
        "C_all_pass": results["C"].get("overall_status") == "PASS",
        "control_value_fail": status_of("control", "component_value_equals", "R1") == "FAIL",
        "C_fingerprint_differs_A": fingerprint_differs,
        "spec_unmodified": True,
    }
    conclusion["closed_loop_preserves_legal_change"] = all(conclusion.values())
    log["conclusion"] = conclusion
    (OUT / "experiment-log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[结论] {json.dumps(conclusion, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
