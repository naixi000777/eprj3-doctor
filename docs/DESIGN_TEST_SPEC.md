# 声明式硬件设计测试规范 v1.0（权威契约）

> 本文件是 FIX-14/15/16/17/34 收口后的规格与判定契约。旧版 `docs/rc3/DESIGN_TEST_SPEC.md` 仅作历史存档/指针。
> 设计要求以 JSON 声明，由确定性算法对工程 IR 执行；模型输出不参与 PASS/FAIL，无 `eval/exec`。

## 1. 顶层结构与类型

```jsonc
{
  "schema_version": "1.0",        // 必填，只能是字符串 "1.0"
  "project": "ESP32-Controller",  // 可选，string 或 null
  "strict": false,                // 可选，必须是 bool（不接受 0/1/"false"）
  "baseline": {                   // 可选
    "file": "baseline.json",      // 必填非空 string
    "sha256": "<64位小写十六进制>",
    "full_sha256": "<64位小写十六进制>" // 可选
  },
  "tests": [ /* 必填非空数组；每条是对象，id 在规格内唯一且非空 */ ]
}
```

- 未列出的顶层字段、baseline 字段、单条测试字段或 target/endpoint 字段一律规格错误；拼写错误不会被静默忽略。
- 所有字符串标识（`id`、`designator`、`board`、`prefix`、`net` 等）必须非空且非纯空白。
- 规格 JSON 必须由共享加载器读取：`design_tests.loads_spec_json(text)` / `load_spec_file(path)`。
  两函数以 `parse_constant` 拒绝裸 `NaN`、`Infinity`、`-Infinity`，遇到坏 JSON 抛出不含 traceback 的 `ValueError`
  （普通非法 JSON 的消息为“规格不是合法 JSON: …”）；CLI/MCP/Studio 规格入口均复用该契约。

## 2. 单条测试公共字段

| 字段 | 必填 | 类型/约束 |
|---|---|---|
| `id` | 是 | 非空 string，规格内唯一 |
| `assert` | 是 | 受支持断言名（见 §4） |
| `name` | 否 | 非空 string |
| `target` | 视断言 | 对象；仅允许该断言声明的键（见 §4） |
| `skip` | 否 | 严格 bool；非 bool（如 `1`、`"true"`、`null`）报规格错误 |
| `skip_reason` | `skip:true` 时必填 | 非空且非纯空白 string |

`skip:true` 缺 `skip_reason` 或为空白 → 规格错误（exit 2）。`skip:false` 可不带原因；若提供 `skip_reason` 仍须非空 string。
被跳过的测试仍须满足普通 schema（id/assert/target/参数合法）。

## 3. 数值与集合严格规则

- 数值阈值统一要求：`not bool` 且类型为 `int/float` 且 `math.isfinite`，再检查范围；`true/false` 不能冒充 0/1。
- 非负数值阈值的上限为 `>= 0`；相对容差 `rel_tol` 必须在 `[0, 1]`；角度容差 `>= 0`。
- 规格校验与断言运行时均二次校验阈值。运行时直接调用断言（绕过 `validate_spec`）遇到 NaN/±Inf、bool、负数或缺失上限时，
  返回 `INCONCLUSIVE`（不会 PASS）；坐标/线宽/长度自身含非有限值时同样返回 `INCONCLUSIVE`。
- 整数计数（`count/min/max/max_increase`）必须是非负 `int` 且非 bool；`1.0`、`-1`、`"2"` 均非法。
- `severity`/`rule_ids` 过滤条件只允许**非空字符串**（归一为单元素集合）或**非空字符串数组**；空的 `[]`、`""`、错型、枚举外 severity 一律拒绝。
  运行时绝不对字符串执行 `set(str)` 拆成字符集。

## 4. 18 种断言的严格参数 schema

### 4.1 target 规则

- 器件型 target：`designator` 必填非空 string；`board` 可选非空 string（板名/PCB 名/板 UUID/文档 UUID）。
  只允许这些键；`board` 由断言解析到板 UUID，不得跨板盲配或回退全局。
