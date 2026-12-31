# 规则几何与边界（E007 / E008 / E006 / W004 / W005）

`eprj3-doctor` 的规则引擎现在合计 **13 项**：原有 8 项体检、3 条面向制造（DFM）的有限几何/统计规则 E006/W004/W005、E007 多焊盘未布线网络检查，以及 E008 已布线网络的物理连通子图检查。它们基于阶段 1 中间 JSON（`eprj3-doctor.ir/v1`）的 `pcb.pads` / `pcb.tracks`；解析器只追加 E008 所需的几何/未建模铜对象披露字段，零第三方依赖。E007、E008 是显式 opt-in；其余三条 DFM 规则保持原档位。

> **总定位（务必阅读）**：本组规则是**有限几何范围的离线 DFM 预检查，不替代投板前完整 DRC**。
> 每条规则只覆盖一个明确声明的几何子集，子集之外一律显式声明不覆盖（见 §4），不做无依据外推。

| 规则 | rule_key | 级别 | 默认开关 | 默认阈值 | 覆盖子集 |
|---|---|---|---|---|---|
| **E007** 未连接网络（未布线多焊盘网络） | `net_connectivity` | error | **关闭（opt-in）** | 无阈值 | 同一 PCB 已知网络、≥2铜焊盘、已识别布线对象为0 |
| **E008** 物理铜连通性（有限几何子图） | `physical_connectivity` | error | **关闭（opt-in）** | `contact_tolerance_mm = 0.001` | 已有布线、全部同网对象可完整建模的多焊盘网络；按实际铜形接触分连通分量 |
| **E006** 走线铜边间距预检查 | `clearance` | error | 启用 | `min_clearance_mm = 0.15` | **仅 LINE↔LINE** |
| **W004** 孔环不足 | `annular_ring` | warning | 启用 | `min_annular_ring_mm = 0.15` | **仅同心圆形孔** |
| **W005** 测试点覆盖统计建议 | `testpoint_coverage` | **info** | **关闭（opt-in）** | `net_patterns` 电源轨 | 统计建议清单 |

> **神圣不变量**：`tests/fixtures/good-board` 与 `tests/fixtures/mit-example` 在 `jlcpcb-standard` 档保持 **0 findings**（`mit-example` 来自 MIT `typec-breath-led`，Notice 与逐文件哈希见 [fixture NOTICE](../tests/fixtures/mit-example/NOTICE.md)）。旧无明确许可的 `tests/fixtures/eprj3-example` 已从当前源码树删除；当前树全部受管样例均已通过 `scripts/verify_provenance.py --all-tree` 门禁，详见[来源事实](legal/THIRD_PARTY_PROVENANCE.md)。
> 实测标定：好板仅 2 条**同网 GND** 走线（无异网 LINE 对，E006 天然不触发）；唯一圆形通孔焊盘
> 外径 1.524mm、孔 0.9144mm → 环 **0.3048mm**，远高于 W004 默认阈值。

---

## 0. E007 未连接网络（net_connectivity，未布线保守子集）

- **判定**：按 `(物理 PCB 作用域, 去首尾空格网络名)` 分组。同一网络在 PCB 中有至少 **2 个已分配网络的铜焊盘**（排除非电镀、HOLE 与空网络；SMD、电镀通孔焊盘计入），且该组没有任何带同一网络名的已识别铜布线对象 `LINE` / `ARC` / `VIA`，报一条 `error`。消息包含网络名、铜焊盘数、“未开始布线、没有铜连接路径”；定位首个网络焊盘。
- **定位与证据**：`extra` 含 `pad_count`、`routed_object_count=0`、全部 `pad_ids`、`coverage_subset=multi_pad_nets_without_recognized_copper_routing`、`board_scope/board_uuid/pcb_uuid`。每种 `(PCB, 网络)` 至多一条，不把每个焊盘重复报。
- **保守边界**：只要网络有任一 LINE/ARC/VIA，E007 静默；它不证明端到端连通、走线端点接触焊盘、拓扑正确、铜皮联通或制造签核。仅焊盘数与布线起点检查，不分析完整几何连通图。
- **与 E001 分工**：未分配网络的悬空焊盘、单端网络和原理图悬空引脚由 E001 负责；E007 只看至少两铜焊盘的已知网络，不重复报单端网络。
- **默认策略与覆盖**：`enabled=false` 为兼容历史合成夹具；显式配置 `true` 时执行，coverage 报 `executed` 并给出多端网络对象数，关闭时 `disabled`；没有多端网络时 `na`。
- **公开真实输入**：[未布线 Type-C 555 呼吸灯样例](../examples/unrouted-typec-555/README.md)，26 铜焊盘、8 命名网络、0 识别铜布线。启用 E007 后实测八条 error（GND/VBUS5V/PWR_LED_A/CTRL_CAP/DISCH_N/PWM_OUT/TIM_RC/BREATH_LED_A），各网络定位、焊盘数和完整预期见样例 `expected-summary.json`。

