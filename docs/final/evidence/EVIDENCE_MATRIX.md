# Project REAL 证据覆盖矩阵（10 次运行 · 精简版）

> 状态：VERIFIED / PARTIAL / MISSING / NOT_APPLICABLE / UNVERIFIABLE。逐项检查实际文件存在性。
> 原件：公开证据包 `Project-REAL-Evidence-v2.1.zip` 内 `EVIDENCE_MATRIX.md` / `.json`。逐运行结果见 [../../project-real/RESULTS.json](../../project-real/RESULTS.json)。

| 运行 | 初始哈希 | 冻结哈希 | 原始提示 | 模型宿主 | 执行日志 | 完成声明 | 官方证据 | Doctor原始 | 复核判定 | 时间证据 | 调用证据 | 来源许可 | 可复现 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R01-T01 | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |
| R02-T02 | VERIFIED | VERIFIED | VERIFIED | PARTIAL | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |
| R03-T03 | VERIFIED | VERIFIED | VERIFIED | PARTIAL | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |
| R03-T03A | VERIFIED | VERIFIED | VERIFIED | PARTIAL | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |
| R03-T03B | VERIFIED | VERIFIED | VERIFIED | PARTIAL | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |
| R04-T04 | VERIFIED | VERIFIED | VERIFIED | PARTIAL | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |
| R05-T05 | VERIFIED | VERIFIED | VERIFIED | PARTIAL | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |
| R06-T06 | VERIFIED | VERIFIED | VERIFIED | PARTIAL | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |
| R06-T06A | VERIFIED | VERIFIED | **MISSING** | **MISSING** | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |
| R06-T06B | VERIFIED | VERIFIED | **MISSING** | **MISSING** | VERIFIED | VERIFIED | VERIFIED | VERIFIED | VERIFIED | PARTIAL | PARTIAL | VERIFIED | VERIFIED |

## 说明

- 宿主历史查询不可用，**未补造调用计数/精确时长**；时间/调用证据统一 PARTIAL（冻结时间戳 VERIFIED，纯执行时长与精确调用数 UNVERIFIABLE）。
- 仅 R01-T01 有 run-manifest（started/finished）；其余运行无统一可审计时钟记录。
- **R06-T06A/B 缺初始提示词文件**（提示词正文见总控派发记录，未从宿主历史恢复，标 MISSING）；模型宿主同缺。
- 有限隔离实验，未独立核验每个子代理全部操作历史。
- 所有原始文件只读保留，哈希见证据包 `checksums/originals-before.json`（10216 文件，前后一致 0 改动）。

## 逐运行要点

- **R02-T02 / R03-T03 / R04-T04 / R05-T05 / R06-T06**：缺 run-manifest；模型/起止时间仅提示词与冻结时间戳可证；调用数为 Agent 自述估计，非宿主精确计数。
- **R03-T03A/B、R06-T06A/B**：A/B 由同一冻结首轮交付复制建立，缺各组修改前独立哈希存档（共同来源哈希可证复制来源，不等同字节级起点证明）。
- 时间锚点（冻结时刻，VERIFIED）与冲突详见 [AB_AUDIT_SUMMARY.md](AB_AUDIT_SUMMARY.md)。

---

*矩阵状态为文件存在性/可核验性核查，非任务成败判定；任务裁决见 [../../project-real/CASE_STUDIES.md](../../project-real/CASE_STUDIES.md)。*