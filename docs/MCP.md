# eprj3-doctor MCP 服务器

## MCP 是什么，本服务器提供什么

MCP（Model Context Protocol）是 AI Agent 宿主（Claude Desktop、Claude Code、DSH 等）与外部工具之间的标准协议。宿主通过 MCP 发现并调用工具，把「解析工程、跑体检、查规则」这类能力直接接进对话。

`eprj3-doctor mcp` 启动一个 **stdio 传输**的 MCP 服务器：

- 逐行读 stdin，每行一个 JSON-RPC 2.0 请求；响应写成**单行 JSON + 换行**到 stdout 并立即 flush；
- **stdout 只输出 JSON-RPC 响应**，启动提示等日志/诊断一律走 stderr；
- stdin/stdout/stderr 统一强制 UTF-8（`errors="replace"`），Windows 中文控制台不会乱码；
- **只用 Python 标准库，零第三方依赖**；stdin EOF 时进程以退出码 0 结束。

支持的方法：`initialize`（协议版本协商，支持 `2024-11-05` / `2025-03-26` / `2025-06-18`，未知版本回落 `2024-11-05`）、`ping`、`tools/list`、`tools/call`；`notifications/*` 通知不回响应。

提供 **13 个工具**（基础 6 + RC3 设计测试 7），全部只读、不修改工程文件：

**基础工具（6）**

| 工具 | 用途 |
| --- | --- |
| `check_project` | 离线体检：解析工程 → 加载规则 → 跑全部规则，返回 JSON 体检报告 |
| `parse_project` | 只解析不体检，返回结构化中间 JSON（IR，`eprj3-doctor.ir/v1`） |
| `validate_project` | 调嘉立创官方 `validate-source.js` 做整文件格式校验（需 Node.js） |
| `list_rules` | 返回默认规则配置 JSON，可作自定义规则的基底 |
| `suggest_fixes` | 体检 + 确定性结构化修复建议（safe/manual 分级，纯几何/集合运算，不调用 AI） |
| `verify_fix` | 工程语义 Diff 与修复验收（四态 verdict，拦截删器件/关规则/换配置等假修复） |

**RC3 设计测试工具（7）**

| 工具 | 用途 |
| --- | --- |
| `inspect_baseline` | 查看基线摘要（legacy/full 语义哈希、计数、配置、覆盖、限制） |
| `validate_test_spec` | 校验声明式硬件测试规格格式与语义约束 |
| `run_design_tests` | 对真实工程执行设计测试，逐断言五态 + 聚合退出码（支持 `expected_baseline_full_sha256` 外部完整信任锚） |
| `compare_designs` | 修改前后语义 Diff + 四态 Verified Fix，可叠加设计测试 |
| `explain_test_failure` | 结构化解释失败/未决测试（目标/位置/预期/实际/中文原因/证据/建议，确定性无模型） |
| `analyze_impact` | 修改影响分析（关联网络/共网器件/走线过孔统计 + 板级网络存在性 sch/PCB 对照） |
| `review_component` | 跨文档器件一致性审查（原理图/PCB/BOM 三方有效属性 + 采购风险 + 基线物料变更风险 + 权威物料规格） |

## 快速开始

```powershell
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m pip install .
eprj3-doctor mcp
```

启动后 stderr 出现一行提示（stdout 保持干净），即可被宿主接管。等价入口：`python -m eprj3_doctor.cli mcp`。

手工冒烟（PowerShell，发一个 `ping`）：

```powershell
'{"jsonrpc":"2.0","id":1,"method":"ping"}' | eprj3-doctor mcp
```

预期 stdout：`{"jsonrpc": "2.0", "id": 1, "result": {}}`。

## 宿主接入示例

### Claude Desktop