---

## 0b. E008 物理铜连通性（physical_connectivity，保守已布线子集）

- **候选**：同一 PCB、同一去首尾空格网络，有至少两个电镀非 HOLE 铜焊盘，并已有该网的 `LINE`/`ARC`/`VIA`/已覆铜 `POUR`。零布线多焊盘网络留给 E007，两规则不重复报。
- **支持几何**：Top(1)/Bottom(2) 上任意有限旋转角（逆时针世界系）、无孔、无圆角、无特殊结构且偏移不超过接触容差的 `RECT`、`ELLIPSE`、`OVAL` SMD 焊盘及闭合原生 `POLYGON`（`polygon`/`circle`）焊盘；电镀、`pad_type=NORMAL`、`layer_id=Multi(12)`、圆形 `ROUND`（忽略残余无关孔角字段）或旋转 `SLOT` 槽孔通孔焊盘，以完整外铜实心轮廓贯通 Top/Bottom 及 Inner1–32 参与同网接触（孔壁不单独扣除，与既有贯通 VIA 同口径），孔形须完整落在外铜内部且父封装层已知；Top(1)/Bottom(2)/Inner1–32(15–46) 铜层的 `LINE`，正有限线宽；`via_type=NORMAL` 或 `SUTURE`（缝合孔）、圆形、贯通、范围明确的过孔，以过孔外径实心圆盘参与接触；两点圆弧 `DOT` `ARC` 与带实心填充 `POURED` 结果的 `SOLID` `POUR`（含同父实心覆铜内的热焊盘直线辐条，按奇偶规则与独立 `pourFill` 铜岛建图）。所有坐标、线宽、半径、距离统一为 mm；铜形边界距离 ≤ `contact_tolerance_mm`（默认 0.001 mm）视为接触。椭圆相关组合用精确解析支撑映射的二维凸接触判定，不用多边形折线近似椭圆。
- **图与 finding**：节点为上述同网铜对象，边为层集合相交且实际铜形接触；并查集覆盖线/弧–线/弧、线/弧–孔、孔–孔、线/弧–焊盘、孔–焊盘、焊盘–焊盘及已覆铜 `POUR` 铜岛接触。通孔焊盘同时接到 Top/Bottom 与 Inner1–32 层；同网圆形通孔按外铜轮廓与这些层的线、过孔、其它焊盘求接触。所有焊盘未合为一个连通分量时逐网报一条 `error`（`rule_key=physical_connectivity`, `issue=open_circuit`）。`extra` 给出网络、分量数、各自焊盘 ID/位号/坐标/原生位置和代表铜对象（kind/id/file/line）、容差与 PCB 作用域；定位首个焊盘。即使全部焊盘相连，只要另有孤立同网铜岛也计为多个分量。
- **保守不可判定**：候选网只要含有未完整建模的同网对象，整网不建图、不发 finding、不计入已检查。包括 `CENT`/未知 `ARC`；未覆铜 `POUR`（无 `POURED`）、非实心/描边网格覆铜、`POURED` 单位或边界不匹配；`POLY`/`FILL`/`REGION` 等其它带网铜记录；`POLYGON`/未知异形、缺失或非有限旋转角、槽孔或非圆孔、宽高不等的圆孔、层范围非 Multi(12) 或父层不明的有孔焊盘、圆角、偏移超容差、特殊焊盘；非圆形或盲埋/范围不明过孔；非铜层或缺层记录。解析器遍历顶层活跃记录，以 `LINE/ARC/VIA/PAD/PAD_NET/NET/COMPONENT/POUR/POURED` 为已处理白名单，其余任何带非空 `netName` 的记录进入 `unmodeled_copper`，未知新铜类型同样保守披露。
- **覆盖**：仅完整候选时 `executed`、`objects_checked` 为完整建图的 `(PCB, 网络)` 数；只有不可判定候选时 `na`，仍列出 `indeterminate_objects`、`indeterminate_count` 与 `scope_complete=false`；完整和不可判定混合时 `executed`，只计完整候选并同时披露不可判定对象。默认关闭为 `disabled`。E007 关闭时，E008 的 `scope_note` 明示零布线网络不在其范围。
- **实测**：真实公开四层 EMC 板上完整建图 6 个信号网；`GND`、`VCC3V3` 的同网 `POUR` 进入不可判定。对冻结的 case2 30 个 AI 落盘交付回放，E008 独立报出 3 个物理断路，与独立 oracle 名单 3/3 相同，20 个守约解无新增 finding。对 case3 的 30 个落盘交付回放，几何修补后每轮完整建图 20 个网络并披露 25 个不可判定对象，E008 报出 3 轮 9 条断路（GLM r04/r10 各四网、Kimi r04 IO13），逐项匹配 oracle 9/9，20 个守约解零新增 E008 finding；v0.4.1 安装包已重新构建并包含该几何修补；v0.4.0 原包仍是修补前字节，其 8 网/44 不可判定对象/0 E008 finding 的回执不改写。见 [case2 报告](../benchmarks/ai-redesign-case2/README.md)、[case3 报告](../benchmarks/ai-redesign-case3/README.md) 和[真正布线好板样例](../examples/routed-emc-good/README.md)。
- **边界**：E008 只判定声明支持的铜对象图；它只找同网断路，不做异网间距/短路检查（E006 另有其有限范围），也不覆盖制造孔铜、网络内部器件连接或完整 DRC。

