# RC3 目标验收表（随实际交付更新）

> **整改后现行口径指针：** 本表旧 CC1 指针中的「7 家参测、6 家四任务全过」等已降级为作者经第三方渠道调用后加工的诊断案例（不等同官方认证、当前修复版未重测）；Project REAL 为内部研究不可全量复现、正式最终 JSON 待产出；686/537/376 等只是各冻结历史记录，均不是未验收 `main` 结果。现行状态只以[发布与证据状态](../RELEASE_STATUS.md)与[根 README](../../README.md)为准。

> **历史版本记录（RC3）｜不作为当前验收口径。** 本表记录 RC3 开发阶段目标与证据，文中 537、373 等均为 RC3/RC2 历史数字，不计入 CC1。当前 CC1 目标验收见 [CC1 目标验收表](../final/product/ACCEPTANCE_TABLE.md)；当前口径为 686 项测试（685 通过 / 1 平台跳过 / 0 失败）、11 条规则、18 种断言、13 个只读 MCP 工具、扩展 v0.3.1、`competition-rc1` 预发行。总入口见 [根 README](../../README.md)。

> 状态标记：✅ 已真实验证 / 🔧 进行中 / ⬜ 待启动。所有「已验证」附真实命令与结果。

## M0 基线审计
| 项 | 状态 | 证据 |
|---|---|---|
| rc3-dev 工作树从 rc2 标签 3d07c35 创建 | ✅ | `git worktree list`；HEAD=3d07c35912c9f22813c010273578ddb5836651fc |
| 独立 venv 导入路径指向 rc3 src | ✅ | `import eprj3_doctor` → rc3/src/eprj3_doctor/__init__.py |
| RC2 基线在 rc3 全绿 | ✅ | verify --offline：373 发现/372 过/0 败/1 平台 skip + 12 fixture 全 PASS |
| IR/契约审计 | ✅ | ARCHITECTURE.md / STUDIO_GUIDE.md / DESIGN_TEST_SPEC.md / BASELINE_FORMAT.md |

## M1 首个端到端垂直功能
| 项 | 状态 | 证据 |
|---|---|---|
| parser 增量不回归 | ✅ | 52 项相关测试 OK；attrs/outline geometry 字段就绪 |
| baseline create/inspect | ✅ | case1 基线 10 器件/26 焊盘/8 网络；semantic_sha256=5bb7c1d2… |
| 10 断言引擎 | ✅ | test_design_tests 36 项（每断言正/负/未知）全过 |
| CLI baseline/spec/test/regression | ✅ | before PASS exit0；after-moved FAIL exit1；spec validate exit0/2 |
| Studio 本地服务 + API | ✅ | health/state/run/validate/generate 实测；仅 127.0.0.1 |
| 旗舰演示链路（连接器偏移） | ✅ | after-moved J1 位移 1.2mm>0.05mm FAIL；常规体检 no_new_findings 仍 PASS |
| 假修复拦截（删器件） | ✅ | after-deleted：no_unexpected_deletions + no_new_findings FAIL |
| 新增测试全过 + 全量回归 | ✅ | offline 425 发现/424 过/0 败/1 skip；12 fixture 全 PASS |
| Studio 前端真实 PCB 画布 | ✅ | index.html/style.css/canvas.js/app.js；真实板框/焊盘/走线/丝印/图层渲染 |
| 浏览器三尺寸实测 + 交互 + 截图 | ✅ | CDP Chrome158：1920/1440/1366，缩放/平移/选择/定位/图层/双画布/叠加，0 错误 |
| 正确/失败/未知三态画面 | ✅ | state-pass / improved-04-fail-focus / state-inconclusive |
| 假修复拦截画面 | ✅ | state-fakefix-deletion（删 R4 → no_unexpected_deletions FAIL） |
| 大型真实工程展示 | ✅ | state-large-board-1920（prompt-badge 2855 走线/6 图层/0 警告） |
| 测试创建界面 | ✅ | state-test-creation（选中 J1 → 锁定位置/保持封装） |
| 基于真实截图的视觉改进 | ✅ | 位号标签深色底衬+移至包围盒上方（improved-* vs main-*） |

