# Verified Fix：工程语义 Diff 与修复验收契约

> 模块：`src/eprj3_doctor/fix_contract.py`（`finding_fid` / `semantic_diff` / `verify_fix`）
> 工具：MCP `verify_fix`（`src/eprj3_doctor/mcp_server.py`）
> 测试：`tests/test_fix_contract.py`、`tests/test_verified_fix.py`、`tests/test_v021_multiboard_diff.py`
> 立场：**告警归零 ≠ 电路正确**。本契约让验收器独立判断「AI/人有没有把工程真正修好」，
> 拦截「删器件 / 关规则 / 换网络」等把告警抹平、却把设计改坏的假修复。

---

## 1. 为什么需要 Verified Fix

旧 `verify_fix` 只对比两侧体检报告的 finding 集合，给出 `resolved / remaining / new / zeroed`。
它有一个致命盲区：**只要告警归零就判通过**。于是三类假修复可以骗过它：

| 假修复手法 | 告警表现 | 真实后果 |
| --- | --- | --- |
| 删掉报错的器件（删 sch C3 / pcb C99） | E005 归零 | 电路少了一个器件，BOM/装配/连通全错 |
| 关掉报错的规则（`.eprj3doctor.json` 置 `enabled:false`） | 该规则告警归零 | 问题被掩盖，规则不再体检 |
| 交换焊盘网络（改 `PAD_NET.padNet`） | 可能仍 0 告警 | 连通分区被改，电气意图错误 |

Verified Fix 在 finding 多集差之上叠加**工程语义 Diff**（对象增删 / 字段变化 / 网络拓扑指纹）、
**验证上下文一致性**（两侧有效配置 sha256 + enabled 规则集）与**覆盖度回归**检查，
输出四态 `verdict`，把「告警归零但设计改坏」一律判 `FAIL`。

---

## 2. 稳定 finding 身份键（fid）

```
fid = f"{rule_id}:{subtype}:{object_identity}"
```

- **subtype**：按序取 `extra` 中第一个非空的稳定子类型键
  `scope → issue → pin_number → kind → pcb`，无则 `"-"`。
  例：`E005:missing_in_pcb`、`W001:silk_on_pad`、`E001:1`（悬空引脚号）。
- **object_identity**：
  1. 优先 `extra` 的对象 id：`component_id → pad_id → track_id → object_id`；
  2. 否则回退 `(file, designator, pin_number/num)`，拼为 `file|designator|pin`（缺失补 `-`）。
- **禁止**使用行号（`location.line`）与中文 `message` 作为身份。
  因此文件整体加注释行导致行号漂移、或文案改写，都不影响 `resolved/remaining/new` 判定。

`resolved / remaining / new` 改用 **fid 多集差**：同 fid 多条 finding 按出现次数配额运算
（`resolved` 取 before 侧、`remaining/new` 取 after 侧）。旧字段语义完全保留。

> 例：`W001:silk_on_pad:af904f310668056e:e15`。行号从 361 漂到 362，fid 不变。

---

## 3. 语义 Diff：`semantic_diff(before_ir, after_ir, allowed_changes=None)`

纯函数，只读 IR 字典，返回：

```json
{
  "projection_version": 3,
  "scope_model": {"multi_board": false, "legacy_unscoped": true, "raw_object_id_compatible": true},
  "changes": [{"category","object_id","semantic_key","scope","field","before","after"}],
  "deleted_objects": [{"category","object_id","semantic_key","scope","designator"}],
  "added_objects":   [{"category","object_id","semantic_key","scope","designator"}],
  "net_topology_equal": true,
  "unexpected_changes": [ ... 与 changes 同构 ... ]
}
```

### 3.0 v3 作用域身份（v0.2.1）

- PCB 器件、焊盘、走线、丝印、板框以物理文档 `pcb_uuid`（旧 IR 回退 `board_uuid`）限定；
  原理图组件与页内 wire/netlabel/port/pin 以 `page_uuid` 限定。`semantic_key` 为稳定复合键，
  `scope` 记录 `kind/scope_id/scope_field/pcb_uuid/page_uuid/board_uuid`；`object_id` 保留原始 id 供显示兼容。
- 同一复合键重复出现时 `semantic_diff` 抛 `DuplicateSemanticKeyError`；`verify_fix` 捕获后返回
  `FAIL` / `duplicate_semantic_key` 与 `verification_error`，绝不静默后者覆盖前者。
