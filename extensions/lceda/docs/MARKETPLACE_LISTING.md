# EPRJ3 Doctor · 扩展广场上架准备材料

> 用途：嘉立创 EDA 扩展广场（jlc-ext.com）上架文案 + 合规核对 + 材料清单。
> 依据：`docs/research/probe6-marketplace.md`（发布流程 / 8 条硬性要求 / 审核 / 权限 / 比赛）。
> 范围声明：本文件仅为**上架准备**，未登录任何账户、未提交审核、未发帖。所有「待补 / 待核验」项需由人登录后执行。
> 核对基线：`extension.json` v0.2.3，真实客户端 V4.1.123 已验证菜单 / 检查 / 面板 / 定位（截图 `evidence/screenshots/48-51`）。
> 编制日期：2026-12-17（Asia/Shanghai）。

---

## 1. 上架简介（短）

**显示名（displayName）**：`EPRJ3 Doctor · 工程体检与验收`

**一句话简介（description，可直接用于广场卡片）**：

> 第三方开源工程体检工具：在嘉立创EDA专业版内读取当前工程与器件，执行确定性检查，点击问题定位器件，审查采购物料身份一致性。不修改工程。

**推广短文案（可选，用于视频简介 / 社区帖，须保留参赛话题）**：

> EPRJ3 Doctor 把「工程体检与验收」带进嘉立创EDA专业版原生编辑器：一键检查位号 / 封装 / 立创编号 / 采购物料身份，中文面板列证据，点击即定位器件（只读，不改工程）。第三方开源（MIT），非官方产品。#嘉立创EDA AI生态热身赛

---

## 2. 功能说明（详）

### 2.1 能力总览

| 能力 | 说明 | 是否修改工程 |
|---|---|---|
| 读取工程身份 | 当前工程 UUID / 名称 / Board 列表 / 激活文档类型 | 否（只读） |
| 读取 PCB 器件集合 | 位号 / 型号 / Value / 封装 / 立创商城 C 号 / 制造商型号 / 坐标 / 焊盘 / Add into BOM | 否（只读） |
| 确定性工程检查 | E002 位号、W002 立创编号、E003 封装、MATERIAL 采购身份一致性 | 否（只读） |
| 中文结果面板 | 自包含 iframe 面板，列问题 / 证据 / 建议 / 覆盖范围 | 否 |
| 点击定位 | 选择器件 + 缩放 + 临时红色圆圈指示标记 | 否（仅视图操作） |
| 物料权威判定 | 基于 RC3 冻结快照（C23186 / C23189 / C25804） | 否（不自动替换物料） |

**核心纪律**：只读检查，不修改工程；未知 / 无数据明确标注「待核实」，不猜测商城编号的电气参数；**一致 ≠ 已核实**。

### 2.2 菜单入口（headerMenus，按文档上下文注册）

- **PCB 上下文**（`pcb`）：检查当前工程、检查当前PCB、审查当前器件、物料一致性检查、打开结果面板、清除定位标记、运行环境探针、关于与帮助。
- **原理图 / 首页上下文**（`sch` / `home`）：打开结果面板、运行环境探针、关于与帮助。
- 菜单标题 `EPRJ3 Doctor`；若未勾选顶部显示，则位于 **高级** 菜单下（见 `evidence/screenshots/17-advanced-with-doctor.png`、`29-doctor-submenu.png`）。

### 2.3 确定性检查规则（已覆盖，逐字对应 `src/doctor/checks.ts`）

| 规则 ID | 名称 | 严重度 | 触发口径 |
|---|---|---|---|
| `E002`（PCB 侧） | 位号重复 / 缺失 | error | 位号为空 / 以 `?` 结尾占位；同板内位号重复（跨板同名不算重复，板级隔离） |
| `W002` | BOM 汇总与 LCSC C 号缺失 | warning | 尊重 `Add into BOM`；勾选入 BOM 但供应商编号不匹配 `^C\d+$` |
| `E003`（PCB 侧） | 封装缺失 | error | 封装 UUID 为空（**扩展口径：非空判定**；悬空封装引用需离线引擎校验，已显式披露） |
| `MATERIAL` | 采购物料身份一致性 | error / info | 三方核对：设计值 / 工程制造商型号 / 供应商编号官方对应型号；不一致→error，无权威记录→info（待核实） |

