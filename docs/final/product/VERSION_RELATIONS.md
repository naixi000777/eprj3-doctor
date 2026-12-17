# 版本关系与发布命名

> 本文件说明 EPRJ3 Doctor Studio 各组件版本为什么不同、如何对应，以及实际采用的公开发行标签。
> **当前状态：** CC1 已通过独立技术验收，并作为 GitHub Pre-release **`competition-rc1`** 发布；未修改包号或冻结二进制版本。

## 1. 当前身份

| 层次 | 标识/版本 | 说明 |
|---|---|---|
| 统一参赛候选 | `competition-candidate-1` | 产品候选标识；对应冻结源码快照与已验证发行附件 |
| 公开发行标签 | `competition-rc1` | GitHub Pre-release；指向产品提交 `6e9be39155794273e3c28d58944543b904e54903`，发行 Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123` |
| 公开历史基线 | `rc3` / commit `027030790f47238a6ea4ee0c93398bfb267fe8b6` | 已公开的 RC3 Release |
| Python 包 | `eprj3-doctor 0.1.0` | `pyproject.toml` 与 `__version__` 一致；wheel 文件名 `eprj3_doctor-0.1.0-py3-none-any.whl` |
| Windows 便携版 | 内部 build_tag `competition-candidate-1` | 应用显示 `0.1.0 · competition-candidate-1`；ZIP 为 `EPRJ3-Doctor-Studio-Windows-x64.zip` |
| 嘉立创 EDA 扩展 | `v0.3.1` | `.eext` 包内与 package.json 版本；功能冻结 |
| Project REAL 研究证据 | `v2.1` | 最终审计版证据包；历史 RC3/RC2 证据保留各自原版本标注 |

这些版本号是**组件版本**：Python 包版本 0.1.0、Windows 构建标识 `competition-candidate-1`、EDA 扩展 v0.3.1 和 Project REAL v2.1 分别独立，不因同一产品候选而强行改成同一个数字。产品对外名称统一为 **EPRJ3 Doctor Studio**。

> **提交口径**：`027030790f47238a6ea4ee0c93398bfb267fe8b6` 是 RC3 历史基线 commit，不是 CC1 或 `competition-rc1` 的公开提交。CC1 的公开产品提交是 `6e9be39155794273e3c28d58944543b904e54903`，对应 `competition-rc1` 与 Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；不得用 RC3 的 commit/tree 冒充新版本。`main` 后续的 CI 与文档维护提交不移动该预发行标签。

> 冻结 Windows ZIP 内的 `CANDIDATE.txt` 写于独立验收之前，仍保留“待独立技术复验/尚未公开发布”旧状态；为不改变冻结二进制哈希，本轮未改包内文本。功能与验收状态以本仓库验收表为准。
> 冻结 Windows ZIP 内的 `_internal/_build_info.json` 如实记录了**脏工作树构建**：`base_commit`/`head_commit` 为历史 RC3 `0270307…`，`working_tree_dirty=true`，含 14 个修改文件与 2 个未跟踪路径，实际输入指纹 `9aaaac…`。公布的 SHA256 与冻结附件一致，但该哈希只证明附件完整性；该 ZIP 不能仅凭 `competition-rc1` 标签洁净复现，后续正式发行应从该标签重建并更新包内元数据，或另行公开逐文件映射。

## 2. 冻结产物的身份锚

| 产物 | 大小 | SHA256 |
|---|---:|---|
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,140,015 B | `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260` |
| `eprj3_doctor-0.1.0-py3-none-any.whl` | 243,861 B | `074c8311768e84a4d793db65c1a3411465fa4de1912ec8ef168e98954c762b3f` |
| `eprj3-doctor_v0.3.1.eext` | 59,875 B | `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39` |
| `Project-REAL-Evidence-v2.1.zip` | 109,535 B | `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137` |
| 冻结源码快照（去 .git 指针） | 1281 文件 | `2ba4ba5d3a92ce2a42b9d3a29aa5ce850347c1e291876093fcf3d1f5f28759a5` |

源码身份并列保存**双产品指纹**（算法与 `scripts/competition/qa_common.py` 一致）；核验时必须注明所比较的源码形态：

| 源码形态 | 产品源码指纹（145 个产品文件） | 适用场景 |
|---|---|---|
| **公开发行源码 ZIP／冻结源码（原始字节）** | `bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc` | 手工制作的发行源码 ZIP、冻结快照与发布源身份锚 |
| **Git LF 检出树** | `712059e7cdaf39700fff4691668673def95e79a52d3a4e65d5bb6b29c0f5750d` | 从公开 Git 仓库检出、按 `.gitattributes` 做 LF 规范化后的源码树 |

其他冻结快照指纹：

- 构建输入指纹（冻结快照原始字节）：`a9caa5e7e7b842b4cc8ca0502c68eabe923bbf953631c4a9efc4531d3978ece1`（314 文件）
- 验证样例指纹（两种源码形态一致）：`53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498`（432 文件）

**公开文档清理说明**：公开候选副本对 README、部分 `docs/final` 文档与历史证据中的开发机路径做了脱敏，并移除了内部验收记录、草稿与第三方研究页面副本。这些文档修改**不改变产品源码指纹、验证样例指纹与冻结二进制**；构建输入指纹会因文档内容变化而变化，其新值以公开发行清单中的指纹文件为准，不宣称与冻结快照的构建输入指纹相同。

**Git 换行说明（第二轮实测）**：仓库 `.gitattributes` 规定 `* text=auto eol=lf`（部分 fixture/证据标记为 binary）。从 Git index/checkout 还原的源码树会对部分文本文件做 CRLF→LF 归一化，因此 Git 检出树原始字节指纹为 `712059e7…`，与公开 ZIP/冻结源码原始字节指纹 `bd4b0ceb…` 不同。逐文件比较确认共 **46 个文本文件仅换行规范化**、无内容或语义变化，其中 **19 个属于产品指纹范围**（均位于 `extensions/lceda/**`）；验证样例指纹在两种源码形态下均为 `53d3fa14…`。详细逐文件清单见发行整改交付的 Git 演练报告。

## 3. 已采用的公开发行标签

实际公开采用的是 **`competition-rc1`（GitHub Pre-release）**。产品功能已冻结并通过独立验收，但仍处公开预发行阶段；组件版本保持各自语义（Python 0.1.0 / Windows build_tag competition-candidate-1 / 扩展 v0.3.1 / REAL v2.1），公开标签只承担整包发行标识，不冒充任何内部组件版本。

| 标签 | 当前状态 | 说明 |
|---|---|---|
| `competition-rc1` | **已发布，Pre-release** | 指向 CC1 产品提交 `6e9be391…` 与发行树 `a0245cdf…`；8 个 Release 附件可公开下载 |
| `v1.0.0-rc1`、`v1.0.0`、`rc4` | 未采用 | 发行准备阶段的备选方案，不是当前公开版本 |

既有 RC2/RC3 历史标签保持不变，历史未重写，冻结二进制内部版本号未修改。Release 正文、根 README 与本页统一使用「`competition-rc1` 公开预发行标签 ↔ CC1 组件版本」的对应关系。

## 4. 历史版本保留

- RC2/RC3 的开发报告、测试结果、模型矩阵与证据保留当时版本号与统计口径。
- CC1 的测试统计与 RC3 的 537 项历史结果分开；CC1 独立验收为 686 项（685 通过 / 1 平台跳过 / 0 失败 / 0 错误）。CC1 多厂商正式实测为 7 家参测、6 家完整通过，详见 [CC1 实测矩阵](../../cc1-matrix/README.md)，不计入历史 RC2/RC3 数字。
- REAL V2.1 包不因本次文档清理而改写；历史 RC3 对照数据保留原标注。

#嘉立创EDA AI生态热身赛