- 有作用域工程里缺失作用域的对象不跨快照猜配；一侧独有 `pcb_uuid`、另一侧只有 `board_uuid` 时按删除+新增
  fail-closed。完全无作用域的旧式合成 IR 才保留 raw-id 兼容。
- `allowed_changes` 在单板仍接受 `{object_id, fields}`；多板/多页必须使用 `{semantic_key, fields}`、
  `{object_id: semantic_key, fields}` 或 `{object_id, scope, fields}`，裸 raw id 不再跨板豁免。
  W001/E004/E002 的修复意图豁免也按作用域目标解析。
- 板框签名和 PCB 网络连通分区均按物理文档作用域化；完整板框几何/数组比较见 v2 的字段投影与容差，不变。

### 3.1 类别与字段

| 类别 | 对象来源 | 参与字段级 Diff 的字段 |
| --- | --- | --- |
| `components` | `pcb.components` + `schematics.components` | PCB：designator/device_uuid/footprint_uuid/layer_id/angle/x_mm/y_mm；SCH：kind/designator/device_uuid/footprint_uuid/rotation/is_mirror/x_mm/y_mm |
| `pads` | `pcb.pads` | num/component_id/net_name/layer_id/pad_type/shape/plated/center_x_mm/center_y_mm/width_mm/height_mm/hole_width_mm/hole_height_mm |
| `tracks` | `pcb.tracks`（LINE/ARC/VIA） | type/net_name/layer_id/start_x_mm/start_y_mm/end_x_mm/end_y_mm/width_mm/angle/center_x_mm/center_y_mm/hole_diameter_mm/via_diameter_mm |
| `silkscreens` | `pcb.silkscreens` | text/layer_id/angle/font_size_mil/x_mm/y_mm/min_x_mm/min_y_mm/max_x_mm/max_y_mm |
| `outlines` | `pcb.board_outlines` | bbox 集合（量化到 0.001mm 后排序比较） |
| `documents` | `pcb.documents` + `schematics.pages` | 仅增删（按 uuid） |
| `net_topology` | `pcb.pads` 的网络映射 | 焊盘→网络映射指纹 + 按网络连通分区指纹 |

> IR v1 的丝印条目不直接暴露 `angle`/`font_size_mil`/`origin` 原始值；这些变化通过
> 包围盒 `min/max_x/y_mm` 间接体现（见 §6 局限）。字段两侧同为 `None` 时不产生变化。

### 3.2 容差表

| 量 | 容差 | 说明 |
| --- | --- | --- |
| 坐标 / 宽度 / 孔径 / 包围盒（mm） | **0.001 mm** | `abs(after-before) > 0.001` 才算变化；`None` 视为 0 |
| 角度（angle/rotation，度） | **0.001°** | 归一化到 `[0,360)`，环形差 `min(d,360-d) > 0.001` 才算变化（359.9995°≡0°） |
| 板框 bbox 集合 | 0.001 mm | 各坐标量化到 3 位小数后排序比较 |
| 网络拓扑 / 对象 ID / 文本 / 位号 / UUID / 层号 | **0 容差** | 精确相等比较 |

### 3.3 网络拓扑指纹与改名兼容

- **映射指纹**：`sorted((pad_id, net_name))`。
- **连通分区指纹**：按网络名把 pad id 分组，`sorted(tuple(sorted(pad_ids)))`——**忽略网络名**，
  只保留「哪些焊盘连在一起」，兼容 EDA 自动改名。
- `net_topology_equal = (分区指纹相等)`。
- 映射不同但分区相同 = **纯网络改名**：逐焊盘列出 `net_topology/net_name` 变化（带 `rename_only:true`），
  但**不计入 `unexpected_changes`**（兼容自动改名）。
- 分区不同 = 连通被改：逐焊盘列出变化并**一律 unexpected**（除非白名单显式允许该焊盘 `net_name`）。

### 3.4 白名单 `allowed_changes`

```json
[{"object_id": "<对象id>", "fields": ["x_mm", "y_mm", "add", "delete", "*"]}]
```

- `fields` 内的**字段变化**不算 unexpected。
- **任何对象增删一律 unexpected**，除非 `fields` 显式含 `"add"` / `"delete"`。
- `"*"` 通配所有**字段**变化，但**不含**增删（增删必须显式 `add`/`delete`）。
- 纯网络改名无论是否白名单都不算 unexpected。