**显式不覆盖（用离线引擎 / 官方 DRC，已在面板与「关于」披露）**：`E001-SCH`（原理图悬空引脚几何）、`E006`（铜边间距）、`W001`（丝印压焊盘）、`W003`（板框缺失）、`E005`（原理图↔PCB 位号一致）。本扩展**不替代投板前完整官方 DRC**。

### 2.4 物料权威快照（旗舰能力）

- 冻结快照器件：`C23186`（0603WAF5101T5E，5.1kΩ）、`C23189`（0603WAF5601T5E，5.6kΩ）、`C25804`（0603WAF1002T5E，10kΩ），均为 UNI-ROYAL 0603 ±1% 100mW 贴片电阻。
- 内容哈希锚定：`2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c`（schema `eprj3-doctor.material-snapshot/v1`）。
- 来源：立创商城官方产品页，查询时间 2026-12-16T15:23:57Z（web_search 独立复核）。
- 判定阶梯与 RC3 `evaluate_material_spec` / `procurement_spec_matches_design` 同语义；**TS / Python 双端 33 用例全一致**（见 `evidence/consistency-result.md`）。
- 首版可靠范围 = 上述 3 条贴片电阻；其余编号返回「待核实」，不猜测电气参数。

### 2.5 结果面板与定位

- 面板：`sys_IFrame.openIFrame('/iframe/doctor.html', 820, 680, …)` 加载**扩展包内**自包含 HTML；面板内自带 `eda`，直接采集 + 检查 + 渲染 + 定位。
- **内联约束**：openIFrame 安全资源规则不加载外部 `<script src>`，故构建时（`scripts/build-panel.mjs`）将面板 bundle **单文件内联**进 `doctor.html`（详见 INSTALL_GUIDE FAQ）。
- 定位：`pcb_SelectControl.doSelectPrimitives` + `dmt_EditorControl.zoomTo` + `generateIndicatorMarkers`（红色圆圈）；清除走 `removeIndicatorMarkers` + `clearSelected`。**全部为视图操作，不修改工程设计**（`src/doctor/locate.ts`）。

---

## 3. 关键词（keywords）

- **现状（extension.json）**：`["Tool", "DRC", "BOM", "工程体检", "物料审查"]` —— 已填，合法。
- **建议补充（可选，提升检索命中）**：`DFM`、`Review`、`Acceptance`、`eprj3`、`AI`、`位号`、`封装`、`立创商城`、`LCSC`。
- 说明：keywords 在详情页「扩展信息」侧栏展示；非硬性要求，但建议覆盖赛道关键词（DFM / 验收 / AI）。

## 4. 分类（categories）

- **现状**：`["PCB", "Project"]` —— ≥1 个，合法值，**满足硬性要求**。
- 可选值：Schematic / Symbol / PCB / Footprint / Panel / Library / Project / Other。
- 评估：当前检查以 PCB 器件集合为主、按工程 / 板级作用域组织，`PCB + Project` 贴切。probe6 建议可加 `Schematic`，但**扩展 MVP 仅 PCB 侧**（原理图悬空引脚等未覆盖），加 `Schematic` 可能与实际能力不符 → **建议维持 `["PCB", "Project"]`**，避免功能与分类不符的审核风险。

## 5. 许可（license）

- **extension.json 声明**：`MIT`；package.json `license: MIT`；README「扩展代码：MIT（见 LICENSE）」。
- ⚠️ **缺口（重要）**：扩展根 `LICENSE` 文件实际内容仍是 **SDK 模板的 Apache License 2.0**，与声明的 MIT **不一致**。广场要求 license 字段与包内 LICENSE 一致（probe6 §8.B）。
  - **动作**：将 `extensions/lceda/LICENSE` 替换为 **MIT 许可证全文**（版权行 `Copyright (c) 2026 naixi000777`），保留第三方依赖许可声明（easyeda-api-sdk Apache-2.0、agent-eda-flow MIT）于 README / THIRD_PARTY_NOTICES。
- 平台兼容性：MIT 在《嘉立创EDA项目授权许可协议》16 类许可之内；创作者保留知识产权，授予平台非独占展示 / 分发授权，与比赛 GitHub 开源交付兼容。
- ⚠️ 协议 §3.4a：禁止未经书面授权借广场做商业推广；README 放 GitHub 链接是官方扩展通行做法（Run API Gateway 即如此），合规。

