# v0.3.0 定向整改报告（回应独立复验）

> **v0.3.1 增补（功能冻结·定位核验强化）见文末「v0.3.1 增补」节。当前发行包为 v0.3.1。**

> 依据：`<独立验收 EDA 024>\原生扩展定向整改.md`
> 范围：仅 `extensions/lceda` 扩展工作树。未改 RC3 / Windows / Project REAL；未 commit/push/tag/上架/发布。
> 保留通过项：单板真实读取、旗舰 R1 检出、选中回读、TS/Python 33/33、伴随原型 14/14 —— 本轮均复跑保留。

## 版本与哈希（版本一致）

| 项 | 值 |
|---|---|
| 基线包（被复验 v0.2.4）SHA256 | `005ADB814997D59295BF89FD2B16AE2CB077E2FD322E341EADF1229199E73438`（本机实测**完全匹配**） |
| 整改包 v0.3.0 SHA256 | `FEFCF4EC7E4B2898BFB5D51EA6555D995E0688274E4F442345C782D52E8D8E02` |
| 版本统一 | extension.json / package.json / CHANGELOG / 面板徽标 / 截图均为 **0.3.0** |
| 客户端 | 嘉立创EDA专业版 V4.1.123（4.1.123.e61f456f） |
| 构建 | `npm run build`（tsc --noEmit 退出 0；esbuild IIFE + 内联面板 + jszip） |

## P0-1 采集失败不可显示无错误 —— 已修

**根因**：v0.2.4 的「健壮性兜底」把 getAll 连续失败吞为空数组，面板据此显示「0 器件 / 4 项已运行 / 无错误」。

**修复**：`collectPcbComponents` 改为返回采集状态机 `{status: ok|empty|read_failed|not_ready, components, error}`：
- `not_ready`：无激活 PCB 文档；
- `read_failed`：getAll 连续抛错或返回 null（4 次重试后）；
- `empty`：getAll 真实返回空数组（真实空板）；
- `ok`：成功（含短暂失败重试恢复）。

面板与菜单据状态展示：读取失败/未就绪 → 红字提示 + **撤销旧结论与定位**（`clearLocate`），汇总栏清空，不显示无错误；部分板失败 → 「未完整检查」徽标 + 保留已读板真实错误，失败板不计入已覆盖；真实空板 → 「真实空板：0 个器件」；空选区 → 明确提示。

**回归证据**：
- 逻辑回归 `docs/evidence/regression-p0.json`：连续失败→read_failed、短暂恢复→ok、null→read_failed、真实空→empty、无PCB→not_ready、部分板 covered=1/failed=1 保留已读板、失败报告 readFailed=true/passed=false。
- 真实客户端截图 `docs/evidence/screenshots/58-not-ready-display.png`：切开始页刷新 → 红字「请先打开并激活一个 PCB 文档（文档未就绪，未采集）」，汇总栏空，**无「无错误」**。

## P0-2 多板定位错对象 —— 已修

**根因**：`doSelectPrimitives([primitiveId])` 在**当前激活板**内选择；Board1 R6 与 Board2 R606 共享图元 ID `0135d3aac1cad663`，点 Board2 的 R606 实际选中 Board1 的 R6。

**修复**：每条 finding 携带 `projectUuid + pcbUuid + primitiveId + 板名`；`locateComponent` 流程：核对当前工程 UUID → 非当前板先 `openDocument(pcbUuid)` + 等待就绪 + 确认 `getCurrentDocumentInfo().uuid === pcbUuid` → 在目标板内 `get([primitiveId])` **回读位号**核对 → 再选择/缩放/标记 → 返回 `{actualPcbUuid, actualDesignator, selectedIds}`。不可靠跨板（打开后当前文档仍非目标板）→ `cross_board_unsupported`，面板**禁用非当前板定位**并提示手动切板重查；工程切换→`project_changed`、对象变更→`identity_mismatch` 均提示刷新。面板显示板名标签与「已定位：板 X · 位号 Y（回读核验一致）」。

**回归证据（真实客户端，共享 ID 反例）**：`docs/evidence/probe-multiboard-locate.json`：
```
board1uuid=31fcc6617aca97ff, board2uuid=pcb2uuid00000001,
targetId=0135d3aac1cad663, sharedId=true, activeBefore=31fcc6617aca97ff,
actualPcbUuid=pcb2uuid00000001, actualDesignator=R606, correct=true
```
即从 Board1 上下文定位 Board2 的 R606，回读实际 PCB UUID=pcb2uuid00000001、位号=R606（**不再错选 Board1 R6**）。
- 逻辑回归：跨板回读 R606/pcb2、身份不符→identity_mismatch、不可靠跨板→cross_board_unsupported、工程切换→project_changed。
- 真实客户端截图 `57-locate-030-readback.png`：面板绿字「已定位：板 31fcc6617aca97ff · 位号 R1（回读核验一致）」。

## P1 展示与版本证据 —— 已修

1. **覆盖按模式生成**：物料/选中模式 `rulesRun=['MATERIAL']`，不再固定四项。截图 55/56 覆盖范围随模式；回归断言物料报告覆盖仅 1 项。
2. **物料分 reason 提示**：`manufacturer_part_missing`→「快照已收录…但工程缺制造商型号」；`value_uninterpretable`→「设计标称值缺失或无法解析」；`no_trusted_source_for_supplier`→「无权威快照记录」。回归三例分别断言措辞。
3. **旗舰制造商反查证据**：`lookupByManufacturerPart('0603WAF5101T5E')` 唯一匹配 C23186/5.1kΩ；R1 证据新增 `manufacturer_trusted_value:"5.1k"`、`manufacturer_trusted_supplier:"C23186"`、`manufacturer_source_url:C23186`。措辞只呈现已证实字段，不过度断言三方都不同。截图 `56-r1-030-mfr-evidence.png`。
4. **版本/哈希/截图一致**：本报告顶部哈希；截图 52–58 均为 0.3.0 同一包；旧版证据（10–51）保留并属 v0.2.x。

