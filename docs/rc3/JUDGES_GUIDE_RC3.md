# EPRJ3 Doctor Studio RC3 — 评委指南

> **历史版本评委指南（RC3）｜当前评审指南见 [CC1 评委三分钟指南](../final/judges/JUDGES_3MIN.md)。** 本页的 537、376 项测试及当时模型口径均为 RC3/RC2 历史数字，不代表 CC1；CC1 当前为 686 项测试、13 个只读 MCP 工具、7 家模型厂商参测/6 家四任务全过/28 份回答、`competition-rc1` 预发行。

#嘉立创EDA AI生态热身赛

> 工具生态赛道。RC3 在 RC2 稳定内核（11 规则 / Verified Fix / 六工具 MCP / 376 测试）之上，
> 新增**声明式硬件设计测试框架** + **本地可视化工作台** + **AI Agent 原生测试能力**。
> 核心命题：**AI 改板后即使常规体检无新增错误，仍可能违反工程师原有设计约束；EPRJ3 Doctor 独立发现并可视化解释。**

## 30 秒理解
- 软件开发有 Git/Lint/pytest/回归测试/CI；硬件工程同样需要可持续复用的设计验收体系。
- 用户把设计要求写成**声明式测试**（JSON，18 种内置断言，无任意代码）；AI 可辅助生成；
  工具用**确定性算法**对真实 `.eprj3` 工程验收；每次改板后重跑，识别非预期变化。
- **模型输出不决定 PASS/FAIL**；最终判定来自真实工程数据与确定性逻辑。无模型也能完整运行。

## 3 分钟离线体验（零第三方 Python 依赖）
```bash
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor && git checkout rc3-dev && pip install .
python scripts/verify.py --offline        # 全量离线回归（纯 Python，无外网）：537 项/536 通过/1 平台跳过/零失败
# 一键演示：从仓库内署名 MIT fixture 自动生成 before/after-moved/after-deleted + baseline.json + design-tests.json，并启动 Studio
python scripts/rc3_demo_prepare.py --out ../rc3-demo --studio
# 浏览器自动打开 http://127.0.0.1:8765 → 点「运行测试」→ 点 T001 失败 → 画布定位 J1 + 位移箭头（1.2mm，超 0.05mm 容差 24 倍）
```
> 无需 EDA 客户端、无需模型 API、无需额外工程源、无开发机路径即可独立复现。
> 输出到独立新建目录（默认仓库外 ../rc3-demo），不覆盖用户已有工程（需 --force 才覆盖）。
> 手动命令链（等价）：`rc3_demo_prepare.py --out ../review-demo` → `baseline create ../review-demo/before -o ../review-demo/baseline.json`
> → `spec init ../review-demo/before --designator J1 --lock position --baseline ../review-demo/baseline.json -o ../review-demo/design-tests.json`
> → `test ../review-demo/after-moved --spec ../review-demo/design-tests.json --baseline ../review-demo/baseline.json`（FAIL exit1）。

> **路径占位符**：`<repo>`=克隆的仓库根目录；`<demo>`/`<flagship>`=演示工程工作目录（仓库外，由脚本生成，不 vendor 进仓库）。
> `python scripts/rc3_demo_prepare.py --out <demo>` 从署名 MIT fixture 生成最小复现演示（J1 连接器偏移）；
> `python scripts/rc3_flagship_prepare.py --out <flagship>` 生成已布线四层旗舰演示（需先获取 prompt-badge 源，见 THIRD_PARTY_NOTICES）。
> **完全自包含实验**（无需外部工程）：`python scripts/rc3_crossdoc_experiment.py`（A/B/C/D 物料一致性，从 tests/fixtures/typec-breath-led 派生）。

## 3 个可运行测试案例（附预期结果）

