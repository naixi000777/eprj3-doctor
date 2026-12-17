# RC3 移植简报：eprj3-doctor → 嘉立创EDA专业版原生扩展（TypeScript）

> 用途：为 `extensions/lceda` 原生扩展开发提供逐字精确的 RC3 能力移植依据。
> 原则：复用 RC3 已校验的判定语义，不重写 Python 规则引擎；本简报所有数据均直接摘自工作树源码/文档/fixture，未做推测。

## 0. 分析基线与方法

- **工作树**：`<SOURCE_WORKTREE>`，分支 `eda-extension`。
- **HEAD**：`027030790f47238a6ea4ee0c93398bfb267fe8b6`（`tag: rc3`，同时是 `origin/main`），提交说明 `Merge RC3 candidate: EPRJ3 Doctor Studio (hardware design-test framework + visual workbench)`。`git describe --tags` = `rc3`。与任务所述「正式 rc3 标签 0270307」一致。
- **工作树状态**：`git status --porcelain` 仅 `?? extensions/`（其中已有另一分析员留下的 `extensions/lceda/docs/evidence/cli-doc-api-classes.txt`；本报告是唯一新增写入）。其余文件零改动。
- **技能/工具匹配**：已核对本会话技能目录（diagnose-windows-sandbox-acl / dsh-doc / dsh-upgrade-plugin / kali-vm / office / official-plugins / personalized-pages），无 Python 源码静态分析匹配项，按任务指示直接使用宿主 `read` / `glob` / `grep` 工具完成。
- **通读范围**：README.md、pyproject.toml、`src/eprj3_doctor/` 下 studio.py（297 行）、mcp_server.py（781 行）、mcp_design.py（336 行）、rules.py（1223 行）、rules_config.py（245 行）、fix_contract.py（1483 行）、design_tests.py（1196 行）、component_review.py（176 行）、material_snapshot.py（95 行）、electrical_value.py（145 行）、units.py（78 行）、project_parser.py（头部与 IR schema）、docs/rc3/ 全部 17 个 md + evidence 下 6 个 md、docs/EDA_CROSSCHECK.md（555 行）、scripts/rc3_demo_prepare.py、scripts/rc3_crossdoc_experiment.py、scripts/rc3_build_material_snapshot.py、tests/fixtures 全部 17 个案例目录的 expected.json / human-truth.json 与关键源文件。
- **包元数据**（pyproject.toml 逐字）：`name = "eprj3-doctor"`，`version = "0.1.0"`，`requires-python = ">=3.10"`，`dependencies = []`（零第三方运行时依赖），入口 `eprj3-doctor = "eprj3_doctor.cli:main"`；package-data 含 `studio_static/*.html|*.js|*.css|*.svg`。
- **单位约定**（units.py 逐字注释）：原理图文档 1 单位 = 10 mil = 0.254 mm；PCB/封装文档 1 单位 = 1 mil = 0.0254 mm。`MIL_TO_MM = 0.0254`。IR 坐标同时提供 `_mm` 与 `_mil` 字段。

---

## 1. 11 项体检规则清单（rules.py + rules_config.py）

规则引擎输入为解析后的中间 JSON（IR，`schema_version = "eprj3-doctor.ir/v1"`），输出报告 `schema_version = "eprj3-doctor.report/v1"`。每条 finding 的通用结构（`Finding.to_dict()`）：

```json
{
  "rule_id": "E002", "rule_key": "duplicate_or_missing_designator",
  "rule_name": "位号重复 / 缺失", "severity": "error", "message": "...",
  "location": {"designator": null, "net_name": null, "x_mm": null, "y_mm": null,
               "x_mil": null, "y_mil": null, "file": null, "line": null},
  "extra": {}
}
```

报告 `summary.passed = (error == 0)`；排序键 = 严重度（error=0/warning=1/info=2）→ rule_id → file → line → designator。`run_rules` 带内容哈希缓存（键 = sha256(pcb+sch+nets+devices+cfg 规范化 JSON)，上限 24 条整体清空）。

配置优先级：`DEFAULT_RULES_CONFIG < profile < 工程根 .eprj3doctor.json 的 rules < 显式 config_path`；profile 显式参数优先于项目文件 profile。三个工艺档：`jlcpcb-standard`（=默认）、`jlcpcb-precision`、`prototype-relaxed`（覆盖值见 §1.12）。

### 1.1 E001 未连接网络 / 悬空引脚（error，默认开）

- **rule_key**：`unconnected_net_or_pin`；三个子开关默认全开：`check_sch_dangling_pins` / `check_pcb_unassigned_pads` / `check_single_pin_nets`；容差 `pin_snap_tolerance_10mil = 0.5`（原理图原始坐标单位，1 单位=10mil，即 5mil）。
- **触发逻辑（精确）**：
  1. **原理图悬空引脚**：逐页取 `pins` 与 `kind=="schematic_wire_line"` 的导线段。引脚 `nc==true` 显式豁免。引脚判「已连接」当且仅当：① 点落在线段上（投影钳制到 [0,1]，距离 ≤ tol）；或 ② 与另一引脚距离 ≤ tol；或 ③ 与本页 `kind=="net_flag"` 器件距离 ≤ tol（net_flag 坐标取 `x_mil/10.0, y_mil/10.0` 换回原始单位）。三者皆不满足 → 报 error。
  2. **PCB 未分配网络焊盘**：`plated==false` 或 `pad_type=="HOLE"` 跳过；`net_name` 非字符串或 strip 后为空 → 报 error。
  3. **单端网络**：按 strip 后 net_name 分组全部焊盘，组内焊盘数 == 1 → 报 error。
- **中文消息模板（逐字）**：
  - `原理图页 {page.title} 器件 {pin.designator} 引脚 {pin.pin_number or pin.pin_name or '?'} 悬空未连接`
  - `PCB 焊盘 {pad.component_designator or '独立焊盘'}:{pad.num or pad.id} 未分配网络`
  - `单端网络 '{net_name}' 在 PCB 中仅连接 1 个焊盘`
- **证据字段（extra）**：悬空引脚 `{pin_number, page}`；未分配焊盘 `{pad_id, pad_num}`；单端网络 `{pad_count: 1, pad_id}`。location 带 designator / x_mm / y_mm / x_mil / y_mil / file / line。
- **扩展适配**：子检查 2、3 **适合**用当前 PCB 焊盘集合直接判定（只需 pad.net / plated / pad_type）；子检查 1 依赖导线/引脚/net_flag 原始坐标几何，**不适合**纯器件集合判定（需完整原理图图元或离线解析）。

### 1.2 E002 位号重复 / 缺失（error，默认开）

- **rule_key**：`duplicate_or_missing_designator`；`placeholder_patterns = [r"\?$", r"^$"]`（对 strip 后的位号做 `re.search`；None 直接判缺失）。
- **触发逻辑**：原理图侧仅 `kind=="device"` 参与；重复判定按 **板级作用域** 分组，键 = `f"{board_uuid or 'unk:'+page_uuid}|{des.strip()}"`，组内 >1 时**每个成员各报一条**。PCB 侧同理，键 = `f"{board_uuid or 'unk:'+pcb_uuid}|{des.strip()}"`。缺失/占位符单独报。
- **中文消息模板（逐字）**：
  - `原理图器件位号缺失或未编号: '{des or ''}'（页 {comp.page}）`
  - `原理图位号 '{des}' 重复出现 {len(items)} 次（页 {item.page}）`
  - `PCB 元件位号缺失或未编号: '{des or ''}'`
  - `PCB 位号 '{des}' 重复出现 {len(items)} 次`
- **证据字段**：`{scope: "schematic"|"pcb", component_id}`，重复另带 `count`。
- **扩展适配**：**最适合**当前器件集合直接判定（PCB 侧只需 designator 列表；原理图侧需 sch 器件集合）。注意保留板级分组语义，避免多板同名误报（见 multiboard-scope fixture）。

### 1.3 E003 封装缺失（error，默认开）

- **rule_key**：`missing_footprint`；`respect_convert_to_pcb = True`。
- **触发逻辑**：原理图 `kind=="device"`：器件库属性 `Convert to PCB`（默认 "yes"）为 "no"（忽略大小写）时跳过；`fp_uuid = comp.footprint_uuid or dev_attrs["Footprint"] or ""`；**fp_uuid 为空或不在 IR `footprints` 索引中** → 报。PCB 元件：`comp.footprint_uuid` 为空或不在索引 → 报（PCB 侧不检查 Convert to PCB）。
- **中文消息模板（逐字）**：
  - `原理图器件 {comp.designator or comp.id} 封装缺失（Footprint='{fp_uuid}'）`
  - `PCB 元件 {comp.designator or comp.id} 封装缺失（Footprint='{fp_uuid}'）`