编辑 `claude_desktop_config.json`（Windows 通常位于 `%APPDATA%\Claude\`），加入：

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

若宿主环境找不到 `eprj3-doctor` 命令，可改用 Python 模块入口（必要时把 `command` 写成 python.exe 的绝对路径）：

```json
{
  "mcpServers": {
    "eprj3-doctor": {
      "command": "python",
      "args": ["-m", "eprj3_doctor.cli", "mcp"]
    }
  }
}
```

### Claude Code

```powershell
claude mcp add eprj3-doctor -- eprj3-doctor mcp
```

### 通用 mcpServers JSON（DSH 等宿主）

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

## 工具参数 / 返回 / 错误语义

所有工具的返回都是 MCP 标准 `result`：`{"content": [{"type": "text", "text": "<JSON 字符串>"}], "isError": <bool>}`。`text` 内是 `ensure_ascii=False` 的 UTF-8 JSON，宿主/模型可直接解析。

| 工具 | 参数 | 返回 text 内容 | isError 语义 |
| --- | --- | --- | --- |
| `check_project` | `project_path`（必填，string）：`.eprj3` 工程目录或索引文件路径；`config_path`（可选，string）：自定义规则配置 JSON 路径；`strict`（可选，bool，默认 false） | 完整体检报告：`schema_version`（`eprj3-doctor.report/v1`）、`project`、`summary{total_findings,error,warning,info,by_rule,passed}`、`findings[]`、`bom[]` | `summary.error > 0`，或 `strict=true` 且 `summary.warning > 0` |
| `parse_project` | `project_path`（必填，string） | 工程 IR：`schema_version`（`eprj3-doctor.ir/v1`）、原理图页/器件/引脚/网络、PCB 焊盘/走线/丝印等 | 恒为 false（解析异常走 isError 文本，见下） |
| `validate_project` | `project_path`（必填，string）；`lenient`（可选，bool，默认 true）：缺失必填字段降级为 warning | 官方校验报告：`ok`、`files_checked`、`total_errors/warnings/infos`、逐文件 `files[]` | `not report["ok"]`；缺 Node.js 或校验脚本时为 true 并附安装提示 |
| `list_rules` | 无 | 默认规则配置：`rules` 键下按规则名组织（id/name/enabled/severity 及阈值参数） | 恒为 false |
| `suggest_fixes` | `project_path`（必填，string）；`rule_ids`（可选，string[]）；`profile`（可选，工艺档） | `{actions:[...], summary}`；动作含 action_id/rule_id/severity/risk_level(safe/manual)/action/target/params/expected_effect/precondition/verify_hint | 恒为 false（无问题时 actions 为空） |
| `verify_fix` | `before_path`/`after_path`（必填，string）；`scope`（可选 {rule_ids,designators,match_mode:any\|all}）；`allowed_changes`（可选语义 Diff 白名单） | 四态 verdict（PASS/PASS_WITH_REMAINING/FAIL/INCONCLUSIVE）+ resolved/remaining/new + semantic_changes/unexpected_changes/deleted_objects 等结构化验收 | `verdict == FAIL` |

RC3 七个设计测试工具的完整参数与 `outputSchema` 以 `tools/list` 实时返回为准（含 `expected_baseline_full_sha256` 外部完整信任锚、`resource_root` 相对资源解析根）；断言参数详见 [docs/rc3/DESIGN_TEST_SPEC.md](rc3/DESIGN_TEST_SPEC.md)。

参数与协议错误的边界：

- **参数问题**（未知工具名、缺必填参数、参数类型不符、未知参数）→ JSON-RPC error `-32602`；
- **工具内部异常**（如路径不存在、解析失败）→ 正常 `result`，`isError: true`，text 为错误说明，**不**抛成 JSON-RPC error；
- 未知 method（带 id）→ `-32601`；无 id 的未知 method 与 `notifications/*` → 静默忽略；
- 行 JSON 解析失败 → `-32700`，`id: null`；非对象请求 → `-32600`。

## 实测示例会话

以下为历史 RC/CC1 时点真实跑通的会话节选（好板 fixture、包版本 0.1.0；`serverInfo.version` 随包版本动态读取）。**它只说明协议形状，不是 v0.2.1 的验证结果**；v0.2.1 发布树已删除旧 `tests/fixtures/eprj3-example` 并新增明确 MIT 派生 `tests/fixtures/mit-example`，报告节选中的旧工程名 `eprj3-example`、BOM 数值/定位仅属历史输出，当前代码对 `good-board`/`mit-example` 的实际输出应以本轮真实运行结果为准；其他旧无许可同源派生夹具许可风险发布后仍未清偿，见[第三方声明](../THIRD_PARTY_NOTICES.md)。

请求（stdin 逐行发送）：

```json
{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "doc-demo", "version": "0.0.0"}}}
{"jsonrpc": "2.0", "method": "notifications/initialized"}
{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "check_project", "arguments": {"project_path": "<仓库根>/tests/fixtures/good-board/project"}}}
```

响应（stdout 逐行返回；`notifications/initialized` 无响应）：

```json
{"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "eprj3-doctor", "version": "0.1.0"}}}
{"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": "{\"schema_version\": \"eprj3-doctor.report/v1\", \"project\": {\"name\": \"eprj3-example\", \"format\": \"folder\", ...（报告全文，单行 1688 字符，此处节选）"}], "isError": false}}
```

第二行 `text` 字段解码后的报告节选（实测值）：

```json
{
  "schema_version": "eprj3-doctor.report/v1",
  "project": {"name": "eprj3-example", "format": "folder"},
  "summary": {"total_findings": 0, "error": 0, "warning": 0, "info": 0, "by_rule": {}, "passed": true},
  "bom": [
    {"device_title": "CR0201-FW-4701GLF", "value": "4.7kΩ", "lcsc_part": "C2107912", "footprint_uuid": "5b9c0c9f42a20be8", "quantity": 6, "designators": ["R1", "R2", "R5", "R6", "R3", "R4"]}
  ],
  "findings": []
}
```

坏板对照：对 `tests/fixtures/silk-over-pad/project` 传 `strict: true`，返回 `isError: true` 且 `summary.warning >= 1`（W001 丝印压焊盘）。

## 故障排查

- **`validate_project` 返回 isError 且提示需要 Node.js**：该工具依赖 Node.js 与嘉立创官方 format-skill 的 `validate-source.js`。安装 Node.js 并确保 `node` 在 PATH 中，然后任选其一提供脚本：设置环境变量 `EPRJ3_VALIDATE_SOURCE_JS` 指向脚本（或仓库目录），或把 `easyeda-format-skill` 仓库放在本仓库同级目录。其余 12 个工具纯 Python 离线运行，无此依赖。
- **Windows 编码**：服务器入口已对 stdin/stdout/stderr 强制 `reconfigure(encoding="utf-8", errors="replace")`，CLI 入口同样强制 stdout/stderr UTF-8；报告中的中文与 Ω 等符号在管道中不会乱码。若宿主侧仍见乱码，检查宿主读取子进程输出时是否按 UTF-8 解码。
- **宿主连不上 / 工具列表为空**：确认命令在宿主环境中可执行（必要时用绝对路径或 `python -m eprj3_doctor.cli mcp`）；确认没有别的程序往该进程 stdout 打印非 JSON 内容——本协议要求 stdout 只出现 JSON-RPC 响应。
- **协议版本**：客户端请求的版本不在支持集合中时，服务器回落 `2024-11-05`；`initialize` 响应中的 `protocolVersion` 即最终协商结果。

## 测试

```powershell
cd eprj3-doctor
python -m unittest tests.test_mcp -v
```

会话式集成测试通过子进程走真实 stdin/stdout 行协议，覆盖协议协商、13 个工具（基础 6 + 设计测试 7，见 tests/test_mcp.py 与 tests/test_mcp_design.py）、通知静默与全部错误码路径。
