# Verified Fix 验收语义迁移说明（RC1 → RC2，P0-1）

> **历史归档（RC2，仅追溯）｜不作为当前验收口径。** 该迁移已进入后续版本。当前正式版为 **v1.0.0**（1,263 项离线测试、failed=0 / errors=0、13 条规则、18 种断言、13 个只读 MCP 工具、10/10 模型核心兼容），请以 [根 README](../README.md)、[v1.0.0 评委指南](JUDGES_GUIDE.md) 与 [目标验收表](../ACCEPTANCE.md) 为准。

> 适用版本：RC2（rc2-dev 分支）。冻结基线 rc1=0aef1b5 行为保留为历史证据；本说明描述 RC2 的**有意行为变更**与兼容边界。
> 驱动来源：第六轮评审 GPT-6.3A 对 6669b1f 的独立实测（`tests/fixtures/sch-pcb-mismatch/project`，before==after）。

## 1. 问题复现（RC1 / 6669b1f 实测）

| # | 调用 | RC1 结果 | 问题 |
|---|---|---|---|
| 1 | 不指定目标 | PASS_WITH_REMAINING，resolved=0，remaining=2 | 普通比较，可接受但缺无操作标识 |
| 2 | scope 指定存在问题的 C3 | FAIL | 正确 |
| 3 | scope 指定**不存在**的 C33 | **PASS_WITH_REMAINING，scoped_zeroed=true** | **缺陷：空命中被当成范围已归零** |
| 4 | 正常工程 + 不存在位号 C33 | **PASS** | **缺陷：不存在目标被当成修复成功** |

根因：`scope_unmet = scope is not None and not scoped_zeroed`，而 `scoped_zeroed` 仅对 after-findings 做 scope 过滤——不存在的目标空命中 → `scoped_zeroed=True` → 不触发 FAIL。

## 2. RC2 修复后实测（同输入）

| # | 调用 | RC2 verdict | verdict_reason | mode | scoped_zeroed | all_targets_found |
|---|---|---|---|---|---|---|
| 1 | 不指定目标 | PASS_WITH_REMAINING | remaining_findings | comparison | false | true |
| 2 | C3 | FAIL | scope_unmet | targeted_acceptance | false | true |
| 3 | C33 | **FAIL** | **scope_target_not_found** | targeted_acceptance | **false** | **false** |
| 4 | good+C33 | **FAIL** | **scope_target_not_found** | targeted_acceptance | **false** | **false** |

**核心不变量：指定目标不存在不能被解释为目标修复成功。**

## 3. 有意行为变更（迁移重点）

| 场景 | RC1 | RC2 | 迁移动作 |
|---|---|---|---|
| scope 含不存在位号（坏板） | PASS_WITH_REMAINING / scoped_zeroed=true | **FAIL** / scope_target_not_found / scoped_zeroed=false | 不再把 `scoped_zeroed` 单独当成功依据 |
| scope 含不存在位号（好板） | PASS | **FAIL** / scope_target_not_found | 同上 |
| scope 含未实现规则 id | 空命中→PASS/PWR | **FAIL** / scope_target_not_found | 校验规则 id 有效性 |
| 空 scope `{}` / 两列表皆空 | 视为「匹配全部」的目标化验收（坏板 FAIL） | **普通比较** mode=comparison（坏板 PASS_WITH_REMAINING）；`scoped_zeroed` 仍=zeroed | 普通比较请省略 scope 或传 `{}`；语义更清晰 |
| coverage_status=MINIMAL（空/解析失败工程） | 可能 PASS | **INCONCLUSIVE** / coverage_minimal | 空工程不得与好板同绿 |
| 目标位号落在板级关联不明集合 | 可能 PASS | **INCONCLUSIVE** / target_association_unknown | 关联不明→无法验证 |

**未变更（兼容）**：所有旧字段保留；合法真实目标的验收判定不变；`scope=None` 普通比较判定不变；findings_only（缺 IR）直调路径保留；MCP 只读契约不变；`isError=(verdict==FAIL)` 不变。

## 4. 新增结构化字段（只增不改旧字段）

