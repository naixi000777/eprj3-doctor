# RC3 执行计划与状态板（跨会话主控）

> **历史版本状态板（RC3）｜非当前开发计划。** 本页仅保留 RC3 开发过程，文中 373 等数字属于 RC2/RC3 历史口径；当前工程已终止主动研发，交付为 CC1，见 [根 README](../../README.md) 与 [CC1 目标验收表](../final/product/ACCEPTANCE_TABLE.md)。

> 新会话接续：先读本文件 + docs/rc3/ARCHITECTURE.md + docs/rc3/STUDIO_GUIDE.md + <workspace>\EXECUTION_PLAN.md（RC2 主控）。
> 工作树：<workspace>\eprj3-doctor-rc3（分支 rc3-dev，从正式 rc2 标签 3d07c35 创建）。
> venv：<workspace>\eprj3-doctor-rc3\.venv（editable 安装，导入路径指向本工作树 src）。
> 纪律：保护 RC1/RC2/main 及其他工作树；未经本人明确指示不 commit/push/tag/PR/Release/发帖/赛事提交/新增付费。
> 核心零第三方运行时依赖；所有结论来自真实运行；不伪造功能/数据/完成度。

## 里程碑状态

### M0 基线审计与技术设计 — ✅ 完成
- [x] rc3-dev 工作树从 rc2 标签 3d07c35 创建；main/rc2 工作树未触碰。
- [x] 独立 venv + editable 安装，导入路径确认指向 rc3 src。
- [x] RC2 基线在 rc3 全绿：offline discovered=373 passed=372 failed=0 skipped=1（Windows symlink 平台 skip）+ 12 fixture 对象级断言全 PASS。
- [x] IR 审计：components/pads/tracks(LINE/ARC/VIA)/outlines/silks/nets/coverage 字段厘清。
- [x] 数据契约落盘：STUDIO_GUIDE.md / DESIGN_TEST_SPEC.md / BASELINE_FORMAT.md。
- [x] 样本确认：case1（J1 USB 连接器，MIT）/ case3 rev_a/rev_b（真实前后对）/ prompt-badge-4layer（295 器件 2855 走线，性能）。

### M1 首个端到端垂直功能 — ✅ 完成（后端+前端+浏览器实测全链路）
- [x] parser 增量：器件 attrs/value/manufacturer_part/supplier_part/footprint_title；板框 path/geometry（rect/polyline/curve/unknown）。52 项相关测试不回归。
- [x] baseline.py：create/inspect/语义哈希/文件哈希/findings 指纹/行号漂移不变。
- [x] design_tests.py：规格校验 + 10 断言（component_exists/count/value_equals/unchanged/footprint/position/outline/preserve_pad_net/no_unexpected_deletions/no_new_findings）+ 聚合门禁。
- [x] CLI：baseline create/inspect、spec init/validate、test、regression、studio。
- [x] studio.py：本地 HTTP + JSON API（health/state/run/spec validate/save/generate），仅 127.0.0.1。
- [x] 演示链路真实跑通：before PASS(6/6) → after-moved FAIL（J1 位移 1.2mm>0.05mm，常规体检无新增告警）→ after-deleted FAIL（拦截删除+新增问题）。
- [x] 新增测试 52 项（test_design_tests 36 + test_studio_rc3 16）全过。
- [x] Studio 前端（studio-frontend 子代理交付，主代理集成修复 canvas-empty[hidden] CSS bug）：真实 PCB 画布/平移缩放选择/图层/搜索/双画布同步/差异箭头/测试创建/失败定位。
- [x] 浏览器 CDP 实测：1920×1080/1440×900/1366×768 截图 + 缩放/平移/选择/定位/图层/双画布/叠加交互，0 控制台错误。
- [x] 三态画面（PASS/FAIL/INCONCLUSIVE）+ 假修复拦截 + 大型工程（2855 走线）+ 测试创建。
- [x] 基于真实截图的视觉改进：位号标签深色底衬+移至包围盒上方（improved-* vs main-*）。
- [x] M1 证据归档 docs/rc3/evidence/（27 截图 + README 索引 + 0 错误日志）。

