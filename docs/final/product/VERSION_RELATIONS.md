# 版本关系与发布命名

> 本文件说明 EPRJ3 Doctor Studio 各组件版本为什么不同、如何对应，以及公开发行标签的候选方案。  
> 当前为第二轮发行整改候选。公开版本标签由 YG 最终决定；本轮不创建 tag、不修改包号或二进制版本。

## 1. 当前身份

| 层次 | 标识/版本 | 说明 |
|---|---|---|
| 统一参赛候选 | `competition-candidate-1` | 内部候选标识；对应冻结源码快照与已验证发行附件，不是已存在的公开 tag |
| 公开历史基线 | `rc3` / commit `027030790f47238a6ea4ee0c93398bfb267fe8b6` | 已公开的 RC3 Release |
| Python 包 | `eprj3-doctor 0.1.0` | `pyproject.toml` 与 `__version__` 一致；wheel 文件名 `eprj3_doctor-0.1.0-py3-none-any.whl` |
| Windows 便携版 | 内部 build_tag `competition-candidate-1` | 应用显示 `0.1.0 · competition-candidate-1`；ZIP 为 `EPRJ3-Doctor-Studio-Windows-x64.zip` |
| 嘉立创 EDA 扩展 | `v0.3.1` | `.eext` 包内与 package.json 版本；功能冻结 |
| Project REAL 研究证据 | `v2.1` | 最终审计版证据包；历史 RC3/RC2 证据保留各自原版本标注 |

这些版本号是**组件版本**：Python 包版本 0.1.0、Windows 构建标识 `competition-candidate-1`、EDA 扩展 v0.3.1 和 Project REAL v2.1 分别独立，不因同一产品候选而强行改成同一个数字。产品对外名称统一为 **EPRJ3 Doctor Studio**。

> **提交口径**：`027030790f47238a6ea4ee0c93398bfb267fe8b6` 是 RC3 历史基线 commit，不是 `competition-candidate-1` 或未来 `competition-rc1` 的公开提交。新公开提交、tag 与 Git tree ID 在 YG 授权发布时创建并记录；不得用 RC3 的 commit/tree 冒充新版本。

> 冻结 Windows ZIP 内的 `CANDIDATE.txt` 写于独立验收之前，仍保留“待独立技术复验/尚未公开发布”旧状态；为不改变冻结二进制哈希，本轮未改包内文本。功能与验收状态以本仓库验收表为准。

## 2. 冻结产物的身份锚

| 产物 | 大小 | SHA256 |
|---|---:|---|
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,140,015 B | `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260` |
| `eprj3_doctor-0.1.0-py3-none-any.whl` | 243,861 B | `074c8311768e84a4d793db65c1a3411465fa4de1912ec8ef168e98954c762b3f` |
| `eprj3-doctor_v0.3.1.eext` | 59,875 B | `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39` |
| `Project-REAL-Evidence-v2.1.zip` | 109,535 B | `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137` |
| 冻结源码快照（去 .git 指针） | 1281 文件 | `2ba4ba5d3a92ce2a42b9d3a29aa5ce850347c1e291876093fcf3d1f5f28759a5` |

源码指纹（以冻结快照计算，算法与 `scripts/competition/qa_common.py` 一致）：

- 产品源码指纹：`bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`（145 文件）
- 构建输入指纹：`a9caa5e7e7b842b4cc8ca0502c68eabe923bbf953631c4a9efc4531d3978ece1`（314 文件）
- 验证样例指纹：`53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498`（432 文件）

**公开文档清理说明**：公开候选副本对 README、部分 `docs/final` 文档与历史证据中的开发机路径做了脱敏，并移除了内部验收记录、草稿与第三方研究页面副本。这些文档修改**不改变产品源码指纹、验证样例指纹与冻结二进制**；构建输入指纹会因文档内容变化而变化，其新值以公开发行清单中的指纹文件为准，不宣称与冻结快照的构建输入指纹相同。

**Git 换行说明（第二轮实测）**：仓库 `.gitattributes` 规定 `* text=auto eol=lf`（部分 fixture/证据标记为 binary）。从 Git index/checkout 还原的源码树会对部分文本文件做 CRLF→LF 归一化，因此 Git 检出树的原始字节指纹与冻结源码 ZIP/工作树快照可能不同；本轮实测 46 个文本文件仅有 EOL 差异、无内容或语义变化，验证样例指纹不变。核验指纹时必须说明使用的是「冻结源码快照/ZIP 原始字节」还是「Git 检出树」；详细逐文件清单见发行整改交付的 Git 演练报告。

## 3. 公开发行标签候选（待 YG 决定）

独立技术总监推荐方案：**`competition-rc1`（公开预发行标签）**。理由：产品功能与独立验收已冻结，但本次只做发行整改、仍处公开预发行阶段；组件版本保持各自语义（Python 0.1.0 / Windows build_tag competition-candidate-1 / 扩展 v0.3.1 / REAL v2.1），公开标签只承担整包发行标识，不冒充任何内部组件版本。其余候选保留供 YG 决定：

| 候选标签 | 含义 | 适用 |
|---|---|---|
| `competition-rc1` | 公开预发行标签 | **独立技术总监推荐**；与比赛候选阶段一致，仍不宣称稳定版 |
| `v1.0.0-rc1` | 通用预发行标签 | 备选；更中性的公开预发行命名 |
| `v1.0.0` | 稳定公开发行版 | 备选；如 YG 认为发行整改后可直接稳定发布 |
| `rc4` | RC3 的续号 | 不推荐；容易让人误以为与 RC3 只有小差异 |

无论选择哪个标签：不修改既有 RC2/RC3 标签，不重写历史，不修改冻结二进制内部版本号；在 Release 正文与 README 中写明「公开发行标签 ↔ 组件版本」对应关系。

## 4. 历史版本保留

- RC2/RC3 的开发报告、测试结果、模型矩阵与证据保留当时版本号与统计口径。
- 当前候选的测试统计与 RC3 的 537 项历史结果分开；当前独立验收为 686 项（685 通过 / 1 平台跳过 / 0 失败 / 0 错误）。
- REAL V2.1 包不因本次文档清理而改写；历史 RC3 对照数据保留原标注。

#嘉立创EDA AI生态热身赛
