---
name: eprj3-doctor
description: 嘉立创 EDA 专业版 `.eprj3` 工程离线体检、声明式设计意图验收、语义基线回归、E007/E008 物理连通性检查、MCP 只读工具与 `bridge` 画布直连。
---

# EPRJ3 Doctor Agent Skill

面向嘉立创 EDA 专业版 `.eprj3` 文件夹工程的离线确定性改版验收工具（MIT 开源，零第三方运行时依赖，Python 3.10+）。将“别动连接器 J1、保留关键电源线宽、焊盘网络不可改错”等设计意图写成可执行 JSON 断言，在改版前后以语义基线给出 `PASS / FAIL / INCONCLUSIVE / ERROR / SKIP`，拦截“无新增报错但改坏意图”与假修复。

## 1. 安装与快速验真

```sh
pip install eprj3-doctor
eprj3-doctor --version
eprj3-doctor demo
```

- **离线零依赖**：`check`、`baseline`、`spec`、`test`、`regression` 与报告导出均使用 Python 标准库，无需联网、模型 API Key 或启动 EDA 客户端。
- **`demo` 预期**：总退出码 `0`，自动重放初始 `5/5 PASS` → 无关改版（只移 R4）`5/5 PASS` → 破坏改版 `1 PASS / 4 FAIL (exit 1)` → 恢复后 `5/5 PASS`。

## 2. 推荐 AI Agent 工作流

在改板前先离线冻结基线，改板与复验优先走只读离线 CLI 或 MCP，避免反复触发官方客户端交互确认弹窗：

```sh
# 1) 在未修改的认可工程副本上冻结语义基线
eprj3-doctor baseline create ./work/board-before -o ./acceptance/baseline.json

# 2) 生成声明式规格骨架，再按项目真实意图审阅/编辑断言
eprj3-doctor spec init ./work/board-before \
  -o ./acceptance/design-tests.json \
  --baseline ./acceptance/baseline.json \
  --designator J1 --lock position --lock footprint --lock no_delete

# 3) 校验规格 Schema（18 种断言）
eprj3-doctor spec validate ./acceptance/design-tests.json

# 4) 在独立副本上完成改板后执行严格回归
eprj3-doctor regression ./work/board-before ./work/board-after \
  --spec ./acceptance/design-tests.json \
  --baseline ./acceptance/baseline.json \
  --strict -f json
```

单次静态体检（可启用 E007/E008 物理连通性门禁）：

```sh
eprj3-doctor check ./work/board-after --strict -f json
eprj3-doctor check ./work/board-after --config ./gate-main.json --strict -f json
```

CI 流水线可额外传入 `--expect-sha256` / `--expect-full-sha256` 在规格与基线之外独立锚定预期基线摘要。

## 3. 退出码与防假修复契约

| 退出码 | 含义 | Agent 处置 |
|---|---|---|
| `0` | `PASS`（且依赖规则完整执行） | 可汇报通过，仍须附上报告摘要与覆盖范围 |
| `1` | `FAIL`（`--strict` 下 `INCONCLUSIVE`/`ERROR` 亦为 `1`） | 逐条按失败断言与对象坐标定位修复，禁止跳过 |
| `2` | 规格、配置或命令行参数错误 | 修正输入参数或 JSON Schema 后重跑 |
| `3` | 非 strict 下无 `FAIL`，但存在 `INCONCLUSIVE` / `ERROR` | 不得当作通过，须补齐输入或排查配置漂移 |

- **严禁假修复**：禁止通过删除器件、关闭规则、放宽容差、替换配置文件或手工篡改基线来“换绿”。
- **必须核对的判定字段**：自动化判定须同时检查退出码、`overall_status`、`coverage_status`，以及修复核验场景下的 `verdict`。
- **受控自动修复**：`apply-fix` 仅覆盖窄范围 `safe` 动作且优先输出副本/强制备份；复杂改板应通过官方 API 或人工修改后复跑 `regression`。

## 4. MCP 只读服务与 EDA 画布直连桥

在支持 stdio MCP 的宿主（Claude Code、Codex、Cursor、Antigravity 等）中配置 13 个只读工具：

```json
{"mcpServers":{"eprj3-doctor":{"command":"eprj3-doctor","args":["mcp"]}}}
```

在嘉立创 EDA 专业版中实时联动面板与画布一键定位：

```sh
# 随包演示工程（仅绑定 127.0.0.1，只读 GET/OPTIONS + 随机令牌鉴权）
eprj3-doctor bridge --demo

# 指定本地工程目录与验收规格
eprj3-doctor bridge ./work/board-after \
  --spec ./acceptance/design-tests.json \
  --baseline ./acceptance/baseline.json
```

将终端打印的 `http://127.0.0.1:<port>#<token>` 粘贴到扩展「直连本地引擎」面板，即可同步完整 13 规则体检、声明式回归与 PCB 画布定位。

## 5. 适用边界

- **非完整签核**：核心引擎执行确定性设计约束回归与有限几何预检，**不替代**官方完整 DRC/DFM、电气仿真、热/EMC 分析或制造签核。
- **E007 / E008 默认关闭（opt-in）**：需在配置文件中显式开启；E008 仅对声明支持的完整可建模铜形建图，超出子集的对象（如 `POLYGON`、槽孔焊盘、`CENT` 圆弧、未覆铜铺铜）保守标为 `indeterminate`，不输出推测性告警。
- **模型不参与判定**：AI Agent 可调用本工具生成规格或解释结果，但 `PASS / FAIL / INCONCLUSIVE` 始终由确定性引擎计算。
- **脱敏原则**：提交 Issue、日志或诊断包前须移除未公开工程、密钥与本地私密路径。
