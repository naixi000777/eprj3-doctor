# EPRJ3 Doctor 嘉立创EDA原生扩展 · 安装与使用指南（统一仓库视角）

> **状态（发布回填）：** 本页安装/验证正文主要保留历史 **v0.3.1** 旧包口径，不是 v0.3.2 完整新安装指南；旧项目方验收不免除已知缺陷，旧 `.eext` 未内嵌 Apache 全文。**v0.3.2 已随 v0.2.0 unsigned Pre-release 发布**（Release 附件 69,382 B，SHA256 `f0fa7dc0…bb1c38` / API digest），包内含 `LICENSES/Apache-2.0.txt` 上游原文10,882 B与第三方声明、三处版本0.3.2。洁净 HEAD `caa6932` 重跑 npm ci/verify exit0并重建本地 ignored 包为新字节 `4c6a8594…debd49bc`（同大小；JSZip时间戳非确定性，本地新字节不是上传附件，旧本地 f0fa 文件被覆盖）。**真实 EDA 客户端 v0.3.2 未复验、扩展广场上架未由本仓库宣称**，不把原 v0.3.1 历史记录当 v0.3.2 实测；其他许可开放项仍见当前状态。许可：扩展自有代码 MIT，模板 Apache-2.0；**第三方开源工具，非嘉立创官方产品**。
> 扩展源码位于 [`extensions/lceda/`](../../../extensions/lceda/)；扩展内的历史工程文档是冻结记录，本页是公开发行入口。
> 验证基线：嘉立创EDA专业版桌面客户端 **V4.1.123**（`4.1.123.e61f456f`）。

---

## 0. 适用环境

| 项 | 要求 / 实测 |
|---|---|
| 客户端 | 嘉立创EDA专业版 **V3** 桌面客户端；实测 **V4.1.123** 通过 |
| 扩展 engines | `>=3.2.0`（`extension.json`）；实测 V4.1.123 导入与运行均通过 |
| 构建（仅自行打包时） | Node **≥20.17.0**（实测 v24.19.0）；`npm install` + `npm run build` |
| 权限 | 基础检查**无需联网**（物料判定用包内冻结快照）；仅启用本地 Doctor 伴随服务时才需「外部交互」权限 |
| 工程 | 需打开一个工程并**激活 PCB 文档**（检查当前 PCB / 审查器件 / 物料检查均要求 PCB 上下文） |

---

## 1. 获取安装包

普通用户二选一：**`competition-rc1` 的 Release 附件**（推荐）或**本地自行构建**。

**方式 A（推荐，普通用户）· Release 附件**：`eprj3-doctor_v0.3.1.eext`
- 状态：**已作为 GitHub Pre-release `competition-rc1` 的附件公开发布**；直接下载 [eprj3-doctor_v0.3.1.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/eprj3-doctor_v0.3.1.eext)。
- SHA256：`762A535FDF5627D1EE16184504091306C66EFF1F6874424873AF91B299165F39`（用于校验下载完整性）。
- 该项目方历史记录称旧 v0.3.1 包有真实客户端 V4.1.123 验证记录；不是本次重验或 v0.3.2 客户端认证。旧包未内嵌 Apache 全文；**v0.3.2 已随 v0.2.0 unsigned Pre-release 对外发布并内嵌原文/声明**（Release 附件 SHA `f0fa7dc0…bb1c38`；洁净 HEAD 重建本地新字节 `4c6a8594…debd49bc` 非上传资产）；真实 EDA 客户端 v0.3.2 复验仍未执行，扩展广场上架状态以平台实际页面为准、本仓库未宣称。

**方式 B（自行构建）**：在仓库根目录执行：

```bash
cd extensions/lceda
npm install        # 首次需联网安装依赖
npm run build      # = compile + panel + packaged
```

