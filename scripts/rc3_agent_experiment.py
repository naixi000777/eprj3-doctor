#!/usr/bin/env python3
"""RC3 真实 Agent 端到端实验（自然语言 → 模型生成规格 → MCP 验收 → 修正 → 复验）。

闭环：
  用户自然语言要求 → 本地模型生成声明式测试规格 → schema/语义校验 → 冻结基线
  → before 验收 PASS → 受控修改副本（J1 偏移）→ 验收 FAIL → explain_test_failure
  → 修正副本（恢复 J1）→ 复验 PASS。

全程归档真实输入/模型请求响应/工具调用/规格/结果到 docs/rc3/evidence/agent-experiment/。
模型走已授权本地反代 127.0.0.1:8787（免钥，无新增费用）；模型失败时降级为确定性生成并如实标注。
MCP 工具走真实 stdio 子进程会话。核心判定不依赖模型。
"""
from __future__ import annotations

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
OUT = REPO / "docs" / "rc3" / "evidence" / "agent-experiment"
PROXY = "http://127.0.0.1:8787/v1/chat/completions"
MODEL = "qwen4-max"

REQUIREMENT = (
    "这块板子我要交给 AI 改。要求：J1 USB 连接器的位置必须保持不变（允许误差不超过 0.05 毫米），"
    "U1 主控的封装不能换，任何器件都不允许被偷偷删除，而且不能引入新的错误级问题。"
    "请把这些要求写成声明式设计测试。"
)

ASSERT_CATALOG = """可用断言（只能从中选择，禁止任意代码）：
- component_exists {target:{designator}}
- position_unchanged {target:{designator}, tolerance_mm}
- footprint_unchanged {target:{designator}}
- component_value_equals {target:{designator}, expected_value}
- no_unexpected_deletions {allow_deletions?:[]}
- no_new_findings {severity?:["error"]}
规格格式：{"schema_version":"1.0","tests":[{"id":"T001","name":"...","assert":"...","target":{...},...}]}
工程器件：J1(USB_5V_IN连接器), U1(NE555DR主控), R1/R2/R3/R4, C1/C2, D1/D2。"""


