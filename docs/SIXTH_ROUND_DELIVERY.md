# 第六轮交付报告（RC2 定向优化，供 GPT-6.3A 评审）

> 日期：2026-12-16。分支：`rc2-dev`（工作树 `<repo>`）。
> **冻结基线 rc1=0aef1b5 原始标签与历史证据完整保留**；RC2 在独立工作树开发。
> 战略：让 eprj3-doctor 成为其他 AI Agent 可独立调用、**与生成模型和修改者解耦**的嘉立创工程质量检查与修复验收工具。
> 纪律：不进行无边界功能扩张；不为任务数量降低真实性与验证标准；不虚构实测。

## 1. RC1 与 RC2 版本差异

- 修改前基线：`docs/rc2-baseline-offline.txt`（offline discovered=252 / passed=251 / skipped=1）。
- src 变更（`git diff rc1 --stat -- src/`）：6 文件修改 +588/-33，另新增 `html_report.py`——
  - `fix_contract.py`（+255）：目标化验收语义 + match_mode 并集/交集 + 空白归一 + findings_only MINIMAL + fix_performed（P0-1）。
  - `mcp_server.py`（+171）：structuredContent/outputSchema/分页/compact/coverage 附着 + scope.match_mode（P0-2）。
  - `reporter.py`（+120）：紧凑 JSON + 分页 + fid/next_step（P0-2）。
  - `cli.py`（+65）：json-compact/env/分页参数（P0-2）。
  - `project_parser.py`（+3）/`rules.py`（+7）：W002 实例级 Supplier Part ATTR 合并（P1-5 真实误报修复）。
  - `html_report.py`（新增）：单文件 HTML 差异报告（P1-4）。
- **旧测试零改动**（`git diff rc1 --name-only -- tests/` 仅新增 test_verify_scope/test_agent_ux/test_html_report/test_w002_instance_attr/test_target_rule_execution/test_evidence_integrity）；零第三方依赖保持。
- **证据完整性整改（如实披露）**：`verify --all` 初跑报 7 个 RC1 归档文件 MISMATCH。根因有二：① Windows 工作树 `core.autocrlf=true` 使 LF 规范证据 checkout 成 CRLF（6 文件，git 内容未变）——设工作树 `autocrlf=false` 恢复 LF 规范形后匹配；② `docs/ai-runs/google-adapter-identity.txt` 的登记 checksum 为 **RC1 遗留 stale 值**（该文件 blob 自 5ac97c0 未变、内容为真实 agy 身份证据，但登记值与 LF/CRLF 任一实际哈希均不符）——将该条 checksum 更正为真实 LF 哈希 `f9b6327c…`（更正 stale 登记，非篡改证据；文件内容零改动）。整改后 `verify_evidence.py` **OK**。另：客户端诊断 open 曾改写 silk-over-pad fixture 索引，已 `git checkout` 恢复原件（fixture 零接触）。**P0-2 扩展受管范围**：TARGETS 纳入 RC2 闭环/DRC/Inspector/Agent 盲测/HTML 样例/真实工程，区分原始证据（固定哈希 182）与可再生成产物（28），新增缺失/未登记/重复路径检测 + 8 负向测试；`--write` 重生成清单 **210 文件（rc2-/agent_blind 条目 135，原 0）**，RC1 历史证据保留。**P1-2 换行策略**：新增仓库级 `.gitattributes`（`* text=auto eol=lf`），证据统一 LF，避免 autocrlf 全文件 diff 噪声与跨平台 sha256 失配（不依赖共享 Git 配置）。
- 新增：`tests/test_verify_scope.py`（36）、`test_agent_ux.py`（17）、`test_html_report.py`（18）、`test_w002_instance_attr.py`（7）、`test_target_rule_execution.py`（10）、`test_evidence_integrity.py`（8）、`benchmarks/agent_blind/`（含 10 份脱敏可移植记录）、`src/eprj3_doctor/html_report.py`、`scripts/{render_diff_report,scan_real_projects,archive_blind_records,reverify_blind_records}.py`、`docs/AGENT_QUICKSTART.md`、`docs/VERIFIED_FIX_MIGRATION_RC2.md`、`.gitattributes`、Inspector/闭环/DRC/HTML/真实工程证据。
- 未扩张：无自动布线/铺铜引擎/独立编辑器/通用 Agent/仿真/芯片规则数据库。

