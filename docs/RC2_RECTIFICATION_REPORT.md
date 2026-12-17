# RC2 第六轮独立校验整改报告（CONDITIONAL PASS → 整改完成）

> **历史版本记录（RC2，2026-12-16）｜不作为当前口径。** 本整改报告中的 376、373、255 项测试等均为 RC2 历史数字，仅保留追溯。当前 CC1 口径为 686 项测试（685 通过 / 1 平台跳过 / 0 失败）、11 条规则、18 种断言、13 个只读 MCP 工具，见 [根 README](../README.md) 与 [CC1 目标验收表](final/product/ACCEPTANCE_TABLE.md)。

> 日期：2026-12-16。工作树 `<repo>`（分支 rc2-dev，rc1=0aef1b5 保留）。
> 范围：仅修复 GPT-6.3A 独立校验发现的问题，不新增无关功能；暂不重复付费模型调用；**暂不 commit/push/tag，等待最终确认**。

## 0. 整改后总验证

- `python scripts/verify.py --all`：**offline 373/372 过/1 skip + official-validator 3/3 = ALL discovered=376 / passed=375 / failed=0 / errors=0 / inconclusive=0 / skipped=1**（Windows symlink 环境性）；离线 PASS、官方格式集成 PASS、证据完整性 ARCHIVED 匹配、非测试 FAIL=0、退出码 0。
- `python scripts/verify_evidence.py`：**OK（210 文件；raw=182 / regenerable=28；compat matrix complete）**。
- `git diff --check`：**退出码 0，无 whitespace 错误/冲突标记/CRLF 警告**。
- 专项回归（本轮新增）：test_target_rule_execution 10 + test_evidence_integrity 8 = 18 全绿；合并 test_verify_scope 36 + test_w002_instance_attr 7 共 61 全绿。

## 1. P0-1 目标规则未执行却验收 PASS（新发现缺陷）

**复现（修复前）**：
- A：sch-pcb-mismatch 副本工程配置关闭 `sch_pcb_consistency`，before==after 同关闭配置，`verify_fix(scope={rule_ids:[E005]})` → **PASS/no_op_clean/target_satisfied=true**（E005 未执行，原位号错误仍在）。
- B：good-board 默认配置自比，`scope={rule_ids:[W005]}`（testpoint_coverage 默认 disabled）→ **PASS/no_op_clean/target_satisfied=true**。

**修复**（`fix_contract.py`）：新增 `_rule_execution_by_id`/`_target_execution_status`，从 coverage.rules 取 rule_id→执行状态（executed/na/disabled），无 coverage 时按 context.enabled_rules 推断。逐 rule_id 目标补 `execution_before/execution_after`，区分**存在/启用/实际执行/适用/无违规**：
- 目标规则前后均 **disabled** → `INCONCLUSIVE/target_rule_disabled`，target_satisfied=false。
- 目标规则前后均 **na**（无适用对象/缺必要输入）→ `INCONCLUSIVE/target_rule_na`，target_satisfied=false。
- 修改前启用、修改后关闭（或反向）→ 上下文不等 → **FAIL**（不掩盖）。
- **仅检查 scope 内目标规则**，无关规则 disabled 不阻断其他目标正常验收。
- 目标规则实际执行且无违规 → 合法 PASS/no_op_clean（status=no_original_violation）。

**回归**（`tests/test_target_rule_execution.py`，10 用例，先失败后修复）：复现 A/B、前启后关 FAIL、无关 disabled 不阻断、执行无违规合法 PASS、多目标 any/all 部分关闭、NA 规则、单侧关闭、真修复+无关关闭。修复后 10/10 绿。
修复后复现 A/B 均 → **INCONCLUSIVE/target_rule_disabled/target_satisfied=false**。

## 2. P0-2 证据完整性覆盖扩展

**问题**：原 checksums.sha256 75 条全匹配，但 rc2- 条目 0、agent_blind 条目 0。
**修复**（`scripts/verify_evidence.py`）：
- TARGETS 扩展纳入 RC2 闭环运行日志、rc2-drc-crosscheck 原始 DRC、rc2-inspector-* 宿主输出、benchmarks/agent_blind/results（真实 Agent 记录+评分）、rc2-html-sample、rc2-real-projects。
- 区分**原始证据（固定哈希 182）**与**可再生成产物（28，REGENERABLE_PREFIXES）**。
- 新增 `detect_duplicate_paths`（重复路径检测）；evaluate 支持 MISSING/MISMATCH/UNTRACKED/DUPLICATE_PATH/MANIFEST_ABSENT。
- `--write` 重生成清单：**210 文件（rc2-/agent_blind 条目 135，原 0）**；**RC1 历史证据保留不覆盖**。
- 负向测试 `tests/test_evidence_integrity.py`（8 用例）：缺失/篡改/未登记/重复路径/清单缺失/分类，全绿。

## 3. P0-3 Agent 盲测证据可移植性

