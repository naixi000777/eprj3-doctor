# EPRJ3 Doctor

EPRJ3 Doctor（命令 `eprj3-doctor`，本地工作台名称 EPRJ3 Doctor Studio）是面向嘉立创 EDA 专业版 `.eprj3` 工程的离线硬件设计检查工具。它把规则体检、声明式设计测试和改版回归施加到工程快照上，由确定性引擎给出可复核的结论，供工程师、CI 流水线和 AI Agent 使用。

## 主要能力

- **离线工程体检**：`check` 对 `.eprj3` 工程执行 8 项确定性检查，支持 text、json、json-compact、markdown 输出，可选 `jlcpcb-standard`、`jlcpcb-precision`、`prototype-relaxed` 工艺配置档及自定义配置文件。
- **声明式硬件设计测试**：用 JSON 规格声明要验证的设计意图；支持器件存在性/数量/标称值、属性、封装、位置、板框、网络、线宽、走线长度、过孔数量变化、删除检查、规则告警增量、跨文档一致性、采购身份与受管物料快照等 18 种断言。
- **改版回归与修复验收**：`baseline` 保存工程语义基线，`test` 对修改后的工程执行声明式测试，`regression` 对修改前后工程做回归比较；可导出单文件 HTML 报告。`apply-fix` 仅执行受支持的 `safe` 修复动作，支持输出副本、就地修改前备份与 `--dry-run`。
- **明确区分不确定性与失败**：结果使用 PASS、FAIL、INCONCLUSIVE、ERROR、SKIP。证据不足、身份歧义、输入或基线完整性不成立时不会被当作 PASS。
- **多种本地接口**：提供 CLI、MCP stdio 服务与 EPRJ3 Doctor Studio 本地浏览器工作台。MCP 向 AI 宿主提供只读的解析、体检、设计测试、修复建议与复核工具；Studio 支持工程对照、失败定位、约束锁定和报告查看。
- **可选 AI 诊断解读**：`check --ai-report` 在静态体检后把报告交给已配置的 OpenAI 兼容服务生成说明。静态规则与测试结论不依赖模型，可选 AI 解读默认关闭。

## 安装

需要 Python 3.10 或更高版本，以及 pip。核心运行时仅使用 Python 标准库，没有必装的第三方运行时依赖。

从 PyPI 安装：

```console
python -m pip install eprj3-doctor
```

从源码安装：

```console
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m pip install .
```

源码构建需要 `setuptools>=68.0`。安装后可用以下命令确认入口：

```console
eprj3-doctor --version
eprj3-doctor --help
```

Windows x64 便携版、源码归档及其他发行资产由项目发布页单独提供，不属于 pip 安装内容。

## 基本用法

以下命令在仓库根目录或已安装环境中执行，`PROJECT_DIR`、`BEFORE_DIR`、`AFTER_DIR` 分别指向工程目录或 `.eprj3` 索引文件。

### 体检与报告

```console
eprj3-doctor check PROJECT_DIR
eprj3-doctor check PROJECT_DIR --format json --json-out report.json
eprj3-doctor check PROJECT_DIR --format markdown --md-out report.md
```

查看有效配置与规则状态，或生成脱敏诊断包：

```console
eprj3-doctor check PROJECT_DIR --show-effective-config
eprj3-doctor check PROJECT_DIR --diagnostic-bundle diagnostic.zip
```

### 基线、声明式测试与回归

```console
eprj3-doctor baseline create PROJECT_DIR -o baseline.json
eprj3-doctor spec init PROJECT_DIR -o design-tests.json --baseline baseline.json
eprj3-doctor spec validate design-tests.json
eprj3-doctor test AFTER_DIR --spec design-tests.json --baseline baseline.json
eprj3-doctor regression BEFORE_DIR AFTER_DIR --spec design-tests.json --baseline baseline.json
```

在 CI 中，可通过独立于被测文件的预期摘要加强基线绑定：

```console
eprj3-doctor test AFTER_DIR --spec design-tests.json --baseline baseline.json --expect-sha256 EXPECT_SHA256
eprj3-doctor regression BEFORE_DIR AFTER_DIR --spec design-tests.json --baseline baseline.json --expect-full-sha256 EXPECT_FULL_SHA256
```

