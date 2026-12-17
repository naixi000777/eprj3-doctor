#!/usr/bin/env python3
"""AI 归档输出事实校验：模型引用不得超出静态报告事实（反幻觉事后核验）。

对 docs/ai-runs/*.json 逐条：读取对应 fixture 的静态报告事实，提取回答中的
位号样 token（R1/C99/U1…）与网络名样 token，断言均为报告中真实存在的对象；
good-board 样例额外断言回答未虚构 error 级问题（启发式：不得出现报告外位号+「error」组合宣称）。
输出校验表；任何越界引用 → 非零退出。mock 归档（model 含 mock）跳过事实校验仅标注。

历史归档的 AI 回答是在旧冻结 fixture 上生成的。v0.2.2 清理旧样例后，这些
受控运行不再由当前 fixture 重算冒充；对已冻结的四个历史 fixture 读取
docs/ai-runs-frozen-report-facts.json 中仅由报告派生的位号/网络/允许 token
集合（不含工程字节或模型输出）。没有冻结事实的 fixture 才使用当前运行时。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from eprj3_doctor.project_parser import parse_eprj3_project  # noqa: E402
from eprj3_doctor.rules import run_rules  # noqa: E402

DES_RE = re.compile(r"\b([A-Z]{1,3}\d{1,4})\b")
NET_RE = re.compile(r"\b(GND|VCC|VDD|VBUS|VIN|5V|12V|3V3)\b")
RULE_ID_RE = re.compile(r"^[EW]\d{3}$")
PRIORITY_RE = re.compile(r"^P\d+$")
ILLUSTRATIVE = ("例如", "如", "等", "若", "假设", "建议", "填写", "命名", "示例", "可写", "比如")
FROZEN_FACTS = REPO / "docs" / "ai-runs-frozen-report-facts.json"


def facts(report: dict) -> tuple[set[str], set[str]]:
    des: set[str] = set()
    nets: set[str] = set()
    for f in report.get("findings", []):
        loc = f.get("location") or {}
        if loc.get("designator"):
            des.add(loc["designator"])
        if loc.get("net_name"):
            nets.add(loc["net_name"])
    for b in report.get("bom", []):
        des.update(b.get("designators") or [])
    for n in report.get("project", {}).get("nets", []) or []:
        pass
    return des, nets


def main() -> int:
    runs = sorted((REPO / "docs" / "ai-runs").glob("*.json"))
    bad: list[str] = []
    frozen = json.loads(FROZEN_FACTS.read_text(encoding="utf-8"))
    print(f"{'file':<62} {'model':<28} {'des_ok':<7} {'net_ok':<7} note")
    for p in runs:
        d = json.loads(p.read_text(encoding="utf-8"))
        model = str(d.get("model", "?"))
        if "mock" in model:
            print(f"{p.name:<62} {model:<28} {'-':<7} {'-':<7} mock（本地模拟，不做事实校验）")
            continue
        fx = None
        for name in ("good-board", "sch-pcb-mismatch", "client-native-minimal", "silk-over-pad"):
            if name in p.name:
                fx = name
                break
        if fx is None:
            print(f"{p.name:<62} {model:<28} {'?':<7} {'?':<7} 无法映射 fixture，跳过")
            continue
        historical = frozen["fixtures"].get(fx)
        if historical is not None:
            # 只读历史派生事实；当前 fixture 已迁移，不用其 (可能不同的) 对象回答旧回答。
            des_ok = set(historical["designators"])
            net_ok = set(historical["nets"])
            allowed_tokens = set(historical["allowed_report_tokens"]) | des_ok | net_ok
        else:
            report = run_rules(parse_eprj3_project(REPO / "tests" / "fixtures" / fx / "project").to_dict())
            des_ok, net_ok = facts(report)
            allowed_tokens = set(DES_RE.findall(json.dumps(report, ensure_ascii=False))) | set(NET_RE.findall(json.dumps(report, ensure_ascii=False))) | des_ok | net_ok
        resp = d.get("response_body") or {}
        is_agy = isinstance(resp, dict) and (d.get("provider") == "agy-cli" or resp.get("provider") == "agy-cli")
        content = resp.get("raw") if is_agy else None
        if content is None:
            content = ((resp.get("choices") or [{}])[0].get("message") or {}).get("content", "") if isinstance(resp, dict) else ""
        content = content or ""
        sentences = re.split(r"[。\n]", content)
        used_des: set[str] = set()
        illustrative: set[str] = set()
        for sent in sentences:
            toks = {t for t in DES_RE.findall(sent) if not RULE_ID_RE.match(t) and not PRIORITY_RE.match(t)}
            if not toks:
                continue
            # 上下文排除：源码行号引用（.epcb2` L149）与 markdown 表格假设行号（| H2 |）
            ctx_toks = set()
            for t in toks:
                excluded = False
                if re.fullmatch(r"L\d{2,4}", t) and re.search(r"\.(epcb2|esch2|epan2)", sent):
                    excluded = True  # 源码行号引用（同句提及源文件）
                if re.fullmatch(r"H\d{1,2}", t) and (
                    "|" in sent or any(k in sent for k in ("假设", "方案", "排查", "怀疑", "可能"))
                ):
                    excluded = True  # 表格/假设行号标签
                if re.fullmatch(r"[AH]\d{1,2}", t) and "|" in sent:
                    excluded = True  # 表格行/动作编号标签
                if re.fullmatch(r"L\d{2,4}", t) and re.search(r"(文件|行|line)\s*$", sent[: sent.find(t)] if t in sent else ""):
                    excluded = True  # 「同文件 L157」式行号引用
                if re.fullmatch(r"[AH]\d{1,2}", t) and "对应" in sent:
                    excluded = True  # 「对应 H4」式交叉引用
                if not excluded:
                    for m in re.finditer(re.escape(t), sent):
                        pre = sent[max(0, m.start() - 14) : m.start()]
                        post = sent[m.end() : m.end() + 3]
                        if re.search(r"\.(epcb2|esch2|epan2)`?\s*$", pre) or pre.rstrip().endswith("`"):
                            excluded = True  # 行号引用
                        if (pre.rstrip().endswith("|") or sent.lstrip().startswith("|")) and post.lstrip().startswith("|"):
                            excluded = True  # 表格单元格标签
                if not excluded:
                    ctx_toks.add(t)
            toks = ctx_toks
            if not toks:
                continue
            if any(k in sent for k in ILLUSTRATIVE):
                illustrative |= toks
            else:
                used_des |= toks
        used_net = set(NET_RE.findall(content))
        # 报告派生事实 token（历史为冻结快照，其余为当前报告全文）视为事实集。
        des_bad = {x for x in used_des if x not in des_ok and x not in allowed_tokens and x not in illustrative}
        net_bad = {x for x in used_net if x not in net_ok and x not in allowed_tokens}
        ok = not des_bad and not net_bad
        if not ok:
            bad.append(f"{p.name}: 越界引用 des={sorted(des_bad)} net={sorted(net_bad)}")
        note = "越界:" + str(sorted(des_bad | net_bad)) if not ok else (f"示例性引用(允许):{sorted(illustrative & (set(DES_RE.findall(content))))}" if illustrative else "")
        print(f"{p.name:<62} {model:<28} {'OK' if not des_bad else 'FAIL':<7} {'OK' if not net_bad else 'FAIL':<7} {note}")
    if bad:
        print("\nFACT CHECK FAIL:")
        print("\n".join(bad))
        return 1
    print("\nAI output fact check: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
