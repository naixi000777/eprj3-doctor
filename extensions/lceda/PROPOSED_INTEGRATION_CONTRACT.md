# 嘉立创EDA 原生扩展 ↔ EPRJ3 Doctor Windows 伴随应用 · 接口建议契约（PROPOSED）

| 项 | 值 |
|---|---|
| 文档状态 | **PROPOSED（建议契约）**；`companion/` 最小原型已真实运行自测通过，正式 Windows 端点尚未实现 |
| 协议标识 | `eprj3-doctor.companion/v1` |
| 日期 | 2026-12-17 |
| 扩展侧 | `extensions/lceda`（EPRJ3 Doctor · 工程体检与验收 v0.2.3，`engines.eda ^3.2.0`） |
| 伴随侧 | EPRJ3 Doctor Studio Windows 便携版（`rc3-win1`，core `0.1.0`）；本仓 `companion/` 为其最小适配原型 |
| 受众 | 扩展实现者 / Windows 伴随应用实现者 / 统一集成评审 |
| 对位文档 | Windows 侧公开建议：`<WINDOWS_WORKTREE>\docs\PROPOSED_INTEGRATION_CONTRACT.md`（**只读参考，本契约不改其任何文件**） |
| 阶段约束 | 只读联动；不扩大服务权限；不修改用户工程；标注 PROPOSED 的条目为建议，非既有运行时能力 |

> **阅读约定**
> - **已验证**：来自本工作树真实探针/源码/自测的事实，证据索引见 §0 与 §10。
> - **PROPOSED**：供统一集成时落地的建议；正式 Windows 应用当前未必具备对应端点/字段。
> - 字段名优先沿用扩展既有 TS 类型（`src/doctor/types.ts`）与 RC3 真实输出；JSON 示例数值除注明外为示意。
> - 与 Windows 侧契约的关系：本文定义**扩展视角的联动面**（采集→发送→核验→展示→降级）；Windows 侧契约定义**伴随 EXE 的启动/发现/HTTP 面**。两者在 §8 对齐，互补不替代。

---

## 0. 依据与已验证事实

> **历史引用说明：** 本文是早期 API 探测与集成提案，保留当时工作目录里的证据名；那些内部原始文件不属于当前公开发行。**原始全量未公开，公开精选见 evidence-v0.3.3/（[扩展目录下的链接](docs/evidence-v0.3.3/README.md)）。** 当前扩展实际发行、自动对照与限定实机范围见[扩展说明与发布证据](docs/evidence-v0.3.3/README.md)；文中的 API 能力不因历史探测记录而自动成为当前版本全量验证的承诺。

| # | 事实 | 证据 |
|---|---|---|
| F1 | 客户端 嘉立创EDA专业版 **V4.1.123**（`4.1.123.e61f456f`），CLI 桥接可用 | `docs/evidence/api/SYS_Environment.getEditorCurrentVersion.json`、`scripts/probes/probe2.js` |
| F2 | `sys_ClientUrl.request(url,method,data,options)` 需用户开启扩展**「外部交互」权限**，且目标服务允许 **CORS**；否则始终 `throw Error` | `docs/evidence/api/SYS_ClientUrl.request.json`（官方备注逐字）、`docs/research/_sources/clienturl-request.md` |
| F3 | 已运行时验证 `http://127.0.0.1:8799/health` 经 `sys_ClientUrl.request` 返回 **200 + JSON**（13ms） | `docs/evidence/probe5-localhost.json` |
| F4 | `sys_WebSocket.register/send/close` 可用；**同 ID 活跃连接时 register 不应用新参数，reload 后须换新唯一 ID** | `docs/evidence/api/SYS_WebSocket.json`、`docs/research/_sources/websocket-register.md` |
| F5 | `sys_FileSystem.saveFileToFileSystem/readFileFromFileSystem/getExtensionFile` 可用（读写多 **BETA**，需外部交互权限） | `docs/evidence/api/SYS_FileSystem.json`、`docs/research/_sources/sys-filesystem.md` |
| F6 | 扩展只读采集：`dmt_Project.getCurrentProjectInfo`（uuid/friendlyName/name/lastModifiedAt）、`dmt_Board.getCurrentBoardInfo/getAllBoardsInfo`、`dmt_SelectControl.getCurrentDocumentInfo`（documentType/uuid/tabId）、`pcb_PrimitiveComponent.getAll`（位号/Value/Manufacturer Part/Supplier Part/封装/坐标/焊盘） | `src/doctor/collect.ts`、`docs/evidence/api/DMT_*.json`、`docs/evidence/api/PCB_PrimitiveComponent.getAll.json` |
| F7 | RC3 Studio 仅绑 `127.0.0.1:8765`；路由 `/api/health /api/state /api/review?designator=&board=&material_snapshot= /api/run` 等；**响应头无 CORS**（跨源 fetch 被拦），**无 XFO/CSP**（iframe 可嵌） | `docs/research/rc3-porting-brief.md` §5；本次只读复核 `GET 127.0.0.1:8765/api/health → 200 {"ok":true,"tool_version":"0.1.0"}` |
| F8 | 物料快照冻结内容哈希 `2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c`（C23186/C23189/C25804，贴片电阻） | `docs/rc3/evidence/material-snapshot/lcsc-resistors.json`、`src/doctor/materials.ts`；本次重算哈希 **MATCH** |
| F9 | 扩展 TS 判定内核与 RC3 Python **33/33 双端一致**（电气比较/物料阶梯/一致性五态） | 当时内部记录 `docs/evidence/consistency-result.md`（原始全量未公开）；公开精选见 [docs/evidence-v0.3.3/](docs/evidence-v0.3.3/README.md)，当前复跑命令 `tests/compare.py` |
| F10 | 本仓 `companion/` 最小原型真实运行自测 **14/14 通过**（含 Invoke-WebRequest 外部复核 200） | `docs/evidence/companion-selftest.json` |
| F11 | Windows 侧现状：仅 `127.0.0.1` + Host/Origin 校验、**无 token**；写白名单仅 reports 导出 + `--spec` 受控保存；实例登记 `%LOCALAPPDATA%\EPRJ3DoctorStudio\run\instance-<pid>.json`；`/launch/api/*` 启动层 + 复用 RC3 `/api/*` | Windows 侧 `docs/PROPOSED_INTEGRATION_CONTRACT.md` §2/§3/§6/§7（只读参考） |

