# EPRJ3 Doctor · 扩展版本史

> **最新已发布扩展为0.3.3（GitHub unsigned Pre-release，tag `lceda-v0.3.3`，Release id `486935481`）。** 当前证据以扩展根 [CHANGELOG.md](../CHANGELOG.md)、[v0.3.3已发布包与实机证据](evidence-v0.3.3/README.md)和[v0.3.2历史冻结包证据](evidence-v0.3.2/README.md)为准；两者不可混写。主产品版本线仍为v0.3.1。

> 本页的 0.1.0–0.2.3 记录写于当时，其中 `docs/evidence/...` 链接指向已不在公开工作树分发的内部原始记录，不能作为当前公开可核验证据；当前请使用上面的自动化证据目录。

> **历史引用说明：** 下文出现的 `docs/evidence/...`、`tests/build/history/...` 等是当时内部工作副本的记录路径，不是当前树可下载的链接；`consistency-result.md`、`probe-multiboard-locate.json`、`regression-p0.json` 等旧原始文件同样属于此类。**原始全量未公开，公开精选见 evidence-v0.3.3/。** 当前可复核结果对应当前版本，见 [v0.3.3 正式包与实机证据](evidence-v0.3.3/README.md)、[一致性33/33](evidence-v0.3.3/consistency-33-of-33.md)与[v0.3.2 历史自动证据](evidence-v0.3.2/README.md)。

## 0.3.3 / 0.3.2 / 0.3.1 / 0.3.0（摘要）
- **0.3.3（已发布）**：修复M9制造商型号首尾空白误判、C10词形单位量纲与henries/内部空白；TS/当前Python33/33，回归27/27，公开发布归档解包后菜单26/26、Chrome18/18、变异4/4、关键lint exit0。实际附件 `eprj3-doctor_v0.3.3.eext` 70,781 B / `f72d8b1b…cc3316`；发布源CI `50141738398` 8/8成功。真实EDA V4.1.123限定冒烟完成安装/启用、单工程检查、面板交接及一次C1定位回读；边界见[v0.3.3证据](evidence-v0.3.3/README.md)。历史候选`e766…`未上传，冻结在[发布前快照](evidence-v0.3.3-prepublication/README.md)。
- **0.3.2（历史冻结包）**：菜单/iframe 报告交接，移除 false-green，多板就绪/UUID/定位核验，覆盖范围如实披露，内嵌 Apache-2.0 原文与声明。旧附件 `f0fa7dc0…bb1c38` 保持原字节；自动回归菜单26/26、Chrome18/18、mutation4/4；v0.3.2自身未做真实客户端复验，对当前Python一致性31/33（M9、C10已由v0.3.3修复，不由旧包继承）。详见根 CHANGELOG 与[历史证据](evidence-v0.3.2/README.md)。
- **0.3.1（历史包）**：定位身份与选中集回读严格化；其真实客户端与22/22等记录只适用于当时版本。
- **0.3.0（历史包）**：采集状态机、多板定位身份核验、覆盖按模式生成、物料分 reason 提示。

---

> 以下为历史条目，保持原始记录口径，不代表当前 0.3.2 已验证。

## 0.2.3 — 2026-12-17（内联面板定型 + 真实客户端端到端验证）

### 变更
- **内联面板定型**：`sys_IFrame.openIFrame` 安全资源规则不加载外部 `<script src>`；构建步骤 `scripts/build-panel.mjs` 将 `src/panel-entry.ts` bundle **单文件内联**进 `iframe/doctor.html`（替换模板 `<script src="panel.js">` 标记），面板自包含（自带 `eda`，直接采集+检查+渲染+定位）。
- **元数据定稿**：`extension.json` 回填 uuid `e62f251f370f48f4a53bb9bd72e0f0b8`、publisher `naixi000777`、categories `["PCB","Project"]`、keywords、repository/homepage/bugs、engines.eda `^3.2.0`、license `MIT`、entry `./dist/index`。
- 自定义素材：`images/logo.png`（512×512，1:1 PNG）、`images/banner.jpg`（1280×540，64:27 JPEG），自绘电路+医用十字，不使用官方商标。

### 验证
- **真实客户端 V4.1.123 端到端通过**：菜单注册 / 检查当前PCB / 中文面板 / 点击定位（选择+缩放+临时标记）。
- 证据截图：`docs/evidence/screenshots/48-panel-inline.png`（内联面板）、`49-r1-error.png`（R1 物料不一致）、`50-locate-after.png`（定位后）、`51-canvas-located.png`（画布定位）。
- 构建产物：`build/dist/eprj3-doctor_v0.2.3.eext`（57136 B）。

