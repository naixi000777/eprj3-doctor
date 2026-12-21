# eprj3-doctor Agent 接入指南（查 → 改 → 验）

面向嘉立创 AI 硬件工具赛事作品：让嘉立创 Agent / Claude / DSH / 任意 MCP 宿主
零摩擦接入 `.eprj3` 工程体检与修复闭环。服务器为纯 Python 标准库实现，
**零第三方依赖**，stdio 逐行 JSON-RPC 2.0，兼容协议版本
`2024-11-05` / `2025-03-26` / `2025-06-18`。

核心闭环：

```
check_project（查）→ suggest_fixes（结构化修复建议）
  → safe 动作：Agent 经嘉立创 EDA CLI 执行（先备份）
  → manual 动作：弹窗问用户决策
→ verify_fix（验：resolved / remaining / new，归零判定）
```

---

## 1. 三分钟挂载

### 1.0 准备（一次性）

```bash
pip install -e .            # 仓库根目录；或 pip install .
eprj3-doctor mcp            # 验证：stderr 打印启动横幅，stdin 逐行 JSON-RPC
```

安装后 PATH 中会有 `eprj3-doctor` 可执行文件（Windows 位于
`<Python>\Scripts\eprj3-doctor.EXE`）。找不到命令时，用
`python -c "import shutil;print(shutil.which('eprj3-doctor'))"` 定位绝对路径。

### 1.1 Claude Desktop（claude_desktop_config.json）

```json
{
  "mcpServers": {
    "eprj3-doctor": {
      "command": "eprj3-doctor",
      "args": ["mcp"]
    }
  }
}
```

不在 PATH 时把 `command` 换成绝对路径；等价写法：
`"command": "python", "args": ["-m", "eprj3_doctor.cli", "mcp"]`。

### 1.2 Claude Code（一条命令）

```bash
claude mcp add eprj3-doctor -- eprj3-doctor mcp
```

### 1.3 DSH / 嘉立创 Agent / 通用 MCP 宿主（mcp.json）

```json
{
  "mcpServers": {
    "eprj3-doctor": {
      "command": "eprj3-doctor",
      "args": ["mcp"],
      "env": {
        "EPRJ3_VALIDATE_SOURCE_JS": "<workspace>/easyeda-format-skill"
      }
    }
  }
}
```

`env` 可省略：只有 `validate_project` 需要 Node.js 与官方 format-skill 校验脚本
（环境变量指向脚本文件或仓库目录均可，也自动探测同级 `easyeda-format-skill`）；
其余 12 个工具纯 Python 离线运行，无网络、无 Node 依赖。

---

## 2. 推荐 System Prompt 片段

```text
你是嘉立创 EDA 硬件设计助手，挂载了 eprj3-doctor MCP 工具（全部只读）。
处理 .eprj3 工程时遵循「查 → 改 → 验」闭环：

1. 查：先调 check_project(project_path)。summary.error>0 或 warning>0 时，
   调 suggest_fixes(project_path) 获取结构化修复动作。
2. 改：按 risk_level 分流——
   - safe：可自动执行，但执行前必须先备份工程目录；通过嘉立创 EDA CLI
     按 action.target（file/line/object_id）定位图元，按 params 修改
     （如 move_silkscreen 的 dx_mm/dy_mm，注意 PCB 落盘坐标单位是 mil，
     1mm = 1/0.0254 mil）。一次只改一个动作，改完立即复检。
   - manual：禁止自动执行。弹窗向用户展示 expected_effect 与
     params.guidance，由用户决策后再执行。
3. 验：每轮修改后调 verify_fix(before_path=备份, after_path=当前工程)。
   目标 verdict 为 PASS（或按范围允许 PASS_WITH_REMAINING）；
   remaining 非空则继续下一轮；new 非空说明修复引入新问题，必须回滚或修正。
4. 汇报：向用户输出 resolved/remaining/new 计数与剩余问题清单，
   不得在未归零时宣称“已修复”。
```

---

## 3. 核心六工具契约表（另含 7 个设计测试工具，共 13 个）

完整 13 个工具（基础 6 个 + 设计测试 7 个：`inspect_baseline` / `validate_test_spec` / `run_design_tests` / `compare_designs` / `explain_test_failure` / `analyze_impact` / `review_component`）说明与协议细节见 [MCP.md](MCP.md)。

| 工具 | 必填参数 | 可选参数 | 返回（text 内 JSON） | isError 判定 |
|---|---|---|---|---|
| `check_project` | `project_path` | `config_path`、`strict` | 完整体检报告 `{summary, findings, bom}` | `error>0`（`strict` 时含 `warning>0`） |
| `parse_project` | `project_path` | — | IR（`eprj3-doctor.ir/v1`） | 恒 `false`（异常除外） |
| `validate_project` | `project_path` | `lenient`（默认 true） | 官方 validate-source.js 校验报告 | `ok==false`；缺 Node/脚本时返回安装提示 |
| `list_rules` | — | — | 默认规则配置 JSON | 恒 `false` |
| `suggest_fixes` | `project_path` | `rule_ids: string[]` | `{actions:[...], summary}` | 恒 `false`（无问题时空列表；异常除外） |
| `verify_fix` | `before_path`、`after_path` | `scope:{rule_ids[],designators[]}`、`allowed_changes` | 四态 `verdict`（`PASS / PASS_WITH_REMAINING / FAIL / INCONCLUSIVE`）+ `resolved / remaining / new` + `semantic_changes / unexpected_changes / deleted_objects` | `verdict == FAIL` |

