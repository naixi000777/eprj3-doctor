# RC3 第二轮独立评审整改报告

> 逐项回应评审 P0/P1/M3 与 7 项交付要求。全部附真实运行证据。保留 RC2 稳定版与独立 rc3-dev 工作树。

## 1. 全新 wheel 安装后的浏览器实际验证（P0-1 ✅）
- 根因：pyproject.toml 缺 package-data，wheel 不含 studio_static。
- 修复：`[tool.setuptools.package-data] eprj3_doctor = ["studio_static/*.html","*.js","*.css","*.svg"]`。
- 净室流程（scripts/rc3_package_smoke.py）：临时目录复制源码 → pip wheel 构建 → 全新 venv 安装（非 editable）→
  导入路径在 site-packages → 仓库外启动（清空 PYTHONPATH）→ HTTP 全 200。
- wheel 内含 app.js/canvas.js/index.html/style.css；`/`、`/static/*`、`/api/health` 均 200。
- 浏览器（scripts/rc3_package_browser.mjs）：wheel 安装版真实加载 PCB，10/10 器件，画布 22677 非背景像素，0 错误。
- 证据：evidence/package-smoke.json、package-wheel-browser.png。守卫测试 tests/test_package_data.py 4 项。

## 2. A/B/C 真实保留合法变更的修复实验（P0-2 ✅）
- scripts/rc3_agent_abc_experiment.py：合法改 R1 5.1k→10k + 非法 J1 +1.2mm。
  A 原始 / B 合法+非法 / C 从 B 只恢复 J1 保留 R1=10k / control 复制 A。
- 冻结规格（qwen4-max 真实生成，含 T005 component_value_equals R1=10k「合法变更必须完成」）：
  A 位置PASS/值FAIL；B 位置FAIL/值PASS；**C 全PASS**；control 值FAIL。
- **C 与 A 语义指纹不同**；规格绑定基线后未修改；对照证明复制 A 不满足合法变更要求。
- `closed_loop_preserves_legal_change=True`。真实 Agent（模型生成规格）与脚本编排（受控文件修改）明确区分。
- 证据：evidence/agent-abc-experiment/（model-generation/design-tests-frozen/result-A/B/C/control/experiment-log）。
- 旧实验口径已修正（不宣传为 Agent 自主精准修复）；官方客户端逐件复核为后续可选步骤。

## 3. 380 条孔环告警调查结论（P1 ✅）
- scripts/rc3_annular_investigation.py：**380 条全为过孔（焊盘 0），全部同一规格**外径 0.5207mm(20.5mil)/孔 0.3048mm(12mil)/环宽 0.108mm。
- 原始记录核对（PCB1.epcb2:25709 holeDiameter:12 viaDiameter:20.5）→ mil→mm 换算正确，无单位错误。
- 判定：**配置不匹配**——默认阈值 0.15mm 比该板 0.108mm 过孔环宽工艺更严；规则按定义正确触发，非误报/非解析偏差。
- 处置：不自动放宽阈值；用户按实际工艺经 .eprj3doctor.json 设 min_annular_ring_mm（0.10 则消除，0.15 则真实违规保留）。
- 最小回归 tests/test_annular_regression.py 5 项（代表过孔默认告警/工艺阈值不告警/单位换算/真实违规仍告警/旗舰 380 同规格）。
- 证据：evidence/annular-investigation/。

## 4. 约束锁定界面真实截图（M3 核心交互 ✅）
- 右键菜单（m3-ctx-menu.png）：选中元件右键「约束 J1」→ 锁定位置/保持旋转/保持封装/禁止删除/保持焊盘网络/指定属性值/焊盘距离。
- 约束管理面板：spec-list 显示锁类型徽标+启停开关（●/○）+点击定位元件；规格指纹（FNV）+基线哈希+未保存•提示。
- 画布锁图标（m3-lock-icons.png）：受保护器件青绿锁徽标，设置可显示/隐藏。
- 断言参数编辑/删除（inspector）；导入导出经 JSON 弹窗+保存。
- 验收模式冻结约束：规格绑定基线 sha256，运行结果绑定规格指纹（specFingerprint）。

## 5. 旗舰四层工程完整验收截图（M3.5 ✅）
- m3-flagship-run-fail.png / m3-flagship-j1-2mm.png：prompt-badge-4layer 实际运行 **FAIL 2/3**，
  J1 Type-C **2.000mm 位移**红色横幅「允许0.050·超出1.950·达允许值40倍」+基线幽灵+箭头+容差圈。
- no_new_findings(error) PASS（无新增错误）+ position_unchanged FAIL —— 评审要求的表述成立。

## 6. 大型工程真实加载及交互性能数据（M3.6 ✅）
- evidence/m3-perf.json：旗舰加载至可交互 ~9.6s（含 2.3MB IR + diff 计算），运行验收 ~4.5s（2855 走线）。
- 画布视口裁剪 + 4mm 网格空间索引；缩放 928% 交互流畅；解析 113/113 文档 80043 记录 0 警告。
- 状态区分：未运行/运行中/PASS/FAIL/INCONCLUSIVE/ERROR 徽章（run-badge）真实切换。

## 7. 最新回归统计和已知局限
- `verify --integration`：见下方运行统计（含打包守卫 4 + 孔环回归 5 + 硬件约束 16）。
- 语义差异父子归组（m3-flagship-diff-grouped.png）：1 连接器移动归组 16 关联焊盘，可展开。
- 规则级问题聚合（m3-flagship-issues-aggregated.png）：W004×380 / E001×48 / E004×19 / W001×3 归组，点击展开逐条定位。
- 口径分离：修改影响/体检告警/设计测试/解析警告独立统计。
- 丝印/位号去重：位号丝印已由标签绘制时跳过；缩放密度控制。
- 已知局限见 docs/rc3/KNOWN_LIMITATIONS.md（孔环阈值需用户按工艺配置；引脚级映射/网表交叉验证为 M4 续）。

## 纪律
RC2 稳定版保留；独立 rc3-dev 工作树；未 commit/push/tag；模型仅用已授权本地反代（免钥无新增费用）。