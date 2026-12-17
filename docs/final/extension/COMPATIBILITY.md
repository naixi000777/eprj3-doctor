# 可靠性核心采购语义 · 扩展兼容性清单（第二阶段核对）

> **历史口径（发布回填）：** 本页是旧 v0.3.1 冻结包的项目方阶段核对；其中「独立复验/核心已验收」为旧项目方表述，不是本次独立重验或 v0.3.2 兼容认证。**v0.3.2 已随 v0.2.0 unsigned Pre-release 发布**（发布附件 SHA256 `f0fa…1c38`，洁净HEAD重建本地新字节 `4c6a…d49bc` 非上传资产）；扩展代理报告 legacy22/22、fix-menu26/26、Chrome18/18、mutation4/4、lint exit0、根契约unittest6/6，详见[当前状态](../../RELEASE_STATUS.md)。本页旧 22/22/33/33 等历史结果不代表新代码；真实 EDA 客户端 v0.3.2 未复验、扩展广场上架未宣称。

> 评估对象：冻结 v0.3.1 扩展轻量判定（`extensions/lceda/src/doctor/`）。
> 背景：批准的可靠性核心已由项目负责人合入（独立技术复验通过，核心门禁开启）。**扩展 v0.3.1 冻结包不变**（SHA256 `762A535F…`），无实际功能变更，保留原验收包与版本。
> 本清单为边界核对，不改动扩展已通过能力。

## 0. 结论速览

- **扩展侧必须修复的工程错误：0 项**（本阶段发现的 fresh clone 构建目录缺陷 P1-2 属构建脚本工程错误，已单独修复，见 §4；与采购语义无关）。
- **能力边界说明：6 项**（见 §2）——新核心的多来源身份解析 / 显式清空 / 完整语义信任锚 / 18 断言 / Windows 完整联动均为 **Python 核心概念**，扩展轻量 TS 检查不拥有。
- **双端一致性复验（核心合入后已执行）：33/33 一致**（见 §3）。

## 1. 新核心引入的 Python 核心概念（扩展不拥有）

| 概念 | 核心模块 | 含义 | 扩展是否拥有 |
|---|---|---|---|
| 多来源有效身份 `effective_identity` | `material_identity.py` | 独立实例 ATTR > 内嵌 attrs > 器件库；冲突显式保留（conflict/inverse） | 否（扩展读官方 API 已解析单路状态） |
| 显式清空 vs 缺失 | `material_identity.py` `_is_explicit_empty` | 实例字段显式 "" → 不继承（`explicit_empty_clear`）；null/键缺失 → 合法继承 | 否（扩展空值统一按 missing） |
| 器件绑定残留 | `material_identity.py` / `design_tests.py` | `device_binding_residue`（器件库固定采购身份与实例不一致） | 否 |
| 完整语义信任锚 `full_sha256` | `baseline.py` | `full_semantic_sha256` 抗合法基线替换；`expected_full_sha256` 外部绑定 | 否（扩展仅锚定 3 条物料快照内容哈希） |
| v2 基线 / 基线迁移 | `design_tests.py` | `baseline_full_anchor_required` / `baseline_migration_required` / `component_unchanged` 绑定 full_sha256 | 否 |
| 18 种设计断言 | `design_tests.py` | 完整设计约束 / 回归验收断言集 | 否（扩展仅 4 类轻量检查） |
| 新 reason 码 | `design_tests.py` | `procurement_identity_consistent/inconsistent/missing`、`device_binding_residue`、`baseline_*` 等 | 否（扩展 MATERIAL reason 为轻量子集） |

> 扩展 MATERIAL 判定（`evaluateMaterialSpec`）的 reason 阶梯（`no_trusted_source_for_supplier` / `manufacturer_part_missing` / `value_uninterpretable` / `supplier_manufacturer_mismatch` / `material_value_mismatch` / `material_dimension_mismatch` / `procurement_spec_matches_design`）与核心 `material_snapshot.py`（schema `eprj3-doctor.material-snapshot/v1`）**仍逐字对齐**；新核心新增的是 `material_identity.py` 多来源身份解析与 `design_tests.py` 断言/基线锚定，属扩展作用域之外。

## 2. 逐项兼容性分析（能力边界说明）

### B1 · 多来源冲突
- 核心：`material_identity.py` 解析独立 ATTR vs 内嵌 attrs 冲突，按官方回读证据确定有效身份，冲突显式保留。
- 扩展：经官方 API 取**已解析的有效状态**（`getState_*`），不分别读两路原始数据，不做冲突仲裁/披露。官方 API 已反映有效身份，扩展单路读取与之一致，但**不呈现冲突来源**。
- 分类：能力边界说明（非工程错误）。

