# 官网提交表单填写稿（项目负责人审核后提交；未确认字段标「待核对」）

> 赛道：工具生态赛道。话题：#嘉立创EDA AI生态热身赛。报名：✅ 已完成（2026-12-16 本人确认）。
> 技术基线：tag rc1=0aef1b5（产品源码冻结，src 零变化）；冻结后提交仅证据/文档（见 git log rc1..HEAD）。

| 字段 | 填写内容 |
|---|---|
| 项目名称 | eprj3-doctor —— 嘉立创 EDA 工程离线体检与 AI 修复独立验收工具 |
| 参赛赛道 | 工具生态赛道 |
| 话题标签 | #嘉立创EDA AI生态热身赛 |
| GitHub 仓库 | https://github.com/naixi000777/eprj3-doctor （public；评委入口 docs/JUDGES_GUIDE.md） |
| 开源协议 | MIT |
| 项目简介（一句话） | 不开客户端、零第三方依赖地离线体检 .eprj3 工程，并用工程语义 Diff 独立验收 AI/人工修复——识别「告警归零但电路改坏」的假修复。 |
| 立项目标（原始） | 以嘉立创 EDA CLI 与 .eprj3 工程为起点，做 AI 可调用、可复现、可独立验证的硬件工程检查/修复验证工具。（待核对：与报名立项原文逐字对齐） |
| 创新点 | ① Verified Fix：语义 Diff + 稳定 finding id，删器件/关规则/换配置/改网络→FAIL，未验证电气变化→INCONCLUSIVE；② 官方 EDA 对象 API 修复后端 + 读回 onlyXYChanged 校验 + 客户端重开 round-trip；③ 官方 DRC 对象级交叉校准（12 案）；④ coverage 三态自证「0 error 是真干净还是漏看」；⑤ 六厂商冻结同版本兼容矩阵与机器可读验收 manifest。 |
| 技术实现 | Python 3.10+ 标准库：V3 日志逐行解析 + ticket/client 最终一致性归并 + 单位换算；11 规则（含窄口径 DFM 预检查，显式不覆盖声明）；MCP stdio 六工具只读契约；apply-fix 副本/强制备份 + 坐标漂移防护；AI 诊断可选层（OpenAI 兼容/本地反代/agy CLI，失败降级）；verify.py 三入口五桶统计；CI 固定上游 + 5 job 跨平台。 |
| 应用价值 | 投板前离线自查进 Git/CI；AI Agent 改板后的独立验收底座（嘉立创 Agent/第三方 Agent 共用）；版本间工程语义对比；社区误报/漏报反馈闭环。 |
| 复现方式 | `git clone … && pip install . && python scripts/verify.py --offline`（无 EDA/无 Key）；集成 `--integration`（Node + format-skill 固定 commit）；全证据 `--all`；对照实验 demo_closed_loop / demo_fake_fix / JUDGES_GUIDE 未验证片段；矩阵 `scripts/run_compat_matrix.py`。 |
| 演示视频链接 | 【待本人录制后填入；清单 docs/VIDEO_RECORDING_CHECKLIST.md】 |
| 已知限制 | 离线静态预检查不替代完整 DRC/制造商审查；E006 仅 LINE↔LINE、W004 仅同心圆孔、W005 统计建议默认关；铺铜/ARC 精确几何/槽孔/拼板/层次网络不覆盖；原理图连通性 guarded 未重建；多板关联不明→coverage PARTIAL 披露；DRC 口径=12 案（9 支持范围内二分类 5TP+4TN、1 边界、2 范围外），不宣传普遍 100%。 |
| 证据链接 | docs/JUDGES_GUIDE.md · ACCEPTANCE.md(27 项) · docs/acceptance-manifest.json · docs/EDA_CROSSCHECK.md(§1-15) · docs/DRC_CROSSCHECK_EXTENDED.md · docs/AI_COMPAT_MATRIX.md + compat-manifest.json · docs/VERIFIED_FIX.md · docs/NC_AND_MULTIBOARD.md · docs/KNOWN_LIMITATIONS.md · evidence/checksums.sha256 · CI runs 49747270023 等 |
| 模型兼容性说明 | 6 厂商 7 模型 26 组（24 共同+2 额外），冻结同版本、prompt SHA 跨厂商一致；通道：第三方代理 18 / agy CLI 4 / 本地反代 4 / 官方直连 0（如实披露，复现路径见矩阵文档）。 |
| 团队成员 | 【待核对：本人 + AI Agent 协作分工表述】 |
| 联系方式 | 【待核对：本人账号/邮箱】 |
| 其他附件 | 不剪辑实录链接【待录】；社区首帖链接【待发布】 |

## 提交前核对清单（本人）
- [ ] 立项目标原文与报名页逐字对齐
- [ ] 视频链接可匿名访问 + 话题标签
- [ ] 仓库 public、rc1 tag 可见、JUDGES_GUIDE 从 README 可达
- [ ] 表单字段与 README/ACCEPTANCE 数字一致（255 测试/12 fixture/27 验收/6 厂商 26 组）
- [ ] 提交版本 = rc1 之后仅证据/文档 commit，与证据 freeze 字段（0aef1b5）一致