- **证据字段**：`{scope, footprint_uuid}`。
- **扩展适配**：**部分适合**。封装「是否绑定」可用器件属性直接判；但 RC3 语义还要求封装 uuid 在封装库索引中有效（悬空引用也报），扩展侧需能查询封装库或退化为「非空即通过」并显式披露口径差异。

### 1.4 W001 丝印压焊盘 / 丝印出板框（warning，默认开）

- **rule_key**：`silkscreen_clearance`；`pad_margin_mm = 0.05`，`outline_margin_mm = 0.0`。
- **触发逻辑**：丝印包围盒 `[min_x_mm..max_y_mm]`（IR 已按 origin/angle 算好）。焊盘盒 = 中心 ± `max(width_mm,0.1)/2 + pad_margin`（高同理）。层匹配：焊盘层 12(Multi) 恒冲突；丝印层 3(TopSilk) 只与焊盘层 1 冲突；层 4(BottomSilk) 只与层 2 冲突。严格相交判定（边界相切不算）：`not (ax2<=bx1 or ax1>=bx2 or ay2<=by1 or ay1>=by2)`。出板框：丝印盒任一边超出板框盒（内缩 outline_margin）即报。**每条丝印每类问题只报一条**（命中即 break）。
- **中文消息模板（逐字）**：
  - `丝印 '{silk.text}' 压到焊盘 {pad.component_designator or '独立焊盘'}:{pad.num or pad.id}`
  - `丝印 '{silk.text}' 超出 PCB 板框边界`
- **证据字段**：`{issue: "silk_on_pad"|"silk_out_of_board", silk_text, pad_id?}`；location 取丝印坐标。
- **扩展适配**：需丝印对象包围盒 + 全部焊盘几何 + 板框，**中等成本**；若扩展 API 能取到这些图元可移植，否则留给离线引擎。

### 1.5 E004 走线宽度与电流不匹配（error，默认开）

- **rule_key**：`track_width_current`；`default_min_width_mm = 0.15`，`copper_oz = 1.0`，`temp_rise_c = 10.0`；默认 `net_rules = [{pattern: r"^(VCC|VDD|VBUS|VIN|5V|12V|24V|PWR.*)$", current_a: 1.0, min_width_mm: 0.30}]`（pattern 忽略大小写，`re.search`）。
- **触发逻辑**：仅 `type in ("LINE","ARC")` 走线。required = max(default_min, 所有命中网络规则的要求)；规则未给 min_width_mm 时按 **IPC-2221 外层公式**估算：`area_sq_mils = (I / (0.048 * ΔT^0.44))^(1/0.725)`，`thickness_mils = oz * 1.378`，`width_mm = round(area/thickness * 0.0254, 4)`。`width_mm + 1e-6 < required` → 报。
- **中文消息模板（逐字）**：`网络 '{net_name or '(无网络)'}' 走线线宽 {width_mm:.3f}mm 小于要求最小线宽 {required_mm:.3f}mm`，命中电流 >0 时追加 `（对应载流 {matched_current}A）`。
- **证据字段**：`{track_id, actual_width_mm, required_min_width_mm, current_a, violation_kind}`；`violation_kind = "width_policy_violation"`（配置策略）或 `"estimated_ampacity_warning"`（IPC 估算）。
- **扩展适配**：需走线集合（net/width/type）；若 API 可枚举走线则**可移植**（公式纯算术）；否则离线。

### 1.6 W002 BOM 汇总与 LCSC C 号缺失（warning，默认开）

- **rule_key**：`bom_and_lcsc_part`；`lcsc_pattern = r"^C\d+$"`（`re.match`）；`respect_add_into_bom = True`。
- **触发逻辑**：原理图 `kind=="device"`；`Add into BOM`（实例 `add_into_bom` 优先，其次器件库属性，默认 "yes"）为 "no" 跳过。**实例级 Supplier Part ATTR 优先于器件库 META**（RC3 修复真实工程误报）；`supplier_part` strip 后不匹配 `^C\d+$` → 报。同时产出 BOM 汇总：分组键 = `(device_title, supplier_part, footprint_ref)`；`value` 实例级优先于库 META（RC3 M4 修复，来源不明保持空不编造）；`manufacturer_part` 同理实例优先。
- **中文消息模板（逐字）**：`器件 {des}（{dev_title or '未知型号'}）缺少有效的立创商城 LCSC C 号（当前: '{supplier_part}'）`
- **证据字段**：`{device_title, supplier_part}`。BOM 行字段：`device_title / value / manufacturer_part / lcsc_part / footprint_uuid / quantity / designators[]`，按 `(lcsc_part or "ZZZ", device_title)` 排序。
- **扩展适配**：**最适合**当前器件集合直接判定（读 Supplier Part 属性 + 正则）。注意实例属性 > 器件库属性的优先级必须保留。

### 1.7 E005 原理图与 PCB 位号不一致（error，默认开）

- **rule_key**：`sch_pcb_consistency`；`respect_convert_to_pcb = True`；`check_missing_in_pcb` / `check_extra_in_pcb` 默认开。
- **触发逻辑**：**纯原理图工程（IR pcb.documents 为空）整体跳过**。有效位号 = 非空字符串且不以 `?` 结尾（缺失/未编号归 E002 管）。原理图侧尊重 Convert to PCB=no。**按 board_uuid 分板比较**（关联不明的器件不参与跨板误比）：每板 `sch_set - pcb_set` → missing_in_pcb；`pcb_set - sch_set` → extra_in_pcb。
- **中文消息模板（逐字）**：
  - `原理图器件 {des} 未出现在 PCB 中（漏同步或位号不一致）`
  - `PCB 元件 {des} 在原理图中没有对应器件（多余元件或位号不一致）`
- **证据字段**：`{scope: "missing_in_pcb"|"extra_in_pcb", component_id, board}`。
- **扩展适配**：**适合**，但需同时拿到原理图与 PCB 两侧器件集合及板级关联；单侧 PCB 集合只能做半边。

### 1.8 W003 PCB 板框缺失（warning，默认开）

- **rule_key**：`board_outline_missing`。
- **触发逻辑**：`pcb.documents` 非空且 `pcb.board_outlines` 为空 → 对每个 PCB 文档各报一条。
- **中文消息模板（逐字）**：`PCB '{doc.title}' 缺少板框（BOARD_OUTLINE），丝印出板框等检查无法执行`
- **证据字段**：`{pcb: doc.title}`；location 仅 file。
- **扩展适配**：**适合**（板框层是否有对象即可判定）。

### 1.9 E006 走线铜边间距预检查（error，默认开，有限几何范围）

- **rule_key**：`clearance`；`min_clearance_mm = 0.15`。
- **触发逻辑（精确）**：仅 **LINE↔LINE**。层集合：layer 12(Multi) 视为同时存在于 1 与 2；layer 1/2 取自身；其余层忽略。网络未知/空 → unknown 类，**不判异网**（未分配网络归 E001）；同网放行。铜边距离 = `max(0, 线段最短距离 − width_a/2 − width_b/2)`；`< thr − 1e-9` → 报。线段距离：规范相交（叉积方向判定）返回 0，否则四端点-线段距离取最小。性能：按 bbox min_x 排序 + x 轴扫描剪枝 + bbox 间距下界剪枝（结果集合不变）。ARC/矩形焊盘/铺铜/槽孔/拼板实例**显式不覆盖**；无 LINE 时静默返回空（NA 语义）。
- **中文消息模板（逐字）**：`网络 '{net_a}' 与 '{net_b}' 走线铜边间距 {dist:.3f}mm 小于阈值 {thr:.3f}mm（LINE:{id_a} ↔ LINE:{id_b}，层 {shared[0]}）〔有限几何范围的离线 DFM 预检查，不替代投板前完整 DRC〕`
- **证据字段**：`{pair_ids, net_a, net_b, layer_id, distance_mm, threshold_mm, file_a, line_a, file_b, line_b, scope: "LINE↔LINE 有限几何预检查"}`；location = 两线段中点均值（round 6）。
- **扩展适配**：全量走线几何 + O(n²) 剪枝计算，**不适合**轻量器件集合判定；建议留给离线引擎或官方 DRC（见 §7.2 官方 DRC API 边界）。

### 1.10 W004 孔环不足（warning，默认开，同心圆形孔子集）

