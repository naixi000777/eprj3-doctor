# EPRJ3 Doctor 原生扩展 · 安装与使用（版本化）

> 第三方开源工具（MIT），非嘉立创官方产品。最新扩展v0.3.3已发布并完成本机V4.1.123限定实机冒烟；v0.3.2自身未复验。

## 使用公开发行包（v0.3.3）

1. 从 [`lceda-v0.3.3` Release](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.3)（id `486935481`，unsigned Pre-release）下载[`eprj3-doctor_v0.3.3.eext`](https://github.com/naixi000777/eprj3-doctor/releases/download/lceda-v0.3.3/eprj3-doctor_v0.3.3.eext)与[`SHA256SUMS.txt`](https://github.com/naixi000777/eprj3-doctor/releases/download/lceda-v0.3.3/SHA256SUMS.txt)。实际附件**70,781 B，SHA256 `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316`**；公开重下载与导入预检字节一致。
2. 在嘉立创EDA专业版桌面客户端选择 **高级(A) → 扩展管理器(E) → 导入**，选择下载的 `.eext`。在“已安装”核对 **V0.3.3 / 已启用**。本机真实V4.1.123已实际完成该导入，并执行一次已有`after-project`工程检查和C1定位回读；证据见[v0.3.3发布证据](../../../extensions/lceda/docs/evidence-v0.3.3/README.md)。若首次升级后菜单尚未刷新，正常重启客户端加载新版本。
3. 使用范围：只读轻量检查，支持位号缺失/重复、BOM C号、封装及三条冻结电阻采购快照提示；其余物料待核实。不要把它当完整DRC、电气/可制造签核、官方认证或全部工程通过。

旧v0.3.2 `f0fa…bb1c38`（69,382 B）仍可从旧Release取到并保持原字节，但仍是修复前TS，对当前Python核心31/33，M9/C10修复仅在v0.3.3的新附件。详见[v0.3.2历史证据](../../../extensions/lceda/docs/evidence-v0.3.2/README.md)。

## 从源码构建

要求Node.js≥20.17。在`extensions/lceda`中执行`npm ci`、`npm run build`，生成本地`build/dist/eprj3-doctor_v0.3.3.eext`，再按同一路径导入。ZIP含时间戳，其他时间重建的整体归档哈希可不同；公开附件身份以Release/证据页为准，不把本机重建哈希冒充上传物。

## 验证与边界

自动：回归27/27，正式归档解包后菜单26/26、Chrome iframe18/18、变异4/4、关键lint exit0、TS/当前Python33/33。真实EDA限定冒烟只覆盖本机V4.1.123、最终附件哈希、已有原生工程一次单板检查和一次定位；未做M9/C10专用原生输入、其他版本/独立VM、扩展广场上架或第三方认证。参考[兼容性](COMPATIBILITY.md)、[已知限制](KNOWN_LIMITATIONS.md)、[能力边界](CAPABILITY_BOUNDARY.md)。