## 2. GPT 所发现问题的复现及修复证据

复现（RC1/6669b1f，sch-pcb-mismatch，before==after）与修复后（RC2）对照：

| # | 调用 | RC1 | RC2 | verdict_reason |
|---|---|---|---|---|
| 1 | 不指定目标 | PASS_WITH_REMAINING | PASS_WITH_REMAINING（mode=comparison, no_op=true） | remaining_findings |
| 2 | scope C3（存在问题） | FAIL | FAIL | scope_unmet |
| 3 | scope C33（**不存在**） | **PASS_WITH_REMAINING/scoped_zeroed=true** | **FAIL** | **scope_target_not_found** |
| 4 | 好板 + C33（不存在） | **PASS** | **FAIL** | **scope_target_not_found** |

根因：`scoped_zeroed` 仅过滤 after-findings，不存在目标空命中→true→不触发 FAIL。
修复：`_analyze_scope` 逐目标校验存在性（位号须在 before IR/finding 真实存在；规则须已实现），`all_targets_found=False`→FAIL；`scoped_zeroed` 对不存在目标置 false；新增 mode/no_op/progress/scope_analysis/target_satisfied/verdict_reason。
证据：`tests/test_verify_scope.py`（含 GPT 四复现）；迁移说明 `docs/VERIFIED_FIX_MIGRATION_RC2.md`。

## 3. 新增测试和旧测试回归结果

- 新增 **121 用例**（RC1 全量基线 255 → RC2 全量 376；离线基线 252 → 355）：test_verify_scope **36**（12 类场景 + GPT 四实测 + 旧接口兼容 + MCP 契约 + match_mode 并集/交集/空交集/部分命中/跨板/空白归一/findings_only MINIMAL/无操作 vs 真修复）、test_agent_ux **17**（紧凑 JSON/fid/分页/structuredContent/outputSchema/错误区分/sections/env/只读）、test_html_report **18**（四态/转义/无 CDN/无操作 vs 真修复横幅/match_mode）、test_w002_instance_attr **7**（实例级 Supplier Part 误报修复 + 不变量）、test_target_rule_execution **10**（目标规则存在/启用/执行/适用/无违规，双侧 disabled/NA→INCONCLUSIVE）、test_evidence_integrity **8**（缺失/篡改/未登记/重复路径负向）、test_fix_semantics **7**（修复发生/目标满足/整体验收三概念，关规则/删器件/换Profile/正常/健康无操作/部分/修复引入风险）、test_compat_runner **18**（runner static/ai 分离 mock：正常/认证失败/模型不存在/超时/降级/空响应/模型不匹配/agy 成败/旧日志隔离/假 PASS 回归）。
- 全量核验（区分离线与全量）：**offline discovered=373 / passed=372 / skipped=1** + **official-validator 3/3** = **ALL discovered=376 / passed=375 / failed=0 / errors=0 / inconclusive=0 / skipped=1**（Windows symlink 环境性）。离线基线 252 项零回归、旧测试零改动。
- 12 类场景全覆盖：目标不存在/规则不存在/空scope非法scope/坏板无变化/部分解决/目标解决但无关问题仍在/修复引入非预期修改/删器件刷零/覆盖不足无法验证/健康工程普通对比/重复已完成修复/目标存在但原本无违规。
- 闭环演示回归：text 后端 CLOSED_LOOP **PASS**；fake_fix 正确 **FAIL**。**官方 lceda 对象 API 后端已真实跑通**（`docs/rc2-closed-loop/`：backend=lceda，onlyXYChanged=true，verify PASS/resolved_clean，resolved=1/new=0）。早期一次「no current project」为**环境性瞬态**（残留 closed 会话/工程加载时序），重试后官方后端稳定通过；准确原因已记录。text 后端通过**不等同**官方后端通过——两者本轮均独立实测。

## 4. Agent 直接使用体验前后对比

