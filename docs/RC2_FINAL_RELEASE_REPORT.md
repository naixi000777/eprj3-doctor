# RC2 最终发布报告（第三阶段准备完成，待负责人最终确认正式发布）

> **历史版本记录（RC2，2026-12-16）｜不作为当前版本或发布状态。** 本报告记录 RC2 阶段发布准备，文中 376、373、255 项测试、26 组模型运行及“待最终确认发布”等均为 RC2 历史口径/当时状态，仅保留追溯。当前交付为 CC1（`competition-rc1` Pre-release，产品提交 `6e9be39`；686 项测试、13 个 MCP 工具、7 家参测/6 家四任务全过/28 份回答），见 [根 README](../README.md)、[CC1 评委指南](final/judges/JUDGES_3MIN.md)与 [CC1 多厂商矩阵](cc1-matrix/README.md)。

> 日期：2026-12-16。第六轮技术质量门 GPT 最终独立复核 **PASS**。第一/二阶段已执行完成；第三阶段证据汇总与文档更新已备，**正式打 tag / 合并 main / 对外发布待负责人最终确认**。
> 原则：不新增技术功能；区分候选源码冻结 commit 与证据归档 commit；保留真实失败/重试记录，不以历史冒充本轮。

## 1. 候选 commit 完整 SHA 及 GitHub 链接

- **候选源码冻结 commit**：`c287c768936e2ba87a3ec150c8842e5104a4fb48`（分支 `rc2-dev`）。
- GitHub：https://github.com/naixi000777/eprj3-doctor/commit/c287c768936e2ba87a3ec150c8842e5104a4fb48
- 草稿 PR（仅触发 CI，**不合并**）：https://github.com/naixi000777/eprj3-doctor/pull/1
- 提交内容：214 文件 +19512/-145；**rc1=0aef1b501d9cb41d958d75af50fcb04f5728625e 历史标签与全部历史保留**；不强制推送、未合并 main、未打 RC2 tag。
- 产品源码 `src/` 相对候选零差异（`git diff c287c76 -- src/` 为空）；证据归档仅改 docs/scripts/evidence，不改 src/。

## 2. CI 运行链接和各 job 状态

- 运行：https://github.com/naixi000777/eprj3-doctor/actions/runs/49794226118 （headSha=c287c76，conclusion=**success**）。
- 五 job 全 success：release-verification (ubuntu 3.10 / 3.11 / 3.12) + release-verification (windows 3.11) + upstream-compatibility（浮动上游哨兵）。
- 注：CI 由草稿 PR 触发（ci.yml 仅 main push/PR 触发）；Node.js 20 deprecation 为无害注解。

## 3. 全量测试实际结果

- 净室（远程候选克隆 + 全新 venv + wheel 安装）`verify --all`：**ALL discovered=376 / passed=375 / failed=0 / errors=0 / inconclusive=0 / skipped=1**（Windows symlink 环境性）。
  - offline 373/372 过/1 skip；official-validator 3/3。
- RC2 相对 RC1（全量 255）**新增 121 项**；旧测试零改动、基线 252 离线零回归。
- 入口文档已统一 RC2 口径（README/ACCEPTANCE/JUDGES_GUIDE/提交文档：376/375/355）。

## 4. 官方客户端复测结果

- 净室候选源码 `demo_closed_loop.py`（auto→lceda 官方对象 API）：**CLOSED_LOOP PASS**，backend=lceda，onlyXYChanged=true，resolved=1/remaining=0/new=0，verify PASS/resolved_clean，fix_performed=true/target_satisfied=true。
- `demo_fake_fix.py`（删器件假修复）：**正确 FAIL**，zeroed=true 但 deleted=4/topology_equal=False。
- 早期一次「no current project」为瞬态环境因素（残留 closed 会话/加载时序），重试后稳定通过；text 后端通过不等同官方后端通过，两者均独立实测。

## 5. DRC 对象级对照结果

- 净室 `eda_drc_crosscheck.py --cases`（真实 pcb_Drc.checkDetailed）：12 案 = **TP=5 / TN=4 / FP=0 / FN=0** + 1 边界（gap=0.102mm 对齐官方精确阈值 0.10199878）+ 2 范围外（ARC/pad-pad）。
- **范围声明**：E006 指定对象级（LINE↔LINE 间距）对照，**非整工程官方 DRC 全通过**；12 案官方 state=failed/failedItems=0，但 totalCount 17–19 非目标违规（No Connection×203、Netlist Error×12，目标 Safe Spacing 仅 7）。5TP/4TN 口径仅针对目标间距对象对，不宣传普遍 100%。

## 6. 多宿主 MCP 验证结果

