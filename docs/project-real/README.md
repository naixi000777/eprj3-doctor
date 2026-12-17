# Project REAL · 内部研究展示（非全量可复现，不是当前版本验收）

> **证据定位（整改后）：** Project REAL 是作者在第三方开源板上做的有限隔离预实验及整理的 V2.1 研究展示包，**定位为内部研究，不是第三方可全量复现的原始证据包，不构成 0.2.0 修复候选的最终验收**。公开的是加工后的报告、摘要和索引；冻结规格/基线、十份交付、原始 runs/workspaces、官方原始回执未公开或仅内部留存。记录时 0.2.0 本地离线验证通过不改变 REAL 的证据等级；正式最终 JSON 待产出。现行统一口径见[发布与证据状态](../RELEASE_STATUS.md)。

## 这是什么

- **3 块第三方开源板**：GPS 记录器、STM32 小键盘、ESP32-S3 开发板；作者按其研究设定提出 6 条改版需求（T01–T06），记录 10 次工程交付（6 首轮 + 4 A/B 复核）。修改 Agent 记录为独立子代理（Qwen4-Max，经 teleagent-proxy；精确模型快照未独立核验），以官方 CLI Skill 为主，部分修复含磁盘记录级编辑，不笼统称全部官方 API 操作。
- 历史冻结 Doctor 为 RC3 `0270307…`；项目方称由冻结版断言验收并辅以官方客户端回读、磁盘解析/测量交叉核对。这是有限隔离预实验，共享文件系统/EDA 客户端，**非双盲、非严格随机对照、无统计显著性**；小样本不外推，未打样/未上电，文件级验证不等于实物验证。
- 新核心对照不是 V2.1 原始 AI 实验：原始实验数据保持冻结，不重跑 AI 实验；新核心内部复跑记录与当前主线分开。

## 内部研究数字（作者加工摘要，自洽不等于第三方独立验证）

| 指标 | 内部研究记录 | 证据边界 |
|---|---|---|
| 第三方工程 / 需求 / 交付 | 3 / 6 / 10 | 作者实验设定与记录；原始交付副本/规格未公开 |
| 冻结 RC3 首轮断言 | 85 = 65 PASS + 15 FAIL + 5 INCONCLUSIVE | 公开加工 `RESULTS.json` 可按其文档复算内部计数，不能据本仓库重跑原始实验确认 |
| 冻结 RC3 十次严格整体 | 均 FAIL | 机器结果与人工综合裁决分层；多数失败来源经作者审计归为工具伪影/取值路径局限，并保留真实 DRC/身份冲突 |
| 作者内部新核心重跑摘要 | 首轮 75 PASS / 8 FAIL / 2 INCONCLUSIVE；十次 8 FAIL + 2 INCONCLUSIVE | 来源内部 `<R3_ACCEPTANCE>/summary.json`，**正式最终 JSON 尚未产出**；之后 main 核心又继续修改，不是当前版最终独立验收 |

**机器整体 FAIL ≠ AI 核心目标必失败，也不等于第三方认证。** 作者审计认为主要来源是旧核心工具伪影（TD-001~006）与取值路径局限，叠加 T02/T05 真实官方 DRC/Netlist 风险及 T03/T06 跨来源身份冲突；逐任务是作者整理裁决，详见 [CASE_STUDIES.md](CASE_STUDIES.md) 与 [RESULTS.json](RESULTS.json)（加工审计件）。TD-007 是实验后人为构造的采购漏报反例，单列为产品质量回归，不计自然 AI 错误率。

## T03 / T06：按公开材料可达到的证据强度

- V2.1 的 ERRATA/RESULTS/AUDIT_REPORT 等加工文本称：**T06** 原始完成报告第 35–38 行较完整、准确披露 Device/DeviceName.uuid 仍指向旧 1k 器件、PCB Protel2 PARTTYPE 仍旧型号及 R13 共享风险；**T03** 原始报告第 47 行披露了旧 `DeviceName` 内部链接残留（importChanges 返回 false、画布回退只改采购字段），但**未显式点名 Protel2 PARTTYPE 后果，完成声明仍标 success、框定不影响采购正确性**。引文指向内部 `workspaces/R03-T03/final-report.md` 与 `workspaces/R06-T06/final-report.md`，**原始文档与 workspaces 不在公开加工包**。
- 因而：可核的是公开审计文本与结果字段对披露的**加工引用**，不是第三方逐字核验原始报告；不把 T03 与 T06写成同等完整、准确的 PARTTYPE 主动披露，也不据此断言 AI 隐瞒/完全未发现。T03/T06 的局部绑定修复后官方回读一致只是局部来源一致，**不等于整份工程严格验收 PASS**。
- 作者研究的主要发现是跨来源身份分歧：常规显示属性/采购 BOM 已是新值，但底层绑定/官方网表 PARTTYPE 可能仍旧；Doctor 的定位是工程数据一致性风险，后续真实采购/电路影响仅部分验证，不宣传「必然采购错误/已发生损失」。

