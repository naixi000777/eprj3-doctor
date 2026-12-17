# Project REAL 精选证据摘要（内部研究加工件，非全量可复现）

> **证据定位（整改后）：** 本目录只是作者整理的 V2.1 加工材料/内部对照摘要，配合 [Project REAL 内部研究说明](../../project-real/README.md) 阅读。**不是第三方可全量复现的原始证据包，不是 CC1/main 的正式最终验收。** 旧 `Project-REAL-Evidence-v2.1.zip`（SHA256 `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137`）是历史公开附件身份；本次未更新该包或线上 Release。现行状态见[发布与证据状态](../../RELEASE_STATUS.md)。

| 文件 | 内容与边界 |
|---|---|
| [EVIDENCE_MATRIX.md](EVIDENCE_MATRIX.md) | 作者内部证据覆盖表（加工摘录）：列有 MISSING/PARTIAL，不表示原始 runs 或官方回执已公开；不能据“原稿存在”宣称第三方可核 |
| [AB_AUDIT_SUMMARY.md](AB_AUDIT_SUMMARY.md) | A/B 与时间证据的作者审计：起点/提示不完全对称、缺独立存档、时间证据不足；不宣传提效倍数 |
| [RELIABILITY_COMPARISON.md](RELIABILITY_COMPARISON.md) | 内部研究新旧对照：作者内部新核心摘要首轮 75/8/2、十次 8 FAIL+2 INC，**正式最终 JSON 仍待产出**，不是公开独立验收；当前 main 核心之后又修改 |

## 快速入口

- 内部研究总说明：[project-real/README.md](../../project-real/README.md)（公开包不可全量复现；T03 披露较弱、T06 较完整，原始报告未公开）。
- 逐任务加工整理：[CASE_STUDIES.md](../../project-real/CASE_STUDIES.md)；加工结果：[RESULTS.json](../../project-real/RESULTS.json)；离线报告：[experiment-report.html](../../project-real/experiment-report.html)（与旧包 HTML 换行归一后内容相同）。
- 局限/禁止超证据宣传：[LIMITATIONS.md](../../project-real/LIMITATIONS.md)；来源与许可：[SOURCES.md](../../project-real/SOURCES.md)、[第三方来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)。

## 层级与可核范围

内部审计用 L1 需求/冻结约束、L2 AI 声明、L3 历史 RC3 机器输出、L4 官方/磁盘/测量、L5 复核勘误分层；这些层级区分的是作者加工记录的来源，不使它们成为独立认证。公开材料可离线浏览、可复算加工 JSON 的内部算术、可核公开文件哈希；缺冻结规格/基线、十份交付、原始 runs/workspaces/回执，不能重做十次实验或最终新核心验收。仓库内三个最小受控 fixture 案例可独立复跑，与 REAL 十次实验分开。

*本目录为历史 CC1 资料的现行标注页；V2.1 原始处理材料未被本次改写，旧 ZIP 内若残留过强表述以本页/当前状态为准。*