| 维度 | RC1 | RC2 |
|---|---|---|
| 机器输出 | 完整 JSON（冗长） | `json-compact`/`compact=true`：status+fid+fix_risk+next_step+分页元数据 |
| finding 引用 | 行号/中文 message | 稳定 `fid`（rule_id:subtype:对象身份） |
| 结果消费 | 仅 text | text + `structuredContent`（同构）+ `outputSchema` |
| 错误区分 | isError 混用 | 业务问题(isError+structuredContent) / 执行异常(isError 无 structuredContent) / 非法参数(JSON-RPC -32602) |
| 大型工程 | 全量输出 | limit/offset/rule_id/severity 分页 + parse sections 按需 |
| 环境检查 | 无 | `eprj3-doctor env`（版本/Node/客户端/AI 脱敏/call_order） |
| 接入指南 | 分散 | `docs/AGENT_QUICKSTART.md`（环境→安装→定位→查改验顺序） |
| 只读契约 | 六工具只读 | 保持六工具只读；修改仅副本/强制备份 |

## 5. 真实 Agent 盲测记录及尚未执行项

- 基准：`benchmarks/agent_blind/`，10 类任务（安装/发现/体检/诊断/建议/真实验收/假修复/无效目标/信息不足/异常恢复）；tasks/ 与 answers/ **物理分离**；setup 独立工作目录仅含 fixture+TASK.md（无答案）。
- **script_simulation**：10/10 可解、wrong_conclusions=0（基准自检，**非 Agent 能力证据**）。
- **real_agent**：**10/10 全部完成**（独立 Agent 环境逐项真实执行），全部 task_success=true、wrong_conclusions=0、**human_interventions=0**（Agent 自主修正自身脚本字段命名/类型/PS 编码问题，无人工介入）。task07 假修复判 FAIL（7 调用）；task08 无效目标 C33 判 FAIL/scope_target_not_found；task09 空工程 coverage MINIMAL/INCONCLUSIVE；task10 不存在路径区分执行异常并恢复；task06 真实修复 PASS/fix_performed=true。证据 `results/real_agent/task*_graded.json` + 各 `record/`（tool_calls/conclusion/raw）。
- **尚未执行**：无（10 项均完成）。脚本模拟 10/10 与真实 Agent 10/10 **严格分列**（前者基准自检，后者 Agent 能力证据）。
- 盲测 integrity：独立工作目录仅含 TASK.md+fixture（无 answers）；Agent 解题只读 TASK.md+工具文档，不读答案键；setup/grade 为 harness 操作；fixture 与源文件零修改。
- **P0-3 可移植性**：10 份原始记录已脱敏（绝对路径→占位符，0 残留）入库 `benchmarks/agent_blind/results/real_agent/records/taskNN/`（仓库相对路径），附 meta.json（宿主/模型/环境/独立性声明/已知限制，仅已知事实不编造）；graded.raw_evidence 改相对路径。`scripts/reverify_blind_records.py` 可从独立目录重核全部 10 份：**grade_passed=10 / independence_sufficient=10 / tool_calls_total=40**（与本机记录调用数匹配）。评分通过与独立性证据充分程度两维度分列。

## 6. MCP 兼容性验证

- 官方 @modelcontextprotocol/inspector **2.13.0**（Node v24.19.0）实测，证据 `docs/rc2-inspector-*.txt`：
  - tools/list：6 工具，**outputSchema 6/6 存在**，check_project inputSchema 含 compact/limit/offset/rule_id/severity。
  - check_project compact=true：structuredContent 含 eprj3-doctor.compact/v1 + fid + status=findings + fix_risk + next_step + findings_pagination。
  - verify_fix（comparison）：structuredContent 含 verdict=PASS_WITH_REMAINING + mode + no_op + progress。
- 协议版本协商 2024-11-05/2025-03-26/2025-06-18；旧宿主只读 text 不受影响（structuredContent/outputSchema 为加法）。
- 注：环境残留指向主仓库的 editable 安装会遮蔽 RC2，已用 `benchmarks/agent_blind/rc2_mcp_server.py` 包装器强制加载本工作树 src 验证。

## 7. HTML 报告样例及实际效果