### 已知限制
- 物料权威判定仅覆盖冻结快照 3 条贴片电阻（C23186/C23189/C25804，哈希 `2851957c…`），其余「待核实」。
- 不覆盖 E001-SCH/E006/W001/W003/E005（用离线引擎/官方 DRC）；不替代投板前完整官方 DRC。
- 基础检查不联网；本地伴随通信需用户开「外部交互」权限 + 目标服务配 CORS。

---

## 0.2.2 — 2026-12-17（面板渲染稳定性修正）

### 修正
- 结果面板渲染与检查流程稳定性迭代（面板刷新 / 重试路径），减少空白与加载失败。
- 证据截图：`docs/evidence/screenshots/47-panel-022.png`。

### 变更
- 面板布局与汇总统计（错误 / 警告 / 待核实）展示打磨。
- 构建产物：`build/dist/eprj3-doctor_v0.2.2.eext`（57260 B）。

---

## 0.2.1 — 2026-12-17（TS/Python 双端一致性修正 + 面板/定位迭代）

### 修正（双端一致性，FIX-1 ~ FIX-7）
逐字对齐 RC3 Python 判定语义，消除 TypeScript 移植分歧。**33 用例：修正前 14 一致 / 19 不一致 → 修正后 33 / 33 全一致**（final 轮次 2026-12-16T18:05:25Z，tag rc3，HEAD 0270307）。

| 编号 | 修正 | 文件 | 影响用例 |
|---|---|---|---|
| FIX-1 | 物料判定在 mismatch/missing 分支也先计算并返回真实 `valueMatch`/`compareStatus`（不再提前置 unknown） | `materials.ts`, `types.ts` | M1-M5, M7, M9 |
| FIX-2 | 量纲后缀 F/H/R **大小写敏感**（与 RC3 `re.search` 一致）；`\d+[kKM]\d+` 用 fullmatch | `electrical.ts` | C7, C8, C9 |
| FIX-3 | `lookupPart` 精确键**不 strip**；`manufacturer` 原始值参与真值判定与相等比较 | `materials.ts` | M8, M9 |
| FIX-4 | 尾部单位词仅 `ohms/farads/henry`（去掉 `henries`） | `electrical.ts` | C10 |
| FIX-5 | `normStatus` 仅 null 判 missing；`compare` 元数据仅文本退化一致分支为 `string_exact` | `electrical.ts` | N2, N3, N5 |
| FIX-6 | 上下文 `contextCategory` 取**量纲名**（resistance/capacitance/inductance），与 RC3 `_apply_context` 一致 | `electrical.ts` | M2, M3, M5, C1, C2, C13 |
| FIX-7 | `simpleStatus` 仅 null 判 missing（空串视为有效值，strip 后精确比较） | `electrical.ts` | S4 |

- 历史内部证据记录：`docs/evidence/consistency-result.md`、`consistency-result.json`、`tests/fixes.json`、`tests/build/history/20261216T180525Z-final.json`。原始全量未公开，公开精选见 evidence-v0.3.3/。
- 复现：`python extensions/lceda/tests/compare.py`。

### 变更
- 结果面板与定位交互迭代（面板布局 / 重试 / 刷新）；导入链路复验。
- 证据截图：`docs/evidence/screenshots/42-result-panel.png`、`43-panel-retry.png`、`44-panel-refresh.png`、`45-import-021.png`、`46-panel-021.png`。
- 构建产物：`build/dist/eprj3-doctor_v0.2.1.eext`（57207 B）。

---

## 0.2.0 — 2026-12-17（MVP：确定性检查 + 中文面板 + 点击定位）

### 新增
- **确定性工程检查**（只读，复用 RC3 判定语义，按扩展 API 可靠能力裁剪）：
  - `E002`（PCB 侧）位号缺失 / 重复（板级隔离，跨板同名不算重复）；
  - `W002` 立创商城 C 号缺失（尊重 Add into BOM，`^C\d+$` 校验）；
  - `E003`（PCB 侧）封装未绑定（非空判定，显式披露口径差异）；
  - `MATERIAL` 采购物料身份一致性（旗舰，三方核对：设计值 / 制造商型号 / 供应商编号）。