## 6. 图标 / 横幅规格核对

| 素材 | 文件 | 实测规格 | 官方要求 | 判定 |
|---|---|---|---|---|
| 图标 logo | `images/logo.png` | 512×512，比例 1.0000（1:1），PNG，4200 B（≈0.004 MiB） | 1:1，PNG/JPEG，≤5 MiB，建议≥500×500，**自定义禁默认** | ✅ 全部满足（`scripts/make_assets.py` 自绘，非 SDK 默认 logo） |
| 横幅 banner | `images/banner.jpg` | 1280×540，比例 2.3704（=64:27），JPEG，76790 B（≈0.073 MiB） | 64:27，JPEG，商店页展示 | ✅ 文件规格满足 |
| banner 声明 | `extension.json.images` | **仅有 `logo`，无 `banner` 字段** | `images.banner` 指向横幅文件 | ⚠️ **缺口**：横幅文件已备但**未在 extension.json 声明**，商店页不会展示 |

- **动作（banner）**：在 `extension.json.images` 增加 `"banner": "./images/banner.jpg"`。
- 侵权核对：logo / banner 均为自绘电路走线 + 医用十字 + 文字，**不使用嘉立创官方商标**（make_assets.py 注释明示），无侵权风险。
- 截图：官方上传要求与 extension.json 文档**均未记载独立截图上传项**；详情页渲染包内 README 图文 → 把演示截图放进 README 即可（是否有隐藏截图字段需登录后确认）。

## 7. README / CHANGELOG 要求核对

| 文件 | 现状 | 官方要求 | 判定 / 缺口 |
|---|---|---|---|
| `README.md`（根，进包） | 已写，但**内容停留在 v0.1.1「可行性探针阶段」**，仅描述探针 + 关于；安装 / 使用简略 | 详细说明功能与使用方法 | ⚠️ **缺口**：未反映 v0.2.3 的检查 / 定位 / 物料一致性 / 内联面板；无≥3 测试案例 + 预期结果；无截图嵌入。需更新（比赛亦要求中文 README + 验收表 + ≥3 可运行测试案例） |
| `CHANGELOG.md`（根，进包） | **仍是 SDK 模板日志（1.0.0→1.6.2）**，非扩展自身历史 | 如有必要记录更新日志；详情页独立 Tab 渲染包内 CHANGELOG | ⚠️ **缺口**：广场「更改日志」Tab 会显示 SDK 日志而非扩展 0.1.0→0.2.3 历史。需将根 CHANGELOG 替换为扩展版本史（本目录 `docs/CHANGELOG.md` 已备稿，可作蓝本） |
| `docs/CHANGELOG.md`（本目录） | 本次新编扩展版本史 0.1.0→0.2.3 | —— | ✅ 已备（注意 `.edaignore` 排除 `/docs/`，**此文件不进包**；广场渲染的是根 CHANGELOG，须另行同步） |
| 多语言 README | `README.en/ja/ru/zh-Hant.md` 存在，被 `.edaignore` 排除 | 中文 README 为主 | ✅ 不影响包；广场以根 README.md（中文）渲染 |
| `locales/extensionJson` | 仅翻译 `About...` 键；displayName / description / 菜单标题为硬编码中文 | 无硬性多语言要求 | ℹ️ 非缺口；菜单多语言翻译覆盖有限，可选完善 |

> 打包口径提醒：`.edaignore` 排除 `/docs/`、`/src/`、`/build/`、`/scripts/`、`/tests/`、`package.json`、多语言 README、`iframe/doctor.template.html`、`iframe/panel.js`。**进包**的关键文档是根 `README.md`、`CHANGELOG.md`、`LICENSE`、`extension.json`、`images/`、`iframe/doctor.html`（内联后）、`dist/`、`locales/`。上架合规核对须以**进包文件**为准。

## 8. 隐私合规核对

