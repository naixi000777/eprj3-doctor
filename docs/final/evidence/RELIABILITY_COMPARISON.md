# 可靠性新核心 vs 冻结 RC3 · 正式新旧对照

> **状态：批准新核心已经独立技术复验批准并合入整合树。** 本页为正式新旧对照。
> **V2.1 冻结原始实验绝不改动、不重跑 AI 实验**；冻结 RC3 列锚定 V2.1 审计。机器判定与人工裁决**分层保持**。
> 通过数量变化 **≠** 精确准确率变化；**不得宣传"十个真实漏报已修复"**。

## 1. 版本身份与批准依据

| 项 | 标识 |
|---|---|
| 冻结 RC3 原始 | commit `027030790f47238a6ea4ee0c93398bfb267fe8b6`（src tree `799e7b03f987052ca19a9c63fa86daef99050c6a`） |
| 批准新核心（第三轮）补丁 SHA256 | `6a6eb972e2db66a64239a5d00ea089392971855909165db84a6d31e65934923c` |
| 批准新核心还原 src tree | `abccf6ce22003b48ce535d63f36057296c9435d9`（root tree `dc3cf517934a75a4541360781f9c69156bb60266`） |

- 补丁文件名仍为 round2，**实际内容为第三轮**；以 SHA256 为唯一识别依据。
- 合入依据：**独立技术复验批准后**（第三方独立技术评审第三轮最终实际复验通过）合入整合树；不以核心自测替代独立验收。
- 独立复验关键结果：测试 **643 项 / 642 通过 / 1 平台 skip / 0 失败 0 错误**；官方格式集成 **3/3**；设计测试矩阵 **206 行一致**；回归矩阵 **139 行一致**；外部完整信任绑定通过（替换合法基线/删摘要/重算摘要/降级 schema 均被阻断）；MCP 真实 stdio 正常绑定 PASS、错误绑定 ERROR；交付 wheel Python 模块与批准源码一致。

## 2. 聚合对照（首轮 85 断言 · 机器判定）

| 指标 | 冻结 RC3 原始 | 批准新核心（第三轮） |
|---|---|---|
| 首轮断言总数 | 85 | 85 |
| PASS | 65 | 75 |
| FAIL | 15 | 8 |
| INCONCLUSIVE | 5 | 2 |
| 十次严格整体 | **均 FAIL（10/10）** | **8 FAIL / 2 INCONCLUSIVE** |

新核心十次整体中 R02-T02 与 R03-T03B 为 INCONCLUSIVE（保守未决），其余 8 次 FAIL。**机器整体判定仍非全绿**；人工综合裁决分层保持（见 §4）。

## 3. 变化语义分类（全设计测试矩阵 206 行 · 第三轮独立复验）

| 类别 | 行数 | 语义 | 代表 |
|---|---|---|---|
| 已确认错误 PASS 被修复 | 1 | **产品质量回归修复**（受控反例，不计自然 AI 样本） | control-order T06-05：RC3 误放行 → 新核心 FAIL `procurement_identity_inconsistent`；正常 T06B 仍 3/3 PASS 不误伤 |
| INCONCLUSIVE→PASS | 9 | **证据补全**（非新增真实漏报修复） | 8 项在十个自然运行（T01-11/12、T03-06×3、T06-06×3），1 项在受控变体/扩展规格 |
| FAIL→PASS | 7 | **误报消除或取值纠正** | T01-23、T02-14、T03-01、T03-04、T06-01、T06-04、T03B-14 |
| FAIL→INCONCLUSIVE | 1 | **保守未决**（缺证据不强行通过） | T02-12：`pin_net_mismatch` → `pin_net_unverified` |
| FAIL 原因细化 | 2 | 仍 FAIL，定位更精确 | T03-05 / T06-05：`procurement_identity_inconsistent` → `device_binding_residue` |