### M2 完整硬件测试框架 — ✅ 核心完成（MCP 接入 + Agent 实验 + HTML 报告 + 基线信任修复）
- [x] MCP 5 独立只读工具（inspect_baseline/validate_test_spec/run_design_tests/compare_designs/explain_test_failure），原六工具契约兼容，总 11。
- [x] Agent 端到端实验：qwen4-max 自然语言生成规格 → MCP 验收 PASS→FAIL→PASS 闭环（evidence/agent-experiment/）。
- [x] 单文件 HTML 验收报告（html_design_report.py，CLI --html-out，评委免安装）。
- [x] 评审 P0-1 基线完整性/绑定信任修复（verify_baseline_integrity + _check_baseline_trust + --expect-sha256）。
- [x] 评审 P0-2 测试集成修复（--integration 454/453/0/0/1skip）。
- [x] 评审 P1 视觉整改（undefined 修复/标签避让/核心指标横幅/口径分离/已布线旗舰工程/表述纪律）。
- 详见 docs/rc3/RC3_REVIEW_RECTIFICATION.md。
### M3 Studio 旗舰工作台 — ✅ 核心完成
- [x] 多图层/搜索/双画布同步/风险叠加/可视化创建（M1）+ HTML 导出按钮/硬件约束表单/标签避让/核心指标横幅/口径分离。
- [x] 第二轮：wheel 打包修复（package-data）+ 净室安装浏览器验证；语义差异父子归组（1连接器+16焊盘）；规则级问题聚合（W004×380 等）。
- [x] 约束锁定交互：右键菜单 7 种锁定 + 约束管理面板（启停/定位/规格指纹/基线哈希/未保存提示）+ 画布锁图标（可显隐）。
- [x] 丝印/位号去重 + 缩放密度；旗舰运行 FAIL 2.000mm 截图；大型工程性能数据（m3-perf.json）。
- 详见 docs/rc3/RC3_REVIEW2_RECTIFICATION.md。
### M4 硬件专业能力增强 — ✅ 核心完成（硬件约束 + 跨文档一致性 + 引脚级拓扑子集 + 性能优化）
- [x] pad_distance_max / track_width_min / net_track_length_max / via_count_change（16 测试 + 测量线叠加 hw-*.png）。
- [x] 修改影响分析（impact.py）+ MCP analyze_impact + Studio「影响范围」（U1→6网/9器件）。
- [x] 第三轮：跨文档器件一致性（component_review.py）：BOM value 空 bug 修复（实例值优先器件库）；
      component_value_equals scope=pcb/schematic/both；sch_pcb_value_consistent；procurement_identity_consistent；采购风险标记。
- [x] 升级 A/B/C/D 实验（crossdoc-abcd-experiment）：B 单侧改值 FAIL / C 电气PASS+采购待核实 / D 全PASS+采购同步 / control FAIL / D指纹≠A，闭环=True。
- [x] Studio 跨文档对照面板（m4-crossdoc-panel.png：阻值 原理图5.1k/PCB10k/BOM5.1k 已确认不一致红行）。
- [x] 引脚级拓扑可靠子集（pin_topology.py 并查集）：U1 NE555 8 引脚网络正确；pin_net_consistency 断言；引脚互换负向；网络重命名 vs 连接变化区分。
- [x] MCP review_component 工具（总 13 工具）。
- [x] 性能优化（PERFORMANCE.md）：clearance 扫描剪枝 run_rules 2630→444ms；run_rules 内容哈希缓存 repeat 5272→123ms；首次核心 1301ms<5s、重复 123ms<1.5s。
- [x] 官方网表交叉验证尝试（official-crosscheck/）：lceda-pro headless 导出返回空、源网表 API 未实现 → 如实记录局限，不伪造。
- [x] 引脚拓扑跨板/顺序依赖修复（第四轮 P0-2）：板级隔离 + component_id 身份 + 焊盘按 num 集合聚合（禁止静默覆盖），
      随机重排结果不变；多板同位号/重复器件保守 INCONCLUSIVE。test_pin_topology 9 项。