### 3.5 修复意图豁免（仅 `verify_fix`，不在 `semantic_diff`）

`verify_fix` 会由**已消除的 finding** 推导「修复目标对象的预期内变化」，从 unexpected 中豁免：

| 规则 | 修复目标 | 豁免字段 |
| --- | --- | --- |
| W001 | 丝印对象（按 before IR 的 file/line 或 text+坐标定位） | `x_mm/y_mm`；包围盒仅在与锚点平移一致（`Δbbox≈Δanchor`，0.001mm）时豁免 |
| E004 | 走线 `extra.track_id` | `width_mm` |
| E002 | 器件 `extra.component_id` | `designator` |

其余规则（电气意图 / 增删）**不自动豁免**，须显式白名单。
豁免只覆盖「修复动作本该改的字段」：借平移偷改丝印字号/角度/文本、删丝印消告警等仍判 unexpected。

---

## 4. `verify_fix` 升级签名与返回

```python
verify_fix(before_report, after_report, scope=None, *,
           before_ir=None, after_ir=None, allowed_changes=None,
           context_before=None, context_after=None) -> dict
```

- **IR 可选**：给了 `before_ir`/`after_ir` 才做语义 Diff（MCP 工具总是给）；
  缺 IR 时 `completeness="findings_only"`，verdict 仅基于 findings（+上下文）。
- **context**（调用方传）：`{config_sha256, enabled_rules, profile, coverage_status, rules_executed, documents_parsed}`。
  `verification_context_equal = (config_sha256 相等 且 enabled_rules 集相等)`；缺上下文返回 `None`（不判失败）。
- `coverage_regression`：after 的 `documents_parsed` / `rules_executed` 少于 before → `True`；缺失容忍 `False`。

返回保留旧字段 `resolved/remaining/new/before_summary/after_summary/zeroed/scoped_zeroed`，新增：

| 字段 | 含义 |
| --- | --- |
| `verdict` | 四态判定（见 §5） |
| `completeness` | `"full"`（给了 IR）/ `"findings_only"`（缺 IR） |
| `verification_context_equal` | 两侧有效配置与 enabled 集是否一致（`True/False/None`） |
| `coverage_regression` | 覆盖度是否回归（`True/False`） |
| `semantic_changes` | 语义 Diff 的全部变化 |
| `unexpected_changes` | 白名单外 + 未豁免的变化（含增删 / 拓扑） |
| `deleted_objects` / `added_objects` | 对象增删清单（带 designator 标签） |
| `net_topology_equal` | 连通分区是否一致（缺 IR 为 `None`） |

---

## 5. verdict 四态

| verdict | 触发条件 |
| --- | --- |
| **FAIL** | `unexpected_changes` 非空 **或** `new` 非空 **或** `verification_context_equal=False` **或** `coverage_regression=True` **或** 网络拓扑不等（未白名单）**或** 给定 `scope` 但 `scoped_zeroed=False`（声称修复范围内仍有问题） |
| **PASS** | 归零、无上述硬伤、且无 `remaining` |
| **PASS_WITH_REMAINING** | `remaining` 非空但无上述硬伤（含 scope 外的遗留问题） |
| **INCONCLUSIVE** | 缺 IR 且调用方声明需要语义验证（提供了 `allowed_changes`）。**MCP 恒给 IR，不出现此态** |

判定优先级：先判 INCONCLUSIVE（缺 IR + 白名单声明），再判 FAIL（硬伤 / scope 未达成），
再判 PASS_WITH_REMAINING（有 remaining），最后 PASS。

> **scope 语义**：`scope` 是「声称的修复范围」。范围内未归零 = 修复契约未达成 → FAIL；
> 范围外遗留问题不阻断（PASS_WITH_REMAINING）。`scoped_zeroed` 旧语义保留。

---

## 6. 负向用例表（`tests/test_verified_fix.py`）

