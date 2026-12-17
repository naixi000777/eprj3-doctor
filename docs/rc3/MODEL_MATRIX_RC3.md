# RC3 最终模型矩阵复测（候选源码同版本）

> **历史版本模型记录（RC3）｜不作为当前 CC1 矩阵。** 本页是 RC3 开发阶段的模型复测记录，提及的 26 组目标/RC2 基线及其他数字均为历史；当前正式兼容性证据见 [CC1 多模型实测矩阵](../cc1-matrix/README.md)：7 家模型厂商参测，6 家四任务全过，MiniMax 3/4，28 份回答。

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
**停止该付费部分**，未重跑这 14 组。其 RC2 历史归档（docs/ai-runs/）保留并明确标注为 RC2 版本（freeze c287c76）。

## 计数口径（诚实）
- RC3 候选同版本重跑：**12 组 / 3 厂商 / 3 模型**（本轮真实运行）。
- RC2 历史基线：26 组 / 6 厂商 / 7 模型（freeze c287c76，历史保留）。
- **不将 RC2 历史归档冒充 RC3 本轮结果**；不为增加兼容厂商数量虚构运行。
- 如需补齐 DeepSeek/GLM/MiniMax 的 RC3 同版本证据：请负责人提供 uuapi 通道密钥（环境变量）并确认 ≤¥50 预算后重跑。

## 复现
```bash
$env:EPRJ3_QWEN_BASE='http://127.0.0.1:8787/v1'; $env:EPRJ3_MOONSHOT_BASE='http://127.0.0.1:8787/v1'
python scripts/run_compat_matrix.py --vendors qwen,moonshot,google
python scripts/rc3_model_matrix_evidence.py
```
