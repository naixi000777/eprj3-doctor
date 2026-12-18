# 把 EPRJ3 Doctor 嵌入官方 easyeda-cli-skill 工作流

> **定位：独立接入指南，不是官方联合产品，也未向上游提交或获采用。** 分工是「AI 用官方 CLI 生成/修改设计，Doctor 独立验收，官方 API 只导出已过门禁的版本」。截至 2026-12-18，本文命令与 API 签名已对当前 Doctor v0.3.1 和本机嘉立创 EDA 专业版 `4.1.123.e61f456f` 核对。**端到端闭环随后已真实跑通**：见 [官方 CLI 实跑与公开证据](OFFICIAL_CLI_LOOP.md) 与仓内 [manifest](../evidence/official-cli-loop/manifest.json)。本文保留一般接入说明；第 5 节脚本是最初参考实现，实际成功版本与排障事实以实跑证据为准。

参考的官方技能：[easyeda/easyeda-cli-skill](https://github.com/easyeda/easyeda-cli-skill)，本次查阅基线 `0bbcd31e0903db6b4ca2db35129d8a68fea27bb0`。该技能明确要求以已安装客户端的 `--help`、`doc api`、`doc format` 为准；版本不同时先重新查询，不要照抄本文参数。

## 1. 为什么把两者放在一起

| 层 | 谁来做 | 输入 → 输出 | 不负责什么 |
|---|---|---|---|
| 生成与编辑 | AI Agent + 官方 `easyeda-cli-skill`，通过本机 `lceda-pro` / `easyeda-pro` 的 Source API、编辑器 API | 需求 → `.eprj3` 文件夹设计源码 | 不把“保存成功”或“AI 说修好了”当作验收通过 |
| 验收门禁 | `eprj3-doctor check --strict` | 冻结的磁盘工程 → 确定性报告、退出码 | 不生成或修改设计，不导出制造文件 |
| 制造导出 | 官方 CLI 的 `invoke` 调用 `eda.pcb_ManufactureData` | 已通过门禁的 PCB → Gerber、BOM、贴片坐标等 | 不替代完整官方 DRC、工艺审查或供应链确认 |

```text
需求 / 变更
   ↓
[0] 检测官方 CLI、锁版本、选定工程根与导出目录
   ↓
[1] easyeda-cli-skill 生成或修改工程源码 ──→ 等待磁盘持久化
   ↓
[2] eprj3-doctor check "$PROJECT" --strict --format json --json-out ...
   ├─ 非 0 / error>0 / warning>0 / coverage≠FULL → HOLD，不导出；把 findings 交回 Agent 修正后重验
   └─ exit 0 且 error=0、warning=0、coverage=FULL → 允许进入制造导出
   ↓
[3] 官方 CLI 重新打开同一工程 → invoke 导出 → 核对落盘文件非空 → 记录哈希
```

**关键点：验收不再调模型。** `check` 的报告由离线规则引擎生成；AI 诊断是可选附加层。即使不用模型或模型调用失败，门禁结论也只由确定性检查决定。

## 2. 准备：发现客户端并固定版本

先由 Agent 读取官方技能并执行它要求的只读检测，不要从记忆里猜可执行文件路径或 API。

```powershell
# 仓库外准备官方技能；<skill-dir> 指包含 SKILL.md 的目录。
git clone https://github.com/easyeda/easyeda-cli-skill <skill-dir>
powershell -NoProfile -ExecutionPolicy Bypass -File "<skill-dir>\scripts\detect-easyeda-cli.ps1" -Text
```

本机实测检测到大陆版 `lceda-pro`，安装目录 `D:/lceda-pro`，版本 `4.1.123.e61f456f`。随后只读探测：

```powershell
lceda-pro doctor
lceda-pro mode query
```

实测分别返回 `connected:true`、`bridgeVersion:4.1.123.e61f456f`、`versionMatch:true` 和 `mode:HALF_OFFLINE`。这只能证明本机这次探测的状态，不是其他客户端版本或模式的兼容承诺。

还要准备已安装的 Doctor v0.3.1（见 [README 的 30 秒安装](../README.md#30-秒安装)）和一个可写的独立工作目录。以下约定变量：

- `PROJECT`：工程索引的**磁盘绝对路径**，例如 `D:/work/board/MyBoard.eprj3`；Doctor 也接受其所在文件夹。
- `RUN_DIR`：本次运行门禁报告、导出清单和哈希的独立目录。
- `EXPORT_DIR`：仅在门禁通过后创建的制造导出目录，优先放在官方技能允许的工程目录之内。

不要把最终导出目标指到已有量产版本上；官方技能要求对写入位置和覆盖策略先作明确选择。`lceda-pro` 的 PowerShell 标准输出捕获有已知怪癖，脚本集成建议由 Python `subprocess`、Git Bash 或官方技能提供的检测器处理，并对每条 JSON 先检查 `ok`。

## 3. 生成阶段：由官方技能写设计，Doctor 不代写

让 Agent 按官方 `easyeda-cli-skill` 的原始指令执行：检测 → `doctor` / `mode query` → 创建或打开会话 → 使用实时 `doc` 查询到的 Source API / 编辑器 API 创建与修改 → `format validate` 检查生成的源记录 → 保存 → 等待持久化。

与交接给 Doctor 直接相关的官方规则：

1. **等磁盘版本稳定。** 对 `.eprj3` 文件夹工程，Source 写入后等待 `eda.sch_SourceDocument.waitForPersistReady({ projectId, timeoutMs })`；导出或交给其他进程读取的是磁盘，不是内存或界面缓存。需要画布派生结果时另有 `waitForAllDocsConsistent`，二者用途不同。
2. **让官方 CLI 保存设计。** 官方文档说明 `.eprj3` 是双向同步文件夹；编辑器保存落盘后，Doctor 才有稳定输入。不要在 Doctor 门禁前后同时让 Agent 改工程。
3. **只让官方技能改设计。** Doctor 的 `check` 只读；不要把其窄范围实验能力 `apply-fix` 默认接进这条自动导出链，更不要用普通文本编辑器绕过官方 API 权限与校验。
4. **管理会话。** 只关闭本次由 CLI 创建的会话；用户自己打开的会话不关闭、不中止。官方技能建议脚本完成任务后用 `session close --session <id> --destroy true` 关闭自建会话。`stop` 是停本地服务，不是 routine cleanup，不要自动调用。

生成完成后可保持会话供后续导出，也可以让 Agent 等待落盘后先关闭；如果 Doctor 判为不通过，再由 Agent 重新打开同一工程，按结构化 findings 修订并再次等待持久化。

## 4. 验收阶段：一个可机读的硬门禁

在工程落盘后、制造导出前执行：

```powershell
$GateDir = "$RUN_DIR\gate"
New-Item -ItemType Directory -Force -Path $GateDir | Out-Null
eprj3-doctor check "$PROJECT" --strict --format json --json-out "$GateDir\doctor.json"
$GateExit = $LASTEXITCODE
$Report = Get-Content "$GateDir\doctor.json" -Raw -Encoding UTF8 | ConvertFrom-Json

if (
  $GateExit -ne 0 -or
  $Report.summary.error -ne 0 -or
  $Report.summary.warning -ne 0 -or
  $Report.coverage.coverage_status -ne "FULL"
) {
  throw "HOLD：Doctor 门禁未通过；保留报告并把 findings 交回 Agent，禁止进入制造导出。"
}
```

为什么四个条件都要看：

- **`--strict`**：默认 `check` 只有 error 才返回 1，warning 仍是退出码 0；加 `--strict` 后才把 warning 当阻断。比如仓库中的 `silk-over-pad`，默认 exit 0 但仍有 1 条 W001，不能据此直接投产。
- **显式检查 `error=0`、`warning=0`**：防止包装脚本只看进程退出码，或把 `summary.passed=true`（默认口径下 warning 不使 `passed` 变 false）误当严格通过。
- **`coverage_status == FULL`**：退出码 0 本身不足以说明输入已被完整识别；覆盖不足或未能判定的输入必须 HOLD，而不是猜测通过。
- **无 AI 分支**：门禁命令不加 `--ai-report`，不要用模型对报告的乐观解读覆盖规则发现。

### 给 Agent 的回环信号

把 `$GateDir\doctor.json` 当作机器可读回执，而不是一段自然语言：

| 报告信号 | 下一步 |
|---|---|
| 非零退出 / 配置、路径或解析错误 | 检查是否用对客户端版本、工程是否已落盘、路径是否有效；不要带着不完整报告导出 |
| `findings[]` 的 `rule_id`、`severity`、`location`、`extra` | Agent 回到官方 CLI 按定位修正；一次只做可解释的变更，重新落盘、重新跑完整门禁 |
| `coverage_status != FULL` 或存在未能判定的对象 | HOLD；补充输入、修复源文件或人工复核定规则后再验，不把未知改写成通过 |
| exit 0、error=0、warning=0、FULL | 记录报告哈希和检查时间，冻结该版本，进入第 5 节 |

这里的 PASS 是**本次有限规则集和输入范围**的通过，不是完整官方 DRC、电气正确性、EMC、热、采购或实物签核。若用户的目标包含这些，必须在官方客户端内另做对应检查并留档。

Agent 也可通过 Doctor 的 MCP 入口调用只读 `check_project` 获取结构化结果；本文采用 CLI 是为了让门禁独立于具体 Agent 宿主、退出码和 JSON 都便于归档。MCP 工具与修复语义见 [Agent 接入指南](agent-integration.md)。

## 5. 制造阶段：门禁通过后才调用官方导出 API

官方 `lceda-pro --help` 没有独立的 `export gerber` 顶层子命令；本机 `doc api` 显示制造文件通过 `eda.pcb_ManufactureData` 的异步方法生成，再用 `eda.sys_FileSystem.saveFileToFileSystem` 保存。以下方法在本机安装文档中可见，均标为 **beta**，需以实际安装文档为准：

| 方法 | 安装文档中的主要参数 | 返回 |
|---|---|---|
| `eda.pcb_ManufactureData.getGerberFile(...)` | `fileName?`, `colorSilkscreen?`, `unit?`, `digitalFormat?`, `other?`, `layers?`, `objects?` | `File \| undefined`，PCB 制版文件数据 |
| `eda.pcb_ManufactureData.getBomFile(...)` | `fileName?`, `fileType?`（`xlsx`/`csv`）, `template?`, `filterOptions?`, `statistics?`, `property?`, `columns?` | `File \| undefined`，BOM 数据 |
| `eda.pcb_ManufactureData.getPickAndPlaceFile(...)` | `fileName?`, `fileType?`（`xlsx`/`csv`）, `unit?`（`mm`/`mil`） | `File \| undefined`，贴片坐标数据 |
| `eda.sys_FileSystem.saveFileToFileSystem(uri, fileData, fileName?)` | `uri` 指向完整文件或目录；`fileData` 为 `File \| Blob` | `Promise<boolean>`，明确检查返回值 |

现场可用下面的只读查询重新确认签名、返回和示例，而不是把整份 API 命名空间倒入上下文：

```powershell
lceda-pro doc api --class-name PCB_ManufactureData --method-name getGerberFile
lceda-pro doc api --class-name PCB_ManufactureData --method-name getBomFile
lceda-pro doc api --class-name PCB_ManufactureData --method-name getPickAndPlaceFile
lceda-pro doc api --class-name SYS_FileSystem --method-name saveFileToFileSystem
```

### 参考导出脚本

仅在完成第 4 节门禁后，由官方 CLI 打开已冻结的同一工程，执行 `invoke`。下例假定 PCB 已就绪，用默认制造参数生成三类常用交付物；文件命名为占位，实际项目名与工艺选项由用户确认。不要把这段脚本放进生成阶段，也不要在门禁失败分支运行它。

```javascript
// export_mfg.js：由 lceda-pro invoke --code-file 执行，args 为 {"outDir":"<forward-slash export dir>"}
const outDir = __CLI__.args.outDir;
const results = {};

async function saveExport(key, fileName, makeFile) {
  const file = await makeFile();
  if (!file) throw new Error(key + ': 官方导出器返回空文件');
  const saved = await eda.sys_FileSystem.saveFileToFileSystem(outDir + '/' + fileName, file);
  if (!saved) throw new Error(key + ': 写入被拒绝或失败');
  results[key] = { fileName, bytes: file.size, type: file.type || null, saved: true };
}

await saveExport('gerber', 'MyBoard_Gerber.zip', () =>
  eda.pcb_ManufactureData.getGerberFile('EPRJ3_Gate_Gerber'));
await saveExport('bom', 'MyBoard_BOM.csv', () =>
  eda.pcb_ManufactureData.getBomFile('EPRJ3_Gate_BOM', 'csv'));
await saveExport('pick_and_place', 'MyBoard_PnP.csv', () =>
  eda.pcb_ManufactureData.getPickAndPlaceFile('EPRJ3_Gate_PnP', 'csv', 'mm'));

return results;
```

调用形态（会话 ID 从 `open` 的 JSON `value.sessionId` 读取；此处用占位符表示已经解析出的值）：

```powershell
# 只用官方 CLI 打开已过门禁的磁盘工程；先创建空的 EXPORT_DIR，路径用正斜杠。
# <SESSION_ID> 为 open 返回的 value.sessionId，<EXPORT_DIR_FWD> 为导出目录的绝对路径。
lceda-pro invoke --session <SESSION_ID> --ext-uuid eda --code-file .\export_mfg.js --args '{"outDir":"<EXPORT_DIR_FWD>"}' --timeout 180000
lceda-pro session close --session <SESSION_ID> --destroy true
```

本机 `SYS_FileSystem.saveFileToFileSystem` 的文档还明确提示：写路径受客户端白名单约束；CLI 无头运行内置 `eda` 扩展时，`invoke` 要带 `--ext-uuid eda` 才能通过外部交互权限校验。上面的命令已带该参数，不能据此认为任何路径都可写。不要把 `saveFileToFileSystem` 返回 `false` 当作已保存，也不要用旧的、带第四参数的覆盖示例。官方技能建议将导出写在允许的工程根下；覆盖已有量产文件前要单独确认。

### 导出后的落盘核对

至少验证「门禁通过后才生成、文件真实存在、非空、版本对应」：

- 比对 `$GateDir\doctor.json` 记录的工程路径/时间与导出版本，确保导出前没有继续改设计或切换其他会话/工程。
- 检查 `MyBoard_Gerber.zip`、BOM、贴片坐标均落盘且字节数大于 0；若导出器声称生成 ZIP，再验证压缩包能打开且包含预期制造层，而不仅是看扩展名。
- 计算 SHA-256 并写入本次 `$RUN_DIR` 清单；归档 Doctor 报告、官方 CLI 原始 `invoke` JSON、导出回执和哈希。不要把 API key 或用户私人绝对路径写入公开回执。
- BOM 的字段、默认模板、筛选条件、封装与采购信息由真实项目决定；Doctor 的有限 BOM 检查不等于 BOM 可直接下单。Gerber/钻孔可制造性仍需实际板厂工具与官方 DRC 复核。

## 6. 对 Agent 的最小操作约束

可以把以下规则直接作为 Agent 的 system prompt 片段，与官方技能一起加载：

```text
涉及 .eprj3 生成、修改、保存、导出时，遵循已安装的官方 easyeda-cli-skill。
先检测并记录真实 CLI、版本、运行模式；所有命令/API/格式以本机 --help 与 doc 输出为准。
你是唯一的设计写入者；Doctor 只读验收。保存并等待持久化后，先运行：
eprj3-doctor check "<PROJECT>" --strict --format json --json-out "<RUN_DIR>/gate/doctor.json"
仅当进程退出码 0，且 summary.error=0、summary.warning=0、coverage_status=FULL，才允许调用制造导出。
任何非零退出、warning、coverage 非 FULL、解析错误或来源不确定：停止导出，报告 findings，修复后从生成/落盘阶段重来。
不得编辑 Doctor 报告、关闭用户的会话、把 AI 解释当作验收结论，或声称有限规则通过等于可制造。
```

这样 AI 的价值在生成、理解结构化 findings、提出并执行修订；Doctor 的价值在独立判定；官方 CLI 的价值在真实编辑器和文件格式能力。三者责任不混在一起，评审才能逐项追到命令、报告和产物。

## 7. 实测状态：从早期空返到端到端闭环

**已核对：**

- 官方技能仓库基线、安装说明和本机 `lceda-pro --help`、`doctor`、`mode query`；检测到客户端 `4.1.123.e61f456f`，Doctor 源码与公开 wheel CLI 均为 `0.3.1`。
- 本机 `doc api` 返回的 `PCB_ManufactureData.getGerberFile`、`getBomFile`、`getPickAndPlaceFile` 与 `SYS_FileSystem.saveFileToFileSystem` 的异步签名、返回类型、beta 标记及路径/扩展权限提示。
- Doctor 的硬门禁行为：`good-board` 在公开 v0.3.1 CLI `--strict` 下退出 0、0 problem、`coverage_status=FULL`；坏板/有 warning 样例按预期阻断，模型兼容实测单独记录于 [MODEL_COMPATIBILITY.md](MODEL_COMPATIBILITY.md)。

**后续实测已完成，以下旧空返记录仅保留作排障背景：**

- 在本机真实 EDA 中，把仓库 `good-board` 合成样例复制到独立工作目录后，以官方 CLI `open --path ... --headless true` 成功建立了新的自建会话；第一次 `invoke --ext-uuid eda` 调用已取得 API 对象，但 `getGerberFile` 返回空文件，脚本按设计抛出错误、**没有导出任何文件**。
- 随后的非抛出诊断调用在 180 秒预算内超时，未产生 Gerber/BOM/贴片文件。该会话已用官方 CLI `session close --session ... --destroy true` 关闭，未触碰用户已有会话。超时不证明其他真实工程必然失败，也不能算导出通过。
- 根因后来经实际运行证实：headless `open` 成功只建立会话，初始标签页是 Start Page，PCB 尚未加载；显式 `openDocument` + `waitForDocumentReady` 后，同一类官方 getter 返回真实非空 `File`。此外，`save()` 返回真不等于磁盘已同步，必须核对实际工程文件；Gerber/ZIP 含生成时间，不能把跨运行字节哈希不同当失败。最终修正版导出代码、完整四阶段 Doctor 退出码 `1→0→1→0`、三类导出内容核验、原始回执与独立重跑结果见 [OFFICIAL_CLI_LOOP.md](OFFICIAL_CLI_LOOP.md) 与 [evidence/official-cli-loop](../evidence/official-cli-loop/manifest.json)。合成 `good-board` 的空返没有被包装成成功；成功证据来自固定公开真实工程。
- 未修改或提交 `easyeda-cli-skill` 上游，未获其官方背书，不做对其他 EDA 版本、在线模式或所有工程的保证。扩展 v0.3.3 是编辑器内独立只读入口，与本参考导出流程亦须分开验收。
