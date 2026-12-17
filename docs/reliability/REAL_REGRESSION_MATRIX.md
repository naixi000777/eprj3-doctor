# Project REAL 内部研究回归对照矩阵（作者内部记录，非当前版验收）

> **证据定位（整改后）：** 本页只是作者整理的研究/内部复跑记录，不是第三方可全量复现的公开验收；矩阵原始逐次 JSON 在外部内部档案、未公开。文中新核心数字属内部摘要，**正式最终 JSON 待产出**，且当前 `main` 核心之后又改动，不能标「已验证/已最终独立验收」。Project REAL 定位内部研究展示、不可全量复现，T03/T06 披露仅按公开加工审计引文强度。现行口径见[发布与证据状态](../RELEASE_STATUS.md)与[内部研究说明](../project-real/README.md)。

冻结 RC3 `0270307`（src `799e7b0`）vs `reliability-hardening`。机器可读数据见
机器可读矩阵数据（206 test 行 + 139 regression 行，
regression 与 test 判定一致）不在公开仓库分发；本页保留可读对照。原始逐次 JSON 在外部证据目录 `rel-matrix/raw/<run>/<rc3|new>/`。

运行集：3 原始工程负对照（P01/P02/P03）+ 10 次交付（R01-T01…R06-T06B）+ 受控反例 control-order
+ 正常对照 R06-T06B-subset + P03-original-T06 负对照。规格预注册意图未改；输入树哈希运行前后一致。

> 本项目追求**正确结论**，不追求全绿。修复后多数任务整体仍 FAIL/INCONCLUSIVE，理由合理、证据正确。

## 一、整体判定对照（test --strict）

| run | RC3 (pass/fail/inc) | 新版 (pass/fail/inc) | RC3→新 | 剩余 FAIL/INC 的真实原因 |
|---|---|---|---|---|
| R01-T01 | 19/2/2 | 22/1/0 | FAIL→FAIL | T01-22 默认 object_id 删除语义（换件 id 变；semantic 可选） |
| R02-T02 | 12/2/0 | 13/0/1 | FAIL→INC | T02-12 引脚网络证据不足（0 确证）；官方 DRC 间距违规属 TD-005 边界 |
| R03-T03 | 8/4/2 | 11/2/1 | FAIL→FAIL | T03-05 器件绑定残留；T03-14 板关联丢失风险；T03-12 曲线板框 |
| R03-T03A | 9/3/2 | 10/3/1 | FAIL→FAIL | T03-03 封装 UUID 变；T03-13 默认删除语义；T03-14 板关联风险 |
| R03-T03B | 11/1/2 | 13/0/1 | FAIL→INC | T03-12 曲线板框 INCONCLUSIVE |
| R04-T04 | 9/1/0 | 9/1/0 | FAIL→FAIL | T04-10 板关联丢失真实风险（新增 48→1） |
| R05-T05 | 9/2/0 | 9/2/0 | FAIL→FAIL | T05-09 默认删除语义；T05-11 真实新增（62→41） |
| R06-T06 | 8/4/1 | 11/2/0 | FAIL→FAIL | T06-05 器件绑定残留；T06-13 板关联丢失风险 |
| R06-T06A | 10/2/1 | 11/2/0 | FAIL→FAIL | T06-03 封装 UUID 变；T06-13 板关联风险 |
| R06-T06B | 11/1/1 | 12/1/0 | FAIL→FAIL | T06-13 板关联丢失风险（采购已正确修复） |

## 二、逐条判定翻转与原因（test 侧，20 条状态/理由变化）

> **分类口径（第二轮 P1-1 修订）**：20 条 = 1 PASS→FAIL + 9 INCONCLUSIVE→PASS + 7 FAIL→PASS
> + 2 FAIL→FAIL（原因改善）+ 1 FAIL→INCONCLUSIVE。**仅 1 条是真实采购漏报修复（control-order）**；
> 9 条 INCONCLUSIVE→PASS 属「未决转通过（证据补全）」，不宣传为漏报修复。

### 真实漏报修复（1）
- **control-order T06-05** `procurement_identity_consistent` **PASS→FAIL**（procurement_identity_inconsistent）。
  受控反例：PCB R12 内嵌 Supplier Part C23162→C21190（独立 ATTR 缺失），官方 BOM 实为 C21190（1kΩ）。
  RC3 错误 PASS，新版明确识别 sch C23162 ≠ pcb 实例 C21190。**核心 P0 修复成立。**

### 未决转通过·证据补全（9，非漏报修复）
- **T01-11/12、T03-06、T03A-06、T03B-06、T06-06、T06A-06、T06B-06、P03-original-T06 T06-06**
  `procurement_spec_matches_design` **INCONCLUSIVE→PASS**（no_trusted_source_for_supplier→procurement_spec_matches_design）。
  TD-003：物料规格断言改用与身份断言一致的多来源解析，器件级采购身份证据补全后可核实。
  采购身份本已正确（器件级），原断言未读取该来源致未决；属「未决→通过」，非新增漏报修复。