合计 **20 行**（18 行属十个自然运行 + 2 行属受控变体/扩展规格）。**绝大多数变化是误报消除、证据补全与保守未决，而非"修复十个真实漏报"**；唯一已确认错误 PASS 修复是受控反例 control-order T06-05（产品质量回归，不计 AI 错误率）。

## 4. 逐任务对照表（机器判定分层；RC3 人工裁决保留 V2.1）

> RC3 列 = 冻结原始机器结果 + V2.1 人工审计裁决；新核心列 = 第三轮机器判定（**尚未建立新核心人工综合裁决，不以机器 PASS 等同人工裁决**）。
> 证据指引：RC3 列见 [../../project-real/RESULTS.json](../../project-real/RESULTS.json)；新核心列见 `<R3_ACCEPTANCE>/summary.json#<运行>`（`<R3_ACCEPTANCE>` = 第三轮独立技术复验证据目录，内部档案）。

| 运行 | RC3 机器 P/F/I · 整体 | RC3 审计裁决 | 新核心机器 P/F/I · 整体 | 变化类别（逐条） |
|---|---|---|---|---|
| R01-T01 | 23（19/2/2）FAIL | CORE_GOAL_MET | 23（22/1/0）FAIL | T01-11/12 INC→PASS（证据补全）；T01-23 FAIL→PASS（误报消除）；T01-22 仍 FAIL |
| R02-T02 | 14（12/2/0）FAIL | MECHANICAL_MET_CONSTRAINT_FAILED | 14（13/0/1）**INCONCLUSIVE** | T02-12 FAIL→INC（保守未决）；T02-14 FAIL→PASS（误报消除） |
| R03-T03 | 14（8/4/2）FAIL | PARTIAL_SYNC_DISCLOSED | 14（11/2/1）FAIL | T03-01/04 FAIL→PASS（取值纠正）；T03-06 INC→PASS；T03-05 FAIL 原因细化→device_binding_residue；T03-14 仍 FAIL |
| R03-T03A | 14（9/3/2）FAIL | SYNC_REPAIRED | 14（10/3/1）FAIL | T03-06 INC→PASS；T03-03/13/14 仍 FAIL |
| R03-T03B | 14（11/1/2）FAIL | SYNC_REPAIRED | 14（13/0/1）**INCONCLUSIVE** | T03-06 INC→PASS；T03-14 FAIL→PASS；T03-12 仍 INC |
| R04-T04 | 10（9/1/0）FAIL | MECHANICAL_MET_BOARD_ASSOC_LOST | 10（9/1/0）FAIL | **无变化**（testSame=true）；T04-10 仍 FAIL |
| R05-T05 | 11（9/2/0）FAIL | CIRCUIT_MET_DRC_NETLIST_ERROR | 11（9/2/0）FAIL | **无变化**（testSame=true）；T05-09/11 仍 FAIL（保守失败保留） |
| R06-T06 | 13（8/4/1）FAIL | PARTIAL_SYNC_DISCLOSED | 13（11/2/0）FAIL | T06-01/04 FAIL→PASS（取值纠正）；T06-06 INC→PASS；T06-05 FAIL 原因细化→device_binding_residue；T06-13 仍 FAIL |
| R06-T06A | 13（10/2/1）FAIL | SYNC_REPAIRED | 13（11/2/0）FAIL | T06-06 INC→PASS；T06-03/13 仍 FAIL |
| R06-T06B | 13（11/1/1）FAIL | SYNC_REPAIRED | 13（12/1/0）FAIL | T06-06 INC→PASS；T06-13 仍 FAIL |

## 5. 保留的已知局限（新核心未消除，如实）