---

## 1. E006 走线铜边间距预检查（clearance，仅 LINE↔LINE）

**有限几何范围的离线 DFM 预检查，不替代投板前完整 DRC。**

### 判定几何
仅对 **LINE↔LINE** 走线对：同**导电层**、**不同已知网络**的铜边距离比 `min_clearance_mm` 低超过 **0.0005 mm** 才报 error。报告按 0.001 mm 分辨率显示；阈值半显示步长以内的差视为未分辨的舍入边界，不报违规。真实短缺点超过容差仍会报告（例如阈值 0.150 mm、间距 0.1494 mm 仍报；0.1495 mm 不报）。

- 铜边距离 = `seg_seg_dist(线段A, 线段B) − width_A/2 − width_B/2`（截断 ≥0）。
- **层集合求交**：`layer_id=12`（Multi）视为同时存在于 Top(1) 与 Bottom(2)；`layer 1/2` 取自身；
  其余层忽略。两 LINE 层集合交集非空才比较（含 12=Multi 跨层）。
- **线段形态正确处理**：交叉（规范相交返回 0）、平行（点-线段距离）、共线重叠（端点落线段返回 0）。
- **未加载的极短记录过滤**：源文件长度短于 `0.002 mm` 的 LINE（含零长度/近零 sliver）不参与 E006；JLCEDA Pro 4.1.123 实测运行时未暴露四个 `0.001016–0.001626 mm` 的源片段。过滤只作用于 E006 的有限 LINE 几何，不改变解析器、规则数量或其它规则；长度达到或超过 0.002 mm 的普通 LINE 继续按上述几何/容差检查。
- **性能**：bbox 预剪枝——bbox 间距是真实距离下界，`bbox_gap > 阈值` 直接跳过该对。
- **定位**：两线段中点坐标 + 首个 LINE 的 `file:line`；`extra` 含 `pair_ids`、`net_a/net_b`、
  `layer_id`、`distance_mm`、`threshold_mm`、双方 `file_a/line_a/file_b/line_b`、`scope`。