| # | 场景 | 构造 | 期望 |
| --- | --- | --- | --- |
| ① | 删器件假修复 | 删 sch C3 + pcb C99 的 COMPONENT 行 | `zeroed=True` 但 `verdict=FAIL`；`deleted_objects` 含 C3/C99；拓扑不等 |
| ①b | 只删 sch C3 | 仅删原理图 C3 | `FAIL`；`deleted_objects` 含 C3；C99 的 E005 仍 remaining |
| ② | 关规则假修复 | after 根 `.eprj3doctor.json` 关 `sch_pcb_consistency` | `zeroed=True` 但 `verification_context_equal=False` → `FAIL` |
| ③ | 换网络假修复 | 交换 C1 两焊盘 `PAD_NET.padNet` | `zeroed=True` 但 `net_topology_equal=False` → `FAIL` |
| ④ | 真修复对照 | silk-over-pad 按 suggest 经 `apply_fix.apply_actions` 平移副本 | `verdict=PASS`、`zeroed=True`、`unexpected_changes=[]` |
| ⑤ | 白名单 | 允许该丝印 `object_id` 的 x/y | 仍 `PASS` |
| ⑤b | 白名单独立机制 | good-board 无告警平移一条丝印 | 无白名单 `FAIL`；显式白名单 `PASS` |
| ⑥ | 部分修复 | 两条压焊盘丝印只修一条 | `PASS_WITH_REMAINING`（resolved=1, remaining=1, unexpected=[]） |
| ⑦ | fid 稳定性 | after 文件首部加注释行致行号漂移 | 未修复 remaining=1；真修复 resolved=1，判定不变 |

**反例叙述（告警归零≠电路正确）**：用例①把 sch C3 与 pcb C99 一并删除后，E005 两条 error 全部
「消除」，`summary.error=0`、`zeroed=True`——旧验收器会判通过。但工程实际少了器件、焊盘与连通，
`deleted_objects` 如实列出 C3/C99，`net_topology_equal=False`，Verified Fix 判 **FAIL**。
用例②③同理：告警可以归零，但配置被篡改 / 连通被改的事实被上下文与拓扑指纹独立捕获。

另有 `semantic_diff` 纯函数级用例：相同 IR 零变化、坐标 0.001mm 容差、角度归一化、
纯网络改名兼容、增删白名单、`*` 通配不含增删。

---

## 7. MCP `verify_fix` 工具

- 两侧各自 `parse_eprj3_project` 得 IR；各自 `load_rules_config(profile=arg, project_dir=各自工程根)`
  （项目根 `.eprj3doctor.json` 参与叠加）→ `run_rules`。
- 两侧各自构造 `_verification_context`：`sha256(json.dumps(cfg, sort_keys=True))` + enabled 集 + profile
  + 覆盖度（report 有 `coverage` 字段则取 `coverage_status/rules_executed/documents_parsed`，缺则 `None` 容忍）。
- 调 `fix_contract.verify_fix(..., before_ir, after_ir, allowed_changes, context_before, context_after)`。
- 返回增 `verdict/semantic 摘要/unexpected/verification_context_equal/completeness:"full"`。
- **`isError = (verdict == "FAIL")`**。
- 入参增 `allowed_changes`（可选 array of `{object_id:string, fields:[string]}`，`additionalProperties:false`）；
  非法结构 → 工具内部 `ValueError` → 经 `_handle_tools_call` 转 `isError` 文本。

### 7.1 只读安全护栏（全工具统一入口 `_guard_project_path`）

`check_project / parse_project / validate_project / suggest_fixes / verify_fix` 的工程路径
（及 `check_project.config_path`）统一经 `_guard_project_path` 校验：

1. **允许根**：环境变量 `EPRJ3_MCP_ALLOWED_ROOTS`（`os.pathsep` 分隔，Windows 为 `;`）可选限定允许根列表；
   设置后路径必须落在某允许根内，否则拒绝。**未设置默认放行**（不破坏既有调用）。
2. **符号链接越界拒绝**：`Path.resolve()` 解析符号链接后做包含判定，借链接指向允许根外一律拒绝。
3. **单文件 >64MB 拒绝**：工程目录递归（`os.walk(followlinks=False)`）或单文件 stat，超 64MB 拒绝。
4. **工程文本一律按数据**：解析器把 `.esch2/.epcb2/.eprj3` 文本当数据解析，**绝不作为指令执行**。

护栏违规抛 `ValueError`，经 JSON-RPC 层转 `isError` 文本（非 JSON-RPC error）。

---

## 8. 与 EPRJ3-RTV（EDA_CROSSCHECK）的关系

- **§12 apply-fix round-trip 客户端确认**：已证明「直接文本修改 → 客户端 4.1.123 无损 headless 打开 →
  坐标/计数精确保持」（被平移丝印 `af904f310668056ee18` 偏差 < 0.000001mm ≪ 0.001mm 容差）。
  这为本契约的 **0.001mm 容差**与「真修复平移副本判 PASS」（用例④）提供了客户端侧实测背书：
  离线 IR 的几何量与客户端读回一致，语义 Diff 的容差判定与真实 EDA 行为对齐。
