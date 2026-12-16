# 演示视频分镜 v2（4 分钟主视频 + 不剪辑全程记录；供作者本人录制）

> 评审 §10 口径：开场用「假修复」反例制造悬念；最值得留足时间的是修复前后关键差异与客户端重开真实画面。
> 不展示 8 规则逐条运行、不放几十秒模型流式输出。所有画面真实操作，报错不剪掉。
> 另附**完整不剪辑运行记录**（一镜到底跑 scripts/verify.py --all + demo_closed_loop.py），作为主视频的可信度附件。

**标题**：AI 改完 PCB，真的修好了吗？——eprj3-doctor 离线体检与工程修复验证
**封面两行**：告警归零 ≠ 电路正确 ／ 让 AI 的每一次改板都有验证依据

| 时间 | 画面 | 证明什么 |
|---|---|---|
| 0:00–0:15 | 假修复反例：AI/手工删掉 C3 后告警归零，verify_fix 判 FAIL（deleted component + 拓扑变化） | 真实痛点与悬念 |
| 0:15–0:40 | 不开 EDA，`pip install .` + `verify.py --offline` 秒级离线体检 | 使用门槛低 |
| 0:40–1:10 | 报告特写：位号/网络/坐标/源记录行号；coverage 节（FULL/PARTIAL）自证覆盖 | 可行动性 + 不漏报自证 |
| 1:10–1:40 | MCP 宿主会话：check_project → suggest_fixes（safe/manual 分级特写） | AI 工具生态 |
| 1:40–2:10 | 工程副本执行 apply-fix（丝印平移，备份/副本特写） | 真实修改 |
| 2:10–2:45 | 官方客户端保存→关闭→重开修复副本；空操作对照组 B 一闪而过；DRC 对照 | 独立验证（EPRJ3-RTV） |
| 2:45–3:15 | 对删器件工程跑 verify_fix：resolved=2 但 VERDICT FAIL 全屏特写 | 防止假修复（核心记忆点） |
| 3:15–3:35 | 断网/缺 key 跑 --ai-report：降级警告 + 静态结论与退出码不变 | 异常处理 |
| 3:35–3:55 | 四类真实工程横向表 + 厂商矩阵（2 厂商 3 模型 temperature=0）+ CI 矩阵绿灯 | 工程成熟度 |
| 3:55–4:10 | 一键安装命令 + GitHub 地址 + 话题标签定格 3 秒 | 方便复现 |

## 录制检查清单

- [ ] 假修复反例真实跑通（tests/test_verified_fix.py 负向用例同款操作）
- [ ] 客户端重开画面真实（headless 截图或 GUI 录屏，版本 4.1.123 可见）
- [ ] 终端字体 1080p 可读；FAIL 判定与坐标给特写
- [ ] 报错/降级不剪掉
- [ ] 视频简介含话题标签 + 仓库链接 + verify.py 复现命令
- [ ] 不剪辑全程记录单独上传（链接放简介）
- [ ] 录完把链接补进 README 与活动页提交表单

## 答辩三问准备（评审 §8）

1. **0 error 是真干净还是漏报？** 当场输出 coverage（documents/records/unknown/skipped/rules executed-na/FULL-PARTIAL-MINIMAL）。
2. **AI 删器件/关规则算修好吗？** 当场跑负向用例：Before 2 errors → After 0 errors → VERDICT FAIL（deleted C3 / E005 disabled）。
3. **官方已有 DRC/CLI/Agent 为何还需要你？** 25 秒话术：官方 DRC 负责编辑器内完整检查；本工具提供编辑器外离线质量检查、版本间语义对比、AI 修改后的独立验收；可进 Git/CI、可被不同 Agent 共用；完整电气/制造场景调用官方客户端独立复核并披露覆盖范围。