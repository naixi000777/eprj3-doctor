# 提交预演与 72 小时检查清单（评审 P5）

> 最终 Release Candidate：**RC1 = tag rc1 = 0aef1b5**（产品源码冻结；`git diff rc1..HEAD -- src/` 为空），最终 HEAD 6669b1f 仅证据/文档/核验锚点变更。
> **全部证据（AI 矩阵/闭环/DRC/净室）在 RC1 统一复测**，禁止最终代码与旧证据混用。
> 模拟评审至少一次：由非开发会话（新会话/子代理）按本清单独立执行并记录问题。

## 一、提交前 72 小时检查清单

| # | 检查项 | 方法 | 状态 |
|---|---|---|---|
| 1 | 官网报名与立项目标一致 | 项目负责人登录活动页核对赛道/立项目标/话题 | ✅ 本人已完成（2026-12-16 确认） |
| 2 | 公开仓库 + 真实连续开发记录 | git log 时间线抽查（无末期突击上传）；仓库 public | ✅ rc1..6669b1f 审计 |
| 3 | 中文 README 与验收表一致 | tests.test_doc_consistency + 人工读第一屏 | ✅ 计数同步 376/12/27 |
| 4 | 陌生环境离线复现（无 EDA/无 Key） | 全新克隆+新 venv：`python scripts/verify.py --offline` 全 PASS | ✅ 轮 1(88c55b8)+轮 2(rc1) |
| 5 | Windows 完整安装 + CLI 实测 | windows runner CI + 本机 Windows 实测记录 | ✅ CI windows 3.11 + 本机冒烟 |
| 6 | manifest→测试/证据/源码映射 | scripts/build_acceptance_manifest.py 全可解析 + 抽查 3 项落到函数 | ✅ 27 项全可解析 |
| 7 | 第三方工程来源/许可证/公开范围 | docs/real-projects-manifest.json 逐项 license+revision+sha；不 vendor | ✅ |
| 8 | 模型日志真实性与敏感字段 | validate_ai_runs.py 全过 + 密钥扫描零命中 + 通道类型披露 | ✅ 26 组 |
| 9 | 视频匿名访问 + 统一话题 | 无痕窗口打开视频链接；简介/README 话题标签 | ⏸ 搁置（本人决策 2026-12-16：视频/帖子先搁置） |
| 10 | 最终提交版本与证据版本一致 | RC1 commit == 矩阵/闭环/DRC/净室归档记录的 freeze 字段 | ✅ manifest 锚点 0aef1b5；提交时以最终 HEAD 复核 |

## 二、模拟评审执行记录（至少一次，非开发会话执行）

| 轮次 | 执行者 | 日期 | 发现问题 | 修复 commit | 复测 |
|---|---|---|---|---|---|
| 1 | rehearsal 子代理（净室克隆 88c55b8，独立目录+全新 venv，非开发工作树） | 2026-12-16 | 3 项低严重度问题（F1 verify.py 混合编码输出+报告噪音；F2 SUMMARY 无五桶计数；F3 负向测试 stderr 泄漏），无阻断性问题，详见第五节 | 待修复（本次预演未 commit/push） | 待修复后复测 |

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

## 五、88c55b8 净室预演实测记录