- **要求**：禁止包含个人隐私信息（现行文档举例电话号码；2025 旧版还举例邮箱地址 → 两者都避免）。
- **扫描结果（进包文件）**：
  - 邮箱正则 `[A-Za-z0-9._%+-]+@…`：**0 命中**（全仓库无邮箱）。
  - 手机号正则 `1[3-9]\d{9}`：命中均在 `docs/`（研究快照 / 证据 JSON）内，且为**长 ID / URL fileIndexId / 时间戳子串误报**，非真实手机号；`docs/` 被 `.edaignore` 排除，**不进包**。
  - `publisher: naixi000777` 为开发者用户名（广场公开命名空间），非个人隐私。
  - 联系方式仅 GitHub 仓库 / Issues URL，无手机号 / 邮箱。
- **判定**：✅ 进包内容**无个人隐私信息**，满足第 8 条。
- **建议**：上传前对**最终 .eext 解包**再扫一遍（README / CHANGELOG / LICENSE / extension.json / iframe / locales），确保替换 LICENSE、更新 README 后仍无邮箱 / 手机号引入。

## 9. 审核注意事项

1. **时长官方未公布 SLA**：JLCPCB 官方博客 FAQ 只给流程不给时长（日文版明言「未公开」）。社区实测**慢、可以周计**（LINUX DO 开发者反映上传 v1.2.5 时官方才通过 v1.1.0）。
2. **提前量（关键）**：比赛提交截止 **2027-02-12**；建议**不晚于 2027-01 中旬上传首版**，给「驳回 → 修改 → 复审」留时间，别卡截止才传。
3. **流程**：jlc-ext.com 登录 → 右上角「扩展管理」→「扩展上传」→ 选 `.eext`。上传后进入审核；通过状态变「已通过」并上架；驳回看**站内信息通知**原因；进度在扩展管理页跟踪。
4. **新旧流程差异**：现行文档称「上传后自动进入审核」；2025 旧版《如何发布》称「首次上传需**切换为发布状态**后才进审核」，并在「版本管理」查看审核 / 发布状态。**以登录后实际界面为准，两处都留意**。
5. **常见驳回原因（规则推导，非官方清单）**：缺必填字段 / uuid 无效；用 SDK 默认 logo；name 撞名；entry 指向不存在文件；README 缺失或过简；包内 / README 含手机号 / 邮箱；图标侵权或模糊；功能与描述不符；含恶意行为。
6. **实体禁令**：知识产权合法合规；禁恶意代码（病毒 / 木马）；禁干扰广场（攻击 / 恶意注册 / **刷量**）；禁未经书面授权的商业推广。违规可被禁用 / 下架 / 停号。
7. **本扩展自查**：只读、无网络外联（物料判定用包内冻结快照，不联网）、无恶意行为、无刷量 → 内容性审核风险低；主要风险点是**文档过时（README/CHANGELOG）与 LICENSE 不一致**，须先修。

## 10. 比赛话题与交付（#嘉立创EDA AI生态热身赛）

- **统一参赛话题**：`#嘉立创EDA AI生态热身赛` —— README.md 与演示视频发布话题 / 简介**均须完整保留**（根 README 已含）。
- **赛道**：工具生态赛道（EDA 插件 / CLI / SDK / MCP / AI 脚本 / 转换器）—— 本原生扩展正中赛道。
- **时间线**：报名立项 + 作品提交 **2026-12-03 ～ 2027-02-12**；评审公示 2027-03-01～03-08；颁奖 2027 星火会（预计 5-6 月，特等 / 金 / 银须本人现场领奖）。
- **提交基线（GitHub 开源交付，非广场）**：
  - 赛事期间**新建** GitHub 公开仓库，保留**真实连续 Commit/PR**（不得临近截止一次性上传成品），评审期保持可访问；
  - **中文 README + 目标验收表**（仓库 ACCEPTANCE.md 可对接）；
  - **≥3 个可运行测试案例**，README 写明安装步骤 / 运行命令 / 各案例预期结果；
  - **项目演示视频**（使用场景 / 真实操作 / 可核验结果 / 异常处理 / 对照立项目标完成情况与限制；不要求露脸 / 专业剪辑）；
  - 话题完整保留。
- **模型接入**：工具生态赛道**可按需**接入（非强制）；若接入须提供可复现运行记录，至少验证一家厂商（模型名 / 版本 + 样例 + 预期 + 命令），多厂商实测加分。本扩展当前为**确定性规则引擎，未接入大模型** → 不触发该要求。
- **是否必须上架广场**：活动页**未提及**；推断非硬门槛（GitHub + 视频为基线），上架更像「社区影响力」加分动作。建议报名后向主办方确认。
- **报名须本人嘉立创账号**；嘉立创集团员工禁止参赛 / 挂名；项目须赛事期间新立项。