- `preserve_pad_net` target：`designator`、`pad` 必填，`board` 可选；`pad` 为非空 string 或非负 int（非 bool）。
- `component_count` target 可选：仅 `prefix`、`board`。
- `board_outline_unchanged` target 可选：仅 `board`。
- `track_width_min` / `net_track_length_max` target 可选：仅 `net`；与顶层 `net` 互斥（只能一种写法）。
- `no_unexpected_deletions`、`no_new_findings`、`pad_distance_max`、`via_count_change` 不接受 `target`。

### 4.2 逐断言字段

| # | 断言 | 必填参数 | 可选参数与类型/枚举/范围 | 说明 |
|---|---|---|---|---|
| 1 | `component_exists` | 器件型 target | — | 器件存在；歧义/板未知→INCONCLUSIVE |
| 2 | `component_count` | `count`/`min`/`max` 至少一个 | `target.{prefix,board}` | `count/min/max` 非负 int；`count` 与 `min/max` 互斥；`min<=max` |
| 3 | `component_value_equals` | 器件型 target、`expected_value` | `scope` ∈ `pcb/schematic/both`；`field` 非空 string；`context_category` ∈ `resistance/capacitance/inductance`；`rel_tol` ∈ [0,1] | `expected_value` 为非空 string 或有限数值；量纲/精确比较走共享电气比较器 |
| 4 | `sch_pcb_value_consistent` | 器件型 target | — | 原理图与 PCB 有效标称值一致性 |
| 5 | `procurement_identity_consistent` | 器件型 target | — | 供应商编号 + 制造商型号跨文档一致，绑定残留→FAIL |
| 6 | `procurement_spec_matches_design` | 器件型 target | `material_snapshot` 非空 string；`expected_snapshot_sha256` 64 位小写十六进制 string；`rel_tol` ∈ [0,1] | 判定委托 `material_snapshot.evaluate_material_spec(..., rel_tol=...)`；`result.evidence` 原样使用共享返回值 |
| 7 | `pin_net_consistency` | 器件型 target（含可选 `board`） | — | 必须把 `target.board` 传入引脚拓扑；板级隔离与确认边界见 §5 |
| 8 | `component_unchanged` | 器件型 target | `fields` 非空、不重复 string 数组，元素 ∈ `model/footprint/value/position/angle/layer/manufacturer_part/supplier_part` | `fields: []`、字符串、未知字段均报错，不静默回退默认集 |
| 9 | `footprint_unchanged` | 器件型 target | — | 封装身份 + 焊盘编号集合 |
| 10 | `position_unchanged` | 器件型 target | `tolerance_mm` 非负有限（默认 0.05）；`check_angle` bool；`angle_tolerance_deg` 非负有限（默认 0.001）；`check_layer` bool | 角度周期归一；层变化仅在 `check_layer:true` 时检查 |
| 11 | `board_outline_unchanged` | — | `target:{board?}`；`tolerance_mm` 非负有限（默认 0.001） | 曲线/未知/非有限坐标→INCONCLUSIVE |
| 12 | `preserve_pad_net` | target `designator`+`pad` | `expected_net` 非空 string；`target.board` | 无 `expected_net` 时需基线 |
| 13 | `no_unexpected_deletions` | — | `scope` ∈ `components/pads/tracks/all`；`identity_mode` ∈ `object_id/semantic`；`allow_deletions` 对象数组 | 每个元素仅允许非空 `designator`/`object_id` 且至少一个；不允许未知键（`scope:"component"` 报错） |
| 14 | `no_new_findings` | — | `severity` string 或 string[]，元素 ∈ `error/warning/info`；`rule_ids` string 或 string[]（非空、无首尾空白） | 字符串按单值集合归一；规则状态契约见 §6 |
| 15 | `pad_distance_max` | `from`、`to`、`max_mm` | endpoint 仅 `designator`（必填非空）、`pad`（必填 string/非负 int）、`board`（可选非空） | `max_mm` 非负有限；判中心距，近似铜边距仅披露 |
| 16 | `track_width_min` | `net`（顶层或 `target.net` 二选一）、`min_mm` | `target` 仅 `{net}` | `min_mm` 非负有限；只统计已识别 `LINE/ARC`，无走线→INCONCLUSIVE |
| 17 | `via_count_change` | `max_increase` | — | **必须显式给出有效上限**：非负 int（非 bool）；缺失/非法在规格与运行时均不 PASS |
| 18 | `net_track_length_max` | `net`（顶层或 `target.net` 二选一）、`max_mm` | `target` 仅 `{net}` | `max_mm` 非负有限；统计 `LINE` 段长度和；无走线→INCONCLUSIVE |