`test` 与 `regression` 的退出码为：0 表示 PASS；1 表示 FAIL（`--strict` 下 INCONCLUSIVE/ERROR 也按失败处理）；2 表示规格或用法错误；3 表示没有 FAIL，但存在 INCONCLUSIVE 或 ERROR。自动化流程应同时检查退出码和报告状态，不应把非 PASS 当作通过。

### 本地工作台与 MCP

```console
eprj3-doctor studio PROJECT_DIR
eprj3-doctor studio PROJECT_DIR --compare AFTER_DIR --spec design-tests.json --baseline baseline.json
eprj3-doctor mcp
```

Studio 默认只绑定 `127.0.0.1` 并校验回环 Host 与浏览器同源请求。`mcp` 使用标准输入/输出与 MCP 宿主通信。

## 兼容性

- **Python**：要求 Python 3.10 及以上。核心运行时与打包元数据不使用第三方运行时依赖。
- **输入格式**：面向已验证的嘉立创 EDA 专业版 V3 文件夹式 `.eprj3` 工程，可传入工程目录或 `.eprj3` 索引文件。云端工程、2.x 格式、加密变体及其他未经验证的格式不在支持范围。
- **离线能力**：`check`、`test`、`regression` 与派生报告不需要 EDA 客户端、模型 API Key 或联网。`validate` 使用官方 `validate-source.js` 时的 Node.js 与校验器需由用户环境另行提供。
- **模型与物料快照**：AI 解读只使用用户显式配置的 OpenAI 兼容端点；受管物料规格在本地快照内核对，不联网查询元器件数据库。
- **发行资产**：PyPI wheel 提供 Python 包、CLI 和 Studio 本地资源；Windows 便携式 EXE 由项目发布页单独构建和分发。EDA 扩展的客户端兼容范围以其随附声明为准。

## 安全边界与已知限制

- 本工具是设计检查与回归辅助工具。有限规则体检和离线 DFM 检查不代替投板前的完整官方 DRC、完整电气规则验证、电路仿真、实物测试或生产签核，也不保证设计本身正确或可制造。
- 输入数据、解析结果与检查能力存在覆盖边界。遇到缺失字段、歧义器件/焊盘、曲线板框、未知量纲、无走线或其他证据不足情形时，结果可能为 INCONCLUSIVE、ERROR 或 SKIP；这些状态均不表示通过。
- 基线、设计规格与外部预期摘要共同构成验收信任链。仅依赖与被测文件放在同一目录的基线或规格，不足以抵御配套文件被同时替换；需要独立可信锚时，应把预期的 SHA256 摘要保存在流水线或带外受信位置，并通过 `--expect-sha256` / `--expect-full-sha256` 校验。配置变化、规则关闭和被篡改的输入可能使相关断言降级为 INCONCLUSIVE 或 ERROR，应以报告中的状态与原因字段为准。
- `apply-fix` 的设计范围是受约束的修复动作，不是任意工程改写器。执行前可使用 `--dry-run` 评估；就地修改时保留备份，优先输出到副本，并由人工复核差异后再采用。
- 可选 AI 解读可能把静态报告中的工程、器件、网络与告警信息发送到用户配置的服务端点。启用前应确认数据范围、服务位置与保密要求；AI 输出是建议文本，不会改写确定性结论，也不替代独立复核。
- Studio 是本地工具，不应直接暴露到公网或不可信网络。诊断包、报告与导出文件在对外共享前仍应按实际内容审查。

## 项目链接

- 源码仓库与说明：<https://github.com/naixi000777/eprj3-doctor>
- 设计测试规范：<https://github.com/naixi000777/eprj3-doctor/blob/main/docs/DESIGN_TEST_SPEC.md>
- 问题反馈：<https://github.com/naixi000777/eprj3-doctor/issues>
- 发行版本与资产：<https://github.com/naixi000777/eprj3-doctor/releases>
- Windows 构建说明：<https://github.com/naixi000777/eprj3-doctor/blob/main/packaging/windows/README.md>

## 许可证

eprj3-doctor 自有代码采用 MIT License，Copyright (c) 2026 eprj3-doctor contributors。完整条款见仓库中的 [LICENSE](https://github.com/naixi000777/eprj3-doctor/blob/main/LICENSE)。

第三方组件、样例或扩展遵循各自随附的许可证、NOTICE 与来源声明，详见 [THIRD_PARTY_NOTICES.md](https://github.com/naixi000777/eprj3-doctor/blob/main/THIRD_PARTY_NOTICES.md)。
