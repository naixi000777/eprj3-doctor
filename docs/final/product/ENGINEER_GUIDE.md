# 普通硬件工程师使用指南

#嘉立创EDA AI生态热身赛

> 面向一线硬件工程师：不需要懂 Python 内部实现，也不需要会写测试框架。本页讲「日常怎么用 Doctor 保护自己的设计意图」。
> 命令细节见[快速开始](../quickstart/QUICKSTART.md)；本页侧重工作流与判断口径。版本基线：`competition-candidate-1`（CC1）已通过独立技术验收，并作为 GitHub Pre-release **`competition-rc1`** 公开；Windows 便携版、wheel、EDA 扩展及源码附件均在 [Release 页面](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)提供。

## 1. 你的日常痛点，Doctor 怎么接

| 场景 | 传统做法 | 用 Doctor |
|---|---|---|
| 投板前自查 | 肉眼扫 BOM + 客户端 DRC | `check` 离线体检（位号/封装/悬空/丝印/BOM C 号…）+ **仍须跑官方完整 DRC** |
| AI/同事改完板 | 重新打开工程逐处核对 | `test`/`regression` 重跑你冻结的设计测试，非预期变化自动 FAIL |
| 连接器/安装孔位置 | 靠记忆「别动 J1」 | `position_unchanged` 容差约束，动了就 FAIL 并画布定位 |
| 换料/改阻值 | 担心原理图、PCB、BOM、网表不同步 | 跨文档一致 + 采购身份 + 权威物料规格断言 |
| 「告警没了是不是就修好了」 | 不确定 | 语义 Diff 识别删器件/关规则/篡改基线等假修复 |

## 2. 推荐工作流（查 → 冻 → 改 → 验）

1. **查**：拿到工程先 `eprj3-doctor check <工程目录>`，看 error/warning 与 coverage（FULL/PARTIAL/MINIMAL）。coverage 告诉你「0 告警是真干净还是漏看」。
2. **冻**：把当前认可的状态冻结成基线 `baseline create`，把你的设计要求写成规格 `spec init`（或 Studio 里右键「锁定位置/保持封装/不得删除」可视化创建）。**基线哈希交给 CI/自己独立保管**，不要和工程放一起任人改。
3. **改**：AI 或你自己只改**独立副本**（Doctor 全部只读；`apply-fix` 也只写副本/强制备份）。
4. **验**：`test <修改后> --spec … --baseline …`。FAIL 看定位与证据；INCONCLUSIVE 按原因补输入，**不当 PASS**；PASS 才进入下一步。
5. **留证**：`--html-out report.html` 导出单文件报告归档；改板前后工程副本 + 基线 + 规格一起版本管理。

## 3. 该锁什么、容差怎么定

- **机械件必锁位置**：连接器（USB/Type-C/排针）、安装孔、按键、屏幕座——外壳开口决定的，`position_unchanged` + `tolerance_mm`。容差按你的机械公差定（演示用 0.05mm；实际按结构要求，不要照抄）。
- **关键器件锁封装/值**：`footprint_unchanged`、`component_value_equals`（如「R1 整个工程改为 10k」用 `scope: both`）。
- **全局护栏**：`no_unexpected_deletions`（禁删）+ `no_new_findings`（禁新增 error）。这两条能抓住大多数「改 A 坏 B」。
- **采购身份**：换料时加 `procurement_identity_consistent` + `procurement_spec_matches_design`（需可信物料快照）。**两个文档写了同一个 C 号 ≠ 采购合格**——权威规格对不上照样 FAIL。
- **硬件约束**：去耦电容到供电引脚 `pad_distance_max`（焊盘中心距）、关键网络 `track_width_min`、`net_track_length_max`、过孔增量 `via_count_change`。注意语义：中心距 ≠ 铜边距 ≠ 走线路径长。

## 4. 读懂结果（五态与四态）

**设计测试五态**：PASS（证据充分且满足）/ FAIL（确认违反）/ INCONCLUSIVE（数据不足/身份不确定/覆盖不足，**不得当通过**）/ ERROR（工具或规格错误）/ SKIP（显式跳过，须注明原因）。聚合 FAIL > ERROR > INCONCLUSIVE > PASS。

**修复验收四态**（语义 Diff）：PASS / PASS_WITH_REMAINING / FAIL / INCONCLUSIVE。三个独立概念别混：
- `fix_performed`：修复真的发生了吗；
- `target_satisfied`：你指定的目标满足了吗；
- `verdict`：整体验收通过吗（合法修复但引入无关风险 → 仍 FAIL）。

**常见 INCONCLUSIVE 原因与对策**：缺基线（补 `--baseline`）；依赖规则被关（恢复规则配置）；同名器件跨板歧义（指定 `target.board`）；曲线板框（当前不覆盖，人工核对）；无权威物料记录（补快照或人工核实）；**v2 基线迁移未决**（`baseline_migration_required`/`baseline_full_anchor_required`：旧基线/旧规格证据不足，用新版重建基线或补 `full_sha256` 外部锚——**预期行为，非 bug**）。

![v2 基线迁移未决画面](../assets/candidate-trust-pending.png)

*公开发行候选实拍：采购值锁定因缺完整锚判 INCONCLUSIVE（`baseline_full_anchor_required`），重建基线或补锚后重跑即可。*

## 5. 物料核对的现实边界

- 权威判定首版只覆盖冻结快照内 3 条贴片电阻（C23186=5.1k / C23189=5.6k / C25804=10k，立创商城公开页核实，含查询时间与哈希）。**其余料号一律「待核实」**，工具不猜电气参数，也不自动替换生产物料。
- 快照需你/CI 提供并独立锚定哈希（`expected_snapshot_sha256`）；工具不建大规模器件库、不强制联网。
- **采购身份锁定需 v2 基线外部信任锚**：合入后基线含 `full_semantic_sha256`（覆盖有效采购身份）；锁定采购字段时规格须绑定 `full_sha256`（或 CLI `--expect-full-sha256` / CI 独立持有），否则明确未决（防合法基线替换）。旧基线请先用新版 `baseline create` 重建。
- 发现采购冲突时：核对真实物料 → 统一设计值/制造商型号/供应商编号，或更换正确物料。**换料是工程决策，工具只负责把不一致摆出来。**

## 6. 不要这样用（边界）

- ✘ 把 Doctor 当完整 DRC：离线 DFM 是有限几何预检查，**投板前仍须官方完整 DRC 与制造商审查**。
- ✘ 把「无新增告警」当「整板合格」：历史告警还在，设计约束可能已被违反。
- ✘ 把模型/AI 的自述当验收结论：最终判定来自真实工程数据与确定性逻辑。
- ✘ 期待它保证电气正确/做仿真/读所有 EDA 格式：仅支持已验证的专业版 V3 文件夹工程；完整引脚级网表映射、铺铜、曲线板框等显式不覆盖。
- ✘ 在原始工程上直接改：永远改副本，原始只读。

## 7. 出问题怎么办

- 误报/漏报/格式兼容问题：[GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)，附脱敏工程片段或 `check --diagnostic-bundle issue.zip`（默认去除路径/用户名/工程名/网络名/位号/型号/BOM/坐标）。
- 更多问答见 [FAQ](FAQ.md)；能力边界完整清单见 [已知局限](../../../README.md#已知局限)。