**核心结论**：扩展→本机伴随的 **localhost HTTP + CORS** 通道已被 F2/F3 真实打通；判定语义可双端一致（F9）；剩余风险集中在 **CORS/Origin 兼容、工程身份绑定、配对授权、版本协商**，本契约逐项给出建议与降级路径。

---

## 1. 协议版本与传输

### 1.1 协议标识与 schema 族

- 协议标识：`eprj3-doctor.companion/v1`（请求体 `protocol` 字段必填；不符 → `400 unsupported_protocol`）。
- schema 族：
  - 检查响应：`eprj3-doctor.companion-check/v1`（顶层），其 `findings` 遵循扩展报告 `eprj3-doctor.lceda-report/v1` 的 Finding 结构。
  - 物料快照：`eprj3-doctor.material-snapshot/v1`（RC3 冻结）。
  - 设计指纹算法：`sha256-canonical-json/v1`（§3.5）。
- 版本演进：同 `/v1` 内只做**向后兼容的字段追加**；破坏性变更引入新协议标识（如 `…/v2`）并保留旧端点一个过渡期。

### 1.2 传输首选：localhost HTTP + CORS（已验证）

- 扩展经 `eda.sys_ClientUrl.request(url, 'GET'|'POST', data, {headers})` 调用伴随服务；返回标准 fetch `Response`。
- 伴随服务**仅绑定 `127.0.0.1`**，默认端口 `8799`（原型）；正式 Windows 应用端口自动避让（F11），扩展须经发现流程取实际端口（§2.1），**不得假设固定端口**。
- 服务端必须返回 CORS 头（F2/F3）：`Access-Control-Allow-Origin`、`Access-Control-Allow-Methods: GET, POST, OPTIONS`、`Access-Control-Allow-Headers: Content-Type, Authorization`，并处理 `OPTIONS` 预检（204）。
- 通用约定：`Content-Type: application/json; charset=utf-8`；`Cache-Control: no-store`；`X-Content-Type-Options: nosniff`；POST 体上限 **8 MB**（超限/非法 JSON → `400 bad_body`）。

### 1.3 备选 A：WebSocket（PROPOSED，未运行时验证）

- 经 `eda.sys_WebSocket.register/send/close` 建立 `ws://127.0.0.1:<port>/ws` 长连接，用于推送式结果/进度。
- **强约束（F4）**：每次 `register` 使用**新唯一 ID**（如 `eprj3-doctor-<uuid>`）；reload 后旧 ID 活跃连接不会应用新参数，必须换 ID，否则静默失效。
- 消息帧沿用 §3 的 JSON 结构，外加 `{type:"request"|"response"|"event", id, payload}` 信封；`id` 用于请求-响应配对。
- 定位：HTTP 不可用或需服务端主动推送时的备选；**首版不依赖 WS**，降级链见 §5。

### 1.4 备选 B：文件快照交换（PROPOSED，BETA 能力）

- 经 `sys_FileSystem.saveFileToFileSystem / readFileFromFileSystem`（F5，BETA，需外部交互权限）在**双方约定的本机交换目录**交换快照与结果：
  - 扩展写 `request-<requestId>.json`（§3.3 请求体）；伴随监听并写 `result-<requestId>.json`（§3.4 响应体）。
  - 扩展轮询读取结果文件，读后双方各自清理（仅清理本约定目录内本 requestId 文件，**禁止任意路径写入/删除**）。
