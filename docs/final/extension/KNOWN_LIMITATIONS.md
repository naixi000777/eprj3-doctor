# 已知局限（统一仓库视角 · 诚实披露）

> **历史口径（v0.2.2 已发布；v0.2.1 为历史已发布）：** **v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`；两 EXE 实测 NotSigned/timestamped=false，签名不作为目标/成果；回填提交 CI 由 lead 推送后核验，不预称已绿），现行状态见[发布与证据状态]与 [v0.2.2 公开说明](../../RELEASE_NOTES.md)。本页主要列 CC1 冻结 v0.3.1 旧包披露，旧缺陷不豁免。**v0.3.2 已随 v0.2.0 发布，并在 v0.2.1/v0.2.2 Release 复用同一 `.eext` 资产**（extensions 源码 v0.2.0..v0.2.2 diff 为空，非新构建；附件 SHA `f0fa7dc0…bb1c38`；最终发行物 eext16 文件 provenance PASS）；历史本地 ignored 新字节 `4c6a8594…debd49bc` 非上传资产。v0.2.2 两产品 EXE 实测 NotSigned/timestamped=false，不称已签名；真实嘉立创 EDA 客户端 v0.3.2 复验仍未执行、扩展广场上架未宣称；复用同包不等于新构建/新客户端验证。当前树许可已按台账迁移（1116扫描/unresolved=0、12 MIT approved roots、5 first-party；旧292/52不复当前树），旧 v0.2.1 残余/旧 tags/附件/Git 历史/rc3 PNG 未撤回、不称旧历史清偿；可选 BOM 归一未实施。详见[来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)。

> 版本 v0.3.1。本文汇总官方 API / 环境、产品能力、流程三层局限。
> 已验收原始披露见 [`extensions/lceda/docs/KNOWN_LIMITATIONS.md`](../../../extensions/lceda/docs/KNOWN_LIMITATIONS.md)；能力定位见 [能力边界说明](CAPABILITY_BOUNDARY.md)。

## 一、官方 API / 环境层面

1. **未保存修改无直接查询 API**：`IDMT_ProjectItem` 无可靠 dirty 标志（实测 `getCurrentProjectInfo` 返回对象不含 `lastModifiedAt`）。报告绑定 `projectUuid + generatedAt`，切换工程 / 刷新即重算。
2. **fixture ATTR schema 差异**：简化 schema（`showKey/showValue`）的实例属性，官方 `pcb_PrimitiveComponent` API 读不到 Value/Supplier/Manufacturer（仅 RC3 离线解析器可读）。旗舰演示工程改用官方 API 原生写入构造。
3. **getAll 需激活 PCB**：`pcb_PrimitiveComponent.getAll()` 仅在 PCB 文档打开激活时有效；纯原理图 / 无工程时返回 null 或抛 TypeError。采集层以状态机 + 短重试兜底。
4. **iframe 安全资源规则**：`sys_IFrame` 不加载外部 `<script src>` / 不递归解析关联资源 → 面板必须单文件内联 bundle（构建脚本自动注入）。
5. **跨上下文大数据桥接不可靠**：`sys_Storage.setExtensionUserConfig` 大 JSON 在扩展↔iframe 间未稳定传递 → 面板自带 eda 自采集，不依赖大数据桥接。
6. **菜单刷新时机**：须 `activationEvents.onStartupFinished`；重导入后菜单才刷新，必要时重载窗口。
7. **外部交互权限运行时授权**：`sys_ClientUrl.request` / 本地文件读写需用户在扩展管理器开启「外部交互」权限；未开则始终 throw。`extension.json` 无权限声明字段。
8. **CORS 必需**：本地伴随服务必须返回 `Access-Control-Allow-*`；RC3 Studio 自身无 CORS 头，跨源 fetch 被拦。
9. **WS 注册坑**：同 ID 活跃连接时 `register` 不应用新参数，reload 后须换新唯一 ID。
10. **部分 API 为 BETA**：文件读写、选择控制、指示标记等标 beta；已在 4.1.123 真实调用验证可用，跨版本不保证。
11. **getAll 无 PCB 时抛错**：无激活 PCB 时抛 TypeError（非返回空）；采集层 try/catch + 短重试。
12. **request 连接失败包装为 500 Response**：`sys_ClientUrl.request` 连接失败不 throw 而返回 status=500；接入伴随服务须查 `response.ok`，仅 try/catch 会漏判。
13. **切换工程首帧未就绪**：openProject/openDocument 后首帧 getAll 可能抛错；采集层短重试缓解。
14. **openDocument 须用图页 uuid**：原理图容器 uuid 打开返回 null，须用 `schematic.page[].uuid`。

## 二、产品能力层面

15. **物料权威判定范围有限**：仅 3 条贴片电阻（C23186/C23189/C25804）；其余「待核实」，不猜测电气参数。一致 ≠ 已核实。
16. **检查覆盖裁剪**：仅 E002-PCB / W002 / E003-PCB / MATERIAL；E001-SCH / E006 / W001 / W003 / E005 未覆盖（需完整图元几何 / 两侧集合，留给离线引擎 / 官方 DRC），面板显式披露。
17. **E003 口径退化**：扩展侧封装检查为非空判定；悬空封装引用校验需离线引擎。
18. **不替代官方 DRC**：增量采购 / 身份 / 位号审查，投板前仍须完整官方 DRC。
19. **JS number vs Python Decimal**：极端精度场景以 RC3 Decimal 为准（常见标称值双端 33/33 一致）。
20. **非完整 RC3 引擎 / 无全部 18 种设计断言**：本扩展为 TS 轻量独立检查层。
21. **未与 Windows 便携版完整联动**：正式联动尚无端到端证据；`companion/` 仅原型（14/14 为原型自测，非正式能力），未迁入正式扩展目录。

## 三、流程层面

22. **导入 / 权限 / 上架为用户或平台步骤**：扩展导入（GUI）、外部交互授权与扩展广场审核均需用户或平台操作；冻结版本在真实客户端 V4.1.123 的证据属于历史验收，最终整合验收没有重新操作用户正在运行的客户端。扩展广场上架与否以平台实际页面为准。
23. **审核 SLA 未公开**：广场审核时长 / 是否人工 / 驳回清单无官方说明，社区实证慢；比赛截止 2027-02-12，是否上架以平台状态为准（比赛不强制上架）。

## 四、整合阶段补充

24. **扩展不随可靠性新核心升级**：可靠性核心（多来源冲突 / 显式清空 / 采购锁定 / 板归属）已在完整 Python 引擎中可用；本扩展 v0.3.1 功能冻结，未合入这些能力。不要把 Python 引擎的完整能力误认为扩展能力（见 [能力边界](CAPABILITY_BOUNDARY.md)）。
25. **公开证据是精选子集**：仓库公开 10 份 acceptance + 10 张截图（[`evidence/`](evidence/INDEX.md)）；部分原始截图、raw API 输出与未脱敏运行记录不在公开仓库分发。公开精选 JSON 的 `meta.projectPath` 使用相对 fixture 标识，verdict/断言/哈希不变。