## M2 完整硬件测试框架 — ✅ 核心完成
| 项 | 状态 | 证据 |
|---|---|---|
| MCP 5 只读工具（总 11，原六兼容） | ✅ | test_mcp_design 9 项真实 stdio；test_mcp/test_agent_ux 契约升级 |
| Agent 自然语言→规格→验收闭环 | ✅ | qwen4-max 生成 6 条；PASS→FAIL→PASS；agent-experiment/ |
| 单文件 HTML 验收报告 | ✅ | html_design_report.py + CLI --html-out + Studio 导出；report-html.png |
| 基线完整性/绑定信任（P0-1） | ✅ | verify_baseline_integrity；两反例 ERROR exit2 阻断；test_baseline_integrity 12 项 |
| 测试集成统一入口（P0-2） | ✅ | --integration 454/453/0/0/1skip |
| 视觉整改（P1） | ✅ | fixed-*/flagship-* 截图；RC3_REVIEW_RECTIFICATION.md |

## M3 旗舰工作台 — ✅ 核心完成
多图层/搜索/双画布同步/风险叠加/可视化创建（M1）+ HTML 导出按钮/硬件约束表单/标签避让/核心指标横幅/口径分离/多轮视觉验收（本轮）。

## M4 硬件专业约束 — ✅ 核心完成
| 项 | 状态 | 证据 |
|---|---|---|
| pad_distance_max（焊盘中心距） | ✅ | 正/负/未知 + 测量线叠加 hw-03-distance-focus.png |
| track_width_min（关键网络线宽） | ✅ | prompt-badge 真实板 PASS/FAIL 集成 |
| net_track_length_max（走线长度） | ✅ | 真实板长度统计 >0 |
| via_count_change（过孔增量） | ✅ | regression 同板 delta=0 PASS |
| Studio 硬件约束可视化创建 | ✅ | hw-01-modal/hw-02-run/hw-03 截图，0 错误 |
| 16 项硬件约束测试 | ✅ | test_hardware_constraints.py |

## 第二轮评审整改 — ✅ 完成
| 项 | 状态 | 证据 |
|---|---|---|
| wheel 打包净室安装浏览器验证（P0-1） | ✅ | package-smoke.json / package-wheel-browser.png / test_package_data 4 项 |
| A/B/C 保留合法变更实验（P0-2） | ✅ | closed_loop=True；agent-abc-experiment/ |
| 380 孔环告警调查（P1） | ✅ | 配置不匹配结论；annular-investigation/；test_annular_regression 5 项 |
| 语义差异父子归组 + 规则级聚合 | ✅ | 历史数据见对应 JSON；相关旗舰布局截图已从第二轮公开候选移除（许可待确认） |
| 约束锁定右键菜单 + 管理面板 + 锁图标 | ✅ | m3-ctx-menu / m3-lock-icons / m3-constraint-panel |
| 旗舰运行 FAIL 2.000mm + 性能数据 | ✅ | m3-perf.json；相关旗舰布局截图已从第二轮公开候选移除（许可待确认） |

详见 docs/rc3/RC3_REVIEW2_RECTIFICATION.md。

## M4 修改影响分析 — ✅ 完成
| 项 | 状态 | 证据 |
|---|---|---|
| analyze_impact（关联网络/共网器件/走线过孔） | ✅ | U1→6网/9器件；m4-impact-analysis.png；test_impact |
| net_presence_crosscheck（sch/PCB 网络存在性） | ✅ | 可靠子集，引脚级完整映射为后续项 |
| MCP analyze_impact 工具（总 12 工具） | ✅ | test_impact MCP 会话；test_mcp/test_agent_ux 契约 12 |
| Studio 检查器「影响范围」 | ✅ | m4-impact-analysis.png |

