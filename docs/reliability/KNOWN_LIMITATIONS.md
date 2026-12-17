# 已知局限

## 第二轮整改更新（P0-1/2/3/4 已修复）
1. **采购来源优先级（P0-1 已修复）**：有效身份 = 独立实例 ATTR > 内嵌 attrs > 器件库。
   第二轮官方回读（conflict/inverse）确认独立 ATTR 存在时权威优先；第一轮 control-order 是独立 ATTR
   缺失故采用内嵌。第一轮「内嵌优先」假设已纠正。来源冲突显式传递给断言/审查/MCP。
2. **空字符串清场（P0-2 已修复，官方已确认）**：emptySP/emptyMP/emptyVal 官方回读证实显式 "" →
   官方 PCB BOM 该字段为空（不继承）；nullSP（JSON null）→ 合法继承器件库。procurement_spec 不再用
   原理图字段填补已清空的 PCB 实例身份。严格区分：显式清空 / 字段缺失 / 合法继承 / 来源未知 / 无 PCB 对象 / 无原理图对象。
3. **采购锁定（P0-3 已修复）**：有效采购身份进入基线投影（effective_identity）与 component_unchanged 比较。
   新基线捕获真实采购变化（FAIL）；旧基线缺有效身份且无独立/内嵌证据 → INCONCLUSIVE(baseline_migration_required)
   提示迁移。legacy semantic_sha256 剔除新字段 → 冻结 RC3/旧基线哈希与独立信任锚逐字不变；
   新字段由 effective_identity_sha256 单独锚定（防篡改）。
4. **跨板对象身份（P0-4 已修复）**：board 过滤为空不回退全局；板名/PCB 文档名/板 UUID/PCB UUID 准确解析；
   删除身份按 (PCB 文档作用域, 图元 id) 限定，杜绝跨板共用图元 id 借件；不存在目标板 → board_not_found 非 PASS；
   单板原理图板关联丢失按位号安全推断（多板禁止盲配）。

## 仍未解决的能力边界（第二轮披露）
- **对象 id 形式 finding 身份指纹局限（T05-11）**：no_new_findings 匹配键仅归一文件路径大小写（TD-001），
  对「对象 id 形式」身份（E001 焊盘=组件id:局部id、E004=track_id）无效。T05 交付保存重编号/重分段导致
  41 条既有问题被误判新增（独立复核证实真实新增 0：31 U8 未分配焊盘 + 2 单端网 + 8 E004，见 evidence/t05-identity-analysis.md）。
  当前保守 FAIL（不冒充 PASS）。整改方向：匹配层二级语义身份键（E001=rule+file+位号+焊盘号；单端网=rule+net+唯一焊盘；
  E004=rule+net+层+宽+量化几何 + 子段覆盖兜底）+ 歧义回退精确 fid；fid 与基线 semantic_sha256 不动，真新增反例仍须 FAIL。
  本轮未改匹配算法（避免冲击已验收的假修复信任锚），列为后续专项。
- **采购锁定旧基线迁移**：旧基线（RC3/第一轮）无有效身份投影，采购字段锁定返回未决；需用新版重建基线。

## 第一轮整改引入/明确披露（保持）
1. **空字符串清场**：已由第二轮官方回读确认（见上 P0-2），不再是待确认假设。
2. **identity PASS ≠ SP↔MP 对应已核实**：采购身份跨文档一致不代表供应商编号↔制造商型号真实对应；
   对应关系需可信物料快照（procurement_spec_matches_design）。
3. **binding_fixed 判定**：仅认器件库 MP/SP 属性非空为固定采购身份；器件库无采购属性的通用器件
   实例参数化不判绑定残留。SP/MP 大小写敏感保守 FAIL。
4. **semantic 删除模式为显式 opt-in**：默认 object_id 物理 id 恒定语义不变；冻结规格未启用 semantic
   时 T01-22/T05-09/T03A-13 仍 FAIL（向后兼容，非缺陷）。
5. **板关联单板推断**：仅两侧均单板时允许板 UUID 漂移与工程级推断；多板严格按板 UUID 隔离。
   原理图板关联丢失的真实风险以 board_association_unknown 单列（no_new_findings 计为真实新增）。

## 既有能力边界（保持声明）
- **E006 有限 DFM**：仅 LINE↔LINE 铜边间距；pad-pad/pad-track/VIA/ARC/铺铜/槽孔不覆盖。
  无 E006 finding ≠ 完整 DRC 通过。T02 官方 DRC 检出 R8_1↔J2_4 2.1mil<6mil 为边界案例。
  覆盖诊断已机器可读披露（scope_note / full_drc_equivalent=False）。
- **W004**：仅同心圆形孔子集孔环。
- **板框曲线/贝塞尔**：board_outline_unchanged 对 curve/unknown 返回 INCONCLUSIVE（T03/T06 T03-12）。
- **原理图连通性**：受保护子集（sch_electrical_guard），非完整网表等价。
- **引脚拓扑**：单页显式导线可靠子集；多页/层次/隐藏引脚/改道新增过孔 → INCONCLUSIVE（T02 J2）。
- **铺铜/REGION/POUR** 等未建模对象不参与语义快照。

## 平台
- 测试在 Windows + Python 3.11.9 运行；`test_guard_symlink_escape` 因 Windows 符号链接权限 skip（1 项）。
- 未在 Linux/macOS 实际运行；不伪造跨平台通过结果。核心要求 Python 3.10+。