正常 18 种断言均保留；未知断言名、未知字段、错型、非法枚举、违反互斥/上下限均返回规格错误（`overall_status=ERROR`, `exit_code=2`, `spec_errors` 可读）。

## 5. 引脚拓扑（FIX-14）

- **身份唯一**：按位号取原理图 `kind=device` 组件；传 `board` 时先解析为板 UUID 并同板过滤（单板关联丢失才允许唯一板推断）。
  过滤后 `sch_cands` 必须**恰一个**；重复原理图器件/跨板同名/板未知均 `overall=inconclusive`、`reason=ambiguous_identity`（或 `board_not_found`），`coverage_status=unknown`，绝不取第一个报 consistent。
- 一致性函数接收 `board`；`pin_net_consistency` 断言必须传递 `target.board`，并传递到原理图候选、PCB 候选与诊断。
- **NC 冲突**：原理图显式 NC（`pin.nc`）但 PCB 焊盘实际有网络（非空 net）→ 记入 `confirmed_mismatches`/`nc_conflicts`，`mismatch_count` 增加，`overall=mismatch`，`coverage_status=partial`（绝不 full），断言 FAIL。
  `pins[]` 保留 `status:"nc"` 表示原理图声明，同时该条带 `effective_status:"mismatch"`, `mismatch:true`, `conflict:"nc_with_pcb_net"`。NC 且 PCB 也无网络才是明确一致。
- **覆盖**：`coverage_status` 由真实未决/冲突集合推导：无引脚→`unknown`；仅当 `overall=consistent` 且无未决引脚、无确认冲突、无歧义焊盘才为 `full`；其余有引脚情况为 `partial`。
  输出同时提供 `inconclusive_pins`、`unresolved_pins`、`mismatch_pins`、`confirmed_mismatches`、`nc_conflicts`、`set_contradiction`。
- **T 接/线段中段**：单页显式导线采用“端点 union + 线段内部入射点 union”几何模型：落在任一线段内部（含中部）的
  引脚、网络标签/端口/net_flag、其它导线端点都与该线段端点 union。因此 T 接（端点落在另一线中部）与中段挂接引脚均可解析判别，
  并计入 `diagnostics.{t_junction_count,mid_segment_pin_count,mid_segment_net_source_count}`；无法解析的引脚仍按 `no_net_source/ambiguous_net` → INCONCLUSIVE + `partial`。
  纯内部交叉且无端点/结点不凭视觉交叉猜测连接；多页/层次/隐藏引脚复杂连通仍保守 INCONCLUSIVE。
- 其余确认边界保留：已知网络在 PCB 缺失/数量不足（`set_contradiction`）即便有未知项也 mismatch；等多重集但号映射未证实→INCONCLUSIVE/partial。

## 6. `no_new_findings` 规则状态（FIX-15）

- 实际 `coverage.rules` 是 `{配置键: {rule_id, status, ...}}`。断言同时建立 `rule_id → status` 与 `配置键 → status` 映射；
  规格 `rule_ids` 可写规则 ID（如 `W001`）或配置键（如 `silkscreen_clearance`）。
