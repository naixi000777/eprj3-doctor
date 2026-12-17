# EPRJ3 Doctor 嘉立创 EDA 原生扩展

> **发布状态：** 页面产品说明保留 CC1 旧版口径；**v0.3.2 已随 v0.2.0 unsigned Pre-release 发布**（`extension.json`/`package.json`/`package-lock.json` 根版本一致）。Release 实际上传资产 `eprj3-doctor_v0.3.2.eext`，69,382 B，**发布附件 SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**（GitHub API digest）。扩展代理后来在洁净 HEAD `caa6932` 重跑 npm 并把本地 ignored `extensions/lceda/build/dist/eprj3-doctor_v0.3.2.eext` 重建覆盖为同大小、SHA256 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`；JSZip 当前时间戳使 ZIP 容器非字节可复现，**本地新字节不是上传附件，本地当前文件也不再是 f0fa…**。**真实 EDA 客户端 v0.3.2 复验未执行、扩展广场上架未由本仓库宣称**；历史 v0.3.1 旧包不改称内嵌。
> 许可：扩展自有代码 MIT；模板 `easyeda-api-sdk` v1.6.32 为 Apache-2.0（JLCEDA/EasyEDA），初始化清单锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`；仓库精确全文 SHA256 `4822eb00…622e4`。相对上游最终修改 `build/utils.ts`（2,907 B，SHA256 `0af2c307…05d43f`）与 `build/packaged.ts`（2,059 B，SHA256 `23db5356…8df3ec`）并加文件头声明。**已发布 v0.3.2 包含根 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt`**（10,882 B、SHA256 `4822eb00…622e4` 原文一致）；洁净 HEAD 重跑 `npm.cmd ci` exit0、`npm.cmd run verify` exit0：legacy22/22、fix-menu26/26、Chrome18/18、mutation4/4、lint exit0、根契约unittest6/6（扩展代理报告，文档代理未重跑）；条目哈希/工作树不变。旧 v0.3.1 **没有内嵌**，旧 companion 不改变该事实。许可其他开放项见[当前状态](../../RELEASE_STATUS.md)、[来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)及[许可传递说明](../../legal/EXTENSION_LICENSE_TRANSFER.md)。
> **第三方开源工具，非嘉立创官方产品。**

## 它做什么

在嘉立创 EDA 专业版客户端内只读检查当前工程的位号、封装、BOM 物料一致性与采购身份，点击问题可定位到器件。它是编辑器内的轻量 TypeScript 检查层，不是完整的 Python 验收引擎，不包含全部 18 种设计断言与 v2 完整信任锚，也不替代官方 DRC。

## 安装

从 GitHub Release 下载 [`eprj3-doctor_v0.3.1.eext`](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/eprj3-doctor_v0.3.1.eext)（SHA256 `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39`），在 EDA 客户端「高级 → 扩展管理器 → 导入」安装。扩展广场上架与审核状态以平台实际页面为准；从源码构建与详细步骤见 [INSTALL_GUIDE.md](INSTALL_GUIDE.md)。

![扩展面板：R1 物料身份不一致与定位回读](../assets/ext-locate-r1.png)

*真实客户端 V4.1.123 截图：R1 设计 10 kΩ、制造商型号权威 5.1 kΩ、采购编号 C23189 权威对应 5.6 kΩ 的三方冲突；点击定位后回读核验一致。*

## 能力与证据

- 真实客户端 V4.1.123（`4.1.123.e61f456f`）运行验收。独立重建按源码形态区分：发行源码 ZIP 的原始字节重建 **14/14 entry 内容字节一致**；Git LF 检出树重建 **9/14 entry 字节一致**，另 5 个仅 CRLF→LF 行尾差异，规范化后内容一致。比较对象为逐 entry 内容哈希，ZIP 容器哈希因时间戳等元数据不同而不同，详见[安装指南](INSTALL_GUIDE.md)。
- 独立验收本轮没有重新安装到用户 EDA 客户端；上述真实客户端证据为冻结版本的历史验收。
- 验收证据：[证据索引](evidence/INDEX.md)；行为清单：[VERIFIED_BEHAVIORS.md](VERIFIED_BEHAVIORS.md)；边界：[KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)、[CAPABILITY_BOUNDARY.md](CAPABILITY_BOUNDARY.md)。

## 限制摘要

- 物料权威判定仅覆盖 3 条贴片电阻冻结快照（C23186 / C23189 / C25804）；其余待核实，不猜测电气参数。
- 仅覆盖部分离线规则；PCB 上下文是完整检查的前提。
- 基础检查不联网；只有启用本地伴随服务时才需要「外部交互」权限，而正式扩展未内置伴随服务联动，`companion/` 为原型自测。
- 只读检查，不修改工程；定位是视图操作。

## 许可传递（独立附件 / 扩展广场）

冻结 `.eext` 不修改。GitHub Release 中同时提供扩展许可伴随包（扩展 LICENSE、Apache-2.0 精确全文、上游 HEAD/无 NOTICE 说明与修改声明）；扩展广场上传时在版本说明或开源许可字段同时写明 MIT + Apache-2.0 并链接许可文本。平台是否支持附加许可文件需上传前核对；若只能上传单个 `.eext` 且描述不承载完整许可，需后续版本重新打包并重新验收，本轮不擅自修改冻结包。详见[扩展许可传递说明](../../legal/EXTENSION_LICENSE_TRANSFER.md)与[第三方许可审计 §2.4.1](../../legal/THIRD_PARTY_LICENSES.md)。

#嘉立创EDA AI生态热身赛
