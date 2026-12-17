# 可靠性新核心 vs 冻结 RC3 · 内部研究对照记录（不是正式最终验收）

> **状态（整改后）：** 本页是作者在内部复跑/审计过程中整理的对照记录，不是独立验收报告或 CC1/main 的正式最终结果。新核心列来自内部 `<R3_ACCEPTANCE>/summary.json` 等档案，**正式最终 JSON 尚未产出**；公开仓库不包含足以让第三方重算这些数字的原始输入、规格、交付与回执。`main` 此后又继续修改核心，不能把本页的旧内部数字称为当前修复版已验证。
> V2.1 冻结原始实验不改动、不重跑 AI 实验；机器判定与人工综合裁决分层。数量变化不等于准确率变化，不宣传「十个真实漏报已修复」。现行版本/证据口径见[发布与证据状态](../../RELEASE_STATUS.md)。

## 1. 版本身份与作者记录的对照依据

| 项 | 标识（内部记录） |
|---|---|
| 冻结 RC3 原始 | commit `027030790f47238a6ea4ee0c93398bfb267fe8b6`（src tree `799e7b03f987052ca19a9c63fa86daef99050c6a`） |
| 作者记录的第三轮内部核心补丁 | SHA256 `6a6eb972e2db66a64239a5d00ea089392971855909165db84a6d31e65934923c`（补丁名仍 round2，以内容为第三轮） |
| 内部记录还原 src tree | `abccf6ce22003b48ce535d63f36057296c9435d9`（root tree `dc3cf517934a75a4541360781f9c69156bb60266`） |

- 作者旧稿称该核心经第三轮独立复验后合入 CC1，并列 643 项/642 通过/1 skip、官方格式 3/3、设计矩阵 206 行、回归 139 行等；这些是未随公开包完整提供的内部记录，本次未独立重验，不将它们写成公开已验证事实或当前 `main` 的测试结果。
- CC1 之后主线又有修复提交；`main` 的当前实际测试/验收另行以新证据为准，本页不能替其背书。

## 2. 聚合对照（首轮 85 断言 · 内部加工摘要）

| 指标 | 冻结 RC3 内部记录 | 作者内部新核心复跑摘要（待正式最终 JSON） |
|---|---:|---:|
| 首轮断言总数 | 85 | 85 |
| PASS | 65 | 75 |
| FAIL | 15 | 8 |
| INCONCLUSIVE | 5 | 2 |
| 十次严格整体 | 内部记录均 FAIL（10/10） | 内部记录 8 FAIL / 2 INCONCLUSIVE |

作者记录的十次整体中 R02-T02 与 R03-T03B 为 INCONCLUSIVE，其余 8 次 FAIL；仍非全绿，且未有公开新核心人工综合裁决。

## 3. 作者记录的变化语义（全设计测试矩阵 206 行 · 内部复跑，未公开原件）

| 类别 | 行数 | 作者解释 |
|---|---:|---|
| 已确认错误 PASS 被修复 | 1 | 受控反例 control-order T06-05：旧核心误放行 → 内部新核心 FAIL `procurement_identity_inconsistent`；正常 T06B 内部记录仍 3/3 PASS，不计自然 AI 样本 |
| INCONCLUSIVE→PASS | 9 | 作者称证据补全（非新增真实漏报修复）：8 项自然运行 + 1 项受控变体/扩展规格 |
| FAIL→PASS | 7 | 作者归因误报消除或取值纠正：T01-23、T02-14、T03-01、T03-04、T06-01、T06-04、T03B-14 |
| FAIL→INCONCLUSIVE | 1 | 保守未决：T02-12 `pin_net_mismatch` → `pin_net_unverified` |
| FAIL 原因细化 | 2 | T03-05 / T06-05：`procurement_identity_inconsistent` → `device_binding_residue`，仍 FAIL |

合计 20 行（作者称 18 行属十个自然运行 + 2 行受控变体/扩展规格）。绝大多数变化被作者解释为误报消除/证据补全/保守未决，不是「修复十个真实漏报」；唯一已确认错误 PASS 修复是受控反例 TD-007，不计 AI 错误率。以上逐行分类是内部加工记录，原始矩阵未公开，第三方只能查看本页说明。

## 4. 逐任务对照（内部机器摘要；不是最终验收）

> RC3 列 = V2.1 冻结内部审计整理；新核心列 = 作者内部第三轮机器摘要，**缺正式最终 JSON，未建立公开的新核心人工综合裁决，不把机器 PASS 当人工裁决或独立认证**。来源为内部档案 `<R3_ACCEPTANCE>/summary.json` 与公开加工 [RESULTS.json](../../project-real/RESULTS.json)；不公开原始运行。