- 依赖集合：显式给出 `rule_ids` 时即该集合（字符串先归一为单元素）；未给出时取检查范围内基线 finding 与当前 finding 的 `rule_id`。
- 任一被依赖规则状态不是 `executed`（`disabled`、`na`、`unknown`、缺失或其它未知状态）→ `INCONCLUSIVE`、`reason=relied_rule_disabled`，并披露 `relied_rules`/`unresolved_rules`。
  基线生成前规则已 disabled 时（即使基线无该规则 finding）显式 `rule_ids` 仍会拦截；启用后同输入按真实 findings 判 PASS/FAIL。
- 确认新增 finding → `FAIL` (`new_findings`)，不被其它未知项掩盖；无新增但前后配置哈希不一致 → `INCONCLUSIVE` (`config_changed`)；仅全部依赖规则 executed、无新增且配置未变为 `PASS`。
- 过滤字符串（`severity:"warning"`、`rule_ids:"W001"`）按单元素集合处理，不拆字符；空集合报规格错误。

## 7. 物料规格共享判定（与 FIX-04 联动）

`procurement_spec_matches_design` 不另写判定：调用
`material_snapshot.evaluate_material_spec(supplier, manufacturer, design_value, part, rel_tol=...)`，
将返回的 `overall/reason/compare_status/维度/可信值` 映射为断言状态，并把返回的 `evidence` 列表**原样**作为结果 `evidence`。
可信快照缺 MPN 键、null 或空白且设计侧有 MPN → `INCONCLUSIVE` / `trusted_manufacturer_part_missing`；设计侧无 MPN → `manufacturer_part_missing`；
双方 MPN 真矛盾或值不等/量纲冲突 → `FAIL`；权威值与设计匹配且身份对应 → `PASS`。快照缺失/哈希不符仍为 `INCONCLUSIVE`/`ERROR`。

## 8. 聚合、SKIP 与退出码（FIX-34）

状态：`PASS`（充分证据满足）、`FAIL`（已确认违反）、`INCONCLUSIVE`（缺失/不确定/覆盖不足）、`ERROR`（工具/规格执行错误）、`SKIP`（显式跳过且注明原因）。

聚合优先级：**FAIL > ERROR > INCONCLUSIVE > PASS**；单条断言异常隔离为 ERROR，不影响其它独立断言。

| 情形 | 非 strict | strict=true |
|---|---|---|
| 任一 FAIL（无论是否还有 ERROR/INCONCLUSIVE/SKIP） | overall=FAIL, exit 1 | overall=FAIL, exit 1 |
| 无 FAIL、有 ERROR | overall=ERROR, exit 3 | overall=ERROR, exit 1 |
| 无 FAIL/ERROR、有 INCONCLUSIVE | overall=INCONCLUSIVE, exit 3 | overall=INCONCLUSIVE, exit 1 |
| 全 SKIP（无有效执行） | overall=INCONCLUSIVE, exit 3 | overall=INCONCLUSIVE, exit 1 |
| 至少一条有效执行且全 PASS（可混 SKIP） | overall=PASS, exit 0 | overall=PASS, exit 0 |
| 空测试集/规格校验失败/用法错误 | overall=ERROR, exit 2 | overall=ERROR, exit 2 |

strict 对全 SKIP、全 INCONCLUSIVE 及 ERROR 统一为 exit 1；非 strict 下三者（无 FAIL）为 exit 3。全 SKIP 永远不得判 PASS。

## 9. CLI（挂载契约）

```
eprj3-doctor spec init <project> -o design-tests.json [--designator J1 ...] [--lock position ...] [--baseline baseline.json]
eprj3-doctor spec validate design-tests.json
eprj3-doctor test <project> --spec design-tests.json [--baseline baseline.json] [--strict] [-f json|text]
eprj3-doctor regression <before> <after> --spec design-tests.json [--baseline ...] [-f json|text]
```

CLI/MCP/Studio 读取规格文件时必须使用 `design_tests.load_spec_file`（或 `loads_spec_json`），以拒绝裸非有限 JSON 常量并把坏 JSON 变为干净输入错误。