所有 `inputSchema` 均为 `type=object` + `additionalProperties:false`。
`suggest_fixes` / `verify_fix` 内部固定使用**默认规则配置**重新 parse + run_rules；
自定义阈值体检请用 `check_project(config_path=...)`。

### 3.1 修复动作结构（suggest_fixes）

```json
{
  "action_id": "A001",
  "rule_id": "W001",
  "severity": "warning",
  "risk_level": "safe",
  "action": "move_silkscreen",
  "target": {"file": "pcb/PCB1.epcb2", "line": 361, "designator": "C1",
             "net_name": "VCC", "object_id": "af904f310668056ee18",
             "x_mm": 7.337781, "y_mm": 7.221982},
  "params": {"object_id": "af904f310668056ee18", "dx_mm": -0.35, "dy_mm": -0.5774,
             "clearance_mm": 0.1, "from_x_mm": 7.337781, "from_y_mm": 7.221982,
             "to_x_mm": 6.987781, "to_y_mm": 6.644582},
  "expected_effect": "丝印 'C1' 平移 (-0.3500, -0.5774) mm 后不再压焊盘且回到板框内（保留 0.1mm 余量），W001 消除",
  "precondition": "备份工程文件；确认丝印对象仍存在且坐标未变；按 object_id 定位 STRING/ATTR 图元后修改其 x/y（PCB 坐标单位 mil，1mm=1/0.0254mil）",
  "verify_hint": {"rule_id": "W001", "designator": "C1"}
}
```

`risk_level` 语义（宿主必须遵守）：

- **safe**：参数齐全、纯几何/编号推导，可由 Agent 自动执行；**仍建议先备份工程**。
- **manual**：涉及电气意图、选型或人为决策，**必须弹窗问用户**，不得自动执行。

动作枚举与风险分级：

| action | 触发规则 | risk_level | params 要点 |
|---|---|---|---|
| `move_silkscreen` | W001（silk_on_pad / silk_out_of_board） | safe | `object_id`(丝印 id)、`dx_mm`/`dy_mm` 最小平移（0.1mm 余量，多焊盘取可行方向）；无可行平移时降级 manual |
| `set_track_width` | E004 | safe | `track_id`、`width_mm=required_min_width_mm` |
| `assign_designator` | E002 缺失/未编号 | safe | `component_id`、`suggested_designator`（同前缀 max+1，不与现有位号冲突）；precondition 注明改号后需同步 PCB |
| `rename_designator_decision` | E002 重复 | manual | 定位 + guidance，不臆造数值 |
| `connect_pin_or_net` | E001 | manual | 引脚/焊盘/单端网络定位 + guidance |
| `bind_footprint` | E003 | manual | 封装 uuid + guidance |
| `sync_sch_pcb` | E005 | manual | `scope=missing_in_pcb/extra_in_pcb` + guidance |
| `select_lcsc_part` | W002 | manual | 器件型号 + guidance |
| `draw_board_outline` | W003 | manual | PCB 名 + guidance |
| `review_finding` | **未知/新增规则兜底**（如 E006/W004/W005） | manual | `rule_id`、`message`、`location` + guidance；不崩溃、不静默丢弃 |

同一丝印的压焊盘 + 出板框两条 finding 合并为**一个** `move_silkscreen` 动作。
建议纯确定性（不调用 AI）：同一输入两次调用输出逐字节一致。

### 3.2 verify_fix 判定语义

- finding 身份键 = `(rule_id, designator or "", extra 中 component_id/pad_id/track_id/object_id 之一 or "file:line")`；同键多条按出现次数做多集差。
- `resolved`：before 有、after 无（取 before 侧 finding）；`remaining`：两侧都有（取 after 侧）；`new`：after 新引入（取 after 侧）。
- `zeroed`：after 侧 `error==0 且 warning==0`。
- `scoped_zeroed`：给定 `scope` 时，仅统计命中 `scope.rule_ids` **或** `scope.designators` 的 after 侧 error/warning 是否归零（两列表皆空=不限；未给 scope 时等于 zeroed）。适合“只修了 W001/C1，先确认这一项归零”的增量复检。

### 3.3 错误码与超时降级

| 场景 | 表现 |
|---|---|
| 非法 JSON 行 | JSON-RPC error `-32700`（id=null） |
| 缺 method / 非对象请求 | `-32600` |
| 未知方法 | `-32601` |
| 未知工具、缺必填参数、参数类型错误（含 `rule_ids` 元素非字符串） | `-32602` |
| 工具内部异常（路径不存在、scope 未知键等） | `result.isError=true` + 中文错误文本，**不是** JSON-RPC error |
| `validate_project` 缺 Node.js / 官方脚本 | `isError=true` + 安装提示，不影响其余工具 |

