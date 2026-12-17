# EPRJ3 Doctor · 真实用户安装与使用指南

> 面向：嘉立创EDA专业版**真实用户**（非开发者）。目标：用最短路径把扩展装进客户端并跑出一次「检查 → 定位」。
> 验证基线：真实客户端 **V4.1.123**，已验证菜单 / 检查 / 面板 / 定位（截图见下）。
> 扩展版本：v0.2.3；许可 MIT；**第三方开源工具，非嘉立创官方产品**。
> 截图路径约定：本文件位于 `docs/`，截图在 `docs/evidence/screenshots/`，故相对路径写作 `evidence/screenshots/…`（从 `docs/research/` 等子目录引用时才用 `../evidence/screenshots/…`）。

---

## 0. 适用环境

| 项 | 要求 / 实测 |
|---|---|
| 客户端 | 嘉立创EDA专业版 **V3**（桌面客户端）；实测 **V4.1.123** 通过 |
| 扩展 engines | `^3.2.0`（SDK 默认声明；导入实测不被拒绝，详见 FAQ「版本」） |
| 构建（仅自行打包时） | Node **≥20.17.0**；`npm install` + `npm run build` |
| 权限 | 基础检查**无需联网**（物料判定用包内冻结快照）；仅启用本地 Doctor 伴随服务时才需「外部交互」权限 |
| 工程 | 需打开一个工程并**激活 PCB 文档**（检查当前 PCB / 审查器件 / 物料检查均要求 PCB 上下文） |

---

## 1. 最短使用流程（6 步）

### 步骤 1 · 获取 `.eext` 安装包

**方式 A（推荐，普通用户）**：从扩展广场详情页下载，或从仓库 Releases 获取 `eprj3-doctor_v0.2.3.eext`。

**方式 B（自行构建）**：在 `extensions/lceda/` 目录执行：

```bash
npm install
npm run build
```

- 构建链：`compile`（esbuild 产 `dist/index.js`）→ `panel`（`scripts/build-panel.mjs` 把面板 bundle **内联**进 `iframe/doctor.html`）→ `packaged`（打包 `.eext`）。
- 产物：`build/dist/eprj3-doctor_v0.2.3.eext`（首次 build 会自动生成并回填 32 位 `uuid`，此后保持不变）。
- 退出码须为 0，且 `build/dist/<name>_v<version>.eext` 存在。

![构建产物 dist 目录](evidence/screenshots/09-dist-folder.png)

### 步骤 2 · 客户端导入扩展

1. 打开嘉立创EDA专业版客户端。
2. 顶部菜单 **高级 → 扩展管理器**（V2 旧版为 **设置 → 扩展 → 扩展管理器**）。
3. 点 **导入**，在弹窗中选择步骤 1 的 `.eext` 文件。

![高级菜单](evidence/screenshots/02-advanced-menu.png)
![扩展管理器](evidence/screenshots/03-extension-manager.png)
![导入对话框](evidence/screenshots/04-import-dialog.png)
![导入完成](evidence/screenshots/08-import-final.png)

### 步骤 3 · 在「已安装」中启用

- 切到 **已安装** 标签，确认 `EPRJ3 Doctor · 工程体检与验收` 出现且**启用状态为开**。
- 点扩展可进入设置（启用状态 / 权限）。

![已安装标签](evidence/screenshots/11-installed-tab.png)
![扩展设置](evidence/screenshots/12-extension-settings.png)

### 步骤 4 ·（可选）开启「外部交互」权限

- **基础检查不需要此权限**：v0.2.3 的物料判定使用**包内冻结快照**（C23186 / C23189 / C25804），不联网。
- **仅当**你要让扩展与**本地 Doctor 伴随服务**（localhost HTTP / WebSocket）通信时，才在扩展设置里开启 **外部交互** 权限，且目标服务须配置 **CORS**（回 `Access-Control-Allow-Origin`）。
- 未开启权限时，`sys_ClientUrl.request` / `sys_WebSocket.register` 会**始终 `throw Error`**（官方 API 明文）。

![设置开关](evidence/screenshots/23-settings-toggles.png)

### 步骤 5 · 打开工程并激活 PCB，运行检查

