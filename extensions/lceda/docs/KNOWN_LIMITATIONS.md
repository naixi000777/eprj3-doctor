# 已知局限（诚实披露）

## 官方 API / 环境层面

1. **未保存修改无直接查询 API**：`IDMT_ProjectItem` 提供 `lastModifiedAt`，但无「dirty/未保存」标志。扩展报告绑定 `projectUuid` + 生成时间，切换工程/刷新即重算；无法把磁盘旧结果冒充编辑器当前未保存设计的检查结果。
2. **fixture ATTR schema 差异**：`typec-breath-led` 的实例属性记录用简化 schema（`showKey/showValue`，缺 `layerId/keyVisible`），官方 `pcb_PrimitiveComponent` API **读不到** 其 Value/Supplier Part/Manufacturer Part（仅 RC3 离线解析器可读）。因此旗舰演示工程改用**官方 API 原生写入**（`setState_SupplierId/setState_ManufacturerId/setAttribute('Value',…)` 已验证），保证字段可被扩展读取。
3. **getAll 需激活 PCB**：`pcb_PrimitiveComponent.getAll()` 仅在 PCB 文档打开激活时有效；纯原理图/无工程时返回 null，扩展优雅提示。
4. **iframe 安全资源规则**：`sys_IFrame` 不加载外部 `<script src>`/不递归解析关联资源 → 面板必须**单文件内联** bundle（构建脚本自动注入）。
5. **跨上下文大数据桥接不可靠**：`sys_Storage.setExtensionUserConfig` 大 JSON 在扩展↔iframe 间未稳定传递。菜单构建的报告采用**一次性交接尽力而为**；若交接失败、损坏或模式不匹配，iframe 回退到与菜单**同一共享构建源**（`src/doctor/inspect.ts`）重算，绝不另写一套 UI 算法，因此不会因桥接失败丢失 warning 或变假绿。
6. **菜单刷新时机**：`activationEvents:{}` 不激活、菜单不渲染；须 `onStartupFinished`。重导入后菜单才刷新（旧窗口缓存旧菜单），必要时重载窗口。
7. **外部交互权限运行时授权**：`sys_ClientUrl.request`/本地文件读写需用户在扩展管理器开启本扩展「外部交互」权限；未开则始终 throw。extension.json 无权限声明字段。
8. **CORS 必需**：本地伴随服务必须返回 `Access-Control-Allow-*`；RC3 Studio 自身无 CORS 头，跨源 fetch 被拦（需同源交互、扩展侧代理或给 Studio 加头——后者属 Python 侧改动，另行决策）。
9. **WS 注册坑**：同 ID 活跃连接时 `register` 不应用新参数，reload 后须换新唯一 ID。
10. **部分 API 为 BETA**：文件读写、选择控制、指示标记等标 beta；已在 4.1.123 真实调用验证可用，但跨版本不保证。
10a. **getAll 无 PCB 时抛错**：`pcb_PrimitiveComponent.getAll()` 在无激活 PCB 时抛 TypeError（非返回空）；采集层已 try/catch+短重试兜底为空数组。
10b. **request 连接失败包装为 500 Response**：`sys_ClientUrl.request` 连接失败不 throw 而返回 status=500 的 Response；接入伴随服务须查 `response.ok`，仅 try/catch 会漏判。
10c. **切换工程首帧未就绪**：openProject/openDocument 后首帧 getAll 可能抛错/未就绪；单板采集层短重试缓解。多板 `checkProject` 每板先 `openDocument` → `waitForDocumentReady(tabId, 30000)` → 回读当前 `doc.uuid === b.pcbUuid` → 才 `getAll`；超时、打开失败、身份不符均计入未覆盖板，报告结论为 INCONCLUSIVE/错误而非 0 错误。
10d. **openDocument 须用图页 uuid**：原理图容器 uuid 打开返回 null，须用 `schematic.page[].uuid`。

## 产品能力层面

11. **物料权威判定范围有限**：仅覆盖 RC3 冻结快照 3 条贴片电阻（C23186/C23189/C25804）。其余 C 号一律「待核实」（inconclusive），**不猜测电气参数**。一致 ≠ 已核实。
12. **检查覆盖裁剪（仅轻量子集）**：Python 核心共 11 个规则类别；扩展只实现其中 3 类轻量子集：E002-PCB（PCB 侧位号，非完整跨文档）、W002（扩展侧 BOM/LCSC 号）、E003-PCB（封装非空，非悬空引用校验），另含扩展自有采购身份规则 MATERIAL（不属于 Python 11 类）。未覆盖 8 类：E001 原理图悬空引脚、E004 走线宽度与电流、E005 原理图↔PCB 位号一致、E006 铜边间距、W001 丝印压焊盘、W003 板框缺失、W004 孔环不足、W005 测试点覆盖统计建议（均留给离线引擎/官方 DRC）。面板覆盖区明示“未覆盖 8 项 / 轻量已实现 3 项 = Python 11 条规则类别”，不再把 MATERIAL 混算进 Python 规则总数；MATERIAL 仅对 RC3 冻结快照内 3 个贴片电阻做权威判定，缺 supplierId 或 manufacturerId 至少 warning，零发现只有范围完整检查后才 passed。
13. **E003 口径退化**：扩展侧封装检查为「非空判定」；RC3 还校验封装 uuid 在库索引中有效（悬空引用），该部分需离线引擎。
14. **不替代官方 DRC**：本扩展是增量采购/身份/位号审查，投板前仍须完整官方 DRC。
15. **JS number vs Python Decimal**：电气比较移植用 JS 双精度；对快照阻值与常见标称值判定一致（33/33 双端对照验证），极端精度场景以 RC3 Decimal 为准。

## 流程层面

16. **导入/权限/上架为用户步骤**：扩展导入（GUI）、外部交互授权、广场上传审核均需用户操作；本任务使用坐标自动化完成导入与验证（等价用户手动），**未提交审核、未登录、未发帖**。
17. **审核 SLA 未公开**：广场审核时长/是否人工/驳回清单无官方说明，社区实证慢；建议比赛截止（2027-02-12）前尽早上传留复审余量。