- 构建链：`compile`（esbuild 产 `dist/index.js`）→ `panel`（`scripts/build-panel.mjs` 把面板 bundle **内联**进 `iframe/doctor.html`）→ `packaged`（按 `.edaignore` 打包 `.eext`）。
- 产物：`extensions/lceda/build/dist/eprj3-doctor_v0.3.1.eext`。
- 退出码须为 0，且产物存在。打包脚本会**自动创建 `build/dist/` 目录**（fresh clone 无需预建）。
- 独立重建验证按源码形态和比较单位分别记录：
  - **发行源码 ZIP／原始字节公开目录**重建：14 个 ZIP entry 集合一致，**14/14 entry 内容字节一致**。
  - **Git LF 检出/还原目录**重建：14 个 entry 集合一致，**9/14 entry 字节一致**；另外 5 个仅 CRLF→LF 换行差异，规范化后内容一致：`.sdk-manifest.json`、`locales/en.json`、`locales/zh-Hans.json`、`locales/extensionJson/en.json`、`locales/extensionJson/zh-Hans.json`。
  - 比较单位是**逐 entry 内容哈希**，不是 ZIP 容器哈希。重建包的 ZIP 容器 SHA256 会因 entry 时间戳等元数据不同而与冻结 `.eext` 不同，属正常现象；冻结 `.eext` 自身 SHA256 保持 `762a535f…` 未改。

> Windows 注意：`npm` 请用 `npm.cmd`（`npm.ps1` 可能被执行策略拦截）。若 `npm run build` 内层报 `'npm' is not recognized`，确认 Node 安装目录在 PATH 中。

---

## 2. 客户端导入扩展

1. 打开嘉立创EDA专业版客户端。
2. 顶部菜单 **高级 → 扩展管理器**（V2 旧版为 **设置 → 扩展 → 扩展管理器**）。
3. 点 **导入**，在弹窗中选择 `.eext` 文件。
4. 切到 **已安装** 标签，确认 `EPRJ3 Doctor · 工程体检与验收` 出现且**启用状态为开**。

参考截图（公开精选，位于本目录 [`evidence/screenshots/`](evidence/)）：

![高级菜单](evidence/screenshots/02-advanced-menu.png)
![扩展管理器](evidence/screenshots/03-extension-manager.png)
![导入对话框](evidence/screenshots/59-import-031-dialog.png)
![已安装标签](evidence/screenshots/11-installed-tab.png)

---

## 3. （可选）开启「外部交互」权限

- **基础检查不需要此权限**：v0.3.1 物料判定使用**包内冻结快照**（C23186 / C23189 / C25804），不联网。
- **仅当**要让扩展与**本地 Doctor 伴随服务**（localhost HTTP / WebSocket）通信时，才在扩展设置里开启 **外部交互** 权限，且目标服务须配置 **CORS**。
- 未开启权限时，`sys_ClientUrl.request` / `sys_WebSocket.register` 会**始终 throw**（官方 API 明文）。
- **当前正式扩展未内置伴随服务联动**；`companion/` 仅为原型（见 [能力边界](CAPABILITY_BOUNDARY.md)）。

---

## 4. 打开工程并激活 PCB，运行检查

1. 打开一个工程，**激活 PCB 文档**（标签页切到 PCB）。
2. 顶部菜单 **高级 → EPRJ3 Doctor**（若勾选顶部显示，则直接在顶部 **EPRJ3 Doctor** 菜单下）：
   - **检查当前工程**：遍历各 Board 的 PCB，板级隔离；失败板显式披露。
   - **检查当前PCB**：当前激活 PCB 的确定性检查 + 物料一致性。
   - **审查当前器件**：先在 PCB 选中器件，仅物料审查。
   - **物料一致性检查**：全部器件的物料身份一致性。
   - **打开结果面板** / **清除定位标记** / **运行环境探针** / **关于与帮助**。
3. 扩展读取工程 / 器件 → 运行确定性检查 → 弹出**中文结果面板**，并 toast 汇总「错误 N · 警告 N · 待核实 N」。

![EPRJ3 Doctor 子菜单](evidence/screenshots/38-submenu-8items.png)
![检查面板](evidence/screenshots/48-panel-inline.png)

---

## 5. 在面板中点击定位器件

- 面板列出每条问题（规则 / 严重度 / 消息 / 证据 / 建议）。点击「定位」→ 在原生 PCB 编辑器中**选择该器件 + 缩放 + 叠加临时红色圆圈标记**。
- **身份核验**：定位前核对工程 UUID、目标板、回读实际位号；跨板先切板并确认当前文档；身份不符 / 选中集不含目标 / 工程切换 → 明确提示刷新，**不宣称定位成功**。
- **只读**：定位仅视图操作，**不修改工程**。
- 清除：菜单 **EPRJ3 Doctor → 清除定位标记**。