- **rule_key**：`annular_ring`；`min_annular_ring_mm = 0.15`。
- **触发逻辑**：焊盘：`plated==false` 或 `pad_type=="HOLE"` 跳过（NPTH/无铜孔）；孔宽/高 ≤0 跳过（无孔表贴）；`|hw−hh|>1e-9` 跳过（槽孔）；盘宽/高 ≤0 或 `|w−h|>1e-9` 跳过（非圆）；`ring=(w−hw)/2 < thr−1e-9` → 报。VIA：`type=="VIA"` 且 via/hole 直径 >0，`ring=(vd−hd)/2`。偏心：IR 无孔偏移字段，同心为默认假设（未来提供偏移时偏心跳过）。
- **中文消息模板（逐字）**：
  - `焊盘 {pad.component_designator or '独立焊盘'}:{pad.num or pad.id} 孔环 {ring:.3f}mm 小于最小孔环 {thr:.3f}mm（外径 {w:.3f}mm，孔 {hw:.3f}mm）`
  - `过孔 {trk.id} 孔环 {ring:.3f}mm 小于最小孔环 {thr:.3f}mm（外径 {vd:.3f}mm，孔 {hd:.3f}mm）`
- **证据字段**：焊盘 `{kind:"pad", pad_id, ring_mm, threshold_mm, pad_diameter_mm, hole_diameter_mm}`；过孔 `{kind:"via", track_id, ring_mm, threshold_mm, via_diameter_mm, hole_diameter_mm}`。
- **扩展适配**：需焊盘/过孔尺寸几何，**中等成本**；阈值必须允许用户按工艺配置（380 孔环告警调查结论：默认 0.15mm 比常见 0.108mm 过孔工艺更严，属配置不匹配而非误报，见 §7）。

### 1.11 W005 测试点覆盖统计建议（info，**默认关闭**，precision 档开启）

- **rule_key**：`testpoint_coverage`；`net_patterns = [r"^(VCC|VDD|VBUS|VIN|5V|12V|3V3|GND)$"]`（忽略大小写）。
- **触发逻辑**：对匹配且有焊盘的网络，若不存在可触达点（`source=="standalone"` 且层 ∈ {1,2,12} 且 plated 且非 HOLE 的焊盘，或挂该网络的 VIA）→ 逐网络报 info。措辞为「未识别到显式测试点」，**不宣称不可测试**，不阻断 passed。
- **中文消息模板（逐字）**：`网络 '{net}' 未识别到显式测试点（独立焊盘或过孔），建议评估添加测试点〔统计建议，不阻断〕`
- **证据字段**：`{net_name, pad_count, standalone_pad_count, via_count, suggestion_type: "statistical"}`。
- **扩展适配**：需焊盘来源分类与过孔集合；统计建议级，优先级低。

### 1.12 工艺档覆盖值（rules_config.py PROFILES，逐字）

| 档 | 覆盖 |
|---|---|
| `jlcpcb-standard` | `{}`（等同默认） |
| `jlcpcb-precision` | W001 pad/outline margin 均 0.10；E004 default 0.10、电源网 pattern 同上但 current 0.5A / min_width 0.12；E006 阈值 0.09；W004 阈值 0.10；W005 enabled=true |
| `prototype-relaxed` | E001 容差 1.0；W001 关闭；E004 default 0.10 且 net_rules=[]；W002 关闭；E006 阈值 0.10；W004 阈值 0.10 |

### 1.13 扩展适配性小结（「当前 PCB 器件集合」直接判定）

| 分级 | 规则 |
|---|---|
| **直接可判**（器件/焊盘属性集合即可） | E002（PCB 侧）、W002、W003、E001 子检查 2/3（未分配网络焊盘、单端网络）、E003（PCB 侧，退化为非空判定需披露） |
| **需两侧集合**（sch+pcb 器件） | E002（sch 侧）、E005、E003（sch 侧，含 Convert to PCB 语义） |
| **需完整图元几何**（可移植但成本高） | W001、E004、W004、W005 |
| **不适合轻量移植**（离线解析/官方 DRC 更合适） | E001 子检查 1（原理图导线坐标几何）、E006（全量 LINE 对计算） |

---

## 2. material_snapshot.py 可信物料快照（逐字数据）

### 2.1 模块语义（material_snapshot.py  docstring 逐字要点）

> 不构建大规模器件数据库，不强制联网，不破坏离线核心。用户/CI 提供本地可信物料快照（来源 URL、查询时间、厂商、型号、封装、阻值/容值、容差等），工具据此做确定性采购规格判定。快照内容哈希校验：防止修改规格后静默改变验收结果。**无充分可信来源 → INCONCLUSIVE；已有权威证据表明不一致 → FAIL。不猜测 C 号/料号电气规格，不自动替换生产物料。**

- `SNAPSHOT_SCHEMA = "eprj3-doctor.material-snapshot/v1"`。
- 快照结构：`{schema_version, sources[], parts{C号→条目}, snapshot_sha256}`；parts 以**供应商编号（LCSC C 号）为键**。
- **内容哈希算法**：`sha256( json.dumps({"parts": parts, "sources": sources}, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") )`（规范化 JSON，与文件字节哈希不同）。
- `load_snapshot(path, expected_sha256=None)` 三重校验，错误消息逐字：
  1. schema 不符 → `物料快照 schema 不支持: {schema_version}`
  2. 重算哈希 ≠ 文件内登记哈希 → `物料快照内容哈希不符（内容被改动）`
  3. 重算哈希 ≠ 调用方独立锚定值 → `物料快照与调用方独立锚定的哈希不符`
  校验通过后注入 `data["_verified_sha256"]`。
- `lookup_part(snapshot, supplier_part)`：supplier 为空 → None；否则 `parts.get(supplier_part)`（**精确键匹配，无模糊/猜测**）。

### 2.2 快照整体版本/哈希标识

- 正式快照文件：`docs/rc3/evidence/material-snapshot/lcsc-resistors.json`（59 行）。
- `schema_version`: `eprj3-doctor.material-snapshot/v1`
- **`snapshot_sha256`（内容哈希，逐字 64 位）**：`2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c`
- 文件字节 SHA256（pretty-print 文件整体，供对照）：`BF0208443F2ACFC6EB3E00F8D6846B0A860E26A80B09FC2ED36AF92F991207A7`。
- 副本 `docs/rc3/evidence/crossdoc-abcd-experiment/resistors.json` 与正式快照**字节级相同**（实测两者文件 SHA256 一致）。
- 构建脚本 `scripts/rc3_build_material_snapshot.py` 用 `datetime.now(timezone.utc)` 生成 queried_at——**重跑会改变时间戳从而改变内容哈希**；移植/CI 必须锚定上面冻结的 `2851957c…`，不要重生成。

### 2.3 全部条目（逐字，共 3 条，均为贴片电阻）

**sources 数组（逐字）**：

| url | queried_at | method | note |
|---|---|---|---|
| `https://www.lcsc.com/product-detail/C23186.html` | `2026-12-16T15:23:57Z` | `web_search 独立复核` | `0603WAF5101T5E 5.1kΩ` |
| `https://www.lcsc.com/product-detail/C23189.html` | `2026-12-16T15:23:57Z` | `web_search 独立复核` | `0603WAF5601T5E 5.6kΩ` |
| `https://www.lcsc.com/product-detail/C25804.html` | `2026-12-16T15:23:57Z` | `web_search 独立复核` | `0603WAF1002T5E 10kΩ` |

**parts（逐字全字段）**：

| 键 | manufacturer_part | manufacturer | value | tolerance | package | category | power | source_url | queried_at |
|---|---|---|---|---|---|---|---|---|---|
| `C23186` | `0603WAF5101T5E` | `UNI-ROYAL` | `5.1k` | `±1%` | `0603` | `resistor` | `100mW` | `https://www.lcsc.com/product-detail/C23186.html` | `2026-12-16T15:23:57Z` |
| `C23189` | `0603WAF5601T5E` | `UNI-ROYAL` | `5.6k` | `±1%` | `0603` | `resistor` | `100mW` | `https://www.lcsc.com/product-detail/C23189.html` | `2026-12-16T15:23:57Z` |
| `C25804` | `0603WAF1002T5E` | `UNI-ROYAL` | `10k` | `±1%` | `0603` | `resistor` | `100mW` | `https://www.lcsc.com/product-detail/C25804.html` | `2026-12-16T15:23:57Z` |

> 快照**只有这 3 条**，没有电容/电感条目。`category` 决定量纲上下文：`{"resistor":"resistance","capacitor":"capacitance","inductor":"inductance"}`。首版可靠支持范围 = 贴片电阻（KNOWN_LIMITATIONS 明确）。

### 2.4 「未知/待核实」判定语义（evaluate_material_spec，与断言同语义）

输入：`supplier`（工程供应商编号）、`manufacturer`（工程制造商型号）、`design_value`（设计标称值）、`part`（快照条目或 None）。返回 `{overall, reason, correspondence, value_match, compare_status, trusted_manufacturer_part, trusted_value, source_url, queried_at}`。判定阶梯（逐字 reason）：

