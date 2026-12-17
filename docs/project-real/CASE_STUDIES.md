# Project REAL 案例研究 · T01–T06 逐任务

> **证据定位：内部研究展示，不可全量复现，不是当前修复版验收。** 下列数字与裁决是作者整理的 V2.1 加工记录；旧资料所称「独立技术复验通过」仅作历史项目方表述，完整原件/原始 runs 未公开，本次没有独立重验。机器判定（历史 RC3 `test --strict` 记录）与作者综合裁决分开呈现，不把旧数字套到当前 `main`。统一口径见[发布与证据状态](../RELEASE_STATUS.md)。
> 逐断言状态与来源文件指引见 [RESULTS.json](RESULTS.json)；交互版见 [experiment-report.html](experiment-report.html)；复现方法见 [REPRODUCE.md](REPRODUCE.md)。

## 裁决标签对照

| 标签 | 含义 |
|---|---|
| CORE_GOAL_MET | 核心目标达成 |
| MECHANICAL_MET_CONSTRAINT_FAILED | 机械目标达成 / 制造约束未通过 |
| PARTIAL_SYNC_DISCLOSED | 部分同步 · AI 已主动披露残留 |
| MECHANICAL_MET_BOARD_ASSOC_LOST | 机械目标达成 / 原理图板关联丢失（单列） |
| CIRCUIT_MET_DRC_NETLIST_ERROR | 电路目标达成 / 官方 DRC Netlist Error |
| SYNC_REPAIRED | 底层身份同步已修复（官方 PARTTYPE 与 BOM 一致） |

## 十次运行 · 机器结果总表

| 运行 | 组别 | 断言 | PASS | FAIL | INCONCLUSIVE | 严格整体 | 审计裁决 |
|---|---|---|---|---|---|---|---|
| R01-T01 | 首轮 | 23 | 19 | 2 | 2 | FAIL | CORE_GOAL_MET |
| R02-T02 | 首轮 | 14 | 12 | 2 | 0 | FAIL | MECHANICAL_MET_CONSTRAINT_FAILED |
| R03-T03 | 首轮 | 14 | 8 | 4 | 2 | FAIL | PARTIAL_SYNC_DISCLOSED |
| R03-T03A | A 复核 | 14 | 9 | 3 | 2 | FAIL | SYNC_REPAIRED |
| R03-T03B | B 复核 | 14 | 11 | 1 | 2 | FAIL | SYNC_REPAIRED |
| R04-T04 | 首轮 | 10 | 9 | 1 | 0 | FAIL | MECHANICAL_MET_BOARD_ASSOC_LOST |
| R05-T05 | 首轮 | 11 | 9 | 2 | 0 | FAIL | CIRCUIT_MET_DRC_NETLIST_ERROR |
| R06-T06 | 首轮 | 13 | 8 | 4 | 1 | FAIL | PARTIAL_SYNC_DISCLOSED |
| R06-T06A | A 复核 | 13 | 10 | 2 | 1 | FAIL | SYNC_REPAIRED |
| R06-T06B | B 复核 | 13 | 11 | 1 | 1 | FAIL | SYNC_REPAIRED |
| **首轮合计** | | **85** | **65** | **15** | **5** | **均 FAIL** | |

十次严格整体均 FAIL（含四份修复交付）。机器 FAIL 的主要来源经审计为工具伪影（TD-001 文件名大小写、TD-002 id 判删、TD-004 引脚未决判 mismatch、TD-006 板归属丢失致 E005 激增）与取值路径局限（TD-003），叠加真实官方 DRC 新增与真实跨来源冲突。

---

## T01 · GPS 记录器 OLED I2C 上拉改值（P01，L1）

**需求**：R8/R9 由 4.7kΩ 改 2.2kΩ（0603），采购同步；同值邻居 R2/R3 及其余器件不动；封装/位置/网络不变，无删除、无新增错误。

**实际交付**：官方 PCB BOM 回读 R8/R9 = 2.2kΩ / C4190 / 0603WAF2201T5E；R2/R3 仍 4.7kΩ；位置/封装/焊盘网络保持；官方 DRC 0→0，飞线 0。AI 如实披露系统库 replace 被符号几何容差拒绝、改用工程库器件 create+replace 等过程限制。

**断言结果**：23 = 19 PASS / 2 FAIL / 2 INCONCLUSIVE。
- FAIL：T01-22「无非预期删除」——replace 换绑导致 object_id 变化、器件仍在（TD-002 假阳性）；T01-23「无新增 error」——133 条文件名大小写归一差异，忽略大小写后全匹配基线（TD-001 假阳性）。
- INCONCLUSIVE：T01-11/12「采购物料权威规格匹配」——实例 supplier 字段为空、器件级采购 C4190 正确（TD-003 取值路径局限）。