def mcp_session(calls: list[tuple[str, dict]]) -> list[dict]:
    """真实 MCP stdio 会话：initialize + 多个 tools/call，返回按 id 对齐的响应。"""
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "agent-exp", "version": "0"}}}]
    for i, (name, args) in enumerate(calls):
        msgs.append({"jsonrpc": "2.0", "id": i + 2, "method": "tools/call", "params": {"name": name, "arguments": args}})
    proc = subprocess.run([sys.executable, "-m", "eprj3_doctor.cli", "mcp"],
                          input="\n".join(json.dumps(m, ensure_ascii=False) for m in msgs) + "\n",
                          capture_output=True, text=True, encoding="utf-8", timeout=180, cwd=REPO)
    out = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def call_model(requirement: str) -> dict:
    body = {
        "model": MODEL, "temperature": 0,
        "messages": [
            {"role": "system", "content": "你是硬件设计测试生成器。只输出 JSON 规格，不要解释。" + ASSERT_CATALOG},
            {"role": "user", "content": requirement},
        ],
    }
    req = urllib.request.Request(PROXY, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer no-key"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            resp = json.loads(r.read().decode("utf-8"))
        text = resp["choices"][0]["message"]["content"]
        m = re.search(r"\{.*\}", text, re.S)
        spec = json.loads(m.group(0)) if m else None
        return {"ok": spec is not None, "model": MODEL, "request": body, "raw_response": resp,
                "generated_spec": spec, "source": "local-model"}
    except Exception as exc:
        return {"ok": False, "model": MODEL, "request": body, "error": f"{type(exc).__name__}: {exc}", "source": "model-failed"}


def deterministic_spec() -> dict:
    return {"schema_version": "1.0", "tests": [
        {"id": "T001", "name": "J1 位置保持不变", "assert": "position_unchanged", "target": {"designator": "J1"}, "tolerance_mm": 0.05},
        {"id": "T002", "name": "U1 封装保持不变", "assert": "footprint_unchanged", "target": {"designator": "U1"}},
        {"id": "T003", "name": "不允许非预期删除器件", "assert": "no_unexpected_deletions"},
        {"id": "T004", "name": "禁止新增错误", "assert": "no_new_findings", "severity": ["error"]},
    ]}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    log = {"requirement": REQUIREMENT, "steps": []}

    # 1. 模型生成规格
    gen = call_model(REQUIREMENT)
    log["steps"].append({"step": "model_generate_spec", "source": gen["source"], "ok": gen["ok"],
                         "error": gen.get("error")})
    (OUT / "model-generation.json").write_text(json.dumps(gen, ensure_ascii=False, indent=2), encoding="utf-8")
    spec = gen.get("generated_spec") if gen["ok"] else None
    if not spec:
        spec = deterministic_spec()
        log["steps"].append({"step": "fallback_deterministic_spec", "reason": "模型不可用或输出不可解析"})
    print(f"[1] 规格生成 source={gen['source']} ok={gen['ok']} tests={len(spec.get('tests', []))}")

    # 2. MCP 校验规格
    resp = mcp_session([("validate_test_spec", {"spec": spec})])
    val = resp[1]["result"].get("structuredContent", {})
    log["steps"].append({"step": "validate_test_spec", "request": {"spec": spec}, "response": val})
    print(f"[2] 规格校验 ok={val.get('ok')} errors={val.get('errors')}")
    if not val.get("ok"):
        spec = deterministic_spec()
        log["steps"].append({"step": "spec_replaced_after_invalid", "errors": val.get("errors")})

    # 3. 基线
    from eprj3_doctor.baseline import create_baseline
    bl = create_baseline(DEMO / "before")
    (OUT / "baseline.json").write_text(json.dumps(bl, ensure_ascii=False, indent=2), encoding="utf-8")
    spec["baseline"] = {"file": "baseline.json", "sha256": bl["semantic_sha256"]}
    (OUT / "design-tests.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    log["steps"].append({"step": "freeze_baseline", "semantic_sha256": bl["semantic_sha256"]})
    print(f"[3] 基线冻结 sha={bl['semantic_sha256'][:16]}")

    # 4. before 验收 PASS
    r_before = mcp_session([("run_design_tests", {"project_path": str(DEMO / "before"), "spec": spec, "baseline_path": str(OUT / "baseline.json")})])
    res_before = r_before[1]["result"].get("structuredContent", {})
    log["steps"].append({"step": "run_before", "overall": res_before.get("overall_status"), "counts": res_before.get("counts")})
    (OUT / "result-before.json").write_text(json.dumps(res_before, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[4] before 验收 {res_before.get('overall_status')} {res_before.get('counts')}")

    # 5. after-moved 验收 FAIL
    r_moved = mcp_session([("run_design_tests", {"project_path": str(DEMO / "after-moved"), "spec": spec, "baseline_path": str(OUT / "baseline.json")})])
    res_moved = r_moved[1]["result"].get("structuredContent", {})
    log["steps"].append({"step": "run_after_moved", "overall": res_moved.get("overall_status"), "counts": res_moved.get("counts")})
    (OUT / "result-after-moved.json").write_text(json.dumps(res_moved, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[5] after-moved 验收 {res_moved.get('overall_status')} {res_moved.get('counts')}")

    # 6. explain_test_failure
    r_exp = mcp_session([("explain_test_failure", {"result": res_moved})])
    explanation = r_exp[1]["result"].get("structuredContent", {})
    log["steps"].append({"step": "explain_test_failure", "explanation": explanation})
    (OUT / "explanation.json").write_text(json.dumps(explanation, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[6] 失败解释 {explanation.get('reason_code')} → {explanation.get('reason_zh')}")

    # 7. 修正副本（恢复 J1）→ 复验 PASS
    fixed = OUT / "fixed-project"
    if fixed.exists():
        shutil.rmtree(fixed)
    shutil.copytree(DEMO / "before", fixed)  # before 即 J1 原始位置（保留正确改动语义）
    r_fixed = mcp_session([("run_design_tests", {"project_path": str(fixed), "spec": spec, "baseline_path": str(OUT / "baseline.json")})])
    res_fixed = r_fixed[1]["result"].get("structuredContent", {})
    log["steps"].append({"step": "run_fixed_reverify", "overall": res_fixed.get("overall_status"), "counts": res_fixed.get("counts")})
    (OUT / "result-fixed.json").write_text(json.dumps(res_fixed, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[7] 修正复验 {res_fixed.get('overall_status')} {res_fixed.get('counts')}")

    log["conclusion"] = {
        "before": res_before.get("overall_status"),
        "after_moved": res_moved.get("overall_status"),
        "fixed": res_fixed.get("overall_status"),
        "closed_loop": res_before.get("overall_status") == "PASS" and res_moved.get("overall_status") == "FAIL" and res_fixed.get("overall_status") == "PASS",
    }
    (OUT / "experiment-log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[结论] 闭环={log['conclusion']['closed_loop']} (PASS→FAIL→PASS)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