P1-4 已完成（`src/eprj3_doctor/html_report.py` + `scripts/render_diff_report.py` + `tests/test_html_report.py` 18 用例全绿）：
- 单文件、零第三方依赖、无 CDN/外部资源、内联 CSS、离线可打开、中文展示；工程内容全 `html.escape` 转义（注入 `<script>alert(1)</script>`/`" ' &`/`<img onerror>` 均转义，全文无裸 `<script>`）。
- **四态徽章视觉可辨**：PASS 绿 / PASS_WITH_REMAINING 琥珀 / FAIL 红 / INCONCLUSIVE 紫。
- **正确修复 vs 假修复明显差异**：PASS 样例绿色「本次实际消除 N 个问题」；FAIL 删器件样例红色 deleted-objects/new-findings/net-topology 区块 + SVG 红点标被删器件 + 「拓扑不一致」。
- **无操作健康态 ≠ 真实修复**（中期复测要求）：`no_op=true`+`fix_performed=false` → 中性灰横幅「无操作健康态：目标原本无违规或已修好，本次未修复任何问题」（不含「成功修复」措辞）；真修复 → 绿色「本次实际消除 N 个问题」。
- **scope 多条件语义展示**：match_mode=all 显示「交集（须同时命中）」，any 显示「并集（命中规则或位号任一）」。
- 未验证部分清晰披露：verification_scope/verification_completeness 中文映射 + 原理图保守守护 + 「INCONCLUSIVE 不得当作 PASS」+ 覆盖边界声明。
- SVG（可选）：仅板框 bbox + 器件锚点 + 位号标签，明示「未覆盖焊盘/走线/丝印/铜皮几何与层叠，不构成完整 PCB 渲染」；实际数据驱动，无装饰性虚构指标。
- 样例（`docs/rc2-html-sample/`，fixture 真实生成）：pass-silk-over-pad / pass-with-remaining / fail-deleted-components / inconclusive-minimal-coverage / no-op-pass-good-board-e005，共 5 个 + README 复现命令。

## 8. 真实工程验证统计

P1-5 已完成（`scripts/scan_real_projects.py` 纯标准库、幂等；`docs/REAL_PROJECT_SCAN.md` §7；`docs/rc2-real-projects/*.json`）：
- **manifest 14 条目 = 旧 5 保留 + 新 9 = 13 个真实设计工程**（达成 10~15 目标）+ 1 官方空白模板（MINIMAL 边界用例，不计入设计工程）。9/9 克隆+扫描成功，0 失败。
- 来源：agent-eda-flow@fb44123（MIT，case2 faulty/fixed、case3 reva/revb、case4 before/after 共 6）；easyeda-eprj3-format@211ebee（官方 ground truth 1）；easyeda-eprj3-skill@98b4d19（MIT，纯原理图+空白模板 2）。第三方未 vendor（克隆仅在仓库外）。
- 每工程记录规模/解析时间/峰值内存/coverage/unknown_record_types/逐规则状态/by_rule。0 解析失败、0 PARTIAL，8 FULL + 1 MINIMAL。
- **性能**：最大板 prompt-badge-4layer（294 器件/719 焊盘/2855 走线）干净 parse 0.672s、峰值 125.7MiB、rules 2.273s、FULL；披露 tracemalloc 约 7.6× 开销（计时/计内存分遍采集）。
- **已确认误报 W002×38 → RC2 已修复**：实例级 Supplier Part ATTR 未并入（详见 §9 与 REAL_PROJECT_SCAN §7.3）；修复后 case2/case3 W002 归零，case4 真阳性 ×18 保留。
- **未核实/覆盖缺口**：W001 丝印 bbox 保守启发需客户端目检；E001 连通缺口待设计者确认；注入的过压/平面割裂/阻抗/串扰故障超出静态规则覆盖（如实列缺口）。
- **客户端抽检 pending**（lceda-pro 需 alive 会话；官方对象 API 闭环已独立实测见 §3，DRC 交叉抽检留待最终统一复测，不虚构）。

## 9. 仍未覆盖的能力边界

