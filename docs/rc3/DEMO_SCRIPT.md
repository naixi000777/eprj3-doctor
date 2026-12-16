# 旗舰参赛演示脚本（4 分钟视频反向设计）

> 案例：「AI 说 PCB 改好了，为什么我仍然拒绝这次改版？」
> 演示工程：case1-555-typec-breath-led（MIT, Jeason Liu / easyeda agent-eda-flow），
> J1=USB_5V_IN 连接器 @(5.588, 6.096)mm，U1=NE555DR，10 器件/26 焊盘/8 网络/40.64×25.4mm。
> 派生副本由 scripts/rc3_demo_prepare.py 生成于仓库外 <demo>（不 vendor 进仓库）。

## 核心论点（前 30 秒让评委看懂）

AI 修改后的工程**即使没有新增常规体检告警**，仍可能违反工程师最初的设计要求；
EPRJ3 Doctor 用声明式设计测试独立发现这种问题，并在画布精确定位。

真实证据：after-moved 中 J1 沿 +X 平移 1.2mm，常规体检 `no_new_findings` 仍 PASS（无新增告警），
但 `position_unchanged`（容差 0.05mm）FAIL，位移 1.2mm。

**表述纪律（评审 P1-6）**：视频与文案必须表述为「常规体检**无新增错误**，但违反工程师原有机械位置约束」。
 case1 修改前后均存在 9 条已有 W001 丝印告警（历史遗留），**不得**将其描述为「全部告警归零」。
 「无新增」与「归零」是不同口径：no_new_findings 比较的是前后 finding 指纹差集，不消除历史告警。

## 已布线旗舰工程（评审 P1-5）
 case1（10 器件 / 0 走线）保留为最小复现案例。另备 **prompt-badge-4layer**（295 器件 / 719 焊盘 /
 2855 走线 / 四层，官方示例）作为已布线旗舰演示：J1=TYPE-C 16PIN @(48.26,-45.39)mm 位于板边，
 机械约束要求保持位置（外壳 USB 开口）。after-moved 将 J1 沿 +Y 向内平移 2mm：
 `no_new_findings` 仍 **PASS**（无新增常规错误），`position_unchanged`（容差 0.05mm）**FAIL**（位移 2.0mm）。
 由 scripts/rc3_flagship_prepare.py 生成于 <flagship>（不 vendor 进仓库）。
 启动：`eprj3-doctor studio ...\before --compare ...\after-moved --spec ... --baseline ... --port 8770`。

## 旗舰候选二：采购物料三方不一致真实反例（第四轮评审发现）
 原始 R1 采购身份本身不一致：Supplier C23189 官方对应 0603WAF5601T5E（5.6kΩ），
 但工程 Manufacturer Part 写 0603WAF5101T5E（实为 C23186，5.1kΩ）。
 即使原理图与 PCB 都改成 10kΩ（C 工程），权威物料规格断言仍 FAIL——
 **不能仅凭两个文档写了相同 C 号就获得采购合格结论**。
 使用已核实 C25804/0603WAF1002T5E（10kΩ）同步采购身份后（D 工程），procurement_spec_matches_design PASS。
 可信物料快照来源：立创商城官方页（C23186/C23189/C25804），含查询时间与内容哈希。
 Studio 跨文档对照面板展示三方值 + 权威物料判定 + 来源 URL + 快照哈希（m4-crossdoc-panel.png）。
 复现：`python scripts/rc3_crossdoc_experiment.py`（A/B/C/D/control，crossdoc_closed_loop=True）。

## 分镜

### 第一阶段：导入与冻结约束（0:00–0:50）
1. `eprj3-doctor studio <demo>\before --baseline ... --spec ...`
2. Studio 打开真实 PCB 画布，展示 J1/U1 等器件与板框。
3. 点选 J1 连接器 → 右侧「锁定位置」按钮 → 生成 position_unchanged（tolerance 0.05mm）。
4. 点选 U1 → 「保持封装」。一键生成 no_unexpected_deletions / no_new_findings。
5. `baseline create` 冻结基线，展示 semantic_sha256。

### 第二阶段：受控修改（0:50–1:20）
6. 展示 after-moved 副本：J1 向内平移 1.2mm（脚本精确修改 COMPONENT x）。
7. 强调：这是「检查规则发现不了目标违规、但违反用户设计意图」的真实反例。

### 第三阶段：设计测试发现问题（1:20–2:20）
8. `eprj3-doctor test after-moved --spec design-tests.json --baseline baseline.json` → FAIL，退出码 1。
9. Studio 对比模式：双画布同步，J1 原始位置幽灵 + 移动箭头 + 容差 0.05mm / 实际 1.2mm 标注。
10. 点击失败测试 T001 → 画布自动聚焦 J1，右侧显示预期/实际/差异量与位移向量证据。
11. 对比常规体检：no_new_findings PASS（无新增告警）——突出「告警归零 ≠ 设计正确」。

### 第四阶段：修正并复验（2:20–3:00）
12. 恢复 J1 原始位置（保留用户要求的正确改动），再次运行 → PASS，退出码 0。
13. 展示四态 Verified Fix 与 no_op/fix_performed/target_satisfied 解释。

### 第五阶段：假修复与异常（3:00–3:40）
14. after-deleted：删除 R4 → no_unexpected_deletions FAIL + no_new_findings FAIL（拦截假修复）。
15. 展示 INCONCLUSIVE 画面（无基线/曲线轮廓/依赖规则关闭）与错误处理（规格错误退出码 2）。

### 收尾（3:40–4:00）
16. 导出单文件 HTML 报告（评委无需安装即可看真实结果）。
17. 口号：让 PCB 像软件一样拥有自动化测试；让 AI 每一次改板都能被独立验收。
18. #嘉立创EDA AI生态热身赛

## 可复现命令

```
python scripts/rc3_demo_prepare.py
eprj3-doctor baseline create <demo>\before -o <demo>\baseline.json
eprj3-doctor spec init <demo>\before -o <demo>\design-tests.json --designator J1 --designator U1 --lock position --lock footprint --lock no_delete --baseline <demo>\baseline.json
eprj3-doctor test <demo>\before --spec <demo>\design-tests.json --baseline <demo>\baseline.json   # PASS exit 0
eprj3-doctor test <demo>\after-moved --spec ... --baseline ...   # FAIL exit 1
eprj3-doctor studio <demo>\before --compare <demo>\after-moved --spec ... --baseline ...
```

## 纪律
- 若宣称官方 DRC 通过，必须真实调用客户端并保存原始结果；否则准确说明实际覆盖范围。
- 不将局部通过或未检查宣称整板合格；不伪造耗时/反馈。
