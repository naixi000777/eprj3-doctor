# 演示录制运行手册（v3，配合 VIDEO_STORYBOARD.md；全部效果来自实际运行）

> 主视频 3:30–4:00 + 不剪辑完整实录。标题：《AI把PCB修好了？它只是删掉了出错的器件》
> 封面：告警归零 ≠ 电路正确 ／ 让 AI 的每一次改板都有验证依据
> 录制前：确认 HEAD 为最终 RC commit；`python scripts/verify.py --all` 全 PASS；客户端无残留 alive 会话。

## 0. 环境准备（录前一次性）

```powershell
cd D:\dshwork\eprj3-doctor
python scripts/verify.py --all          # 期望 Offline PASS / ARCHIVED 齐 / FAIL 0
lceda-pro session list                  # 关闭所有 status=alive 的 origin=cli 会话
```

## 1. 对照实验 A：正确修复 → Verified Fix PASS（约 60s 镜头）

```powershell
python scripts/demo_closed_loop.py --out D:\dshwork\demo-record\correct
```
预期 stdout：`[1/4] error=0 warning=1` → `[2/4] 1 safe / 0 manual` → `[3/4] 1 applied`（backend=lceda）→ `[4/4] resolved=1 remaining=0 new=0 zeroed=True` → `CLOSED_LOOP PASS`。
镜头：终端全程 + `docs/closed-loop/run-log.json` 特写 + 客户端重开 after-project 画面（`lceda-pro open --path ... --headless true` 后 GUI 截图或 headless 计数对照）。

## 2. 对照实验 B：错误修复（删器件）→ 告警归零但 FAIL（约 45s 镜头，核心记忆点）

```powershell
python scripts/demo_fake_fix.py --out D:\dshwork\demo-record\fake
```
预期：before 2 errors → after 0 errors（`zeroed=True`）但 `verdict=FAIL`，`deleted_objects` 含 C3/C99、`net_topology_equal=False`。
镜头：FAIL 判定全屏特写 + deleted_objects 列表特写。口播：「告警消失不等于电路正确——它把出错的器件删了。」

## 3. 离线体检与定位（约 30s）

```powershell
eprj3-doctor check tests/fixtures/sch-pcb-mismatch/project
eprj3-doctor check tests/fixtures/client-native-minimal/project --format markdown --md-out D:\dshwork\demo-record\report.md
```
镜头：位号/网络/坐标/行号特写 + coverage 节（FULL/PARTIAL）特写。

## 4. MCP 建议 + 官方 API 修改 + 客户端重开（约 40s）

```powershell
# Inspector 或任意 MCP 宿主会话：
# tools/call suggest_fixes {project_path: .../silk-over-pad/project} → safe/manual 分级特写
# tools/call verify_fix {before_path: ..., after_path: .../correct/after-project} → PASS
```
镜头：safe/manual 分级 + 官方 API 读回 onlyXYChanged=true（run-log）+ 客户端重开。

## 5. 异常降级（约 20s）

```powershell
$env:EPRJ3_AI_API_KEY="sk-invalid"
eprj3-doctor check tests/fixtures/good-board/project --ai-report --ai-model deepseek-v4.1-flash-1214 --ai-api-base https://uuapi.io/v1
# 预期：stderr 降级警告，静态结论与退出码 0 不变
Remove-Item Env:EPRJ3_AI_API_KEY
```

## 6. 矩阵/CI/复现（合计 ≤20s）

镜头快切：docs/AI_COMPAT_MATRIX.md 5 厂商表 → GitHub Actions 绿页 → `git clone && pip install . && python scripts/verify.py --offline` 一屏。

## 7. 不剪辑完整实录（单独上传）

```powershell
python scripts/verify.py --all > D:\dshwork\demo-record\full-run.log 2>&1
python scripts/demo_closed_loop.py --out D:\dshwork\demo-record\full-correct
python scripts/demo_fake_fix.py --out D:\dshwork\demo-record\full-fake
```
一镜到底录屏上述三条命令全过程（含报错/警告不剪）。

## 字幕稿（逐段口播要点）

1. 「AI 说板子修好了。我们删掉出错器件复现了一次——告警确实归零。但电路也变了。」
2. 「eprj3-doctor：不开客户端，离线体检 .eprj3 工程；每个问题带位号、网络、坐标、源记录行号。」
3. 「覆盖率自证：0 error 会告诉你是真干净，还是解析器漏看了对象。」
4. 「正确修复：官方对象 API 只移丝印，读回校验；客户端重开一致；Verified Fix PASS。」
5. 「错误修复：告警归零，但器件被删、拓扑改变——Verified Fix FAIL。」
6. 「模型调用失败？静态结论不受影响。6 厂商 26 组同版本实测归档。」
7. 「克隆、安装、一条命令复现全部证据。链接在简介。」

## 失败应急方案

- 客户端冷启动 invoke 超时：重试一次（脚本内置）；仍超时改用 `--backend text` 录对照 A 并在字幕注明后端差异；B 实验不依赖客户端。
- 模型通道失败：降级镜头本身就是素材（第 5 段）；矩阵镜头用归档表代替 live 调用。
- 任何镜头失败：重录该段，不剪辑拼接掩盖；完整实录保留失败原样。

## 视频简介模板

> AI 改完 PCB 真的修好了吗？对照实验：正确修复 vs 删器件假修复。eprj3-doctor 离线体检 + Verified Fix 语义验收 + 官方 EDA API 闭环 + 5 厂商模型矩阵。复现：git clone https://github.com/naixi000777/eprj3-doctor && pip install . && python scripts/verify.py --offline
> 不剪辑完整实录：<链接>
> #嘉立创EDA AI生态热身赛