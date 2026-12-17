# 迁移说明（MIGRATION NOTES）

> 本文件记录 v0.3.1 扩展源码从来源工作树迁入整合仓库 `eprj3-doctor-final/extensions/lceda/` 的范围、排除项与路径规范化。
> 迁移时间：2026-12-17（项目整合阶段）。
> 来源（只读）：来源扩展工作树 `extensions/lceda`（已独立验收 v0.3.1）。
> 迁移脚本：`内部迁移脚本（不随仓库分发）`；日志：`内部迁移日志（不随仓库分发）`。

## 1. 版本与冻结包

- 版本 v0.3.1；冻结包 `build/dist/eprj3-doctor_v0.3.1.eext` SHA256 `762A535FDF5627D1EE16184504091306C66EFF1F6874424873AF91B299165F39`（本机实测匹配）。
- 冻结包内部副本：`内部冻结包副本（不随仓库分发）`（哈希一致）。
- **进包文件逐字节保留**：`.edaignore`、`.sdk-manifest.json`、`CHANGELOG.md`、`extension.json`、`images/*`、`LICENSE`、`locales/*`、`README.md` 共 12 个静态进包文件与冻结包 SHA256 完全一致；`dist/index.js`、`iframe/doctor.html` 为构建产物，lab 重建后与冻结包内容等价。

## 2. 已迁移（可重建源码 + 已验收文档/证据）

- 根文件：`.edaignore`、`.editorconfig`、`.gitattributes`、`.gitignore`、`.npmrc`、`.sdk-manifest.json`、`CHANGELOG.md`、`eslint.config.mjs`、`extension.json`、`LICENSE`、`package-lock.json`、`package.json`、`README.md` 及多语言 README（en/ja/ru/zh-Hant）、`tsconfig.json`、`PROPOSED_INTEGRATION_CONTRACT.md`。
- 目录：`src/`、`config/`、`locales/`、`images/`、`scripts/`（含 acceptance/probes/素材/复现脚本）、`iframe/doctor.template.html`。
- `build/`：仅构建脚本（`*.ts` + `create.js`），**不含 `build/dist/`**。
- `tests/`：源码与用例（`cases.json`、`compare.py`、`consistency_py.py`、`consistency_ts.ts`、`fixes.json`、`regression-entry.ts`、`run_regression.mjs`），**不含 `tests/build/`**。
- `docs/`：`ACCEPTANCE_REPORT`、`CHANGELOG`、`DECISION_GATE`、`FEASIBILITY_MATRIX`、`INDEPENDENT_EVALUATION`、`INSTALL_GUIDE`、`KNOWN_LIMITATIONS`、`MARKETPLACE_LISTING`、`RECTIFICATION_REPORT`。
- `docs/evidence/`：初次迁移含 acceptance（13 判定 JSON + raw 18）、api（CLI 签名）、screenshots（60）、consistency/regression/probe 等 JSON 与 md。**证据归档跟进后已全量归档至内部留档 并从工作树移除**（见 §7）；公开精选子集在 `docs/final/extension/evidence/`。
- `docs/research/`：`probe6-marketplace.md`、`rc3-porting-brief.md`（README/矩阵引用的 authored 笔记）。

## 3. 排除项（未迁入整合工作树）

| 排除项 | 原因 |
|---|---|
| `.git/`（嵌套） | 嵌套 Git 元数据，禁止迁入 |
| `node_modules/` | 依赖目录，禁止迁入（独立构建时复用来源 node_modules 副本） |
| `dist/`、`build/dist/` | 编译产物 / 冻结包与历史包，只留 lab |
| `tests/build/` | 编译缓存 + 历史记录 + 生成输入（本机记录） |
| `companion/` | 仅原型，非正式能力，不进入正式扩展目录（14/14 为原型自测） |
| `iframe/doctor.html`、`iframe/panel.js` | 构建产物（panel 步骤生成 / 历史外部脚本），由重建产生 |
| `docs/evidence/companion-selftest.json` | 原型本机记录（含用户目录路径 traceback） |
| `docs/research/_sources/` | 原始网页抓取大体积快照；精选 6 份迁至 `docs/final/extension/research/sources/` |
| `DELIVERY.md` | 来源工作树交付索引（含本机工作树路径），由整合报告与 `docs/final/extension/` 取代 |
| `assets/`（空目录） | 空目录，无内容 |