## M4 第三轮：跨文档一致性 + 引脚级拓扑 + 性能 — ✅ 完成
| 项 | 状态 | 证据 |
|---|---|---|
| BOM value 空 bug 修复（实例值优先） | ✅ | test_cross_document BomValueFixTest |
| component_value_equals scope pcb/schematic/both | ✅ | 单侧改值 scope=both FAIL / pcb PASS |
| sch_pcb_value_consistent + 采购身份一致性 + 采购风险 | ✅ | A/B/C/D 实验 |
| 升级 A/B/C/D 跨文档实验 | ✅ | crossdoc_closed_loop=True；crossdoc-abcd-experiment/ |
| Studio 跨文档对照面板 | ✅ | m4-crossdoc-panel.png（阻值不一致红行） |
| 引脚级拓扑可靠子集 + pin_net_consistency | ✅ | U1 NE555 8 引脚；test_pin_topology 6 项 |
| 引脚互换负向 + 网络重命名区分 | ✅ | test_pin_topology |
| MCP review_component（总 13 工具） | ✅ | test_mcp 契约 13 |
| 性能：首次<5s 重复<1.5s | ✅ | run_rules 2630→444ms；repeat 5272→123ms；PERFORMANCE.md |
| 官方网表交叉验证尝试 | ⚠ 局限 | headless 导出空，如实记录 official-crosscheck/ |

## M4 第四轮：采购物料三方一致性 + 引脚拓扑跨板/顺序修复 — ✅ 完成
| 项 | 状态 | 证据 |
|---|---|---|
| 官方物料独立复核（C23186=5.1k/C23189=5.6k/C25804=10k） | ✅ | web_search LCSC 官方页；material-snapshot/lcsc-resistors.json |
| 可信物料快照（版本管理+哈希校验+独立锚点） | ✅ | material_snapshot.py；test_material_spec SnapshotIntegrity |
| procurement_spec_matches_design 断言 | ✅ | A/B/C FAIL（supplier_manufacturer_mismatch）/D PASS |
| 基线→当前物料变更风险入核心逻辑 | ✅ | review_component procurement_change_risk；C True/D False |
| 升级 A/B/C/D（保留历史） | ✅ | crossdoc_closed_loop=True；A 原始采购不一致检出 |
| pin_topology 跨板隔离+component_id 身份+顺序无关 | ✅ | test_pin_topology 9 项（重排稳定/跨板隔离/重复保守） |
| Studio 三方物料一致性面板（权威物料判定+来源+哈希） | ✅ | m4-crossdoc-panel.png |
| MCP review_component 物料规格+基线风险 | ✅ | material_snapshot/baseline_project_path 参数 |
| 浏览器端到端性能（冷534/热374/重复163/失效169ms） | ✅ | browser-perf.json；PERFORMANCE.md |

## M5 比赛交付准备 — 🔧 进行中
| 项 | 状态 | 证据 |
|---|---|---|
| 中文 README RC3 概述 | ✅ | README.md RC3 节 |
| 评委指南（30秒/3分钟/3可运行案例） | ✅ | JUDGES_GUIDE_RC3.md |
| wheel 净室安装验证 | ✅ | package-smoke.json |
| Agent 独立使用实证 | ✅ | agent-experiment / agent-abc-experiment |
| 演示脚本 | ✅ | DEMO_SCRIPT.md |
| 全量回归 | ✅ | --integration 485/484/0/0/1skip |
| 负责人录视频/发帖/提交 | ⬜ | 待本人指示 |

引脚级完整映射 + 官方网表交叉验证为 M4 后续项。见 EXECUTION_PLAN.md。

## 评审整改
见 docs/rc3/RC3_REVIEW_RECTIFICATION.md（P0-1/P0-2/P1 逐项 + 真实证据）。

## M1 浏览器证据
见 docs/rc3/evidence/README.md（27 张真实截图 + 0 错误日志）。

## 复现命令（M1 核心）
```
cd <repo>
.\.venv\Scripts\python.exe -m unittest tests.test_design_tests tests.test_studio_rc3   # 52 项
.\.venv\Scripts\python.exe scripts\verify.py --offline                                  # 425 项
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py                                  # 生成演示副本
.\.venv\Scripts\eprj3-doctor.exe test <demo>\after-moved --spec <demo>\design-tests.json --baseline <demo>\baseline.json   # FAIL exit1
```