### 放行 / unknown 语义（误报控制）
- **同网络** LINE 对放行；
- **网络未知 / 空网名单列 `unknown` 类，不判异网**：`net_name` 空/缺失的 LINE 归为 unknown，
  任何含 unknown 的对都不报 E006（未分配网络由 E001 负责），避免对未命名铜皮误报。

### 显式不覆盖（E006）
**ARC 走线、矩形焊盘、铺铜/铜皮、槽孔、拼板实例**一律不覆盖；pad–pad、pad–track、VIA 间距亦不在本子集内。
（详见 §4 汇总。）

### 阈值来源（查询日期 2026-12-16）
- 常规档 **0.15 mm ≈ 6mil**：保守设计值（嘉立创 EDA wiki《PCB 设计中的安全间距》推荐留余量）。
- 精密档 **0.09 mm**：贴近多层 **3.5/3.5mil（0.0889mm）** 极限。
- 宽松档 **0.10 mm**：贴近单/双面 **4/4mil（0.1016mm）** 极限。
- 来源：[JLCPCB – How to Avoid Pitfalls in PCB Design](https://jlcpcb.com/blog/how-to-avoid-pitfalls-in-pcb-design)
  （"Standard trace width and spacing: 4 mils for both"，本次已 web_fetch 复核）；
  [嘉立创 EDA wiki – PCB 设计中的安全间距](https://wiki.lceda.cn/zh-hans/design-production/pcb-design/knowledge-point/safety-spacing.html)
  （见 `docs/PROFILES.md` 同源引用）。

---

## 2. W004 孔环不足（annular_ring，仅同心圆形孔子集）

### 判定几何
仅覆盖**同心圆形孔子集**：
- **电镀焊盘**：`plated=true`、非 HOLE、**圆形焊盘**（shape 圆形或 `width==height`）、**圆形孔**
  （`hole_width==hole_height>0`，同心）。环宽 `ring = (pad_dia − hole_dia)/2`。
- **VIA**：`ring = (via_diameter − hole_diameter)/2`（过孔天然同心圆形）。
- `ring < min_annular_ring_mm` 报 warning（环宽为负——孔大于外径——同样报）。
- 定位：焊盘/过孔中心 + `file:line`；`extra` 含 `kind`(pad/via)、`ring_mm`、`threshold_mm`、
  `pad_diameter_mm`/`hole_diameter_mm`（或 `via_diameter_mm`/`hole_diameter_mm`）。

### 跳过（coverage skipped 原因，不偷偷套公式）
| 情形 | 处理 |
|---|---|
| 非电镀 / HOLE（无铜孔） | 跳过 |
| 无孔表贴（hole=0） | 跳过 |
| **槽孔**（hole 两轴不等） | 跳过 |
| **非圆焊盘**（width!=height） | 跳过 |
| **偏心孔** | IR 无孔偏移字段，**同心为默认假设**；未来 IR 提供偏移时偏心跳过 |
| VIA 直径数据缺失（0） | 跳过 |

> 同心判定说明：当前 IR 不含孔中心偏移，故对圆形焊盘+圆孔默认按同心处理；这是子集假设而非精确测量，
> 偏心检测留待 IR 扩展。跳过的对象不产生 finding（NA 语义，见 §5）。

### 阈值来源（查询日期 2026-12-16）
- 常规档 **0.15 mm ≈ 6mil**：保守设计推荐值。JLCPCB 博客建议"外径比内径大 ≥0.15mm（推荐差值）"即环 ≥0.075mm；
  本工具常规档取 0.15mm 留足余量。精密档 / 宽松档 **0.10 mm ≈ 4mil** 贴近极限。
- 来源同上 JLCPCB 博客（"Outer diameters should be 0.1 mm larger than the inner diameters,
  with a recommended difference of 0.15 mm or more"，本次已 web_fetch 复核）。
- **实测**：好板圆形通孔焊盘环 **0.3048mm**，standard 档通过。

---

## 3. W005 测试点覆盖统计建议（testpoint_coverage，info）

### 判定
输出**「未识别到显式测试点的指定网络清单」**：对 `cfg.net_patterns`
（默认电源轨 `^(VCC|VDD|VBUS|VIN|5V|12V|3V3|GND)$`，大小写不敏感）匹配**且有焊盘**的网络，
若不存在"可触达点"，逐网络给出 **info 级统计建议**，措辞为
「网络 'X' 未识别到显式测试点（独立焊盘或过孔），建议评估添加测试点」。

**可触达点** = 满足下列任一：
- `source=="standalone"` 的独立焊盘（`layer 1/2/12`、电镀、非 HOLE）；
- 挂该网络的 `type=="VIA"` 过孔。

### 误报控制 / 统计建议级
- **severity=info**，**默认 `enabled=false`（opt-in）**；`jlcpcb-precision` 档 `enabled=true` 体现档位差异。
- **统计建议、不阻断**：不影响 `summary.passed`，也不计入 warning（CLI `--strict` 不因 info 返回非零）。
- 措辞为「未识别到显式测试点」，**不使用「不可测试网络」**（避免把"未发现显式测试点"夸大为"不可测试"）。
- NPTH 独立焊盘（安装孔）不算可触达测试点；非电源网、无焊盘网络不检查。
- 实测好板：GND 有独立焊盘 → 不报；VCC 无独立焊盘/过孔 → precision 档报 1 条 info（W005）。

---

## 4. 显式不覆盖声明（汇总，避免误期望）

以下情形**不在**本组 DFM 规则覆盖范围内，属已知边界，文档明示以免误判为漏报：

1. **E006 仅 LINE↔LINE**：**ARC 走线、矩形焊盘、铺铜/铜皮、槽孔、拼板实例**一律不覆盖；
   pad–pad、pad–track、VIA 间距不在子集内。
2. **铺铜 / 铜皮（copper pour / region）**：E006 不覆盖铺铜间距；E008（`main` 分支）仅对带实心填充 `POURED` 的 `SOLID` `POUR` 建模，未覆铜或非实心铺铜记为 `indeterminate`。
3. **E006 仅 Top/Bottom 导电层**：E006 仅检查 Top/Bottom（1/2）及 Multi（12）层 `LINE↔LINE` 间距，不覆盖内层间距；E008 支持 `Inner1–32`（15–46）内层铜线。
4. **丝印(3/4)、板框(11) 等非导电层**不参与 E006（丝印压焊盘由 W001 负责）。
5. **未分配网络导体**由 E001 负责，E006 归 unknown 不判异网。
6. **W004 仅同心圆形孔**：偏心/槽孔/非圆/无铜孔跳过（见 §2）；椭圆/异形焊盘不覆盖。
7. **W005 仅统计建议**：不阻断、不强制；测试点覆盖率/密度/可探针性（阻焊开窗等）不做几何校验。
8. **VIA 视为贯穿双层**：盲孔/埋孔层归属不在 IR 内。
9. **阻焊/钢网/助焊层**、孔径公差、铜厚相关间距（2oz 等）不覆盖；如需按板厂工艺单调整用 `--config` 覆盖阈值。
10. **本组规则不替代投板前完整 DRC**：投板前仍须以板厂/EDA 完整 DRC 为准。
11. **E007 与 E008 分工**：E007 只报完全尚无识别布线对象的多焊盘网络；已布线的物理断路由 E008 在完整可建模子集内判定（含 `LINE`、`DOT` `ARC`、带实心填充 `POURED` 的 `SOLID` `POUR` 及热焊盘直线辐条、全贯通 `NORMAL`/`SUTURE` `VIA`、任意旋转 `RECT/ELLIPSE/OVAL`、闭合原生 `POLYGON` 及电镀 `Multi(12)` `ROUND/SLOT` 焊盘）。`CENT`/未知圆弧、未覆铜 `POUR`、盲埋孔、未闭合 `POLYGON`、背面贴片器件（`comp.layer_id==2`）与 `TEARDROP` 泪滴等未完整建模的网络只披露不可判定，E008 不猜测其结果；两者都不做飞线修复建议。

---

## 5. NA 语义（无支持对象时静默）

规则均支持 **NA（Not Applicable）语义**：当工程内**无该规则支持的对象**时，**不产生任何 finding**，静默返回空：
- E007：无具有至少两个已分配网络铜焊盘的多端网络 → 空（开启且存在多端网络才 executed）。
- E008：无可完整建模的已布线多焊盘网络 → `na`；若存在未建模同网对象则同时列出 `indeterminate_objects`（开启且至少一个完整候选才 executed）。
- E006：无 LINE 走线（仅焊盘/ARC/VIA 也算无支持对象）→ 空。
- W004：无同心圆形孔电镀焊盘/过孔（仅槽孔/非圆/NPTH/无孔）→ 空。
- W005：无匹配 `net_patterns` 且有焊盘的网络 → 空。

「规则未适用原因」在 **report 侧由 coverage 模块统一处理**（`objects_checked` / `na_reason`）；
本模块只保证无对象时静默，并在本文档说明各规则的 NA 条件。`run_rules` 报告结构不因本组规则改变。

---

## 6. 三档差异表（DFM 部分）

| 配置档 | E006 `min_clearance_mm` | W004 `min_annular_ring_mm` | W005 `enabled` | 取向 |
|---|---|---|---|---|
| `jlcpcb-standard` | **0.15**（≈6mil 保守） | **0.15**（≈6mil 保守） | **false** | 常规量产，留余量，等同默认 |
| `jlcpcb-precision` | **0.09**（≈3.5mil 极限） | **0.10**（≈4mil） | **true** | 精密板贴近极限 + 开启测试点统计建议 |
| `prototype-relaxed` | **0.10**（≈4mil 极限） | **0.10**（≈4mil） | false（保持默认） | 教学/打样，放宽间距/孔环，少告警 |

> 完整三档（含线宽/丝印/电源网）对照见 `docs/PROFILES.md`。

### 好板三档实测（standard 0 findings 不变量）
| 配置档 | good-board / mit-example 结论 |
|---|---|
| `jlcpcb-standard` | **0 findings**（error 0 / warning 0 / info 0） |
| `jlcpcb-precision` | 1 **info**（W005：VCC 未识别到显式测试点），error 0 / warning 0，`passed=true` |
| `prototype-relaxed` | **0 findings** |

---

## 7. 配置与自定义

项目根 `.eprj3doctor.json` 或 `--config` 深合并覆盖（优先级链见 `docs/PROFILES.md`）：

```json
{
  "rules": {
    "clearance": { "min_clearance_mm": 0.20 },
    "annular_ring": { "min_annular_ring_mm": 0.12 },
    "testpoint_coverage": { "enabled": true, "net_patterns": ["^(VCC|3V3|GND)$"] }
  }
}
```

- `tests/fixtures/dfm-testpoint/project/.eprj3doctor.json` 即通过项目配置开启 W005，验证项目配置链路。
- 关闭某规则：`{"rules": {"clearance": {"enabled": false}}}`。

---

## 8. 测试与 fixture

- `tests/test_dfm_rules.py`：**55 项测试**，覆盖：
  - E006 LINE↔LINE 正例/反例（同网放行、unknown 不判异网、交叉/平行/共线/退化、层集合含 12=Multi 跨层、
ARC/焊盘/VIA 不覆盖、bbox 预剪枝、阈值可配置、**阈值 ±0.001/±0.010mm 五档边界**、0.0005mm 半显示步长双侧、极短 LINE 过滤与 0.002mm 可用边界、NA 静默）；
  - W004 同心圆形孔子集正例/反例（NPTH/HOLE/无孔/槽孔/非圆跳过、VIA、负环、阈值可配置、
    **五档边界**、NA 静默）；
  - W005 info 统计建议（默认关闭、触达点判定、自定义 patterns、NPTH 不算触达、不阻断、NA 静默、precision 差异）；
  - 好板 standard 0 findings 回归、三档配置覆盖、三个新 fixture 对照。
- 新 fixture（好板副本 + 定向变异，`run.py` 复制 good-board 模板）：
  - `dfm-clearance`：追加异网平行 LINE 对（铜边间距 0.05mm）→ E006×1；同网近距 LINE 对不误报。
  - `dfm-annular`：追加同心圆形电镀焊盘孔环 0.02mm → W004×1；同尺寸 NPTH 不报。
  - `dfm-testpoint`：项目配置开启 W005 → VCC 输出 info×1（GND 有独立焊盘不报）。
- 运行：`python -m unittest discover -s tests`（`EPRJ3_VALIDATE_SOURCE_JS=<workspace>\easyeda-format-skill`）。