**问题**：10 份 graded 的 raw_evidence 指向本机绝对路径 `<runs_root>\taskXX\record`，异机不可访问。
**修复**：
- `scripts/archive_blind_records.py`：10 份原始记录脱敏（绝对路径→`<workdir>/<repo>/<workroot>/<userhome>` 占位符，**0 残留**）入库 `benchmarks/agent_blind/results/real_agent/records/taskNN/`（仓库相对路径），含 task/tool_calls/conclusion/必要原始输出（如 verify_fix_raw.json）。
- 每任务附 `meta.json`：宿主/模型（teleagent-proxy/qwen4-max）/Python 3.11.9/平台/独立性声明/已知限制，**仅记录已知事实，不编造缺失元数据**（运行时间取记录文件真实 mtime）。
- graded.raw_evidence 改仓库相对路径 `records/taskNN`。
- `scripts/reverify_blind_records.py`：从独立目录重核全部 10 份 → **grade_passed=10 / independence_sufficient=10 / tool_calls_total=40**（与本机记录调用数匹配）。**评分通过**与**独立性证据充分程度**两维度分列。

## 4. P1-1 DRC 表述整改

**问题**：12 份官方原始 DRC state 均 failed、failedItems 均 0，仍有 17～19 条非目标违规。
**核实**：每案 totalCount 17～19；全 12 案合计 `No Connection`×203、`Netlist Error`×12（非目标），目标 `Safe Spacing` 仅 7。
**整改**（`docs/DRC_CROSSCHECK_EXTENDED.md` 顶部范围声明 + 交付报告 §10）：明确此为 **E006 指定对象级（LINE↔LINE 间距）对照，非整个工程官方 DRC 全通过**；state=failed 由非目标违规触发、failedItems=0 表示检查项未失败；**5TP/4TN/1 边界/2 范围外口径仅针对目标间距对象对**，不宣传普遍 100%；非目标违规如实保留 drc-raw.json。

## 5. P1-2 文档统计与 Git 规范

- **统计统一**：交付报告过时数据已正——RC2 相对 RC1 新增测试 **121 项**（scope 36 + agent 17 + html 18 + W002 7 + target_rule 10 + evidence 8 + fix_semantics 7），**全量 376**（offline 373 + 集成 3；RC1 全量基线 255）；旧「44/27/330/351」已全部更新，区分离线 373 与全量 376。
- **仓库级换行策略**：新增 `.gitattributes`（`* text=auto eol=lf` + 二进制例外 + `tests/fixtures/** -text`），证据/源码/文档/脚本 LF 规范化，消除跨平台 sha256 失配；**fixture 保留原始字节（含既有 CRLF blob）不归一，避免全文件 diff 噪声**（误改的 fixture 已 `git checkout` 恢复，0 改动）；**不修改共享 Git 配置**（core.autocrlf 仅工作树局部，.gitattributes 为仓库级）。
- **未跟踪文件清理**：201 个未跟踪文件（展开）全部为 RC2 交付物，**无 __pycache__/.pyc/.log/.tmp/npm-cache/运行目录残留**（.gitignore 已覆盖）；RC2 证据中本地路径与 PowerShell 噪声已脱敏（28 文件，0 残留绝对路径）。

## 6. 待提交范围统计（暂不提交，等待确认）

- **已跟踪修改 11 文件**：src 6（cli/fix_contract/mcp_server/project_parser/reporter/rules）+ docs 3（DRC_CROSSCHECK_EXTENDED/REAL_PROJECT_SCAN/real-projects-manifest）+ evidence/checksums.sha256 + scripts/verify_evidence.py。**fixture 全部恢复原件（0 改动）**。
  - src diff vs rc1：6 文件 **+655/-33**（fix_contract +321 含目标规则执行语义）。
- **未跟踪新增 201 文件**：benchmarks/agent_blind 112（含 10 份脱敏记录）、docs/rc2-closed-loop 29、docs/rc2-drc-crosscheck 24、docs/rc2-real-projects 10、docs/rc2-html-sample 7、docs 3 指南/报告 + baseline + 3 inspector、scripts 4、src/html_report.py 1、tests 6、.gitattributes 1。
- `git diff --check`：0 错误。

## 7. 仍未执行 / 环境阻断 / 遗留局限

- **未执行（等待最终确认，避免重复付费）**：模型矩阵 RC2 同版本付费重跑 + compat-manifest 锚点更新；净室全新克隆复测；MCP 多宿主消费验证。**本轮未 commit/push/tag**。
- **遗留局限**（见交付报告 §9）：W002 正则接受私有码不区分料费；W001/E001 保守启发需客户端目检；DFM 窄口径；铺铜/ARC/阻抗/串扰不覆盖；lceda 后端仅 move_silkscreen 验证。
- 真实 Agent 盲测单一模型路由（qwen4-max），未跨多宿主（独立性证据已充分，但宿主多样性待补）。

## 8. 结论

P0-1/P0-2/P0-3 + P1-1/P1-2 五项整改完成并有回归/实证；全量测试 358 零失败（offline 373 + 集成 3）、证据完整性 210 文件匹配、git diff --check 干净。**第六轮技术质量门正式通过（GPT 最终独立复核 PASS），等待负责人确认后提交并执行冻结前一次性复测（模型矩阵/净室/多宿主）。**

