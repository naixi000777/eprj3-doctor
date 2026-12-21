# EPRJ3 Doctor 原生扩展（版本化状态）

> **当前版本入口：** 主产品已更新至 **v0.4.2**，扩展已发布 Release **`lceda-v0.3.5`**（源码 `v0.3.7`），请优先查看 [README](../../../README.md)、[ACCEPTANCE](../../../ACCEPTANCE.md)、[扩展 README](../../../extensions/lceda/README.md) 与 [v0.3.5 证据](../../../extensions/lceda/docs/evidence-v0.3.5/README.md)；下文保留 `v0.3.3` 历史快照。

> 第三方开源工具（MIT），非嘉立创官方产品。编辑器扩展与主产品/Studio版本线独立：**扩展最新已发布 v0.3.3；主产品/Studio仍为 v0.3.1**。

## 已发布扩展与历史包分开看

- **最新已发布：扩展 v0.3.3，GitHub unsigned Pre-release**。annotated tag [`lceda-v0.3.3`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.3)（对象 `8d21e9e9…`）→ 发布源 `a3ae04943c97122b268563c25685d03ac39df86b`；Release id `486935481`，`draft=false`、`prerelease=true`。实际附件 `eprj3-doctor_v0.3.3.eext`：**70,781 B，SHA256 `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316`**。公开重新下载与预检/标签构建字节一致。修复M9/C10后TS对当前Python核心 **33/33**；发布物解包后菜单26/26、Chrome iframe18/18、回归27/27、变异4/4、关键lint exit0。[v0.3.3发布证据与实机复验](../../../extensions/lceda/docs/evidence-v0.3.3/README.md)。
- **历史冻结包：v0.3.2**。`eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`，自v0.2.0起发布并被后续旧Release复用，保持原字节；内置TS未含v0.3.3修复，对当前Python核心仍 **31/33**（M9/C10不一致），且v0.3.2自身未做真实客户端复验。[v0.3.2历史自动证据](../../../extensions/lceda/docs/evidence-v0.3.2/README.md)。旧发行说明不改写。

## v0.3.3真实客户端冒烟与边界

本机Windows上真实嘉立创EDA专业版 **V4.1.123** 已导入最终预检附件（SHA256与公开发行下载物同为 `f72d…`），管理器显示 **V0.3.3 / 已启用**；打开已有本机原生工程 `after-project`（界面工程名 `eprj3-example`），从扩展菜单运行“检查当前工程”，面板显示覆盖 `Board1 (1/1板)`、12器件、错误0/警告0/待核实12、`INCONCLUSIVE`。点C1“定位”后面板显示回读校验一致，编辑器右侧选中数量1、位号C1，属性180pF/LCSC/C2176712。四张截图和逐项记录见[v0.3.3发布证据](../../../extensions/lceda/docs/evidence-v0.3.3/README.md)。

这次实机通过限定于安装、启用、菜单、单工程单板读取、报告交接、iframe展示与一次定位回读；**没有**在原生工程中注入M9/C10专用边界输入，也没有做全菜单/多板/所有真实工程/其他EDA版本矩阵、独立干净VM、扩展广场上架、第三方认证或签名。M9/C10由最终运行时的自动语义对照与守卫验证；自动菜单/Chrome仍使用受控适配器。v0.3.1旧实机材料只属历史，v0.3.2自身仍未实机复验。

## 当前可核验材料

- [当前兼容性对照](COMPATIBILITY.md)、[当前验证现状](VERIFIED_BEHAVIORS.md)、[安装与使用](INSTALL_GUIDE.md)、[能力边界](CAPABILITY_BOUNDARY.md)、[已知限制](KNOWN_LIMITATIONS.md)。
- [v0.3.3发布证据目录](../../../extensions/lceda/docs/evidence-v0.3.3/README.md)：Release API、公开下载哈希、自动原始结果、四张实机图。
- [发布前候选历史快照](../../../extensions/lceda/docs/evidence-v0.3.3-prepublication/README.md)：归档 `e766…` 当时未上传，不是公开发行字节。
- [历史v0.3.1真实客户端证据索引](evidence/INDEX.md)：只对应旧v0.3.1，不证明v0.3.2/v0.3.3全部行为。

## 它做什么

在嘉立创EDA专业版内只读查看当前工程/PCB，执行轻量位号、封装、BOM与三种冻结电阻快照的采购身份检查，在原生iframe展示证据并定位器件。它不修改设计，不是完整Python验收核心，不拥有全部规则/18种声明式断言，不替代官方DRC或实物认证。采购快照外的物料如实标待核实，不等于错误或全部通过。