| 条件 | overall | reason | correspondence / value_match |
|---|---|---|---|
| `part is None`（快照无该 C 号权威记录） | `inconclusive` | `no_trusted_source_for_supplier` | `unknown` / `unknown` |
| manufacturer 与 part.manufacturer_part 均非空且不等 | `fail` | `supplier_manufacturer_mismatch` | `mismatch` |
| manufacturer 为空 | `inconclusive` | `manufacturer_part_missing` | `missing` |
| 电气比较 `dimension_mismatch` | `fail` | `material_dimension_mismatch` | — / `mismatch` |
| 电气比较 `not_equal` | `fail` | `material_value_mismatch` | — / `mismatch` |
| 电气比较 invalid/inconclusive（无法归一/量纲未证实） | `inconclusive` | `value_uninterpretable` | — / `uninterpretable` |
| 其余（对应一致 + 值相等） | `pass` | `procurement_spec_matches_design` | `match` / `match` |

correspondence 细节：manufacturer 非空且 part 有 manufacturer_part → 相等 `match` / 不等 `mismatch`；manufacturer 为空 → `missing`；manufacturer 非空但 part 无 manufacturer_part → 保持 `unknown`。value_match 由 `compare_electrical(part.value, design_value, context_category=cat_dim)` 映射：equal→match；not_equal/dimension_mismatch→mismatch；其余→uninterpretable。

**核心纪律**：一致 ≠ 已核实电气参数；无可靠来源一律保持 inconclusive/unverified，绝不猜测 C 号电气参数，绝不自动替换生产物料。

---

## 3. component_review.py 三方采购身份对照逻辑

### 3.1 数据模型与有效值优先级

审查链：`Board → PCB 元件 → 对应原理图器件 → 属性记录 → BOM 采购身份 → 可验证物料规格`。对每个位号汇总 **原理图 / PCB / BOM** 三方有效属性。

- **有效值优先级（逐字语义）**：`实例级 ATTR > 器件库 META`；来源不明保持空，不编造数值。`_effective_value(comp, devices)`：`comp.value` 非空 → `(value, "instance_attr")`；否则器件库 `attributes.Value` 非空 → `(value, "device_library")`；否则 `(None, "missing")`。
- 属性读取 `_attr(comp, key, dev_key)`：实例字段（`manufacturer_part` / `supplier_part`）优先，回退器件库 `Manufacturer Part` / `Supplier Part`。
- BOM 行：`attach_bom(ir, bom_summary)` 把体检 BOM 挂到 IR 副本的 `_bom`（不改原 IR）；按位号在 `g.designators[]` 中查找首个命中行。

### 3.2 一致性五态（docstring 逐字）

```
consistent             一致（两侧有效值归一后相等）
confirmed_inconsistent 已确认不一致（两侧有效值归一后不等）
missing                缺失（一侧或两侧无有效值）
unverified             暂时无法验证（值无法可靠归一/身份歧义）
not_applicable         不适用
```

- **标称值比较 `_norm_status(sch_val, pcb_val)`**：两侧皆 None 或一侧 None → `missing`；否则 `compare_electrical`：`equal` → `consistent`（detail 带 normalized）；`not_equal`/`dimension_mismatch` → `confirmed_inconsistent`（带 reason）；`invalid`/`inconclusive`（非数值型号/文本）→ **退化为字符串精确比较**（strip 后相等 → `consistent`，detail.compare="string_exact"；不等 → `unverified`）。
- **身份字段比较 `_simple_status(a, b)`**（manufacturer_part / supplier_part / footprint 通用）：任一为 None → `missing`；`str(a).strip() == str(b).strip()` → `consistent`；否则 `confirmed_inconsistent`。**不做归一化、不做模糊匹配**。
- **目标解析 `_find_comp`**：按 designator 精确相等筛候选；给 board 时按 `board_uuid == board or pcb == board` 过滤（过滤后非空才采用）；唯一 → ok；0 个 → not_found；>1 → **ambiguous**。

### 3.3 无数据/歧义时的返回（逐字）

- 任一侧 ambiguous → `{"found": False, "designator": des, "reason": "ambiguous_designator", "suggestion": "指定 board 消除同名位号歧义"}`
- 两侧都找不到 → `{"found": False, "designator": des, "reason": "component_not_found"}`
- 找到时返回 `{found, designator, board_uuid, schematic{value,value_source,manufacturer_part,supplier_part,footprint_uuid,file,line}, pcb{...}, bom{value,lcsc_part,manufacturer_part,device_title}|null, consistency{value,manufacturer_part,supplier_part,footprint}, procurement_risk, procurement_change_risk, baseline_compare, procurement_note, semantics}`。
- `procurement_note`（风险为真时逐字）：`属性值已变但供应商编号/制造商型号未变 → 采购一致性待核实（需要可靠物料规格来源才能确定性判定）`
- `semantics`（逐字）：`instance_attr > device_library；无可靠物料规格来源时采购判定保持 unverified，不猜测料号电气参数`

### 3.4 两个采购风险标志（精确布尔逻辑）

```
procurement_risk =
    (value.status == "confirmed_inconsistent")
    AND (_simple_status(sch_sp, pcb_sp) == "consistent")
    AND (_simple_status(sch_mp, pcb_mp) == "consistent")
```

即：**值已确认不一致，但供应商编号与制造商型号两侧都一致** → 采购一致性风险/待核实。

基线→当前变更风险（`baseline_ir` 提供时，核心逻辑非实验脚本）：

```
b_val  = baseline PCB 有效值，若 None 回退 baseline 原理图有效值
b_sp   = baseline PCB supplier_part，若空回退 baseline 原理图
b_mp   = baseline PCB manufacturer_part，若空回退 baseline 原理图
cur_val = 当前 pcb_val，若 None 回退 sch_val
cur_sp  = pcb_sp or sch_sp ；cur_mp = pcb_mp or sch_mp
value_changed     = (_norm_status(b_val, cur_val).status == "confirmed_inconsistent")
identity_unchanged = (_simple_status(b_sp, cur_sp) == "consistent"
                      AND _simple_status(b_mp, cur_mp) == "consistent")
procurement_change_risk = value_changed AND identity_unchanged
```

`baseline_compare` 输出 `{baseline_value, current_value, baseline_supplier, current_supplier, baseline_manufacturer, current_manufacturer, value_changed, identity_unchanged}`。

### 3.5 可移植判定伪代码（TypeScript 扩展可直接照搬）

```text
function reviewComponent(ir, designator, board?, baselineIr?):
  sch = findUnique(ir.schematics.components, designator, board)   # 歧义→ambiguous
  pcb = findUnique(ir.pcb.components, designator, board)
  if sch.ambiguous or pcb.ambiguous: return {found:false, reason:"ambiguous_designator"}
  if sch.none and pcb.none:          return {found:false, reason:"component_not_found"}

  schVal = effectiveValue(sch, ir.devices)   # 实例 value > 器件库 Value > null
  pcbVal = effectiveValue(pcb, ir.devices)
  valueStatus = normStatus(schVal, pcbVal)   # 电气归一比较，文本退化为 strip 精确比较

  sp = {sch: attr(sch,"supplier_part","Supplier Part"), pcb: attr(pcb,...)}
  mp = {sch: attr(sch,"manufacturer_part","Manufacturer Part"), pcb: attr(pcb,...)}
  fp = {sch: sch?.footprint_uuid, pcb: pcb?.footprint_uuid}
  bomRow = ir._bom?.find(g => designator in g.designators)

  procurementRisk = valueStatus=="confirmed_inconsistent"
                    && simpleStatus(sp.sch,sp.pcb)=="consistent"
                    && simpleStatus(mp.sch,mp.pcb)=="consistent"

  if baselineIr:
    # 按 §3.4 公式计算 procurement_change_risk（PCB 优先、原理图回退）
  return {found:true, schematic:{...}, pcb:{...}, bom:bomRow,
          consistency:{value,manufacturer_part,supplier_part,footprint},
          procurement_risk, procurement_change_risk, procurement_note, ...}

# 权威物料判定（快照存在时）另行调用 evaluate_material_spec（§2.4），
# supplier/manufacturer/design_value 均取 PCB 优先、原理图回退。
```

**分级口径**：身份字段不一致 = `confirmed_inconsistent`（确定性 FAIL 级证据）；身份缺失 = `missing`（INCONCLUSIVE 级，不得当通过）；值不一致但身份未变 = 风险标志（待核实，不是 FAIL）；无快照权威记录 = `unverified/inconclusive`。

---

## 4. design_tests.py：18 种断言中与采购/跨文档相关的断言

### 4.1 全部 18 种断言（SUPPORTED_ASSERTIONS 逐字名单）

