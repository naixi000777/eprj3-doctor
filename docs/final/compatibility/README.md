# 多模型兼容性测试框架（正式实测前的内部预检归档）

> **历史范围说明（以此为准）：** 本目录记录 CC1 正式实测之前的内部测试框架、预算门禁和准备状态，属于归档记录。下文及 `STATUS.json` 中的 `NOT_RUN_FINAL_VERSION`、“未授权”等只描述**当时内部 runner** 的状态，不是 CC1 最终结果，不用于计分。
> **CC1 正式结果：** 独立公开矩阵已完成并归档于 [CC1 多模型实测](../../cc1-matrix/README.md)：7 家参测，DeepSeek、智谱 GLM、OpenAI、Google、Anthropic、Moonshot AI **6 家四任务完整通过**，MiniMax 3/4。正式模型、输入、回答、判定与复现脚本以该目录为准。

## 官方计分口径
同一作品版本 + 同一组测试样例，实际兼容并验证通过的**不同模型厂商**越多加分越多；**同一家厂商只计一次**（多渠道/多模型不重复计数）。

## 本框架做什么
- 统一最终测试样例集（4 个计数基准任务 M1-M4 + 3 个能力面锚点 C1-C3），每任务固定输入、预期结果、**确定性程序判定**（不以模型自述为通过依据）。
- 样例内容 SHA256 清单与**样例集合指纹**；任务规范绑定作品版本指纹（当时绑定的公开发行候选，final_fingerprint=`bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`，工作树未提交源码指纹）。
- runner 适配复用既有 `scripts/run_compat_matrix.py` 判定逻辑（`classify_ai_call`/`expected_static_exit`/`run_one`），不重写模型网关。
- 厂商去重、模型身份链（requested vs response model）、渠道/请求时间/状态/证据 SHA256 记录、失败/重试/限流/未运行状态机。
- 预算控制：**dry-run 默认**，每厂商上限、总调用上限、每组重试 ≤2；`--live` 须多重门禁（当时阶段禁止执行）。
- 离线 mock 全链路自测（标 **SELFTEST/MOCK，永不计入实测**）；空响应/错误模型/模型不匹配一律 FAIL。

## 目录
| 文件 | 内容 |
|---|---|
| [TASK_SPEC.md](TASK_SPEC.md) | 统一任务规范、能力面映射、样例哈希、版本绑定与重绑定命令 |
| [EVIDENCE_SCHEMA.md](EVIDENCE_SCHEMA.md) | 证据目录结构、记录 schema、状态机、计数与防篡改规则 |
| [RUNBOOK.md](RUNBOOK.md) | 运行命令、环境变量名清单、预算与失败处理策略、晋升流程 |
| [VENDOR_COVERAGE.md](VENDOR_COVERAGE.md) | 准备阶段的厂商覆盖表与 CC1 正式结果索引 |
| [STATUS.json](STATUS.json) | 正式实测前的框架机器快照；保留原字段用于审计，不代表 CC1 当前结果 |

代码与样例哈希位于 `scripts/competition/model-matrix/`（独立 CLI 入口；统一质量门入口不得在模块加载期 import 本目录）。

## 关键纪律
1. 历史 RC2（6 厂商/7 模型/26 组）与 RC3（3 厂商/3 模型/12 组）**不得直接计入最终版本**。
2. mock/selftest/dry-run 结果**永不计入**实测兼容厂商数。
3. 空响应、错误模型响应、模型不匹配**不得计成功**。
4. 密钥仅环境变量按名使用；**绝不读取/打印/复制密钥值**入证据或日志。
5. 不虚构费用、Token、模型版本、运行结果；待确认渠道如实标注。

## 当时自测
离线 mock 全链路自测 **31/31 通过**（核心合入后复跑仍 31/31），能力锚点 C1/C2/C3 全 PASS，证据校验无错误。证据位于 `<LAB_DIR>/test-results/model-matrix/<run-id>/`（mode=SELFTEST，counted=false；具体 run-id 见实验目录输出）。