- `mode`：`comparison`（普通工程比较）| `targeted_acceptance`（明确目标修复验收）。
- `verdict_reason`：主因代码（`scope_target_not_found` / `scope_unmet` / `unexpected_changes` / `new_findings` / `context_mismatch` / `coverage_regression` / `topology_changed` / `coverage_minimal` / `target_association_unknown` / `unverified_electrical_changes` / `remaining_out_of_scope` / `remaining_findings` / `no_op_clean` / `resolved_clean` / `semantic_verification_required`）。
- `no_op`：前后工程实质未变（无语义增删改且无 resolved/new）。
- `fix_performed`：**修复是否真实发生** = `resolved>0 且上下文一致 且非删器件`。仅关规则/换 Profile/删器件使告警消失 → false（不得冒充修复）；合法修复即使伴随无关风险仍 true（保留真实变化）。**`no_op=true` 且 `fix_performed=false` 是「无操作健康态/重复验收」，不得表述为「本次成功修复了一个问题」**。
- `progress`：`{before_total, after_total, resolved, remaining, new}` 实际修复进展。
- `scope_analysis`：
  - `match_mode`：`any`（并集，默认）| `all`（交集）；`requested` 含 `rule_ids/designators/match_mode`；
  - `targets[]`：逐目标 `{kind, value, exists_in_before, before_findings, after_findings, resolved, status}`（**目标修改前匹配情况**；`status=no_original_violation` 表示目标真实存在但原本无违规）；
  - `all_targets_found` / `missing_targets[]`：目标存在性；
  - `before_matched` / `after_matched` / `resolved_in_scope` / `remaining_in_scope` / `new_in_scope`：范围内多集差；
  - `target_satisfied`：**目标是否满足** = `all_targets_found and scoped_zeroed and 上下文一致 and 非删器件`；**配置上下文不一致（关规则/换 Profile）/删器件刷零/覆盖不足（INCONCLUSIVE）时强制 false**（无法核验或假修复不得声称满足）。与 `fix_performed`（修复发生）、`verdict`（整体验收）三概念独立：合法修复+无关风险可 fix_performed=true/target_satisfied=true 但 verdict=FAIL。

## 5. 调用方迁移建议

1. **判成功以 `verdict` 为准**，辅以 `scope_analysis.target_satisfied`；不要单独依赖 `scoped_zeroed`（目标不存在时 RC2 已置 false）。
2. 目标化验收前先确认目标真实存在：读 `scope_analysis.all_targets_found` / `missing_targets`；不存在则修正位号/规则 id 后重试。
3. 区分「无操作」与「真修复」：`no_op=true` 且 `fix_performed=false` 表示前后未变（重复验收已修好工程、或目标原本无违规，属正常 PASS+no_op_clean）；**指南/报告/基准不得把该状态描述为「成功修复了一个问题」**。真修复看 `fix_performed=true` 且 `progress.resolved>0`。
4. `INCONCLUSIVE` 表示覆盖不足/无法验证，**不得当 PASS**；按 `verdict_reason` 补齐覆盖或人工复核。
5. 普通工程比较省略 `scope`（或传 `{}`）；明确目标验收传真实 `rule_ids`/`designators`。
6. **多条件 scope 默认并集（`match_mode=any`）**：`{rule_ids:[E005],designators:[R1]}` 匹配「所有 E005 或 R1」，**不是「仅 R1 的 E005」**。需交集请显式 `match_mode=all`。详见 §7。

## 6. 回归证据

- 新增 `tests/test_verify_scope.py`：36 用例（评审 12 类场景 + GPT 四实测 + 旧接口兼容 + MCP 契约 + match_mode 并集/交集/空交集/部分命中/跨板多位号/空白归一/findings_only MINIMAL/无操作 vs 真修复）。
- 全量核验（RC2 现版本，区分离线与全量）：**offline 373/372 过/1 skip + official-validator 3/3 = ALL 376/375 过/0 失败/0 错误/1 skip**（Windows symlink 环境性）。**离线基线 252 项零回归、旧测试零改动**；RC2 相对 RC1（全量 255）新增 121 项。
- 复现命令：`python -m unittest tests.test_verify_scope -v`；全量 `python scripts/verify.py --offline`。

## 7. scope 多条件匹配语义（中期复测新增）

- `match_mode=any`（**默认，旧接口兼容**）：finding 命中 `rule_ids` **或** `designators` 任一即在范围内（并集）。
- `match_mode=all`：finding 须**同时**满足已给出的 `rule_ids` 与 `designators` 条件（交集；某类为空视为不限）。
- 例：sch-pcb-mismatch（E005×2：C3/C99）下 `{rule_ids:[E005],designators:[C3]}`：
  - `any` → `before_matched=2`（C3+C99 的 E005）；
  - `all` → `before_matched=1`（仅 C3 的 E005）。
- **Agent 误读风险**：默认并集下「检查 R1 的 E005」会被理解为「所有 E005 或 R1」。需要交集语义时**必须显式 `match_mode=all`**；MCP 工具描述/本指南/Agent 指南均已注明。
- 位号/规则 id 做空白归一（strip），与 IR 侧对齐，避免合法目标因前导/尾随空格误判 `scope_target_not_found`。
- `findings_only`（缺 IR）路径：`coverage_status=MINIMAL` 同样触发 INCONCLUSIVE（不再以 has_ir 为前提）；但缺 IR 时位号存在性以 findings 出现为证据，「真实但无违规的位号」与「不存在位号」不可区分，统一保守判 FAIL（不产生假成功）。MCP 恒带 IR，产品面不受此保守取向影响。