- **物料冻结快照**：C23186 / C23189 / C25804（UNI-ROYAL 0603 ±1% 100mW），内容哈希 `2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c`，schema `eprj3-doctor.material-snapshot/v1`，来源立创商城官方产品页（queried_at 2026-12-16T15:23:57Z）。
- **中文结果面板**：列问题 / 证据 / 建议 / 覆盖范围（rulesRun / rulesNotRun）。
- **点击定位**：`doSelectPrimitives` + `zoomTo` + `generateIndicatorMarkers`（红色圆圈）；清除走 `removeIndicatorMarkers` + `clearSelected`。**全部视图操作，不修改工程**。
- **菜单**（PCB 上下文）：检查当前工程 / 检查当前PCB / 审查当前器件 / 物料一致性检查 / 打开结果面板 / 清除定位标记 / 运行环境探针 / 关于与帮助。
- **检查当前工程**：遍历各 Board 的 PCB（板级隔离），无法读取的板显式披露「未覆盖」，完成后恢复原激活文档。

### 纪律
- 只读检查，不修改工程；未知 / 无数据明确标注「待核实」，不猜测商城编号电气参数；一致 ≠ 已核实；不自动替换物料。
- 显式不覆盖：E001-SCH / E006 / W001 / W003 / E005（用离线引擎 / 官方 DRC）。

### 构建
- 产物：`build/dist/eprj3-doctor_v0.2.0.eext`（50854 B）。

---

## 0.1.1 — 2026-12-17（可行性探针阶段定型）

### 变更
- 探针阶段定型（根 README 记载的「当前版本 v0.1.1」）。
- **运行环境探针**：真实读取编辑器版本、运行模式（在线 / 半离线 / 全离线）、是否客户端 / 是否嘉立创EDA专业版、当前工程 / 文档 / Board 身份、工程内板数、PCB 器件数与属性集合（前 8 位号）。
- **关于与帮助**：版本、定位、第三方声明、能力边界、未覆盖规则、物料快照范围。
- 包体裁剪（去除模板示例资源），产物降至 ~39 KB。

### 构建
- 产物：`build/dist/eprj3-doctor_v0.1.1.eext`（39724 B）。
- 证据：`docs/evidence/probe2-good-board.json`（version 4.1.123，isClient=true，componentCount=12，propertyNames 集合）。

---

## 0.1.0 — 2026-12-17（初始脚手架 + 首个可行性探针包）

### 新增
- 基于 `easyeda-api-sdk`（Apache-2.0）模板初始化扩展骨架（ESM 项目，Node ≥20.17.0）。
- 注册头部菜单（home / sch / pcb 上下文），验证客户端导入链路（高级 → 扩展管理器 → 导入）。
- 首个可行性探针包，验证扩展 API 在真实客户端的可调用性（`sys_Environment` / `dmt_Project` / `dmt_Board` / `pcb_PrimitiveComponent` / `sys_IFrame` 等）。

### 构建
- 产物：`build/dist/eprj3-doctor_v0.1.0.eext`（221118 B，含模板示例资源，后续裁剪）。
- 证据：`docs/evidence/api/*.json`（各 API 探针返回）、`docs/evidence/build-flagship-api.json`、`probe-flagship-fields.json`。

---

## 版本对照速览

| 版本 | 构建时间（Asia/Shanghai） | 产物大小 | 里程碑 |
|---|---|---|---|
| 0.1.0 | 2026-12-17 01:31 | 221118 B | 初始脚手架 + 首个探针包 |
| 0.1.1 | 2026-12-17 01:45 | 39724 B | 可行性探针定型（环境探针 + 关于） |
| 0.2.0 | 2026-12-17 01:53 | 50854 B | MVP：确定性检查 + 中文面板 + 点击定位 + 物料快照 |
| 0.2.1 | 2026-12-17 02:05 | 57207 B | TS/Python 双端一致性修正（FIX-1~7，33/33）+ 面板迭代 |
| 0.2.2 | 2026-12-17 02:06 | 57260 B | 面板渲染稳定性修正 |
| 0.2.3 | 2026-12-17 02:08 | 57136 B | 内联面板定型 + V4.1.123 端到端验证 + 元数据定稿 |

> 待办（上架前，须在扩展根执行，超出 docs/ 写范围）：① 用本蓝本替换根 `CHANGELOG.md`（现为 SDK 模板日志）；② 根 `LICENSE` 改为 MIT（现为 Apache-2.0，与 license 字段不一致）；③ 根 `README.md` 更新至 v0.2.3 全功能；④ `extension.json.images` 增加 `banner` 声明；⑤ 统一 package.json 版本至 0.2.3。详见 `MARKETPLACE_LISTING.md` §13 缺口清单。
