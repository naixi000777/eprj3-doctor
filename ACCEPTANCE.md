# EPRJ3 Doctor Studio v0.3.1 验收台账（本地 unsigned prerelease 候选）

> **当前结论（2026-12-18，Asia/Shanghai）：** Studio 前端的 POLYGON / standalone 残留缺陷已在本地修复并通过真实 Chrome 回归；产品静态版本、README、验收表与 v0.3.1 补丁说明已对齐 **0.3.1**。**本补丁尚未 commit/push、未创建 `v0.3.1` tag 或 Release、未上传 wheel/EXE/视频，也未运行补丁提交的远端 CI；不是已发布资产或独立最终验收。** 已发布 v0.3.0（`main@ff3eaee`）及更早 tag/Release/附件保持不变。v0.2.2 验收原文见 [历史快照](docs/history/ACCEPTANCE_v0.2.2.md)，旧发布记录与 provenance/隐私长文见 [历史归档](docs/history/README.md)。

## A. v0.3.1 当前验收台账

| 编号 | 项目 | 状态 | 实际证据 / 边界 |
|---|---|---|---|
| A1 | 产品版本与发布边界 | **本地候选 0.3.1；未发布** | `pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 均为 **0.3.1**；`packaging/windows/docs/CANDIDATE.txt`、`packaging/windows/README.md`、`build.ps1` 注释同步 0.3.1。无新 tag/Release/附件；README 中 v0.3.1 wheel/EXE 链接为发布后生效的规范地址，不预填未上传资产的字节数/SHA256。 |
| A2 | P0 Studio 根因修复 | **已实现（纯前端）** | `canvas.js`：`buildScene` 按板/文档作用域纳入 `source="standalone"` 焊盘、不再依赖 `compById`；新增 `padGeometry` 统一消费 `bbox_mm` / `polygon_points_mm` / `circle_mm`，`width_mm:null/height_mm:null` 不再退化为 0；线性多边形按全局 mm 顶点 + Y 翻转绘制，不重复套器件旋转；真实轮廓命中（含边界容差、凹口不误中）与 circle 半径命中；器件外框、场景边界、网格索引与高亮使用真实几何。`app.js`：检查器/悬停提示显示 POLYGON 几何与真实外接框，standalone 显示“独立焊盘（无器件归属）”且不提供“选中所属器件”；网络、diff、选中、悬浮与缩放平移消费同一几何。后端解析/规则/API 架构未改。 |
| A3 | 新增真实 Chrome 合成回归 | **PASS 7/7** | `tests/studio_geometry_chromium.mjs`（Python 测试 `tests/test_fix_studio_frontend.py::ChromiumFrontendTests::test_real_chrome_polygon_and_standalone_regression` 自动执行）。自包含双板 fixture：Board-A `1 器件 · 7 焊盘`（4 个尺寸型 + 2 个 standalone + 1 个 CIRCLE-path POLYGON），Board-B `1 器件 · 3 焊盘` 且复用同一 raw component id。断言场景计数、standalone 按板筛选、bbox（4×4 mm、3×3 mm、2×2 mm）、真实像素轮廓（凹口不填铜、CIRCLE 圆填充）、命中（实体/凹口/边界容差/bbox 角部）、真实鼠标点击选中与检查器、standalone 悬停 tooltip、缩小平移、板卡切换，以及 **0 JS `pageerror` / 0 控制台错误**。 |
| A4 | RealPassKeyBand 真实 Chrome 加验 | **PASS（本地源码 path）** | `/api/health.tool_version=0.3.1`，页面 `v0.3.1`；后端 `before.summary.pcb_pads=219`、场景 219、工程树 `50C/219P`、画布由 v0.3.0 的 205 恢复为 `50 器件 · 219 焊盘 · 734 走线`，四处一致；14 个 standalone 全部进入场景并与 API id 集一致；4 个 POLYGON（SW1:3/SW1:4/SW2:3/SW2:4）均 `_geom.kind=polygon`、8 顶点、bbox 非零（约 1.300 × 1.050 mm），四点逐一点击均选中并显示“线性多边形 · 8 顶点 / 外接框 1.300 mm × 1.050 mm”，无 `NaN`/`undefined`/`— × —`；独立焊盘 BAT+ 点击命中并显示独立归属；缩放至 46.06 px/mm 后四个 L 形轮廓清晰、凹口不填铜。**`pageErrors=[]`；控制台仅 1 条与 v0.3.0 相同的既有静态资源 404 噪声，无新增错误。** 截图见 `docs/assets/studio-v031-realpass.png`、`docs/assets/studio-v031-polygon-detail.png`；原始 JSON/截图/脚本保存在 `D:\new\eprj3-doctor-v031-results\`。 |
| A5 | 完整 Python 离线回归（本地源码树） | **PASS** | 使用独立 venv 运行 `python -X utf8 scripts/verify.py --offline`：`discovered=1121 / passed=1114 / failed=0 / errors=0 / inconclusive=0 / skipped=7`，exit 0；另运行 `verify.py --all` 同样 exit 0，证据归档与 `verify_provenance.py --all-tree`（`RESULT: PASS violations=0`）通过；官方 validate-source 校验器本机未定位故该项 SKIP，live EDA/模型 NOT RUN。跳过项为环境/未构建的扩展集成等，**不计入通过**。日志 `verify-offline.log`、`verify-all.log`。 |
| A6 | 既有 Studio 与原生焊盘回归 | **PASS** | 原有真实 Chrome 套件 **13/13**、v0.2.1 多板 diff Chrome 套件 **8/8**、新增几何套件 **7/7**；Python Studio 定向套件 `test_fix_studio_frontend.py` **6/6**、`test_studio_rc3.py` **22/22**、`test_v021_studio_diff_a11y.py` **3/3** 通过。既有 RECT/OVAL/ELLIPSE、走线、丝印、缩放平移与多板 diff 未见回归。Chrome 日志保存在 `D:\new\eprj3-doctor-v031-results\chrome-*.log`。 |
| A7 | 后端 P0 不回退（参考 + 加验） | **PASS：v0.3.1 源码 11/11 真实工程 FULL** | 本轮未改后端 runtime。在 v0.3.1 工作树上复跑 `scripts/verify_real_projects.py --samples-root D:\new\eprj3-doctor-real-samples --out ...v031-real-projects-gate.json`：exit 0，**11/11 passed；gate=PASS**；11 个工程全部 `coverage=FULL`、`parse_errors=0`，RealPassKeyBand 219 焊盘/12216 记录/175 error/63 warning，其他 10 个工程计数与 v0.3.0 冻结预期一致（原始日志 `real-projects-gate.log`、JSON `v031-real-projects-gate.json`）。上轮独立复测的源码/wheel/EXE 三路径 11/11 FULL 仍作为 v0.3.0 已发布证据；不拿旧三路径冒充 v0.3.1 新构建验证（本轮未构建 v0.3.1 wheel/EXE）。 |
| A8 | 三个 README 案例实跑 | **PASS（实际退出码）** | ① `good-board`：`总问题: 0 (error=0, warning=0, info=0)`，`FULL`，**exit 0**；② `dup-refdes`：`总问题: 3 (error=3, warning=0, info=0)`（E002×2、E005×1），`FULL`，**exit 1**；③ `typec-breath-led --strict`：`总问题: 9 (error=0, warning=9, info=0)`（9×W001），`FULL`，**exit 1**；不加 `--strict` 对照 **exit 0**。原始输出在 `D:\new\eprj3-doctor-v031-results\cases\`，README 命令与实际 CLI 一致；不再使用不可直接执行的打包 launcher `fakefix/ruleoff` 视图命令。 |
| A9 | v0.3.1 发行物/元数据/签名 | **未构建最终发布资产（有意留待确认）** | 包元数据/候选说明与 Windows 打包脚本的版本默认值已对齐 0.3.1；本轮未生成最终 wheel/EXE/ZIP，未上传，故不宣称 v0.3.1 的隔离 wheel/EXE 实测、洁净重建、哈希、签名或远端 CI。签名定位仍是 `unsigned prerelease` / `NotSigned`；最终发布前后续需按维护者确认的 tag/Release 流程构建并核对。 |
| A10 | 参赛文档结构与一致性 | **已完成本地更新** | 主 [README](README.md) 重写为产品页：一句话价值 → v0.3.1 真实截图 → 30 秒安装与发布待生效资产地址 → 3 个实际可跑案例（命令/预期/退出码）→ 真实板验收故事 → 视频占位/验收表/复现入口 → 赛事话题。v0.2.2 及更早记录、哈希、commit、provenance/隐私长文迁移至 [历史归档](docs/history/README.md)（含 v0.3.0 README 与 v0.2.2 ACCEPTANCE 快照）；README 集中保留一次诚实边界。新增 [v0.3.1 补丁说明](docs/release/V0.3.1_RELEASE_NOTES.md)。旧 v0.3.0 Release 说明与旧 tag 未改。 |
| A11 | 诚实边界（不随文档重写扩大） | **保留** | `FULL` 仅指解析覆盖，不等于完整 DRC/电气正确性/可制造/实物签核；有限规则不替代官方全量 DRC。曲线 POLYGON 与未知 pad 形状 fail-closed。模型矩阵历史口径为 **6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）**，是作者加工后的诊断案例、原始回执未公开，不等同任何厂商官方认证，v0.2.2 及更早未重测、v0.3.1 也未重测。Project REAL 是内部研究展示，不可全量复现，正式最终 JSON 待产出。真实嘉立创 EDA 客户端扩展未复验；v0.3.1 干净独立 Windows VM 未做。历史旧样例/旧派生/旧 raw/历史 rc3 PNG 等未撤回、不称已清偿：例如 v0.2.1 当时 11 个旧派生目录/265 个文件与 rc3 14 张 PNG 仍留于历史边界，完整 provenance/隐私（7/7、238、27 等）见历史快照与 [证据入口](evidence/README.md)。 |

## B. v0.3.1 本地证据索引

- 真实板 Studio 浏览器结果：`D:\new\eprj3-doctor-v031-results\studio-v031-browser.json`（含 health、state 摘要、场景几何、逐点点击/检查器、pageErrors/consoleErrors、Chrome 版本）。
- 真实板截图（工作树副本）：`docs/assets/studio-v031-realpass.png`、`docs/assets/studio-v031-polygon-detail.png`；原始截图：`D:\new\eprj3-doctor-v031-results\studio-v031-realpass.png`、`studio-v031-polygon-detail.png`；复现脚本：`D:\new\eprj3-doctor-v031-results\studio_realpass_v031.cjs`。
- 三案例原始 stdout/stderr：`D:\new\eprj3-doctor-v031-results\cases\case1-good-board.txt`、`case2-dup-refdes.txt`、`case3-typec-strict.txt`（及 `case3-typec-nonstrict.txt` 对照）。
- 完整 Python 离线日志：`D:\new\eprj3-doctor-v031-results\verify-offline.log`；Chrome 主套件/多板 diff 日志：`chrome-existing.log`、`chrome-diff-existing.log`。
- 上轮独立复测原件：`D:\new\eprj3-doctor-v030-results\`（未覆盖、未改写），其中包含 v0.3.0 的 `studio-v030-realpass.png` 与后端三路径证据。

## C. v0.3.1 待维护者确认 / 尚未完成

1. 审阅本地 diff 后 commit/push；确认后创建 **v0.3.1** tag/Release，构建并上传 wheel、Windows ZIP、`SHA256SUMS.txt` 等资产，再回填真实大小/哈希与 CI 结果（不修改旧 v0.3.0 及更早 tag/附件）。
2. 录制并上传 v0.3.1 演示视频（带 `#嘉立创EDA AI生态热身赛`），替换 README 的明确视频占位；社区传播、外部采用/盲测与真实用户反馈尚未开展。
3. 最终 Windows 签名/NotSigned 复核、干净 Windows 10/11 VM 端到端复核、真实嘉立创 EDA 客户端扩展复验；真实 EDA 扩展能力仍属后续工作。
4. 后端深层限制保持诚实：曲线/带孔/复杂铺铜等覆盖边界、完整 DRC 对照与规则准确率盲测、可选 BOM 归一、Project REAL 正式最终 JSON 等未在本补丁扩围。

## D. 复现入口

```powershell
# 完整离线回归（独立 venv 或已安装环境；源码树方式示例）
D:\new\eprj3-doctor-v030-retest-venv\Scripts\python.exe -X utf8 scripts\verify.py --offline

# 新增真实 Chrome 几何/交互回归（自包含合成 fixture）
node tests\studio_geometry_chromium.mjs

# 既有 Chrome 回归
node tests\studio_frontend_chromium.mjs
node tests\studio_v021_diff.mjs
```

现行版本与资产状态以本页、[README](README.md)、[v0.3.1 补丁说明](docs/release/V0.3.1_RELEASE_NOTES.md) 及发布后的 GitHub Release 为准；历史冻结事实见 [历史归档](docs/history/README.md)。

#嘉立创EDA AI生态热身赛