`component_exists`、`component_count`、`component_value_equals`、`sch_pcb_value_consistent`、`procurement_identity_consistent`、`procurement_spec_matches_design`、`pin_net_consistency`、`component_unchanged`、`footprint_unchanged`、`position_unchanged`、`board_outline_unchanged`、`preserve_pad_net`、`no_unexpected_deletions`、`no_new_findings`、`pad_distance_max`、`track_width_min`、`via_count_change`、`net_track_length_max`。

需基线集合 `_NEEDS_BASELINE`：`component_unchanged / footprint_unchanged / position_unchanged / board_outline_unchanged / no_unexpected_deletions / no_new_findings / via_count_change`。

五态：`PASS / FAIL / INCONCLUSIVE / ERROR / SKIP`；聚合优先级 **FAIL > ERROR > INCONCLUSIVE > PASS**；退出码 0=PASS、1=FAIL（strict 下 INCONCLUSIVE/ERROR 亦 1）、2=规格/用法错误、3=无 FAIL 但有 INCONCLUSIVE/ERROR。基线完整性/绑定校验失败 → 全部测试 ERROR + exit 2 阻断（strict=false 也不 PASS）。

### 4.2 相关断言判定语义（逐字 reason 码）

#### (a) `sch_pcb_value_consistent` —— 跨文档标称值一致（M4）

调用 `review_component`（§3），取 `consistency.value.status`：

| value.status | 结果 | reason |
|---|---|---|
| `consistent` | PASS | `sch_pcb_value_consistent` |
| `confirmed_inconsistent` | FAIL | `sch_pcb_value_inconsistent`（suggestion：`同步原理图与 PCB 标称值（单侧改值未传播）`） |
| 其余（missing/unverified） | INCONCLUSIVE | `sch_pcb_value_unverified` |
| 器件不存在 | FAIL | `component_missing` |
| 位号歧义 | INCONCLUSIVE | `ambiguous_designator` |

evidence：`{kind:"cross_document_value", schematic, pcb, bom?}`；actual 带 `procurement_risk`。

#### (b) `procurement_identity_consistent` —— 采购身份一致（M4）

取 `consistency.supplier_part` 与 `consistency.manufacturer_part` 两侧状态：

| 条件 | 结果 | reason |
|---|---|---|
| sp 或 mp 任一 `confirmed_inconsistent` | FAIL | `procurement_identity_inconsistent`（suggestion：`同步原理图与 PCB 的供应商编号/制造商型号`） |
| sp 或 mp 任一 `missing` | INCONCLUSIVE | `procurement_identity_missing`（suggestion：`采购身份缺失，需补充核实`） |
| 其余 | PASS | `procurement_identity_consistent` |

docstring 纪律（逐字）：**一致≠物料电气参数已核实**；值改变但采购身份未变时另由 `review_component.procurement_risk` 标记待核实；不猜测 C 号/料号电气参数。

#### (c) `procurement_spec_matches_design` —— 权威物料规格（M4，基于本地可信快照）

参数：`target.designator`、`material_snapshot`（路径，相对规格目录解析）、`expected_snapshot_sha256`（可选独立锚定）、`rel_tol`（可选显式用户容差）。判定阶梯（**顺序即优先级**）：

1. 未给快照路径 → INCONCLUSIVE `no_material_snapshot`
2. `load_snapshot` 抛 ValueError/OSError（哈希不符/不可读）→ **ERROR** `material_snapshot_integrity`（验收阻断）
3. 器件不存在（PCB 优先、原理图回退后仍无）→ FAIL `component_missing`
4. `lookup_part(snap, supplier)` 为 None → INCONCLUSIVE `no_trusted_source_for_supplier`（suggestion：`快照无 {supplier} 的权威记录，保持待核实`）
5. manufacturer 非空且 ≠ part.manufacturer_part → FAIL `supplier_manufacturer_mismatch`（suggestion：`供应商 {supplier} 官方对应 {part.manufacturer_part}，与工程 {manufacturer} 不符`）
6. manufacturer 为空 → INCONCLUSIVE `manufacturer_part_missing`
7. `compare_electrical(part.value, design_raw, context_category=cat_dim, rel_tol)`：
   - `dimension_mismatch` → FAIL `material_dimension_mismatch`
   - `invalid`/`inconclusive` → INCONCLUSIVE `value_uninterpretable`
   - `not_equal` → FAIL `material_value_mismatch`（suggestion：`权威物料 {supplier} 为 {part.value}，与设计 {design_raw} 不符`）
   - `equal` → PASS `procurement_spec_matches_design`

evidence：`{kind:"material_spec", supplier_part, trusted_manufacturer_part, trusted_value, source_url, queried_at}`；actual 带 `snapshot_sha256`（_verified_sha256）、`design_dimension`、`material_dimension`、`compare_status`。design_raw 取 PCB 有效值优先、原理图回退（实例 ATTR > 器件库）。

#### (d) `component_value_equals`（scope=both 时即「跨文档标称值一致改值」断言）

- `scope ∈ {pcb(默认), schematic, both}`；`field` 默认 "value"，PCB 侧可取 `manufacturer_part`/`supplier_part`/attrs 任意键。
- expected_value 无法归一 → INCONCLUSIVE `expected_value_uninterpretable`；位号歧义 → INCONCLUSIVE `ambiguous_designator`。
- 逐侧比较（compare_electrical，支持 rel_tol / context_category）：equal→pass；not_equal/dimension_mismatch→fail；其余→unverified；器件缺失→missing。
- 聚合：全 missing → FAIL `component_missing`；任一 fail → FAIL（量纲原因 → `dimension_mismatch`，否则 `value_mismatch`）；任一 unverified/missing → INCONCLUSIVE `value_uninterpretable_or_missing`；否则 PASS `value_equal`。

#### (e) 电气比较器（electrical_value.py，移植必须保真）

- `parse_electrical`：Decimal 精确归一化；`µ/μ→u`、`Ω→R`；去尾部 ohms/farads/henry；后缀 F→capacitance、H→inductance、R→resistance（`\dR\d` 除外）；含 R → resistance；`\d+[kKM]\d+`（4K7/10K 记法）→ resistance；嵌入式乘数 `(\d+)([RkKMmpnu])(\d+)`（4K7=4.7k）；后缀乘数 `(\d*\.?\d+)([RkKMmpnu]?)`；倍率表 R=1, k/K=1e3, M=1e6, G=1e9, m=1e-3, u=1e-6, n=1e-9, p=1e-12, f=1e-15。无单位 → dimensionless，可由 context_category 解析（仅上下文明确时）。
- `compare_electrical` 状态：`equal / not_equal / dimension_mismatch / inconclusive / invalid`。两侧均物理量纲且不同 → dimension_mismatch（FAIL 级）；一侧无单位另一侧有单位：数值不同 → not_equal，数值相同但量纲未证实 → **inconclusive（不武断 PASS）**；同量纲默认 **Decimal 精确相等**（无统一绝对容差），rel_tol 为显式用户相对容差（与解析误差/制造容差分离）；NaN/Infinity/非法 → invalid。
- 修复史（P0_RECTIFICATION_ROUND6）：10kF 不得通过 10kΩ 规格（量纲）；100pF ≠ 470pF（旧 abs_tol=1e-9F=1000pF 吞没小容量差异）。**不根据位号首字母推断器件类型**。

---

## 5. studio.py 架构摘要

### 5.1 服务绑定与启动

- `serve_studio(project, *, compare=None, spec_path=None, baseline_path=None, port=8765, profile=None, config_path=None, open_browser=True)`。
- **`ThreadingHTTPServer(("127.0.0.1", port))`——仅绑定 127.0.0.1，默认端口 8765**；不上传工程；`open_browser` 默认自动开浏览器。CLI：`eprj3-doctor studio <工程> [--compare AFTER] [--spec ...] [--baseline ...] [--port 8765] [--no-browser]`。
- 启动时一次性解析 before（compare 模式另解析 after），加载 baseline/spec（spec 内相对资源按规格文件目录解析 `resolve_spec_resources`），`StudioState` 用 threading.Lock 保护写操作。

### 5.2 路由全表（studio.py 实测代码）