## 11. 上架材料清单（逐项 已备 / 待补）

### A. extension.json 字段

| 项 | 现状 | 状态 |
|---|---|---|
| `name` = `eprj3-doctor`（a-z/0-9/-，12 字符，5-30 范围） | 已填 | ✅ 已备（全局唯一性待登录搜名核验） |
| `uuid` = `e62f251f370f48f4a53bb9bd72e0f0b8`（32 位小写 hex） | 已回填 | ✅ 已备（此后保持不变，命名空间以 uuid 识别） |
| `displayName` = `EPRJ3 Doctor · 工程体检与验收` | 已填 | ✅ 已备 |
| `description`（一句话功能） | 已填 | ✅ 已备 |
| `version` = `0.2.3`（semver） | 已填 | ✅ 已备（每次上传递增） |
| `publisher` = `naixi000777` | 已填 | ✅ 已备 |
| `license` = `MIT` | 已填 | ⚠️ 待补：**LICENSE 文件须改为 MIT**（现为 Apache-2.0） |
| `engines.eda` = `^3.2.0` | 已填 | ⚠️ 待核验：与实测客户端 V4.1.123 的版本口径（见 §13） |
| `categories` = `["PCB","Project"]` | 已填 | ✅ 已备 |
| `keywords` | 已填 5 个 | ✅ 已备（可选补充 DFM/Review/AI） |
| `images.logo` = `./images/logo.png` | 已声明 | ✅ 已备 |
| `images.banner` | **未声明** | ⚠️ 待补：增加 `"banner": "./images/banner.jpg"` |
| `repository` / `homepage` / `bugs` | 指向 github.com/naixi000777/eprj3-doctor | ⚠️ 待核验：仓库须赛事期间新建且公开可访问 |
| `entry` = `./dist/index` | 已填，`dist/index.js` 存在 | ✅ 已备（构建后复核产物） |
| `headerMenus`（id 唯一 / registerFn 对应 export / 两层内） | home/sch/pcb 三组，registerFn 均对应 `src/index.ts` 导出 | ✅ 已备 |
| `activationEvents.onStartupFinished` | 已填 | ✅ 已备 |

### B. 包内文档

| 项 | 状态 |
|---|---|
| 根 `README.md` 详实（功能 / 安装 / 运行命令 / ≥3 测试案例 + 预期 / 权限指引 / 截图 / 话题 / 仓库链接） | ⚠️ 待补：现停留 v0.1.1 探针阶段，需更新至 v0.2.3 全功能 |
| 根 `CHANGELOG.md` 扩展版本史 | ⚠️ 待补：现为 SDK 模板日志，需替换（蓝本见 `docs/CHANGELOG.md`） |
| `LICENSE` 与 license 字段一致（MIT） | ⚠️ 待补：现为 Apache-2.0 |
| 第三方依赖许可声明（easyeda-api-sdk Apache-2.0 / agent-eda-flow MIT / LCSC 快照来源） | ✅ 已备（README「许可与来源」节已列；THIRD_PARTY_NOTICES 如在仓库根可随包或 README 引用） |
| 全包无手机号 / 邮箱 | ✅ 已备（进包文件扫描 0 命中；上传前对最终 .eext 复扫） |

### C. 构建与验证

| 项 | 状态 |
|---|---|
| Node ≥20.17.0（package.json engines） | ✅ 已备 |
| `npm install` → `npm run build` 退出码 0 | ✅ 已备（build = compile + panel + packaged） |
| 产物 `build/dist/eprj3-doctor_v0.2.3.eext` 存在（57136 B） | ✅ 已备 |
| `.edaignore` 排除开发资料（docs/src/build/scripts/tests 等） | ✅ 已备 |
| 客户端导入实测（V3 高级→扩展管理器→导入） | ✅ 已备（V4.1.123，截图 03-12） |
| 菜单 / 检查 / 面板 / 定位端到端验证 | ✅ 已备（截图 48-51） |
| 「外部交互」权限 + 本地伴随 CORS 联调 | ℹ️ 可选：当前物料判定用**包内冻结快照，不联网**；如启用本地 Doctor 伴随服务再开权限并配 CORS（见 INSTALL_GUIDE） |
| WebSocket 唯一 ID（reload 换新 ID） | ℹ️ 仅在启用伴随 WS 时适用；当前扩展未用 WS |
| BETA 文件 API 正式包可用性 | ℹ️ 当前未依赖 BETA 文件 API（面板自包含、物料内置） |
| 正式包在 engines 范围内完整跑验收表 | ⚠️ 待核验：engines 口径见 §13 |

