# 演示样例署名与许可

## samples/typec-breath-led（typec_555_breath_led，555+Type-C 呼吸灯板）
- 来源项目：agent-eda-flow（easyeda 官方 AI 硬件开发示例集）
- 来源 URL：https://github.com/easyeda/agent-eda-flow
- 子目录：examples/case1-555-typec-breath-led/board_eprj3
- 许可证：MIT License, Copyright (c) 2026 Jeason Liu (linxi27667)
- 用途：案例一（采购物料三方不一致）与案例二（J1 连接器偏移 1.2mm）的派生源。
- 完整署名与 MIT 全文见 samples/typec-breath-led/NOTICE.md（再分发必须保留）。

## samples/sch-pcb-mismatch
- 来源：仓库内测试 fixture，源自 easyeda 官方公开示例工程 eprj3-example
  （easyeda-format-skill / easyeda-eprj3-format，见仓库 THIRD_PARTY_NOTICES.md）。
- 用途：案例三（AI 假修复拦截）的派生源；原始 fixture 只读。

## samples/material-snapshot/lcsc-resistors.json
- 立创商城公开产品页的事实性物料参数（型号/阻值/容差/封装），含来源 URL 与查询时间：
  - https://www.lcsc.com/product-detail/C23186.html （0603WAF5101T5E 5.1kΩ）
  - https://www.lcsc.com/product-detail/C23189.html （0603WAF5601T5E 5.6kΩ）
  - https://www.lcsc.com/product-detail/C25804.html （0603WAF1002T5E 10kΩ）
- 属事实数据引用，非工程再分发；快照带内容哈希，判定不联网。

## 受控构造声明
演示副本（before/after、A/B/C/D 等变体）由启动层脚本从上述署名 fixture 派生到
用户本机独立工作目录（%LOCALAPPDATA%/EPRJ3DoctorStudio/workspaces/demos），
为**受控构造的实验性质错误案例**，provenance.json 明确标注；原始 fixture 只读，
与用户工程严格隔离。所有 PASS/FAIL 由核心引擎实时执行，非预置结果。