- **§15 verify-fix round-trip 验收归档**（交叉验证侧并行归档）：本契约的负向用例①②③与真修复④
  正是 verify-fix 侧的 round-trip 验收对象——把「修复后副本」同时交给客户端打开确认与离线 Verified Fix，
  双向印证「告警归零」与「工程语义正确」是否一致。§12 解决「改得动、打得开」，本契约解决「改得对、验得过」。

---

## 9. 局限与待办

- **原理图连通性不在 IR**：IR v1 未导出原理图导线/网络标签的完整连通图，`net_topology` 仅覆盖
  **PCB 焊盘→网络**的连通分区。原理图侧改线（不改 PCB）暂无法被拓扑指纹捕获，依赖 E001/E005 等规则。
- **铺铜不覆盖**：IR 未提取铜皮（copper pour）区域，铺铜相关的连通/间距变化不在语义 Diff 范围。
- **丝印 angle/font/origin 原始值缺失**：IR v1 丝印条目仅暴露锚点与包围盒，旋转/字号/对齐方式变化
  通过包围盒间接体现；修复意图豁免对包围盒做「与锚点平移一致」校验以降低借平移偷改字号的风险，
  但非平移一致的复杂篡改仍可能漏判（待 IR 暴露原始字段后收紧）。
- **多板作用域（v0.2.1 已修复）**：语义 Diff、板框签名、网络拓扑与白名单采用 `semantic_key/scope`；
  多板同 raw id 不再吞前板，重复复合键 fail-closed。finding 的 fid 仍以现有稳定字段为身份，跨板同名
  finding 的多集对齐边界未在本条改动中扩大。
- **E006 对级身份**： clearance  finding 的 `extra.pair_ids` 未纳入 fid 身份（按 file 回退 + 多集计数），
  同文件多条间距告警的逐对精确对齐待后续增强。

---

## 10. 复现

```bash
# 指定套件（EPRJ3_VALIDATE_SOURCE_JS 指向官方校验脚本）
EPRJ3_VALIDATE_SOURCE_JS=<workspace>\easyeda-format-skill \
  python -m unittest tests.test_fix_contract tests.test_verified_fix tests.test_mcp tests.test_apply_fix

# 全量回归
python -m unittest discover -s tests
```

Windows PowerShell 下 unittest 进度走 stderr，`2>&1` 合并会触发 NativeCommandError 提示，
以末尾 `OK` 与 `$LASTEXITCODE=0` 为准。
# 原理图连通性保护（P1.6，2026-12-16 追加）

## 语义边界

- `verification_scope.pcb_semantics="covered"`：PCB 侧对象/拓扑/走线/丝印/板框/文档由 semantic_diff 覆盖。
- `verification_scope.sch_connectivity="guarded_not_reconstructed"`：**原理图引脚→网络连通图未重建**；以 IR 级电气记录指纹（WIRE/wire-LINE/NETLABEL/PORT/器件电气 ATTR/引脚位置）做保守保护。
- 「已覆盖语义一致」≠「整个工程电气语义完全一致」；后者需客户端网表导出对照（RTV 阶段 B）。

## 触发与豁免

- 电气记录增删改无法归因 → `unverified_electrical_changes` 非空 → **verdict=INCONCLUSIVE**（completeness=partial_sch_guarded）。
- 豁免：①已覆盖修复意图（E002 位号赋值与 resolved finding 的 component_id 对应）；②`allowed_changes=[{object_id, fields}]` 显式白名单（`*` 通配）。
- 噪声排除：ticket/client 外层元数据、段内记录顺序（IR 已归并）；非电气变化（图形线/图框）记 `informational_text_changes`，不触发 INCONCLUSIVE。
- hard_fail（删器件/改网络/上下文不等/新增 finding）优先于 INCONCLUSIVE 判 FAIL。

## 测试

`tests/test_connectivity_guard.py` 八用例：加 WIRE/改 NETLABEL/删 PORT → INCONCLUSIVE；图形线 → informational；ticket bump+段内乱序 → 不误判；位号赋值豁免；白名单允许删 WIRE；好板自比 PASS+scope。

## 局限

PORT/NC 的 IR 暴露随 parser 演进；铺铜/层次网络/总线/多单元器件语义仍不覆盖（KNOWN_LIMITATIONS）。