- 官方 @modelcontextprotocol/inspector **2.13.0**（Node v24.19.0）净室实测：tools/list **outputSchema 6/6**；check_project compact 与 verify_fix comparison 的 **structuredContent** 正常消费（fid/status/fix_risk/next_step；verdict/mode/no_op）。
- 协议级 stdio 会话测试（test_mcp）通过；只读六工具契约保持。
- **多宿主局限**：Inspector（官方调试宿主）已验证；其他 GUI 宿主（Claude Desktop 等）本机未安装，记 pending，不虚构。

## 7. 模型兼容矩阵及实际费用

- 净室候选源码 `run_compat_matrix.py --freeze c287c76`：**6 厂商 7 模型 26 组**（24 共同 + 2 额外 deepseek-v4-pro-0813），全部 **AI 调用成功 + 可溯源（request_id/conversation_id）+ 事实校验 OK**；manifest freeze_code_commit=c287c76。
- 通道如实披露：第三方代理 uuapi 18 / 本机 agy CLI 4 / 本地反代 4 / **官方直连 0**。
- **实际费用**：uuapi 付费 token 合计 **89504**（prompt 32497 + completion 57007）；按费率估算 **¥1.79（@¥20/M）～¥5.37（@¥60/M）**，远低于 ¥30 目标 / ¥50 上限。agy 走订阅额度、本地反代免钥，无额外付费。未新增账户/订阅/充值。
- **真实失败与重试记录（不隐瞒）**：
  - 首次运行因密钥↔厂商映射错误（key1=GLM/key2=Kimi/key3=MiniMax，误配为 DeepSeek 等）致 18 组 uuapi「模型不存在或当前分组不支持该模型」；runner 的 PASS 仅校验静态退出码，AI 失败被降级掩盖——已如实核查并披露。
  - 负责人补充密钥后查明完整映射（key4=DeepSeek/key1=GLM/key2=Kimi/key3=MiniMax），正确映射统一重跑。
  - DeepSeek-v4-pro client-native 与 Qwen client-native 首次 AI 失败/事实越界，各**重试 1 次**（≤2 授权内）后成功；其余一次通过。
  - 全部 26 组为本轮实时调用（时间戳 2026-12-16 20:22–20:51 本地），**不以 RC1 历史冒充**。

## 8. 证据完整性结果

- `verify_evidence.py`：**OK（210 文件；raw=182 / regenerable=28；compat matrix complete）**。
- 受管范围含 RC1 历史证据 + RC2 闭环/DRC/Inspector/盲测/HTML/真实工程；原始证据 binary 属性保字节；历史 fixture 0 改动。
- 盲测证据重核 `reverify_blind_records.py`：**grade 10 / independence 10 / calls 40** 匹配；10 份脱敏记录仓库相对路径可移植。
- 拟提交文件敏感扫描：密钥 0 / 本机绝对路径 0 / 无关残留 0。

## 9. 尚未完成的事项及限制

- **待负责人最终确认**：证据归档 commit 推送、正式 RC2 tag、合并 main、对外发布。
- **多宿主 MCP**：仅 Inspector 实测，其他 GUI 宿主 pending（本机未装）。
- **遗留技术局限**（见 SIXTH_ROUND_DELIVERY §9）：W002 正则接受私有码不区分料费；W001/E001 保守启发需客户端目检；DFM 窄口径；铺铜/ARC/阻抗/串扰不覆盖；lceda 后端仅 move_silkscreen 验证。
- 真实 Agent 盲测单一模型路由（qwen4-max），宿主多样性待补。
- 视频录制与社区首批试用（负责人本人事项，官网报名已完成、无答辩）。

## 10. 正式 RC2 发布建议

- **技术侧已具备正式发布条件**：质量门 PASS、CI 五 job 全绿、净室全量 376 零失败、官方客户端/DRC 真实复测通过、矩阵 26 组本轮全成功且费用合规、证据 210 匹配、源码与候选一致。
- 建议发布顺序（待负责人确认）：
  1. 提交并推送**证据归档 commit**（26 组本轮 ai-runs + compat-manifest 锚点 c287c76 + checksums + 入口文档 RC2 口径；src/ 与候选 c287c76 完全一致）。
  2. 核实证据归档 commit 的 src/ 与候选 c287c76 逐字节一致。
  3. 负责人确认后打 **RC2 标签**（指向证据归档 commit 或候选 commit，按负责人决定）。
  4. 合并 main / 对外发布 + 视频录制 + 社区首批试用。
- 候选源码冻结 commit（c287c76）与证据归档 commit 分离，产品源码完全一致，满足「冻结后仅证据/文档变更」不变量。
