# 覆盖率披露与有效配置（COVERAGE）

> 回答评审核心质疑：**「0 error 是工程没问题，还是解析器把对象忽略了？」**
> 每份体检报告都附带 `coverage` 节，自证覆盖范围：解析了多少文档/记录、多少对象被
> 跳过/降级/删除/覆盖、每条规则究竟检查了多少对象、生效配置来自哪条优先级链。
> **空工程/异常工程即使 0 findings 也必须是 MINIMAL/PARTIAL，不得与好板 FULL 同绿。**

模块：`src/eprj3_doctor/coverage.py`（`build_coverage` / `write_diagnostic_bundle`）。
统计来源：`project_parser.py` 在 IR 顶层新增的 `parse_stats`（仅增统计字段，不改既有语义/计数）。

---

## 1. IR `parse_stats` 字段表

`parse_eprj3_project(...).to_dict()["parse_stats"]`：

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `documents_discovered` | int | 被读取源文件（`sch/*.esch2` + `pcb/*.epcb2`）中 DOCHEAD 文档段总数，**含 deleted / orphan**。 |
| `documents_parsed` | int | 非 deleted 且非 orphan、被日志引擎成功分段并归并的文档段数（含 SYMBOL/FOOTPRINT/DEVICE 库段与 SCH/SIMULATION 等容器段）。 |
| `records_encountered` | int | 原始记录行总数（含 DOCHEAD/EDIT_HEAD/DELETE_DOC 与重复 ticket 行）。 |
| `records_recognized` | int | 其中 `type` 归一化后落在 `KNOWN_RECORD_TYPES` 已知集合的行数。 |
| `unknown_record_types` | {type: count} | **具体非空** type 不在已知集合的行数分布。 |
| `head_parse_error_records` | int | 外层记录头不可恢复（type 为空）的行数，单独披露，**不计入** `unknown_record_types`（见 §6 局限）。 |
| `deleted_records` | int | 最终一致性归并后处于删除态的图元数（`ResolvedAtom.deleted`）。 |
| `overridden_records` | int | 同 `(type,id)` key 被更高优先级记录覆盖的历史行数，Σ(`history_count`−1)。 |
| `parse_warnings_count` | int | `parse_warnings` 列表长度（列表本身仍在 IR 顶层 `parse_warnings`）。 |
| `skipped_objects` | [{reason,file,line,object_id?}] | 被跳过/降级对象如实记录，见下表。 |

`skipped_objects[].reason` 取值：

| reason | 触发 |
| --- | --- |
| `malformed_numeric_field_degraded` | `_f` 容错数值降级（畸形/非有限字段），带当前对象 file/line/object_id。 |
| `invalid_outline_path` | 板框 POLY 的 path 非法（如 R 参数畸形）被跳过。 |
| `fragmented_board_outline_merged` | 多段碎片板框合并为单一并集板框（带 `fragment_count`）。 |
| `deleted_document` | 文档段被 DELETE_DOC 删除，未参与体检。 |
| `orphan_section` | 无 DOCHEAD 的孤儿记录段。 |

> `KNOWN_RECORD_TYPES` 来源：官方 format-skill 的 `ESchDataType` / `EPcbDataType` /
> `EPanelDataType` 枚举 + 协议控制记录（DOCHEAD/EDIT_HEAD/DELETE_DOC/ELE_PLACEHOLDER）
> + 各文档域原语（BLOB/FONT/UNIVERSAL 等）+ 解析器显式处理的历史网络标记（NETLABEL/PORT）
> + 旧别名（X_SIGNALS 等，归一化前的名字）。

---

## 2. `coverage` 节字段表（`eprj3-doctor.coverage/v1`）

`build_coverage(ir, cfg, report, *, profile=None, config_path=None)` 返回：

| 字段 | 含义 |
| --- | --- |
| `schema_version` | `eprj3-doctor.coverage/v1`。 |
| `documents_discovered` / `documents_parsed` | 取自 `parse_stats`。 |
| `records_encountered` / `records_recognized` | 取自 `parse_stats`。 |
| `unknown_record_types` / `head_parse_error_records` | 取自 `parse_stats`。 |
| `deleted_records` / `overridden_records` | 取自 `parse_stats`。 |
| `parse_warnings_count` / `skipped_objects_count` | 告警数 / 跳过对象数。 |
| `skipped_objects` | 跳过对象完整列表（供 JSON/Markdown 披露）。 |
| `rules` | `{rule_key: {rule_id, status, reason, objects_checked}}`，见 §4。 |
| `coverage_status` | `FULL` / `PARTIAL` / `MINIMAL`，见 §3。 |
| `effective_config` | `{profile, sources, sha256, disabled_rules}`，见 §5。 |

---

## 3. 三态语义（coverage_status）

