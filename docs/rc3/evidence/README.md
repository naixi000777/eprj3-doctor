# RC3 M1 浏览器实测证据索引

> 全部截图由 CDP 驱动真实 Chrome 158（headless）对本地 Studio 服务交互采集，非源码推测。
> 采集脚本：scripts/rc3_browser_verify.mjs（主链路+三尺寸）、scripts/rc3_capture_states.mjs（多状态）。
> 驱动：scripts/cdp.mjs（Node 24 内置 WebSocket/fetch，零第三方）。
> 工程：case1-555-typec-breath-led（MIT）；大型工程 prompt-badge-4layer（295器件/2855走线）。
> 所有截图 errors.json 均为空（0 控制台错误/异常）。

## 主链路（improved-* 为视觉改进后版本）
| 文件 | 画面 |
|---|---|
| improved-01-main-1920.png | 工作台完整主界面（双画布对比，1920×1080，位号标签底衬改进后） |
| improved-02-select-J1.png | PCB 画布元件选中（J1 高亮 + 右侧属性） |
| improved-03-tests-run.png | 运行测试 FAIL 5/6 |
| improved-04-fail-focus.png | 点击 T001 失败自动聚焦 J1：基线幽灵 + 容差圈±0.05mm + 位移箭头 1.200mm |
| improved-05-dual-compare.png | 修改前后双画布同步对照 |
| improved-06-overlay-diff.png | 差异叠加风险地图（幽灵轮廓 + Δ1.200mm 箭头） |
| improved-07-zoomed.png | 滚轮指针中心缩放 |
| improved-08-spec-json.png | 声明式测试规格 JSON 查看/编辑弹窗 |
| improved-09-main-1440.png | 1440×900 桌面尺寸 |
| improved-10-main-1366.png | 1366×768 桌面尺寸 |

## 多状态（state-*）
| 文件 | 画面 |
|---|---|
| state-pass-1920.png | 正常验收通过（PASS 青绿，before+基线 6/6） |
| state-inconclusive-1920.png | 验证不充分（INCONCL 紫，无基线 6 条 baseline_required） |
| state-fakefix-dual.png | 假修复拦截（删 R4，FAIL） |
| state-fakefix-deletion.png | 假修复 no_unexpected_deletions 失败定位 |
| state-large-board-1920.png | 大型真实工程 prompt-badge-4layer 全密度（2855 走线/6 图层/真实丝印） |
| state-large-board-zoom.png | 大型工程放大（353%） |
| state-test-creation.png | 选中 J1 → 锁定位置/保持封装 创建断言 |

## 关键真实数据
- J1 before (5.588, 6.096)mm → after (6.788, 6.096)mm，位移 1.200mm > 容差 0.050mm → T001 FAIL。
- 常规体检 no_new_findings 仍 PASS（无新增告警）——「告警归零 ≠ 设计正确」核心论点。
- 大型工程解析 113/113 文档、80043/80043 记录、0 警告；规则 E001-E006/W001-W004 PASS、W005 SKIP。

## 复现
```
python scripts/rc3_demo_prepare.py
eprj3-doctor studio <demo>\before --compare <demo>\after-moved --spec <demo>\design-tests.json --baseline <demo>\baseline.json --port 8765
node scripts/rc3_browser_verify.mjs --url http://127.0.0.1:8765 --tag improved
```

## 评审整改后截图（fixed-* / flagship-*）
| 文件 | 画面 |
|---|---|
| fixed-01-main-1920.png | 整改后主界面（工程树 24/5 修复、口径分类汇总） |
| fixed-04-fail-focus.png | 核心指标横幅 1.200mm/允许0.050/超出1.150/24倍 + 标签避让 + 机器字段/证据可折叠 |
| fixed-05-dual-compare.png / fixed-06-overlay-diff.png | 双画布 / 差异叠加（标签避让后） |
| fixed-09-main-1440.png / fixed-10-main-1366.png | 1440/1366 尺寸 |
| flagship-01-main-1920.png | 已布线旗舰 prompt-badge-4layer（295器件/2855走线）双画布 |
| flagship-04-fail-focus.png | J1 Type-C 机械约束失败定位（y_mm Δ2.000mm，语义差异17项） |
| report-html.png / design-test-report.html | CLI 单文件 HTML 验收报告 |
| studio-export-report.html | Studio 导出按钮生成的 HTML 报告 |

