# 快速开始（60 秒演示 + 三个可复现案例）

#嘉立创EDA AI生态热身赛

> **状态：** **v0.2.1 已作为 unsigned prerelease 发布**（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id `486652121`；两 EXE 实测 `NotSigned`，签名非目标），见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.1 公开发行说明](../../RELEASE_NOTES.md)。本页命令、预期数字与旧附件说明为 **CC1 冻结历史记录**，不是 v0.2.1 的完整新指南；文档代理未重跑本页交互演示或真实 EDA。历史 **v0.2.0** 已作为 unsigned Pre-release 发布（Release id486568183；见 [v0.2.0 历史发行说明](../../release/V0.2.0_RELEASE_NOTES.md)），其 867/865/2 skip 等均为历史；v0.2.1 冻结提交实测离线 1001/999/2 skip、12 fixtures PASS、证据 ARCHIVED PASS 244，Windows 洁净重建/内置 EXE API 8/8、wheel 隔离安装通过，见状态页。未做独立干净 VM、v0.2.0/v0.2.1 模型重测/REAL 最终 JSON，历史旗舰 PNG 未清偿，FIX40 视频简介未改。v0.2.1 已删除旧 easyeda 独立目录并新增明确 MIT 派生 `mit-example`，但仍存 11 个旧 easyeda 派生 fixture 目录、265 个文件且无 NOTICE，残余许可风险发布后未清偿，不称许可全部闭合。旧 `competition-rc1` 附件仅历史追溯，旧 Release 正文已加替代/缺陷声明且原 tag/附件未动。本页交互演示以历史记录为准，不把旧输出写成新实测。

## 0. 环境要求

| 项 | 要求 |
|---|---|
| Python | 3.10+（核心仅标准库，**零第三方依赖**） |
| 操作系统 | Windows / Linux / macOS（CI 覆盖 ubuntu 3.10/3.11/3.12 + windows 3.11） |
| EDA 客户端 | **不需要**（离线解析磁盘 `.eprj3` 工程） |
| 模型 API Key | **不需要**（核心确定性运行；可选 AI 解读才需要） |
| Node.js | 仅官方格式集成核验（`verify.py --integration`）需要 |

**安装前提**：核心运行时零第三方依赖，但 `git clone` 需要网络；从源码运行 `pip install .` 需要构建依赖 `setuptools>=68.0`，在离线新 venv 且没有该构建依赖时 `pip install --no-index .` 会失败（见下方离线 wheel 方式）。

源码安装（Windows PowerShell；需要网络或本地 wheelhouse 获取构建依赖）：

```powershell
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\eprj3-doctor.exe --help
```

> Linux/macOS 等价命令使用 `.venv/bin/python` 与 `.venv/bin/eprj3-doctor`。
> 以下示例如未激活 venv，请直接使用 `.\.venv\Scripts\python.exe` / `.\.venv\Scripts\eprj3-doctor.exe`（或 Linux/macOS 的 `.venv/bin/...`），不要依赖全局安装的旧包。
> Windows 提示：路径分隔符 `/` 与 `\` 均可；中文与空格路径已实测支持。控制台输出强制 UTF-8，GBK 终端不乱码。

**wheel 离线安装**（不联网下载依赖；wheel 本身不含示例脚本，需同时取得并解压公开源码附件）：

```powershell
# 假设 wheel 与源码 ZIP 已下载到当前目录；源码 ZIP 顶层目录为 eprj3-doctor-competition-candidate-1
Expand-Archive .\eprj3-doctor-competition-candidate-1-r3-public-source.zip -DestinationPath .
cd .\eprj3-doctor-competition-candidate-1
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --no-deps ..\eprj3_doctor-0.1.0-py3-none-any.whl
.\.venv\Scripts\python.exe -c "import eprj3_doctor; print(eprj3_doctor.__file__)"
```

## 1. 60 秒演示路径（自包含，无需外部工程）

```powershell
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
```

脚本从仓库内署名 MIT fixture（`tests/fixtures/typec-breath-led`，来源作者 `linxi27667/agent-eda-flow` @ `fb441236…`，完整署名见 fixture NOTICE）派生到**仓库外独立目录** `../rc3-demo`：

- `before/`（原始副本）、`after-moved/`（J1 沿 +X 平移 1.2mm）、`after-deleted/`（删除 R4）——后两者为**受控脚本构造的实验性错误案例**（`provenance.json` 明确标注）；
- `baseline.json`（before 语义基线）、`design-tests.json`（T001 位置约束 + T002 禁新增错误，绑定基线哈希）；
- `rc3_demo_prepare.py` 只生成上述文件后退出；随后显式执行 `eprj3-doctor studio`（上面使用 `.\.venv\Scripts\eprj3-doctor.exe`）启动工作台并打开浏览器 `http://127.0.0.1:8765`。