1. 打开一个工程，**激活 PCB 文档**（标签页切到 PCB）。
2. 顶部菜单 **高级 → EPRJ3 Doctor → 检查当前PCB**（若勾选了顶部显示，则直接在顶部 **EPRJ3 Doctor** 菜单下）。
   - 其他入口：**检查当前工程**（遍历各 Board，板级隔离）、**审查当前器件**（先在 PCB 选中器件）、**物料一致性检查**。
3. 扩展读取工程 / 器件 → 运行确定性检查 → 弹出**中文结果面板**，并 toast 汇总「错误 N · 警告 N · 待核实 N」。

![PCB 高级菜单](evidence/screenshots/21-pcb-advanced-menu.png)
![EPRJ3 Doctor 子菜单](evidence/screenshots/29-doctor-submenu.png)
![检查面板](evidence/screenshots/33-check-panel.png)

### 步骤 6 · 在面板中点击定位器件

- 面板列出每条问题（规则 / 严重度 / 消息 / 证据 / 建议）。点击某条问题 → 在原生 PCB 编辑器中**选择该器件 + 缩放 + 叠加临时红色圆圈标记**。
- **只读**：定位仅视图操作，**不修改工程**。
- 清除：菜单 **EPRJ3 Doctor → 清除定位标记**（移除临时标记与选择）。

![内联结果面板](evidence/screenshots/48-panel-inline.png)
![R1 物料不一致错误](evidence/screenshots/49-r1-error.png)
![点击定位后](evidence/screenshots/50-locate-after.png)
![画布已定位到器件](evidence/screenshots/51-canvas-located.png)

---

## 2. 一次完整示例（旗舰物料检查）

以演示工程 `typec-breath-led` 为例（源自 easyeda/agent-eda-flow，MIT）：

1. 打开工程、激活 PCB。
2. **高级 → EPRJ3 Doctor → 检查当前PCB**。
3. 面板中可见 `R1` 的 **MATERIAL 错误**：工程制造商型号写 `0603WAF5101T5E`（实为 C23186 的型号），但供应商编号 `C23189` 官方对应 `0603WAF5601T5E`（5.6kΩ）→ 采购身份三方不一致。
4. 点击该条 → 画布定位到 R1（红色圆圈）。
5. 建议：核对真实物料，统一设计值 / 制造商型号 / 供应商编号，或更换正确物料。**扩展不自动替换物料**。

> 物料权威范围：仅 C23186 / C23189 / C25804 三条贴片电阻有冻结快照（哈希 `2851957c…`）；其余编号返回「待核实」，不猜测电气参数。**一致 ≠ 已核实**。

---

## 3. 常见问题（FAQ）

### Q1. 导入后菜单不出现 / 不刷新？
- **重导入**：在扩展管理器重新导入 `.eext`（覆盖旧版本），或先禁用再启用。
- **窗口重载**：重载编辑器窗口（或重启客户端）让 `headerMenus` 重新注册。实测重导入后菜单恢复（截图 `evidence/screenshots/40-reimport2.png`、`41-menu-after-reimport.png`）。
- 确认在**正确的文档上下文**：检查类菜单在 **PCB** 上下文才完整；原理图 / 首页上下文只有「打开结果面板 / 运行环境探针 / 关于与帮助」。
- 菜单可能在 **高级** 下而非顶部（取决于是否勾选顶部显示）。

### Q2. 结果面板空白 / 脚本不执行？
- **根因**：`sys_IFrame.openIFrame` 的安全资源规则**不加载外部 `<script src>`**。源模板 `iframe/doctor.template.html` 用 `<script src="panel.js">`，直接加载会空白。
- **解决（已在构建中处理）**：`npm run build` 的 `panel` 步骤（`scripts/build-panel.mjs`）把面板入口 bundle **单文件内联**进 `iframe/doctor.html`（`<script>…</script>`，无 src）。**务必用 `npm run build` 产出的正式包**，不要直接打包未内联的模板。
- 面板自包含（自带 `eda`，直接采集 + 检查 + 渲染 + 定位），不依赖外部资源。

### Q3. 提示「外部交互」相关错误 / 请求 throw？
- 官方 API 明文：未启用扩展的 **外部交互** 权限时，`sys_ClientUrl.request` 与 `sys_WebSocket.register` **始终 `throw Error`**。
- 到扩展管理器 → 点扩展 → 设置 → 开启 **外部交互**。
- 目标本地服务须配 **CORS**（`Access-Control-Allow-Origin`），否则接口始终返回错误。
- **注意**：v0.2.3 基础检查**不联网**，无需此权限；只有启用本地伴随服务才需要。

