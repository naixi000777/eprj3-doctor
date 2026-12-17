# 第一阶段决策门

> 依据：[FEASIBILITY_MATRIX.md](FEASIBILITY_MATRIX.md) 六项探针的**真实客户端运行时**结果（V4.1.123）。

## 评级：**A 级 —— 完整原生联动**

判据逐项核对：

| A 级要求 | 是否成立 | 真实证据 |
|---|---|---|
| 能够读取工程 | ✅ | getCurrentProjectInfo/Board/Document + PCB 器件全字段（probe2-good-board.json） |
| 运行检查 | ✅ | 扩展内确定性检查（E002/W002/E003/物料），真实客户端 toast「错误1·警告0·待核实9」 |
| 点击问题定位 | ✅ | 面板「定位」→ 编辑器选中 R1 + 缩放（screenshots 50/51） |
| 与 Doctor 核心交互 | ✅（有条件） | sys_ClientUrl.request 访问本地 CORS 服务返回 200（probe5-localhost.json）；需用户授「外部交互」权限 |

A 级成立，**继续交付完整 MVP**（已交付，见下）。

## 止损条件核对

> 「不为了获得一个插件入口，制作一个只有打开网页按钮的空壳扩展。」

本扩展**不是空壳**：
- 真实读取当前工程身份与 12 个器件的采购字段；
- 运行 4 类确定性检查并产出分级 findings；
- 旗舰物料三方不一致案例在原生编辑器中被检出、展示证据、点击定位到 R1；
- 中文面板含覆盖范围披露、检索、滤镜、证据/建议分区；
- 全程只读，不修改工程。

即使本地伴随服务不可用，扩展内置轻量检查仍独立成立（**B 级保底**），不会退化为 D 级网页按钮。

## 已交付 MVP 链路（真实客户端验证）

1. 官方编辑器点击菜单（高级→EPRJ3 Doctor→检查当前PCB）✅
2. 真实获取当前工程身份（uuid/friendlyName/Board/tabId）✅
3. 真实读取器件及必要检查字段 ✅
4. 运行确定性工程检查（≥1 项，实际 4 类）✅
5. 中文结果面板展示问题 ✅
6. 点击问题定位/选择对应器件 ✅
7. 提供检查依据与明确建议（证据 JSON + 来源 URL + 冻结哈希 + 建议）✅
8. 编辑器工程保持未被修改（只读 API + 视图级选择/缩放/标记）✅

## 各探针支撑文件

- 探针报告与证据：`docs/evidence/`（probe2/probe-flagship/probe5/build-flagship-api/consistency-result）
- 真实截图：`docs/evidence/screenshots/`（10–51）
- 双端一致性：`docs/evidence/consistency-result.md`（33/33）
- 验收：`docs/ACCEPTANCE_REPORT.md`
- 联动契约：`PROPOSED_INTEGRATION_CONTRACT.md`
- 上架准备：`docs/MARKETPLACE_LISTING.md`、`docs/INSTALL_GUIDE.md`

## 后续阶段决策

- 第二/三阶段（MVP + 物料旗舰 + Windows 联动研究）：**已按 A 级继续执行并完成**。
- 第四阶段（兼容测试/截图/构建产物/上架准备）：进行中，上架动作保留为用户待确认步骤。