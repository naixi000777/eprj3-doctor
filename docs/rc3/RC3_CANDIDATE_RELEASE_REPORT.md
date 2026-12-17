# RC3 候选发布报告（EPRJ3 Doctor Studio）

> **历史版本候选发布报告（RC3）｜不作为当前发行或验收状态。** 文中 537、376 项测试、26 组计划及“待负责人确认发布”等均为 RC3 历史口径/当时状态。RC3 已作为历史基线；当前预发行为 CC1 的 `competition-rc1`（产品提交 `6e9be39`，686 项测试、13 个 MCP 工具、7 家参测/6 家四任务全过/28 份回答），见 [根 README](../../README.md) 与 [CC1 多模型实测](../cc1-matrix/README.md)。

#嘉立创EDA AI生态热身赛 · 工具生态赛道

> 状态：**候选冻结**（rc3-dev）。草稿 PR 触发 CI 全绿。正式合并 main / 打 rc3 标签 / 发布 Release / 新增付费操作均待负责人最终确认。

## 1. 候选 commit 与远程链接
- 候选 HEAD：**7179125ce1628ba02f1661d692fdfa17574041db**（rc3-dev 最新）。
- 提交链：6a97d96（核心）→ b04a787（测试）→ ad1229b（文档证据）→ 579380f（复现脚本/证据）→ 7179125（演示素材/模型计划/本报告）。
- **源码冻结锚点：src tree hash 799e7b03f987052ca19a9c63fa86daef99050c6a**（ad1229b 起源码不变，后续仅文档/脚本）。
- 远程分支：https://github.com/naixi000777/eprj3-doctor/tree/rc3-dev
- 基线：从正式 rc2 标签 3d07c35912c9f22813c010273578ddb5836651fc 创建；rc1=0aef1b5、rc2=41780054（tag object）保留。

## 2. PR 与 CI 运行链接
- 草稿 PR：https://github.com/naixi000777/eprj3-doctor/pull/2
- CI 运行：49842330489（pull_request 触发），**5 job 全绿**：upstream-compatibility、release-verification（ubuntu 3.10/3.11/3.12 + windows 3.11）。
- 唯一 annotation：Node.js 20 弃用提示（actions 强制跑 Node 24，非失败）。

## 3. 最终源码树哈希
- src tree hash：**799e7b03f987052ca19a9c63fa86daef99050c6a**（ad1229b 与 579380f 一致，源码冻结）。
- full tree hash（ad1229b）：d9eb212cdcbed49f9d8cff943da750df53e85b3f。

## 4. 全新克隆安装实测（第三阶段独立复现）
- 从 origin/rc3-dev 全新克隆（head ad1229b）→ 新 venv → 正式 wheel 安装（site-packages，非 editable）→ 清空 PYTHONPATH 仓外运行。
- CLI 版本 eprj3-doctor 0.1.0；导入路径在 site-packages。
- **ALL_PASS=True**（evidence/candidate-reproduce/reproduce-results.json）。

## 5. 完整回归统计
- `verify --integration`：**ALL 537 / 536 通过 / 0 失败 / 0 错误 / 1 平台 skip**。
- offline 534 / 533 通过 / 1 环境 skip；官方格式集成 3/3。
- 相比 RC2（376）新增 161 项。18 种设计断言、13 个 MCP 工具。
- 三个评审 P0（电气量纲/小电容精度/物料快照跨机器）已修复并独立复测通过。

## 6. Studio 真实浏览器验证
- CDP 真实 Chrome：主界面/元件选中/失败定位/双画布同步/差异叠加/约束锁定/跨文档对照/规则聚合。
- 真实工程：case1（J1 偏移）、prompt-badge-4layer（2855 走线）、STM32Ruler（异形板）、RealPassKeyBand。
- 性能（口径分离）：真实冷启动（CLI 进程→元件可交互）中位 1826ms/最大 1850ms（3 样本）；热条件新标签导航 534ms（不含服务启动）。
- 截图：evidence/（improved-*、m3-*、m4-*、real-*）。

## 7. 采购物料实验与机械约束实验
- 采购物料 A/B/C/D/control：A FAIL（原始采购身份错误）/B FAIL（单侧）/C FAIL（电气 PASS 但物料 FAIL）/D PASS 7/7（C25804 同步）/control FAIL。跨目录 wheel 仓外异 cwd（中文空格）ALL_MATCH=True。
- 机械约束：J1 连接器偏移 1.2mm（case1）/2.0mm（四层板），no_new_findings PASS + position_unchanged FAIL（容差 0.05mm，24/40 倍）。
- 官方物料来源：lcsc.com C23186/C23189/C25804（含查询时间+快照哈希 2851957c…）。

## 8. 证据范围、哈希及许可证核验
- 证据：evidence/（浏览器截图、性能数据、物料快照、A/B/C/D 结果、P0 整改前后反例、独立复现、官方交叉尝试）。
- 物料快照内容哈希 2851957c3fca1c1a… + 外部 expected_snapshot_sha256 绑定分别校验。
- 许可证：tests/fixtures/typec-breath-led 署名 MIT（agent-eda-flow, Jeason Liu，NOTICE.md 全文）；大型真实工程不 vendor（THIRD_PARTY_NOTICES.md）；完整第三方工程副本已移除并 gitignore。
- 隐私：源码/证据无密钥/个人信息；AI 密钥仅环境变量；交付文档已清理本机绝对路径。

## 9. 仍未覆盖的能力与已知局限
- 官方完整 pin-pad 映射 API + 在线网表交叉验证：headless/可见会话 getNetlist 返回空、源网表 API 未实现 → **可选增强能力**，已如实记录（official-crosscheck/），不作为冻结阻断。
- 引脚级拓扑为可靠子集（板级隔离/顺序无关）；非极性器件号映射歧义 → INCONCLUSIVE。
- 板框曲线/未知轮廓 → INCONCLUSIVE；器件外形为焊盘推导包围盒。
- 离线 DFM 为有限几何预检查，不替代投板前完整官方 DRC。
- 详见 KNOWN_LIMITATIONS.md。

## 10. 模型矩阵待授权预算与计划
- RC2 基线：6 厂商/7 模型/26 组（c287c76）。RC3 AI 层未改，核心引擎变化需重跑同版本矩阵。
- 计划：候选 579380f 上重跑 26 组（temperature=0，同 4 fixture/同 prompt）。
- 成本：~92.5k token；增量付费集中 18 组 uuapi 通道（Qwen 4 组免钥、Google 4 组本机 CLI 无增量）。
- **待负责人预算授权**后统一运行（MODEL_MATRIX_PLAN.md）。本轮未新增付费调用。

## 11. 正式发布建议
- 技术质量门 PASS（GPT 独立复测三 P0 + 537 回归 + CI 全绿 + 净室复现）。
- 建议：负责人确认后合并 main → 打 rc3 标签 → 发布 Release（附本报告+证据+演示视频）。
- 发布前完成：模型矩阵重跑（授权后）、主视频录制、社区首帖。

## 12. 需要负责人本人执行的事项
1. 录 4 分钟主视频 + 60 秒社区短视频（DEMO_MATERIALS.md 脚本）。
2. 社区首帖发布（DEMO_MATERIALS.md 文案）。
3. 核对赛事表单并正式提交（保留 #嘉立创EDA AI生态热身赛）。
4. 模型矩阵预算授权（uuapi 通道余额/单价）。
5. 最终确认合并 main / 打 rc3 标签 / 发布 Release。
6. 首批真实用户试用反馈跟进。
