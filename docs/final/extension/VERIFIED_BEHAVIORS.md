# 已验收行为核对表（v0.3.1）

> **历史口径（发布回填）：** 下表 22/22、33/33 等为旧 v0.3.1 项目方历史核对，不是本次重跑或 v0.3.2 发布验证。**v0.3.2 已随 v0.2.0 unsigned Pre-release 发布**（Release digest `f0fa7dc0…bb1c38`）。扩展代理在洁净 HEAD `caa6932` 执行 `npm.cmd ci` exit0、`npm.cmd run verify` exit0：legacy22/22、fix-menu26/26（dist/index.js `b52a2d29…c286e7f0`）、Chrome iframe18/18（iframe/doctor.html `db522de7…ab6d9`）、mutation4/4（FIX-21变体21/26 exit1、FIX-20变体14/18 exit1）、lint exit0、根契约unittest6/6；这些为扩展代理报告值，文档代理未重跑 npm/Chrome/真实 EDA。重建把本地 ignored 包覆盖为新字节 SHA256 `4c6a8594…debd49bc`（同69,382 B，JSZip时间戳非确定性），上传附件仍是 `f0fa…`。**真实 EDA 客户端 v0.3.2 未复验**；扩展广场上架未宣称；FIX-20/21/38修复以新代码与报告为准。见[发布与证据状态](../../RELEASE_STATUS.md)。

> 逐条核对必须维持的已验收行为在迁移后源码 / 测试中仍在，并附 独立环境复跑与独立验收证据。
> 核对时间：2026-12-17（项目整合阶段，扩展整合核对）。
> 独立复跑结果：**针对性回归 22/22**、**TS/Python 双端一致性 33/33**、**验收逻辑级 10/10 案例（42 断言全过，verdict 与冻结证据一致）**。
> 独立验收证据来自真实客户端 V4.1.123 的 v0.3.1 运行记录与独立性包核验；本仓库公开精选验收 JSON 与截图。
> 证据位置：[`evidence/`](evidence/INDEX.md)（10 acceptance + 10 截图）。全量 147 文件（含 raw API 输出、一致性对照、60 张截图）不在公开仓库分发；下表截图名可在公开精选或原始客户验收记录中查得。

| # | 已验收行为 | 源码位置 | 测试覆盖 | 独立复跑 | 独立验收 / 真实证据 | 结论 |
|---|---|---|---|---|---|---|
| 1 | 原生菜单（home/sch/pcb，onStartupFinished 激活） | `extension.json` headerMenus；`src/index.ts` activate/菜单函数 | 配置核对 + 真实客户端 | 源码核对在 | screenshots 38-submenu-8items；retry.log 菜单 | ✅ 维持 |
| 2 | 读当前工程与当前 PCB | `src/doctor/collect.ts` collectProjectContext / collectPcbComponents | 回归 P0-1；验收 01/02/03/08 | 回归 22/22；验收 10/10 | retry.log pcb/project 真实读取 | ✅ 维持 |
| 3 | 确定性轻量检查（E002-PCB/W002/E003-PCB/MATERIAL） | `src/doctor/checks.ts` runChecks / materialFinding | 验收 01/04/04b/05/06；回归 | 验收 10/10 | ACCEPTANCE_REPORT 12 项 | ✅ 维持 |
| 4 | 中文面板（分级/覆盖披露/检索/证据/建议） | `src/panel-entry.ts`；`iframe/doctor.template.html` | GUI 截图 + 逻辑渲染 | 源码核对在 | screenshots 48-panel-inline | ✅ 维持 |
| 5 | 物料可信快照（C23186/C23189/C25804，哈希锚定） | `src/doctor/materials.ts` PARTS / SNAPSHOT_SHA256 | 双端一致性；验收 07 | 一致性 33/33 | consistency-result.md；快照哈希 2851957c… | ✅ 维持 |
| 6 | R1 制造商型号反查（0603WAF5101T5E→C23186/5.1k） | `materials.ts` lookupByManufacturerPart；`checks.ts` materialFinding 反查证据 | 回归「旗舰R1+制造商反查5.1k」；验收 07 | 回归 22/22；验收 07 PASS | screenshots 56-r1-030-mfr-evidence | ✅ 维持 |
| 7 | 单板真实器件定位（回读核验一致） | `src/doctor/locate.ts` locateComponent | 回归「单板R1定位仍正常」 | 回归 22/22 | retry.log pcb「已定位：板 31fcc6617aca97ff · 位号 R1（回读核验一致）」 | ✅ 维持 |
| 8 | 跨板同图元 ID 正确定位（共享 ID 不错选） | `locate.ts` 切板+确认当前文档+回读 | 回归「跨板R606定位仍正常」「跨板回读 R606/pcb2」 | 回归 22/22 | retry.log project「已定位：板 pcb2uuid00000001 · 位号 R606」；probe-multiboard-locate.json | ✅ 维持 |
| 9 | 读取失败不得显示无错误 | `collect.ts` read_failed；`index.ts` handleCollectFailure；`panel-entry.ts` fatalMsg | 回归 P0-1 read_failed/passed=false | 回归 22/22 | retry.log fault「器件读取失败…已撤销旧结论与定位」 | ✅ 维持 |
| 10 | 部分板卡读取失败明确提示 | `index.ts` checkProject covered/failed；`panel-entry.ts` project 模式 | 回归「部分板失败 covered=1/failed=1」 | 回归 22/22 | retry.log partial「未完整检查」1/2 板 | ✅ 维持 |
| 11 | 器件身份改变后不得错误定位 | `locate.ts` 严格 `(t.designator ?? '') !== actualDesignator` | 回归「位号清空→identity_mismatch」「身份不符」 | 回归 22/22 | retry.log blank「对象已变更（实际位号 ）」/ wrong | ✅ 维持 |
| 12 | 选中集合未包含目标不得宣称定位成功 | `locate.ts` `!selOk \|\| !selectedIds?.includes(t.primitiveId)` | 回归「选中集不含目标→select_failed」 | 回归 22/22 | retry.log unselect「定位失败，请刷新重查」 | ✅ 维持 |

## 复跑命令（独立环境，离线）

```bash
# 在 extensions/lceda 下执行
node tests/run_regression.mjs        # 22/22
python tests/compare.py              # 33/33（需 repo/src/eprj3_doctor + 冻结快照，独立环境已镜像）
node <tools>/rerun-acceptance.mjs    # 验收逻辑 10/10，verdict/assertions 与冻结证据一致
```

## 说明

- 行为 1/4 为配置 / GUI 层，独立环境以源码核对 + 既有真实客户端截图为证（未在本轮重跑 GUI，不伪造 UI 结果）。
- 行为 2/3/5–12 均有逻辑级回归 / 验收断言在独立环境真实复跑通过。
- 真实客户端 v0.3.1 运行回执覆盖定位 / 读取失败 / 部分板 / 身份变更 / 选中集等关键反例；公开证据子集中保留了对应 acceptance 与截图。
- 本轮**未新增功能、未改版本号、未改已通过能力**；迁移仅做路径规范化（非进包文件），进包文件逐字节保留。
