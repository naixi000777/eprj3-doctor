# EPRJ3 Doctor Studio — 发行候选与 Pre-release 记录

> **当前状态：** `competition-candidate-1`（CC1）产品功能冻结并通过独立技术验收，已作为 GitHub **Pre-release `competition-rc1`** 公开发布。
> **发行身份：** 产品提交 `6e9be39155794273e3c28d58944543b904e54903`；解引用 Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；公开源码 1253 文件。
> `main` 在发行后继续追加 CI、首页、兼容性证据与文档维护提交；这些提交不移动 `competition-rc1` 标签，也不替换冻结发行附件。

## 1. 发行身份

- 产品名：**EPRJ3 Doctor Studio**
- 宣传语：**AI 帮你改板，Doctor 帮你验板。**
- 产品候选：`competition-candidate-1`
- 公开预发行标签：`competition-rc1`（[GitHub Release](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)）
- 构成：RC3 公开基线 + 已验收 Windows 便携版 + 可靠性核心 + EDA 扩展 v0.3.1 源码与包 + Project REAL V2.1 证据 + 公开发行文档与许可材料。
- 验收决定：冻结产品功能，以 Pre-release 公开；不宣称 1.0 稳定版。组件版本独立，见[版本关系](../product/VERSION_RELATIONS.md)。

## 2. 版本与哈希

| 组件 | 版本/标识 | 身份锚 |
|---|---|---|
| 公开历史基线 | `rc3` | commit `027030790f47238a6ea4ee0c93398bfb267fe8b6`，src tree `799e7b03…` |
| CC1 公开发行 | `competition-rc1` | commit `6e9be39155794273e3c28d58944543b904e54903`；Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123` |
| Python wheel | `eprj3-doctor 0.1.0` | `074c8311768e84a4d793db65c1a3411465fa4de1912ec8ef168e98954c762b3f` |
| Windows 便携版 | build_tag `competition-candidate-1` | `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260` |
| EDA 扩展 | `v0.3.1` | `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39` |
| Project REAL 证据包 | `v2.1` | `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137` |
| CC1 公开源码 ZIP | `eprj3-doctor-competition-candidate-1-r3-public-source.zip`，1253 文件 | `90c7b070e9ae3c3a6131f248c7a0338438b389d125e2a745d90a1ed36c4d04ce` |
| 冻结源码快照（去 `.git` 指针） | `competition-candidate-1-source-no-git.zip`，1281 文件 | `2ba4ba5d3a92ce2a42b9d3a29aa5ce850347c1e291876093fcf3d1f5f28759a5` |
| 统一候选源码指纹 | 产品 145 / 构建 314 / 样例 432 文件 | 产品 `bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`；构建 `a9caa5e7e7b842b4cc8ca0502c68eabe923bbf953631c4a9efc4531d3978ece1`；样例 `53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498` |

公开候选副本仅做文档/证据脱敏、内部记录移除与公开材料补充，**产品源码指纹、样例指纹和四个冻结二进制保持原值**。文档清理会改变构建输入指纹，变化原因与前后对照见公开发行交付清单。公开源码 ZIP 与 Git 检出树的产品指纹差异仅来自 46 个文本文件的换行规范化，详见[版本关系](../product/VERSION_RELATIONS.md)。

## 3. 实际验收结果

- **独立测试**：683 项离线 + 3 项官方格式集成 = **686 项，685 通过，1 平台跳过，0 失败，0 错误**（2026-12-17，本机 Windows / Python 3.11.9）。
- **GitHub Actions**：发行后修复 Python 3.10 验证工具兼容性，五个 job 成功（Ubuntu 3.10/3.11/3.12、Windows 3.11、upstream-compatibility）；各 runner 为 686 discovered / 681 passed / 5 environment-skipped / 0 failed。
- **核心**：可靠性第三轮通过；信任锚反例（替换、删除、重算、降级、错目标）全部阻断；CLI/MCP 的退出码、错误输入中文提示与 13 个只读 MCP 工具已验证。
- **Windows 便携版**：ZIP 1230 项内容哈希全过；74 项本机 WebView2 DOM 回归 0 失败；独立验收复核四外部工程 CLI 对照、八视图、并发实例、报告与退出。**未在干净 Windows 虚拟机复验。**
- **EDA 扩展**：v0.3.1 包校验通过，真实客户端 V4.1.123 历史验收覆盖 R1 物料错误与定位回读。独立重建按源码形态区分：发行源码 ZIP 的原始字节重建 **14/14 entry 内容字节一致**；Git LF 检出树重建 **9/14 entry 字节一致**，另 5 个仅 CRLF→LF 差异，规范化后内容一致。ZIP 容器 SHA256 因时间戳等元数据不同而不同，比较单位是逐 entry 内容哈希；冻结 `.eext` 未改。最终独立验收未重新安装到客户端。
- **Project REAL**：证据包 24/24 项独立验收通过；新核心首轮 75 PASS / 8 FAIL / 2 INCONCLUSIVE，十次整体 8 FAIL + 2 INCONCLUSIVE；详见[可靠性对照](../evidence/RELIABILITY_COMPARISON.md)。
- **多厂商兼容性**：CC1 正式实测共 7 家参测，DeepSeek、智谱 GLM、OpenAI、Google、Anthropic、Moonshot AI **6 家四任务全部通过**；MiniMax 3/4，M2 的真实对象 ID 错误保留为失败反例。公开 4 份输入、28 份最终自然结束回答、判定和离线复核脚本，见 [CC1 实测矩阵](../../cc1-matrix/README.md)。结论仅限给定报告诊断任务，不代表通用准确率或官方认证。

## 4. 已知边界

1. 干净 Windows 10/11 虚拟机端到端验证未执行。
2. Windows 便携版与 EDA 扩展没有完整端到端联动；扩展是轻量独立检查层，未内置伴随服务。
3. 离线检查不替代官方完整 DRC，不证明实物电气正确性，不提供完整电路仿真，不支持全部 EDA 格式。
4. 采购权威判定仅覆盖冻结快照内 3 条贴片电阻；其余料号待核实，不猜测电气参数。
5. 旧基线/旧规格迁移是预期保护行为，不静默 PASS；需重建 v2 基线或补齐 `full_sha256` 外部锚。
6. Project REAL 第三方原始工程与改版设计源不随仓库分发；公开展示包不宣称可以复刻全部十组实验。
7. Windows 二进制未代码签名；许可采用保守分发策略，详见 [第三方许可审计](../../legal/THIRD_PARTY_LICENSES.md)。

## 5. 公开发行记录

- GitHub 仓库与 `competition-rc1` Pre-release 已公开，发行附件可通过 [Release 附件页](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)取得。
- 正式主视频 V2.1 已在 [B 站](https://www.bilibili.com/video/BV1BFmozxEVS/)公开；社区短片 V2.1 已制作并锁定。
- 多厂商实测证据已随文档提交公开于 [docs/cc1-matrix](../../cc1-matrix/README.md)。
- EDA 扩展附件已随 Release 提供；扩展广场审核、技术文章审核与正式赛事申报属于外部流程，以对应平台实际状态为准，本仓库不将其表述为必然已上架或已提交。
- 除继续修复文档与必要 CI 外，产品核心功能保持冻结；未来任何功能或二进制改动应作为独立版本重新验收，不复用 CC1 的身份与哈希。

## 6. 参赛话题

#嘉立创EDA AI生态热身赛