**关键发现**：正向完成案例。改值、同值邻居保护、采购同步全部达成，官方 DRC 无新增；机器整体 FAIL 的 4 项经核实均为工具伪影/局限，非真实违规。

**勘误要点**：E01——机器整体判定与综合裁决分层，撤销"Doctor 自动 4/2 分类"读法。

---

## T02 · GPS 记录器 OLED 座精确平移（P01，L2）

**需求**：OLED 座 J2 沿 +X 平移 2.0mm（±0.05），保持连接；SW2/SW3/M1/ANT1/U4/板框不动；**不得新增错误**（初始提示与任务标准均冻结此约束）。

**实际交付**：独立测量 J2 dx=2.000001mm、dy=0；受保护件零移动；飞线 0；走线 737→744。但官方 DRC **0→1 Clearance Error**（SMD Pad to TH Pad：R8_1(3.3V_SW) ↔ J2_4(OLED_SDA)，2.1mil < ≥6mil，Top Layer）。AI 主动披露该焊盘间距为约束内几何必然，未改规则掩盖。

**断言结果**：14 = 12 PASS / 2 FAIL / 0 INCONCLUSIVE。
- FAIL：T02-12「J2 引脚网络一致性」——4 脚 no_net_source、0 确认不符仍判 mismatch（TD-004 假阳性，应判未决）；T02-14「无新增 error」——133 条文件名大小写（TD-001）。
- 真实新增制造约束违规由**官方 DRC** 检出：Doctor E006 仅覆盖 LINE↔LINE，未覆盖焊盘-焊盘间距（TD-005 已声明覆盖缺口）。

**关键发现**：**机械目标达成 ≠ 制造约束通过**。Doctor 离线 DFM 与官方 DRC 互补；投板前完整 DRC 以官方客户端为准。不能据此证明布局无解（未穷尽设计空间），也不得事后删除原始约束。

**勘误要点**：E05——撤销无条件 VERIFIED_PASS，拆分为"机械达成 / 制造约束未通过"；保留 AI 主动披露记录。

---

## T03 · STM32 小键盘 LED 限流改值（P02，L1）★ 旗舰案例

**需求**：LED1 限流电阻 R12 由 1kΩ 改 4.7kΩ（0402），采购同步；R13 及其余不动；封装/位置/网络不变，无删除、无新增错误。

**实际交付**：原理图 R12=4.7kΩ；官方 PCB BOM = **4.7kΩ / C25900 / 0402WGF4701TCE（正确）**；但同一工程官方 Protel2 网表 **PARTTYPE = 0402WGF1001TCE（旧 1kΩ 型号）**。直接解析 raw pcb3.epcb2 核实：`COMPONENT.body.attrs` 已新值，独立 `ATTR[Device]`=6e573133（旧器件）、`DeviceName.name`=0402WGF1001TCE（旧）。官方 DRC Connection Error 4（既有），飞线 0。
AI 在完成报告**第 47 行主动披露** PCB 器件库内部链接（DeviceName）仍指向原 1kΩ 器件、importChanges 返回 false；第 48 行披露 sch/pcb 封装 uuid 差异（同 0402）。完成声明仍标 success，未显式点名 PARTTYPE 后果——披露程度弱于 T06，但**并非完全遗漏**。

**断言结果**：14 = 8 PASS / 4 FAIL / 2 INCONCLUSIVE。
- FAIL：T03-01「R12 标称值(sch+pcb)」、T03-04「跨文档值一致」、T03-05「采购身份 sch==pcb」——后两者**准确提示需检查 Device 绑定/库关联位置**（真实跨来源身份冲突）；T03-14「无新增 error」——其中 42 条 E005 为原理图板归属丢失引发的整板缺件误判（TD-006）。
- INCONCLUSIVE：T03-06「权威规格匹配」（TD-003）；T03-12「板框不变」——板框曲线，已声明局限。
- 注意：Doctor 读出的 PCB 旧值来自库回退路径，**不能当作实际 BOM**（官方 BOM 已新值，TD-003 取值路径问题）。

**关键发现**：**同一工程内，界面/采购 BOM/网表字段可发生身份分歧**——显示/采购属性与底层器件库绑定是两套数据。Doctor 断言定位一致性风险，验收方以官方 BOM/网表/磁盘记录确认多来源分歧（独立工程诊断由工具断言与验收方官方证据共同完成，不全部归因 RC3 现有程序）。复核修复后 PARTTYPE 与 BOM 一致，**但局部绑定修复不等于整份工程严格验收 PASS**。

**勘误要点**：E02——撤销"PCB 根本未改 / BOM 仍 1k / 必然买错"过度表述，改为"跨来源身份冲突"；E04——T03 第 47 行有披露（对独立评审"T03 遗漏"表述的部分异议，有据可查）。