| 方法 | 路径 | 行为 |
|---|---|---|
| GET | `/api/health` | `{ok:true, tool_version}` |
| GET | `/api/state` | 全量状态：`meta{tool_version,mode:single|compare,project_name,boards[],spec_path,baseline_path}` + `before`(完整 IR) + `after`(IR|null) + `baseline`(inspect 摘要|null) + `spec` + `results` + `diff{semantic_diff,verified_fix}|null` + `coverage`(before) |
| GET | `/api/impact?designator=&board=` | `{net_presence, impact?}`（impact.py 关联网络/共网器件） |
| GET | `/api/review?designator=&board=&material_snapshot=` | review_component 结果 + `material_spec`（见 §5.4）；缺 designator → 400 `{error:"designator_required"}` |
| GET | `/`、`/index.html` | 包内 `studio_static/index.html`；缺失 → 500 `{error:"frontend_not_built"}` |
| GET | `/static/<rel>` | 包内静态文件；resolve 后必须仍在静态目录内（防穿越），否则 404 |
| POST | `/api/run` | body `{spec?}` → run_design_tests（compare 模式对 after，否则 before；compare 模式 before_ir 作为 regression 基线） |
| POST | `/api/spec/validate` | `{ok, errors[]}` |
| POST | `/api/spec/save` | 仅写启动时 `--spec` 指定路径；未指定 → `{error:"no_spec_path"}` |
| POST | `/api/spec/generate` | body `{designators[], locks[]}` → generate_candidate_tests 候选规格 |
| POST | `/api/export/html` | 单文件 HTML 报告 `{html}`（html_design_report.render_design_test_html） |
| 其他 | — | 404 `{error:"not_found"}` |

POST 体上限 **8MB**（`_MAX_BODY = 8*1024*1024`），超限/非法 JSON → 400 `{error:"bad_body"}`。**未实现 do_OPTIONS**（BaseHTTPRequestHandler 对未实现方法默认 501）。

### 5.3 前端静态文件位置

- 目录：`src/eprj3_doctor/studio_static/`（随 wheel 分发，pyproject package-data）。实测文件：`index.html`（25480 B）、`app.js`（85882 B）、`canvas.js`（38860 B）、`style.css`（28301 B）。原生 JS + Canvas 2D，零依赖零构建。
- 前端契约见 docs/rc3/STUDIO_GUIDE.md：真实 IR 绘制；PCB Y 轴向上需翻转；图层 ID 1=顶层铜 2=底层铜 3=顶层丝印 4=底层丝印 11=板框层 12=Multi；器件外形为焊盘推导包围盒（非精确装配外形）。

### 5.4 iframe 嵌入 / 跨源结论（逐字头部分析）

代码中发出的全部响应头：

- JSON 响应：`Content-Type: application/json; charset=utf-8`、`Content-Length`、`Cache-Control: no-store`。
- 静态文件：`Content-Type`（按扩展名）、`Content-Length`。

**没有设置 `X-Frame-Options`，没有 `Content-Security-Policy`（含 frame-ancestors），也没有任何 `Access-Control-Allow-*` CORS 头。** 结论：

1. **iframe 嵌入不被响应头阻止**（无 XFO/CSP frame-ancestors）——扩展 webview 可以直接 iframe 加载 `http://127.0.0.1:8765/`。
2. **跨源 fetch/XHR 读取 API 会被浏览器 CORS 拦截**（无 ACAO；OPTIONS 预检也无处理）——若扩展页面源不是 127.0.0.1:8765，直接 fetch `/api/*` 读不到响应。可行路径：iframe 内同源交互、扩展侧本地代理转发、或给 Studio 增加 CORS 头（属改动 Python 侧，需另行决策）。
3. 宿主 GUI 自身的 CSP 是另一层约束，与本服务响应头无关，需在扩展集成时单独验证。

### 5.5 其他移植注意点

- `/api/review` 的默认物料快照回退路径 = `Path(__file__).resolve().parents[2] / "docs/rc3/evidence/material-snapshot/lcsc-resistors.json"`——**源码 checkout 下有效；wheel 安装（site-packages）下该路径不存在**，此时不返回 material_spec，除非 query 显式传 `material_snapshot`。扩展若依赖此 API，必须显式传快照路径。
- 写操作仅限受控 spec 路径；API 不暴露任意文件读取/命令执行；静态目录防穿越。
- MCP 侧（mcp_server.py + mcp_design.py）：**13 个只读工具** = 原 6（check_project/parse_project/validate_project/list_rules/suggest_fixes/verify_fix）+ 7（inspect_baseline/validate_test_spec/run_design_tests/compare_designs/explain_test_failure/analyze_impact/review_component）。stdio 逐行 JSON-RPC 2.0；协议版本支持 2024-11-05/2025-03-26/2025-06-18；护栏：符号链接解析后越界拒绝、单文件 64MB 上限、`EPRJ3_MCP_ALLOWED_ROOTS` 允许根。`review_component` 工具带 `material_snapshot` / `baseline_project_path` 参数。扩展也可选择 spawn `eprj3-doctor mcp` 走 stdio 复用全部判定（无需 HTTP/CORS）。

---

## 6. tests/fixtures 现成 .eprj3 测试工程与演示工程

### 6.1 fixture 总表（17 个案例目录，路径相对工作树根）

| 案例 | .eprj3 路径 | 内容概述 | 预期（check 退出码 / error / warning） |
|---|---|---|---|
| `good-board` | `tests/fixtures/good-board/project/eprj3-example.eprj3` | 好板：12 器件/25 焊盘/2 条 GND LINE/2 网络（GND,VCC），全部规则通过 0 误报 | 0 / 0 / 0 |
| `floating-net` | `tests/fixtures/floating-net/project/eprj3-example.eprj3` | R1 两引脚脱离导线悬空 | 1 / 2 / 0（E001×2，kind=pin） |
| `dup-refdes` | `tests/fixtures/dup-refdes/project/eprj3-example.eprj3` | P1 中 R2 改为 R1 → 同板位号重复；PCB 侧 R2 失去对应 | 1 / 3 / 0（E002×2 kind=schematic + E005×1 R2 extra_in_pcb） |
| `silk-over-pad` | `tests/fixtures/silk-over-pad/project/eprj3-example.eprj3` | C1 丝印移到焊盘正上方 | strict 1 / 0 / 1（W001×1 kind=silk_on_pad）；非 strict 退出 0 |
| `sch-pcb-mismatch` | `tests/fixtures/sch-pcb-mismatch/project/eprj3-example.eprj3` | PCB 中 C3 改为 C99 | 1 / 2 / 0（E005：C3 missing_in_pcb + C99 extra_in_pcb） |
| `no-outline` | `tests/fixtures/no-outline/project/eprj3-example.eprj3` | 删除唯一 BOARD_OUTLINE 记录 | 0 / 0 / 1（W003×1）；strict 1 |
| `client-native-minimal` | `tests/fixtures/client-native-minimal/project/xcheck eprj3-xcheck-1797397237884.eprj3`（2490 B） | 客户端 4.1.123 API 从零原生新建：1 图页 + 1 个**未标注** 0402 器件（C9900015844，Designator=null）+ 2 独立焊盘 GND/VCC + 无板框；小写文件名 p1.esch2/pcb1.epcb2 | 1 / 5 / 1（E001×4：2 单端网络+2 悬空引脚；E002×1 未标注；W003×1） |
| `nc-minimal` | `tests/fixtures/nc-minimal/project/xcheck eprj3-xcheck-1797397237884.eprj3` | 同上 + pin1 显式 NO_CONNECT 标记：pin1 豁免、pin2 仍报 | 1 / 4 / 1（E001×3：2 pad+1 pin；E002×1；W003×1） |
| `dfm-clearance` | `tests/fixtures/dfm-clearance/project/eprj3-example.eprj3` | 好板副本 + 两条异网平行 LINE（VCC/GND 铜边间距 0.05mm）；同网近距不误报 | 1 / 1 / 0（E006×1） |
| `dfm-annular` | `tests/fixtures/dfm-annular/project/eprj3-example.eprj3` | 好板副本 + 同心圆电镀焊盘孔环 0.02mm（外径 1.524/孔 1.484mm）；同尺寸 NPTH 不报 | 0 / 0 / 1（W004×1） |
| `dfm-testpoint` | `tests/fixtures/dfm-testpoint/project/eprj3-example.eprj3` | 好板副本 + 工程根 `.eprj3doctor.json`（内容逐字：`{"rules":{"testpoint_coverage":{"enabled":true}}}`）开启 W005；VCC 无测试点报 info，GND 有独立焊盘不报 | 0 / 0 / 0（W005 info 不计 warning） |
| `multiboard-scope` | `tests/fixtures/multiboard-scope/project/eprj3-example.eprj3`（4068 B） | **合成双板**：PCB1/PCB2 + Schematic1/Schematic2（各 P1-P3）；Board1/Board2 各含 R1（跨板不报重复）；Board1 内 R2→R1 制造同板重复 | 1 / 3 / 0（E002×2 schematic R1 + E005×1 R2 extra_in_pcb；Board2 无告警） |
| `eprj3-example` | `tests/fixtures/eprj3-example/eprj3-example.eprj3` | 基础样例：3 图页 P1/P2/P3 + 2 仿真页 + PCB1 + Panel1；12 器件/25 焊盘（24 元件+1 独立）/2 LINE/2 网络 | （基准工程，EDA_CROSSCHECK 对照载体） |
| `typec-breath-led` | `tests/fixtures/typec-breath-led/typec_555_breath_led.eprj3`（1713 B） | **物料不一致演示源**（详见 §6.2） | 体检 0 error / 9 W001 warning（历史遗留丝印告警） |
| `drc-cases/01…12` | `tests/fixtures/drc-cases/<NN-name>/project/eprj3-example.eprj3` | 12 个官方 DRC 对照案例，各带 `human-truth.json`（人工真值）+ `.eprj3doctor.json`；01 例逐字：层1 平行异网 VCC/GND 宽10mil 中心距12mil → 铜边间隙 2mil(0.0508mm) < 要求 0.102mm，expected=violation | 对外口径：9 支持范围内二分类（5 检出+4 排除）+1 边界+2 范围外 |
| `real-boundary-fragmented-outline` | `tests/fixtures/real-boundary-fragmented-outline/project/fragmented-outline.eprj3`（50 B） | 解析器边界：多碎片板框（pcb/P1.epcb2） | 解析稳健性案例 |
| `real-boundary-malformed-fields` | `tests/fixtures/real-boundary-malformed-fields/project/malformed-fields.eprj3`（48 B） | 解析器边界：畸形字段（pcb/P1.epcb2 + sch/S1/P1.esch2） | 容错降级案例 |