### 案例 1：旗舰反例——常规体检无新增错误，但违反机械位置约束
```bash
eprj3-doctor test <demo>\after-moved --spec <demo>\design-tests.json --baseline <demo>\baseline.json
```
**预期**：退出码 **1**，总体 **FAIL**；T001 `position_unchanged` FAIL（J1 位移 1.200mm > 容差 0.050mm）；
T006 `no_new_findings` **PASS**（无新增错误级问题）。即「告警无新增 ≠ 设计正确」。

### 案例 2：假修复拦截——删器件使告警消失
```bash
eprj3-doctor test <demo>\after-deleted --spec <demo>\design-tests.json --baseline <demo>\baseline.json
```
**预期**：退出码 **1**，FAIL；`no_unexpected_deletions` FAIL（R4 被删）+ `no_new_findings` FAIL。

### 案例 3：基线篡改阻断（信任校验）
```bash
python scripts/rc3_p0_1_repro.py
```
**预期**：反例 A（绑定 sha=64零）与反例 B（篡改快照保留旧 sha）均 **ERROR 退出码 2 阻断**，
strict=false 也不 PASS；正常基线+真实违规仍 FAIL 退出码 1。详见 evidence/p0-1-baseline-fix/repro-results.json。

## 已布线旗舰工程（真实四层板）
```bash
python scripts/rc3_flagship_prepare.py    # prompt-badge-4layer：295器件/2855走线
eprj3-doctor studio <flagship>\before --compare <flagship>\after-moved \
  --spec <flagship>\design-tests.json --baseline <flagship>\baseline.json --port 8770
```
J1 Type-C 板边机械约束，+Y 2mm：`no_new_findings(error)` PASS + `position_unchanged` FAIL（2.000mm，达允许值 40 倍）。

## AI Agent 自然语言闭环（真实模型实证）
```bash
python scripts/rc3_agent_experiment.py        # 自然语言→规格→PASS→FAIL→PASS
python scripts/rc3_agent_abc_experiment.py    # A/B/C 保留合法变更（C 全PASS，C≠A 指纹）
```
模型走已授权本地反代（免钥）；归档模型请求响应/规格/工具调用/结果于 evidence/agent-experiment*。

## 独立验证证据
- 全量回归：`python scripts/verify.py --integration`（含官方 validate-source.js）。
- wheel 净室安装浏览器验证：`python scripts/rc3_package_smoke.py` + `node scripts/rc3_package_browser.mjs`。
- 浏览器实测截图（CDP 真实 Chrome）：evidence/（主链路/三尺寸/三态/假修复/大型工程/约束锁定/影响分析/HTML报告）。
- 380 孔环告警调查：evidence/annular-investigation/（配置不匹配结论，非误报）。

## 验收索引
[ACCEPTANCE.md](ACCEPTANCE.md)（M0–M4 逐项 + 两轮评审整改）· [RC3_REVIEW_RECTIFICATION.md](RC3_REVIEW_RECTIFICATION.md) ·
[RC3_REVIEW2_RECTIFICATION.md](RC3_REVIEW2_RECTIFICATION.md) · [evidence/README.md](evidence/README.md)。

## 真实限制（不夸大）
- 离线 DFM 为有限几何范围预检查，不替代投板前完整官方 DRC；宣称官方 DRC 通过须真实调用客户端存证。
- 器件外形为焊盘推导包围盒（非精确装配外形）；板框曲线/未知轮廓→INCONCLUSIVE。
- 引脚级完整 Component→Pin→Net→Pad→Track 映射与官方网表交叉验证为后续项；当前影响分析为 PCB 焊盘网络可靠子集。
- 孔环等阈值需用户按实际工艺配置；工具不自动放宽阈值压低告警。
- 详见 [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)。

## 纪律
RC1/RC2/main 成果保留；独立 rc3-dev 工作树；未经负责人明确指示不 commit/push/tag/发布/赛事提交；
模型仅用已授权环境（本地反代免钥），不新增未经确认费用；第三方工程不 vendor 进仓库（溯源 + 许可证）。