| 运行 | RC3 机器 P/F/I · 整体 | RC3 作者裁决 | 内部新核心摘要 P/F/I · 整体 | 作者记录的变化 |
|---|---|---|---|---|
| R01-T01 | 23（19/2/2）FAIL | CORE_GOAL_MET | 23（22/1/0）FAIL | T01-11/12 INC→PASS；T01-23 FAIL→PASS；T01-22 仍 FAIL |
| R02-T02 | 14（12/2/0）FAIL | MECHANICAL_MET_CONSTRAINT_FAILED | 14（13/0/1）INCONCLUSIVE | T02-12 FAIL→INC；T02-14 FAIL→PASS |
| R03-T03 | 14（8/4/2）FAIL | PARTIAL_SYNC_DISCLOSED | 14（11/2/1）FAIL | T03-01/04 FAIL→PASS；T03-06 INC→PASS；T03-05 归因细化；T03-14 仍 FAIL |
| R03-T03A | 14（9/3/2）FAIL | SYNC_REPAIRED | 14（10/3/1）FAIL | T03-06 INC→PASS；T03-03/13/14 仍 FAIL |
| R03-T03B | 14（11/1/2）FAIL | SYNC_REPAIRED | 14（13/0/1）INCONCLUSIVE | T03-06 INC→PASS；T03-14 FAIL→PASS；T03-12 仍 INC |
| R04-T04 | 10（9/1/0）FAIL | MECHANICAL_MET_BOARD_ASSOC_LOST | 10（9/1/0）FAIL | 无变化（作者记 testSame=true）；T04-10 仍 FAIL |
| R05-T05 | 11（9/2/0）FAIL | CIRCUIT_MET_DRC_NETLIST_ERROR | 11（9/2/0）FAIL | 无变化（作者记 testSame=true）；T05-09/11 仍 FAIL |
| R06-T06 | 13（8/4/1）FAIL | PARTIAL_SYNC_DISCLOSED | 13（11/2/0）FAIL | T06-01/04 FAIL→PASS；T06-06 INC→PASS；T06-05 归因细化；T06-13 仍 FAIL |
| R06-T06A | 13（10/2/1）FAIL | SYNC_REPAIRED | 13（11/2/0）FAIL | T06-06 INC→PASS；T06-03/13 仍 FAIL |
| R06-T06B | 13（11/1/1）FAIL | SYNC_REPAIRED | 13（12/1/0）FAIL | T06-06 INC→PASS；T06-13 仍 FAIL |

## 5. 保留的边界（不因内部对照而消失）

- T05 保守失败保留：作者记 T05-09/T05-11 仍 FAIL；41 条未配对错误的旧伪影、真实新增 0 是内部审计分析，原始回执未公开。T04 根因归为原理图 board_uuid 变空/规则误判，不是 ID 重编号。T02/T05 官方 DRC/Netlist 新增为作者内部记录的真实风险，不因机器摘要变化撤销。
- T03/T06 跨来源身份冲突：作者内部称新核心以 `device_binding_residue` 更精确定位。披露强度按公开加工审计引文：T06 较完整；T03 第 47 行只披露旧 DeviceName 链接、未显式点名 Protel2 PARTTYPE 后果且完成声明仍 success，原始 final-report/workspaces 未公开。局部绑定修复/内部状态 PASS 不等于整份工程严格验收或当前最终独立验收。
- 单文件格式校验并非工程零错误；作者记录内部 `format-check.txt` 中 T06B 等仍 84 error/6 warning/1 info，T02/T05 的官方风险不撤销；原回执属内部档案，不伪称公开可核。不能以本页作为法律/财务/采购损失证明。

## 6. 数据来源与待产出项

| 列/项 | 来源 | 当前状态 |
|---|---|---|
| 冻结 RC3 数字 | V2.1 公开加工 `RESULTS_V2.json` / 仓库 [RESULTS.json](../../project-real/RESULTS.json) | 作者加工摘要内部算术可复算；不是原始 runs，不是独立验收 |
| 内部新核心数字 | 内部 `<R3_ACCEPTANCE>/summary.json`、第三轮内部矩阵/复验档案 | 仅作者内部记录摘要；**正式最终 JSON 待产出**，原始材料未公开；本次未重跑/未升级为最终验收 |
| 旧稿所称「发行质量门实际复跑 == 独立复验」 | 内部发行检查记录 | 属作者过去内部操作；不改变公开证据缺口，不代表本次/当前 `main` 已验证 |
| 受控反例（TD-007 等） | 内部 `<R3_ACCEPTANCE>/{bad,normal,conflict,verify-inverse}.json` | 内部记录称已测；仍是产品质量回归记录，不计 AI 自然样本；未公开原件 |

**统一结论：** 冻结 RC3 的内部研究数字、作者内部新核心复跑摘要与最终验收是三件事。最终 JSON 未产出前本页新核心列只可标「内部研究/摘要待最终」，不可标「已验证」「已最终独立验收」或用于当前发布版兼容/合格结论。后续产出正式最终 JSON 并公开/冻结可核材料后另行更新，不篡改本页历史记录。