## 9. 冻结前收尾两项（最终独立复核反馈）

### 9.1 验收辅助字段语义一致性

**复现**：before=sch-pcb-mismatch 原始，after=同工程关闭 sch_pcb_consistency，scope={rule_ids:[E005]} → verdict=FAIL/context_mismatch（正确），但 `target_satisfied=true`、`fix_performed=true`（误导）。

**修复**（`fix_contract.py`）：区分**修复发生 / 目标满足 / 整体验收通过**三概念——
- `fix_performed = resolved>0 且上下文一致 且非删器件`：仅关规则/换 Profile/删器件刷零 → false；合法修复即使伴随无关风险仍 true（保留真实变化，不粗暴将所有 FAIL 置「从未修改」）。
- `target_satisfied = all_targets_found 且 scoped_zeroed 且上下文一致 且非删器件`：配置上下文不一致/删器件/覆盖不足（INCONCLUSIVE）→ false。
- `resolved`/`semantic_changes`/`deleted_objects` 等原始差异事实始终保留。
- 同步 MCP verify_fix 描述、HTML 报告（统计区三概念 legend + 横幅）、AGENT_QUICKSTART §7、迁移文档 §4。

**回归**（`tests/test_fix_semantics.py`，7 用例，先失败后修复）：关规则/删器件/换 Profile/正常修复/健康无操作/部分修复/修复同时引入风险，全绿。修复后复现 → fix_performed=false、target_satisfied=false、resolved 保留。

### 9.2 Git 完整暂存检查（独立临时索引）

**方法**：`GIT_INDEX_FILE` 指向独立临时索引，`git read-tree HEAD` + `git add -A` 模拟完整检出暂存，**不污染真实暂存区**。

**根因与修复**：
- 历史 fixture 的 HEAD blob 实为 **LF**；初始 autocrlf=true 检出使工作树呈 CRLF，纯换行差异（GPT 所见 294 文件 57008/57008）。将 fixture/闭环工程副本工作树规范回 LF 匹配 blob → **fixture 暂存差异 0**。
- `.gitattributes` 精确化：需保字节路径（`tests/fixtures/**`、`docs/eda-evidence/**`、`docs/ai-runs/**`、`docs/verify-evidence/**`、`docs/closed-loop/**`、`docs/rc2-drc-crosscheck/**`、`docs/rc2-closed-loop/{before,after}-project/**`）用 **`binary`（=-text -diff）**，禁换行转换/文本 diff/whitespace 检查，保持原始真实性；其余新文本 `* text=auto eol=lf`。
- 新增 Inspector 证据行尾空白已清理；闭环 intro.md 恢复 fixture 原件。

**验收（独立临时索引实测）**：
- 历史 fixture 暂存内容与换行变化：**0**。
- 模拟 `git diff --cached --check`：**退出码 0**（无 whitespace 错误）。
- 真实工作树 `git diff --check`：**退出码 0**。
- 重新检出后证据：**210 项匹配**（verify_evidence OK，raw 182/regenerable 28）。
- 全量测试：**ALL 376/375 过/0 失败/0 错误/1 平台 skip**（offline 373/372 + official-validator 3/3）。

### 9.3 最终候选提交文件统计（暂不提交，等待本人确认）

- **总计 214 文件**：benchmarks 112（含 10 份脱敏盲测记录）、docs 81（指南/报告/迁移 + RC2 闭环/DRC/Inspector/HTML/真实工程证据）、scripts 5、src 7、tests 7、evidence/checksums.sha256 1、.gitattributes 1。
- src vs rc1：**7 文件 +1497/-33**（含 html_report.py 新增）。
- 历史 fixture：**0 改动**；原始证据字节经 binary 属性保持。
- **未 commit/push/tag**；模型矩阵付费重跑/净室/多宿主验证待最终确认后一次性执行（待办 #14）。

### 9.4 最终文档更正与发布就绪（GPT 第六轮最终复核 PASS 后）

- **统计更正**：区分离线与全量——`verify --all` 实测 **offline 373/372 过/1 skip + official-validator 3/3 = ALL 376/375 过/0 失败/0 错误/1 skip**。此前误把离线 373 当全量，已统一修正交付报告/整改报告/迁移文档。**RC2 相对 RC1（全量 255）新增 121 项测试**。README/ACCEPTANCE/JUDGES_GUIDE 的 255/252/12/27 为 **RC1 历史基线**（rc1 标签口径），按发布流程第三阶段经负责人确认后统一更新为 RC2 口径。
- **拟提交文件审查**：214 文件终扫——**密钥 0 / 本机绝对路径 0 / 无关残留 0**（pycache/log/node_modules 均无）；盲测记录已脱敏可移植；runner/archive 脚本默认路径改通用可配置（不硬编码本机路径）；原始证据字节经 binary 属性保持。
- **发布就绪**：第一阶段候选冻结准备完成（文档已正、文件已审、暂存检查通过）。**commit rc2-dev / 推送 / 打 RC2 tag 均须项目负责人明确确认后执行**；rc1=0aef1b5 历史标签保留。
