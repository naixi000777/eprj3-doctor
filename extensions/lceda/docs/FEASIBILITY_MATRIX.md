# 嘉立创EDA专业版原生扩展 —— 官方 API 可行性矩阵

> 项目：EPRJ3 Doctor · 工程体检与验收（`extensions/lceda`，分支 `eda-extension`，基于正式 rc3 `0270307`）
> 客户端：**嘉立创EDA专业版 V4.1.123**（`4.1.123.e61f456f`，安装于 `<EDA_INSTALL_DIR>`，半离线模式）
> 测试环境：Windows 2560×1440；Node v24.19.0；Python 3.11.9；官方 `easyeda-api-sdk` v1.6.32 + `@jlceda/pro-api-types` 0.4.30
> 方法：官方文档 + 安装版 CLI `doc api` 签名 + **真实客户端运行时调用** + 真实 GUI 菜单/面板/定位截图。
> 状态口径：SUPPORTED（真实运行验证）/ PARTIAL（部分验证或有条件）/ UNSUPPORTED / INCONCLUSIVE / NOT_TESTED。
> **静态编译、mock 测试、真实客户端运行、市场上架审核通过严格分列。**

## 探针 1：原生插件创建与加载

| 项 | 内容 |
|---|---|
| 能力 | 官方模板 / 入口生命周期 / extension.json / 菜单注册 / 构建 / 打包 / 本地导入 / 真实加载 |
| 官方来源 | [如何开始](https://prodocs.lceda.cn/cn/api/guide/how-to-start.html)、[扩展配置文件](https://prodocs.lceda.cn/cn/api/guide/extension-json.html)、[easyeda-api-sdk](https://github.com/easyeda/easyeda-api-sdk)、[For-AI 初始化](https://prodocs.lceda.cn/docs/how-to-start-for-ai.md) |
| 客户端版本 | V4.1.123 |
| 环境 | 本机真实客户端 + 官方 SDK 构建管线 |
| 实际输入 | `npm install && npm run build`；`extension.json`（name=eprj3-doctor, uuid=e62f251f…, headerMenus home/sch/pcb, activationEvents.onStartupFinished）；GUI「高级→扩展管理器→导入」选 `.eext` |
| 返回结果 | 构建产物 `build/dist/eprj3-doctor_v0.2.3.eext`（57KB，esbuild IIFE `edaEsbuildExportName` + jszip）；客户端 toast「扩展 EPRJ3 Doctor · 工程体检与验收 v0.1.0 导入成功!」；`functions` 列出扩展 isEnable=true；高级菜单出现 EPRJ3 Doctor 子菜单（8 项）；点击「运行环境探针」弹出真实运行信息 |
| 证据 | `docs/evidence/screenshots/10-imported.png`、`11-installed-tab.png`、`38-submenu-8items.png`、`31-probe-result.png`；`build/dist/*.eext` |
| 已知限制 | ① `activationEvents:{}` 时扩展不激活、菜单不渲染——须 `onStartupFinished`；② 重导入后菜单才刷新（旧窗口缓存旧菜单）；③ 导入是 GUI 步骤（本任务用坐标自动化完成，等价用户手动）；④ CLI `invoke` 不能直接调扩展菜单函数（需要 --code） |
| 状态 | **SUPPORTED** |

## 探针 2：获取当前工程和对象

| 项 | 内容 |
|---|---|
| 能力 | 工程 UUID/名称、Board/文档身份、激活 PCB/原理图、器件集合、位号/型号/Value/封装/立创编号/制造商型号/焊盘网络/坐标/primitive ID、未保存修改 |
| 官方来源 | `doc api`：DMT_Project.getCurrentProjectInfo、DMT_Board.getCurrentBoardInfo/getAllBoardsInfo、DMT_SelectControl.getCurrentDocumentInfo、PCB_PrimitiveComponent.getAll/get/getAllPropertyNames/getAllPinsByPrimitiveId（签名存 `docs/evidence/api/`） |
| 客户端版本 | V4.1.123 |
| 环境 | 自有 headless 会话（good-board / flagship-api 副本）+ 真实可见窗口 |
| 实际输入 | `invoke --code-file scripts/probes/probe2.js`；`probe_flagship.js`；`build_flagship_api.js` |
| 返回结果 | 工程 uuid=fc4e7c20…/friendlyName=eprj3-example；Board1(pcb=31fcc6617aca97ff, sch=e29c1d7709c34a2e)；documentType=3(PCB)/tabId；12 器件全字段：designator、name(={Value})、otherProperty.Value、manufacturer、manufacturerId、supplier=LCSC、supplierId(C号)、footprint{uuid,name}、x/y(mil)、layer、addIntoBom、pads 数、primitiveId；属性名集合含 Value/LCSC Part Name/Supplier Footprint 等 |
| 证据 | `docs/evidence/probe2-good-board.json`、`probe-flagship-fields.json`、`build-flagship-api.json` |
| 已知限制 | ① **未保存修改无直接 API**（IDMT_ProjectItem 有 lastModifiedAt，但无 dirty 标志；需事件/时间戳缓解）；② typec-breath-led fixture 的实例 ATTR 用简化 schema（showKey/showValue），**官方 API 读不到 Value/Supplier/Manufacturer**——仅 RC3 离线解析器可读；旗舰演示须用 API 原生写入的工程（setAttribute/setState_* 已验证可用）；③ getAll 需 PCB 文档已打开激活 |
| 状态 | **SUPPORTED**（未保存状态子项 PARTIAL） |

## 探针 3：问题定位

| 项 | 内容 |
|---|---|
| 能力 | 选择器件 / 多对象选择 / 定位缩放 / 视口中心 / 高亮器件 / 高亮网络 / 切换原理图PCB / 清除临时标记 |
| 官方来源 | `doc api`：PCB_SelectControl.doSelectPrimitives/doCrossProbeSelectByObject/clearSelected/getAllSelectedPrimitives_PrimitiveId、DMT_EditorControl.zoomTo/zoomToRegion/generateIndicatorMarkers/removeIndicatorMarkers、PCB_Document.navigateToCoordinates |
| 客户端版本 | V4.1.123 |
| 环境 | 自有 headless + 真实可见窗口 |
| 实际输入 | probe2.js（select/zoom/markers/clear/crossProbe）；面板「定位」按钮（R1） |
| 返回结果 | doSelectPrimitives→true 且 selectedIds 含目标；zoomTo→视口 bounds；generateIndicatorMarkers→true；getCurrentRenderedAreaImage→Blob(image/png,20010B)；removeIndicatorMarkers/clearSelected→true；doCrossProbeSelectByObject(位号)→true。**真实 GUI：面板点 R1 定位→编辑器选中 R1（属性面板显示 0603WAF5101/C23189/10kΩ）+ 画布缩放到 R1** |
| 证据 | `docs/evidence/probe2-good-board.json`、`screenshots/50-locate-after.png`、`51-canvas-located.png` |
| 已知限制 | 指示标记为临时视图叠加（不修改工程，符合只读纪律）；高亮网络可用 doCrossProbeSelectByObject(nets) 但 MVP 未单独暴露 |
| 状态 | **SUPPORTED** |

## 探针 4：原生结果面板

| 项 | 内容 |
|---|---|
| 能力 | 官方对话框 / 面板与 iframe / 消息条 / 自定义 HTML / 列表按钮交互 / 点击回调插件逻辑 / 嵌入 Studio |
| 官方来源 | [内联框架支持](https://prodocs.lceda.cn/cn/api/guide/inline-frame.html)、`doc api`：SYS_IFrame.openIFrame/close/hide/show/modify、SYS_Dialog.showInformationMessage/createDesignPortal、SYS_Message.showToastMessage、SYS_MessageBus |
| 客户端版本 | V4.1.123 |
| 环境 | 真实可见窗口 iframe 面板 |
| 实际输入 | `sys_IFrame.openIFrame('/iframe/doctor.html',820,680,id,{title,minimizeButton,maximizeButton})`；面板内联 bundle（panel-entry.ts） |
| 返回结果 | 中文面板真实渲染：汇总（1错误/0警告/9待核实/12器件）、覆盖范围披露、规则分组、位号检索、严重度滤镜、证据 JSON、建议、**定位按钮回调扩展逻辑成功**；深浅主题；第三方声明 |
| 证据 | `screenshots/48-panel-inline.png`、`49-r1-error.png`、`50-locate-after.png` |
| 已知限制 | ① **iframe 不加载外部 `<script src>`/递归资源**（安全资源规则）→ 必须单文件内联 bundle；② `sys_Storage` 大数据跨上下文桥接不可靠 → 改为面板自带 eda 自采集；③ iframe 内 `eda` 直接可用（非 window.parent）；④ createDesignPortal（组件化弹窗）为另一可选路径，MVP 未用；⑤ 嵌入 Studio：Studio 无 XFO/CSP 可嵌，但其 API 无 CORS，跨源 fetch 被拦（需同源交互或代理） |
| 状态 | **SUPPORTED** |

## 探针 5：本地伴随应用通信

| 项 | 内容 |
|---|---|
| 能力 | localhost HTTP / 官方网络请求 / WebSocket / 用户主动文件交换 / 本地文件读取 / .eprj3 本地路径 / 云端工程导出 / 只读交换与版本校验 |
| 官方来源 | `doc api`：SYS_ClientUrl.request（官方示例即 http://localhost:49620/health）、SYS_WebSocket.register/send/close、SYS_FileSystem.*；[Run API Gateway 官方扩展](https://jlc-ext.com/item/oshwhub/run-api-gateway)（本地桥接架构已上架，7038 安装） |
| 客户端版本 | V4.1.123 |
| 环境 | 本地 CORS 探针服务 127.0.0.1:8799 + CLI invoke（eda 内置扩展，外部交互权限=true） |
| 实际输入 | `sys_ClientUrl.request('http://127.0.0.1:8799/health','GET')` |
| 返回结果 | **status=200，body={"ok":true,"service":"eprj3-doctor-companion","protocol":"eprj3-doctor.companion/v1",…}** —— localhost+CORS 运行时打通 |
| 证据 | `docs/evidence/probe5-localhost.json`、`scripts/companion_probe_server.py` |
| 已知限制 | ① 需用户在扩展管理器开启本扩展「外部交互」权限（运行时授权制，extension.json 无权限声明字段；未开则 request 始终 throw）；② 目标服务必须配 CORS；③ WS 同 ID 活跃连接时 register 不应用新参数，reload 须换新 ID；④ 文件读写多 BETA；⑤ .eprj3 本地路径可经 getProjectsPaths/工程信息获取，云端工程需显式导出；⑥ 不得绕过官方权限 |
| 状态 | **SUPPORTED**（本扩展权限授予为待用户操作步骤） |

## 探针 6：扩展广场上架

| 项 | 内容 |
|---|---|
| 能力 | 开发者身份 / 免费开源发布 / 实名 / 材料 / 审核 / 外部伴随应用 / localhost / 文件交换 / 权限声明 / 图标截图 / 安装量评价 / 版本兼容 |
| 官方来源 | [扩展广场](https://prodocs.lceda.cn/cn/api/guide/extensions-marketplace.html)、[扩展的获取和使用](https://prodocs.lceda.cn/cn/api/user-guide/using-extension.html)、jlc-ext.com、[项目授权许可协议](https://oshwhub.com/page/license-agreement)、[比赛页](https://oshwhub.com/activities/ai-hardware-tool-ecosystem) |
| 客户端版本 | V4.1.123（广场为 Web） |
| 环境 | 公开网页研究（未登录/未提交） |
| 实际输入 | 抓取官方指南/广场/比赛页/社区实证 |
| 返回结果 | 发布需嘉立创账号（手机号实名，用户协议§8），无企业认证要求；免费开源可发布（MIT 支持）；入口 jlc-ext.com 扩展管理→扩展上传 .eext；8 条硬性要求；自动进审核（时长未公布，社区实证慢）；**localhost 伴随通信明确允许且有官方背书**；权限运行时授权；公开安装量/五星评分/评论/历史版本；engines.eda 显示适用版本；比赛提交截止 2027-02-12，广场上架非强制（加分） |
| 证据 | `docs/research/probe6-marketplace.md` + `_sources/` |
| 已知限制 | 审核 SLA/是否人工/驳回清单/上传表单细节未公开；本任务**只研究准备，未提交审核** |
| 状态 | **PARTIAL**（规则已核实，上架动作 NOT_TESTED/待用户） |

## 汇总

| 探针 | 状态 | 决策意义 |
|---|---|---|
| 1 原生插件 | SUPPORTED | 入口与加载成立 |
| 2 工程读取 | SUPPORTED | 真实数据可得 |
| 3 问题定位 | SUPPORTED | 原生联动成立 |
| 4 原生面板 | SUPPORTED | 中文结果交互成立 |
| 5 本地通信 | SUPPORTED | Doctor 核心联动成立（需授权） |
| 6 上架 | PARTIAL | 发布路径明确，待用户提交 |

**结论：A 级（完整原生联动）成立。** 详见 [DECISION_GATE.md](DECISION_GATE.md)。