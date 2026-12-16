# RC3 第一轮独立评审整改报告

> 针对评审 P0-1 / P0-2 / P1 逐项整改，全部附真实运行证据。保留 RC2 稳定版与独立 rc3-dev 工作树。

## P0-1 基线绑定假 PASS — ✅ 已修复

**根因**：`run_design_tests` 仅把绑定错配记为 warning，不阻断；且直接用 `baseline["snapshot"]`
而不重算内容哈希，导致篡改快照（保留旧哈希）可假 PASS。

**修复**（`baseline.py` + `design_tests.py`，Studio/CLI/MCP/HTML 共用 `run_design_tests`）：
1. 新增 `verify_baseline_integrity(baseline, expected_sha256)`：对实际 snapshot 重算 semantic_sha256，
   校验①重算值==基线登记值（完整性）②重算值==规格/CI 绑定值（绑定信任）。
2. `_check_baseline_trust`：基线完整性错误 / 绑定错配 / regression 的 before_ir 绑定错配 /
   有绑定却无基线 → 一律阻断，返回 **ERROR + exit 2**，strict=false 也不 PASS。
3. 绝不修改/重生成已绑定基线。
4. 区分基线完整性（内容 vs 登记哈希）与外部信任锚点（CI 独立保管）。
5. CLI `--expect-sha256` / MCP `expected_baseline_sha256`：调用方/CI 独立指定预期摘要，
   防配套文件同时被换。

**两个反例修复后真实结果**（`scripts/rc3_p0_1_repro.py` → evidence/p0-1-baseline-fix/repro-results.json）：
| 案例 | 修复前 | 修复后 |
|---|---|---|
| 正常基线 + 真实位移 | FAIL exit1 | FAIL exit1（信任校验通过） |
| 反例A：绑定 sha=64零，strict | PASS/FAIL（假） | **ERROR exit2 阻断**，trust_errors=[binding_sha256_mismatch] |
| 反例B：篡改快照 J1 x_mm 保留旧 sha | PASS 6/6（假） | **ERROR exit2 阻断**，登记 5bb7c1d2≠重算 9a86137b，trust_errors=[baseline_content_hash_mismatch, binding_sha256_mismatch] |
| CI 预期摘要正确 | — | FAIL exit1（真实违规） |
| CI 预期摘要错误 | — | ERROR exit2 阻断 |

**回归测试**：`tests/test_baseline_integrity.py` 12 项（两反例先固化为失败测试再修复）+ 结构/版本/缺字段/损坏哈希/错误绑定/regression 绑定/CI 锚定/无基线绑定。

## P0-2 测试集成 — ✅ 已修复
- `test_agent_ux.py:117` 与 `test_mcp.py` 工具数断言升级为兼容契约：原 6 工具名称/输入输出保留，
  新增 5 工具 schema 完整、无重名、只读。总数 11。
- `test_mcp_design.py` 导入兼容两种发现模式（`tests.*` 包 / verify.py discover 顶层）。
- **统一入口实测**：`python scripts/verify.py --integration` →
  **454 discovered / 453 passed / 0 failed / 0 errors / 1 平台 skip**（offline 451 + 官方校验器 3）。
  评审所见 1 failed / 1 error 已清零。

## P1 视觉整改 — ✅ 已完成（真实截图验证）
1. **工程树 undefined/undefined** → 修复 devices/footprints 字典取键计数，现示「器件库/封装库 24/5」。
2. **标签重叠** → canvas.js `_resolveLabels` 垂直避让 + 测量引线；基线位置/实际偏移/容差/T001 FAIL 分层不重叠。
3. **核心失败指标** → 检查器红色横幅「1.200mm 实际位移 · 允许0.050mm · 超出1.150mm · 达允许值24倍」；
   机器字段/结构化证据改为可折叠 `<details>`。
4. **口径分离** → 底部问题列表「口径分类：体检告警9 设计测试1 · 各类数字独立统计不可相加混读」+ 分类标签
   （解析警告/体检告警/设计测试/修改影响）。
5. **已布线旗舰工程** → prompt-badge-4layer（295器件/2855走线/四层），J1 Type-C 板边机械约束，
   after-moved +Y 2mm：no_new_findings PASS（无新增错误）+ position_unchanged FAIL。
   `scripts/rc3_flagship_prepare.py`，截图 evidence/flagship-*.png。case1 保留为最小复现案例。
6. **表述纪律** → DEMO_SCRIPT 明确「常规体检无新增错误，但违反机械位置约束」；
   9 条已有 W001 告警不得描述为归零。

## MCP 11 工具实际调用验证
原 6（check_project/parse_project/validate_project/list_rules/suggest_fixes/verify_fix）+
新 5（inspect_baseline/validate_test_spec/run_design_tests/compare_designs/explain_test_failure）。
`tests/test_mcp_design.py` 9 项真实 stdio 会话端到端通过；Agent 实验全程经 MCP 调用。

## Agent 自然语言生成实证
`scripts/rc3_agent_experiment.py`：qwen4-max（本地反代免钥）从自然语言生成 6 条规格 →
MCP 校验 → before PASS 6/6 → after-moved FAIL 5/6 → explain → 修正 PASS 6/6，闭环=True。
归档 evidence/agent-experiment/（模型请求响应/规格/三次结果/解释/日志）。

## 最新工作台截图
evidence/fixed-*.png（修复后主链路+三尺寸）、evidence/flagship-*.png（已布线旗舰）、
evidence/report-html.png（离线 HTML 报告）。全部 CDP 真实 Chrome 采集，0 控制台错误。