### B2 · 显式清空
- 核心：显式 "" 清空不继承（`explicit_empty_clear`），null/缺失合法继承。
- 扩展：仅 PCB 侧、无跨端补值；空值统一按 missing/inconclusive/W002，**不产生错误 PASS**；但**不区分显式清空与未设置**。
- 分类：能力边界说明（非工程错误）。

### B3 · 采购锁定 / 基线信任锚
- 核心：`component_unchanged` 绑定 `full_sha256`，基线迁移提示，抗替换。
- 扩展：无锁定/基线概念，每次检查无状态重采，报告绑定 `projectUuid + generatedAt`；**不拥有 full_sha256 完整语义信任锚**，仅锚定 3 条物料快照内容哈希。
- 分类：能力边界说明（非工程错误）。

### B4 · 板归属 / 共享图元 ID
- 核心：指定板不存在不得回退全局；跨板共享 ID 不得错误 PASS。
- 扩展：无全局回退路径；定位先确认目标板上下文 + 回读位号 + 选中集核验（v0.3.0/v0.3.1 已防护，真实客户端 R606 反例验证）。
- 分类：能力边界说明 + 已对齐防护（非工程错误）。

### B5 · 物料快照权威范围
- 核心：可扩充可信快照 / 多来源映射。
- 扩展：内嵌 3 条贴片电阻冻结快照（内容哈希 `2851957c…`）；其余待核实，不猜测。本轮不扩充。
- 分类：能力边界说明 + 未来同步决策（非当前错误）。

### B6 · 双端一致性 / 18 断言 / Windows 联动
- 核心：18 断言、完整 Windows 便携版联动。
- 扩展：TS 轻量移植（4 类检查），与核心共享判定函数 33/33 一致；**不拥有 18 断言、不与 Windows 便携版完整联动**（companion 仅原型）。
- 分类：能力边界说明。

## 3. 核心合入后复验（已执行）

- `python tests/compare.py --label phase2-newcore`（对照合入后核心 `material_snapshot.py` / `electrical_value.py` / `component_review._norm_status`）→ **33/33 一致，mismatch=0**。
- 结论：扩展轻量 TS 判定与新核心共享判定函数保持对齐；新核心新增的多来源身份/基线锚定/18 断言不在扩展双端对照用例作用域内，属能力边界（§1/§2），非漂移。
- 针对性回归 22/22、验收逻辑 10/10（42 断言）维持（见 `VERIFIED_BEHAVIORS.md`）。
- 物料快照内容哈希锚 `2851957c…` 与核心 `material_snapshot.py` 一致；快照未扩充。

## 4. 本阶段修复的工程错误（与采购语义无关）

- **P1-2 fresh clone 构建失败**：`build/utils.ts` `createWriteStream` 不建目录（`build/dist` 不在仓库 → ENOENT）。最小修复：写出前 `fs.ensureDirSync(path.dirname(outputPath))`。构建脚本不进 `.eext`，**冻结包内容不变**。独立重建按源码形态区分：发行源码 ZIP 原始字节重建 **14/14 entry 内容字节一致**；Git LF 检出树重建 **9/14 entry 字节一致**，另 5 个仅 CRLF→LF 差异，规范化后内容一致。比较逐 entry 内容哈希，ZIP 容器哈希因时间戳等元数据不同而不同，详见 [安装指南](INSTALL_GUIDE.md)。

## 5. 分类汇总

| 项 | 分类 | 状态 |
|---|---|---|
| B1 多来源冲突 | 能力边界说明 | 文档披露 |
| B2 显式清空 | 能力边界说明 | 文档披露 |
| B3 采购锁定 / full_sha256 | 能力边界说明 | 文档披露 |
| B4 板归属 / 共享 ID | 能力边界说明 + 已对齐防护 | 文档披露 |
| B5 快照权威范围 | 能力边界说明 + 未来同步决策 | 不扩充，待项目负责人决策 |
| B6 双端一致性 / 18 断言 / Windows | 能力边界说明 | 33/33 复验通过 |
| 扩展侧采购语义工程错误 | **0 项** | 无 |
| P1-2 构建目录缺陷 | 工程错误（构建脚本） | 已修复 |

> 纪律：扩展 v0.3.1 冻结，未改版本号/已通过能力；新核心概念属 Python 核心，扩展不拥有；未新增伴随服务/物料库/规则。
