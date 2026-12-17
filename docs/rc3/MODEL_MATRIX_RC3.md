# RC3 最终模型矩阵复测（候选源码同版本）

> **历史版本诊断案例（RC3）｜不作为当前版兼容性认证。** 本页是 RC3 开发阶段的作者经第三方中转/本机渠道调用后整理的加工诊断记录，不是官方认证或原始回执证明；提及的 26 组目标/RC2 基线及其他数字均为历史。CC1 发行后的补充案例见 [CC1 加工后诊断案例归档](../cc1-matrix/README.md)：作者记录渠道返回 7 个模型 ID、28 份加工回答，归档标签 6 个 4/4、MiniMax 3/4；当前修复版未重测。现行口径见[发布与证据状态](../RELEASE_STATUS.md)。

> 授权：6 厂商/7 模型/26 组目标；新增付费上限 ¥50、目标 ≤¥20；优先现有通道/订阅；密钥仅环境变量；每组 ≤2 重试。
> 机器可读证据：[evidence/model-matrix-rc3.json](evidence/model-matrix-rc3.json)。

## 本轮真实重跑（候选 704abfb / src tree 799e7b03）
**3 厂商 / 3 模型 / 12 组**（4 fixture × 3 模型），temperature=0，同一 prompt 模板，全部 static_check_pass + ai_call_pass + 事实校验 OK。

| 厂商 | 模型 | 通道 | 组数 | 计费 |
|---|---|---|---|---|
| Qwen | qwen4-max | 本地反代 127.0.0.1:8787（免钥） | 4 | 0 |
| Moonshot | kimi-k3.1-pro | 本地反代 127.0.0.1:8787（免钥） | 4 | 0 |
| Google | gemini-4-hydrogen-high | 本机 agy CLI（订阅额度） | 4 | 0（无新增付费） |

- 总 token：**70827**；实际支出：**¥0**（仅免钥反代 + 订阅 CLI，无新增付费调用）。
- 重试：qwen4-max / client-native-minimal 首次事实校验越界位号 R2（模型幻觉）→ 重试 1 次后事实校验 OK（≤2 授权内）。
- runner 逻辑核实：static_check_pass 与 ai_call_pass 分离；模型失败/降级/空响应/模型不匹配判 FAIL；失败不覆盖正式归档；密钥仅环境变量、不入源码/日志/归档。

## 未重跑（如实标注，不虚构）
DeepSeek（deepseek-v4.1-flash-1214 / deepseek-v4-pro-0813）、智谱 GLM（glm-5.4）、MiniMax（minimax-m4）的 uuapi 通道密钥
（EPRJ3_KEY_DEEPSEEK/ZHIPU/MOONSHOT/MINIMAX）**不在当前环境变量**（进程/用户/机器级均缺失）。
按纪律「不可确定收费或预计超过上限时停止付费部分」「密钥仅从现有环境变量读取」「不虚构运行结果」，
**停止该付费部分**，未重跑这 14 组。该历史说明**不再描述当前目录现状**：实测 `9b35fe5` 已将 Gemini/Kimi/Qwen 各 4 组的 JSON+Markdown 共 24 文件以 RC3 重跑结果**原位覆盖**到 `docs/ai-runs/`，另 7 个文件被脱敏；因此当前目录是 RC2 未重跑原件与新重跑件的混合，不能统称「仍是 RC2 原稿」。旧 RC2 原始字节归档在 `evidence/archive/rc2-pre-rc3/`，脱敏前原件在 `evidence/archive/pre-publication/`，逐项哈希/时间/通道见[证据失配对账](../../evidence/RECONCILIATION.md)与 `evidence/reconciliation.json`；旧 RC2 快照 `compat-manifest` 另存 `evidence/archive/legacy/compat-manifest.d975319.json`，当前重建清单由证据代理维护。旧清单未随覆盖/脱敏更新，不可再宣称为完整可复核的原样归档；新重跑件本身仍是作者加工后的记录，缺原始完整回执/厂商认证，不能升格为当前版正式兼容结论。

## 计数口径（诚实）
- RC3 候选同版本重跑：**12 组 / 3 厂商 / 3 模型**（本轮真实运行）。
- 历史/当前字节口径（经证据代理对账）：按重建清单共 26 组 / 6 厂商 / 7 模型，其中 14 组为 RC2 原件（`freeze c287c76`）、12 组为 `9b35fe5` 的 RC3 重跑件（`704abfb` 源码）；这是作者记录的加工归档，不是 26 组同版本独立认证。
- **不将 RC2 原件冒充 RC3 重跑，也不把 RC3 新记录继续称为 RC2 原稿**；覆盖/脱敏不改变判定以掩盖失配，已保留旧件并如实对账。不为增加兼容厂商数量虚构运行或认证。
- 如需补齐 DeepSeek/GLM/MiniMax 的 RC3 同版本证据：请负责人提供 uuapi 通道密钥（环境变量）并确认 ≤¥50 预算后重跑。

## 复现
```bash
$env:EPRJ3_QWEN_BASE='http://127.0.0.1:8787/v1'; $env:EPRJ3_MOONSHOT_BASE='http://127.0.0.1:8787/v1'
python scripts/run_compat_matrix.py --vendors qwen,moonshot,google
python scripts/rc3_model_matrix_evidence.py
```
