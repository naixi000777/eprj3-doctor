# RC3 参赛演示与交付素材

> **历史版本素材记录（RC3）｜不作为当前宣传或验收口径。** 本页涉及 537 项测试等 RC3 时期数字，均属历史；当前 CC1 口径为 686 项（685 通过 / 1 平台跳过 / 0 失败）、7 家模型厂商参测且 6 家四任务全过、28 份最终回答，当前入口见 [根 README](../../README.md)、[CC1 评委指南](../final/judges/JUDGES_3MIN.md)与 [CC1 多模型实测](../cc1-matrix/README.md)。

#嘉立创EDA AI生态热身赛

> 核心命题：让 PCB 像软件一样拥有自动化测试；让 AI 每一次改板都能被独立验收。
> 表述纪律：「常规体检无新增错误，但违反工程师原有约束」；不宣传整板零告警/官方 DRC 全通过；
> 9 条已有 W001 丝印告警是历史遗留，不得称归零。

## 三大旗舰案例

### 案例一：采购物料三方不一致（5.1kΩ / 5.6kΩ / 10kΩ）
- 原始 R1 采购身份本身错误：Supplier C23189 官方对应 0603WAF5601T5E（5.6kΩ），但工程 Manufacturer 写 0603WAF5101T5E（实为 C23186，5.1kΩ）。
- AI 仅改 PCB Value→10k（B）：跨文档一致性 FAIL。
- 原理图 PCB 同步 10k 但采购身份仍错（C）：电气值 PASS，**权威物料规格 FAIL**（不能仅凭两文档同 C 号合格）。
- 正确同步 C25804/0603WAF1002T5E（D）：全部 PASS 7/7。
- 真实官方来源：lcsc.com/product-detail/C23186.html / C23189.html / C25804.html（含查询时间+快照哈希）。
- 演示：`python scripts/rc3_crossdoc_experiment.py`；Studio 跨文档对照面板 m4-crossdoc-panel.png。

### 案例二：四层 PCB 连接器偏移 2mm
- prompt-badge-4layer（295 器件/2855 走线），J1 Type-C 板边机械约束。
- 可视化锁定连接器位置（右键「锁定位置」容差 0.05mm）→ 修改前后双画布对照。
- 常规检查无新增 error（no_new_findings PASS）；设计约束发现 2.000mm 偏移（position_unchanged FAIL，达允许值 40 倍）。
- 演示：`python scripts/rc3_flagship_prepare.py`（需 prompt-badge 源）；该工程布局截图已从第二轮公开候选移除（许可待确认）。

### 案例三：AI 修改回归与假修复拦截
- 删器件使告警消失 → no_unexpected_deletions FAIL。
- 关规则刷零 → 依赖规则关闭 INCONCLUSIVE/FAIL。
- 基线不一致 → 信任校验阻断（ERROR exit2/3）。
- 未覆盖变化 → INCONCLUSIVE。
- 恢复原始工程无法冒充指定合法修改（control 复制 A 仍 FAIL）。
- 演示：`python scripts/rc3_agent_abc_experiment.py`、`python scripts/rc3_p0_1_repro.py`。

## 4 分钟主视频录屏脚本
| 时间 | 画面 | 口播要点 |
|---|---|---|
| 0:00–0:30 | 开场：AI 改板后告警归零≠设计正确 | 「AI 说改好了，为什么我仍拒绝这次改版？」 |
| 0:30–1:20 | 案例二：Studio 锁定 J1→双画布→2mm 偏移红横幅 | 常规无新增 error，但机械约束 0.05mm 容差被超 40 倍 |
| 1:20–2:20 | 案例一：跨文档对照→权威物料不一致→同步 C25804 通过 | 三方物料一致性，官方来源独立验收 |
| 2:20–3:10 | 案例三：删器件/关规则/基线篡改被拦截 | 假修复拦截，四态判定 |
| 3:10–3:40 | 独立 Agent 自然语言→规格→验收闭环 | AI 原生，模型不决定 PASS/FAIL |
| 3:40–4:00 | 净室 wheel 安装+全量回归 537/536+CI 全绿 | 可复现、零第三方依赖、口号+话题标签 |

## 60 秒社区短视频脚本
- 0–10s：钩子「AI 改板告警归零，板子却废了？」
- 10–30s：J1 连接器 2mm 偏移双画布+红横幅（视觉冲击）。
- 30–45s：采购物料三方不一致→官方核实→同步通过。
- 45–60s：「让 PCB 像软件一样有自动化测试」+ 仓库链接 + #嘉立创EDA AI生态热身赛。

## 视频封面文案
- 主标题：「AI 说 PCB 改好了，为什么我仍然拒绝这次改版？」
- 副标题：EPRJ3 Doctor Studio — 硬件自动化测试与工程回归验证
- 角标：18 断言 · 13 MCP 工具 · 537 测试 · 零第三方依赖

## 社区首次试用文案
> 开源工具 EPRJ3 Doctor Studio RC3：把硬件设计要求写成声明式测试，AI 每次改板都能被独立验收。
> 离线解析嘉立创 .eprj3，确定性算法判定（模型不决定 PASS/FAIL），Studio 可视化定位失败对象。
> 旗舰反例：连接器偏移 2mm 常规体检无新增 error 却被设计约束捕获；采购物料三方不一致独立核实。
> 净室 wheel 安装即用，537 项测试、536 通过、1 平台跳过、零失败。欢迎试用反馈误报/漏报/兼容问题。#嘉立创EDA AI生态热身赛
> 仓库：https://github.com/naixi000777/eprj3-doctor （rc3-dev 分支）

## 可直接运行的演示命令
```bash
pip install .                                   # 净室 wheel，前端资源随包分发
# 一键演示（自包含：生成 before/after + baseline + spec，可选启动 Studio；无需 EDA/模型/外部工程）
python scripts/rc3_demo_prepare.py --out ../rc3-demo --studio
python scripts/verify.py --offline              # 全量离线回归：537 项/536 通过/1 平台跳过/零失败
python scripts/rc3_crossdoc_experiment.py       # 自包含 A/B/C/D 物料实验（独立输出 ../rc3-crossdoc-repro，不改写正式证据）
python scripts/rc3_p03_crossdir_replay.py       # 跨目录 wheel 仓外重放
```
> 受控脚本构造的 after-moved/after-deleted 为**实验性质**错误案例（provenance.json 明确标注）。
> 2mm 偏移是 0.05mm 允许值的 **40 倍**；1.2mm 是 24 倍。

## 演示工程恢复方式
- 演示副本由脚本从署名 MIT fixture（tests/fixtures/typec-breath-led）派生到仓库外工作目录，原始 fixture 只读。
- 恢复：删除工作目录副本，重跑生成脚本即可；fixture 与历史证据不受影响。
- 大型真实工程（prompt-badge 等）不 vendor，按 THIRD_PARTY_NOTICES 获取源后由脚本派生。

## 评委 3 分钟快速体验入口
[docs/rc3/JUDGES_GUIDE_RC3.md](JUDGES_GUIDE_RC3.md)（30 秒理解 / 3 分钟离线体验 / 3 可运行案例附预期退出码 / 验收索引 / 真实限制）。

## README 展示截图
- evidence/improved-01-main-1920.png（工作台主界面）
- 四层工程截图已从第二轮公开候选移除（许可待确认）；历史数据与来源见证据索引。
- evidence/m4-crossdoc-panel.png（跨文档物料一致性）
- evidence/real-stm32ruler.png（真实异形板工程）