## 4. 路径规范化（仅非进包文件，逐条披露）

> 原则：进包文件零改动；非进包文本中的本机绝对路径改为占位符或脚本相对路径，**语义/结论/哈希不变**。
> 公开质量门：本公开文档中的本机绝对路径已统一改为命名引用/占位符（如 `<本机工作根>`、`<SOURCE_WORKTREE>`、`内部实验目录/…`）；**精确字面原始路径的完整审计轨迹保留在内部留档** `内部迁移日志（不随仓库分发）` 与整合报告。下表「原」列为去本机化表示。

### 4.1 脚本（硬编码 base → 脚本相对）

| 文件 | 原（本机绝对路径，描述性） | 改 |
|---|---|---|
| `scripts/acceptance/build-inputs.mjs` | base 硬编码为来源工作树绝对路径 | `fileURLToPath(new URL('../..', import.meta.url))` |
| `scripts/acceptance/build-inputs.mjs` | meta.projectPath 含本机绝对路径前缀 | 相对 fixture 标识 `tmp-eprj3-ext/projects/…` |
| `scripts/acceptance/assemble-rest.mjs` | 同上 base | 同上 |
| `scripts/acceptance/inspect.mjs` | raw 硬编码为来源工作树绝对路径 | `fileURLToPath(new URL('../../docs/evidence/acceptance/raw', import.meta.url))` |
| `scripts/build_flagship_fixture.py` | 默认输出目录为本机绝对路径 | `Path("tmp-eprj3-ext/projects")`（相对 CWD，仍建议 argv 指定） |

### 4.2 文档（本机环境路径 → 占位符）

| 文件 | 替换（描述性） |
|---|---|
| `PROPOSED_INTEGRATION_CONTRACT.md` | Windows 工作树绝对路径 → `<WINDOWS_WORKTREE>` |
| `docs/research/rc3-porting-brief.md` | 来源工作树绝对路径 → `<SOURCE_WORKTREE>` |
| `docs/ACCEPTANCE_REPORT.md` | 来源工作树 / fixture scratch / 客户端安装目录绝对路径 → `<SOURCE_WORKTREE>` / `<FIXTURE_SCRATCH>` / `<EDA_INSTALL_DIR>` |
| `docs/FEASIBILITY_MATRIX.md` | 客户端安装目录绝对路径 → `<EDA_INSTALL_DIR>` |
| `docs/RECTIFICATION_REPORT.md` | 独立验收目录绝对路径 → `<独立验收 EDA 024>` |

占位符含义：`<EDA_INSTALL_DIR>`=客户端安装目录；`<SOURCE_WORKTREE>`=原扩展工作树；`<FIXTURE_SCRATCH>`=测试工程副本 scratch；`<WINDOWS_WORKTREE>`=Windows 工作树。

## 5. 残留绝对路径审计（迁移后）

- **源码 / 配置 / 构建脚本 / 测试 / 脚本文本 / 文档文本：0 处本机绝对路径。**
- **原始证据数据（初次迁移时）：8 处**，位于 `docs/evidence/acceptance/{01,02,03,04,04b,05,06,07}-*.json` 的 `meta.projectPath`（含本机绝对路径前缀，已脱敏为相对 fixture 标识）。
  - **证据归档跟进处置**：项目负责人裁决脱敏。8 处 `meta.projectPath` 已改为 `tmp-eprj3-ext/projects/…`（仅路径字段，verdict/断言/哈希不变）；原始未脱敏版全量内部留档；工作树 `docs/evidence/` 已删除。详见 §7。