## 评审整改证据
- p0-1-baseline-fix/repro-results.json：两反例修复后真实结果（ERROR exit2 阻断）。
- agent-experiment/：qwen4-max 自然语言生成规格 + MCP 闭环 PASS→FAIL→PASS。
- 详见 docs/rc3/RC3_REVIEW_RECTIFICATION.md。

## 已布线旗舰复现
```
python scripts/rc3_flagship_prepare.py
eprj3-doctor studio <flagship>\before --compare <flagship>\after-moved --spec <flagship>\design-tests.json --baseline <flagship>\baseline.json --port 8770
node scripts/rc3_browser_verify.mjs --url http://127.0.0.1:8770 --tag flagship
```

## M4 硬件约束可视化（hw-*）
| 文件 | 画面 |
|---|---|
| hw-01-modal.png | 硬件约束创建表单（焊盘距离/线宽/走线长度） |
| hw-02-run.png | 加入 pad_distance_max T007 后运行 FAIL 5/7 |
| hw-03-distance-focus.png | J1↔R1 红色测量线「中心距 7.445mm (限 3.000)」+ 焊盘标记 + 检查器详情 |
| m4-impact-analysis.png | U1 修改影响范围 6网/9器件（逐网焊盘/走线/过孔+共网器件） |

复现：`node scripts/rc3_hw_verify.mjs`（需 8765 服务运行）；`node scripts/rc3_impact_verify.mjs`（影响分析）。

## M4 第三轮：跨文档一致性 / 引脚拓扑 / 性能
| 文件 | 内容 |
|---|---|
| m4-crossdoc-panel.png | R1 跨文档对照 + 权威物料规格判定（C23189 官方0603WAF5601T5E/5.6k vs 工程0603WAF5101T5E，来源URL+快照哈希） |
| crossdoc-abcd-experiment/ | A/B/C/D 升级实验（含 T007 采购规格断言：A/B/C 采购FAIL、D全PASS7/7、control FAIL、闭环=True） |
| material-snapshot/lcsc-resistors.json | 可信物料快照（C23186/C23189/C25804 官方核实，来源/查询时间/内容哈希） |
| browser-perf.json | 浏览器端到端性能（冷534/热374/重复163/缓存失效169ms，各5次中位数+最大值） |
| real-stm32ruler.png / real-realpasskeyband.png | 真实社区工程浏览器验收（STM32Ruler 异形板32器件509走线PARTIAL / RealPassKeyBand 50器件FULL） |
| real-project-acceptance.json | 真实工程验收数据（画布渲染+器件/网络计数+覆盖状态，0错误） |
| official-crosscheck/ | 官方网表交叉验证尝试（headless 导出空，如实记录局限） |
| perf-profile.json | 分阶段性能剖析（run_rules 2630→444ms；repeat 5272→123ms） |

复现：`python scripts/rc3_crossdoc_experiment.py`；`node scripts/rc3_crossdoc_verify.mjs`（需 8772 B工程服务）；
`python scripts/rc3_official_crosscheck.py`；`python scripts/rc3_profile.py`；`python scripts/rc3_build_material_snapshot.py`；
`node scripts/rc3_browser_perf.mjs http://127.0.0.1:8770`；`node scripts/rc3_real_project_verify.mjs`（需 8773/8774 服务）。详见 docs/rc3/PERFORMANCE.md。

## 第二轮评审整改证据
| 文件 | 内容 |
|---|---|
| package-smoke.json / package-wheel-browser.png | wheel 净室安装 + 浏览器真实加载 PCB（P0-1） |
| agent-abc-experiment/ | A/B/C 保留合法变更闭环（P0-2） |
| annular-investigation/ | 380 孔环告警调查结论（P1） |
| m3-flagship-run-fail.png / m3-flagship-j1-2mm.png | 旗舰运行 FAIL 2.000mm + 40倍横幅 |
| m3-flagship-diff-grouped.png | 语义差异父子归组（1连接器+16焊盘） |
| m3-flagship-issues-aggregated.png | 规则级聚合 W004×380/E001×48/E004×19 |
| m3-ctx-menu.png / m3-lock-icons.png / m3-constraint-panel.png | 右键锁定菜单/锁图标/约束面板+规格指纹 |
| m3-perf.json / m3-verify2.json | 大型工程性能与交互验证数据 |

复现：`python scripts/rc3_package_smoke.py` + `node scripts/rc3_package_browser.mjs`；
`python scripts/rc3_agent_abc_experiment.py`；`python scripts/rc3_annular_investigation.py`；
`node scripts/rc3_m3_verify.mjs` + `node scripts/rc3_m3_verify2.mjs`。
