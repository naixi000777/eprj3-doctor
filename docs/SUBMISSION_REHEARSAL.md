# 提交预演与 72 小时检查清单（评审 P5）

> 最终 Release Candidate（RC）基线独立于阶段冻结点 184bad7：所有 P0-P2 修补完成后打 RC1 commit，
> **全部证据（AI 矩阵/闭环/DRC/净室）在 RC1 统一复测**，禁止最终代码与旧证据混用。
> 模拟评审至少一次：由非开发会话（新会话/子代理）按本清单独立执行并记录问题。

## 一、提交前 72 小时检查清单

| # | 检查项 | 方法 | 状态 |
|---|---|---|---|
| 1 | 官网报名与立项目标一致 | 项目负责人登录活动页核对赛道/立项目标/话题 | ⬜ 本人 |
| 2 | 公开仓库 + 真实连续开发记录 | git log 时间线抽查（无末期突击上传）；仓库 public | ⬜ |
| 3 | 中文 README 与验收表一致 | tests.test_doc_consistency + 人工读第一屏 | ⬜ |
| 4 | 陌生环境离线复现（无 EDA/无 Key） | 全新克隆+新 venv：`python scripts/verify.py --offline` 全 PASS | ⬜ |
| 5 | Windows 完整安装 + CLI 实测 | windows runner CI + 本机 Windows 实测记录 | ⬜ |
| 6 | manifest→测试/证据/源码映射 | scripts/build_acceptance_manifest.py 全可解析 + 抽查 3 项落到函数 | ⬜ |
| 7 | 第三方工程来源/许可证/公开范围 | docs/real-projects-manifest.json 逐项 license+revision+sha；不 vendor | ⬜ |
| 8 | 模型日志真实性与敏感字段 | validate_ai_runs.py 全过 + 密钥扫描零命中 + 通道类型披露 | ⬜ |
| 9 | 视频匿名访问 + 统一话题 | 无痕窗口打开视频链接；简介/README 话题标签 | ⬜ 本人 |
| 10 | 最终提交版本与证据版本一致 | RC1 commit == 矩阵/闭环/DRC/净室归档记录的 freeze 字段 | ⬜ |

## 二、模拟评审执行记录（至少一次，非开发会话执行）

| 轮次 | 执行者 | 日期 | 发现问题 | 修复 commit | 复测 |
|---|---|---|---|---|---|
| 1 | （新会话/子代理） | | | | |

模拟评审脚本化入口：`python scripts/verify.py --all` + `python scripts/build_acceptance_manifest.py` +
`python scripts/validate_ai_runs.py` + `python scripts/verify_evidence.py` + 抽查清单 3/6/7/8。

## 三、RC 基线流程

1. P0-P2 修补全部合入 → 全量回归绿 → CI 绿。
2. 打 RC1 commit（tag rc1）；记录 SHA。
3. RC1 上统一复测：run_compat_matrix.py 全厂商 4 样例、demo_closed_loop、demo_fake_fix、eda_drc_crosscheck 批量、净室克隆复现。
4. 归档 freeze 字段全部更新为 RC1；checksums 重生成；manifest 重生成。
5. 模拟评审一轮 → 问题修复 → 如有代码变化则 RC2 并重复 3-4。
6. 提交前 72h 清单逐项勾销；本人项（1/9）由项目负责人完成。

## 四、当前剩余风险登记

| 风险 | 等级 | 缓解 |
|---|---|---|
| 视频未录 | 高 | 分镜 v3+runbook 已备；本人录制 |
| 社区 0 反馈 | 高 | 首帖+Issue 模板+跟踪表已备；本人发布 |
| 官网报名未确认 | 高 | 待办 #8 提醒本人 |
| 多板/NC/连通性修补引入回归 | 中 | 正向+负向+回归测试门禁；单板不变量 |
| 客户端环境 flaky（冷启动超时） | 中 | 重试+INCONCLUSIVE 语义+CI skip 披露 |
| Qwen 通道缺失 | 低 | 5 厂商已超评审 4 家目标；伸展待本人预算决策 |