- **跟进后公开范围复扫：0 处本机绝对路径**（`内部验证记录（不随仓库分发）public-clean-rescan.json`）。

## 6. 独立重建与复跑（独立环境）

- 构建根：`独立构建副本（内部）的 extensions/lceda`（迁移源码副本 + 来源 node_modules 副本 + RC3 Python 侧镜像）。
- `npm.cmd run build` → 重建 `.eext`，与冻结包**逐文件内容等价（14/14 SHA256 一致）**；ZIP 容器哈希不同（entry 时间戳：冻结 2026-12-16T10:54:08Z vs 重建 2026-12-16T13:54:40Z；各 entry 压缩长度完全一致）。
- 回归 22/22；双端一致性 33/33；验收逻辑 10/10（42 断言，verdict 与冻结证据一致）。
- 证据：`内部验证记录（不随仓库分发）`。

## 7. 证据归档与脱敏（证据归档跟进，2026-12-17）

> 项目负责人裁决：证据全量内部留档 + 8 处 projectPath 脱敏 + 公开精选迁移 + 工作树证据目录删除（保持官方格式精简）。

1. **全量留档**：`extensions/lceda/docs/evidence/`（147 文件）原样复制到 `内部证据留档（不随仓库分发）`，生成 `manifest.json`（逐文件 SHA256）。复制后核验 **147/147 哈希一致**；原始未脱敏版以此留档为准。原始基线清单另存 `内部基线清单（不随仓库分发）`。
2. **脱敏 8 处**：`docs/evidence/acceptance/{01,02,03,04,04b,05,06,07}-*.json` 的 `meta.projectPath`：原本机绝对路径前缀 → 相对 fixture 标识 `tmp-eprj3-ext/projects/…`（与 `scripts/acceptance/build-inputs.mjs` 约定一致）。**仅路径字段**；逐文件 JSON 对照核验 verdict/断言/其余数据与原始一致（`内部验证记录（不随仓库分发）evidence-sanitize-summary.json`，8/8 onlyPathChanged=true）。08/12 的 projectPath 本为 `(bare editor)`/`(empty)`，无需脱敏。
3. **公开精选**：`docs/final/extension/evidence/` = 脱敏后 acceptance **10 份**（01/02/03/04/04b/05/06/07/08/12）+ 关键截图 **10 张** + `INDEX.md`（provenance、脱敏说明、逐文件 SHA256、核验结论）。截图与 内部留档逐字节一致；acceptance verdict/断言与原始一致（`内部核验记录（不随仓库分发）`，allVerify=true）。
4. **删除工作树证据目录**：删除前再次确认 内部留档哈希一致（147/147），随后删除 `extensions/lceda/docs/evidence/`。扩展目录保持官方格式精简。
5. **研究快照脱敏**：`docs/final/extension/research/sources/` 中 `how-to-start-for-ai.md`（`<USER_HOME>`×2）与 `item-run-api-gateway.md`（`<USER_HOME>`×1）的示例/本机路径规范化为 `<USER_HOME>`（共 3 处，仅路径示例）。
6. **公开范围复扫**：`extensions/lceda/` + `docs/final/extension/` 扫描本机工作根 / 用户目录 / 盘符绝对路径模式 = **0 命中**（`内部验证记录（不随仓库分发）public-clean-rescan.json`）。
7. **文档引用更新**：本文件、`docs/final/extension/README.md`、`INSTALL_GUIDE.md`、`VERIFIED_BEHAVIORS.md`、`KNOWN_LIMITATIONS.md`、`research/INDEX.md`、`docs/research/README.md` 的证据位置引用已更新；新增 `EVIDENCE_RELOCATION.md` 说明已验收文档中历史 `evidence/` 引用的解析位置。

> 注：已验收文档（ACCEPTANCE_REPORT/FEASIBILITY_MATRIX/RECTIFICATION_REPORT 等）正文保持原样（不改已通过能力/结论），其历史 `evidence/` 相对引用经 `EVIDENCE_RELOCATION.md` 解析到 内部留档与公开精选。