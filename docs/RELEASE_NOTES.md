# EPRJ3 Doctor Studio — 发行说明（competition-candidate-1 / competition-rc1）

#嘉立创EDA AI生态热身赛

> **当前状态：** `competition-candidate-1`（CC1）已通过独立技术验收，并作为 GitHub Pre-release **`competition-rc1`** 公开发布。产品提交 `6e9be39155794273e3c28d58944543b904e54903`，发行 Git Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`。
> 发行后 `main` 继续追加 CI、首页、公开模型证据与文档维护；这些提交不移动标签，也不替换已发布的 8 份 Release 附件。组件与版本对应见[版本关系](final/product/VERSION_RELATIONS.md)。

## 第二轮发行整改（已纳入 CC1）

- 修复 REL-001：`.gitignore` 的 `build/` 规则改为 `/build/`，仅忽略仓库根构建目录；`extensions/lceda/build/` 的 10 个扩展构建源文件可被 Git 跟踪，不强制添加整个 build 目录，不纳入 `node_modules` 或产物。
- 修复 REL-002：在隔离临时 Git 仓库从真实 RC3 commit 生成最终暂存树，采用完整树替换而非简单覆盖；17 份旧文件不进入目标树，公开目录与 ZIP 三方对照。真实 Git 的换行规范与文本文件 CRLF→LF 归一化差异在交付的 Git 演练报告中逐项记录。
- 修复 REL-003：README、QUICKSTART、评委指南与赛事材料区分「核心运行时零依赖」「wheel 离线安装」「源码安装需构建依赖 setuptools>=68.0」「git clone 需网络」；明确 venv 激活或始终使用 venv 内 Python/CLI 路径。
- 修复 REL-004：把过强的外壳装配失败表述改为“常规体检没有新增错误，连接器却移动了 1.2 毫米，达到设计允许偏差的 24 倍，存在外壳装配风险”；统一 Windows 内置假修复结果、完整外部锚下基线篡改独立受控测试、R1 人工受控改版、T03/T06 AI 主动披露、局部绑定修复不等于整份工程 PASS、扩展为 TypeScript 轻量检查子集、686 项=685 通过+1 平台跳过等口径。
- 许可：P01/P02/P03 改版设计源保持不分发；15 张 `prompt-badge-4layer` 布局截图从第二轮公开候选移除并修正引用；扩展 Apache-2.0 许可文本、上游无 NOTICE 证据与独立附件/广场许可传递方案已补齐；不修改冻结 `.eext`。

## 1. 产品是什么

EPRJ3 Doctor Studio 面向嘉立创 EDA 专业版与 AI 硬件开发，提供硬件工程的自动化测试、设计约束回归与只读体检。它把工程师要求写成声明式测试，对真实 `.eprj3` 工程做确定性验收。

**AI 帮你改板，Doctor 帮你验板。让 PCB 像软件一样拥有自动化测试。**

统一候选在 RC3 公开基线之上，合入可靠性核心、Windows 便携版、EDA 扩展 v0.3.1 与 Project REAL V2.1 证据。核心仅用 Python 标准库，不需要大模型即可运行。

## 2. 版本身份与哈希

| 组件 | 标识 | SHA256 / 指纹 |
|---|---|---|
| 公开历史基线 RC3 | commit `027030790f47238a6ea4ee0c93398bfb267fe8b6` | src tree `799e7b03f987052ca19a9c63fa86daef99050c6a` |
| Windows x64 便携包 | EPRJ3-Doctor-Studio-Windows-x64.zip | `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260`（20,140,015 B） |
| Python wheel | eprj3_doctor-0.1.0-py3-none-any.whl | `074c8311768e84a4d793db65c1a3411465fa4de1912ec8ef168e98954c762b3f`（243,861 B） |
| EDA 原生扩展 | eprj3-doctor_v0.3.1.eext | `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39`（59,875 B） |
| Project REAL 证据包 | Project-REAL-Evidence-v2.1.zip | `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137`（109,535 B） |
| 冻结源码快照（去 `.git` 指针，内部审计锚） | competition-candidate-1-source-no-git.zip | `2ba4ba5d3a92ce2a42b9d3a29aa5ce850347c1e291876093fcf3d1f5f28759a5`（1281 文件） |
| CC1 公开源码附件 | eprj3-doctor-competition-candidate-1-r3-public-source.zip | `90c7b070e9ae3c3a6131f248c7a0338438b389d125e2a745d90a1ed36c4d04ce`（1253 文件） |

冻结源码快照的校验指纹：

- 产品源码：`bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`
- 构建输入：`a9caa5e7e7b842b4cc8ca0502c68eabe923bbf953631c4a9efc4531d3978ece1`
- 验证样例：`53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498`

公开发行候选副本的文档脱敏与内部材料移除不改变产品源码指纹、验证样例指纹和冻结二进制；会改变构建输入指纹，变化以公开发行清单为准。

## 3. 相对 RC3 的能力变化

- **v2 基线完整信任锚**：`full_semantic_sha256` 覆盖完整快照（含有效采购身份、PCB UUID 等），规格通过 `baseline.full_sha256` 外部绑定；拦截合法基线替换、删摘要、重算内部摘要与降级 schema。
- **采购身份多来源语义**：核对 ATTR 与组件 attrs 的来源端；显式清空不被跨端补值；采购锁定捕获真实 BOM 变化。
- **板级作用域**：不存在的板/器件不回退全局；跨板共享图元 ID 以板/文档限定身份一一消费。
- **迁移未决**：旧基线采购锁定返回 `baseline_migration_required`；旧规格缺完整锚返回 `baseline_full_anchor_required`；中文提示，不静默 PASS。
- **错误输入中文提示**：不存在目录、空工程、损坏工程、坏 JSON 给中文错误；退出码语义不变，不输出假 PASS。
- **Studio 完整摘要适配**：自动/手动规格携带 full 锚；已有受信任规格不被当前基线内部摘要重写；草稿不污染正式规格；取消保持 null；HTML/JSON 报告一致。
- **Windows 便携版**：中文首页、三个内置案例、双画布对照、失败定位、HTML/JSON 导出、并发实例与端口释放。
- **EDA 原生扩展 v0.3.1**：编辑器内只读物料/位号检查与定位；轻量 TypeScript 层，不替代完整 Python 引擎。

## 4. 实际验证结果

- **独立验收总结果**：683 项离线 + 3 项官方格式集成 = **686 项，685 通过，1 平台跳过，0 失败，0 错误**（2026-12-17）。
- **核心测试体系**：643 项（640 离线 + 3 集成），独立复验 642 通过 / 1 平台跳过 / 0 失败；信任反例全部按预期阻断。
- **三个演示案例**：R1 采购身份冲突 D 变体 7/7 PASS、control FAIL；连接器偏移 T001 FAIL / T002 PASS；删 R4 FAIL、篡改基线 ERROR 退出码 2。
- **Windows 便携版**：ZIP 1230 项内容哈希全过；74 项本机 WebView2 DOM 回归 0 失败；独立验收复核内置视图、外部工程 CLI 对照、并发实例、导出与退出。
- **EDA 扩展**：v0.3.1 包校验通过；真实客户端 V4.1.123 历史验收通过。独立重建按源码形态区分：发行源码 ZIP 原始字节重建 **14/14 entry 内容字节一致**；Git LF 检出树重建 **9/14 entry 字节一致**，另 5 个仅 CRLF→LF 差异，规范化后内容一致。比较单位为逐 entry 内容哈希，ZIP 容器哈希因时间戳等元数据不同而不同，详见[扩展安装指南](final/extension/INSTALL_GUIDE.md)。独立验收本轮未重装到客户端。
- **Project REAL**：证据包 24/24 项独立验收通过；新核心首轮 75 PASS / 8 FAIL / 2 INCONCLUSIVE，十次整体 8 FAIL + 2 INCONCLUSIVE。
- **多模型兼容性**：CC1 正式实测共 7 家厂商参测，DeepSeek、智谱 GLM、OpenAI、Google、Anthropic、Moonshot AI 共 **6 家四任务全部通过**；MiniMax 3/4，M2 的真实对象 ID 错误保留为失败反例。公开 4 份输入、28 份最终自然结束回答与离线复核脚本，见 [CC1 实测矩阵](cc1-matrix/README.md)。该矩阵仅覆盖给定报告的诊断任务；型号依据第三方中转的请求/响应记录，输出上限因模型而异，不代表通用准确率或官方认证。历史 RC2（6 家厂商 / 7 个模型 / 26 组运行）与 RC3（3 厂商 / 3 模型 / 12 组）不计入 CC1。

## 5. 已知局限

- 离线 DFM 不替代投板前官方完整 DRC，不保证完整电气正确性，不做完整电路仿真。
- 仅支持已验证的嘉立创 EDA 专业版 V3 文件夹工程；云端工程、2.x、加密变体与全部格式不覆盖。
- 器件外形为焊盘推导包围盒；曲线板框 → INCONCLUSIVE；铺铜与完整引脚级网表映射未覆盖。
- 采购权威仅覆盖冻结快照内 3 条贴片电阻（C23186 / C23189 / C25804）；其余待核实，不猜测参数。
- 扩展为轻量检查层，不拥有完整 18 种断言与 v2 完整信任锚，未与便携版/CLI 完整联动。
- 干净 Windows 虚拟机端到端验证未执行；Windows 二进制未签名。CC1 模型正式实测已完成，但结论仅限固定诊断任务。
- Project REAL 第三方改版设计源不随包分发；公开展示包不能单独复刻全部十组实验。
- 冻结 Windows ZIP 内 `CANDIDATE.txt` 为验收前生成，仍保留“待独立技术复验/尚未公开发布”历史字样；功能与哈希不受影响，状态以本仓库验收表为准。
- 冻结 Windows ZIP 内的 `_internal/_build_info.json` 记录了真实构建状态：基线为历史 RC3 `0270307…`，`working_tree_dirty=true`（14 个修改文件、2 个未跟踪路径），实际输入指纹 `9aaaac…`。ZIP SHA256 可核验下载完整性，但该包不是由 `competition-rc1` 标签的洁净工作树重建的二进制；后续发行须从洁净标签重建并更新构建元数据。

## 6. 许可与致谢

项目自有代码 MIT。第三方来源、署名、许可证文本与待确认事项见[第三方许可审计](legal/THIRD_PARTY_LICENSES.md)。演示 fixture 来自 linxi27667/agent-eda-flow（MIT，Jeason Liu）与 easyeda 官方格式示例（MIT，EasyEDA）；真实工程只引用公开来源与固定 revision，不默认分发设计源。

## 7. 快速开始

- 普通用户：解压 Windows 便携包 → 双击 → 选择内置案例 → 运行 → 导出 HTML。
- 开发者：`python -m venv .venv` → 安装源码或 wheel → `eprj3-doctor check <工程>`；三案例见[快速开始](final/quickstart/QUICKSTART.md)。
- EDA 用户：扩展管理器导入 `.eext`；详见[安装指南](final/extension/INSTALL_GUIDE.md)。

从 [`competition-rc1` GitHub Pre-release](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1) 下载发行附件；从 [B 站](https://www.bilibili.com/video/BV1BFmozxEVS/)观看正式主视频 V2.1。扩展广场审核与赛事申报以对应平台实际状态为准。
