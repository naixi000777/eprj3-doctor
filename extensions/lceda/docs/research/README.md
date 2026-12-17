# 研究笔记目录说明

本目录保留两份 authored 研究笔记（被根 `README.md` 与 `docs/FEASIBILITY_MATRIX.md` 引用）：

- `probe6-marketplace.md` —— 扩展广场上架规则研究（探针 6）。
- `rc3-porting-brief.md` —— RC3 能力移植简报。

## 关于 `_sources/`（原始官方资料抓取）

来源工作树中本目录曾含 `_sources/`（12 份官方文档整页抓取）。整合迁移时：

- **精选 6 份**迁至整合仓库 `docs/final/extension/research/sources/`（sdk-readme、how-to-start-for-ai、jlcpcb-blog-extension-guide、jlc-manage、oshwhub-license-agreement、item-run-api-gateway），见该目录 `INDEX.md`。
- 其余 6 份大体积 API 整页抓取（clienturl-request / inline-frame / invoke-apis / stability / sys-filesystem / websocket-register）**未迁入**本仓库；其有效 API 签名已固化在 内部留档 `内部证据留档（不随仓库分发）api/`（安装版 CLI 签名，原 `docs/evidence/api/`）与 `docs/FEASIBILITY_MATRIX.md` 的逐探针「官方来源」引用。
- 完整原始抓取仍可在来源扩展工作树 `docs/research/_sources` 只读查阅。

> 因此 `FEASIBILITY_MATRIX.md` 探针 6 证据中提到的 `_sources/` 在本仓库以 `docs/final/extension/research/sources/` 精选形式存在。