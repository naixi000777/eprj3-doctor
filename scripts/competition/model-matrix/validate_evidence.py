#!/usr/bin/env python3
"""证据校验器：schema / 哈希防篡改 / 密钥扫描 / 模式隔离 / 模型身份 / 假 PASS 回归。

    python scripts/competition/model-matrix/validate_evidence.py <evidence_dir>

校验项（任一失败→非零退出）：
- results.json 存在且含必需字段；mode ∈ {DRYRUN,SELFTEST,MOCK,LIVE}。
- 非 LIVE 模式：所有记录 counted=false（SELFTEST/MOCK/DRYRUN 永不计入实测）。
- PASS 记录必须 static_check_pass=true 且 ai_call_pass=true；空响应/错误/模型不匹配不得 PASS。
- PASS 记录 response_model 必须等于 requested_model（模型身份链）。
- 每条 evidence_path 的 SHA256 与 evidence_sha256 一致；manifest 逐文件哈希一致 + 指纹一致。
- 全部证据文件密钥扫描无命中（模式匹配，不引用真实密钥值）。
"""
from __future__ import annotations

import sys
from pathlib import Path

import matrix_lib as L

REQUIRED_RESULT_FIELDS = ["mode", "generated_at", "counted"]
REQUIRED_RUN_FIELDS = ["task_id", "vendor", "requested_model", "status", "reason", "mode", "counted", "evidence_sha256"]


def validate_dir(out_dir: Path) -> list[str]:
    errs: list[str] = []
    rp = out_dir / "results.json"
    if not rp.is_file():
        return [f"缺少 results.json: {out_dir}"]
    res = L.load_json(rp)
    for f in REQUIRED_RESULT_FIELDS:
        if f not in res:
            errs.append(f"results.json 缺字段 {f}")
    mode = res.get("mode")
    if mode not in L.MODES:
        errs.append(f"非法 mode: {mode}")
    runs = res.get("matrix_results") or res.get("results") or []
    for i, r in enumerate(runs):
        for f in REQUIRED_RUN_FIELDS:
            if f not in r:
                errs.append(f"run[{i}] 缺字段 {f}")
        if mode != "LIVE" and r.get("counted"):
            errs.append(f"run[{i}] 非 LIVE 模式却 counted=true（{r.get('task_id')}/{r.get('requested_model')}）")
        if r.get("status") == "PASS":
            if r.get("static_check_pass") is not True or r.get("ai_call_pass") is not True:
                errs.append(f"run[{i}] PASS 但 static/ai 未全 true（假 PASS 回归）")
            rm, rq = r.get("response_model"), r.get("requested_model")
            if rm and rq and rm != rq:
                errs.append(f"run[{i}] PASS 但模型不匹配 response={rm} requested={rq}")
        ep, esha = r.get("evidence_path"), r.get("evidence_sha256")
        if ep and esha:
            fp = out_dir / ep
            if not fp.is_file():
                errs.append(f"run[{i}] 证据文件缺失 {ep}")
            elif L.sha256_file(fp) != esha:
                errs.append(f"run[{i}] 证据 SHA256 不一致 {ep}")
    # 能力锚点
    for c in res.get("capability_anchors", []):
        exp = c.get("expected", {})
        if "verdict" in exp and c.get("verdict") != exp["verdict"]:
            errs.append(f"锚点 {c['task_id']} verdict 不符: {c.get('verdict')} != {exp['verdict']}")
    # manifest 逐文件哈希
    mp = out_dir / "manifest.json"
    if mp.is_file():
        man = L.load_json(mp)
        for e in man.get("files", []):
            fp = out_dir / e["path"]
            if not fp.is_file():
                errs.append(f"manifest 文件缺失 {e['path']}")
            elif L.sha256_file(fp) != e["sha256"]:
                errs.append(f"manifest 哈希不一致 {e['path']}")
        fp_blob = L.canonical_json(man.get("files", [])).encode("utf-8")
        if L.sha256_bytes(fp_blob) != man.get("manifest_fingerprint"):
            errs.append("manifest_fingerprint 与文件集不一致")
    else:
        errs.append("缺少 manifest.json")
    # 密钥扫描（全部证据文件）
    for p in sorted(out_dir.rglob("*")):
        if p.is_file() and p.suffix in (".json", ".md", ".txt", ".log"):
            hits = L.scan_secrets(p.read_text(encoding="utf-8", errors="replace"))
            if hits:
                errs.append(f"密钥扫描命中 {p.relative_to(out_dir)}: {hits}")
    return errs


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: validate_evidence.py <evidence_dir>")
        return 2
    out_dir = Path(sys.argv[1]).resolve()
    errs = validate_dir(out_dir)
    if errs:
        print("EVIDENCE VALIDATION FAIL:")
        for e in errs:
            print("  -", e)
        return 1
    print(f"证据校验 OK: {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