每个常规案例带 `expected.json`（对象级 findings 断言：rule_id/designator/kind）与一键 `run.py`（退出码 0=断言全过，非「发现坏板」）。

### 6.2 typec-breath-led：物料不一致案例（扩展测试首选）

- 署名（NOTICE.md 逐字要点）：来源 `agent-eda-flow`（easyeda 官方 AI 硬件示例集），URL `https://github.com/easyeda/agent-eda-flow`，子目录 `examples/case1-555-typec-breath-led/board_eprj3`，**MIT License, Copyright (c) 2026 Jeason Liu (linxi27667)**，检索时间 2026-12-16。再分发须保留 NOTICE。
- 工程：555+Type-C 呼吸灯板，10 器件 / 26 焊盘 / 8 网络 / 0 走线 / 板框 40.64×25.4mm；J1=USB_5V_IN @(5.588, 6.096)mm，U1=NE555DR。
- **R1 采购身份本身错误（核心反例）**：Supplier Part=`C23189`（官方对应 0603WAF5601T5E，5.6kΩ），但 Manufacturer Part=`0603WAF5101T5E`（实为 C23186，5.1kΩ），Value=`5.1kΩ`。原理图与 PCB 两侧 ATTR 完全一致地错（sch P1.esch2 行 861-863；pcb PCB1.epcb2 行 552-554）。
- **R2 是工程内已验证的正确 10k 物料**：`C25804` / `0603WAF1002T5E` / `10kΩ`（D 变体的物料来源，非捏造）。
- 全部 10 器件采购身份（pcb/PCB1.epcb2 ATTR 逐字）：R1=C23189/0603WAF5101T5E；R2=C25804/0603WAF1002T5E；R3=C25819/0603WAF4702T5E；R4=C23138/0603WAF3300T5E；C1=C19702/CL10A106KP8NNNC；C2=C14663/CC0603KRX7R9BB104；D1=C72043/KT-0603G；D2=C72041/KT-0603B；U1=C46749/NE555DR；J1=C165948/TYPE-C-PWR。
- 关键对象 id：sch R1=`eb1ae846ee83c62c`，pcb R1=`699b6f3504f08517`，pcb J1=`57492103ba51e62b`（demo 脚本按 id 改 COMPONENT x）。
- 文件清单：`typec_555_breath_led.eprj3`、`pcb/PCB1.epcb2`、`sch/Schematic1/P1.esch2`、`Schematic1.ecfg`、`Schematic1.evar`、`NOTICE.md`。

### 6.3 scripts/rc3_demo_prepare.py 生成的演示工程结构

- 命令：`python scripts/rc3_demo_prepare.py [--out ../rc3-demo] [--move-mm 1.2] [--force] [--studio] [--port 8765] [--source <fixture>]`。默认源 = typec-breath-led；默认输出 = **仓库外** `../rc3-demo`；输出目录已存在且非空时拒绝（需 --force），保护用户文件。
- 生成结构：

```
<out>/
├── before/          # fixture 完整副本（shutil.copytree）
├── after-moved/     # J1 沿 +X 平移 move-mm（默认 1.2mm）：改 pcb/PCB1.epcb2 中
│                    #   id=J1 的 COMPONENT 记录 data.x += dx_mm/0.0254（round 6）
├── after-deleted/   # 删除 id=R4 的整条 COMPONENT 记录（假修复反例）
├── baseline.json    # create_baseline(before)：语义快照 + semantic_sha256
├── design-tests.json# 冻结规格（逐字）：
│                    #   T001 position_unchanged J1 tolerance_mm=0.05
│                    #   T002 no_new_findings severity=["error"]
│                    #   baseline={file:"baseline.json", sha256:<semantic_sha256>}
└── provenance.json  # 溯源：source_url=https://github.com/easyeda/agent-eda-flow，
                     #   license="MIT (Jeason Liu / linxi27667)"，
                     #   experimental 标注 after-moved/after-deleted 为受控脚本构造的错误案例，
                     #   variants 含逐文件修改行号/新旧坐标，next_commands 三条
```

- `--studio` 生成后自动 `eprj3-doctor studio before --compare after-moved --spec ... --baseline ... --port 8765`。
- 预期结果：before PASS（exit 0）；after-moved FAIL（exit 1，T001 位移 1.200mm > 0.050mm，24 倍；T002 仍 PASS——9 条历史 W001 不算新增）；after-deleted FAIL（no_unexpected_deletions + no_new_findings）。
- 姊妹实验 `scripts/rc3_crossdoc_experiment.py`（自包含 A/B/C/D/control，默认输出仓库外 `../rc3-crossdoc-repro`）：A=原始；B=仅 PCB Value→10kΩ；C=两侧 Value→10kΩ 但采购身份仍 C23189；D=两侧 Value+Manufacturer+Supplier 同步到 C25804/0603WAF1002T5E/10kΩ；control=复制 A。冻结 7 条规格 T001-T007（position J1 / sch_pcb_value_consistent R1 / component_value_equals R1=10k scope=both context_category=resistance / footprint U1 / no_unexpected_deletions / procurement_identity_consistent R1 / procurement_spec_matches_design R1 + material_snapshot="resistors.json" + expected_snapshot_sha256）。结论标志：A/B/C 采购 FAIL、D 全 PASS 7/7、control FAIL、D 指纹≠A、`crossdoc_closed_loop=True`。

---

## 7. RC3 已知限制与官方 DRC 边界结论

### 7.1 docs/rc3/KNOWN_LIMITATIONS.md（全部要点，忠实转述）

**解析与几何**：器件本体无精确 courtyard/装配外形 IR（画布用焊盘中心±尺寸推导包围盒，标注「非精确装配外形」）；板框曲线/贝塞尔（path 含 A/C/Q/B/S/T）标记 curve/unknown，`board_outline_unchanged` 对其返回 INCONCLUSIVE，不以外接矩形冒充轮廓等价；多碎片板框 = 并集 bbox + 逐碎片 geometry；铺铜/REGION/POUR/FILL 未建模，不参与语义快照与断言；ARC 走线含 start/end/扫掠角，复杂圆弧参数缺失时降级披露。

**电气与网络**：原理图连通性为受保护子集（sch_electrical_guard），非完整网表等价；`preserve_pad_net` 对纯改名（连通分区不变）在 semantic_diff 标 rename_only，但断言层 expected_net 不匹配仍 FAIL（需用户确认 intentional 改名后更新 expected_net）；引脚级 Component→Pin→Net→Pad→Track 完整映射未交付；多板/多页/层次/隐藏引脚/多单元器件的完整作用域隔离为渐进扩展项。

**设计测试**：`no_new_findings` 依赖基线 findings 稳定指纹，配置不一致 → INCONCLUSIVE 披露；依赖规则被关闭 → INCONCLUSIVE（不得通过）；无法归一的值（颜色/文本）→ INCONCLUSIVE 不猜测；同名跨板歧义 → INCONCLUSIVE 提示 target.board；spec.baseline.sha256 仅检测基线被单独改动，**真正信任锚点需调用方/CI 独立保管**。

