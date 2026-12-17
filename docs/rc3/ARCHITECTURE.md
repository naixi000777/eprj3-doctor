# EPRJ3 Doctor Studio RC3 — 架构

> **历史版本架构记录（RC3）｜不作为当前口径。** 文中“原有 373 项离线测试”等为 RC3 开发阶段的 RC2 基线历史数字。当前 CC1 验收与矩阵见 [CC1 目标验收表](../final/product/ACCEPTANCE_TABLE.md)、[CC1 多模型实测](../cc1-matrix/README.md)；总入口见 [根 README](../../README.md)。

> 定位：面向嘉立创 EDA 与 AI 硬件开发的工程自动化测试、设计约束与回归验证平台。
> 核心理念：让 PCB 像软件一样拥有自动化测试；让 AI 每一次改板都能被独立验收。
> 核心测试框架无需大模型即可独立运行；模型输出不决定 PASS/FAIL，最终验收来自真实数据与确定性逻辑。

## 分层

```
CLI (cli.py + cli_rc3.py)
  ├─ parse / validate / check / apply-fix / mcp / env        [RC2 既有，零改动语义]
  └─ baseline / spec / test / regression / studio            [RC3 新增]
        │
核心引擎（标准库，零第三方运行时依赖）
  ├─ project_parser.py   .eprj3 → IR（RC3 增量：器件 attrs / 板框 path 几何）
  ├─ baseline.py         语义快照 + 原始文件哈希 + 语义指纹
  ├─ design_tests.py     规格校验 + 10 断言引擎 + 聚合门禁
  ├─ rules.py            11 项确定性体检规则（RC2）
  ├─ fix_contract.py     semantic_diff + verify_fix 四态验收（RC2）
  ├─ coverage.py         覆盖率三态 + 有效配置 SHA256（RC2）
  └─ studio.py           本地 HTTP 服务 + JSON API（仅 127.0.0.1）
        │
前端（studio_static/，原生 JS + Canvas 2D + CSS，零依赖零构建）
  └─ 真实 IR 绘制 PCB 画布 / 双画布对比 / 差异叠加 / 测试创建 / 失败定位
```

## RC3 新增模块职责

- **baseline.py**：`create_baseline` 解析工程生成语义快照；`semantic_sha256` 锚定设计语义；
  `source.file_hashes`/`project_tree_sha256` 锚定字节内容。剔除绝对路径/行号/时间戳，跨目录跨机器可复现。
  快照含 findings 稳定指纹（供 no_new_findings 跨快照对齐）。
- **design_tests.py**：声明式规格（schema_version 1.0）→ 校验 → 逐断言确定性执行 → 聚合。
  无 eval/exec，断言只能映射内置操作。状态 PASS/FAIL/INCONCLUSIVE/ERROR/SKIP；
  聚合优先级 FAIL>ERROR>INCONCLUSIVE>PASS；退出码 0/1/2/3。
- **studio.py**：ThreadingHTTPServer 绑定 127.0.0.1；静态资源仅来自包内目录（防穿越）；
  API 只返回解析后 IR/基线/结果，不暴露任意文件读取或命令执行；写操作仅限受控 spec 路径。
- **cli_rc3.py**：baseline/spec/test/regression/studio 子命令，复用核心引擎。

## 数据流（旗舰闭环）

```
真实 .eprj3 工程 ──parse──▶ IR ──baseline create──▶ baseline.json（语义指纹）
                                              │
工程师/AI 声明设计要求 ──spec init/编辑──▶ design-tests.json（绑定 baseline.sha256）
                                              │
AI/工程师修改工程副本 ──▶ after .eprj3 ──test/regression──▶ 逐断言确定性验收
                                              │
                          FAIL 定位 + 位移向量 + 容差 ──▶ Studio 画布高亮/箭头
                                              │
                          修正 ──▶ 再次验收 ──▶ PASS / 独立复验
```

## 与 RC2 的兼容

- RC2 六工具 MCP 契约、11 规则、Verified Fix 四态、coverage、稳定 finding ID 全部保留。
- parser 仅附加字段（component attrs/value/footprint_title、outline path/geometry），不改既有语义。
- 原有 373 项离线测试语义不变；RC3 新增测试独立文件，不删改既有断言。

## 安全与隐私

- Studio 默认仅 127.0.0.1，不上传工程；POST 体限 8MB；静态目录防穿越。
- 第三方工程不 vendor 进仓库；演示派生副本置于仓库外工作目录，报告附 source_url/license。
- API key 仅环境变量；证据零密钥。
