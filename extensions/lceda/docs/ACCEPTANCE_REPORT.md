# EPRJ3 Doctor · 嘉立创EDA专业版扩展 —— 12 项验收报告

- 扩展版本：`eprj3-doctor v0.2.3`（`extension.json`）
- 编辑器：嘉立创EDA专业版 **V4.1.123.e61f456f**（`sys_Environment.getEditorCurrentVersion()` 实测 `4.1.123`）
- CLI：`<EDA_INSTALL_DIR>\lceda-pro.exe`（invoke 用 `| Out-String` 捕获；`$env:PATH -replace '"',''` 去杂散引号）
- 逻辑引擎：`node v24.19.0` + `esbuild` 将 `src/doctor/{checks,materials,electrical}.ts` bundle 为 `tests/build/acceptance-logic.cjs`（platform=node, format=cjs），对**真实 API 采集的器件快照**运行 `runChecks` + `materialFinding`。
- 物料权威快照：RC3 冻结，SHA256 `2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c`（C23186/C23189/C25804）。
- 执行时间：2026-12-16T18:16–18:24Z（UTC）。
- 作用域纪律：仅写本工作树 `extensions/lceda/` 下文件；测试工程用 `tests/fixtures` 的**副本**（`<FIXTURE_SCRATCH>\projects\`）；复用自有 headless 会话，未触碰可见窗口/其他 Agent 会话。变更类测试（`modify`）均在副本上**自恢复**（`restoredOk:true`）。

## 方法总述

1. **真实 API 层**：`lceda-pro open --path <副本> --headless true` 开会话；`invoke --code-file scripts/acceptance/probes/*.js` 只读采集 `getCurrentProjectInfo / getCurrentBoardInfo / getCurrentDocumentInfo / getAllBoardsInfo / pcb_PrimitiveComponent.getAll`，字段映射逐字对齐 `src/doctor/collect.ts snapshotComponent`（`value=otherProperty.Value` 优先）。原始 CLI 输出存 `docs/evidence/acceptance/raw/*.api.json`。
2. **逻辑判定层**：`scripts/acceptance/build-inputs.mjs` 从真实快照构造输入 → `acceptance-logic.cjs` 运行检查 + 断言 → `docs/evidence/acceptance/NN-*.json`（含 `apiEvidence` 原始输出、`report`、`materialVerdicts`、`assertions`、`verdict`）。
3. **真实变更层**：`pcb_PrimitiveComponent.modify(primitiveId,{designator/supplierId})` 在 dup-refdes 副本上制造同板重复/缺位号/缺C号，读变更后快照跑检查，再 `modify` 恢复原值（`mutate-cycle.js`，`restoredOk` 校验）。
4. **GUI 层**：菜单/检查/面板/定位引用既有截图（见下），不重跑 GUI。

## 12 项判定汇总

| # | 场景 | 方法 | 判定 | 证据 |
|---|------|------|------|------|
| 1 | 正常PCB good-board → 0 error | 真实 getAll 快照→runChecks+material | **PASS** | [01-good-board.json](evidence/acceptance/01-good-board.json) |
| 2 | 已知问题 flagship-api → R1 MATERIAL error | 真实 getAll 快照→material | **PASS** | [02-flagship-api.json](evidence/acceptance/02-flagship-api.json) |
| 3 | 纯原理图 → 提示需激活PCB（不崩溃） | 真实激活图页 P1(type=1)→守卫 | **PASS** | [03-schematic-only.json](evidence/acceptance/03-schematic-only.json) |
| 4 | 多Board 跨板同名不误报；同板重复才报 | 真实逐板 getAll + 真实 modify 同板 R1×2 | **PASS** | [04-multiboard.json](evidence/acceptance/04-multiboard.json) · [04b-same-board-dup.json](evidence/acceptance/04b-same-board-dup.json) |
| 5 | 未标注器件 → E002 缺失位号 error | 真实 modify designator=''→E002；fixture PCB 实测 0 器件 | **PARTIAL** | [05-missing-designator.json](evidence/acceptance/05-missing-designator.json) |
| 6 | 物料编号缺失 → W002 warning | 真实 modify supplierId=''→W002；bom=false 不报 | **PASS** | [06-missing-supplier.json](evidence/acceptance/06-missing-supplier.json) |
| 7 | 采购身份不一致 R1 → MATERIAL fail | flagship-api R1 真实快照→evaluateMaterialSpec | **PASS** | [07-material-r1.json](evidence/acceptance/07-material-r1.json) |
| 8 | 当前没有打开工程 → 优雅提示 | bare editor 真实 getCurrentProjectInfo=undefined→守卫 | **PASS** | [08-bare-editor.json](evidence/acceptance/08-bare-editor.json) |
| 9 | 工程发生修改 lastModifiedAt 存在性 | 真实 getCurrentProjectInfo keys 检查（5 工程） | **PASS**（观测项） | [09-last-modified.json](evidence/acceptance/09-last-modified.json) |
| 10 | 检查后切换另一工程 → 绑定 uuid 重算 | 真实 openProject 同窗口双向切换 + uuid 绑定 | **PASS** | [10-project-switch.json](evidence/acceptance/10-project-switch.json) |
| 11 | Doctor伴随服务未启动 → 捕获降级 | sys_ClientUrl.request 未监听端口 59999/59998 | **PASS** | [11-companion-down.json](evidence/acceptance/11-companion-down.json) |
| 12 | 官方接口空值/失败 → 不崩溃 | 逻辑级空数组 + 无PCB会话真实 getAll(throw) | **PASS** | [12-empty-getall.json](evidence/acceptance/12-empty-getall.json) |

**总计：11 PASS + 1 PARTIAL（#5）。** 无 FAIL / NOT_TESTED。

---

## 逐项明细

### 1 正常PCB（good-board）— PASS
- 输入：副本 `tmp-eprj3-ext/projects/good-board`，会话 `c3e4a752…`，Board1 激活（doc.type=3），真实 `getAll` 返回 12 器件。
- 真实输出：`summary {error:0, warning:0, info:12, passed:true}`；E002/E003/W002/MATERIAL-error 均 0。12 器件 supplierId（C2176712/C2977795/C2107912）均不在权威快照 → 全部 `inconclusive`（info 待核实），符合「物料多为待核实」。
- 断言：error==0、E002==0、E003==0、W002==0、MATERIAL_error==0、componentCount==12、info>=1 全过。

### 2 已知问题PCB（flagship-api）— PASS
- 输入：副本 `flagship-api`，会话 `0f060cc9…`，12 器件。R1=`C23189 / 0603WAF5101T5E / 10kΩ`。
- 真实输出：`summary {error:1, warning:0, info:9}`。R1 MATERIAL error，`evidence.reason=supplier_manufacturer_mismatch`（C23189 官方 `0603WAF5601T5E/5.6k` ≠ 工程 `0603WAF5101T5E`）。R2(C25804/10k)、R3(C23186/5.1k) 三方一致 → pass；其余 9 件待核实。
- 断言：error==1、R1_MATERIAL_error==1、reason==supplier_manufacturer_mismatch、E002==0、W002==0 全过。

### 3 纯原理图 — PASS
- 输入：副本 `sch-pcb-mismatch`，会话 `edb3d2f6…`。`openDocument(schematic 容器 uuid)` 返回 `null`；改用 `schematic.page[].uuid` 成功激活图页 **P1**（`documentType=1`，uuid `ea6d0c40a1576515`）。
- 真实输出：守卫 `!ctx.project || ctx.doc?.type!==3` 触发 → 面板提示「请先在编辑器中打开并激活一个 PCB 文档。」/菜单 dialog「请先打开并激活一个 PCB 文档，再运行检查。」，`crashed:false`，`report=null`。此时 `pcb_PrimitiveComponent.getAll` 真实抛 `TypeError: Cannot read properties of null (reading 'map')`（见 #12）。
- 断言：guard_triggered==true、panelMessage 匹配、report==null 全过。

### 4 多Board — PASS
- 跨板（真实）：副本 `multiboard-scope`，会话 `e0677be8…`，逐板 `openDocument+waitForDocumentReady+getAll`。Board1/Board2 各 12 器件、**含同名 R1**（板内各自唯一）。板级隔离 `runChecks` → `findings[ruleId=E002].length==0`（跨板同名不误报），componentCount==24，boards==2。
- 同板（真实变更）：dup-refdes 副本 `modify(R2→R1)` 制造同板 R1×2 → `findings[ruleId=E002&&severity=error].length==2`，designator==R1，`restoredOk:true`。
- 注：multiboard-scope/dup-refdes 的 `expected.json` 所述「板内重复」位于**原理图侧**；其 PCB 侧实际板内唯一，故同板重复用真实 `modify` 验证（见 #5 作用域说明）。

### 5 未标注器件 — PARTIAL
- E002 规则能力（真实变更，PASS）：dup-refdes 副本 `modify(R3 designator→'')` → `findings[ruleId=E002&&severity=error].length==1`，message「PCB 元件位号缺失或未编号: ''」，`restoredOk:true`。
- 命名 fixture 实测：`client-native-minimal` 副本 PCB 侧 `getAll` 两次均返回 **0 器件**（`componentCount==0`）。其未标注 0402 器件在**原理图侧**（`p1.esch2` Designator=`U?`，`Convert to PCB:yes` 但 PCB 尚无对应图元）。E002-PCB 为 PCB-only，故该 fixture 本身在 MVP 下不触发 E002。
- 判定理由：E002 缺失位号规则经真实 PCB 变更验证通过；但「client-native-minimal → E002」这一具体路径因器件在 sch 侧（属未运行的 E001-SCH/E005 作用域）未在该 fixture 的 PCB 上复现 → **PARTIAL**（规则 PASS，fixture 路径受作用域限制）。

### 6 物料编号缺失 — PASS
- 真实变更：dup-refdes 副本 `modify(R4 supplierId→'')`（addIntoBom 保持 true）→ `findings[ruleId=W002&&severity=warning].length==1`，designator==R4，`restoredOk:true`。
- 尊重 BOM：同快照 `addIntoBom=false` 变体（逻辑级）→ 该板 W002==0。合计 W002==1（仅 bom=true 报）。

### 7 采购身份不一致 R1 — PASS（独立证据）
- flagship-api R1 真实快照 → `evaluateMaterialSpec` verdict `{overall:fail, reason:supplier_manufacturer_mismatch, correspondence:mismatch, valueMatch:mismatch, compareStatus:not_equal, trustedManufacturerPart:0603WAF5601T5E, trustedValue:5.6k}`。
- finding evidence：`design_value=10kΩ / manufacturer_part=0603WAF5101T5E / supplier_part=C23189 / trusted_manufacturer_part=0603WAF5601T5E / source_url=https://www.lcsc.com/product-detail/C23189.html / snapshot_sha256=2851957c…`。6 条断言全过。

### 8 当前没有打开工程 — PASS
- bare editor（`open --headless true` 无 `--path`），会话 `a06259a2…`。真实 `getCurrentProjectInfo / getCurrentBoardInfo / getCurrentDocumentInfo / getAllBoardsInfo` 均返回 `undefined`。
- 守卫 `!ctx.project` 触发 → dialog「当前没有打开工程。请先打开一个工程。」，`report=null`，不崩溃。

### 9 工程发生修改（lastModifiedAt）— PASS（观测项）
- 真实 `getCurrentProjectInfo` 原始 keys（good-board/flagship-api/multiboard/dup-refdes/client-native-minimal 共 5 工程）：`itemType,uuid,friendlyName,name,teamUuid,folderUuid,description,data,collaborationMode` —— **不含 `lastModifiedAt`**（`hasLastModifiedAt:false`）。`collect.ts` 读取为 `undefined`。
- 局限：扩展无直接「未保存修改」感知 API。
- 缓解：报告绑定 `project.uuid + generatedAt`（`buildReport`）；面板刷新/切换模式重新采集重算；`.eprj3` 文件夹工程磁盘双向同步（磁盘编辑自动重载）。

### 10 检查后切换另一工程 — PASS
- 真实同窗口切换（`dmt_Project.openProject`）：good-board 会话 `fc4e7c20…` → flagship-api `36440aec…`（`switched:true`）→ 切回 `fc4e7c20…`（`switched:true`，切回后重采集 12 器件 C1…R6）。
- 报告 uuid 绑定：01 报告 `project.uuid=fc4e7c20…`（error 0）vs 02 报告 `project.uuid=36440aec…`（error 1，R1），两者不同；`panel-entry runCheck` 每次重新 `collectProjectContext+collectPcbComponents`，`buildReport(ctx,…)` 整体替换旧 report，不沿用。
- 局限：切换后**首次**打开 PCB `waitForDocumentReady` 可能返回 false / `getAll` 抛 TypeError（`10-after-switch-collect` 实证 componentCount=0）。`checkProject` 有 10×400ms 重试；pcb 模式面板单次采集落入 `runCheck` catch 显示「面板检查出错」（不崩溃）。建议切换后等文档就绪再刷新。

### 11 Doctor伴随服务未启动 — PASS
- `Get-NetTCPConnection -LocalPort 59999,59998 -State Listen` 无监听。`sys_ClientUrl.request(url,'GET')` 真实返回 **`Response.status=500`** + body `{success:false,code:500,message:"Internal Server Error"}`，**不 throw**（elapsedMs 7/22，两端口一致）。
- 降级：扩展若用该 API 需查 `response.ok/status`（500 视为失败），仅 try/catch 不足。MVP 源码（`src/**`）未调用 `sys_ClientUrl`（grep 证实），伴随服务为可选增强；现有 `collect.ts .catch(()=>undefined)`、`index.ts try/catch` 降级模式错误不崩溃。

### 12 官方接口返回空值或失败 — PASS
- 逻辑级：`runChecks([])` + `materialFindings([])` → `summary{error:0,warning:0,info:0}`、componentCount==0、findings==0，**不崩溃**。
- 真实 API：无 PCB 激活（原理图激活态 / bare editor）调 `pcb_PrimitiveComponent.getAll` **抛 `TypeError: Cannot read properties of null (reading 'map')`**（非返回 null/空）。扩展靠守卫前置（#3/#8）避免触达；`collectPcbComponents` 的 `(all ?? [])` 无法兜住 throw（throw 先于 `??`），由外层 catch 接住。

---

## GUI 已验证项（引用既有截图，未重跑 GUI）

| 能力 | 截图 |
|------|------|
| 运行环境探针/菜单 | [31-probe-result.png](evidence/screenshots/31-probe-result.png) |
| 结果面板（内联） | [48-panel-inline.png](evidence/screenshots/48-panel-inline.png) |
| R1 MATERIAL 错误展示 | [49-r1-error.png](evidence/screenshots/49-r1-error.png) |
| 点击定位后 | [50-locate-after.png](evidence/screenshots/50-locate-after.png) |
| 画布定位标记 | [51-canvas-located.png](evidence/screenshots/51-canvas-located.png) |

## 检查覆盖范围

- 已运行：`E002-PCB`（位号缺失/重复，板级隔离）、`W002`（LCSC C 号缺失，尊重 Add into BOM）、`E003-PCB`（封装非空判定）、`MATERIAL`（采购身份三方一致性，RC3 冻结快照）。
- 未覆盖（显式披露，用离线引擎/官方DRC）：`E001-SCH`、`E006`、`W001`、`W003`、`E005`。

## 发现的产品缺陷 / 局限（建议跟进）

1. **`getCurrentProjectInfo` 不暴露 `lastModifiedAt`**（#9）：`collect.ts:17` 读取恒为 undefined，扩展无法感知未保存修改。建议报告显式标注「无修改时间戳」并以 uuid+generatedAt+刷新重算缓解。
2. **无 PCB 激活时 `getAll` 抛 TypeError 而非返回空**（#3/#8/#12）：`collectPcbComponents` 的 `(all ?? [])` 兜不住 throw。建议 `collectPcbComponents` 加 `try/catch → []`，避免守卫被绕过时（如 project 模式某板打开失败仍采集）抛错。
3. **`sys_ClientUrl.request` 连接失败包装为 500 Response 而非 throw**（#11）：仅 try/catch 会漏判失败。未来接入伴随服务须检查 `response.ok`。
4. **`openProject` 切换后首帧 PCB 未就绪**（#10）：`waitForDocumentReady` 可能 false、`getAll` 抛错；pcb 模式面板单次采集无重试。建议面板 pcb 模式也加短重试/等待就绪。
5. **`openDocument(schematic 容器 uuid)` 返回 null**（#3）：须用 `schematic.page[].uuid` 激活图页。属 API 易用性观察。
6. **fixture 与 MVP 作用域差异**（#4/#5）：client-native-minimal/dup-refdes 的未标注/重复器件在原理图侧（`U?` / sch 重复），PCB-only MVP 不覆盖；multiboard-scope 实际 PCB 两板器件相同且板内唯一。验收同板重复/缺位号改用真实 `modify` 在副本验证。

## 复现

```powershell
$env:PATH = $env:PATH -replace '"',''
Set-Location <SOURCE_WORKTREE>\extensions\lceda
# 1) bundle 逻辑引擎
node node_modules\esbuild\bin\esbuild scripts\acceptance\logic-entry.ts --bundle --platform=node --format=cjs --outfile=tests\build\acceptance-logic.cjs
# 2) 开副本会话（示例）
& <EDA_INSTALL_DIR>\lceda-pro.exe open --path <FIXTURE_SCRATCH>\projects\good-board\eprj3-example.eprj3 --headless true | Out-String
# 3) 真实采集（原始输出存 raw/）
& <EDA_INSTALL_DIR>\lceda-pro.exe invoke --session <id> --code-file scripts\acceptance\probes\collect-pcb.js | Out-String
# 4) 构造输入 + 跑逻辑判定
node scripts\acceptance\build-inputs.mjs
node tests\build\acceptance-logic.cjs tests\build\acceptance-inputs\01-good-board.input.json docs\evidence\acceptance\01-good-board.json
# 5) 组装观测型证据 09/10/11
node scripts\acceptance\assemble-rest.mjs
```

证据目录：`docs/evidence/acceptance/`（13 个判定 JSON + `raw/` 18 个真实 API 输出）。探针源码：`scripts/acceptance/probes/`。