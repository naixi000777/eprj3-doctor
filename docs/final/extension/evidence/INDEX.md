# 历史 v0.3.1 真实客户端验收证据索引

> **版本范围：只对应历史扩展 v0.3.1 / 编辑器 V4.1.123，不是当前 v0.3.3 或历史 v0.3.2 的验收证据。**

> 最新扩展v0.3.3已作为`lceda-v0.3.3`发布，其自动证据、Release回执与本机V4.1.123限定实机冒烟在[v0.3.3发布证据](../../../../extensions/lceda/docs/evidence-v0.3.3/README.md)。旧v0.3.2的自动证据保留在[v0.3.2历史目录](../../../../extensions/lceda/docs/evidence-v0.3.2/README.md)，v0.3.2自身未做真实客户端复验。

## 本目录实际提供的内容

- 经脱敏的 acceptance JSON **10 份**：`acceptance/01-good-board.json`、`02-flagship-api.json`、`03-schematic-only.json`、`04-multiboard.json`、`04b-same-board-dup.json`、`05-missing-designator.json`、`06-missing-supplier.json`、`07-material-r1.json`、`08-bare-editor.json`、`12-empty-getall.json`。
- 关键截图 **10 张**：`screenshots/` 下现存文件；其中 `48-panel-inline.png`、`49-r1-error.png`、`50-locate-after.png`、`51-canvas-located.png` 等是旧 v0.3.1 的客户端画面。
- 本目录路径即上述文件；未在树中提供的原始记录不再作为公开证据链接或论据。

## 如何解读

- acceptance 文件记录的是旧 v0.3.1 当时的工程、API/逻辑验证与结果；其中历史 `projectPath` 是脱敏后的相对标识，不指向用户真实本机目录。
- v0.3.2 相对 v0.3.1 修改了采集/报告交接/核验等核心路径，因此这些旧 acceptance 和截图 **不能证明 v0.3.2 在真实客户端里显示相同结论或工作正常**。
- 不再以“全量147文件未公开分发”作为引用缺失文件的解释。公开文档只引用当前树实际存在的证据；[v0.3.2历史自动证据](../../../../extensions/lceda/docs/evidence-v0.3.2/README.md)包含真实重跑输出与两项已知不一致（31/33，不是33/33）；v0.3.3的证据与范围见其独立发布目录。
- 历史内部完整归档未随公开仓库提供，不声称其可被评委获取或独立复算；如需历史原文，Git 提交 `e397c12^` 保留了当时扩展文档。