**M4 语义边界**：pad_distance_max 判**焊盘中心直线距离**（approx_copper_edge_mm 仅近似披露不作判定）；track_width_min/net_track_length_max 仅统计已识别 LINE/ARC，无走线 → INCONCLUSIVE；长度 = LINE 段和（不含 ARC 弧长积分）；via_count_change 需基线；不在缺乏输入时推导电流/阻抗/SI/PI。引脚拓扑已交付可靠子集（并查集、板级隔离、component_id 身份、集合聚合顺序无关）：网络多重集差异 → FAIL；多重集相同但引脚号↔焊盘号映射不符（非极性器件，如 good-board C1）→ INCONCLUSIVE；多板同位号/重复/身份不明 → 保守 INCONCLUSIVE。**采购物料规格首版可靠支持贴片电阻（category=resistor）**；无快照/无权威记录 → INCONCLUSIVE；权威证据不一致 → FAIL；不自动替换生产物料；快照需用户/CI 提供并独立锚定哈希。**官方网表交叉验证局限**：lceda-pro 4.1.123 headless 下 sch_Netlist/pcb_Net.getNetlist 返回空，sch_SourceNetlist.getNetlistInRegion 未实现，需可见/在线渲染会话（已如实记录，不伪造）。**基线对解析语义敏感**：semantic_sha256 覆盖 BOM/属性等解析语义，解析改进会改变快照哈希使旧基线绑定失效（信任校验正确阻断，报 before_snapshot_binding_mismatch / baseline_content_hash_mismatch）；解析器升级后需重生成基线并更新绑定。

**Studio**：仅 127.0.0.1；写操作仅受控 spec 路径；未覆盖数据显式显示「未覆盖」不虚构；大型工程性能为持续项。

**验证边界**：离线 DFM 为有限几何范围预检查，**不替代投板前完整官方 DRC**；宣称官方 DRC 通过必须真实调用客户端并保存原始结果。

### 7.2 docs/EDA_CROSSCHECK.md 与官方 DRC/客户端的边界结论

- **计数口径交叉验证（4.1.123.e61f456f，build v41.2.1-jlc-sa-win-x64.6）**：9 项核心 summary 指标（图页 3 / 真实器件 12 / 原始器件 21 / sch 网络 2 / PCB 文档 1 / 元件 12 / 焊盘 25 / LINE 走线 2 / PCB 网络 2）+ 全局唯一网络 2，离线解析与客户端逐项一致。
- **两个取数陷阱**：① `sch_PrimitiveComponent.getAll(undefined, true)`（allSchematicPages=true）会把**仿真文档**计入（27≠21：多 4 个 U1/U2 part + 2 个 sheet），应以逐页计数/设计树为准；解析器只统计 docType=="SCH_PAGE" 正确。② `pcb_PrimitivePad.getAll()` **已含元件焊盘**（25=24 元件+1 独立），勿与 getAllPinsByPrimitiveId 求和重复累加。
- **网表格式**：getNetlist('JLCEDA') 为 JSON，components 是对象映射、连接在 pinInfoMap、无顶层 nets；Protel2 为按网络分块文本；两者字段集不同不能互替。
- **未标注器件兼容修复（§11.7）**：客户端原生工程实例级 Designator ATTR 落盘为 null（运行时 U? 是占位符不落盘）；解析器已新增「带 Device 库引用即判 device」分支，修复后该工程 findings 3→6（新增 E002×1 + E001×2），官方样例 12/21 计数不变。
- **官方 DRC API 探针（§13，结论：可用）**：`pcb_Drc.checkDetailed({includeGroups:true})` / `getDrcResult` / `getAllRuleConfigurations` 在 4.1.123 headless 实测功能完整（方法标 beta）。状态机：`state ∈ {notChecked, checking, passed, failed, incomplete}`；**`failedItems>0` 或 incomplete 时结果不完整，checkDetailed 抛 INCOMPLETE_RESULT，不得把空 violations 当通过**。违规明细可映射图元 ID/层/位置（position 单位 mil）；`minDistance`/`clearance` **单位 10mil，×10 换算 mil**；网络名不直接携带，需经 obj1/obj2 图元 ID 解析。**默认 Track-Track 安全间距 = 0.10199878mm ≈ 4.0157mil**（当前规则矩阵 copperThickness1oz，非经验 10mil）；构造 2mil 间隙违规成功检出（totalCount=6：1 Safe Spacing + 4 No Connection + 1 Netlist Error 背景噪声）；保存重开 3 次结果完全一致。规则配置 6 个系统预设（JLCPCB Capability 双/单/多层/高频/铝基/铜基）。
- **官方 API 写入（§14，结论：稳定可行）**：`pcb_PrimitiveString.modify(id,{x,y})` / `pcb_PrimitiveAttribute.modify(id,{x,y})` 只改坐标（onlyXYChanged=true），位号丝印虽落盘为 ATTR（key=Designator）也能经 String API 跨类解析修改；3 次重开保留、无关对象零变化。可复用脚本 `move-silkscreen-api.js`（STRING 优先 ATTR 兜底）。
- **文本修改 round-trip（§12）**：直接改 .eprj3 文本日志后的工程客户端可无损 headless 打开；被平移丝印坐标读回偏差 <0.000001mm ≪ 0.001mm 容差；设计数据零改动。
- **空操作抖动基线（§15）**：客户端打开+保存本身引入**非设计规范化噪声**：清单 CRLF→LF（3375→3246B）、PCB 文件名小写化（PCB1.epcb2→pcb1.epcb2）、PCB 行尾 LF 化 + 新增 ticket 元数据 + 截断坏 LINE 记录自愈（129→128）；设计计数/坐标零变化，抖动**一次性幂等**（第 2/3 轮哈希不变）。**判断修复无损须以设计指纹（计数+图元坐标）为不变量，不能以整文件哈希为准**。
- **校验器漂移**：官方 validate-source.js 必填约束严于客户端实际输出（COMPANION_MISSING/SCHEMA_REQUIRED），--lenient 下为 warning 级；silk-over-pad fixture 固有 6 error（5×REF_DANGLING 图框 BLOB 悬空引用 + 1×HEAD_NOT_JSON 截断 LINE），before/after 完全一致，非修复引入。
- **官方网表/制造文件导出（official-crosscheck/README.md）**：headless 与可见渲染会话 getNetlist 均返回空；sch_SourceNetlist.getNetlistInRegion 未实现；pcb/sch_ManufactureData 为空对象、getNetlistFile/getBomFile 抛 TypeError——**需完整渲染的在线客户端会话**，如实记录为待补能力。

---

## 8. 移植路线建议（基于以上证据的简短结论）

1. **扩展内直接实现（当前器件集合）**：E002-PCB、W002、W003、E001 的 PCB 子检查（未分配网络焊盘/单端网络）、E003-PCB（披露口径差异）；有 sch 集合时补 E002-sch/E005。消息模板与 extra 字段照抄 §1，保持 fid 兼容（`rule_id:subtype:object_identity`，subtype 取 extra.scope/issue/pin_number/kind/pcb 首个非空，object_identity 优先 component_id/pad_id/track_id/object_id，否则 `file|designator|pin`，**不含行号与中文 message**）。
2. **判定语义照搬而非重写**：电气比较（Decimal 量纲感知，§4.2e）、三方一致性五态与两个采购风险布尔式（§3.5）、物料判定阶梯（§2.4）都是纯函数，TypeScript 移植成本低且可用 fixture 对拍。
3. **重几何/重解析能力复用本地引擎**：E001-sch、W001、E004、E006、W004、基线/设计测试/verify_fix 建议经 `eprj3-doctor mcp`（stdio，13 工具，无 CORS 问题）或 Studio HTTP（iframe 可行、跨源 fetch 需代理，§5.4）复用，不重写。
4. **哈希锚定**：物料快照锚 `2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c`（勿重生成）；基线 semantic_sha256 对解析语义敏感，升级解析器后必须重生成基线并更新绑定；信任锚点由扩展/CI 独立保管。
5. **测试工程**：首选 typec-breath-led（物料不一致，MIT 署名保留）+ multiboard-scope（多板同名）+ client-native-minimal/nc-minimal（未标注/NC）+ dup-refdes/sch-pcb-mismatch（位号类）+ dfm 三例（几何类对拍）；演示链路用 rc3_demo_prepare.py 派生，不 vendor 大型第三方工程。
6. **官方 DRC 边界**：扩展若调 `pcb_Drc.checkDetailed`，必须遵守 failedItems/incomplete/INCOMPLETE_RESULT 语义（不得当通过），间距量 ×10=mil，默认间距 4.0157mil；离线 E006 仅作有限范围预检查并保留免责声明措辞。

---

*本简报由 rc3-analyst 于 2026-12-17 基于工作树 HEAD 0270307（tag rc3）静态分析生成；除本报告外未改动工作树任何文件。*