### D. 账号与提交（由人操作）

| 项 | 状态 |
|---|---|
| 嘉立创账号（passport.jlc.com，手机号绑定实名；比赛须本人账号） | ⚠️ 待补（人） |
| jlc-ext.com 登录 → 扩展管理 → 扩展上传 → 选 .eext | ⚠️ 待补（人） |
| 留意旧流程「切换为发布状态」才进审核 | ⚠️ 待核验（登录后界面） |
| 审核进度跟踪 / 驳回看站内通知 | ⚠️ 待补（人） |
| 提前量：不晚于 2027-01 中旬上传首版 | ⚠️ 待补（人，排期） |
| 上传前广场搜 `eprj3-doctor` 撞名核验 | ⚠️ 待核验（人，登录墙后） |

### E. 比赛侧并行材料

| 项 | 状态 |
|---|---|
| 赛事期间新建 GitHub 公开仓库 + 连续 commit | ⚠️ 待核验（repository URL 已指向 naixi000777/eprj3-doctor） |
| 中文 README + 目标验收表（ACCEPTANCE.md） | ⚠️ 待补（README 更新 + 验收表对接） |
| ≥3 可运行测试案例 + 预期结果 | ✅ 已备（`tests/cases.json` 33 用例 + `tests/compare.py`；README 需写明运行命令与预期） |
| 演示视频（场景 / 操作 / 异常 / 完成情况）+ 话题 | ⚠️ 待补（人） |
| 大模型可复现运行记录 | ℹ️ 不适用（确定性引擎，未接入模型） |
| oshwhub 报名立项（本人账号，工具生态赛道，单项目单赛道） | ⚠️ 待补（人） |

---

## 12. 官方 8 条硬性要求核对表（extension.json + 包）

| # | 官方硬性要求 | 现状证据 | 判定 | 缺口 / 动作 |
|---|---|---|---|---|
| 1 | 必含 `name`/`uuid`/`displayName`/`description`/`version`/`license` | 六项齐全（name=eprj3-doctor，uuid=e62f251f…，version=0.2.3，license=MIT） | ✅ 满足 | 无（license 字段已填；LICENSE 文件一致性见第 5 节，属另一缺口） |
| 2 | `categories` ≥1（合法值） | `["PCB","Project"]` | ✅ 满足 | 无 |
| 3 | 自定义图标，1:1，PNG/JPEG，≤5 MiB，禁默认 logo | logo.png 512×512 1:1 PNG 4200 B，自绘 | ✅ 满足 | 无 |
| 4 | `entry` 存在且有效 | `./dist/index` → `dist/index.js` 存在 | ✅ 满足 | 构建后复核产物随包 |
| 5 | 不同 uuid 间 `name` 全局唯一 | name=eprj3-doctor（较独特） | ⚠️ 待核验 | 登录广场搜名确认无撞名（无法登录，待人工） |
| 6 | `README.md` 详细说明功能与使用方法 | 根 README 存在但停留 v0.1.1 探针阶段 | ⚠️ 缺口 | 更新至 v0.2.3 全功能 + ≥3 测试案例 + 截图 |
| 7 | 如有必要 `CHANGELOG.md` 记录更新日志 | 根 CHANGELOG 为 SDK 模板日志（1.0.0→1.6.2） | ⚠️ 缺口 | 替换为扩展 0.1.0→0.2.3 版本史（蓝本 docs/CHANGELOG.md） |
| 8 | 禁个人隐私信息（电话 / 邮箱） | 进包文件扫描 0 命中；docs/ 误报已排除 | ✅ 满足 | 上传前对最终 .eext 复扫 |

**结论**：8 条中 **5 条已满足（第 1/2/3/4/8 条）**、**1 条待核验（第 5 条 name 撞名）**、**2 条有缺口（第 6 条 README 过时、第 7 条 CHANGELOG 为 SDK 模板）**。另有 3 项非 8 条但影响上架的缺口：**LICENSE 与 MIT 声明不一致**、**banner 未声明**、**engines 版本口径待核验**。

