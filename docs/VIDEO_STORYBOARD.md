# 演示视频分镜 v3（3:30–4:00 主视频 + 不剪辑完整实录；供作者本人录制）

> 第四轮评审定稿口径。配套录制命令/预期输出/字幕稿/应急方案见 [VIDEO_RUNBOOK.md](VIDEO_RUNBOOK.md)。
> **标题**：《AI把PCB修好了？它只是删掉了出错的器件》
> **封面核心文字**：告警归零 ≠ 电路正确
> 所有效果来自实际运行；报错不剪掉；MCP 协议细节+多厂商矩阵+CI 画面**合计 ≤20 秒**。

## 必须展示的同工程双对照实验

```text
正确修复：丝印平移（官方对象 API）
→ 原告警 W001 消失
→ 无非预期语义变化（onlyXYChanged=true）
→ 客户端重新打开一致
→ Verified Fix PASS

错误修复：删除问题器件（C3/C99）
→ 告警同样归零（zeroed=True）
→ 发现非预期器件删除 + 连接拓扑变化
→ Verified Fix FAIL
```

## 分镜表

| 时间 | 画面 | 证明什么 |
|---|---|---|
| 0:00–0:20 | 反例开场：删器件后告警归零 → verify_fix **FAIL** 全屏特写（deleted_objects + topology_equal=False） | 痛点与悬念：告警归零≠修好 |
| 0:20–0:50 | 不开 EDA：pip install + check 彩色报告；位号/网络/坐标/行号特写；coverage 节特写 | 门槛低 + 可行动 + 覆盖自证 |
| 0:50–1:30 | 对照 A：demo_closed_loop（官方 API 后端）→ resolved=1/new=0/zeroed → 客户端重开 after-project → verify_fix PASS | 正确修复全链路独立验证 |
| 1:30–2:10 | 对照 B：demo_fake_fix → before 2 errors / after 0 errors / verdict FAIL 特写；口播「它把出错的器件删了」 | 核心记忆点：假修复拦截 |
| 2:10–2:40 | MCP 宿主：suggest_fixes safe/manual 分级特写 + verify_fix 调用（合计含矩阵/CI ≤20s 配额内） | AI 生态契约 |
| 2:40–3:00 | 异常降级：无效 key 跑 --ai-report → stderr 警告 + 静态结论/退出码不变 | 异常处理真实性 |
| 3:00–3:20 | 快切：5 厂商矩阵表 → CI 绿页（含 Windows）→ 证据 sha256 清单（≤20s 配额） | 工程成熟度 |
| 3:20–3:40 | 复现入口一屏：clone/pip/verify.py --offline；GitHub 地址 + 话题标签定格 | 可复现 |
| 3:40–4:00 | 缓冲/字幕收尾（可压缩至 3:30） | — |

## 录制检查清单

- [ ] HEAD 为最终 RC commit；verify.py --all 全 PASS；客户端无残留 alive 会话
- [ ] 双对照实验真实跑通（demo_closed_loop.py / demo_fake_fix.py），FAIL/PASS 特写清晰
- [ ] 客户端重开画面真实（4.1.123 版本可见）
- [ ] 降级镜头保留 stderr 警告原样
- [ ] MCP+矩阵+CI 合计 ≤20s
- [ ] 不剪辑完整实录单独上传（full-run.log 三命令一镜到底）
- [ ] 简介含话题标签 + 仓库链接 + 复现命令 + 实录链接
- [ ] 录完把链接补进 README 与活动页提交表单

## 答辩三问（沿用）

1. 0 error 是真干净还是漏报？→ 当场输出 coverage 三态与 skipped/unknown 计数。
2. AI 删器件/关规则算修好吗？→ 当场跑 demo_fake_fix：zeroed=True 但 FAIL。
3. 官方已有 DRC/CLI/Agent 为何还需要你？→ 编辑器外离线质量检查 + 版本间语义对比 + AI 修改独立验收；进 Git/CI、跨 Agent 共用；完整电气/制造场景调官方客户端复核并披露覆盖边界。