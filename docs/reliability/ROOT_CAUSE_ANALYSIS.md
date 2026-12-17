# 逐项根因分析（源码定位 + 实测复核）

所有根因均用冻结 RC3 源码与实际运行重新验证，不凭提示词直接修改。

## TD-007 / TD-003 采购身份多来源（P0）
- **现象**：control-order 仅改 PCB R12 内嵌 `COMPONENT.attrs['Supplier Part']` C23162→C21190，
  官方 BOM 实为 C21190，RC3 T06-05 仍 PASS（读回 sch=pcb=C23162）。
- **根因**：`project_parser.py` PCB 组件抽取（约 777–815 行）读取 `comp_attrs`（独立 ATTR）与
  `raw_attrs`（内嵌 attrs），但 `value/manufacturer_part/supplier_part` 仅取自独立 ATTR；
  内嵌 attrs 仅用于 DeviceName。R12 独立 ATTR 无采购字段（None）→ `component_review._attr`
  回退器件库 C23162 → 忽略内嵌 C21190。
- **TD-003 路径分歧**：`design_tests._assert_procurement_spec_matches_design`（约 508 行）直接读
  `comp.get("supplier_part")`（实例原始字段），不像 `review_component` 回退器件库 →
  器件级采购（T01 R8/R9）身份断言 PASS 但物料规格断言 INCONCLUSIVE。
- **实测**：R12 独立 ATTR keys=[Footprint,Designator,Device]；内嵌 SP=C21190（control）/C23162（T06B）；
  器件库 C23162。T03/T06 首轮内嵌已新件、器件库仍旧件（绑定残留）。

## TD-006 板关联丢失 E005（P0）
- **现象**：P02 E005=6；T04/T03-A=45（全 extra_in_pcb）；PCB 位号→ID 映射零变化。
- **根因**：`rules._check_sch_pcb_consistency` 仅把**有 board_uuid** 的原理图器件纳入 `sch_by_board`；
  客户端保存后原理图 board_uuid 变空 → `sch_by_board` 空 → 有确定板归属的 PCB 元件与空原理图集合比较
  → 整板 45 元件误判 extra_in_pcb。
- **实测**：sch board_uuid 分布 P02={34c6956c…×76}，T04/T03A={'':×76}；仅内存恢复 sch 板关联 45→6。

## TD-001 路径大小写伪影（P0）
- **现象**：T01/T02 各 133 项 no_new_findings 伪新增；fid 文件路径段大小写归一后 100% 命中基线。
- **根因**：`fix_contract._finding_object_identity` 无对象 id 时回退 `file|designator|pin`，
  `file` 含原始大小写。客户端保存 MCU.esch2→mcu.esch2 → fid 变化 → 同一既有问题误判新增。
- **约束**：fid 存入基线快照参与 semantic_sha256；不可改 fid 本身（破坏基线哈希/信任锚）。

## TD-002 合法换件判删除（P1）
- **现象**：T01 换绑 R8/R9（id 变）、T05 约 40 器件客户端重编号 + 授权移除 R18 → no_unexpected_deletions FAIL。
- **根因**：`design_tests._assert_no_unexpected_deletions` 以 id 集合差判删，不识别同板同位号同封装同引脚的合法重建/换件。
- **约束**：既有语义明确要求物理 id 恒定 → 默认保持，新增显式 semantic 模式，不静默改既有含义。
- **实测**：T05 板 UUID 亦被客户端重生成（old→new），单板工程需允许板 UUID 漂移。

## TD-004 引脚网络缺证据（P1）
- **现象**：T02 J2 overall=mismatch，mismatch_count=0，inconclusive_count=4。
- **根因**：`pin_topology.sch_pcb_pin_net_consistency` 聚合中 `not connectivity_consistent → mismatch`
  在未知引脚处理之前触发：四脚 no_net_source → sch_nets=[] ≠ pcb_nets[4] → 误判 mismatch。

## TD-005 有限 DFM 边界
- **性质**：已声明覆盖缺口（非误报）。E006 仅 LINE↔LINE；pad-pad/ARC/铺铜不覆盖。
  T02 官方 DRC 检出 R8_1↔J2_4 2.1mil<6mil，离线 E006 未覆盖。本轮准确披露，不扩建 DRC。
