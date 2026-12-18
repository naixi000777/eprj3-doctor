# 嘉立创 EDA 扩展 v0.3.4 重打包证据

> **状态：随主产品 v0.4.0 重建的 unsigned prerelease。** 本版保留 v0.3.3 的运行时判定代码，只更新清单版本、随包说明与回归输出元数据，并重新构建及验证。实际附件哈希、公开下载读回、测试结果和 Release id 在发布后回填。

## 1. 身份与变更范围

- `package.json`、`extension.json`、`package-lock.json` 根版本为 **0.3.4**。
- 产物 `extensions/lceda/build/dist/eprj3-doctor_v0.3.4.eext`；SHA-256 与字节数以公开 Release 下载读回为准。
- 相对 v0.3.3，运行时 TypeScript 判定逻辑保持原样，保留 M9 制造商型号首尾空白与 C10 henries/量纲/表达式空白修复。E007/E008 仅在主产品 Python 核心中，不属于本扩展轻量子集。

## 2. 验证与证据边界

- 发布源上实际运行 `npm run verify`（构建、回归、菜单、Chrome iframe、变异、关键 lint）与 TS/当前 Python 核心对照；命令结果在发布后回填。
- v0.3.4 是重新生成的归档，自动证据绑定实际上传字节。
- 真实嘉立创 EDA V4.1.123 导入启用、原生工程检查与 C1 定位回读的限定冒烟仅对应 v0.3.3 原包（[历史证据](../evidence-v0.3.3/README.md)）；v0.3.4 未再次导入客户端。
