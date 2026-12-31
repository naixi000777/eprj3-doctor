# EPRJ3 Doctor · 改版验收与基线回归

**把“不能改坏什么”写成可执行测试，让每次改板都有可回归的验收依据。**

EPRJ3 Doctor（命令 `eprj3-doctor`，本地工作台 EPRJ3 Doctor Studio）是面向嘉立创 EDA 专业版 `.eprj3` 工程的独立开源验收工具。它把项目特有的设计意图——连接器位置、关键焊盘网络、线宽、封装、非预期删除等——写成声明式 JSON 测试，以语义基线和改版回归给出确定性结论。底层有限规则也可单独检查，但产品重点是**可执行的设计意图与回归门禁**，不以规则数量或几何引擎覆盖为主打。

当前主产品版本为 v1.2.0（开源正式版）；核心运行时使用 Python 标准库，不需要模型 API Key 或联网。

## 主要能力

- **声明式硬件设计测试**：`test` 按 JSON 规格执行 18 种确定性断言，覆盖器件存在/数量/标称值、属性、封装、位置、板框、焊盘网络、指定网络线宽与长度、过孔变化、非预期删除、新增 finding、跨文档一致性、采购身份与受管物料快照等。`spec init` 只给起点，按真实意图编辑并评审。
- **基线、改版回归与明确的不确定性**：`baseline create` 冻结对象身份、位置、网络、走线、板框、finding 指纹与有效配置；`regression` 对改版前后逐条执行测试。结果为 `PASS / FAIL / INCONCLUSIVE / ERROR / SKIP`：输入不足、规则未执行、配置改变不会冒充通过，`--strict` 可供 CI 硬门禁。
- **底层离线规则与定位**：`check` 在快照上执行有限确定性检查，支持 text、json、markdown，以及 `jlcpcb-standard`、`jlcpcb-precision`、`prototype-relaxed` 预设。结果给规则、位号、坐标、文件与行号；它是 `no_new_findings` 等断言的执行层。1.2.0 随包提供 E007 `net_connectivity` 与 E008 `physical_connectivity`，覆盖未布线识别和可完整建模铜形的物理断路（含 Top/Bottom/Inner1–32 铜层 LINE、DOT 圆弧 ARC、已覆铜 SOLID POUR/POURED 及热焊盘直线辐条、全贯通 NORMAL/SUTURE VIA、电镀 ROUND/SLOT 通孔、任意角度旋转 RECT/ELLIPSE/OVAL 及闭合原生 POLYGON 焊盘），均为显式 opt-in；超出当前几何子集的对象标注为 `indeterminate`。Studio、本地启动器、扩展面板与单文件 HTML 报告已统一为 Monochrome Precision 设计体系，并提供开箱即用的 `skills/eprj3-doctor/SKILL.md` Agent Skill。配套嘉立创 EDA 专业版扩展 v0.4.1 已正式上架扩展广场（GitHub Release 同步提供离线包），内置本地引擎直连桥（`eprj3-doctor bridge`）与双主题新面板，支持在画布一键同步 13 规则体检、声明式回归与定位。
- **受约束的修复实验与多种入口**：`apply-fix` 仅执行窄范围 `safe` 动作，强制副本或就地备份并可复验；项目的 CLI、MCP stdio 与本地 Studio 工作台可查看工程、约束、失败定位和报告。Studio 是本地工具，不应直接暴露公网。
- **可选 AI 解读，不参与判定**：`check --ai-report` 可把已生成的静态报告交给用户配置的 OpenAI 兼容服务解释；核心检查和测试不依赖模型，模型输出不改写 PASS/FAIL。

## 安装

要求 Python 3.10+。从 PyPI 安装：

```console
python -m pip install eprj3-doctor
```

wheel 内包含声明式验收样例、规格、冻结基线与只读测试工程，安装后直接运行：

```console
eprj3-doctor demo
```

它会调用当前安装的同版本 CLI 在临时副本上重放初始 PASS、无关改版仍 PASS、破坏性回归 1 PASS / 4 FAIL、恢复后 PASS，并把原始输出与哈希清单写到当前目录的 `eprj3-doctor-demo-evidence/`；可用 `--evidence-dir` 指定位置。

从源码安装并运行随仓库分发的声明式验收样例：

```console
git clone --depth 1 https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS / Linux:     . .venv/bin/activate
python -m pip install .
python scripts/demo_declarative.py
eprj3-doctor --version
```

源码构建需要 `setuptools>=68.0`。Windows x64 便携版、源码归档、扩展附件与校验和由 GitHub 发布页单独提供。

## 基本用法

以下在仓库根目录或已安装环境中执行，路径使用跨平台正斜杠；`PROJECT_DIR`、`BEFORE_DIR`、`AFTER_DIR` 指向工程目录或 `.eprj3` 索引。

### 声明式验收与基线回归