**在 Studio 里做什么**：点「运行测试」→ 点 T001 失败 → 画布自动聚焦 J1，显示基线幽灵 + 位移箭头 + 容差标注（1.200mm / 允许 0.050mm / 达到允许值的 24 倍）。右侧检查器给出预期 / 实际 / 差异量与文件行号。

**纯命令行等价**（不开浏览器）：

```powershell
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo
.\.venv\Scripts\eprj3-doctor.exe test ..\rc3-demo\before       --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json   # PASS，退出码 0
.\.venv\Scripts\eprj3-doctor.exe test ..\rc3-demo\after-moved  --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json   # FAIL，退出码 1
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
# 无浏览器自动验证可加：--no-browser --port 13063；Ctrl+C 退出后端口应释放。
```

> 输出目录已存在且非空时脚本拒绝覆盖（保护用户文件），换新目录或加 `--force`。原始 fixture 只读，演示副本可随时删除重生成。

## 2. 案例一：R1 采购身份三方冲突（权威物料规格）

**问题**：设计值 10kΩ；制造商型号 `0603WAF5101T5E` 权威对应 **5.1kΩ**（C23186）；采购编号 `C23189` 权威对应 **5.6kΩ**（`0603WAF5601T5E`）。即使原理图与 PCB 都写成 10kΩ，采购身份仍是错的。正确 10kΩ 物料 = **C25804 / 0603WAF1002T5E**。

**安装**：同上；安装完成后的脚本和判定不需要外部工程、EDA 客户端或联网（git clone / 源码构建依赖除外）。

```bash
.\.venv\Scripts\python.exe scripts\rc3_crossdoc_experiment.py
```

脚本在仓库外 `../rc3-crossdoc-repro` 生成 A/B/C/D/control 五个变体并逐一运行 7 条冻结测试（物料快照随规格复制，绑定 `expected_snapshot_sha256`，跨机器可复现）。**A/B/C/D 是人工受控改版，不是自然 AI 失败实验。**

**预期结果（真实运行核对）**：

| 变体 | 改动 | 整体 | 关键判定 |
|---|---|---|---|
| A | 原始工程（R1=5.1kΩ，采购身份本身不一致） | **FAIL** | T007 权威物料规格 FAIL（`supplier_manufacturer_mismatch`） |
| B | 仅 PCB Value→10kΩ | **FAIL** | T002 跨文档一致 FAIL + T007 FAIL |
| C | 原理图+PCB 均 10kΩ，采购身份未动 | **FAIL** | T002/T003 电气值 **PASS**，但 T007 采购规格 **FAIL** |
| D | 同步正确物料 C25804/0603WAF1002T5E | **PASS 7/7** | T007 PASS |
| control | 复制 A（恢复原样冒充修复） | **FAIL** | 不能通过最终改值验收 |

结论行输出 `crossdoc_closed_loop: true`。物料权威数据来源：立创商城公开产品页 C23186 / C23189 / C25804（快照含查询时间 2026-12-16T15:23:57Z 与内容哈希 `2851957c…`），判定不联网。

