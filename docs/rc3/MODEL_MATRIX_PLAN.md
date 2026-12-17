# RC3 同版本模型矩阵运行计划与成本估算（待负责人预算授权）

> **历史计划记录（RC3）｜非当前模型口径。** 本页是 RC3 开发阶段的计划与 RC2 基线（含 26 组历史统计）；正式 CC1 实测已完成并公开于 [CC1 多模型实测矩阵](../cc1-matrix/README.md)：7 家模型厂商参测，6 家四任务全过，MiniMax 3/4，28 份最终回答。本页不用于当前计分。

> 纪律：本轮不新增付费模型调用。先核对 RC2 证据与 RC3 影响范围，准备计划与成本估算，**等待本人明确预算授权后**再统一运行。

## RC2 已有模型证据（基线）
- 冻结版本：RC2 候选 c287c768936e2ba87a3ec150c8842e5104a4fb48。
- **6 厂商 / 7 模型 / 26 组**（24 共同基准 = 6 厂商 × 4 fixture + 2 组 deepseek-v4-pro 补充）。
- 模型：deepseek-v4-pro-0813、deepseek-v4.1-flash-1214、gemini-4-hydrogen-high、minimax-m4、kimi-k3.1-pro、qwen4-max、glm-5.4。
- 通道：uuapi.io OpenAI 兼容代理（DeepSeek/GLM/Kimi/MiniMax，18 组）；本地反代 127.0.0.1:8787（Qwen，免钥，4 组）；本机 agy CLI（Google，4 组）。官方直连=0（如实披露）。
- 固定 temperature=0，同一 prompt 模板（build_request_body 确定性构造），4 fixture（good-board/sch-pcb-mismatch/client-native-minimal/silk-over-pad）。
- 归档：docs/ai-runs/ + compat-manifest.json（含 request_id/usage/model 字段，密钥不入档）。

## RC3 影响范围核对
- AI 诊断层 ai_report.py / run_compat_matrix.py / validate_ai_runs.py **未改动**（prompt 模板与运行器不变）。
- 核心引擎变化：clearance 扫描剪枝（**findings 集合不变**，已验证）；BOM value 修复（实例值优先，good-board 等 BOM 内容变化）；parser 附加字段（器件 attrs/outline geometry）。
- 影响：体检报告 BOM 节内容变化 → 含 BOM 的 prompt SHA 可能变化（good-board/sch-pcb-mismatch）；findings 主体不变。
- 新增 18 断言/13 MCP 工具属确定性框架，**不依赖模型**；模型矩阵仅覆盖 AI 诊断层兼容性。
- 结论：需在 RC3 冻结候选（src tree 799e7b03f987052ca19a9c63fa86daef99050c6a）上**重跑同版本矩阵**，满足「同一作品版本+同一组样例+同一 prompt」计数口径。

## 运行计划（授权后执行）
```
python scripts/run_compat_matrix.py --vendors deepseek,google,zhipu,moonshot,minimax,qwen --freeze 579380f380cd1f8683339cc714642cd5790bead6
```
- 26 组（6 厂商 × 4 fixture + 2 补充），temperature=0，同一 prompt 模板。
- 每组独立临时目录隔离；失败不覆盖正式归档；static_check_pass 与 ai_call_pass 分离。
- 重试预算：每组 ≤2 次（授权内）。
- 运行后 validate_ai_runs.py 事实校验 + prompt SHA 漂移校验 + compat-manifest 更新（freeze_code_commit=候选 SHA）。

## 成本估算（token 量级，实际以通道计价为准）
| 通道 | 厂商 | 组数 | 单组 token 量级 | 小计 token | 计费 |
|---|---|---|---|---|---|
| 本地反代（免钥） | Qwen | 4 | ~3.4k–7.4k | ~22.5k | **0（免钥本地）** |
| 本机 agy CLI | Google | 4 | —（CLI 计 conversation） | — | 本机订阅/0 增量 |
| uuapi.io 代理 | DeepSeek/GLM/Kimi/MiniMax | 18 | ~1.5k–8.2k | ~70k | 按 uuapi 通道计价 |
| 合计 | 6 厂商 | 26 | — | **~92.5k token** | 主要为 18 组 uuapi |

- RC2 实测 26 组总 token 约 9 万量级（单组 1.5k–8.2k）。RC3 prompt 主体不变，token 量级相近。
- **增量付费集中在 18 组 uuapi 通道**；Qwen 4 组免钥、Google 4 组本机 CLI 无增量付费。
- 估算金额：以 uuapi 各通道实际单价 × ~70k token 计；请负责人确认通道余额/单价后授权。
- 重试预算 ≤2 次/组，最坏额外 ~2× token；建议预留 1.5× 余量。

## 待负责人决策
1. 是否授权 RC3 候选同版本矩阵重跑（26 组）。
2. uuapi 通道预算/余额确认（DeepSeek/GLM/Kimi/MiniMax）。
3. 是否补充官方直连组（当前官方直连=0；如需官方直连证据另行授权与密钥）。
4. 授权后统一运行并归档，更新 AI_COMPAT_MATRIX 与 compat-manifest（freeze=候选 SHA）。