超时降级建议：全部工具离线运行，fixture 级工程 <1s，大工程数秒；宿主超时建议
≥60s。超时后重试一次；仍失败则降级为只调 `check_project` 并提示用户人工处理，
不要静默跳过体检。服务器 stdout 只输出 JSON-RPC 响应，日志一律走 stderr。

---

## 4. 只读与并发安全

- **doctor 全部 6 个工具只读工程文件**：parse / run_rules / suggest / verify 均不写盘、
  不改工程、不产生临时文件。写操作**只发生在 Agent 侧**（嘉立创 EDA CLI 或直接改
  源码文件），且必须先备份。
- `suggest_fixes` 的建议是“待执行提案”，调用本身不触发任何修改。
- **多会话并发 parse 安全**：无共享可变状态、无锁文件、无缓存写盘；多个 Agent 会话
  可同时体检同一工程。并发“改”请各会话使用自己的备份副本，改完用
  `verify_fix(before_path=备份, after_path=工作副本)` 复检，避免互相覆盖。
- 单位约定：PCB 落盘坐标为 mil（`mil = mm / 0.0254`），原理图为 10mil；
  契约中所有 `*_mm` 字段均为毫米，Agent 写盘时自行换算。

---

## 5. 完整示例会话节选（官方 MCP Inspector 实测）

实测命令（对全局安装的 `eprj3-doctor`，原始 stdout 归档见
[inspector-suggest-fixes.json](verify-evidence/inspector-suggest-fixes.json) 与
[inspector-verify-fix.json](verify-evidence/inspector-verify-fix.json)）：

```bash
# 查 + 建议：silk-over-pad fixture（C1 丝印压焊盘，W001×1）
node .../inspector/clients/launcher/build/index.js --cli eprj3-doctor mcp \
  --method tools/call --tool-name suggest_fixes \
  --tool-arg project_path=tests/fixtures/silk-over-pad/project

# 验：before=原 fixture，after=按建议平移 dx=-0.35/dy=-0.5774mm 后的副本
node .../inspector/clients/launcher/build/index.js --cli eprj3-doctor mcp \
  --method tools/call --tool-name verify_fix \
  --tool-arg before_path=tests/fixtures/silk-over-pad/project \
  --tool-arg after_path=<修复副本目录>
```

`suggest_fixes` 返回（text 内 JSON，节选）：

```json
{
  "actions": [{
    "action_id": "A001", "rule_id": "W001", "risk_level": "safe",
    "action": "move_silkscreen",
    "target": {"file": "pcb/PCB1.epcb2", "line": 361, "designator": "C1",
               "object_id": "af904f310668056ee18"},
    "params": {"object_id": "af904f310668056ee18", "dx_mm": -0.35, "dy_mm": -0.5774,
               "clearance_mm": 0.1, "to_x_mm": 6.987781, "to_y_mm": 6.644582},
    "verify_hint": {"rule_id": "W001", "designator": "C1"}
  }],
  "summary": {"total_actions": 1, "safe": 1, "manual": 0,
              "report": {"total_findings": 1, "error": 0, "warning": 1, "passed": true}}
}
```

Agent 侧执行（示意）：备份工程 → 定位 `pcb/PCB1.epcb2` 第 361 行 ATTR
`af904f310668056ee18` → `x: 288.889 → 275.1095`、`y: 284.33 → 261.5977`（mil）→ 保存。

`verify_fix` 返回（text 内 JSON，节选）：

```json
{
  "resolved": [{"rule_id": "W001", "message": "丝印 'C1' 压到焊盘 C1:2",
                "location": {"designator": "C1", "file": "pcb/PCB1.epcb2", "line": 361}}],
  "remaining": [], "new": [],
  "before_summary": {"total_findings": 1, "error": 0, "warning": 1},
  "after_summary": {"total_findings": 0, "error": 0, "warning": 0, "passed": true},
  "zeroed": true, "scoped_zeroed": true
}
```

两次调用 `isError` 均为 `false`，闭环归零。反向用例（好板 → 追加 5mil 细 VCC 走线）
`verify_fix` 会报 `new` 含 E004 且 `isError=true`，见
`tests/test_fix_contract.py::test_05_verify_detects_new_e004`。

---

## 6. Fixture 速查（回归与演示）

| fixture（tests/fixtures/…/project） | 预期 | 演示点 |
|---|---|---|
| `good-board` | 0 问题 | suggest 空列表、verify 恒 zeroed |
| `silk-over-pad` | W001×1 | safe `move_silkscreen` + 真实应用偏移后 resolved |
| `sch-pcb-mismatch` | E005×2 | 全 manual `sync_sch_pcb` |
| `client-native-minimal` | E001×4 + E002 + W003 | safe `assign_designator`（U1，不冲突） |
| `no-outline` | W003×1 | manual `draw_board_outline` |

本地全量回归：

```bash
EPRJ3_VALIDATE_SOURCE_JS=<easyeda-format-skill 目录> python -m unittest discover -s tests
```