**Studio 可视化**：跨文档对照面板展示三方值 + 权威物料判定 + 来源 URL + 快照哈希（截图 `docs/final/assets/studio-crossdoc-panel.png`）。

## 3. 案例二：连接器位移（常规体检无新增错误 ≠ 设计正确）

**问题**：常规体检没有新增错误，连接器却移动了 1.2 毫米，达到设计允许偏差的 24 倍，存在外壳装配风险。

**安装**：同上。

```bash
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ../rc3-demo
.\.venv\Scripts\eprj3-doctor.exe test ../rc3-demo/after-moved --spec ../rc3-demo/design-tests.json --baseline ../rc3-demo/baseline.json
```

**预期结果（真实运行核对）**：退出码 **1**，整体 **FAIL**：

- T001 `position_unchanged` **FAIL**（`position_out_of_tolerance`）：位移 1.200mm > 容差 0.050mm（24 倍）；
- T002 `no_new_findings` **PASS**（无新增错误级问题）。

即「告警无新增 ≠ 设计正确」。注意：该 fixture 修改前后均存在 9 条历史 W001 丝印告警，**不得表述为「全部告警归零」**——`no_new_findings` 比较的是前后差集，不消除历史告警。

**历史真实四层工程版本（2.0mm / 40 倍，与上面 1.2mm 演示严格区分）**：

```bash
.\.venv\Scripts\python.exe scripts\rc3_flagship_prepare.py    # 需先按 THIRD_PARTY_NOTICES.md 获取 prompt-badge-4layer 官方示例源
.\.venv\Scripts\eprj3-doctor.exe studio <flagship>/before --compare <flagship>/after-moved --spec <flagship>/design-tests.json --baseline <flagship>/baseline.json --port 8770
```

prompt-badge-4layer（295 器件 / 719 焊盘 / 2855 走线 / 四层），J1 Type-C 板边机械约束，受控改版沿 +Y 向内移动 **2.0mm**：`no_new_findings` PASS + `position_unchanged` FAIL（2.000mm，容差 0.050mm 的 **40 倍**）。**该四层工程的布局截图因上游许可不明确，已从第二轮公开候选移除；请按来源与固定 revision 自行获取工程验证，勿把两组案例的板卡 / 数据混用。**

## 4. 案例三：假修复拦截（删器件 / 关规则 / 篡改基线 / 未授权移动）

**问题**：让告警消失的最快办法是删掉出错器件、关掉规则、或改基线——这些都必须被拦截。

**安装**：同上。

### 4.1 删器件（设计测试路径）

```bash
# 一键规格（T001 位置 + T002 禁新增错误）：
.\.venv\Scripts\eprj3-doctor.exe test ../rc3-demo/after-deleted --spec ../rc3-demo/design-tests.json --baseline ../rc3-demo/baseline.json
# 预期：退出码 1，FAIL；T001 PASS（J1 未动），T002 no_new_findings FAIL（删 R4 引入新增缺件问题）

# 完整约束规格（显式禁删）：
.\.venv\Scripts\eprj3-doctor.exe spec init ../rc3-demo/before -o ../rc3-demo/spec-full.json --designator J1 --lock position --lock no_delete --baseline ../rc3-demo/baseline.json
.\.venv\Scripts\eprj3-doctor.exe test ../rc3-demo/after-deleted --spec ../rc3-demo/spec-full.json --baseline ../rc3-demo/baseline.json
# 预期：退出码 1，FAIL；no_unexpected_deletions FAIL（unexpected_deletions）+ no_new_findings FAIL
```

### 4.2 删器件（语义 Diff 路径，RC2 内核）

```bash
.\.venv\Scripts\python.exe scripts\demo_fake_fix.py --out ../rc3-fakefix
```