- 执行者：rehearsal 子代理（非开发会话）；日期：2026-12-16（Asia/Shanghai）。
- 基线：GitHub 公开仓库全新克隆 → detached HEAD `88c55b83b666f52d1d084bd18454116344ad441a`（88c55b8），`git status --porcelain` 为空；全程未 commit/push。
- 环境：Windows 11 23H2（NT 10.0.22631）、Python 3.11.9（全新 venv，utf8_mode=0、默认 stdout=gbk）、git 2.56.0、Node v24.19.0；无 `EPRJ3_AI_API_KEY`；本机装有 lceda-pro（见观察项 O1）。
- 证据目录：`D:\dshwork\rehearsal-88c55b8\logs\`（每步 stdout/stderr 字节级落盘 + `.meta.json`；汇总 `results-summary.json`；环境 `env-facts.txt`）。采集器 `D:\dshwork\rehearsal-88c55b8\run-log.ps1`（BaseStream 字节级重定向，保留原始编码，可审计 GBK/UTF-8 差异）。

### 逐步骤结果（日志均为 logs\ 下 `<步骤名>.stdout.log / .stderr.log / .meta.json` 三件套）

| 步骤 | 命令 | 结果 | 退出码 | 日志 |
|---|---|---|---|---|
| 1 克隆+检出 | `git clone https://github.com/naixi000777/eprj3-doctor.git D:\dshwork\rehearsal-88c55b8\repo` → `git checkout 88c55b8` | HEAD=88c55b83b666…，工作树干净 | 0/0/0/0 | step1a-clone / step1b-checkout / step1c-head / step1d-status |
| 2 全新安装 | `python -m venv D:\dshwork\rehearsal-88c55b8\venv` → `venv\Scripts\python.exe -m pip install D:\dshwork\rehearsal-88c55b8\repo` | eprj3-doctor 0.1.0 装入全新 venv；零运行时依赖（pip list 仅 pip/setuptools/eprj3-doctor） | 0/0/0/0 | step2a-venv / step2b-pip-install / step2c-pip-show / step2d-pip-list |
| 3 离线复现 | `venv\Scripts\python.exe scripts\verify.py --offline`（repo 根，无 Key/无校验器环境变量） | 206 tests OK（skipped=1，见 O2）；10 个 fixture 对象级断言全 PASS；五桶逐条计数 PASS=13 / FAIL=0 / SKIP=0 / ARCHIVED=0 / NOT RUN=2；SUMMARY 仅 FAIL count（旧版统计，见 F2） | 0 | step3-offline |
| 4 集成复现 | 同上 `--integration`，子进程 `EPRJ3_VALIDATE_SOURCE_JS=D:\dshwork\easyeda-format-skill`（模拟评委自备校验器） | 解析到 `skill_zh-cn\validate-source.js`；ValidateSourceIntegrationTest 3 tests OK；PASS=14 / NOT RUN=1 / FAIL=0；跑完环境变量已恢复 | 0 | step4-integration（首次因采集器 env 传递 bug 未生效的无效记录留存为 step4x-attempt1-envbug，修复采集器后重跑为本记录） |
| 5 Windows CLI | venv\Scripts 上 PATH 后：`eprj3-doctor --version`；`check tests/fixtures/good-board/project`；`check tests/fixtures/sch-pcb-mismatch/project`；`check tests/fixtures/good-board/project --format markdown --md-out …\step5d-good-board-report.md` | 版本 0.1.0；good-board 退出 0（0 问题）；sch-pcb-mismatch 退出 1（2×E005，符合 expected.json）；markdown 落盘 1740B、无 BOM、严格 UTF-8 可解码、与 stdout 字节一致 | 0/0/1/0 | step5a-version / step5b-check-good / step5c-check-mismatch / step5d-check-markdown + step5d-good-board-report.md |
| 6 GBK 控制台回归 | 子进程 `PYTHONIOENCODING=gbk`、`PYTHONUTF8=0` 跑 `check tests/fixtures/good-board/project`；跑完恢复环境变量 | 不崩溃；stdout 仍为合法 UTF-8（CLI 入口强制 UTF-8，364 字符严格解码通过）；stderr 0B；会话环境变量已恢复为空 | 0 | step6-gbk-check-good |
| 7 无 Key 降级 | 移除 `EPRJ3_AI_API_KEY` 跑 `check tests/fixtures/good-board/project --ai-report --ai-model x` | stderr 清晰中文报错：「[AI 诊断] 配置缺失，已中止（退出码 2，未输出体检报告）：AI 诊断配置缺失：EPRJ3_AI_API_KEY（API 密钥，仅从环境变量读取）」；stdout 为空 | 2 | step7-nokey-ai-report |
| 8 证据归档 | 全部步骤 stdout/stderr/meta 落盘 `D:\dshwork\rehearsal-88c55b8\logs\` | 16 个计入步骤的实际退出码与期望全部一致（results-summary.json 全 match=true） | — | results-summary.json / env-facts.txt |

### 发现问题（按严重度；均非阻断性）

| # | 严重度 | 问题 | 证据 | 修复建议 |
|---|---|---|---|---|
| F1 | 低 | verify.py 自身 stdout 在 Windows 默认环境混合编码：前段 record() 为 GBK（em-dash 字节 `A1 AA`），离线套件运行后转 UTF-8（`E2 80 94`）；且 3 段完整体检报告混入套件 dots 之间。根因：`tests/test_rules.py:221/238/249` 进程内直调 `cli_main()`（无 redirect_stdout），`cli._force_utf8_stdio()` 把 verify.py 自身 stdout/stderr 一并 reconfigure，进程内 CLI 报告也直写 verify.py 输出。不影响退出码与判定，但落盘日志非单一编码、套件输出有噪音 | step3-offline.stdout.log 字节检查；step8-symlink-probe 证实默认 stdout=gbk；test_rules.py 源码 | verify.py 入口统一强制 UTF-8（与 CLI 一致）；或 test_rules 的 cli_main 调用套 redirect_stdout（test_coverage/test_profiles 已这样做） |
| F2 | 低 | SUMMARY 为旧版统计：仅 `Offline verification: PASS/FAIL` + `FAIL count`，无五桶（PASS/ARCHIVED/SKIP/NOT RUN/FAIL）计数汇总；五桶仅逐条标注 | step3/step4 SUMMARY 段 | SUMMARY 增加五桶计数行，便于评审一眼核对 |
| F3 | 低 | 离线套件 stderr 泄漏负向测试的 argparse usage（`--profile nope`，源自 tests/test_profiles.py:318），易被误读为 verify 失败；实为预期负向断言 | step3/step4 stderr.log | 负向测试内捕获 stderr（redirect_stderr） |

### 观察项（非缺陷，如实披露）

- O1：本机装有 lceda-pro（`D:\lceda-pro\lceda-pro.exe`），offline 套件中 `test_lceda_backend_live_official_api`（skipUnless 客户端存在）实际运行并通过；真正无 EDA 的评委机器该测试自动 skip，离线结论不受影响。「无 EDA」条件在本机不完全成立，特此披露。
- O2：skipped=1 已定位为 `test_guard_symlink_escape`（Windows 无符号链接权限，WinError 1314；step8-symlink-probe 实证）。
- O3：`pip show` 中文 Summary 在 GBK 控制台输出 GBK 字节，为 pip 自身行为，非本仓库缺陷。

### 清单结论

- 清单 4（陌生环境离线复现，无 EDA/无 Key）：**满足**——全新克隆 88c55b8 + 全新 venv + 无 Key，`--offline` 退出 0、FAIL=0、离线项全 PASS（O1 披露除外）。
- 清单 5（Windows 完整安装 + CLI 实测）：**本机实测部分满足**——安装/CLI 四测/GBK 回归/无 Key 降级全部符合预期；windows runner CI 状态不在本次预演范围，需另行核对。