## 13. 缺口清单（汇总，按优先级）

| 优先级 | 缺口 | 影响 | 建议动作 | 是否本目录可修 |
|---|---|---|---|---|
| P0 | 根 `LICENSE` 为 Apache-2.0，与 `license: MIT` 不一致 | 许可不合规，审核风险 | 替换为 MIT 全文（版权 naixi000777） | 否（须改扩展根 LICENSE，超出本目录写范围） |
| P0 | 根 `CHANGELOG.md` 为 SDK 模板日志 | 广场「更改日志」Tab 显示错误内容 | 用 `docs/CHANGELOG.md` 蓝本替换根 CHANGELOG | 否（须改扩展根 CHANGELOG） |
| P1 | 根 `README.md` 停留 v0.1.1 探针阶段 | 第 6 条不满足；比赛 README 要求不达 | 更新至 v0.2.3 全功能 + ≥3 测试案例 + 截图 + 话题 | 否（须改扩展根 README） |
| P1 | `extension.json.images.banner` 未声明 | 商店页横幅不展示 | 增加 `"banner": "./images/banner.jpg"` | 否（须改 extension.json） |
| P2 | `engines.eda=^3.2.0` 与实测客户端 V4.1.123 口径 | ^3.2.0 semver 上界 <4.0.0，客户端为 4.x；导入已验证不拒绝，但广场「适用EDA版本」展示 / 安装强校验行为未公开 | 上传后核对详情页显示；确认 engines 覆盖实际目标客户端 / 线上 API 版本 | 否（须改 extension.json，且需登录核验） |
| P2 | 版本三处不一致：extension.json 0.2.3 / package.json 0.2.0 / README v0.1.1 | 仓库一致性 / 文档可信度 | 统一为 0.2.3（package.json 不进包但应同步） | 否 |
| P2 | `name` 全局唯一性未核验 | 第 5 条撞名风险 | 登录广场搜 `eprj3-doctor` | 否（登录墙后，人） |
| P2 | repository / homepage / bugs 仓库公开可访问性未核验 | 比赛要求赛事期间新建公开仓库 + 连续 commit | 确认 github.com/naixi000777/eprj3-doctor 已建且公开 | 否（人） |
| P3 | keywords 可补 DFM/Review/AI；菜单多语言仅 About... | 检索 / 国际化（非硬性） | 可选完善 | 否 |

> **写范围说明**：本任务仅允许在 `extensions/lceda/docs/` 下写新文件。上述 P0/P1/P2 中需改扩展根 `LICENSE`/`CHANGELOG.md`/`README.md`/`extension.json`/`package.json` 的动作**超出本目录写范围**，已在蓝本与本清单中给出明确改法，交由 lead / 人在扩展根执行。本目录已交付：上架文案与合规核对（本文件）、真实用户安装指南（`INSTALL_GUIDE.md`）、扩展版本史蓝本（`CHANGELOG.md`）。

---

## 附：关键事实锚点（便于复核）

- extension.json：name=`eprj3-doctor`，uuid=`e62f251f370f48f4a53bb9bd72e0f0b8`，version=`0.2.3`，publisher=`naixi000777`，license=`MIT`，engines.eda=`^3.2.0`，categories=`["PCB","Project"]`，entry=`./dist/index`。
- 图片：logo.png 512×512 / 4200 B；banner.jpg 1280×540 / 76790 B（64:27）。
- 物料快照哈希：`2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c`（C23186 / C23189 / C25804）。
- 双端一致性：33 用例，修正前 14 一致 / 19 不一致 → 修正后 33 / 33 全一致（`evidence/consistency-result.md`，final 2026-12-16T18:05:25Z）。
- 真实客户端：V4.1.123（`evidence/probe2-good-board.json` version=4.1.123，isClient=true，isJLCEDAProEdition=true）；菜单 / 检查 / 面板 / 定位截图 `evidence/screenshots/48-51`。
- 构建产物：`build/dist/eprj3-doctor_v0.2.3.eext`（57136 B，2026-12-17 02:08）。
- 研究依据：`docs/research/probe6-marketplace.md`（访问日期 2026-12-17）。