从 `sch-pcb-mismatch` fixture 副本删除 sch 侧 C3 与 pcb 侧 C99 → 静态告警归零（before errors=2 → after errors=0），但语义 Diff 发现非预期删除与拓扑变化 → **verdict=FAIL**。预期 stdout：`FAKE_FIX_DEMO PASS(=correctly FAIL)`，脚本退出码 0（演示成功=正确判 FAIL）。

正确修复对照：`.\.venv\Scripts\python.exe scripts\demo_closed_loop.py --out ../rc3-correct`（丝印 safe 修复 → resolved=1 / new=0 → `CLOSED_LOOP PASS`）。

### 4.3 篡改基线（信任校验，自包含反例）

```bash
python - <<'PY'
import json, pathlib
d = pathlib.Path("../rc3-demo")
bl = json.loads((d / "baseline.json").read_text(encoding="utf-8"))
for c in bl["snapshot"]["components"]:
    if c.get("designator") == "J1":
        c["x_mm"] += 1.2          # 篡改快照内容，保留旧 semantic_sha256
(d / "baseline-tampered.json").write_text(json.dumps(bl, ensure_ascii=False, indent=2), encoding="utf-8")
PY
.\.venv\Scripts\eprj3-doctor.exe test ../rc3-demo/after-moved --spec ../rc3-demo/design-tests.json --baseline ../rc3-demo/baseline-tampered.json
# 预期：ERROR，退出码 2；baseline_trust_errors = baseline_content_hash_mismatch + binding_sha256_mismatch
# strict=false 也不放行；正常基线 + 真实违规仍 FAIL 退出码 1
```

> Windows PowerShell 等价（不用 heredoc）：
> ```powershell
> .\.venv\Scripts\python.exe -c "import json,pathlib; d=pathlib.Path('../rc3-demo'); bl=json.loads((d/'baseline.json').read_text(encoding='utf-8')); [c.update(x_mm=c['x_mm']+1.2) for c in bl['snapshot']['components'] if c.get('designator')=='J1']; (d/'baseline-tampered.json').write_text(json.dumps(bl,ensure_ascii=False,indent=2),encoding='utf-8')"
> .\.venv\Scripts\eprj3-doctor.exe test ../rc3-demo/after-moved --spec ../rc3-demo/design-tests.json --baseline ../rc3-demo/baseline-tampered.json
> ```

归档反例证据：`docs/rc3/evidence/p0-1-baseline-fix/repro-results.json`（绑定 sha 改 64 零 / 篡改快照保留旧 sha 均 ERROR exit 2 阻断）。

### 4.4 关规则 / 换配置 / 未授权移动

- 约束依赖的规则被关闭 → **INCONCLUSIVE**（`relied_rule_disabled`），不得通过；
- 修改前后配置不一致 → INCONCLUSIVE 披露，不静默通过；
- 未授权设计移动 → `position_unchanged` / `component_unchanged` FAIL；
- 便携版内置「AI 假修复」演示含删器件 / 关规则 / 未授权移动三个子反例（首页可见；构建见 [Windows 文档](../windows/BUILD.md)）。
- **口径区分**：Windows 内置假修复案例的结果是删除 FAIL、关闭依赖规则 INCONCLUSIVE、未授权移动 FAIL；**完整外部锚保护下基线篡改 ERROR 退出码 2 是单独的受控测试**（见 4.3），不属于 Windows 内置三反例。

## 5. 接入 CI

仓库提供现成 GitHub Actions 体检模板 [`templates/github-actions/eprj3-check.yml`](../../../templates/github-actions/eprj3-check.yml)：复制到你的仓库 `.github/workflows/eprj3-check.yml`，改 `env.PROJECT_PATH` 为你的工程目录即可 push/PR 自动触发；`doctor_ref` 可固定 tag/SHA，报告无论成败上传为 artifact。

最小片段（退出码即门禁）：

```yaml
# .github/workflows 片段
- run: pip install .
- run: .\.venv\Scripts\eprj3-doctor.exe test ./board --spec design-tests.json --baseline baseline.json --expect-sha256 ${{ vars.BASELINE_SHA256 }}
```

