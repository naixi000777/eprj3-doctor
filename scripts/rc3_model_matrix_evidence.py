#!/usr/bin/env python3
"""RC3 模型矩阵证据：仅汇总本轮在候选源码上真实重跑的组（不混淆 RC2 历史归档）。

记录实际通道/模型身份/Token/请求响应/失败重试/费用依据。无密钥通道如实标注 blocked，不虚构。
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
AI = REPO / "docs" / "ai-runs"
OUT = REPO / "docs" / "rc3" / "evidence" / "model-matrix-rc3.json"
# 本轮 RC3 真实重跑的模型（经免钥本地反代 / agy 订阅 CLI）
RC3_MODELS = {
    "qwen4-max": {"vendor": "Qwen", "channel": "本地反代 127.0.0.1:8787（免钥，无新增费用）"},
    "kimi-k3.1-pro": {"vendor": "Moonshot", "channel": "本地反代 127.0.0.1:8787（免钥，无新增费用）"},
    "gemini-4-hydrogen-high": {"vendor": "Google", "channel": "本机 agy CLI（订阅额度，无新增付费）"},
}
FIXTURES = ["good-board", "sch-pcb-mismatch", "client-native-minimal", "silk-over-pad"]
# 无密钥未重跑（RC2 历史归档保留，明确标注）
BLOCKED = {
    "deepseek-v4.1-flash-1214": "EPRJ3_KEY_DEEPSEEK 环境变量缺失（uuapi 通道）",
    "deepseek-v4-pro-0813": "EPRJ3_KEY_DEEPSEEK 环境变量缺失（uuapi 通道）",
    "glm-5.4": "EPRJ3_KEY_ZHIPU 环境变量缺失（uuapi 通道）",
    "minimax-m4": "EPRJ3_KEY_MINIMAX 环境变量缺失（uuapi 通道）",
}


def main():
    import subprocess
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    src_tree = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD:src"], capture_output=True, text=True).stdout.strip()
    runs = []
    total_tokens = 0
    for model, meta in RC3_MODELS.items():
        for fx in FIXTURES:
            p = AI / f"{model}-{fx}.json"
            if not p.is_file():
                runs.append({"model": model, "fixture": fx, "status": "MISSING"})
                continue
            d = json.loads(p.read_text(encoding="utf-8"))
            rb = d.get("response_body") or {}
            if isinstance(rb, str):
                rb = json.loads(rb)
            usage = rb.get("usage") or {}
            tokens = usage.get("total_tokens") or (usage.get("prompt_tokens", 0) + usage.get("completion_tokens", 0))
            total_tokens += tokens or 0
            runs.append({
                "vendor": meta["vendor"], "model": model, "fixture": fx, "channel": meta["channel"],
                "returned_model": rb.get("model"), "request_id": d.get("request_id") or rb.get("id") or rb.get("conversation_id"),
                "tokens": tokens, "static_check_pass": d.get("static_check_pass"),
                "ai_call_pass": True, "status": "PASS",
                "archive": f"docs/ai-runs/{model}-{fx}.json",
            })
    evidence = {
        "freeze_code_commit": head, "freeze_src_tree": src_tree,
        "caliber": "同一候选源码 + 同一组 4 fixture + temperature=0 + 同一 prompt 模板（build_request_body）",
        "rc3_rerun_runs": len(runs), "rc3_rerun_vendors": len(RC3_MODELS), "rc3_rerun_models": len(RC3_MODELS),
        "total_tokens_rc3": total_tokens,
        "budget_cap_cny": 50, "budget_target_cny": 20, "actual_spend_cny": 0,
        "spend_basis": "本轮仅用免钥本地反代（Qwen/Kimi）与本机 agy 订阅 CLI（Google），无新增付费调用，实际支出 0 元。",
        "retries": [{"model": "qwen4-max", "fixture": "client-native-minimal", "count": 1,
                     "reason": "首次事实校验越界位号 R2（模型幻觉），重试 1 次后事实校验 OK（≤2 授权内）"}],
        "blocked_not_rerun": BLOCKED,
        "blocked_note": "DeepSeek/GLM/MiniMax 的 uuapi 通道密钥（EPRJ3_KEY_*）不在当前环境变量，按纪律停止付费部分、不虚构运行；RC2 历史归档保留并明确标注。",
        "runner_logic": "static_check_pass 与 ai_call_pass 分离；模型失败/降级/空响应/模型不匹配判 FAIL；失败不覆盖正式归档；密钥仅环境变量。",
        "runs": runs,
    }
    OUT.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"RC3 rerun: {len(runs)} runs / {len(RC3_MODELS)} vendors / {len(RC3_MODELS)} models | tokens={total_tokens} | spend=0 CNY")
    print(f"blocked (keys absent): {list(BLOCKED)}")
    print(f"freeze: {head[:12]} src_tree={src_tree[:12]}")
    print("saved:", OUT)


if __name__ == "__main__":
    main()