| 状态 | 判定 | 解读 |
| --- | --- | --- |
| **FULL** | `documents_parsed == documents_discovered` 且 `unknown_record_types` 为空 且 `skipped_objects` 为空 且 `parse_warnings` 为空 | 解析覆盖完整、无降级。**不代表所有规则都适用**——规则适用性看 `rules` 表（纯原理图工程可 FULL 但 E004/W001 为 na）。 |
| **PARTIAL** | 主体已解析，但存在 unknown / skipped / warnings / 未解析文档 | 有对象被忽略或降级，结论需结合跳过清单审慎看待。 |
| **MINIMAL** | `documents_parsed == 0` 或 `records_recognized == 0` | 空工程/异常工程，几乎 nothing 被检查。**即使 0 findings 也不得与好板 FULL 同绿。** |

判定顺序：先 MINIMAL，再 FULL，其余 PARTIAL（保证三态全覆盖、无歧义）。

实测示例（`tests/test_coverage.py`）：

- `good-board` → **FULL**（docs 68/68，unknown {}，skipped 0，warnings 0）。
- 空目录工程（只有索引无源文件）→ **MINIMAL**（0 findings 仍 MINIMAL）。
- `real-boundary-malformed-fields` → **PARTIAL**（skipped 9，warnings 8）。
- `real-boundary-fragmented-outline` → **PARTIAL**（碎片合并 skipped 1，warnings 1）。

---

## 4. 规则状态：executed / na / disabled

`rules[rule_key].status`：

| 状态 | 含义 | objects_checked |
| --- | --- | --- |
| `executed` | 规则启用且有支持对象，实际执行 | 该规则实际检查的对象数（>0）。 |
| `na` | 规则启用但**无支持对象**（或引擎未实现该规则键） | 0，`reason` 写明缺哪类对象。 |
| `disabled` | 配置 `enabled=false` | 0，`reason` 为「配置关闭」。 |

**na 与 disabled 的区别**：na 是「想查但没东西可查」（客观缺对象），disabled 是「配置主动关掉」（主观不查）。
二者都不产生 findings，但成因不同，必须分开披露——否则「0 findings」会被误读为「查过且没问题」。

各规则 `objects_checked` 口径（实际检查对象数）：

| 规则 | ID | 对象口径 | na 条件 |
| --- | --- | --- | --- |
| `unconnected_net_or_pin` | E001 | 原理图引脚数 + PCB 焊盘数 | 两者皆 0 |
| `duplicate_or_missing_designator` | E002 | 原理图 device 元件 + PCB 元件 | 0 |
| `missing_footprint` | E003 | 原理图 device 元件 + PCB 元件 | 0 |
| `silkscreen_clearance` | W001 | 丝印对象数 | 0 |
| `track_width_current` | E004 | LINE/ARC 走线数（规则实际判定类型） | 0 |
| `bom_and_lcsc_part` | W002 | 原理图器件（BOM 对象） | 0 |
| `sch_pcb_consistency` | E005 | 原理图 device + PCB 元件 | **无 PCB 文档**（纯原理图不查一致性） |
| `board_outline_missing` | W003 | PCB 文档数 | **无 PCB 文档** |
| `clearance` | E006 | 焊盘 + 走线导体 | 0 |
| `annular_ring` | W004 | 焊盘 + 走线（含 VIA） | 0 |
| `testpoint_coverage` | W005 | 网络数 | 0（默认 disabled，opt-in） |

---

## 5. 有效配置：优先级链与哈希

`effective_config`：

- `profile`：生效工艺档名（显式 `--profile` > 项目 `.eprj3doctor.json` 的 `profile`），无则 `null`。
- `sources`：按实际参与加载的层列出，取值：
  - `default`（恒在）
  - `profile:<name>`（显式或项目文件选中了工艺档）
  - `project:.eprj3doctor.json`（工程根目录存在该文件即列入，因其参与加载链）
  - `config:<path>`（显式 `--config` 文件）
- `sha256`：**完整生效配置**（含阈值）的规范化 JSON（`sort_keys=True`、紧凑分隔符、UTF-8）的 SHA-256。
  用于跨报告比对「配置是否一致」，不反推阈值。
- `disabled_rules`：`enabled=false` 的规则键排序列表（默认含 `testpoint_coverage`）。

优先级链（与 `rules_config.load_rules_config` 一致）：

```
DEFAULT_RULES_CONFIG  <  profile 预设  <  项目 .eprj3doctor.json.rules  <  显式 --config
```

查询命令（不跑体检，退出 0）：

```bash
eprj3-doctor check <工程> --show-effective-config [--profile ...] [--config ...]
#  stdout: {"effective_config": {...}, "rules": {...}}
```

---

## 6. 已知局限清单

> 以下条目通过 `coverage` / `parse_stats` / 本清单对外披露。