- 交换目录建议：`%LOCALAPPDATA%\EPRJ3DoctorStudio\exchange\`（与 Windows 数据目录一致，仅当前用户可写）。
- ** staleness 纪律**：结果文件必须携带 `binding.designFingerprintSha256`；扩展展示前按 §4 重核验，过期即丢弃。文件交换延迟高、易残留，仅作最后备选。
- 定位：HTTP 与 WS 均不可用时的兜底；因 BETA 与权限门槛，首版默认不启用。

### 1.5 传输选择顺序

```
HTTP+CORS（首选，已验证） → WebSocket（备选，须换新唯一 ID） → 文件快照（兜底，BETA） → 扩展内置轻量检查（最终降级）
```

---

## 2. 支持的操作

| 操作 | 方向 | 端点（原型 / 正式 Windows） | 鉴权 | 语义 | 原型覆盖 |
|---|---|---|---|---|---|
| **health / 身份发现** | 扩展→伴随 | `GET /health`（原型）；`GET /launch/api/health` + `GET /launch/api/instances`（正式） | 无需配对（只读发现） | 返回服务标识/协议/引擎版本/端口/pid/能力/物料快照锚/配对方案；正式另返回 `build.core_version/build_tag` 与当前工程摘要 | ✅ `/health` |
| **check（只读检查）** | 扩展→伴随 | `POST /check`（原型，快照驱动）；正式可复用 `POST /api/run`（磁盘工程驱动，须 §4 绑定） | Bearer token | 接收器件快照 JSON → 确定性 findings（E002-PCB/W002/E003-PCB/MATERIAL）；结果绑定采集时刻指纹 | ✅ `/check` |
| **review（器件审查）** | 扩展→伴随 | `GET /api/review?designator=&board=&material_snapshot=`（正式，RC3 复用） | Bearer token（建议） | 跨文档一致性五态 + 采购风险 + 权威物料判定；多板歧义传 `board` 消歧 | ⛔ 契约级（Windows 已有） |
| **material（物料判定）** | 扩展→伴随 | 含于 `/check` 与 `/api/review` 的 `material_spec`；快照经 §3.6 交换 | Bearer token | 基于冻结快照的 `evaluate_material_spec` 阶梯；无权威记录 → inconclusive | ✅（/check 内） |
| **snapshot 交换** | 双向 | 文件交换（§1.4）或 `POST /check` 内联快照；正式 `GET /api/state` 取磁盘 IR | Bearer token | 器件快照 / 物料快照 / 基线指纹的交换与哈希锚定 | ✅（内联快照） |
| **pair（本机配对）** | 扩展→伴随 | `POST /pair`（原型）；`POST /launch/api/pair`（正式 PROPOSED） | 一次性配对码 | 配对码 → 会话 Bearer token（§6） | ✅ `/pair` |

> **check 的两种驱动模式（关键区分）**
> - **快照驱动（原型 `/check`，推荐扩展默认）**：扩展把**当前编辑器采集的器件快照**发给伴随，伴随即此计算。结果天然反映采集时刻的编辑器状态，**不存在磁盘旧结果冒充当前的问题**。
> - **磁盘驱动（正式 `/api/run`、`/api/state`）**：伴随解析**磁盘上的 `.eprj3` 工程**。若编辑器有未保存修改，磁盘结果**可能落后**——必须按 §4 显式标注「磁盘快照」并核验版本/指纹，**禁止当作当前未保存设计的检查结果**。

---

## 3. 真实传输数据结构

### 3.1 工程身份块 `identity`（请求/响应均携带）

字段来自 F6 的真实采集 API；`designFingerprint` 由扩展按 §3.5 计算注入。

```json
{
  "projectUuid": "8f3a…",            // dmt_Project.getCurrentProjectInfo().uuid（必填，非空）
  "projectName": "typec-breath-led", // .name
  "friendlyName": "typec-breath-led",// .friendlyName
  "lastModifiedAt": "2026-12-16T15:23:57Z", // .lastModifiedAt（可空）
  "boardUuid": "9c1f…",              // dmt_Board.getCurrentBoardInfo() 板级 uuid
  "boardName": "Board1",
  "pcbUuid": "…",                    // board.pcb.uuid
  "schUuid": "…",                    // board.schematic.uuid
  "documentUuid": "…",               // dmt_SelectControl.getCurrentDocumentInfo().uuid
  "documentType": 3,                 // 3 = PCB（EDMT_EditorDocumentType）
  "tabId": "tab-1",                  // .tabId（视图定位用，非稳定身份键）
  "unsavedChanges": null,            // true/false/null；null = 客户端无法判定脏状态（§4.3）
  "designFingerprint": {
    "sha256": "…64hex…",
    "algorithm": "sha256-canonical-json/v1",
    "componentCount": 10
  }
}
```

> 稳定身份键 = `projectUuid + boardUuid + documentUuid + designFingerprint.sha256`。`tabId` 仅用于视图操作（定位/标记），**不作结果绑定键**（reload 后会变）。

### 3.2 器件快照 `ComponentSnapshot`（沿用 `src/doctor/types.ts`）

```json
{
  "primitiveId": "699b6f3504f08517", // pcb_PrimitiveComponent 图元 ID（回链 EDA 对象的稳定键）
  "designator": "R1",                // getState_Designator()，strip；未标注为 ""
  "name": "0603WAF5101T5E",          // getState_Name()（可能为 ={Value} 公式）
  "value": "5.1kΩ",                  // 有效标称值：实例 OtherProperty.Value 优先
  "valueSource": "instance_attr",    // instance_attr | missing
  "manufacturer": "UNI-ROYAL",       // getState_Manufacturer()
  "manufacturerId": "0603WAF5101T5E",// getState_ManufacturerId()（制造商型号，参与物料判定）
  "supplier": "立创商城",             // getState_Supplier()
  "supplierId": "C23189",            // getState_SupplierId()（LCSC C 号，物料快照精确键）
  "footprintName": "R0603",
  "footprintUuid": "fp-…",           // 空 → E003
  "x": 540, "y": 240,                // getState_X/Y()，PCB 文档单位 = mil（见单位注）
  "layer": 1,
  "addIntoBom": true,                // false → W002 跳过
  "padCount": 2,
  "otherProperty": { "Value": "5.1kΩ" }
}
```

> **单位注（F7 / Windows 契约 §4.2）**：扩展 API `getState_X/Y()` 返回 **PCB 文档单位 mil**（1 mil = 0.0254 mm）；RC3 IR 与 Windows `/api/*` 的 `*_mm` 字段为 **mm**。跨端交换坐标时：
> - 快照内 `x/y` 保持扩展原始 mil，并**可选**附 `x_mm = x*0.0254 / y_mm = y*0.0254`（round 6）；
> - 伴随回链定位时把 mm 换回 mil（`×39.3701`）再调 `dmt_EditorControl.zoomTo` / `generateIndicatorMarkers`（这些 API 取 mil）。
> - 原理图侧若纳入：1 单位 = 10 mil = 0.254 mm（与 PCB 不同，须分别换算）。

### 3.3 `POST /check` 请求体

```json
{
  "protocol": "eprj3-doctor.companion/v1",
  "requestId": "req-20261217-0001",
  "scope": "pcb",                    // pcb | project | selected
  "client": {                        // 可选，用于版本协商与审计
    "extensionVersion": "0.2.3",
    "editorVersion": "4.1.123.e61f456f",
    "apiEngine": "^3.2.0"
  },
  "identity": { /* §3.1 */ },
  "components": [ /* §3.2 数组；project 模式可含多板，须带 board 归属 */ ],
  "options": {                       // 可选
    "rules": ["E002-PCB","W002","E003-PCB","MATERIAL"],
    "materialSnapshotSha256": "2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c"
  }
}
```

校验：`protocol` 不符 → `400 unsupported_protocol`；`identity.projectUuid` 缺失或 `components` 非数组 → `400 bad_snapshot`；声称指纹与重算不符 → `409 fingerprint_mismatch`（§4）。

### 3.4 `POST /check` 响应体（`eprj3-doctor.companion-check/v1`）

```json
{
  "protocol": "eprj3-doctor.companion/v1",
  "ok": true,
  "schema": "eprj3-doctor.companion-check/v1",
  "findingsSchema": "eprj3-doctor.lceda-report/v1",
  "requestId": "req-20261217-0001",
  "service": { "service": "eprj3-doctor-companion", "version": "0.1.0",
               "engine": { "engine": "RC3", "core_version": "0.1.0", "build_tag": "companion-proto1" } },
  "generatedAt": "2026-12-17T02:20:00Z",
  "identity": { /* 原样回显 §3.1 */ },
  "binding": {
    "projectUuid": "8f3a…", "boardUuid": "9c1f…", "documentUuid": "…",
    "designFingerprintSha256": "…64hex…", "componentCount": 10
  },
  "scope": "pcb",
  "coverage": {
    "scope": "pcb", "componentCount": 10,
    "rulesRun": ["E002-PCB","W002","E003-PCB","MATERIAL"],
    "rulesNotRun": [
      {"ruleId":"E001-SCH","reason":"原理图悬空引脚需导线/引脚坐标几何，轻量内核不覆盖（用离线引擎）"},
      {"ruleId":"E006","reason":"铜边间距需全量走线几何，官方 DRC / 离线引擎更合适"},
      {"ruleId":"W001","reason":"丝印压焊盘需丝印/焊盘包围盒，轻量内核不覆盖"},
      {"ruleId":"W003","reason":"板框缺失需板框层图元查询，轻量内核不覆盖"},
      {"ruleId":"E005","reason":"原理图↔PCB 位号一致需两侧集合，轻量内核仅 PCB 侧"}
    ]
  },
  "findings": [ /* §3.4.1 Finding 数组 */ ],
  "summary": { "error": 5, "warning": 1, "info": 3, "passed": false },
  "materialSnapshot": { "schema": "eprj3-doctor.material-snapshot/v1",
                        "sha256": "2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c" },
  "notes": [
    "只读检查，未修改工程；本结果绑定采集时刻快照（designFingerprint）。",
    "物料权威判定仅覆盖 RC3 冻结快照内器件（C23186/C23189/C25804）；其余待核实。",
    "未覆盖规则见 coverage.rulesNotRun；重几何/跨文档检查请用离线引擎或官方 DRC。"
  ]
}
```

`summary.passed = (error == 0)`（与扩展 `buildReport` 一致；info「待核实」**不阻断** passed，但**不得当作已核实通过**）。

#### 3.4.1 Finding 结构（`eprj3-doctor.lceda-report/v1`，沿用 `types.ts`）

```json
{
  "ruleId": "MATERIAL",              // E002 | W002 | E003 | MATERIAL | …
  "ruleKey": "procurement_spec_matches_design",
  "ruleName": "采购物料身份一致性",
  "severity": "error",               // error | warning | info
  "message": "器件 R1 采购身份三方不一致：设计值 '5.1kΩ'；工程制造商型号 '0603WAF5101T5E'；供应商编号 C23189 官方对应 '0603WAF5601T5E'（5.6k）",
  "designator": "R1",                // 可选（E002 缺失分支不带）
  "primitiveId": "699b6f3504f08517", // 回链定位键
  "x": 540, "y": 240,                // mil，视图定位
  "board": "Board1",
  "evidence": {
    "design_value": "5.1kΩ", "manufacturer_part": "0603WAF5101T5E", "supplier_part": "C23189",
    "trusted_manufacturer_part": "0603WAF5601T5E", "trusted_value": "5.6k",
    "source_url": "https://www.lcsc.com/product-detail/C23189.html", "queried_at": "2026-12-16T15:23:57Z",
    "snapshot_sha256": "2851957c…", "reason": "supplier_manufacturer_mismatch"
  },
  "suggestion": "核对真实物料：C23189 官方型号为 0603WAF5601T5E（5.6k）。请统一设计值/制造商型号/供应商编号，或更换为正确物料。不自动替换。"
}
```

消息模板与 `evidence` 字段逐字对齐 `src/doctor/checks.ts`，使伴随 findings 可被扩展结果面板**直接渲染**，并与扩展内置降级检查**口径一致**。

### 3.5 设计指纹算法 `sha256-canonical-json/v1`

扩展与伴随**同算法**，保证可互验：

```
fingerprint = sha256( UTF8( json.dumps(
    sorted(components, key = primitiveId),   # 按 primitiveId 稳定排序
    ensure_ascii = false,                    # 保留中文
    sort_keys = true,                        # 键排序
    separators = (",", ":")                  # 紧凑
) ) )
```

- 仅覆盖**器件快照集合**（轻量内核的判定输入）；纳入更多图元（走线/焊盘/板框）时须升级算法标识并双端同步。
- 伴随 `/check` 重算指纹并与 `identity.designFingerprint.sha256` 比对，不符 → `409 fingerprint_mismatch`（原型已实现，自测 T7）。
- 与 RC3 `semantic_sha256` 的关系：RC3 基线指纹覆盖完整 IR 解析语义（对解析器升级敏感）；本指纹是**扩展采集快照的轻量绑定键**，两者用途不同，不可混用。

### 3.6 物料快照结构（`eprj3-doctor.material-snapshot/v1`，RC3 冻结）

```json
{
  "schema_version": "eprj3-doctor.material-snapshot/v1",
  "sources": [ {"url":"https://www.lcsc.com/product-detail/C23186.html","queried_at":"2026-12-16T15:23:57Z","method":"web_search 独立复核","note":"0603WAF5101T5E 5.1kΩ"}, … ],
  "parts": {
    "C23186": {"manufacturer_part":"0603WAF5101T5E","manufacturer":"UNI-ROYAL","value":"5.1k","tolerance":"±1%","package":"0603","category":"resistor","power":"100mW","source_url":"…","queried_at":"2026-12-16T15:23:57Z"},
    "C23189": {…5.6k…}, "C25804": {…10k…}
  },
  "snapshot_sha256": "2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c"
}
```

- **内容哈希**（与文件字节哈希不同）：`sha256( json.dumps({"parts":parts,"sources":sources}, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode("utf-8") )`。
- 锚定冻结值 `2851957c…`；**勿重生成**（构建脚本用 `datetime.now` 会改时间戳从而改哈希）。原型导入即重算并断言等于锚（不符抛错）。
- 判定阶梯（`evaluate_material_spec`，顺序即优先级，F9 已验证）：
  1. 快照无该 C 号 → `inconclusive / no_trusted_source_for_supplier`
  2. manufacturer 非空且 ≠ 官方型号 → `fail / supplier_manufacturer_mismatch`
  3. manufacturer 为空 → `inconclusive / manufacturer_part_missing`
  4. 电气比较 `dimension_mismatch` → `fail / material_dimension_mismatch`
  5. `not_equal` → `fail / material_value_mismatch`
  6. `invalid/inconclusive` → `inconclusive / value_uninterpretable`
  7. 其余 → `pass / procurement_spec_matches_design`
- 纪律：**一致 ≠ 已核实电气参数**；无权威记录保持 inconclusive；不猜测 C 号电气参数；不自动替换生产物料。首版可靠范围 = 贴片电阻（3 条）。

### 3.7 review / material 响应（正式 Windows `/api/review`，RC3 真实结构）

```json
{
  "found": true, "designator": "R1", "board_uuid": "9c1f…",
  "schematic": {"value":"…","value_source":"instance_attr","manufacturer_part":"…","supplier_part":"…","footprint_uuid":"…","file":"sch/Schematic1/P1.esch2","line":88},
  "pcb": {"value":"…","value_source":"instance_attr","manufacturer_part":"…","supplier_part":"…","footprint_uuid":"…","file":"pcb/PCB1.epcb2","line":132},
  "bom": {"value":"…","lcsc_part":"…","manufacturer_part":"…","device_title":"…"},
  "consistency": {
    "value": {"status":"consistent|confirmed_inconsistent|missing|unverified|not_applicable", …},
    "manufacturer_part": {"status":"…"}, "supplier_part": {"status":"…"}, "footprint": {"status":"…"}
  },
  "procurement_risk": false, "procurement_change_risk": false,
  "baseline_compare": null, "procurement_note": null,
  "semantics": "instance_attr > device_library；无可靠物料规格来源时采购判定保持 unverified，不猜测料号电气参数",
  "material_spec": {"overall":"pass|fail|inconclusive","reason":"…","snapshot_sha256":"2851957c…", …}
}
```

- 缺 `designator` → `400 designator_required`；未找到 → `200 {found:false, reason:"component_not_found"}`；多板歧义 → `{found:false, reason:"ambiguous_designator"}`，传 `board=<uuid>` 消歧。
- `procurement_risk = (value.status==confirmed_inconsistent) AND (supplier_part 两侧一致) AND (manufacturer_part 两侧一致)`（值变但采购身份未变 → 待核实，非 FAIL）。
- 扩展侧把 `primitiveId` 与 RC3 `object_id` 互映（§8.4）后即可用 review 结果回链定位。

---

## 4. 工程身份匹配与版本核验（强制）

### 4.1 结果绑定键

任何检查结果在扩展侧缓存/展示前，必须绑定四元组：

```
bindingKey = (projectUuid, boardUuid, documentUuid, designFingerprint.sha256)
```

- 伴随响应携带 `binding`（§3.4）；扩展用 `verify_report` 重核验（原型 `client.py` 已实现，自测 T12）：协议/ok/身份/指纹任一不符 → 判为过期，**拒绝展示**。
- `tabId` 不参与绑定（reload 会变）。

### 4.2 禁止磁盘旧结果冒充当前未保存设计

- **快照驱动 `/check`**：结果反映扩展采集时刻的编辑器快照，天然当前；仍须指纹绑定防止采集后设计已变。
- **磁盘驱动 `/api/run`、`/api/state`、`/api/review`**：伴随解析的是磁盘 `.eprj3`。扩展若引用此类结果：
  1. 必须核验伴随 `meta.project_path` 对应的工程与当前 `projectUuid` 一致（映射见 §8.3 开放问题）；
  2. 必须比对版本/指纹（磁盘 IR 指纹 vs 当前采集指纹）；不一致 → **不得展示为当前结果**；
  3. 即便一致，也须显式标注 **「基于磁盘快照，可能落后于编辑器未保存修改」**；
  4. **严禁**把磁盘旧结果当作编辑器当前未保存设计的检查结果呈现给用户。

### 4.3 未保存状态提示

- `identity.unsavedChanges`：`true`（已知有未保存修改）/ `false`（已知已保存）/ `null`（客户端无法判定）。
- 当前扩展 API 未提供可靠脏状态查询（开放问题 §9）；默认 `null`，此时：
  - 快照驱动结果标注「基于采集时刻快照」；
  - 磁盘驱动结果一律标注「磁盘快照，可能落后」，并提示用户「保存后可获得与磁盘一致的结果」。
- 若未来取得脏状态 API：`unsavedChanges==true` 时禁用磁盘驱动结果的「当前」语义，仅允许快照驱动。

### 4.4 工程切换 / 设计变更使旧结果失效

- 扩展 `ResultCache` 以 `bindingKey` 为键；`projectUuid` 变（工程切换）、`boardUuid/documentUuid` 变（换板/换文档）、或指纹变（设计修改）→ `current()` 返回 `null`，旧结果立即失效，须重检（自测 T12 验证三种失效）。
- 伴随侧无状态（快照驱动），不跨请求保留工程结果；每次 `/check` 独立计算并回显绑定。

### 4.5 版本核验

- 请求 `protocol` 必须 `eprj3-doctor.companion/v1`。
- 扩展连接后先 `GET /health`，核验 `engine.core_version`（最低 `0.1.0`）与 `engine.build_tag`（已知兼容列表，如 `rc3-win1` / `companion-proto1`）；未知/更旧 → 降级只读子集并提示升级（§5）。
- 客户端版本须 ≥ `4.1.70`（§7）；扩展启动时经 `sys_Environment.getEditorCurrentVersion()` 核验。

---

## 5. 错误语义与优雅降级

### 5.1 错误码总表

| 错误码 | HTTP | 触发 | 扩展处理 |
|---|---|---|---|
| `companion_unreachable` | —（连接拒绝/超时） | 服务未启动 / 端口错 / 进程退出 | 降级内置轻量检查；提示「未检测到本机伴随服务」，给启动指引 |
| `permission_external` | —（API throw） | 用户未开启扩展「外部交互」权限（F2） | 弹窗引导开启权限；降级内置检查；不静默失败 |
| `cors_missing` | —（fetch 错误/不透明） | 目标服务无 CORS 头（F2/F7） | 降级内置检查；提示伴随需补 CORS（§8.2） |
| `timeout` | —（请求超时） | 伴随响应超时（建议 5s） | 重试一次→仍失败降级；不阻断 UI |
| `unsupported_protocol` | 400 | `protocol` 字段缺失/不符 | 版本协商失败→降级只读子集/内置；提示升级 |
| `engine_version_mismatch` | 200/400 | `core_version`/`build_tag` 不兼容 | 降级只读核心端点；提示升级伴随 |
| `pairing_required` | 401 | `/check` 无有效 Bearer token | 触发配对流程（§6）；用户拒绝→降级内置 |
| `invalid_pairing_code` | 401 | `/pair` 配对码错误 | 提示重新输入；连续失败锁定（`pair_locked`） |
| `pair_locked` | 429 | 配对失败 ≥5 次，锁定 30s | 提示稍后重试 |
| `forbidden_host` | 403 | Host 非回环（防 DNS rebinding） | 用 `127.0.0.1`/`localhost` 访问；检查 URL |
| `forbidden_origin` | 403 | POST Origin 不匹配且未配对 | 先配对（token 豁免 Origin）；或去掉 Origin |
| `fingerprint_mismatch` | 409 | 声称指纹与重算不符 | 丢弃结果，重新采集快照重检（§4） |
| `identity_mismatch` | 409 | 响应 binding 与当前身份不符 | 丢弃结果（工程已切换/设计已变） |
| `bad_snapshot` | 400 | `identity.projectUuid` 缺 / `components` 非数组 | 校正采集；检查 PCB 是否激活 |
| `bad_body` | 400 | JSON 非法 / 体超 8MB | 校正请求；大工程分批 |
| `no_project` | 409 | 正式 Windows 未打开工程却调需工程端点 | 先 `POST /launch/api/open` 或引导首页选择 |
| `not_found` | 404 | 未知端点 | 检查端点拼写/版本 |
| `internal` | 500 | 服务端内部错误 | 记录 message，降级只读/内置 |

> **双重检查纪律**：正式 Windows 业务错误（`no_spec`/`invalid_spec`/`no_spec_path`）以 **HTTP 200 + body.error** 返回；扩展必须**同时检查 HTTP 状态与 body 的 `error`/`found`/`ok` 字段**（与 Windows 契约 §8.2 一致）。

### 5.2 降级链（优雅降级，绝不伪造）

```
① 完整联动（HTTP+CORS+配对，快照驱动 /check + review/material）
   │ 服务不可达 / 权限未开 / CORS 缺失 / 超时 / 版本不匹配
   ▼
② 只读子集（仅 health/review/impact 等可用端点；标注能力受限）
   │ 仍不可用
   ▼
③ 扩展内置轻量检查（src/doctor/checks.ts：E002-PCB / W002 / E003-PCB / MATERIAL）
   │ 内置检查也失败（如 PCB 未激活）
   ▼
④ 显式披露「检查不可用 + 原因」，不输出任何伪造结论
```

- 降级到③时，结果须标注「扩展内置轻量检查（未连接伴随）」，并保留 `coverage.rulesNotRun` 披露未覆盖规则。
- 内置检查与伴随 `/check` **判定语义一致**（F9 + 原型 T13），保证降级前后口径不漂移。
- 任何降级都**不得**把「未覆盖/待核实」渲染为「通过」。

---

## 6. 本机配对与安全边界

### 6.1 首次确认（用户显式同意）

- 扩展首次连接伴随前，经 `sys_Dialog.showInformationMessage`/确认框征得用户同意：「是否连接本机 EPRJ3 Doctor 伴随服务（`127.0.0.1:<port>`）？仅只读检查，不修改工程。」
- 同意状态经 `sys_Storage` 持久化（按服务实例/端口键控）；用户拒绝 → 走降级③，不反复弹窗。

### 6.2 配对流程（一次性配对码 → Bearer token，原型已实现）

```
1. 伴随启动生成一次性配对码（8 位数字），经 stdout JSON / 首页展示给用户（正式 Windows 首页「生成配对码」）。
2. 扩展 POST /pair {"code":"<配对码>"} → 200 {"token":"<hex>","tokenType":"Bearer","scope":"read-only","expiresOn":"server-exit"}。
3. 后续 /check 携带 Authorization: Bearer <token>；无效/缺失 → 401 pairing_required。
4. token 仅本机有效、随服务进程退出失效；多实例逐实例配对，不共享 token。
5. 配对失败 ≥5 次 → 锁定 30s（429 pair_locked），抗本机暴力尝试。
```

- 正式 Windows 可选方案 B（本地 token 文件，Windows ACL 限定仅当前用户可读）；原型用 stdout/`--state-file` 发现配对码（**仅本机原型用**，生产应改 ACL 限定文件，避免任意本机进程读取）。
- 配对前仅可用发现类只读端点（`/health`）；`/check` 须配对。

### 6.3 仅回环 + Host/Origin 校验

- 伴随**仅绑定 `127.0.0.1`**，无 `--host` 选项，绝不监听非回环地址；不上传工程。
- **Host 校验**（GET/POST）：Host 主机名 ∈ `127.0.0.1 / localhost / 空`，否则 `403 forbidden_host`（防 DNS rebinding）。
- **Origin 校验**（POST）：缺省放行；携带时须等于实例同源（`http://127.0.0.1:<port>` / `http://localhost:<port>`）或白名单，**或持有效 Bearer token（豁免）**。
  - 豁免理由：EDA 客户端经 `sys_ClientUrl.request` 发出的请求可能携带编辑器自身的 Origin（非伴随同源）；已配对客户端凭 token 授权，不应被 Origin 同源限制误拦（自测 T11 验证：未配对外来 Origin 403 / 已配对豁免 200）。**此豁免是 EDA 集成的关键兼容点，正式 Windows 须采纳（§8.2）。**

### 6.4 禁止任意命令 / 任意文件 / 无约束写入

- 伴随 API **不暴露**任意命令执行、任意文件读取、任意路径写入。
- `/check` 仅对请求体做**确定性只读计算**，无副作用；不读写工程文件。
- 唯一可选落盘：原型 `--state-file`（配对发现信息，仅本机原型）；正式 Windows 写白名单仅 reports 导出 + `--spec` 受控保存 + 实例登记 + recents + 演示工作区（Windows 契约 §6.2），**均不含用户工程写入**。
- 文件交换（§1.4）仅清理约定交换目录内本 requestId 文件，禁止任意路径删除。
- 扩展侧同样只读：采集/选择/缩放/指示标记均为视图操作，不修改工程设计（`src/doctor/locate.ts`）。

---

## 7. 支持版本

| 组件 | 支持范围 | 已验证 | 备注 |
|---|---|---|---|
| 嘉立创EDA专业版客户端 | **≥ 4.1.70** | 4.1.123（`4.1.123.e61f456f`） | `sys_ClientUrl.request`/`sys_WebSocket`/`sys_FileSystem`/只读采集 API 须可用；低于 4.1.70 降级内置检查 |
| 扩展 API engine | `^3.2.0`（`extension.json`） | — | 扩展声明的最低 engine |
| EPRJ3 Doctor 扩展 | 0.2.3 | 本工作树 | 内置轻量检查随时可用作降级 |
| RC3 判定引擎 core | **0.1.0**（最低） | 0.1.0 | `engine.core_version`；电气/物料/一致性语义 F9 |
| 伴随构建标签 | 已知兼容列表：`rc3-win1`、`companion-proto1` | rc3-win1（Windows）、companion-proto1（原型） | 未知 `build_tag` → 降级只读子集 + 提示升级 |
| 协议 | `eprj3-doctor.companion/v1` | 原型自测 14/14 | 破坏性变更升 `/v2` |
| Python（伴随原型） | ≥ 3.10（标准库，零第三方依赖） | 3.11.9 | 与 RC3 `requires-python` 一致 |

**版本不匹配处理**：客户端过低 → 内置检查；协议/引擎不匹配 → 只读子集或内置 + 升级提示；**绝不**在版本不匹配时伪造完整联动结果。

---

## 8. 与 Windows 应用的集成需求（对方需暴露 / 约束）

> 本节是对 Windows 侧（`eprj3-doctor-windows`，另一 Agent 项目，**只读参考其公开建议，不改其文件**）的集成需求清单。正式实现由 Windows 侧决策；本契约给出扩展侧的最低要求与兼容点。

### 8.1 需暴露的端点

| 端点 | 用途 | 现状（Windows 契约） | 扩展需求 |
|---|---|---|---|
| `GET /launch/api/health` | 健康 + `build.core_version/build_tag` + 工程摘要 | 已有 | 必须含 build 信息供版本协商（§4.5） |
| `GET /launch/api/instances` | 全局实例列表（端口自动避让后发现） | 已有 | 扩展据此取实际端口，不假设固定端口 |
| `GET /api/review?designator=&board=&material_snapshot=` | 器件审查 + 物料 | 已有（RC3 复用） | 显式传 `material_snapshot` 路径（wheel 安装下默认回退路径不存在，Windows 契约 §5.5） |
| `GET /api/impact?designator=&board=` | 修改影响分析 | 已有 | 可选 |
| `GET /api/state` | 磁盘 IR 全量状态 | 已有 | 仅磁盘驱动模式用，须 §4.2 标注 |
| `POST /api/run` | 运行设计测试 | 已有 | 磁盘驱动，须 §4.2 绑定 |
| `POST /launch/api/pair` | 一次性配对码 → token | **PROPOSED（未实现）** | 扩展配对依赖（§6.2）；未实现前扩展降级内置 |
| `POST /check`（快照驱动） | 接收编辑器快照 → findings | **原型有，正式 PROPOSED** | 推荐新增：避免磁盘旧结果问题（§2/§4.2） |

### 8.2 CORS 与 Origin 兼容（关键，当前缺失）

- **现状**：RC3 Studio `/api/*` **无 CORS 头**（F7），跨源 fetch 被拦；Windows 启动层 POST Origin 校验要求 Origin 等于实例同源或缺省（Windows 契约 §3.1/§7.1）。
- **需求**：
  1. 对扩展可调用的只读端点返回 CORS 头：`Access-Control-Allow-Origin`（`*` 或回显白名单）、`Access-Control-Allow-Methods: GET, POST, OPTIONS`、`Access-Control-Allow-Headers: Content-Type, Authorization`；处理 `OPTIONS` 预检（204）。原型已实现并自测 T2/T14。
  2. **Origin 校验须对已配对（持有效 Bearer token）请求豁免同源限制**——否则 EDA 客户端携带的编辑器 Origin 会被 `403 forbidden_origin` 误拦（§6.3，自测 T11）。这是 EDA 集成能否打通的决定性兼容点。
  3. 仅回环 + 只读 + token 授权下，`ACAO:*` 可接受（probe5 已验证）；如需收紧用 `--allow-origin` 白名单回显。
- **替代路径（若 Windows 暂不加 CORS）**：扩展 iframe 嵌入 `<url>/studio`（F7 无 XFO/CSP，可嵌），页面内同源交互；或扩展侧本地代理转发。但 iframe 路径无法直接取 JSON 做对象级联动，**首选仍是补 CORS + token 豁免**。

### 8.3 工程身份映射（开放问题）

- 扩展身份键 = `projectUuid`（编辑器内 UUID）；Windows 身份键 = `meta.project_path`（磁盘路径）。两者**无现成映射**。
- 需求：建立 `projectUuid ↔ project_path` 对应（候选：扩展经 `sys_FileSystem.getProjectsPaths` 取工程磁盘路径随请求附带；或 Windows 在 `/launch/api/open` 时记录编辑器 UUID）。映射未建立前，磁盘驱动结果只能按 §4.2 标注「磁盘快照」并由用户确认工程一致，**不得自动当作当前工程结果**。

### 8.4 对象身份与坐标对齐

- 扩展回链键 = `primitiveId`（图元 ID）；RC3/Windows 回链键 = `object_id` + `board_uuid` + `designator`。需求：建立 `primitiveId ↔ object_id` 映射（同板内按 designator + 坐标对齐），使 review/impact 结果可经 `pcb_SelectControl.doSelectPrimitives([primitiveId])` + `zoomTo` 回链定位。
- 坐标：扩展 mil ↔ Windows mm（§3.2 单位注）；定位 API 取 mil，须换算。

### 8.5 只读约束（双方共同遵守）

- Windows：原始工程只读，写仅限白名单（§6.4）；不暴露任意命令/文件/无约束写入。
- 扩展：只读采集 + 视图操作，不修改工程；不发送写请求。
- 双方：不上传工程；物料判定用本地冻结快照，不联网猜测。

---

## 9. 开放问题（待统一集成决议）

| # | 问题 | 现状 | 待决点 |
|---|---|---|---|
| 1 | EDA 客户端经 `sys_ClientUrl.request` 发出的 **Origin 实际值** | 未实测具体值 | 实测后确定 Windows Origin 白名单/豁免策略（§8.2）；token 豁免为兜底 |
| 2 | `projectUuid ↔ project_path` 映射 | 无现成映射 | 扩展附带磁盘路径 vs Windows 记录 UUID（§8.3） |
| 3 | 编辑器**脏状态**查询 API | 未提供可靠能力 | 取得后启用 `unsavedChanges` 精确语义（§4.3） |
| 4 | WS / 文件快照备选通道 | 未运行时验证 | 验证 `sys_WebSocket` 换新 ID 行为、`sys_FileSystem` BETA 稳定性（§1.3/§1.4） |
| 5 | 对象级深链定位 | `/studio` 无 URL 深链；`selectTest` 仅前端内部 | 是否新增 `?test=&designator=&board=`；扩展用 `primitiveId` 直接选中（Windows 契约 §9.2） |
| 6 | 多实例目标选择 | 登记不含工程路径 | 按工程匹配端点 / 多命中用户选择 UX |
| 7 | 物料快照扩展 | 首版仅 3 条贴片电阻 | 扩充电容/电感等须新增权威来源并重新锚定哈希，不猜测 |
| 8 | 配对授权最终形态 | 原型一次性码→token；Windows 无 token | 一次性码 vs 本地 token 文件 vs Windows 凭据；401/403 划分（Windows 契约 §7.2） |

---

## 10. 原型与自测证据索引

### 10.1 交付文件（均在 `extensions/lceda/` 内，未改其他工作树）

| 文件 | 说明 |
|---|---|
| `PROPOSED_INTEGRATION_CONTRACT.md` | 本契约 |
| `companion/doctor_lite.py` | 轻量确定性判定内核（电气比较/物料阶梯/E002/W002/E003/MATERIAL/设计指纹），仅标准库，导入即校验快照哈希锚 |
| `companion/server.py` | 仅 `127.0.0.1` 的 HTTP 服务：`/health` `/pair` `/check` + CORS + Host/Origin 校验 + 8MB 体限 + 启动 stdout JSON |
| `companion/client.py` | 扩展侧适配参考客户端：配对/请求构造/`verify_report`/`ResultCache` 失效逻辑 |
| `companion/selftest.py` | 真实运行自测：启动→urllib + Invoke-WebRequest/curl 验证→停止→落盘证据 |
| `companion/ADAPTER.md` | 扩展侧适配说明（`sys_ClientUrl.request` 调用、权限提示、降级） |
| `companion/README.md` | 原型运行/端点/安全说明 |
| `docs/evidence/companion-selftest.json` | 自测证据（14/14 通过） |

### 10.2 自测结果（`docs/evidence/companion-selftest.json`，14/14 通过）

| 用例 | 验证点 | 结果 |
|---|---|---|
| T1 | `GET /health` 身份发现 + 物料快照锚 + 只读声明 | PASS |
| T2 | `OPTIONS /check` CORS 预检（204 + ACAO + 允许 Authorization） | PASS |
| T3 | `POST /check` 未配对 → 401 pairing_required | PASS |
| T4 | `POST /pair` 错误配对码 → 401 invalid_pairing_code | PASS |
| T5 | `POST /pair` 正确配对码 → 会话 token | PASS |
| T6 | `POST /check` 旗舰反例 → 确定性 findings（error5/warn1/info3，R1 supplier_manufacturer_mismatch，R2 无告警，E002 重复×2，指纹回显一致） | PASS |
| T7 | 指纹与快照不符 → 409 fingerprint_mismatch | PASS |
| T8 | 未知协议 → 400 unsupported_protocol | PASS |
| T9 | 非法 JSON → 400 bad_body | PASS |
| T10 | 非回环 Host → 403 forbidden_host | PASS |
| T11 | Origin 校验：未配对外来 Origin 403 / 已配对豁免 200 | PASS |
| T12 | 结果绑定：工程切换/设计变更使旧结果失效 | PASS |
| T13 | doctor_lite 与 RC3/TS 已验证语义对照（material+compare 23 用例全一致） | PASS |
| T14 | **Invoke-WebRequest**（Windows PowerShell）外部复核 `/health` 与 `/check` 均 STATUS=200 | PASS |

- 外部复核真实记录：`iwr-health` / `iwr-check` 均 `Invoke-WebRequest (powershell) passed=True`（`/check` 返回 `ok:true, schema:eprj3-doctor.companion-check/v1`）。
- 停止后端口释放确认 `portReleasedAfterStop=true`。
- 复现：`python extensions/lceda/companion/selftest.py --port 8799`。

### 10.3 旗舰反例夹具（合成快照，只读）

R1/R2 的 `primitiveId` 与坐标取自真实探针 `docs/evidence/probe-flagship-fields.json`（`699b6f3504f08517`@(540,240)、`4298eeed923c519e`@(220,520)）；R1 采购身份反例（C23189 官方 5.6k，工程写 0603WAF5101T5E/5.1kΩ）源自 RC3 `typec-breath-led` fixture（MIT 署名，见 `docs/research/rc3-porting-brief.md` §6.2）。期望 summary：error=5（E002 缺失×1 + E002 重复×2 + E003×1 + MATERIAL fail×1）、warning=1（W002）、info=3（MATERIAL 待核实）。

---

*本契约由 contract-writer 于 2026-12-17 基于 extensions/lceda 工作树真实证据编写；配套 companion/ 原型已真实运行自测 14/14 通过。除 extensions/lceda/ 内新增文件外，未改动任何工作树（eprj3-doctor-windows 仅只读参考其公开接口建议）。后续正式 Windows 端点/字段变更应同步更新本文并重新评审 PROPOSED 条目。*