### Q4. 点检查弹「请先打开并激活一个 PCB 文档」？
- 检查当前 PCB / 审查当前器件 / 物料一致性检查要求激活文档类型为 PCB（`doc.type === 3`）。先把标签页切到 PCB 再运行。
- 「检查当前工程」会遍历各 Board 的 PCB；无 PCB / 打开失败 / 读取失败的板会在面板「未覆盖」中**显式披露**。

### Q5. 很多器件显示「待核实」？
- 正常。物料权威判定仅覆盖 RC3 冻结快照内的 3 条贴片电阻（C23186 / C23189 / C25804）；其余编号无权威记录 → `inconclusive`（info，待核实），**不当作通过，也不猜测电气参数**。
- 缺立创 C 号的器件归 **W002 警告**（尊重 Add into BOM）。

### Q6. 定位后画布上的红圈 / 选择残留？
- 菜单 **EPRJ3 Doctor → 清除定位标记**（`removeIndicatorMarkers` + `clearSelected`）。临时标记本就是视图层，不写入工程。

### Q7. 客户端版本与 engines 声明（^3.2.0）？
- 扩展声明 `engines.eda: ^3.2.0`（SDK 默认）。实测桌面客户端 **V4.1.123** 导入与运行**均通过**（客户端导入未因 engines 拒绝）。
- 广场详情页「适用EDA版本」展示口径与安装时是否强校验**官方未公开**；以上传后实际显示为准。若遇版本提示，核对客户端版本与扩展发布版本配置。

### Q8. 这会改我的工程吗？安全吗？
- **不会**。核心纪律：只读检查，不修改工程；定位仅选择 / 缩放 / 临时标记（视图操作）；物料不自动替换。
- 扩展运行于编辑器主线程沙盒，DOM / 外部请求 / 本地文件受官方限制，须走 `sys_*` 官方接口。
- 第三方开源（MIT），非官方产品；**不替代投板前完整官方 DRC**（原理图悬空引脚几何 / 铜边间距 / 丝印压焊盘 / 板框 / 两侧位号一致等未覆盖，已显式披露）。

---

## 4. 卸载 / 复位

- 扩展管理器 → 已安装 → 点扩展 → 禁用或卸载。
- 清除视图残留：**清除定位标记**。
- 扩展不写入工程文件，卸载后工程无残留改动。

---

## 5. 构建细节（开发者向，普通用户可跳过）

```bash
# 在 extensions/lceda/ 下
npm install          # Node ≥20.17.0
npm run build        # = compile + panel + packaged
# 产物: build/dist/eprj3-doctor_v<version>.eext
```

| 子步骤 | 命令 | 作用 |
|---|---|---|
| compile | `rimraf ./dist/ && ts-node ./config/esbuild.prod.ts` | 产 `dist/index.js`（entry） |
| panel | `node ./scripts/build-panel.mjs` | 把 `src/panel-entry.ts` bundle **内联**进 `iframe/doctor.html`（替换模板的 `<script src="panel.js">` 标记） |
| packaged | `ts-node ./build/packaged.ts` | 按 `.edaignore` 打包 `.eext`，回填 uuid |

- `.edaignore` 排除：`/docs/`、`/src/`、`/build/`、`/scripts/`、`/tests/`、`package.json`、多语言 README、`iframe/doctor.template.html`、`iframe/panel.js` 等。
- **进包**：`extension.json`、根 `README.md`/`CHANGELOG.md`/`LICENSE`、`images/`、`iframe/doctor.html`（内联后）、`dist/`、`locales/`。
- 开发联调可用 `npm run build:dev` / `npm run debug`（dev 包）；**上架须用正式包**（`npm run build`）。

---

## 6. 反馈与来源

- 仓库：https://github.com/naixi000777/eprj3-doctor
- Issues：https://github.com/naixi000777/eprj3-doctor/issues
- 参赛话题：`#嘉立创EDA AI生态热身赛`
- 许可：扩展代码 MIT；构建模板 easyeda-api-sdk（Apache-2.0）；演示工程 agent-eda-flow（MIT, Jeason Liu）；物料快照来源立创商城官方产品页（C23186 / C23189 / C25804，哈希 `2851957c…`）。

> 上架合规与材料清单见同目录 `MARKETPLACE_LISTING.md`；版本历史见 `CHANGELOG.md`。
