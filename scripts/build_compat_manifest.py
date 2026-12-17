#!/usr/bin/env python3
"""从 docs/ai-runs/*.json 真实归档生成机器可读兼容清单 docs/compat-manifest.json。

设计原则（评审 P0.1）：
- 所有计数（totals）与逐 run 字段均从归档**真实提取/计算**，不硬编码结果数字；
- 归档是混合版本：14 组为 RC2 历史运行（c287c76），12 组是 9b35fe5 的 RC3 重跑
  （704abfb，见 docs/rc3/evidence/model-matrix-rc3.json）。逐 run 记录 run_set 与
  freeze_code_commit；顶层 freeze_code_commit 明确标为混合版本，不冒充单一冻结。
- 未登记的归属不明归档直接报错，不猜版本；版本锚从 RC3 矩阵证据与归档的旧 RC2
  清单快照读取，避免把旧 RC2 行元数据套到同路径的 RC3 新回执上；
- 通道类型如实披露：第三方 OpenAI 兼容代理 / 本机 CLI 适配器 / 官方直连（当前 0）；
- fact_check 复用 scripts/validate_ai_runs.py 的权威事实校验（子进程），不重复实现；
- prompt_sha12 = SHA-256(request_body.messages, ensure_ascii=False, sort_keys=True) 前 12 位，
  与 docs/AI_COMPAT_MATRIX.md「Prompt 漂移校验」口径一致。

用法（仓库根目录）：
    python scripts/build_compat_manifest.py            # 生成/覆盖 docs/compat-manifest.json
    python scripts/build_compat_manifest.py --check    # 只校验现有清单与归档一致，不写文件
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
AI_RUNS = REPO / "docs" / "ai-runs"
OUT = REPO / "docs" / "compat-manifest.json"
SCHEMA_VERSION = 1
LEGACY_RC2_FREEZE_CODE_COMMIT = "c287c768936e2ba87a3ec150c8842e5104a4fb48"  # RC2 候选冻结（rc2-dev）；历史锚点。
RC3_RERUN_COMMIT = "704abfbb6ad0d63c0f86fd621d5656d3daaf4ee4"
RC3_SRC_TREE = "799e7b03f987052ca19a9c63fa86daef99050c6a"
# 顶层兼容字段：不再伪称所有 26 组来自单一 freeze。tests/test_doc_consistency.py
# 仍校验 manifest["freeze_code_commit"] == bcm.FREEZE_CODE_COMMIT。
FREEZE_CODE_COMMIT = (
    f"mixed:rc2={LEGACY_RC2_FREEZE_CODE_COMMIT};rc3-rerun={RC3_RERUN_COMMIT}"
)
RC3_MATRIX_EVIDENCE = REPO / "docs" / "rc3" / "evidence" / "model-matrix-rc3.json"
LEGACY_MANIFEST_SNAPSHOT = (
    REPO / "evidence" / "archive" / "legacy" / "compat-manifest.d975319.json"
)

# 模型快照前缀 → 厂商名（同一家厂商只计一次）。
VENDOR_BY_MODEL_PREFIX: tuple[tuple[str, str], ...] = (
    ("deepseek", "DeepSeek"),
    ("gemini", "Google"),
    ("glm", "智谱 GLM"),
    ("kimi", "Moonshot Kimi"),
    ("minimax", "MiniMax"),
    ("qwen", "Qwen (Alibaba)"),
)

# 通道类型披露键（顺序即文档展示顺序）。
CHANNEL_PROXY = "third_party_openai_compatible_proxy"
CHANNEL_CLI = "local_cli_adapter"
CHANNEL_DIRECT = "official_direct"
CHANNEL_LOCAL_PROXY = "local_reverse_proxy"
PROXY_HOST_MARKER = "uuapi.io"


def prompt_sha12(messages: list) -> str:
    blob = json.dumps(messages, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:12]


def discover_fixtures() -> list[str]:
    """从 tests/fixtures/*/run.py 动态发现可运行 fixture 名（不硬编码样例集合）。"""
    fx_dir = REPO / "tests" / "fixtures"
    return sorted(
        d.name for d in fx_dir.iterdir() if d.is_dir() and (d / "run.py").is_file()
    )


def fixture_of(stem: str, fixtures: list[str]) -> str | None:
    """归档文件名以 fixture 名结尾；取最长匹配，避免子串歧义。"""
    hits = [f for f in fixtures if stem == f or stem.endswith("-" + f)]
    return max(hits, key=len) if hits else None


def vendor_of(model: str) -> str:
    for prefix, name in VENDOR_BY_MODEL_PREFIX:
        if model.startswith(prefix):
            return name
    raise ValueError(f"无法从模型名映射厂商: {model!r}（请扩展 VENDOR_BY_MODEL_PREFIX）")


def channel_of(d: dict) -> str:
    prov = d.get("provider")
    if prov == "agy-cli":
        return CHANNEL_CLI
    if prov is None:
        resp = d.get("response_body") or {}
        if isinstance(resp, dict) and (resp.get("adapter_meta") or resp.get("provider") == "agy-cli"):
            return CHANNEL_CLI
        base = str(d.get("api_base", ""))
        if "127.0.0.1" in base or "localhost" in base:
            return CHANNEL_LOCAL_PROXY
        return CHANNEL_PROXY if PROXY_HOST_MARKER in base else CHANNEL_DIRECT
    if prov == "openai-compatible":
        base = str(d.get("api_base", ""))
        if "127.0.0.1" in base or "localhost" in base:
            return CHANNEL_LOCAL_PROXY
        # 经 uuapi.io 的 OpenAI 兼容端点一律记为第三方代理；其余 OpenAI 兼容端点
        # 视为官方直连（当前归档中不存在，故 official_direct 计算结果为 0）。
        return CHANNEL_PROXY if PROXY_HOST_MARKER in base else CHANNEL_DIRECT
    raise ValueError(f"未知 provider 通道: {prov!r}")


def request_id_of(d: dict) -> str | None:
    """通道请求标识：OpenAI 兼容取 request_id/响应 id；agy 取 conversation_id 作溯源代理。"""
    rid = d.get("request_id")
    if rid:
        return str(rid)
    resp = d.get("response_body") or {}
    if isinstance(resp, dict):
        if resp.get("id"):
            return str(resp["id"])
        meta = resp.get("adapter_meta") or {}
        if meta.get("conversation_id"):
            return str(meta["conversation_id"])
    return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_provenance() -> dict[str, dict]:
    """按真实来源给每个归档定版本；禁止把未知文件默认归到 RC2/RC3。

    RC3 重跑证据列出 12 个 archive 路径（同路径覆盖了旧 RC2 文件，旧原件保存在
    evidence/archive/rc2-pre-rc3/）；其余归档必须能在归档的旧 RC2 清单快照中找到。
    """
    if not RC3_MATRIX_EVIDENCE.is_file():
        raise RuntimeError(f"缺少 RC3 重跑证据锚: {RC3_MATRIX_EVIDENCE}")
    rc3 = json.loads(RC3_MATRIX_EVIDENCE.read_text(encoding="utf-8"))
    if rc3.get("freeze_code_commit") != RC3_RERUN_COMMIT:
        raise RuntimeError("RC3 重跑证据的 freeze_code_commit 与生成器锚不一致")
    if rc3.get("freeze_src_tree") != RC3_SRC_TREE:
        raise RuntimeError("RC3 重跑证据的 freeze_src_tree 与生成器锚不一致")
    legacy_path = REPO / "evidence" / "archive" / "legacy" / "compat-manifest.d975319.json"
    if not legacy_path.is_file():
        raise RuntimeError(f"缺少旧 RC2 清单快照: {legacy_path}")
    legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
    if legacy.get("freeze_code_commit") != LEGACY_RC2_FREEZE_CODE_COMMIT:
        raise RuntimeError("旧 RC2 清单快照的 freeze_code_commit 与历史锚不一致")
    legacy_files = {
        r["file"] for v in legacy.get("vendors", []) for r in v.get("runs", [])
    }
    provenance: dict[str, dict] = {}
    for r in rc3.get("runs", []):
        rel = r.get("archive")
        if not rel:
            raise RuntimeError("RC3 重跑证据存在缺少 archive 的行")
        if rel in provenance:
            raise RuntimeError(f"RC3 重跑证据重复登记 archive: {rel}")
        if r.get("status") != "PASS" or not r.get("ai_call_pass"):
            raise RuntimeError(f"RC3 重跑证据不是有效 PASS: {rel}")
        provenance[rel] = {
            "run_set": "rc3-rerun",
            "freeze_code_commit": RC3_RERUN_COMMIT,
            "freeze_src_tree": RC3_SRC_TREE,
            "provenance": "docs/rc3/evidence/model-matrix-rc3.json",
        }
    if not provenance:
        raise RuntimeError("RC3 重跑证据没有 runs")
    for rel in legacy_files:
        if rel in provenance:
            continue
        provenance[rel] = {
            "run_set": "rc2-historical",
            "freeze_code_commit": LEGACY_RC2_FREEZE_CODE_COMMIT,
            "freeze_src_tree": None,
            "provenance": "evidence/archive/legacy/compat-manifest.d975319.json",
        }
    return provenance


def static_exit_of(d: dict) -> int:
    """静态体检退出码（默认非 strict 语义）：归档 summary.error>0 → 1，否则 0。"""
    summary = d.get("summary") or {}
    return 1 if int(summary.get("error", 0)) > 0 else 0


def fact_check_map() -> dict[str, str]:
    """复用权威事实校验脚本，返回 {文件名: OK/FAIL/MOCK}。"""
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "validate_ai_runs.py")],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=str(REPO), env=env,
    )
    out = proc.stdout or ""
    if proc.returncode == 0:
        # 全过；mock 行单独标注。
        result: dict[str, str] = {}
        for line in out.splitlines():
            if "mock（本地模拟" in line:
                name = line.split()[0]
                result[name] = "MOCK"
        return result
    if proc.returncode == 1 and "FACT CHECK FAIL:" in out:
        failed: dict[str, str] = {}
        tail = out.split("FACT CHECK FAIL:", 1)[1]
        for line in tail.splitlines():
            line = line.strip()
            if not line:
                continue
            name = line.split(":", 1)[0].strip()
            if name.endswith(".json"):
                failed[name] = "FAIL"
        return failed
    raise RuntimeError(
        "validate_ai_runs.py 异常退出（可能 rules/parser 正在被并行修改）：\n"
        + (proc.stdout or "")[-800:] + (proc.stderr or "")[-800:]
    )


def build_manifest() -> dict:
    fixtures = discover_fixtures()
    fc = fact_check_map()
    provenance = run_provenance()
    runs: list[dict] = []
    files = sorted(AI_RUNS.glob("*.json"))
    if not files:
        raise RuntimeError("docs/ai-runs/ 下无归档 json")
    for p in files:
        rel = p.relative_to(REPO).as_posix()
        if rel not in provenance:
            raise ValueError(
                f"{rel}: 归属不明，未登记于 RC3 重跑证据或旧 RC2 清单快照；"
                "请先归档旧件/登记版本锚再生成，不默认归入任一版本"
            )
        d = json.loads(p.read_text(encoding="utf-8"))
        model = str(d.get("model") or d.get("request_body", {}).get("model") or "")
        if not model:
            raise ValueError(f"{p.name}: 缺少 model 字段")
        fx = fixture_of(p.stem, fixtures)
        if fx is None:
            raise ValueError(f"{p.name}: 无法映射 fixture（已知 {fixtures}）")
        vendor = vendor_of(model)
        channel = channel_of(d)
        messages = (d.get("request_body") or {}).get("messages") or []
        sha = prompt_sha12(messages)
        fact = fc.get(p.name, "OK")
        runs.append({
            "file": rel,
            "fixture": fx,
            "model": model,
            "vendor": vendor,
            "channel": channel,
            "requested_at": d.get("requested_at"),
            "prompt_sha12": sha,
            "request_id": request_id_of(d),
            "static_exit": static_exit_of(d),
            "fact_check": fact,
            "archive_sha256": sha256_file(p),
            **provenance[rel],
        })

    # 厂商聚合（保持首次出现顺序，模型按名排序）。
    vendors: list[dict] = []
    by_vendor: dict[str, dict] = {}
    for r in runs:
        v = by_vendor.setdefault(r["vendor"], {"name": r["vendor"], "channel": r["channel"], "models": set(), "runs": []})
        v["models"].add(r["model"])
        v["runs"].append({
            k: r[k]
            for k in (
                "file", "fixture", "model", "requested_at", "prompt_sha12",
                "request_id", "static_exit", "fact_check", "archive_sha256",
                "run_set", "freeze_code_commit",
            )
        })
    for name in sorted(by_vendor):
        v = by_vendor[name]
        vendors.append({"name": name, "channel": v["channel"], "models": sorted(v["models"]), "runs": v["runs"]})

    # 共同基准 vs 额外模型补充：覆盖全部 fixture 的 (厂商,模型) 计入共同基准，其余为补充。
    all_fx = sorted({r["fixture"] for r in runs})
    coverage: dict[tuple[str, str], set[str]] = {}
    for r in runs:
        coverage.setdefault((r["vendor"], r["model"]), set()).add(r["fixture"])
    full_models = {k for k, fs in coverage.items() if set(all_fx) <= fs}
    common = [r for r in runs if (r["vendor"], r["model"]) in full_models]
    extra = [r for r in runs if (r["vendor"], r["model"]) not in full_models]

    # 通道类型披露（计数全部由归档计算）。
    def chan_runs(key: str) -> list[dict]:
        return [r for r in runs if r["channel"] == key]

    def chan_vendors(key: str) -> list[str]:
        return sorted({r["vendor"] for r in runs if r["channel"] == key})

    proxy = chan_runs(CHANNEL_PROXY)
    cli = chan_runs(CHANNEL_CLI)
    direct = chan_runs(CHANNEL_DIRECT)
    channel_types = {
        CHANNEL_PROXY: {
            "label": "第三方 OpenAI 兼容代理",
            "endpoint": "https://uuapi.io/v1（各厂商独立通道密钥）",
            "vendors": chan_vendors(CHANNEL_PROXY),
            "runs": len(proxy),
        },
        CHANNEL_CLI: {
            "label": "本机 CLI 适配器",
            "endpoint": "Antigravity CLI（agy，EPRJ3_AI_PROVIDER=agy）",
            "vendors": chan_vendors(CHANNEL_CLI),
            "runs": len(cli),
        },
        CHANNEL_DIRECT: {
            "label": "官方直连",
            "endpoint": "厂商官方 API（本矩阵未使用）",
            "vendors": chan_vendors(CHANNEL_DIRECT),
            "runs": len(direct),
        },
        CHANNEL_LOCAL_PROXY: {
            "label": "本地反向代理",
            "endpoint": "http://127.0.0.1:8787/v1（免钥，模型身份以返回 model 字段为准）",
            "vendors": chan_vendors(CHANNEL_LOCAL_PROXY),
            "runs": len(chan_runs(CHANNEL_LOCAL_PROXY)),
        },
    }

    # 逐 fixture prompt SHA（跨厂商应一致；取该 fixture 下出现的唯一 SHA）。
    prompt_sha_per_fixture: dict[str, str] = {}
    for fx in all_fx:
        shas = {r["prompt_sha12"] for r in runs if r["fixture"] == fx}
        if len(shas) != 1:
            raise ValueError(f"fixture {fx} 的 prompt SHA 跨厂商不一致: {sorted(shas)}")
        prompt_sha_per_fixture[fx] = next(iter(shas))

    totals = {
        "vendors": len(vendors),
        "models": len({r["model"] for r in runs}),
        "common_benchmark_runs": len(common),
        "extra_model_runs": len(extra),
        "total_runs": len(runs),
    }
    run_sets: dict[str, dict] = {}
    for r in runs:
        key = r["run_set"]
        bucket = run_sets.setdefault(
            key,
            {
                "freeze_code_commit": r["freeze_code_commit"],
                "freeze_src_tree": r["freeze_src_tree"],
                "runs": 0,
            },
        )
        bucket["runs"] += 1

    return {
        "schema_version": SCHEMA_VERSION,
        "freeze_code_commit": FREEZE_CODE_COMMIT,
        "freeze_code_commit_note": (
            "混合版本归档：rc2-historical 保留 RC2 原回执；rc3-rerun 为同路径 RC3 重跑新回执。"
            "逐 run 的真实版本见 run_set/freeze_code_commit；旧 RC2 被覆盖原件见 evidence/reconciliation.json。"
        ),
        "run_sets": run_sets,
        "generated_from": "docs/ai-runs/*.json",
        "counting_rule": "共同基准=覆盖全部 fixture 的(厂商,模型)运行；额外模型补充=其余运行；厂商按家计一次",
        "channel_types": channel_types,
        "vendors": vendors,
        "totals": totals,
        "fixtures": all_fx,
        "prompt_sha_per_fixture": prompt_sha_per_fixture,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="只校验现有清单与归档一致，不写文件")
    args = ap.parse_args()
    manifest = build_manifest()
    if args.check:
        if not OUT.is_file():
            print("compat-manifest.json absent; run without --check first")
            return 2
        existing = json.loads(OUT.read_text(encoding="utf-8"))
        if existing != manifest:
            print("compat-manifest.json 与归档不一致；请重新生成")
            return 1
        print("compat-manifest.json 与归档一致")
        return 0
    OUT.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    t = manifest["totals"]
    print(f"wrote {OUT.relative_to(REPO).as_posix()}")
    print(f"totals: vendors={t['vendors']} models={t['models']} "
          f"common={t['common_benchmark_runs']} extra={t['extra_model_runs']} total={t['total_runs']}")
    print(f"channel runs: proxy={manifest['channel_types'][CHANNEL_PROXY]['runs']} "
          f"cli={manifest['channel_types'][CHANNEL_CLI]['runs']} "
          f"official_direct={manifest['channel_types'][CHANNEL_DIRECT]['runs']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