![R1 物料不一致错误](evidence/screenshots/49-r1-error.png)
![点击定位后](evidence/screenshots/60-locate-031-readback.png)

---

## 6. 一次完整示例（旗舰物料检查）

以演示工程 `flagship-api`（R1 设计值 10kΩ / 制造商型号 0603WAF5101T5E / 供应商编号 C23189）为例：

1. 打开工程、激活 PCB。
2. **高级 → EPRJ3 Doctor → 检查当前PCB**。
3. 面板中可见 `R1` 的 **MATERIAL 错误**：供应商 C23189 官方对应 `0603WAF5601T5E`（5.6kΩ），工程制造商型号 `0603WAF5101T5E` 官方对应 C23186（5.1kΩ）→ 采购身份三方不一致。
4. 点击该条 → 画布定位到 R1（红色圆圈，回读核验一致）。
5. 建议：核对真实物料，统一设计值 / 制造商型号 / 供应商编号，或更换正确物料。**扩展不自动替换物料**。

> 物料权威范围：仅 C23186 / C23189 / C25804 三条贴片电阻有冻结快照（内容哈希 `2851957c…`）；其余编号返回「待核实」，不猜测电气参数。**一致 ≠ 已核实**。

---

## 7. 常见问题（FAQ）

**Q1. 导入后菜单不出现 / 不刷新？** 重导入 `.eext`（覆盖旧版本）或先禁用再启用；必要时重载编辑器窗口。检查类菜单在 **PCB** 上下文才完整；原理图 / 首页上下文只有「打开结果面板 / 运行环境探针 / 关于与帮助」。菜单可能在 **高级** 下而非顶部。

**Q2. 结果面板空白 / 脚本不执行？** `sys_IFrame.openIFrame` 安全资源规则**不加载外部 `<script src>`**。务必用 `npm run build` 产出的正式包（`panel` 步骤已把面板 bundle 单文件内联进 `iframe/doctor.html`），不要直接打包未内联的模板。

**Q3. 提示「外部交互」相关错误？** 未开启权限时 `sys_ClientUrl.request` / `sys_WebSocket.register` 始终 throw；到扩展设置开启 **外部交互**，目标服务须配 CORS。v0.3.1 基础检查不联网，无需此权限。

**Q4. 弹「请先打开并激活一个 PCB 文档」？** 检查当前 PCB / 审查器件 / 物料检查要求激活文档类型为 PCB。先切到 PCB 标签页。「检查当前工程」会遍历各 Board；无 PCB / 打开失败 / 读取失败的板在面板「未覆盖」中显式披露。

**Q5. 很多器件显示「待核实」？** 正常。物料权威判定仅覆盖冻结快照内 3 条贴片电阻；其余编号无权威记录 → `inconclusive`（info，待核实），不当作通过，也不猜测电气参数。缺立创 C 号的器件归 **W002 警告**（尊重 Add into BOM）。

**Q6. 定位后红圈 / 选择残留？** 菜单 **清除定位标记**（`removeIndicatorMarkers` + `clearSelected`）。临时标记为视图层，不写入工程。

**Q7. 这会改我的工程吗？** 不会。只读检查；定位仅选择 / 缩放 / 临时标记；物料不自动替换。**不替代投板前完整官方 DRC**（见 [已知局限](KNOWN_LIMITATIONS.md)）。

---

## 8. 卸载 / 复位

- 扩展管理器 → 已安装 → 点扩展 → 禁用或卸载。
- 清除视图残留：**清除定位标记**。
- 扩展不写入工程文件，卸载后工程无残留改动。

---

## 9. 相关文档

- [能力边界说明](CAPABILITY_BOUNDARY.md)
- [已知局限](KNOWN_LIMITATIONS.md)
- [已验收行为核对表](VERIFIED_BEHAVIORS.md)
- [未来可靠性核心兼容性清单](COMPATIBILITY.md)
- 可靠性与版本关系：[版本关系](../product/VERSION_RELATIONS.md)
- 第三方许可与来源：[第三方许可审计](../../legal/THIRD_PARTY_LICENSES.md)
- 扩展许可传递（独立附件 / 扩展广场）：[许可传递说明](../../legal/EXTENSION_LICENSE_TRANSFER.md)
