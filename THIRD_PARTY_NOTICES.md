# 第三方来源与许可声明（RC3）

> 原则：未经许可的完整第三方工程不 vendor 进仓库。署名 MIT 许可的测试 fixture 保留许可全文；
> 大型真实工程仅作可选外部验证（skipUnless），报告附来源/许可证/检索时间，不随仓库再分发完整工程。

## 随仓库再分发（署名许可）

### tests/fixtures/typec-breath-led（typec_555_breath_led）
- 来源：agent-eda-flow（easyeda 官方 AI 硬件开发示例集）
- URL：https://github.com/easyeda/agent-eda-flow
- 子目录：examples/case1-555-typec-breath-led/board_eprj3
- 许可：**MIT License, Copyright (c) 2026 Jeason Liu (linxi27667)**（许可全文见 fixture 内 NOTICE.md）
- 用途：RC3 设计测试自包含 fixture；A/B/C/D 变体由脚本/测试在临时目录派生，不另行 vendor。

### tests/fixtures/good-board 等（eprj3-example）
- 来源：easyeda-format-skill / easyeda-eprj3-format 官方示例工程（RC2 已纳入）。
- 用途：解析/规则/体检回归 fixture。官方公开示例。

## 不随仓库再分发（可选外部验证，仅来源引用）

| 工程 | 来源 URL | 许可 | 用途 |
|---|---|---|---|
| prompt-badge-4layer | https://github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai @84560a0 board/rev3-4layer | 官方示例（未附 LICENSE） | 已布线四层旗舰演示/性能/硬件约束集成测试（skipUnless 外部源） |
| STM32Ruler | https://github.com/klxf/STM32Ruler_Demo.eprj3 @b8485fc | 未声明 | 异形板框真实工程浏览器验收（可选） |
| RealPassKeyBand | https://github.com/dfsmhfj/RealPassKeyBand @a60aec0 | 未声明 | 真实工程浏览器验收（可选） |

获取方式见 docs/real-projects-manifest.json（含 revision/sha256/retrieved_at/reproduction_command）。
这些完整工程**不提交进本仓库**；相关测试在外部源缺失时 skip（不计为 PASS），文档明确标注。

## 物料规格数据（事实性公开数据）
- docs/rc3/evidence/material-snapshot/lcsc-resistors.json：立创商城公开产品页（C23186/C23189/C25804）
  的 factual 物料参数（型号/阻值/容差/封装），含来源 URL 与查询时间。属事实数据引用，非工程再分发。
  - https://www.lcsc.com/product-detail/C23186.html （0603WAF5101T5E 5.1kΩ）
  - https://www.lcsc.com/product-detail/C23189.html （0603WAF5601T5E 5.6kΩ）
  - https://www.lcsc.com/product-detail/C25804.html （0603WAF1002T5E 10kΩ）

## 隐私与密钥
- 源码与证据不含 API 密钥/个人信息；AI 密钥仅从环境变量 EPRJ3_AI_API_KEY 读取（不落仓库）。
- 交付文档已清理本机绝对路径（用 <repo>/<demo>/<flagship> 占位符）；历史运行记录保留原始事实。