- [~] 引脚级完整 pin-pad 映射：DEVICE/SYMBOL 段不含显式 pin-pad 映射表，非极性器件号映射歧义 → 可靠子集 + INCONCLUSIVE（后续需官方器件库映射 API）。
- [x] 采购物料三方一致性（第四轮 P0-1）：可信物料快照（哈希校验+独立锚点）+ procurement_spec_matches_design 断言 +
      基线→当前物料变更风险入核心 review_component；官方 LCSC 复核 C23186/C23189/C25804；升级 A/B/C/D 闭环=True。
- [x] 浏览器端到端性能（第四轮 P1）：冷534/热374/重复163/缓存失效169ms（browser-perf.json），缓存正确失效。
- [~] 官方网表交叉：headless 与可见渲染会话 getNetlist 均返回空、源网表 API 未实现 → 如实记录局限（official-crosscheck/）。
- [x] 基线敏感性处理：BOM 修复改变语义快照 → 重生成演示基线（rc3-demo/rc3-demo-flagship）+ 文档化信任锚点行为；优化后旗舰 FAIL 2/3、主演示 FAIL 5/6 验证不变。

### M5 真实验证及比赛交付 — 🔧 进行中
- [x] wheel 净室安装浏览器验证（P0-1）；全量回归绿；Agent 独立使用实证（自然语言闭环 + A/B/C）。
- [x] 第六轮冻结准备：wheel 复验含全部新模块（material_snapshot/pin_topology/component_review/impact 净室导入+功能正确）；
      真实社区工程浏览器验收（STM32Ruler 异形板/RealPassKeyBand，0错误）；官方制造文件导出路径研究（headless 不可用，如实记录）；
      文档一致性（18断言/13工具）；全量回归 516/515/0/0/1skip。
- [x] 旗舰演示候选：采购物料三方不一致真实反例（C23189↔0603WAF5101T5E）+ J1 机械位置约束（DEMO_SCRIPT）。
- [x] 中文 README RC3 概述 + 评委指南 JUDGES_GUIDE_RC3.md（30秒/3分钟/3可运行案例/验收索引/真实限制）。
- [x] 演示脚本 DEMO_SCRIPT.md（4分钟反向设计 + 表述纪律）。
- [ ] 负责人录主视频 + 社区首帖 + 核对表单正式提交（待本人指示，M5 唯一用户 gated 阻断项）。
- [ ] 统一模型兼容性回归（RC3 稳定后，开发期不反复付费矩阵）。
### M5 真实验证及比赛交付 — 待启动（独立工程验证/全回归/Agent 独立使用/净室/演示案例/文档一致性/RC3 候选）

## 当前进行中
- M1 已完成。准备推进 M2（MCP 只读工具接入 + Agent 端到端实验）。

## 已知缺陷/限制
- 板框曲线/未知轮廓 → board_outline_unchanged INCONCLUSIVE（已显式披露）。
- 器件本体无精确 courtyard IR，画布用焊盘推导包围盒（标注非精确装配外形）。
- no_new_findings 依赖基线 findings 指纹；配置变化 → INCONCLUSIVE 披露。
- LINE/ARC/VIA 渲染路径已实现，真实大数据走线渲染已在 prompt-badge（2855）实测通过。

## 下一步（M3 旗舰工作台增强）
1. Studio 导出按钮接入单文件 HTML 报告（当前 CLI --html-out 已可用；前端 exportReport 增 HTML 选项）。
2. 大型工程交互性能持续优化（视口裁剪/空间索引已具备；2855 走线运行约 3s，前端运行态等待提示）。
3. 多轮视觉验收 + 更多真实工程兼容。
4. M4 引脚级网络映射可靠子集 + 焊盘距离约束 + 网表交叉验证。

## 需本人决定的重大事项
- 暂无（常规技术细节自主处理）。发布/推送/赛事提交一律待本人明确指示。