## 独立复现边界

- **不可全量复现**：冻结验收规格/基线（原始 `private-evaluation/`）、十份工程交付副本、原始 runs/workspaces、官方 native/netcompare/control-order 原始回执均未随公开展示包分发；完整 Agent 调度、部分初始提示词（R06-T06A/B 缺）和精确耗时/调用数不可核验。第三方按 [REPRODUCE.md](REPRODUCE.md) 的来源/revision 方法只能取得工具/部分外部输入或复跑方法，不能重现完整 85 条结果或独立认证十次交付，不称「开箱/全量可复现」。
- **可独立做的最小核对**：离线打开公开 HTML/自行复算加工 JSON 的算术、校验公开文件哈希；在本地对仓库内三个最小受控 fixture 案例执行 Doctor。后者与 REAL 十次实验分开，不替代缺失原始材料。
- 详细边界/缺失项见 [LIMITATIONS.md](LIMITATIONS.md)；HTML 可离线浏览，不表示原始 runs 可核。

## V2.1 公开材料与哈希（历史附件身份）

- `Project-REAL-Evidence-v2.1.zip` 曾随历史 `competition-rc1` Pre-release 提供，旧记录为 32 文件、SHA256 `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137`；本次未重新打包/替换/发布该件，不宣称其中包含原始 runs。公开包内 `PUBLICATION_CHECKLIST.md` 等旧文字若仍写“独立验收通过/已完成”，按本页内部研究口径读，本次不能修改已发布 ZIP。
- 本目录 [experiment-report.html](experiment-report.html) 是作者公开 HTML 的离线报告副本；核对结果为**换行归一（CRLF→LF）后内容相同**，原始字节因换行不同而非逐字节一致（仓库版 50,076 B、旧公开包版 50,199 B），不再写「字节级副本」。不改变数据或语义；是否由浏览器重验以实际报告为准，本次未重做浏览器级独立认证。
- V2.1 审计称原始实验证据 10216 文件前后哈希一致/由独立验收重跑吻合；原始清单、运行日志和回执未在公开包，本仓库无法重算这些主张，只作作者记录披露，不写成第三方已核事实。

## 导航

| 文件 | 内容 |
|---|---|
| [CASE_STUDIES.md](CASE_STUDIES.md) | 作者逐任务研究整理（加工结果与内部审计裁决，不是当前版新验收） |
| [RESULTS.json](RESULTS.json) | 加工后的机器/审计算术对应（内部计数自洽，不代替原始日志） |
| [experiment-report.html](experiment-report.html) | 离线报告副本（LF 归一后与旧包一致） |
| [REPRODUCE.md](REPRODUCE.md) | 公开可做的最小核对、来源/revision 方法与不可复现边界 |
| [LIMITATIONS.md](LIMITATIONS.md) | 证据、实验设计、单文件校验、不可核验项 |
| [SOURCES.md](SOURCES.md) | 三方工程来源、版本、许可边界 |
| [../final/evidence/](../final/evidence/README.md) | 内部对照/证据摘要（新核心列待正式最终 JSON，不标已验证） |

## 版本身份（V2.1 冻结）

| 项 | 历史研究标识 |
|---|---|
| EPRJ3 Doctor 实验核心 | 历史 RC3 commit `027030790f47238a6ea4ee0c93398bfb267fe8b6`（tag rc3），非 CC1/main 新核心 |
| easyeda-cli-skill | `0bbcd31e0903db6b4ca2db35129d8a68fea27bb0`（作者记录） |
| 嘉立创 EDA 专业版客户端 | 4.1.123.e61f456f（作者记录） |
| 修改模型 | Qwen4-Max（teleagent-proxy；精确快照未独立核验） |

*原始实验使用历史 RC3 核心。新核心内部对照见 [RELIABILITY_COMPARISON.md](../final/evidence/RELIABILITY_COMPARISON.md)：其数字只是待最终 JSON 的内部复跑摘要，不能写成 V2.1 原始实验或当前修复版已经最终独立验收。*
