# RC3 已知限制（如实披露，不冒充能力）

## 解析与几何
- 器件本体无精确 courtyard/装配外形 IR；Studio 画布用焊盘中心±尺寸推导包围盒显示，并标注「非精确装配外形」。
- 板框曲线/贝塞尔轮廓（path 含 A/C/Q/B/S/T）标记为 curve/unknown；`board_outline_unchanged` 对其返回 INCONCLUSIVE，不以外接矩形相等冒充轮廓等价。
- 多碎片板框合并为并集 bbox + 逐碎片 geometry；碎片级精确等价在线性轮廓内支持。
- 铺铜/REGION/POUR/FILL 等未建模对象不参与语义快照与断言。
- ARC 走线 IR 含 start/end/angle（扫掠角）；画布按此渲染，复杂圆弧参数缺失时降级披露。

## 电气与网络
- 原理图连通性为受保护子集（sch_electrical_guard），非完整网表等价。
- `preserve_pad_net` 区分网络重命名与真实连接变化的能力有限：纯改名（连通分区不变）在 semantic_diff 中标注 rename_only；断言层若 expected_net 不匹配仍 FAIL，需用户确认 intentional 改名后更新 expected_net。
- 引脚级 Component→Pin→Net→Pad→Track 完整映射为 M4 目标，当前未交付。
- 多板/多页/层次原理图/隐藏引脚/多单元器件的完整作用域隔离为渐进扩展项。

## 设计测试
- `no_new_findings` 依赖基线 findings 稳定指纹；修改前后配置不一致 → INCONCLUSIVE 披露，不静默通过。
- 约束依赖的规则被关闭 → INCONCLUSIVE（不得通过）。
- `component_value_equals` 对无法可靠归一化的值（如颜色/文本）返回 INCONCLUSIVE，不猜测。
- 同名器件跨板歧义 → INCONCLUSIVE，提示指定 target.board。
- 基线防篡改：spec.baseline.sha256 仅检测基线被单独改动；真正信任锚点需调用方/CI 独立保管。

## M4 硬件约束语义边界
- pad_distance_max 判定**焊盘中心直线距离**；approx_copper_edge_mm（中心距−两半宽）仅近似披露，不作判定依据；非实际走线路径长度。
- track_width_min / net_track_length_max 仅统计已识别 LINE/ARC 走线；网络无已识别走线→INCONCLUSIVE，不猜测拓扑。
- net_track_length_max 为 LINE 段长度和（semantics=line_segments_sum），不含 ARC 弧长精确积分。
- via_count_change 统计 type=VIA 对象数量增量，需基线/before。
- 不在缺乏输入时推导电流/阻抗/真实 SI/PI 结论；经验性建议与确定性违规区分。
- 引脚级拓扑已交付可靠子集（pin_topology.py 并查集，显式导线连通，**板级隔离+component_id 身份+集合聚合，顺序无关**）：
  网络多重集差异→真实连接变化 FAIL；多重集相同但引脚号↔焊盘号映射不符（非极性器件常见，如 good-board C1）→INCONCLUSIVE；
  多板同位号/重复器件/身份不明→保守 INCONCLUSIVE。需器件 pin-pad 映射表/官方网表证实完整拓扑等价。
- 采购物料规格判定（procurement_spec_matches_design）首版可靠支持贴片电阻（可信快照 category=resistor）；
  电容等扩展视可靠数据情况。无快照/无该供应商权威记录→INCONCLUSIVE；权威证据不一致→FAIL；不自动替换生产物料。
- 可信物料快照需用户/CI 提供并独立锚定哈希；快照内容哈希校验防篡改；不构建大规模器件库、不强制联网。
- 完整 Component→Pin→Net→Pad→Track 映射（含器件 pin-pad 映射表、多页/层次/隐藏引脚）为后续项。
- **官方网表交叉验证局限**：lceda-pro 4.1.123 headless 会话下 sch_Netlist/pcb_Net.getNetlist 返回空，
  sch_SourceNetlist.getNetlistInRegion 未实现；需可见/在线渲染会话。已如实记录（official-crosscheck/），不伪造交叉结果。
- 跨文档器件一致性：实例值优先器件库；无可靠物料规格来源时采购电气判定保持 unverified，不猜测 C 号/料号电气参数。
- **基线对解析语义敏感**：semantic_sha256 覆盖 BOM/属性等解析语义；解析改进（如 BOM value 修复）会改变快照哈希，
  使旧基线绑定失效（信任校验正确阻断，报 before_snapshot_binding_mismatch / baseline_content_hash_mismatch）。
  这是预期的信任锚点行为；解析器升级后需以当前代码重生成基线（baseline create）并更新规格绑定 sha256。
  演示基线已以最终代码重生成（rc3-demo / rc3-demo-flagship）。

## Studio
- 默认仅绑定 127.0.0.1，不上传工程；写操作仅限受控 spec 路径。
- 前端基于真实 IR 绘制；未覆盖数据显式显示「未覆盖」，不虚构铺铜/走线/丝印/原理图连接。
- 大型工程（数千走线）性能优化为 M3 持续项。

## 验证边界
- 离线 DFM 为有限几何范围预检查，不替代投板前完整官方 DRC。
- 宣称官方 DRC 通过必须真实调用客户端并保存原始结果；否则准确说明实际覆盖范围。