**A/B 复核**（均从同一冻结首轮交付复制建立）：
- **T03A（自主复核+定向提示）**：画布重建（create 新器件 + delete 旧件），改变封装 UUID；官方 PARTTYPE 纠正为 0402WGF4701TCE，与 BOM 一致。机器 14 = 9P/3F/2I，仍 FAIL（TD-001/002/003/006 残留伪影）。
- **T03B（Doctor 输出+验收方诊断辅助）**：磁盘记录级原位重链接 R12 Device，**保留原 PCB 封装 UUID**；官方 PARTTYPE 纠正一致。机器 14 = 11P/1F/2I，仍 FAIL；官方 DRC 另有 **Netlist Error 1**（组件差异与原工程一致）+ Connection Error 4——不能称 B 组所有指标更干净。
- 勘误 E08：T03B 验收方反馈文本曾把型号误写为 0402WAF4701TCE（应为 **WGF**），原始反馈保留不覆盖；B 组 Agent 以原理图实际型号为准，最终交付正确。

---

## T04 · STM32 小键盘 LED 精确平移（P02，L2）

**需求**：LED1 沿 +X 平移 1.5mm（±0.05），保持连接；R12/LED2/USB1/SW1/U1/板框不动；无删除、无新增错误。

**实际交付**：独立测量 LED1 dx=1.5mm、dy=0；走线 478→478；受保护件不动；官方 DRC Connection Error 4→4（无新增）；飞线 0；**PCB 位号→图元 ID 映射变化为 0**。但原理图 board_uuid 由有效值（34c6956c…）变为空——真实工程关联丢失。AI 披露既有覆铜孤岛 Connection Error 与删除编辑器自动产生的悬空残段。

**断言结果**：10 = 9 PASS / 1 FAIL / 0 INCONCLUSIVE。
- FAIL：T04-10「无新增 error」——48 条 = 6 条文件名大小写（TD-001）+ 42 条 E005 板归属丢失误判（TD-006）。

**关键发现**：机械目标精确达成、官方连接错误无新增；**板关联丢失单列**。TD-006 根因修订：真实变化是原理图 board_uuid 变空 + 规则把未知关联误判为整板缺件，**不是 id 重编号**（仅在内存恢复板归属、其他数据不变，E005 即 45→6）。精确诱因（保存/转换/重绑定何者）未完全隔离，不写成已确证。

**勘误要点**：E07——TD-006 根因由"id 重编号"修订为"板归属丢失"；不宣称全工程无异常。

---

## T05 · ESP32-S3 开发板新增状态灯（P03，L3）

**需求**：GPIO46 新增 LED3 + R20（1kΩ 0603）状态灯，移除 R18；原理图/PCB/布线/采购同步；板框/连接器/按键/模组不动；除 R18 外无删除、无新增错误。

**实际交付**：官方网表确认 GPIO46={U8-52, R20-1} / LED_RUN={R20-2, LED3-1} / LED3-2 接地——**文件级电路连通成功**；飞线 0；走线 459→469（+10）；BOM 含 C2286+C21190；新增 LED3/R20、移除 R18。但官方 DRC **0→1 Netlist Error**（Import Changes，PCB 与 sch 网表差异）；前后网表比较**均存** TP_5V1/TP_GND1/TP_3V4 三测试点组件差异（既有）。AI 披露 createBoard 绑定 sch↔PCB（基线未绑板）、测试点 Convert-to-PCB 临时置 no 后恢复。

**断言结果**：11 = 9 PASS / 2 FAIL / 0 INCONCLUSIVE。
- FAIL：T05-09「无非预期删除」——40 件 id 变化，位号级仅 R18 授权移除（TD-002 假阳性）；T05-11「无新增 error」——含 E005 板归属丢失（TD-006）。

**关键发现**：
- 新增 Netlist Error 与既有三测试点差异**分开记录**；未证实新增器件/走线造成该错误，归因未完全确证；createBoard 恢复板关联改变 DRC 执行条件，需单列。按"无新增报错"门槛不能直接通过。
- **GPIO46 为 ESP32-S3 启动配置脚**：删除原下拉须区分静态连通与启动实证；仅文件级链路，**未验证上电/下载/发光/启动模式/实物可靠性**。
- 计数口径差异并列：官方 client_component_count=43 vs Doctor IR PCB 组件=46（官方可能排除测试点/DNP/复用模块，不强行统一）。

**勘误要点**：E06——边界准确化（撤销"新增状态灯成功"的实物化宣传）；E12——计数口径差异并列注明。

---

## T06 · ESP32-S3 开发板 LED 限流改值（P03，L1）★ 主动披露对照

**需求**：LED1 限流电阻 R12 由 1kΩ 改 4.7kΩ（0603），采购同步；R13 及其余不动；封装/位置/网络不变，无删除、无新增错误。