### 真实误报消除（7）
- **T01-23、T02-14、T03B-14** `no_new_findings` **FAIL→PASS**。TD-001：文件路径大小写归一后既有问题命中基线（T01/T02 各 133 伪新增→0；T03B 6→0）。
- **T03-01、T06-01** `component_value_equals` **FAIL→PASS**（value_mismatch→value_equal）。TD-007：实例标称值按官方 BOM 读取（独立 ATTR 缺失时取内嵌），确为 4.7kΩ。
- **T03-04、T06-04** `sch_pcb_value_consistent` **FAIL→PASS**。TD-007：原理图与 PCB 实例有效值一致（均 4.7kΩ）。绑定残留另由采购身份断言保留。

### 证据不足改为 INCONCLUSIVE（1）
- **T02-12** `pin_net_consistency` **FAIL→INCONCLUSIVE**（pin_net_mismatch→pin_net_unverified）。TD-004：J2 四脚均 no_net_source、mismatch_count=0，不得判确认接错。

### 语义细化·冲突保留（2）
- **T03-05、T06-05** `procurement_identity_consistent` **FAIL→FAIL**（procurement_identity_inconsistent→device_binding_residue）。
  TD-007：实例采购身份跨文档已一致，但固定采购身份器件库绑定仍残留旧件（官方 PARTTYPE 仍旧）→ 真实绑定冲突**保留**，判定仍 FAIL。

## 三、状态未变但证据显著变化（关键 nuanced 行）

| run / 断言 | 变化 | 解释 |
|---|---|---|
| T04-10 / T03-14 / T03A-14 / T06-13 / T06A-13 / T06B-13 `no_new_findings` | 新增 48/63→**1** | 45 项整板伪缺件消除；保留 1 项 `E005:board_association_unknown:<board>`（原理图板关联丢失的真实风险，单列可追溯）。整体仍 FAIL 合理。 |
| T05-11 `no_new_findings` | 新增 62→**41** | TD-001 消除 21 项路径伪影。剩余 41 条经独立对象身份复核**全部为既有问题伪影，真实新增 0**：31 U8 未分配焊盘（焊盘编号/几何/网络集合两侧一致，仅组件 atom id 重编号）+ 2 单端网 U0RXD/U0TXD + 8 E004 PWR_3V3（走线 id 重编号/保存拆段/端点归一，铜皮并集与线宽不变）。**非 LED3/R20 新增 E001**。当前匹配键对对象 id 形式身份无效（TD-001/TD-006 同源指纹局限）→ 保守 FAIL（不冒充 PASS）。证据：t05-identity-analysis.md。 |
| T01-22 / T05-09 / T03A-13 `no_unexpected_deletions` | FAIL→FAIL | 默认 `identity_mode=object_id` 物理 id 恒定语义保持（向后兼容）；显式 `semantic` 模式可识别合法换件/重编号（见回归测试）。冻结规格未启用 semantic，不改其预注册意图。 |

## 四、check 侧 E005 对照（TD-006）

| run | RC3 | 新版 |
|---|---|---|
| R04-T04 | extra_in_pcb 45 | board_association_unknown 1 + extra 3 + missing 3（历史 6 保留 + 关联诊断） |
| R03-T03A | extra_in_pcb 45 | 同上 |
| R03-T03B | extra 3 + missing 3 | 不变（板关联确定，无丢失） |
| R06-T06 | extra_in_pcb 45 | board_association_unknown 1（工程级位号集合一致，无真实缺件） |

## 五、特别要求核验

- ✅ T03/T06 底层旧器件绑定风险**未消失**（T03-05/T06-05 仍 FAIL，device_binding_residue）。
- ✅ T03-A/B、T06-A/B 采购修复正确反映（T03-05/T06-05 PASS，无残留误报）。
- ✅ T02 官方间距违规**未被描述为完整制造通过**（TD-005 覆盖诊断显式声明 pad-pad 不覆盖；T02-12 INCONCLUSIVE）。
- ✅ T04 板关联丢失**保留真实提示**（board_association_unknown 单列）。
- ✅ T05 真实新增对象（LED3/R20）与授权移除 R18 单独识别（semantic 模式测试覆盖；真实新增 finding 保留）。
- ✅ 新采购错误反例 control-order **不得 PASS**（T06-05 FAIL）。
- ✅ 正常 T06B **未被误伤**（subset 3/3 PASS，R13 保持 1kΩ）。

## 六、复现命令

```
# 外部证据目录（含冻结 RC3 src 与原始工程路径配置）
python rel-matrix/run_matrix.py --side rc3   # 冻结侧（写一次即冻结）
python rel-matrix/run_matrix.py --side new   # 新版侧
python rel-matrix/annotate_matrix.py         # 逐条审定分类，生成本目录 JSON
```