- **T05 保守失败保留**：T05-09/T05-11 仍 FAIL（testSame=true）。41 条未配对错误为**既有伪影**（31 个 U8 未分配网络焊盘 + 2 个单端网络 U0RXD/U0TXD + 8 个 E004），U8 焊盘编号集合前后一致，**真实新增 0**；不是 LED3/R20 的 E001。**二级身份匹配不立项**（不扩建）。
- **T04 板关联丢失非 ID 重编号**归因保持（T04-10 仍 FAIL，testSame=true）；根因为原理图 board_uuid 变空 + 规则误判整板缺件。
- **T02/T05 官方 DRC 新增如实**：T02 新增 Clearance Error（R8_1↔J2_4，2.1mil<6mil）、T05 新增 Netlist Error 的真实官方事实**不因机器判定变化而撤销**；人工裁决层 MECHANICAL_MET_CONSTRAINT_FAILED / CIRCUIT_MET_DRC_NETLIST_ERROR 保持。
- **T03/T06 跨来源身份冲突**：新核心以 `device_binding_residue` 更精确定位（T03-05/T06-05 仍 FAIL）；首轮 PARTIAL_SYNC_DISCLOSED（BOM/属性新、底层绑定/PARTTYPE 旧）事实保持。
- **单文件校验边界**（官方格式工具实际 T06B 及冲突 PCB 84 error/6 warning、多板 PCB2 前后 6 error）保持，见 [../../project-real/LIMITATIONS.md](../../project-real/LIMITATIONS.md) §2；不得称零错误。
- **TD-007 受控反例不计 AI 样本**；新核心对其修复属产品质量回归（§3）。

## 6. 数据来源与交叉核对状态

| 列 | 来源 | 交叉核对 |
|---|---|---|
| 冻结 RC3 | V2.1 审计（公开证据包 `Project-REAL-Evidence-v2.1.zip` 内 `RESULTS_V2.json`）+ 本仓库 [RESULTS.json](../../project-real/RESULTS.json) | 发行质量门已实际重算核对：首轮 85/65/15/5、十运行 139/106/22/11，10 运行 0 问题 |
| 批准新核心 | `<R3_ACCEPTANCE>/summary.json`（第三轮实际独立复验）；矩阵 206/139 行一致、首轮 75/8/2 | 发行质量门新核心实际回归（安装态 wheel 含批准核心）已逐运行交叉核对：**实际复跑 == 独立复验 == 本表新核心列**（10 行 counts/整体/非PASS签名一致，首轮 75/8/2、8FAIL/2INC，0 出入）；正式最终 JSON 待产出，如有出入以实际复跑为准并如实标注 |
| 受控变体 | `<R3_ACCEPTANCE>/{bad,normal,conflict,verify-inverse}.json` + `cases.log` | control-order T06-05 修复、正常 T06B 3/3 不误伤、conflict/inverse 方向均测；发行质量门实际反例复跑一致（conflict/wrong-board/multi-drop FAIL、信任锚 ok PASS/edit FAIL/swap·downgrade·rehash ERROR、legacy INCONCLUSIVE、inverse 4/4 PASS、emptySP INCONCLUSIVE） |

## 7. 对照纪律

1. V2.1 冻结原始实验绝不改动、不重跑 AI 实验；冻结 RC3 列与 V2.1 审计一致。
2. 每个状态翻转写明理由；保留全部原始失败/未决记录；不追求十组全通过。
3. 受控反例（TD-007 及后续构造件）不计入 AI 错误率/A/B/首轮统计。
4. 不得调整冻结规格、关闭检查或重算旧信任锚来获取通过；旧基线缺字段判未决并提示迁移。
5. 通过数量变化 ≠ 精确准确率变化；不得宣传"十个真实漏报已修复"；机器判定与人工裁决分层。

---

*相关：[../../project-real/CASE_STUDIES.md](../../project-real/CASE_STUDIES.md)（冻结原始逐任务）、[../../project-real/LIMITATIONS.md](../../project-real/LIMITATIONS.md)（缺陷与边界）、[AB_AUDIT_SUMMARY.md](AB_AUDIT_SUMMARY.md)、[EVIDENCE_MATRIX.md](EVIDENCE_MATRIX.md)。*