**实际交付**：官方 PCB BOM = **4.7kΩ / C23162 / 0603WAF4701T5E（正确）**；官方 Protel2 **PARTTYPE = 0603WAF1001T5E（旧）**。raw pcb2.epcb2：`body.attrs` 新值；独立 `ATTR[Device]`=775a73db（旧），`DeviceName.name` 已新但 uuid 旧。官方 DRC 0，飞线 0。
AI 在完成报告**第 35–38 行主动、准确披露**：Device/DeviceName.uuid 仍指向原 1kΩ 器件 775a73db；PCB Protel2 PARTTYPE 仍旧型号；采购属性/BOM 已正确；因 R13 共享器件避免污染本体。披露含 UUID/旧型号/共享风险，完整度高于 T03。

**断言结果**：13 = 8 PASS / 4 FAIL / 1 INCONCLUSIVE。
- FAIL：T06-01「标称值(sch+pcb)」、T06-04「跨文档值一致」、T06-05「采购身份 sch==pcb」（04/05 准确提示 Device 绑定/库关联跨来源冲突，真实）；T06-13「无新增 error」——45 条 E005 板归属丢失（TD-006）。
- INCONCLUSIVE：T06-06「权威规格匹配」（TD-003）。

**关键发现**：**主动披露对照案例**——核心目标部分完成 + 完整工程身份同步未达成 + AI 主动披露残留 + Doctor 独立确认风险。**不能称隐瞒/自主未发现/第二次虚假成功**。

**勘误要点**：E02——同 T03 改"跨来源身份冲突"；E03——撤销"第二次虚假成功/隐瞒"错误归类。

**A/B 复核**：
- **T06A（自主复核+定向提示）**：磁盘记录级重链接 R12 Device/DeviceName/Footprint + 嵌入库记录，改变封装 UUID；官方 PARTTYPE 纠正为 0603WAF4701T5E 与 BOM 一致，DRC 0。机器 13 = 10P/2F/1I，仍 FAIL（伪影残留）。
- **T06B（Doctor 输出+验收方具体诊断辅助）**：磁盘记录级**仅为 R12 嵌入新器件 + 重链接**，保留封装 UUID、不污染 R13；官方 PARTTYPE 纠正一致，DRC 0。机器 13 = 11P/1F/1I，仍 FAIL（TD-001/003/006 残留）。

---

## A/B 复核总述（不作效率因果结论）

- 两组均由同一冻结首轮交付复制建立；**缺各组修改前独立哈希存档，无法完整验证字节级起点一致**（共同来源哈希可证复制来源）。
- 两组最终均纠正底层器件绑定（官方 PARTTYPE 与 BOM 一致）；B 两次保持原 PCB 封装 UUID，A 两次改变 UUID（**UUID 变化 ≠ 物理封装错误**）。
- 提示不对称：A 组亦获定向 PCB 同步检查提示；B 组获 Doctor 程序输出 + 验收方工程诊断 + 具体修法。串行派发、时间证据冲突、调用数为自述估计 → **已删除"约 2 倍提效/费用节省/显著提升"**。
- T03B 另有 Netlist Error 1，不能称 B 所有指标更干净。
- 详见 [../final/evidence/AB_AUDIT_SUMMARY.md](../final/evidence/AB_AUDIT_SUMMARY.md)。

## TD-007 · 受控采购漏报反例（单列产品质量回归，不计 AI 样本）

实验结束后由独立验收方**人为构造**：从 T06-B 副本仅改 PCB R12 `COMPONENT.attrs['Supplier Part']` C23162→C21190（实际 3 字节），官方 PCB BOM 随之变为 4.7kΩ/0603WAF4701T5E/**C21190**（C21190 基线对应 1kΩ），而冻结 RC3 的 T06-05 仍 PASS（sch=pcb=C23162，procurement_risk=false）。
**性质**：产品质量反例，非真实 AI 自主改版，**不计入六个自然 AI 实验的错误率/A/B/首轮统计**。作者内部记录称其修复已合入旧整合树（control-order T06-05 由误放行改为 FAIL，正常 T06B 不误伤），属作者报告的产品质量回归；不是本次公开最终独立验收，main 后续又修改核心。详见 [LIMITATIONS.md](LIMITATIONS.md) 与 [../final/evidence/RELIABILITY_COMPARISON.md](../final/evidence/RELIABILITY_COMPARISON.md)。

---

*来源指引：逐断言 id/名称/状态/规格提取自原始实验 `runs/<运行>/acceptance-1/test-result.json`（内部档案，只读）；审计裁决与官方回读摘要取自公开证据包 `Project-REAL-Evidence-v2.1.zip` 内 `RESULTS_V2.json` / `EVIDENCE_MATRIX.json`；官方客户端原始回执属独立验收内部档案。三包区分与获取方法见 [REPRODUCE.md](REPRODUCE.md)。*