## 原型自测 ≠ 正式 Windows 联动（明确区分）

- `companion/selftest.py` 14/14 是**本工作树内独立原型**的自测（仅 127.0.0.1 HTTP+CORS+配对+指纹），**不代表**与 `eprj3-doctor-windows` 正式便携版已端到端联动。
- 正式 Windows 联动尚无端到端证据；契约 `PROPOSED_INTEGRATION_CONTRACT.md` §9 列开放问题（CORS 缺失、Origin 豁免、projectUuid↔path 映射、脏状态 API、快照驱动 /check）。本轮未改 Windows 工作树。

## 源码差异（相对 v0.2.4）

| 文件 | 变更 |
|---|---|
| `src/doctor/types.ts` | +CollectStatus/CollectResult/ReadState；Finding +projectUuid/pcbUuid；CheckReport +readState、summary.readFailed |
| `src/doctor/collect.ts` | collectPcbComponents 返回状态机（ok/empty/read_failed/not_ready），不再吞失败为空数组 |
| `src/doctor/locate.ts` | 身份绑定+切板+回读核验+降级（LocateResult） |
| `src/doctor/checks.ts` | runChecks/materialFinding +identity；物料分 reason 措辞+制造商反查证据；buildReport +rulesRun/readState；+RULES_MATERIAL_ONLY |
| `src/doctor/materials.ts` | +lookupByManufacturerPart（唯一匹配反查） |
| `src/panel-entry.ts` | 状态机展示+撤销旧结论+定位结果回读显示+非当前板禁用+板名标签 |
| `src/index.ts` | 各检查用状态机+identity+按模式覆盖；失败统一处理 |
| `iframe/doctor.template.html` | +#locateMsg + 状态/板名/禁用样式 |
| `tests/regression-entry.ts`、`tests/run_regression.mjs` | 新增针对性回归（18 例） |
| `extension.json`/`package.json`/`CHANGELOG.md` | 版本 0.3.0 |

## 复跑保留的通过项

- TS/Python 双端一致性：`python tests/compare.py` → **33/33**（`docs/evidence/consistency-result.json`）。
- 伴随原型自测：`python companion/selftest.py` → **14/14**（`docs/evidence/companion-selftest.json`，上一轮证据保留）。
- 针对性回归：`node tests/run_regression.mjs` → **18/18**（`docs/evidence/regression-p0.json`）。
- 旗舰 R1 检出 + 定位回读：截图 55/56/57。

## 待用户/复验步骤

- 复验包：`build/dist/eprj3-doctor_v0.3.1.eext`（SHA256 见文末 v0.3.1 节）。
- 导入/外部交互授权/广场上传仍为用户步骤；本轮未提交、未发布。

---

## v0.3.1 增补（功能冻结·定位核验强化）

> 独立技术复验已用 v0.3.0 实际发行包 + V4.1.123 真实客户端复验通过 P0-1/P0-2/旗舰/制造商反查/覆盖/缺失提示，批准作为正式参赛入口并功能冻结。仅同步两处由其独立复验通过的定位核验条件。

### 版本与哈希

| 项 | 值 |
|---|---|
| v0.3.1 SHA256 | `762A535FDF5627D1EE16184504091306C66EFF1F6874424873AF91B299165F39` |
| v0.3.0 SHA256（保留） | `FEFCF4EC7E4B2898BFB5D51EA6555D995E0688274E4F442345C782D52E8D8E02` |
| 版本统一 | extension.json / package.json / CHANGELOG / 面板徽标 / 截图 60 均 **0.3.1** |

### 两处修复（`src/doctor/locate.ts`，逐字同步）

1. 身份核验：`if (t.designator && actualDesignator && actualDesignator !== t.designator)` → `if ((t.designator ?? '') !== actualDesignator)`。检查后位号被清空（actualDesignator=''）也不得宣称「身份核验一致」。
2. 选择核验：`if (!selOk)` → `if (!selOk || !selectedIds?.includes(t.primitiveId))`。选择接口返回成功但实际选中集不含目标器件时不得显示定位成功。

### 回归与真实回执

- 针对性回归 `node tests/run_regression.mjs` → **22/22**（新增：位号清空→identity_mismatch、选中集不含目标→select_failed、单板 R1 仍正常、跨板 R606 仍正常）。证据 `docs/evidence/regression-p0.json`（v0.3.0 基线归档 `regression-p0-v0.3.0.json`）。
- TS/Python 双端 `python tests/compare.py` → **33/33**（保留）。
- 真实客户端 v0.3.1 单板 R1 定位：截图 `60-locate-031-readback.png`，面板绿字「已定位：板 31fcc6617aca97ff · 位号 R1（回读核验一致）」，严格核验无副作用。
- 真实客户端 v0.3.1 跨板 R606：`docs/evidence/probe-multiboard-locate.json`（v0.3.0 归档 `probe-multiboard-locate-v0.3.0.json`）：`identityOk=true, selectOk=true, actualPcbUuid=pcb2uuid00000001, actualDesignator=R606, correct=true`（共享图元 ID `0135d3aac1cad663`）。
- v0.3.0 证据保留：截图 52–58、`regression-p0-v0.3.0.json`、`probe-multiboard-locate-v0.3.0.json`。

### 边界

功能冻结：未新增功能、未开发正式伴随服务、未扩大物料数据库；未改其他工作树；未 commit/push/tag/上架/发布。进入维护待命。