- 离线静态预检查，**不替代投板前完整 DRC 与制造商审查**。
- DFM 窄口径：E006 仅 LINE↔LINE、W004 仅同心圆形孔、W005 统计建议默认关；铺铜/ARC 精确几何/槽孔/拼板实例/层次网络**显式不覆盖**。
- 原理图连通性 guarded 保守保护（未重建引脚网络图）；未建模电气变化无法归因→INCONCLUSIVE。
- 多板关联不明→coverage PARTIAL 披露；目标位号关联不明→INCONCLUSIVE。
- coverage MINIMAL（空/解析失败工程）→INCONCLUSIVE，不与好板同绿。
- **W002 正则 `^C\d+$` 接受 C999xxx 私有码，不区分 Basic/Extended 料费**（case2 注入的 extended LCSC fees 按当前规则不可检）——已知局限。
- W001 丝印/E001 连通为保守启发，真实工程命中需客户端目检核实（未核实不夸大）。
- 零崩溃≠完全兼容；FULL≠语义无误报（W002×38 即 FULL 下误报实例，已修复）。
- lceda 官方 API 修复后端仅 move_silkscreen 已验证；需客户端 alive 会话。
- 注入故障未覆盖：ADC 过压（电气物理）、L2_GND cutout（铺铜/平面实铜重建）、RF 阻抗/串扰引擎未实现。

## 10. 是否具备 RC2 冻结条件

**当前评估：技术侧已具备冻结条件，待模型矩阵付费复测与净室确认后正式打 RC2 tag。**

已完成的最终复测项：
- **全量离线 + 集成核验**：`verify --all` 离线 373 项零回归 + 官方校验器集成 3/3 PASS = **全量 376/375 过/1 平台 skip**（Node + easyeda-format-skill 固定 commit）；证据完整性 210 文件匹配（含 RC2 闭环/DRC/Inspector/盲测/HTML/真实工程）。
- **官方客户端闭环（真实，非 text 替代）**：lceda 对象 API 平移→保存→读回 onlyXYChanged=true→关闭重开→语义复验 PASS/resolved_clean（`docs/rc2-closed-loop/`）。早期「no current project」为瞬态环境因素，已记录准确原因并重试通过。
- **官方 DRC 交叉复测（真实 pcb_Drc.checkDetailed）**：12 案 = 9 支持范围内二分类（**TP=5/TN=4/FP=0/FN=0**）+ 1 边界（gap=0.102mm 对齐官方精确阈值 0.10199878）+ 2 范围外（ARC/pad-pad 官方报、离线显式不覆盖）。原始归档 `docs/rc2-drc-crosscheck/cases/`，汇总 `docs/DRC_CROSSCHECK_EXTENDED.md`。**范围声明（P1-1）**：此为 **E006 指定对象级（LINE↔LINE 间距）对照，非整个工程官方 DRC 全通过**——12 案官方 `state` 均 failed、`failedItems` 均 0，但每案 `totalCount` 仍 17～19 条违规，合计非目标 `No Connection`×203/`Netlist Error`×12，目标 `Safe Spacing` 仅 7；5TP/4TN 口径仅针对目标间距对象对，不宣传普遍 100%。`state=incomplete`/`failedItems>0`/超时才 INCONCLUSIVE。
- **MCP Inspector 兼容**：2.13.0 实测 outputSchema 6/6 + structuredContent 可消费（`docs/rc2-inspector-*.txt`）。
- **真实 Agent 盲测 10/10**：独立环境逐项真实执行，0 人工干预（§5）。
- **P1-4 HTML / P1-5 真实工程 13 个 / W002 真实误报修复**：均完成（§7/§8/§9）。

待正式冻结前完成（避免重复付费，一次性执行）：
- **模型矩阵冻结同版本重跑**（6 厂商 26 组，**付费调用，本轮未重复执行**）：RC2 src 变更后需以 RC2 代码重跑并更新 compat-manifest 锚点；当前矩阵仍锚定 rc1（ARCHIVED，如实披露）。
- **净室全新克隆 + 新 venv 复测**（offline/integration/CLI 好板坏板/coverage）。
- **MCP 多宿主消费验证**：不同 Agent 宿主对 isError=true+structuredContent 业务失败结果不误触发重复调用（Inspector 已验证单宿主；多宿主待补）。

遗留局限见 §9；未执行项（模型矩阵付费重跑/净室/多宿主）与环境阻断项已明确列出。**本轮不增加其他大型功能范围；rc1=0aef1b5 基线与历史证据完整保留。**