# 扩展 v0.3.5 证据（离线报告导入 + 双路径定位 + V4.1.123 实机核验）

本目录记录 **`eprj3-doctor_v0.3.5.eext`**（`77,150` B，SHA-256 `81aefb976608dc3311806ea305ace025146218db2080dd8e92f31768e4cb3804`，GitHub Release [`lceda-v0.3.5`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.5) id `489172991`）在真实 **嘉立创EDA(专业版) V4.1.123.e61f456f** 上的导入、离线 Doctor JSON 报告读取、器件选中定位与坐标缩放定位验证。

## 自动化验证汇总

| 验证项 | 命令 | 结果 |
|---|---|---|
| 扩展构建与打包 | `npm run build` | exit 0；产出 `eprj3-doctor_v0.3.5.eext`（77,150 B） |
| 回归守卫 | `node tests/run_regression.mjs` | **27/27，allPass=true** |
| 菜单产物回归 | `node tests/run_fix_regression.mjs` | **26/26** |
| 真实 Chrome iframe 回归 | `node tests/browser_fix_regression.mjs` | **21/21**（含真实 `design-test-result/v1` 格式与损坏 JSON） |
| 变异测试 | `node tests/mutation_check.mjs` | **4/4** |
| 关键文件 Lint | `npm run lint:key` | **0 errors / 0 warnings** |

## 本机 V4.1.123 实机冒烟步骤与回读

1. **导入启用**：通过 `高级 → 扩展管理器 → 导入` 选入 `eprj3-doctor_v0.3.5.eext`；`lceda-pro functions` 回读 `version: "0.3.5"`、`fileSize: 77150`、`isEnable: true`。
   - 截图：[`screenshots/01-installed-v035.png`](screenshots/01-installed-v035.png)（已裁除侧边栏与任务栏）
2. **导入真实 `regression` JSON**：打开隔离复制的 `examples/declarative-acceptance/project` 损坏改版，在面板点击「导入离线报告 (JSON)」，经 Electron 原生文件框读取 `regression-report.json`，正确渲染 `FAIL I01-J1-ANCHOR [J1]`、`PASS I02-U1-ANCHOR [U1]`、`FAIL I03-GND-WIDTH [GND]`、`FAIL I04-J1-VCC [J1]`。
   - 截图：[`screenshots/02-imported-regression-v035.png`](screenshots/02-imported-regression-v035.png)
3. **器件选中定位**：点击 `I01-J1-ANCHOR` 的「画布定位」，面板显示 `已定位器件 J1（板 d9c5b34c145e606b）`，画布缩放至 `2000%`（由 `scaleRatio=300` 导致的 `30000%` 校准为 `LOCATE_SCALE_RATIO = 20`），右侧属性栏显示选中数量 `1`、位号 `J1`、原点 `(270mil, 240mil)`；`lceda-pro invoke` 回读 `selectedIds: ["57492103ba51e62b"]`、`designators: ["J1"]`。
   - 截图：[`screenshots/03-locate-j1-readback-v035.png`](screenshots/03-locate-j1-readback-v035.png)
4. **纯坐标定位与清除标记**：导入含 `E004` 细走线坐标的 `check` JSON，点击 `E004-1`（`13.208 mm, 19.304 mm`）的「画布定位」，面板显示 `已缩放至坐标 (520, 760) mil（板 d9c5b34c145e606b）`，画布以 `2000%` 显示目标红线与周边器件；点击「清除标记」后 `lceda-pro invoke` 回读 `selectedIds: []`。
   - 截图：[`screenshots/04-locate-coord-mil-v035.png`](screenshots/04-locate-coord-mil-v035.png)

机读摘要见 [`real-client-smoke.json`](real-client-smoke.json)。

## 边界说明

- 仅覆盖单机 Windows 上的嘉立创EDA专业版 V4.1.123 与一个隔离测试工程，不代表全部 EDA 版本、多板跨切矩阵、独立干净 VM 或代码签名认证。
- 扩展内置检查仍为轻量只读子集，完整规则与 E007/E008 在 Python CLI/Studio 核心运行。
