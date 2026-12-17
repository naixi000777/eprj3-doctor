# EPRJ3 Doctor Studio — CC1 历史发行说明（competition-candidate-1 / competition-rc1）

#嘉立创EDA AI生态热身赛

> **历史冻结说明（整改后）：** 本页只描述 CC1 历史 Pre-release，不是 0.2.0 修复候选的发行说明。`competition-rc1` 解引用到 `6e9be39155794273e3c28d58944543b904e54903`（Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`）；未更新线上 Release、未移动标签或改冻结附件。记录时修复源码已实际升 **0.2.0**、集成候选本地离线验证 PASS（867/865/2 skip），Windows 本地实构候选版本资源 0.2.0.0/0.2.0 但仍未签名，扩展本地候选 v0.3.2 已内嵌许可原文并自测；全部未提交/未上传/未发布，真实 EDA/模型/REAL 最终验收仍未完成。正式发行说明待 lead 发布后另写，见[当前状态](RELEASE_STATUS.md)与[发行计划/历史占位](release/REPAIR_RELEASE_DRAFT.md)；下文数字/结论只按 CC1 历史读。

## 1. 产品是什么

EPRJ3 Doctor Studio 面向嘉立创 EDA 专业版与 AI 硬件开发，提供硬件工程自动化测试、设计约束回归与只读体检：把工程师要求写成声明式测试，对 `.eprj3` 工程做确定性验收。**AI 帮你改板，Doctor 帮你验板。** 核心运行时零第三方 Python 依赖，不需大模型。

## 2. CC1 冻结身份与哈希（历史附件，不是新版本）

| 组件 | 历史标识 | SHA256 / 指纹（沿用旧清单） |
|---|---|---|
| 历史基线 RC3 | commit `027030790f47238a6ea4ee0c93398bfb267fe8b6` | src tree `799e7b03f987052ca19a9c63fa86daef99050c6a` |
| Windows x64 便携包 | `EPRJ3-Doctor-Studio-Windows-x64.zip` | `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260`（20,140,015 B） |
| Python wheel | `eprj3_doctor-0.1.0-py3-none-any.whl` | `074c8311768e84a4d793db65c1a3411465fa4de1912ec8ef168e98954c762b3f`（243,861 B） |
| EDA 扩展（旧包） | `eprj3-doctor_v0.3.1.eext` | `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39`（59,875 B）；**未内嵌 Apache 全文** |
| Project REAL V2.1 | `Project-REAL-Evidence-v2.1.zip` | `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137`（109,535 B）；内部研究展示包，非全量可复现 |
| 历史公开源码附件 | `eprj3-doctor-competition-candidate-1-r3-public-source.zip` | `90c7b070e9ae3c3a6131f248c7a0338438b389d125e2a745d90a1ed36c4d04ce`（1253 文件，旧记录） |
| 历史验收快照 | `competition-candidate-1-source-no-git.zip` | `2ba4ba5d3a92ce2a42b9d3a29aa5ce850347c1e291876093fcf3d1f5f28759a5`（1281 文件，旧记录） |

旧清单记载的冻结指纹（仅身份追溯）：产品源码 `bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`、构建输入 `a9caa5e7e7b842b4cc8ca0502c68eabe923bbf953631c4a9efc4531d3978ece1`、验证样例 `53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498`。这里的哈希是历史身份，不是建议 0.2.0 的哈希，不声称与白名单补位后改动的工作树相同。

## 3. CC1 冻结能力（历史说明）

- v2 基线完整信任锚、有效采购身份多源语义、板级作用域与迁移未决提示等是 CC1 冻结设计；旧资料自述的能力不表示本次审计发现的缺陷已修，实际修复/新验收见各代理结果。
- Windows 便携版曾在冻结时记录内置三案例、双画布、约束锁/HTML/JSON 导出等；旧包为脏工作树构建、未签名、CANDIDATE 历史字样保留。
- 扩展 v0.3.1 是冻结的 TypeScript 只读轻量检查子集，不含完整 18 断言与 v2 信任锚，未与 CLI/便携版完整联动；新修复包未生成。

## 4. 历史验收记录（本次未重跑或独立重新认证）

- 项目方记录独立验收为 683 离线 + 3 官方格式集成 = 686 项，685 通过、1 平台跳过、0 失败、0 错误（2026-12-17，Windows / Python 3.11.9）；核心测试 643 项中 642 通过、1 跳过。这是冻结 CC1 的历史记录，不等于当前 `main` 测试结果，也不预填新版本数字。
- 三最小受控案例旧记录：R1 采购身份受控改版 D 7/7 PASS/control FAIL；位移 T001 FAIL/T002 PASS；删 R4 FAIL、完整外部锚下基线篡改 ERROR=2 是单独受控测试。它们不是自然 AI 失败率或 Project REAL 十次实验。
- 旧扩展记录称真实客户端 V4.1.123 历史验收覆盖物料冲突与定位；旧包逐 entry 重建比较按历史资料读，本次未重装/重建。旧包未内嵌许可全文，不能称新版合规已完成。
- **Project REAL（旧项目方记录）**：V2.1 是作者整理的加工展示包，不能全量复现十次交付；内部新核心重跑摘要 75/8/2、十次 8 FAIL+2 INC 来自内部 summary，**正式最终 JSON 待产出**，且 main 又修改核心；不能写新核心最终独立验收。T03/T06 披露按[当前状态](RELEASE_STATUS.md)精确口径（T03 较弱、仅引文可核）。
- **模型兼容性（降级为加工案例）**：CC1 发行后补充的是作者经第三方中转/渠道后加工的诊断答案，渠道返回七个模型 ID、28 份回答；作者归档六个模型 ID 4/4、MiniMax 3/4（M2 有可机械复核 ID 抄写差异）。原始回执/请求头/签名未公开，**不等同官方认证、当前修复版未重测**；脚本输出明确 SELF-REPORTED，不证明上游身份或一般自然语言准确性。历史 RC2/RC3 结果按[证据对账](../evidence/RECONCILIATION.md)分开，不冒作当前实测。

## 5. 已知局限（CC1 历史 + 整改备注）

- 离线 DFM 不替代投板前官方完整 DRC，不保证完整电气正确性，不做完整仿真；仅支持已验证的专业版 V3 文件夹格式，云/2.x/加密/全覆盖不成立；器件外形为焊盘包围盒，曲线板框 INCONCLUSIVE，铺铜/完整引脚级映射有限。
- 采购权威仅 3 条贴片电阻（C23186/C23189/C25804），其余待核实；扩展是轻量检查子集，不拥有完整规则/信任锚/联动。
- 干净 Windows 虚拟机未验证，旧二进制未签名。旧 Windows ZIP `CANDIDATE.txt` 为验收前状态、`_build_info` 明载历史 RC3 基线与 dirty 工作树（14 修改文件、2 未跟踪，输入指纹 `9aaaac…`）；旧 ZIP 哈希仅证附件完整性，不证明洁净重建或已修。
- **许可更正**：旧 v0.3.1 未内嵌 Apache 全文；easyeda 示例实际来自 `easyeda-eprj3-format @211ebee…`，该 revision 无 LICENSE，许可待权利方确认，不称 MIT 已核；`typec-breath-led` 来源统一作者 `linxi27667/agent-eda-flow` MIT 并补 revision；历史旗舰 PNG 当前 main/CC1 树已无但 rc3 标签仍存 14 张、历史保留，**未清偿**；P01/P03 衍生设计源不分发。详见[第三方来源事实](legal/THIRD_PARTY_PROVENANCE.md)。

## 6. 许可与后续

项目自有代码/脚本 MIT，第三方许可详见[第三方声明](../THIRD_PARTY_NOTICES.md)、[来源事实](legal/THIRD_PARTY_PROVENANCE.md)与[许可审计](legal/THIRD_PARTY_LICENSES.md)。本页不更新为修复版已发布；实际新构建、签名、版本资源、附件哈希、全量验收、Release 页改动与历史归档处置由 lead/对应代理实际完成并留证后再写正式发行说明。
