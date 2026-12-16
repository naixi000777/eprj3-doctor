# 视频逐段录屏清单（主视频 3:30–4:00 + 不剪辑全程实录）

> 标题：《AI把PCB修好了？它只是删掉了出错的器件》；封面：告警归零 ≠ 电路正确。
> 三种结果必须同屏可辨：**PASS / FAIL（假修复）/ INCONCLUSIVE（未验证）**。
> 录前：HEAD=f2f3cda（或 rc1 代码等价）；`python scripts/verify.py --all` 全 PASS；`lceda-pro session list` 无 alive 的 origin=cli 残留。
> 所有效果来自实际运行；报错不剪；失败恢复见每段「恢复」。

| # | 镜头时间 | 工程 | 精确命令 | 预期结果 | 字幕 | 失败恢复 |
|---|---|---|---|---|---|---|
| 1 | 0:00–0:20 | sch-pcb-mismatch 副本 | `python scripts/demo_fake_fix.py --out D:\rec\fake` | before 2 errors → after 0 errors、zeroed=True、**verdict=FAIL**、deleted=4、topology_equal=False | 「AI 说修好了。它把出错的器件删了。」 | 脚本内置副本隔离；若客户端无关失败重跑；FAIL 判定不依赖客户端 |
| 2 | 0:20–0:50 | good-board / sch-pcb-mismatch | `pip install .`（新 venv 录安装）→ `eprj3-doctor check tests/fixtures/sch-pcb-mismatch/project` | 退出码 1；E005×2 带位号/坐标/行号；coverage FULL | 「不开客户端，秒级体检，定位到源记录行号。」 | 安装失败换 python -m pip；GBK 控制台已强制 UTF-8 不崩溃 |
| 3 | 0:50–1:30 | silk-over-pad 副本 | `python scripts/demo_closed_loop.py --out D:\rec\correct` | 1 safe 动作（官方对象 API）→ resolved=1/remaining=0/new=0 → **PASS**；客户端重开 after-project 一致 | 「正确修复：官方 API 只移丝印，读回校验，客户端重开一致。」 | 客户端冷启动超时→脚本重试一次；仍超时改 `--backend text` 录并在字幕注明后端差异 |
| 4 | 1:30–2:00 | good-board 副本+加 WIRE | JUDGES_GUIDE.md「未验证」python 片段（加 WIRE/LINE 后 verify_fix） | **verdict=INCONCLUSIVE**（非 PASS） | 「没验证到的电气变化，不冒充通过。」 | 片段纯离线，无客户端依赖；重跑即可 |
| 5 | 2:00–2:20 | silk-over-pad | MCP 宿主（Inspector CLI）：`node .../inspector/.../index.js --cli eprj3-doctor mcp --method tools/call --tool-name suggest_fixes --tool-arg project_path=...` | safe/manual 分级特写（A001 safe move_silkscreen） | 「MCP 六工具：查、建议、验，只读契约。」 | Inspector 未装→npx -y @modelcontextprotocol/inspector；或改用 python -m eprj3_doctor.cli mcp 手工 stdin |
| 6 | 2:20–2:40 | good-board | `$env:EPRJ3_AI_API_KEY='sk-invalid'; eprj3-doctor check tests/fixtures/good-board/project --ai-report --ai-model deepseek-v4.1-flash-1214 --ai-api-base https://uuapi.io/v1` | stderr 降级警告；静态结论/退出码 0 不变 | 「模型失败？静态结论不受影响。」 | 无网络环境本段即真实降级素材 |
| 7 | 2:40–3:00 | — | 快切：docs/AI_COMPAT_MATRIX.md 表 → GitHub Actions 绿页 → `python scripts/verify.py --offline` 一屏 | 6 厂商 26 组 / 5 job 绿 / 252 离线项 | 「6 厂商同版本实测；跨平台 CI；一条命令复现。」 | 矩阵/CI 用归档截图亦可（注明归档时点） |
| 8 | 3:00–3:30 | — | 复现入口一屏 + 仓库地址 + 话题定格 | clone/pip/verify 三命令 | 「让 AI 的每一次改板都有验证依据。」 | — |
| 9 | 全程 | — | 不剪辑实录：`verify.py --all` + `demo_closed_loop.py` + `demo_fake_fix.py` 一镜到底 | 含警告/报错原样 | （无字幕，原始记录） | 单独上传，链接放简介 |

## 简介模板
> AI 改完 PCB 真的修好了吗？对照实验：正确修复 PASS / 删器件假修复 FAIL / 未验证变化 INCONCLUSIVE。eprj3-doctor 离线体检 + Verified Fix 语义验收 + 官方 EDA API 闭环 + 6 厂商模型矩阵。复现：git clone https://github.com/naixi000777/eprj3-doctor && pip install . && python scripts/verify.py --offline 。不剪辑实录：<链接>。评委入口：docs/JUDGES_GUIDE.md #嘉立创EDA AI生态热身赛

## 录后检查
- [ ] 三结果同屏可辨（PASS/FAIL/INCONCLUSIVE 字样特写）
- [ ] 客户端重开画面版本 4.1.123 可见
- [ ] MCP+矩阵+CI 合计 ≤20s（镜头 5+7）
- [ ] 简介含话题+仓库+复现命令+实录链接
- [ ] 链接补进 README 与官网提交表单（本人执行）