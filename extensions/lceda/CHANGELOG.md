# 更新日志

> **扩展 `v0.3.7` 已正式上架[嘉立创 EDA 扩展广场](https://jlc-ext.com/item/naixi000777/eprj3-doctor)；扩展 `v0.4.1` 随主产品 `v1.1.1` GitHub Release 提供。** 各版均未做代码签名、其他 EDA 版本矩阵或独立第三方认证；自动测试基于受控适配器，实机验证限本机 Windows 嘉立创EDA专业版 V4.1.123（v0.3.4 未重做实机冒烟，沿用 v0.3.3 原包）。

## 0.4.1 (2026-12-27)
- **Monochrome Precision 双主题面板重构**：更新 `iframe/doctor.template.html` 并重编 `iframe/doctor.html`，统一浅色 Porcelain / 深色 Obsidian 双主题语义色，收束为 840px 单行顶栏，对齐模式切换与筛选条激活态、单行覆盖率摘要与底部提示区。
- **WCAG AA 浅色对比度修复**：将浅色模式 `--info-fg` 由 `#0369a1` 加深为 `#075985`（对比度 >7:1），消除信息徽章对比度不足问题。
- **版本同步**：同步 `extension.json`、`package.json`、`package-lock.json` 与契约测试至 `0.4.1`，配套主产品 `v1.1.1` 正式版。

## 0.4.0 (2026-12-25)
- **本地引擎直连桥（「直连本地引擎」）**：新增 `src/doctor/bridge.ts` 与面板顶部「直连本地引擎」折叠条，支持粘贴 `eprj3-doctor bridge --demo` 或 `eprj3-doctor bridge <工程目录>` 输出的 `http://127.0.0.1:<port>#<token>` 连接串，一键拉取完整 13 规则体检、声明式回归（`design-test-result/v1`）与 `Verified Fix` 结论，支持双视图切换、重新同步（`?refresh=1`）与 PCB 画布一键定位。
- **安全与降级边界**：前端严格限制仅允许 `127.0.0.1` / `localhost` 与 `http://` 协议；若未开启扩展「外部交互」权限或未启动本地桥，显式提示错误并引导使用免权限「导入离线报告 (JSON)」路径。
- **规则覆盖披露对齐（12 → 13）**：`PYTHON_RULE_IDS` 与 `RULES_NOT_RUN` 补列 `E008`（`physical_connectivity`），同步更新 `docs/KNOWN_LIMITATIONS.md`、契约/浏览器回归测试（25/25）并重编 `iframe/doctor.html`。

## 0.3.7 (2026-12-21)
- **Banner 背景适配**：修改 `scripts/make_assets.py` 中的 `make_banner()` 并重新生成 `images/banner.jpg`（`1280×540` 纯浅色 `#F4F8FC`），移除深色网格、logo 与文字，避免与扩展广场扩展名显示冲突。
- **版本同步**：同步 `extension.json`、`package.json`、`package-lock.json`、`README.md` 与契约测试至 `0.3.7`，运行时功能与 v0.3.5/v0.3.6 一致。

## 0.3.6 (2026-12-21)
- **扩展广场 README 演示素材**：在 `extensions/lceda/images/` 新增 `demo-flow.gif`（3 步闭环演示动图）与 `demo-import-regression.png`、`demo-locate-j1.png`、`demo-locate-coord.png`（基于 V4.1.123 实机脱敏截图），并在 `README.md` 顶部补充功能演示与使用步骤。
- **版本同步**：同步 `extension.json`、`package.json`、`package-lock.json` 与契约测试至 `0.3.6`，运行时功能与 v0.3.5 一致。

## 0.3.5（离线报告画布定位桥接 + 实机缩放视野校准）
- **离线 Doctor JSON 报告导入**：面板右上角新增「导入离线报告 (JSON)」，支持直接读取 `eprj3-doctor check/test/regression -f json` 生成的本地 JSON 报告（纯视图操作，不修改工程设计）。
- **真实报告 schema 适配**：兼容 `eprj3-doctor.design-test-result/v1` 的字符串 `target`（如 `"J1"` / `"U1"` / `"*"`）、`assertion` 字段、中文 `name` 描述与 `expected.net`，避免回归断言丢位号或标签。
- **双路径画布定位**：有匹配唯一位号时走器件选中 + 缩放 + 红圈指示标记并回读确认；无匹配位号但含 `x_mm`/`y_mm` 时自动按 `mm / 0.0254` 换算为 mil 缩放定位并绘制指示标记。
- **V4.1.123 缩放视野校准**：将 `locateComponent` 与 `locateExternalTarget` 中原本导致 V4.1.123 放大至 `30000%` 贴像素的 `scaleRatio=300` 校准为 `LOCATE_SCALE_RATIO = 20`，完整呈现目标器件、红圈与周边参考对象。
- **实机验证**：已在本机嘉立创EDA专业版 V4.1.123 完成 `.eext` 导入启用、原生 `#32770` 文件框读取 JSON、`J1` 选中回读（`selectedIds=["57492103ba51e62b"]`）、`E004` `(520, 760) mil` 坐标缩放与清除标记核验。

## 0.3.4（重打包：随主产品 0.4.0 构建，保留 v0.3.3 运行时）
- **版本与归档**：`package.json`、`extension.json`、`package-lock.json` 根版本同步为 0.3.4，输出 `build/dist/eprj3-doctor_v0.3.4.eext`；重新运行构建、回归、菜单、iframe、变异与关键 lint。实际哈希以 v0.3.4 证据页的公开下载读回为准。
- **功能范围**：M9 制造商首尾空白与 C10 henries/量纲及表达式空白的修复保留。没有新增编辑器检查规则；E007/E008 仅随主产品 Python 核心发布，不出现在本扩展的轻量子集内。

## 0.3.3（已发布：对齐当前 Python 核心的 M9/C10；Release `lceda-v0.3.3` id `486935481`）
- **M9 制造商首尾空白**：制造商型号存在性与相等比较改为 trim 后精确比较；`" 0603WAF1002T5E "` 不再误报供应商/制造商不一致；全空白仍 missing，内部空白仍不归一。
- **C10 henries 与量纲**：识别 ohm/ohms、farad/farads、henry/henries 词形单位并赋正确物理量纲；忽略电气表达式内部空白。`"10 henries"` 对 `"10H"` 判 equal。
- 新增5条针对性守卫，旧回归22项+新守卫共27/27；TS/Python 重跑33/33；发布归档解包后复跑菜单26/26、Chrome iframe 18/18、变异4/4、关键 lint exit0。Release 实际附件 `eprj3-doctor_v0.3.3.eext` 为 **70,781 B / SHA256 `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316`**，公开重新下载一致；发布源 CI `50141738398` 8/8 成功。原始结果见上述证据入口。
- **真实客户端限定冒烟**：本机嘉立创 EDA 专业版 V4.1.123 导入并启用 V0.3.3；在已有 `after-project` 原生工程运行检查当前工程，面板显示 12 器件、0 错误/0 警告/12 待核实、`INCONCLUSIVE`；点击 C1 定位后右侧选中数量 1、位号 C1 回读一致，属性值 180pF、供应商 LCSC、编号 C2176712。证据含四张真实窗口截图（未测 M9/C10 原生边界样本）。
- **版本边界**：v0.3.2 冻结附件 `f0fa…` 的自动对照仍是 31/33，且 v0.3.2 自身未做真实客户端复验。

## 0.3.2（已发布：移除假绿、统一报告交接、就绪核验与许可内嵌）
- 菜单与 iframe 共享同一份检查报告；修复 iframe 自行重算导致采购身份 warning 丢失，以及零 error 被显示为绿色通过的问题。
- 多板检查等待文档就绪并回读板 UUID；空选中/换板异常不冒充成功；读取失败、部分板失败、真实空板分别呈现，未完整检查不通过。
- 明确区分轻量规则子集与未覆盖规则，避免把编辑器内检查当作完整 DRC。
- 发布包内嵌 Apache-2.0 原文及第三方声明；新增/扩展真实 Chrome、菜单/核心和变异回归、关键 lint 门禁。当前可复核结果见 [v0.3.2 自动化证据](docs/evidence-v0.3.2/README.md)。
- 证据边界：公开附件 `f0fa7d…bb1c38` 的自动回归通过，但真实 EDA 客户端 **0.3.2 未复验**；TS 与当前 Python 核心一致性重跑为 **31/33**（M9、C10 已知不一致），不是历史 0.3.1 的 33/33。

## 0.3.1（历史：功能冻结·定位核验强化，当时版本的复验修复）
- 定位身份核验严格化：`(t.designator ?? '') !== actualDesignator` —— 检查后位号被清空也不得宣称「身份核验一致」。
- 定位选择核验严格化：`!selOk || !selectedIds?.includes(t.primitiveId)` —— 选择接口返回成功但实际选中集不含目标器件时不得显示定位成功。
- 补对应回归（位号清空→identity_mismatch、选中集不含目标→select_failed），并确认单板 R1 / 跨板 R606 定位保持正常。
- 保留 v0.3.0 证据（regression-p0-v0.3.0.json、probe-multiboard-locate-v0.3.0.json、截图 52–58）。

## 0.3.0（独立复验定向整改）
- **P0-1 采集状态机**：`collectPcbComponents` 返回 `{status: ok/empty/read_failed/not_ready, components, error}`，不再以空数组掩盖失败。面板/菜单区分读取失败、真实空板、未就绪、部分板失败；读取失败撤销旧结论与定位，不显示「无错误/已覆盖」；部分板失败显示「未完整检查」并保留已读板真实错误。
- **P0-2 多板定位身份核验**：每条问题携带 projectUuid+pcbUuid+器件 ID+板名；定位先核对工程、打开目标板、等待就绪、确认当前文档、回读实际 PCB UUID 与位号后再选择缩放；不可靠跨板跳转禁用非当前板定位并提示手动切板重查；工程/对象变更提示刷新。
- **P1 覆盖按模式生成**：物料/选中模式仅 MATERIAL，不再固定宣称四项全运行。
- **P1 物料分 reason 提示**：manufacturer_part_missing / value_uninterpretable / no_trusted_source_for_supplier 分别提示；旗舰 R1 补制造商型号 0603WAF5101T5E→5.1kΩ（C23186）可信反查证据；只呈现已证实字段，不过度断言三方都不同。

## 0.2.4
- 采集健壮性（验收发现）：`collectPcbComponents` 对无 PCB 激活时官方 getAll 抛 TypeError 做 try/catch 兜底 + 短重试（切换工程/打开文档首帧未就绪），失败返回空数组不崩溃。
- 许可统一为 MIT（根 LICENSE）；extension.json 声明 banner；engines.eda 放宽为 >=3.2.0；版本三处统一。

## 0.2.3
- 结果面板改为**单文件内联** bundle（iframe 安全资源规则不加载外部 `<script src>`），面板自带 eda 自采集+检查+渲染+定位。
- 面板增加模式切换（检查当前PCB/检查当前工程/物料一致性/审查选中器件）、错误可视化兜底。

## 0.2.2
- 面板入口错误可视化（诊断用）。

## 0.2.1
- TS 判定模块对齐 RC3 语义（7 项修正：量纲上下文、valueMatch/compareStatus、F/H/R 大小写、精确键不 strip、尾部单位词、normStatus/simpleStatus 空值语义），TS/Python 双端 33/33 一致。

## 0.2.0
- MVP：菜单（检查当前工程/检查当前PCB/审查当前器件/物料一致性检查/打开结果面板/清除定位标记/运行环境探针/关于与帮助）。
- 确定性检查 E002-PCB/W002/E003-PCB/物料采购身份一致性；中文 iframe 结果面板；点击定位（选择+缩放+临时标记）。
- 旗舰物料三方不一致案例（C23186/C23189/C25804 冻结快照）。

## 0.1.1
- 增加 activationEvents.onStartupFinished（修复菜单不渲染）；激活日志。

## 0.1.0
- 首个可导入探针版：官方 SDK 模板、extension.json、菜单注册、运行环境探针、关于。真实客户端 V4.1.123 导入成功。
