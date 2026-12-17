# EPRJ3 Doctor · 工程体检与验收 —— 嘉立创EDA专业版原生扩展

> 第三方开源工具（MIT），**不是嘉立创官方产品**。
> 把 [EPRJ3 Doctor](https://github.com/naixi000777/eprj3-doctor) RC3 的工程验证能力带入嘉立创EDA专业版原生工作环境。
> #嘉立创EDA AI生态热身赛 · 工具生态赛道

## 已验证能力（真实客户端 V4.1.123）

在官方编辑器内点击菜单即可：

1. **读取当前工程**：UUID / 名称 / Board / 激活文档身份；
2. **读取器件集合**：位号 / 型号 / Value / 封装 / 立创商城编号 / 制造商型号 / 坐标 / 焊盘 / primitive ID；
3. **确定性检查**：位号缺失/重复（板级隔离）、立创 C 号缺失、封装未绑定、**采购物料身份一致性**；
4. **中文结果面板**：分级（错误/警告/待核实）、覆盖范围披露、位号检索、证据 JSON、建议；
5. **点击定位**：原生编辑器选择 + 缩放 + 临时指示标记，**不修改工程**。

**旗舰案例**：R1 设计值 10kΩ、制造商型号 0603WAF5101T5E（官方 5.1kΩ）、供应商编号 C23189（官方 5.6kΩ）→ 工具识别三方不一致，在编辑器高亮 R1 并给出证据与建议。

**核心纪律**：只读检查；未知/无数据明确标注；不猜测商城编号电气参数；一致 ≠ 已核实。

## 快速开始

```bash
cd extensions/lceda
npm install
npm run build          # 产物 build/dist/eprj3-doctor_v<版本>.eext
```

客户端导入：**高级 → 扩展管理器 → 导入** → 选 `.eext` → 已安装中启用。
使用：打开工程并激活 PCB → **高级 → EPRJ3 Doctor → 检查当前PCB** → 面板点「定位」。
如需与本地 Doctor 伴随服务通信：在扩展管理器开启本扩展「外部交互」权限。

详见 [docs/INSTALL_GUIDE.md](docs/INSTALL_GUIDE.md)。

## 文档索引

| 文档 | 内容 |
|---|---|
| [docs/FEASIBILITY_MATRIX.md](docs/FEASIBILITY_MATRIX.md) | 六探针官方 API 可行性矩阵（来源/版本/输入/结果/证据/限制/状态） |
| [docs/DECISION_GATE.md](docs/DECISION_GATE.md) | 决策门评级（A 级）与止损核对 |
| [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) | 已知局限诚实披露 |
| [docs/INDEPENDENT_EVALUATION.md](docs/INDEPENDENT_EVALUATION.md) | 是否值得合入参赛版本的独立评价 |
| [docs/ACCEPTANCE_REPORT.md](docs/ACCEPTANCE_REPORT.md) | 12 项验收测试 |
| [PROPOSED_INTEGRATION_CONTRACT.md](PROPOSED_INTEGRATION_CONTRACT.md) | Windows 伴随应用联动接口契约 |
| [docs/MARKETPLACE_LISTING.md](docs/MARKETPLACE_LISTING.md) | 扩展广场上架材料草稿 |
| [docs/research/rc3-porting-brief.md](docs/research/rc3-porting-brief.md) | RC3 能力移植简报 |
| [docs/research/probe6-marketplace.md](docs/research/probe6-marketplace.md) | 上架规则研究 |
| [docs/evidence/](docs/evidence/) | 真实 API 输出 / 一致性对照 / 截图 |

## 技术要点

- 官方 `easyeda-api-sdk` v1.6.32 模板 + `@jlceda/pro-api-types` 0.4.30；esbuild IIFE 打包 + jszip `.eext`。
- 入口 `src/index.ts`（菜单函数 export）；面板 `src/panel-entry.ts` bundle **内联**进 `iframe/doctor.html`（iframe 不加载外部脚本）。
- 判定模块 `src/doctor/{electrical,materials,checks,collect,locate}.ts` 逐字对齐 RC3 语义；TS/Python 双端 33/33 一致（`tests/compare.py`）。
- 物料快照冻结：C23186/C23189/C25804，哈希 `2851957c…`，来源立创官方产品页（2026-12-16）。

## 测试案例与真实截图（客户端 V4.1.123）

| 案例 | 方法 | 结果 | 证据 |
|---|---|---|---|
| 旗舰物料三方不一致 | flagship-api 工程 R1=10kΩ/0603WAF5101T5E/C23189，菜单「检查当前PCB」 | 检出 1 错误（supplier_manufacturer_mismatch），面板展示证据+建议 | [49-r1-error.png](docs/evidence/screenshots/49-r1-error.png) |
| 点击定位 | 面板 R1「定位」按钮 | 编辑器选中 R1 + 缩放到 R1（属性面板核对 0603WAF5101/C23189/10kΩ） | [50-locate-after.png](docs/evidence/screenshots/50-locate-after.png)、[51-canvas-located.png](docs/evidence/screenshots/51-canvas-located.png) |
| 正常 PCB | good-board 副本探针读取 | 12 器件全字段可读，0 误报 | [probe2-good-board.json](docs/evidence/probe2-good-board.json) |
| 运行环境探针 | 菜单「运行环境探针」 | 真实版本/模式/工程/Board/器件数弹窗 | [31-probe-result.png](docs/evidence/screenshots/31-probe-result.png) |
| TS/Python 双端一致性 | `python tests/compare.py` | 33/33 一致 | [consistency-result.md](docs/evidence/consistency-result.md) |
| 本地伴随通信 | `sys_ClientUrl.request` → 127.0.0.1 CORS 服务 | HTTP 200 + JSON | [probe5-localhost.json](docs/evidence/probe5-localhost.json) |

完整 12 项验收见 [docs/ACCEPTANCE_REPORT.md](docs/ACCEPTANCE_REPORT.md)。

## 许可与来源

- 扩展代码 MIT；构建模板 Apache-2.0（easyeda-api-sdk）。
- 演示工程 typec-breath-led 源自 easyeda/agent-eda-flow（MIT, Jeason Liu），保留 NOTICE。
- 反馈：https://github.com/naixi000777/eprj3-doctor/issues