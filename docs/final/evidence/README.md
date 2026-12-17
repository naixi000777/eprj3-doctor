# 精选审计对照（Project REAL 证据）

> 本目录为评委/专家提供的精选审计对照材料，配合 [../../project-real/](../../project-real/README.md) 案例研究使用。
> 全部事实冻结于 **Project REAL V2.1 最终审计版**（已通过独立验收）；原始审计原件已随 `competition-rc1` 提供：`Project-REAL-Evidence-v2.1.zip`（SHA256 `AE381B5081193AD9690CCAC3E9D1D2D4CCD17119A9FD370A0604F287BCC11137`，[直接下载](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/Project-REAL-Evidence-v2.1.zip)）。

| 文件 | 内容 |
|---|---|
| [EVIDENCE_MATRIX.md](EVIDENCE_MATRIX.md) | 10 次运行证据覆盖矩阵（精简版）：逐项文件存在性核查 |
| [AB_AUDIT_SUMMARY.md](AB_AUDIT_SUMMARY.md) | A/B 与时间证据审计要点：起点/提示公平性/修复路径/删除的结论 |
| [RELIABILITY_COMPARISON.md](RELIABILITY_COMPARISON.md) | 可靠性新核心 vs 冻结 RC3 **正式新旧对照**（批准新核心已经独立技术复验批准并合入；首轮 65/15/5 → 75/8/2，变化语义逐条） |

## 快速入口

- 案例研究入口：[../../project-real/README.md](../../project-real/README.md)
- 逐任务案例：[../../project-real/CASE_STUDIES.md](../../project-real/CASE_STUDIES.md)
- 逐断言机器+审计结果：[../../project-real/RESULTS.json](../../project-real/RESULTS.json)
- 离线交互报告：[../../project-real/experiment-report.html](../../project-real/experiment-report.html)
- 局限与禁止宣传清单：[../../project-real/LIMITATIONS.md](../../project-real/LIMITATIONS.md)

## 审计层级模型（五层）

L1 需求与冻结约束 / L2 AI 声明与披露 / L3 冻结 Doctor 机器输出 / L4 官方客户端+磁盘+独立测量 / L5 原裁决+独立复核+勘误裁决。机器判定（L3）与综合裁决（L5）**分层呈现**，不混淆。

---

*本目录随 CC1（`competition-candidate-1` / `competition-rc1`）公开发行；可靠性新核心已通过独立验收并合入，新旧对照见 [RELIABILITY_COMPARISON.md](RELIABILITY_COMPARISON.md)；V2.1 冻结原始实验不改动。*
