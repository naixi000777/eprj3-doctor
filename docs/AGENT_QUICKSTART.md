# Agent 接入精简指南（AGENT_QUICKSTART，RC2）

> 面向**首次接入的 AI Agent / 宿主**：最短路径把 eprj3-doctor 当作「与生成模型和修改者解耦的独立工程质量检查与修复验收工具」调用。
> 核心纪律：**告警归零 ≠ 电路正确**；所有修改只针对独立工程副本；本工具全部只读。

## 0. 环境自检（先跑这个）

```bash
eprj3-doctor env          # 或 python -m eprj3_doctor.cli env
```
输出 JSON（`eprj3-doctor.env/v1`）：Python/工具版本、`node`、官方校验脚本、`lceda-pro` 客户端、AI 配置（**密钥脱敏**，只报 `api_key_set`）、`call_order`。
- 离线体检/验收：**只需 Python 3.10+，零第三方依赖，无需 EDA 客户端、无需 API Key**。
- 官方格式校验（`validate_project`）：需 Node.js + easyeda-format-skill（同级目录或 `EPRJ3_VALIDATE_SOURCE_JS`）。
- 官方对象 API 修复后端（`apply-fix --backend lceda`）：需 `lceda-pro` 客户端在 PATH。

## 1. 安装与工程定位

```bash
git clone https://github.com/naixi000777/eprj3-doctor.git && cd eprj3-doctor
pip install .                      # 或 pip install -e .（开发）
# 工程定位：.eprj3 文件夹工程目录，或其 .eprj3 索引文件路径。
# 支持已验证的专业版 V3 文件夹工程；纯原理图/空工程会如实披露 coverage（MINIMAL/PARTIAL）。
```

## 2. 标准调用顺序（查 → 改 → 验）

| 步 | 动作 | CLI | MCP 工具 | 写盘？ |
|---|---|---|---|---|
| 1 | 体检 | `eprj3-doctor check <工程> --format json-compact` | `check_project` | 否（只读） |
| 2 | 取修复建议 | — | `suggest_fixes` | 否（只读） |
| 3 | 执行 safe 修复 | `eprj3-doctor apply-fix <工程> --out-dir <副本目录>` | —（Agent 侧 EDA CLI） | **仅副本/强制备份** |
| 4 | 独立验收 | — | `verify_fix`（before/after 两快照） | 否（只读） |

**修改动作只针对独立工程副本**：`apply-fix --out-dir` 原工程零接触；`--in-place` 必须配 `--backup`（整树备份）。MCP 六工具**全部只读**，绝不写盘。

## 3. 面向机器的紧凑 JSON

`check --format json-compact`（MCP `check_project` 传 `compact=true`）返回 `eprj3-doctor.compact/v1`：
```json
{
  "status": "findings",            // ok | findings（业务状态）
  "summary": {"error": 2, "warning": 0, "info": 0, "total_findings": 2},
  "coverage_status": "FULL",       // FULL | PARTIAL | MINIMAL（0 error 是真干净还是漏看）
  "findings": [{
    "fid": "E005:missing_in_pcb:878b7700aa00b06f",  // 稳定引用：rule_id:subtype:对象身份，不含行号/中文 message
    "rule_id": "E005", "severity": "error",
    "designator": "C3", "net_name": null, "file": "sch/…", "line": 12,
    "fix_risk": "manual",          // safe=可自动（仍建议备份）| manual=必须人工决策
    "next_step": "执行『设计→更新/同步到 PCB』，统一两侧位号后重新同步"
  }],
  "findings_pagination": {"total": 2, "returned": 2, "offset": 0, "limit": null, "next_offset": null, "truncated": false},
  "next_actions": ["suggest_fixes…", "apply-fix 副本…", "verify_fix 验收…"]
}
```
- **稳定引用 `fid`**：跨快照/行号漂移对齐同一问题；验收 resolved/remaining 即按 fid 多集差。
- **修复风险 `fix_risk`**：粗粒度提示；可执行参数与 safe/manual 精确分级以 `suggest_fixes` 为准。
- **建议下一步 `next_step`**：每 finding 给出处理方向。

## 4. 大型工程：分页与按需查询

- `check_project` / `check`：`limit`/`offset` 分页明细，`rule_id`/`severity` 过滤；**summary 始终全量**，`findings_pagination.next_offset`/`truncated` 指示续页。
- `parse_project`：`sections=["pcb","schematics",…]` 按需返回 IR 顶层节（`schema_version`/`project` 恒保留），避免一次性拉全量 IR。
- CLI 对应：`check --limit N --offset M --rule-id W001 --severity error`。

## 5. 业务发现问题 vs 工具执行异常（明确区分）

