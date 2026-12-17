# 扩展证据位置说明（当前）

当前公开仓库只引用**实际存在、可打开/可复跑**的材料；不再用“内部留档147文件未分发”为由引用缺失文件。

- **v0.3.2自动化证据（当前）**：[evidence-v0.3.2](evidence-v0.3.2/README.md)及 `SHA256SUMS`。从公开附件 f0fa 解包后的实际运行时文件重跑菜单26/26与Chrome18/18，并保留源码回归、变异检查与当前一致性31/33的两处不一致。
- **v0.3.1真实客户端精选证据（历史）**：[docs/final/extension/evidence/INDEX.md](../../../docs/final/extension/evidence/INDEX.md)，只含仓库实际提交的脱敏acceptance与截图。
- 历史上 `extensions/lceda/docs/evidence/` 的147文件内部留档未随公开仓库分发，不得在公开材料中当作可获取证据；旧版文档原文保存在Git历史 `e397c12^`，不再维护失效链接。
- 复现：`extensions/lceda/tests` 的回归脚本及 `tests/compare.py`。当前一致性命令预期 exit1，直到M9、C10修复并重新发布扩展。