- `test` / `regression`：0=PASS，1=FAIL，2=规格/用法错，3=无 FAIL 但有 INCONCLUSIVE/ERROR（可单独拦截）；
- `--expect-sha256`：CI 独立保管的预期基线摘要，防「规格+基线配套同时被换」；
- `--expect-full-sha256`（v2 基线）：独立锚定完整语义哈希（覆盖有效采购身份），抗合法基线替换；旧规格用于采购锁定时需补此锚或重建基线（迁移未决为预期行为，见 [FAQ](../product/FAQ.md) Q13）；
- `check`：0=无 error；`--strict` 时 warning 也返回 1；
- `--html-out report.html`：导出单文件 HTML 验收报告（评委免安装查看）。

## 6. 全量核验与故障排查

```bash
.\.venv\Scripts\python.exe scripts\verify.py --offline       # 离线全量（无 EDA / 无 Key）
.\.venv\Scripts\python.exe scripts\verify.py --integration   # 追加官方 validate-source.js（需 Node.js + ../easyeda-format-skill）
.\.venv\Scripts\python.exe scripts\verify.py --all           # 再追加归档证据完整性校验
```

历史 CC1 项目方验收记录：683 项离线 + 3 项官方格式集成 = **686 项，685 通过，1 平台跳过，0 失败，0 错误**（旧独立验收完整原件未随仓库公开，本次未重跑）。缺 Node.js 时集成项记 SKIP，不混入 PASS。RC3 的 537、RC2 的 376 都是历史；记录时 0.2.0 本地修复候选的当前离线记录是 discovered 867 / passed 865 / failed 0 / errors 0 / skipped 2（symlink），Offline verification PASS——仅为未提交本地候选的离线结果，不是正式发布验收；真实 EDA/模型/REAL 最终验收仍未完成，详见[当前状态](../../RELEASE_STATUS.md)。

| 症状 | 处理 |
|---|---|
| `eprj3-doctor` 命令找不到 | 用 `python -m eprj3_doctor.cli …` 等价入口；或确认 pip 安装环境的 Scripts 在 PATH |
| 输出目录已存在拒绝生成 | 换新目录，或显式 `--force`（会覆盖该目录） |
| 中文乱码 | CLI 已强制 UTF-8；宿主侧按 UTF-8 解码子进程输出 |
| 输入错误（路径/工程/JSON） | 已有中文提示「[输入错误] 原因+目标+详情+建议」，退出码 1、不输出报告、不构成 PASS；按建议检查路径或重新导出工程 |
| 测试报 INCONCLUSIVE | 看 `reason`：缺基线 / 规则被关 / 覆盖不足 / 身份歧义——**不是 PASS**，按提示补齐输入 |
| 采购锁定报 `baseline_migration_required` / `baseline_full_anchor_required` | **v2 基线迁移未决，预期行为非 bug**：用新版 `baseline create` 重建基线，或规格绑定 `full_sha256`（CLI `--expect-full-sha256` / CI 独立持有）后重跑 |
| 大型工程慢 | 解析为纯 Python，耗时随规模增长；性能口径见 docs/rc3/PERFORMANCE.md |

![v2 基线迁移未决画面：INCONCL. 徽标 + baseline_full_anchor_required 提示](../assets/candidate-trust-pending.png)

*公开发行候选实拍：旧规格缺完整锚时，采购值锁定明确判 INCONCLUSIVE（`baseline_full_anchor_required`）——这是预期保护行为，不是 bug；按提示重建基线或补 `full_sha256` 后重跑。*

更多：[工具选择指南](../product/TOOL_SELECTION.md) · [工程师使用指南](../product/ENGINEER_GUIDE.md) · [FAQ](../product/FAQ.md) · [评委三分钟指南](../judges/JUDGES_3MIN.md)。
