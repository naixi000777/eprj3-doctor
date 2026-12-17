# 闭环契约：查 → 改 → 验（apply-fix）

## 架构与安全边界

- **MCP 六工具全部只读**：`check_project / parse_project / validate_project / list_rules / suggest_fixes / verify_fix` 绝不修改工程文件；
- **写操作唯一入口**：`eprj3-doctor apply-fix` CLI（或 `apply_fix.apply_actions` Python API），只执行 `risk_level=safe` 动作；`manual` 一律拒绝（电气意图/选型/同步方向须人工决策）；
- **强制备份或副本**：`--out-dir` 输出修复副本（原工程零接触），或 `--in-place --backup` 整树备份到 `<工程名>.backup-<UTC时间戳>` 后就地修改；两者都不给 → 退出码 2；
- **坐标漂移防护**：应用前校验对象当前坐标与建议 `from_x_mm/from_y_mm` 一致（容差 0.001mm），不符即跳过并说明原因；
- **格式不变量**：保留 UTF-8 BOM 状态与行尾；记录终止符 `|` 不动；追加记录前补齐末尾换行；PCB 坐标/线宽按 mil=mm/0.0254 换算（4 位小数）；原理图 ATTR 追加携带完整必填字段；
- **修复后自动复检**：`verify_fix` 三分类 resolved/remaining/new；**引入新问题 → 退出码 1 + 警告**（提示用备份回滚）。

## 支持的 safe 动作

| action | 参数 | 效果 |
| --- | --- | --- |
| `move_silkscreen` | object_id, dx/dy_mm, from/to_x/y_mm | 丝印最小平移（不压焊盘+回板框内，0.1mm 余量），W001 消除 |
| `set_track_width` | track_id, width_mm | 走线加宽至要求最小线宽，E004 消除 |
| `assign_designator` | component_id, suggested_designator | 未编号器件分配 max+1 位号，E002 缺失消除；**前置条件：需同步 PCB（manual），否则引入 E005** |

其余规则（E001/E003/E005/W002/W003/重复位号/未知新规则）一律 `manual` + guidance，交由 Agent 弹窗问人。

## 命令与重放

### 写入后端（评审 P0：官方 API 优先）

| backend | 语义 | 验证状态 |
| --- | --- | --- |
| `auto`（默认） | 有本机客户端 → lceda；否则 text | — |
| `lceda` | **正式后端**：经官方对象 API `pcb_PrimitiveString/Attribute.modify(id,{x,y})` 只改坐标，保存后读回 `onlyXYChanged` 校验；headless 打开副本→invoke→session close --destroy | 4.1.123 实测稳定（EDA_CROSSCHECK §14：定位/只改目标/独立副本/重开保留/无关对象零变化 五项全过）；仅 move_silkscreen 已验证，其余动作显式 skip 并提示用 text |
| `text` | 实验后端：直接文本补丁（不变量见评审 §2.3 与本文件下文） | 单元/集成测试覆盖 |

客户端保存噪声（§15 空操作基线）：清单 CRLF→LF、PCB 文件名小写化、ticket 元数据、清坏尾记录——**判断「只改目标、无损其余」以设计指纹（计数+坐标+拓扑）为不变量，不以整文件哈希为准**；首轮规范化后幂等。

实测结果（2026-12-16，4.1.123）：
- 闭环演示 `scripts/demo_closed_loop.py`（auto→lceda）：**PASS**（resolved=1 / remaining=0 / new=0 / zeroed=true），归档 `docs/closed-loop/`。
- DRC 对象级对照：`dfm-clearance` 官方 5 条违规中支持范围内 1 条 = 离线 E006 _pair → **TP=1 / FP=0 / FN=0，PASS**；`good-board` 双方 0 → PASS。原始结果 `docs/drc-crosscheck/*/drc-raw.json`（good-board 的 client_state=failed 但 spacing 违规 0，状态字段如实归档）。
- lceda 后端要求对象可被客户端加载：自造最小合成 fixture 可能缺客户端必填字段而被 skip（语义测试固定 `backend="text"` 保证确定性；live 后端测试见 `tests.test_apply_fix.test_lceda_backend_live_official_api`）。

### 官方 DRC 对象级交叉验证

```powershell
python scripts/eda_drc_crosscheck.py tests/fixtures/dfm-clearance/project --out docs/drc-crosscheck/dfm-clearance
python scripts/eda_drc_crosscheck.py tests/fixtures/good-board/project --out docs/drc-crosscheck/good-board
```

副本 headless 打开 → `pcb_Drc.checkDetailed` 真实检查 → 违规 `obj1/obj2` 与离线 E006 `pair_ids` 对象级对照 → TP/FP/FN（支持范围=双方均为 IR 内 LINE 走线；范围外官方违规不计 FN 但显式披露）。`state=incomplete` 或 `failedItems>0` → INCONCLUSIVE，**绝不把空违规列表当通过**。原始结果归档 `drc-raw.json`（含 6 个 JLCPCB Capability 规则配置）。

```powershell
# 查 + 建议（MCP 或 CLI 等价）
eprj3-doctor check tests/fixtures/silk-over-pad/project --format json
# 改（副本模式）+ 自动复检
eprj3-doctor apply-fix tests/fixtures/silk-over-pad/project --out-dir <workspace>\tmp\fixed
# 或就地 + 强制备份
eprj3-doctor apply-fix <工程> --in-place --backup
# 只校验不写
eprj3-doctor apply-fix <工程> --out-dir <workspace>\tmp\x --dry-run
# 指定动作
eprj3-doctor apply-fix <工程> --out-dir <workspace>\tmp\x --action-id A001
```

一键闭环演示（归档 before/after 工程 + 动作清单 + 复检 + 重放命令）：

```powershell
python scripts/demo_closed_loop.py            # 默认 silk-over-pad，归档 docs/closed-loop/
```

已归档实测：[docs/closed-loop/](closed-loop/)（run-log.json：resolved=1 / remaining=0 / new=0 / zeroed=true；after-project 为修复副本）。

## Round-trip 验证协议（直接文本修改的客户端兼容证明）

1. 修复副本 headless 打开：`connected/versionMatch=true`、`waitForAllDocsConsistent ok`；
2. 客户端 API 计数（元件/焊盘/走线）与离线 IR 对照一致；
3. 被修改对象坐标核对：客户端读回值 == 建议 to 坐标换算 mil（容差 0.001mm）；
4. `eprj3-doctor validate --lenient` 0 error；
5. 失败即回滚备份并记录差异明细。

实测记录见 [EDA_CROSSCHECK.md](EDA_CROSSCHECK.md) 第 12 节（客户端 4.1.123）。

## Agent 推荐工作流（System Prompt 片段见 agent-integration.md）

check_project → 有 error/warning 时 suggest_fixes → safe 动作经 apply-fix（备份/副本）执行 → verify_fix 复检归零 → manual 动作弹窗问用户 → 必要时经嘉立创 EDA CLI 做电气类修改后再复检。
