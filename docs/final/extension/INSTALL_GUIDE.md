# EPRJ3 Doctor 原生扩展 · 安装与使用（版本化）

> 第三方开源工具（MIT），非嘉立创官方产品。真实客户端对v0.3.2与v0.3.3候选均未复验。

## 选项A：使用公开已发布包（v0.3.2）

下载 [Release附件 eprj3-doctor_v0.3.2.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/eprj3-doctor_v0.3.2.eext)，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`。在嘉立创EDA专业版桌面客户端通过 **高级→扩展管理器→导入** 安装（菜单以你的客户端为准）。该二进制仍包含修复前TS，已知M9/C10对当前Python核心不一致，详见[v0.3.2证据](../../../extensions/lceda/docs/evidence-v0.3.2/README.md)。

## 选项B：从当前源码构建v0.3.3本地候选

要求Node.js≥20.17。在 `extensions/lceda` 下运行 `npm install`、`npm run build`，生成本地 `build/dist/eprj3-doctor_v0.3.3.eext`，再按标准导入路径试用。v0.3.3为**未发布本地候选**，无官方Release附件/哈希承诺；ZIP时间戳可能使整体哈希变化，已验证的是本地构建e766…的运行时及自动回归。结果见[v0.3.3候选证据](../../../extensions/lceda/docs/evidence-v0.3.3/README.md)。

## 验证与边界

候选自动证据：回归27/27、菜单26/26、Chrome iframe18/18、变异4/4、lint exit0、TS/当前Python33/33。自动化使用受控适配器，不等同真实EDA客户端；若客户端/工程异常，请记录版本与复现步骤提交Issue。历史v0.3.1客户端材料见[历史索引](evidence/INDEX.md)，不证明新版表现。详见[兼容性](COMPATIBILITY.md)、[已知限制](KNOWN_LIMITATIONS.md)。