1. **E001 隐藏电源引脚 / 多单元器件 / 层次网络** —— 已实现显式 `NO_CONNECT` 引脚豁免；悬空引脚判定基于几何吸附，尚未覆盖隐藏电源引脚、多单元器件与层次网络/总线的单元级连接语义。
2. **多板工程关联不明时保守退化** —— E002/E005 已按 `.eprj3` 的 `board_uuid` 实现板级作用域隔离；当对象缺少可靠板关联时，保守退化为按单页/单 PCB 分组并将 `coverage_status` 降为 `PARTIAL`，不作跨板误比。
3. **IPC-2221 名称匹配仅为策略提醒非载流判定** —— E004 的电源网识别靠 `net_rules` 正则名称匹配 + IPC-2221 公式估算，是设计策略提醒，**不是**基于实际电流的载流判定。
4. **铺铜 / ARC 覆盖范围** —— E006 仅检查同导电层异网 `LINE↔LINE`，跳过 `ARC` 与铺铜（`POUR/POURED/REGION/FILL`）；E008 在 `main` 分支支持 `DOT ARC` 与已覆铜 `SOLID POUR/POURED`，其余圆弧/覆铜形态仍披露为 `indeterminate`。
5. **panel 文件仅登记不解析** —— `panel/*.epan2` 列入 `project.files` 但不进入文档/记录统计，
   拼板几何不参与体检。（已知局限，非隐藏缺陷。）
6. **无行尾终止符的删除标记记为 head 解析错误** —— 形如 `...}||`（缺行尾 `|`）的删除标记
   会被日志引擎记为 head 解析错误（type 为空），计入 `head_parse_error_records` 而非
   `unknown_record_types`；good-board 末行即含 3 条此类记录。（已知局限，非隐藏缺陷。）
7. **部分单位换算静默降级** —— 经 `pcb_to_mm`/`sch_to_mm`（而非 `_f`）的字段畸形时静默降级为
   默认值，不产生 `parse_warnings`/`skipped_objects`（如 VIA 的 `holeDiameter`）。（已知局限，非隐藏缺陷。）
8. **库/容器/仿真文档无规则几何** —— SYMBOL/FOOTPRINT/DEVICE 库段与 SCH/SIMULATION 容器段
   计入 `documents_parsed`（成功分段归并），但其本身无规则可检几何，规则适用性由 `rules` 表
   na/executed 另行披露。（已知局限，非隐藏缺陷。）

---

## 7. 脱敏诊断包（--diagnostic-bundle）

```bash
eprj3-doctor check <工程> --diagnostic-bundle PATH.zip
```

写包后 stdout 打印**包内清单**供用户预览确认；退出码与 check 一致（有 error 或 strict 下有 warning → 1）。

### 包内文件

| 文件 | 内容 |
| --- | --- |
| `README.txt` | 内容与隐私边界说明。 |
| `environment.json` | `tool_version` / `python` / `os` / `platform` / `format`（仅 folder 等枚举）。 |
| `coverage.json` | 覆盖率计数、`unknown_record_types`、`coverage_status`，及 `effective_config` 的 `profile` / `sha256` / `disabled_rules`。 |
| `warnings.json` | 跳过/降级对象的 `reason` + **文件类型（扩展名）** + **行号**。 |
| `findings.json` | `rule_id` + `subtype` + **匿名对象 id**（`sha1(原 id)[:12]`）+ `severity`。 |

### 去除清单（隐私边界）

- 坐标（x/y，mm/mil）、网络名、位号、器件型号、BOM、工程名、原文/message。
- **绝对路径与用户名**：文件仅保留扩展名（如 `.epcb2`），不保留目录与文件名。
- 对象 id 以 `sha1(原 id)[:12]` 匿名化（十六进制，不可逆还原原始 id）。
- 有效配置仅保留 `profile` / `sha256` / `disabled_rules`，**不含具体阈值与来源路径**。
- 环境信息不含主机名（不调用 `platform.node()`）。

### 预览流程

1. 运行 `--diagnostic-bundle PATH.zip`，stdout 列出包内文件与 warnings/findings 计数。
2. 用户解压预览（或 `python -c "import zipfile; ..."` 读取）确认无隐私后再外发。
3. `tests/test_coverage.py::DiagnosticBundlePrivacyTest` 断言包内所有文本不含
   工程名 / 网络名 GND/VCC / 位号 R1 / 绝对路径 `D:\`。

---

## 8. 报告渲染与兼容性

- `check`：`report["coverage"] = build_coverage(...)`，json / markdown / terminal 三格式均带。
  - terminal 尾部一行：`覆盖率: <STATUS> (unknown=N, skipped=M, warnings=W; 文档 parsed/discovered)`。
  - markdown 增「## 覆盖率与有效配置」节：含 sources / sha256 / disabled / 规则覆盖表（含 na）。
- `parse`：输出 IR 含 `parse_stats` 与 `coverage` 节。
- **无 coverage 时 reporter 输出逐字节不变**（`tests/test_coverage.py::NoCoverageByteIdenticalTest`
  以黄金对照字符串断言 terminal/markdown/json 三格式）。