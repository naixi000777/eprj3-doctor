# 扩展已知限制（当前入口）

最新公开扩展为 **v0.3.3**（`lceda-v0.3.3`，unsigned Pre-release，附件 `f72d8b1b…cc3316`，70,781 B）；旧 Release 的 **v0.3.2** `f0fa…` 保持冻结，仍是修复前TS。版本化限制见[公开已知局限](../../../docs/final/extension/KNOWN_LIMITATIONS.md)，自动与实机证据见[v0.3.3发布证据](evidence-v0.3.3/README.md)、[历史v0.3.2证据](evidence-v0.3.2/README.md)、[发布前候选快照](evidence-v0.3.3-prepublication/README.md)和[COMPATIBILITY.md](COMPATIBILITY.md)。

特别说明：v0.3.2工具链与运行时相对v0.3.1有实质变化，**v0.3.2自身真实客户端未复验**，旧v0.3.1的API/界面观察只作为历史背景。**v0.3.3在本机V4.1.123完成限定实机冒烟**：真实导入/启用、已有`after-project`原生工程单板检查、面板保守显示12条待核实与`INCONCLUSIVE`、一次C1定位回读。该结果不外推到v0.3.2、其他客户端版本、多板全矩阵或全部功能；未用真实原生工程单独注入M9/C10边界输入，两项由最终构建的自动语义对照与回归验证。详见[v0.3.3发布证据](evidence-v0.3.3/README.md)。

## 覆盖边界

编辑器内只运行轻量子集：Python 核心的 **11 个规则类别**中，扩展当前覆盖 E002、W002、E003，扩展自有 MATERIAL 检查。**未覆盖 E001、E004、E005、E006、W001、W003、W004、W005**；其中 E004 走线宽度/电流、W004 孔环、W005 测试点覆盖等不能因面板未提示就当作通过，完整检查请使用 Python 引擎和官方 DRC。

其他保留限制：物料权威只覆盖快照内三条贴片电阻，其他供应商编号待核实；不改设计文件；发布为unsigned Pre-release，不称签名版或正式稳定版，未上架扩展广场，未做独立干净Windows VM、其他EDA版本或第三方认证。