```console
eprj3-doctor baseline create PROJECT_DIR -o acceptance/baseline.json
eprj3-doctor spec init PROJECT_DIR -o acceptance/design-tests.json --baseline acceptance/baseline.json --designator J1 --lock position --lock no_delete
# 按项目真实设计意图审阅/编辑 design-tests.json
eprj3-doctor spec validate acceptance/design-tests.json
eprj3-doctor test AFTER_DIR --spec acceptance/design-tests.json --strict -f json
eprj3-doctor regression BEFORE_DIR AFTER_DIR --spec acceptance/design-tests.json --strict -f json
```

退出码：`0` PASS；`1` FAIL（`--strict` 下 INCONCLUSIVE/ERROR 也阻断为 1）；`2` 规格或用法错误；非 strict 下无 FAIL 但存在 INCONCLUSIVE/ERROR 为 `3`。自动化应同时看退出码、汇总状态与依赖规则状态。CI 可用 `--expect-sha256` / `--expect-full-sha256` 在规格与基线之外独立锚定预期摘要。

可运行的样例、精确断言和失败信息见 [声明式验收与基线回归](https://github.com/naixi000777/eprj3-doctor/blob/main/docs/DECLARATIVE_ACCEPTANCE.md)；完整契约见 [设计测试规范](https://github.com/naixi000777/eprj3-doctor/blob/main/docs/DESIGN_TEST_SPEC.md)。官方 CLI 与本工具的真实闭环及制造导出证据见 [OFFICIAL_CLI_LOOP.md](https://github.com/naixi000777/eprj3-doctor/blob/main/docs/OFFICIAL_CLI_LOOP.md)；公开工程上的官方 DRC 对照见 [OFFICIAL_DRC_BENCHMARK.md](https://github.com/naixi000777/eprj3-doctor/blob/main/docs/OFFICIAL_DRC_BENCHMARK.md)。

### 底层检查、报告与工作台

```console
eprj3-doctor check PROJECT_DIR
eprj3-doctor check PROJECT_DIR --format json --json-out report.json
eprj3-doctor check PROJECT_DIR --format markdown --md-out report.md
eprj3-doctor studio PROJECT_DIR --compare AFTER_DIR --spec acceptance/design-tests.json --baseline acceptance/baseline.json
eprj3-doctor bridge --demo
eprj3-doctor bridge PROJECT_DIR --spec acceptance/design-tests.json --baseline acceptance/baseline.json
eprj3-doctor mcp
```

## 兼容性

- **Python**：3.10 及以上；核心运行时与打包元数据不使用第三方运行时依赖。
- **输入格式**：面向已验证的嘉立创 EDA 专业版 V3 文件夹式 `.eprj3`；云端、2.x、加密或未验证变体存在明确边界，遇缺失字段/歧义/未知量纲等不猜测通过。
- **离线**：`check`、`baseline`、`spec`、`test`、`regression` 与派生报告不需要 EDA 客户端、模型 API Key 或联网；真实编辑与制造导出需对应官方客户端，且只按实测版本作限定声明。
- **发行资产**：PyPI wheel 提供 Python 包、CLI 和 Studio 本地资源；Windows 便携式 EXE 与扩展由 GitHub 发布页单独提供，各自版本线与证据范围分别说明。

## 安全边界与已知限制

- **不是完整签核**：有限规则 `FULL` 表示输入被完整识别，投板前仍需配合适用的官方 DRC/DFM、电气仿真与工艺确认。
- **基线是信任锚**：规格、基线与独立预期摘要共同构成验收链。建议在受信流水线中固定预期摘要；有意变更设计意图时，应先评审变更原因与影响，再更新规格与基线。
- **修复范围**：`apply-fix` 仅处理文档列出的安全级定向修改（优先输出副本，就地修改须先备份）。复杂改板建议使用官方 API 或人工修改后复检。
- **AI 辅助范围**：启用可选 `--ai-report` 会将报告中的工程信息发送至用户配置的模型服务，请先确认数据范围；模型扩写建议须人工复核。
- **共享证据审查**：分享诊断包、报告与导出物前请复核敏感内容。

## 项目链接

- 源码、示例与实测证据：<https://github.com/naixi000777/eprj3-doctor>
- 官方 CLI 真实闭环：<https://github.com/naixi000777/eprj3-doctor/blob/main/docs/OFFICIAL_CLI_LOOP.md>
- 公开工程官方 DRC 对照：<https://github.com/naixi000777/eprj3-doctor/blob/main/docs/OFFICIAL_DRC_BENCHMARK.md>
- 设计测试规范：<https://github.com/naixi000777/eprj3-doctor/blob/main/docs/DESIGN_TEST_SPEC.md>
- 问题与兼容性反馈：<https://github.com/naixi000777/eprj3-doctor/issues>
- 发行版本与资产：<https://github.com/naixi000777/eprj3-doctor/releases>

## 许可证

eprj3-doctor 自有代码采用 MIT License，Copyright (c) 2026 eprj3-doctor contributors。完整条款及第三方声明见仓库中的 LICENSE 与 THIRD_PARTY_NOTICES.md。