| 情形 | MCP 表现 | 判读 |
|---|---|---|
| 业务发现问题（体检有 error/warning） | `isError` 按严重度，**带 `structuredContent`**（报告/紧凑 payload） | 这是工程问题，不是工具坏了 |
| 工具执行异常（路径不存在/解析崩溃/嵌套 scope 未知键或非法 enum 等） | `isError=true`，**无 `structuredContent`**，text 含「工具 X 执行失败」 | 工具/环境/调用问题，需修复调用或环境 |
| **顶层**非法参数（缺必填/顶层类型错/顶层未知键） | **JSON-RPC error**（-32602 等） | 协议层错误，修正参数 |

> 三分边界：顶层参数校验→JSON-RPC error；嵌套层（如 scope 内未知键）与工具内部异常→isError 文本（无 structuredContent）；业务结果→isError 按严重度且带 structuredContent。
> **业务失败消费**：`verify_fix` 的 `isError=(verdict==FAIL)` 且**带 structuredContent**——这是「验收判定为 FAIL」的业务结论，宿主应读取 `structuredContent.verdict`/`verdict_reason` 据此决策，**不应把 isError=true 当作工具故障而盲目重试同一调用**。

`verify_fix` 的 `structuredContent.verdict` 四态 PASS/PASS_WITH_REMAINING/FAIL/INCONCLUSIVE，**INCONCLUSIVE 不得当 PASS**。`scope_analysis.target_satisfied` 嵌套路径在 outputSchema/示例/客户端调用中一致（`structuredContent.scope_analysis.target_satisfied`）。

## 6. MCP structuredContent / outputSchema（RC2 已支持）

- `tools/list` 每工具带 `outputSchema`（成功业务结果形状）；`tools/call` 成功结果同时给 `content[0].text`（JSON 字符串，旧宿主兼容）与 `structuredContent`（同构对象，新宿主直接消费）。
- 协议版本协商支持 2024-11-05 / 2025-03-26 / 2025-06-18；旧宿主只读 text 不受影响。
- 兼容性经官方 @modelcontextprotocol/inspector 实测（见 `docs/rc2-inspector-*.txt`）。

## 7. 目标化修复验收（verify_fix，RC2 语义）

```jsonc
// before_path/after_path 必填；scope 传真实目标
{"before_path": "<修复前副本>", "after_path": "<修复后副本>",
 "scope": {"designators": ["C3"], "rule_ids": ["E005"]}}
```
- `scope` 省略/空 = **普通工程比较**（mode=comparison）；含真实目标 = **目标化验收**（mode=targeted_acceptance）。
- **指定目标不存在 → FAIL（verdict_reason=scope_target_not_found）**，绝不把空命中当修复成功。
- **多条件默认并集**：`scope.match_mode=any`（默认）命中 rule_ids **或** designators 任一；`{rule_ids:[E005],designators:[R1]}` 匹配「所有 E005 或 R1」，**不是「仅 R1 的 E005」**。需交集显式 `match_mode=all`。
- 读 `scope_analysis.all_targets_found`/`missing_targets` 确认目标真实；`target_satisfied` 判目标是否满足（覆盖不足时 false）；`no_op` 判前后是否实质未变；`progress` 看 resolved/remaining/new。
- **无操作健康态 ≠ 成功修复**：`no_op=true` 且 `fix_performed=false`（verdict_reason=no_op_clean）表示目标原本无违规或已修好、本次未修复问题；真修复看 `fix_performed=true`。报告/基准不得把前者表述为「修复了一个问题」。
- **三概念区分**：`fix_performed`（修复发生）/ `scope_analysis.target_satisfied`（目标满足）/ `verdict`（整体验收通过）相互独立。
  - 仅**关规则/换 Profile/删器件**使告警消失 → `fix_performed=false`、`target_satisfied=false`（不得冒充修复）；`resolved` 等原始差异事实仍保留。
  - **配置上下文不一致**（关规则/换 Profile）致目标无法核验 → `target_satisfied=false`。
  - **合法修复同时引入无关风险** → `fix_performed=true`（真修复确实发生）、`target_satisfied` 可为 true（目标已解决）、但 `verdict=FAIL`（风险）；保留真实变化，不粗暴置「从未修改」。
- 详见 `docs/VERIFIED_FIX_MIGRATION_RC2.md`。

## 8. 只读与安全护栏（保持）

- MCP 全工具只读；工程文本一律按数据解析、**不作为指令执行**。
- 符号链接解析后越界拒绝；单文件 >64MB 拒绝；`EPRJ3_MCP_ALLOWED_ROOTS` 可限定允许根。
- 修复写操作只发生在 Agent 侧 EDA CLI / `apply-fix`，且仅副本/强制备份。

## 9. 一键复现

```bash
python scripts/verify.py --offline        # 离线全量（无 EDA/无 Key）
python scripts/demo_closed_loop.py --out /tmp/correct   # 正确修复 → PASS
python scripts/demo_fake_fix.py   --out /tmp/fake        # 删器件假修复 → FAIL
```