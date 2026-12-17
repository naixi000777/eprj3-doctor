# EPRJ3 Doctor Studio — CC1 历史验收记录（冻结快照，不是当前版本）

#嘉立创EDA AI生态热身赛

> **历史归档说明（v0.2.2 已发布；v0.2.1 为历史已发布口径）：** 本页只保存 CC1 项目方在冻结时点的验收记录，不是本仓库独立复现或对后续版本的独立认证。**v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>；两EXE实测NotSigned/timestamped=false，签名不作为目标/成果），见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.2 公开说明](../../RELEASE_NOTES.md)。发布源本地全量 exit0（离线1093/1088/skip5、official3/3、合计1096/1091/5；12 fixtures、证据238、provenance1116/unresolved0），独立干净克隆1093/1086/skip7、official3/3；发布源 run `50111087730` 8/8成功。历史 v0.2.1（1001/999/2、旧树11目录/265文件等遗留）与 v0.2.0 仅历史不追改。当前 v0.2.2 树许可台账1116扫描/unresolved=0、12 MIT approved roots、5 first-party，旧292/52不复当前树，最终发行物 provenance全PASS；隐私7/7、238/27；旧 tags/附件/Git历史/旧样例风险/rc3 14张PNG未撤回、不称旧历史清偿。模型全版本未重测、真实EDA客户端/干净VM/FIX40等未完成；可选BOM归一未实施；下文旧数字不用于后续版本宣称。
> 历史版本：`competition-candidate-1`（CC1），GitHub Pre-release **`competition-rc1`**；提交 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；状态记录时间 2026-12-17，本次整改未重跑。
> 历史验收对象：冻结源码快照 `competition-candidate-1-source-no-git.zip`（1281 文件，SHA256 `2ba4ba5d3a92ce2a42b9d3a29aa5ce850347c1e291876093fcf3d1f5f28759a5`）与 `competition-rc1` 历史附件。以下绝对通过数为项目方记录，完整独立验收原件未随仓库公开。

## A. 比赛要求与交付目标

| 编号 | 目标 | 状态 | 验收依据 |
|---|---|---|---|
| A1 | 真实、连续的公开开发历史 | 已完成 | 公开仓库保留 RC1 → RC2 → RC3 → CC1 及其后文档、CI 维护的追加提交；未重写历史。[GitHub commits](https://github.com/naixi000777/eprj3-doctor/commits/main) |
| A2 | 中文 README | 已完成 | 根 [README](../../../README.md)：产品价值、下载、三案例、证据、局限、参赛话题与许可。 |
| A3 | 目标验收表 | 已完成 | 本文件。 |
| A4 | 至少 3 个可运行案例 | 已验证 | R1 采购身份三方冲突、J1 连接器位移、AI 假修复拦截；命令与预期见 [快速开始](../quickstart/QUICKSTART.md)。 |
| A5 | 安装、运行、预期结果 | 已验证 | wheel 在全新 venv 离线安装、仓库外 CLI 已验证；源码安装依赖与离线边界已写明。 |
| A6 | 真实功能演示视频 | 已完成并公开 | 正式主视频 V2.1（约 3 分 57 秒、7106 帧）已在 [B 站发布](https://www.bilibili.com/video/BV1BFmozxEVS/)；社区短片 V2.1 已制作并锁定。视频保留受控案例说明与 AI 主动披露口径，不把受控构造说成实物装配失败。 |
| A7 | 已知限制 | 已披露 | 根 README 的[已知局限](../../../README.md#已知局限)、本表 D 节与[扩展已知限制](../extension/KNOWN_LIMITATIONS.md)。 |
| A8 | 统一参赛话题 | 已保留 | 根 README 顶部与底部、B 站正式视频话题均已保留 `#嘉立创EDA AI生态热身赛`。 |
| A9 | 第三方许可与署名（CC1 时点） | 当轮部分更正；v0.2.2 已另行发布整改 | [许可审计](../../legal/THIRD_PARTY_LICENSES.md)/[来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)：CC1 时旧 easyeda 示例无明确许可；v0.2.1 当时仅删独立目录并新增 mit-example，旧树残余11目录/265文件未清（历史）；v0.2.2 已发布并按机器台账原创性再派生/迁移（当前树1116扫描/unresolved=0、12 MIT approved roots、5 first-party；旧292/52不复当前树；最终发行物 wheel37/sdist115/source1116/eext16/Win1223/解包1223全PASS）。旧权利方未确认、旧tags/附件/Git历史旧风险未撤回、不称旧历史清偿、非法律意见。旧扩展未内嵌Apache；rc3标签/旧归档仍存14张无明确许可旗舰PNG未清偿；P01/P03设计源不分发。 |
| A10 | 正式对外发行 | GitHub 预发行已完成 | [`competition-rc1` Pre-release](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)，7 份发行附件加 `SHA256SUMS.txt`。扩展广场审核与赛事申报属于外部流程，状态以对应平台为准，本表不将其写成已上架或已提交。 |

## B. 产品能力与独立验收结果

| 编号 | 能力/检查 | 状态 | 实际证据 |
|---|---|---|---|
| B1 | 统一候选源码身份 | 已验证 | 冻结快照 1281 文件；独立验收重算产品源码指纹 `bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`、构建输入指纹 `a9caa5e7e7b842b4cc8ca0502c68eabe923bbf953631c4a9efc4531d3978ece1`、样例指纹 `53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498`，与交付一致。 |
| B2 | 独立测试总结果 | 已验证 | 683 项离线 + 3 项官方格式集成 = **686 项，685 通过，1 平台跳过，0 失败，0 错误**（2026-12-17，Windows、Python 3.11.9）。GitHub Actions 的 Ubuntu 3.10/3.11/3.12、Windows 3.11 与 upstream-compatibility 五个作业均成功；各 runner 为 686 项、681 通过、5 项环境相关跳过。 |
| B3 | 核心确定性验收 | 已验证 | 五态判定、18 种设计断言、退出码 0/1/2/3；核心测试体系 643 项（640 离线 + 3 集成）独立复验 642 通过 / 1 平台跳过 / 0 失败。 |
| B4 | 完整信任锚与假修复拦截 | 已验证 | v2 基线 `full_semantic_sha256` 外部绑定；替换/删除/重算/降级/错板/跨板删件等反例均按预期阻断；篡改基线返回 ERROR 退出码 2。 |
| B5 | 三案例实际行为 | 已验证 | 案例① 为人工受控改版：D 变体 7/7 PASS、control FAIL；案例② 为受控最小演示：T001 FAIL 且 T002 PASS；案例③ 删 R4 FAIL；完整外部锚下基线篡改 ERROR 是单独受控测试，不是 Windows 内置假修复三反例。 |
| B6 | Python wheel | 已验证并随 Release 提供 | `eprj3_doctor-0.1.0-py3-none-any.whl`，SHA256 `074c8311768e84a4d793db65c1a3411465fa4de1912ec8ef168e98954c762b3f`；独立验收在全新 venv 离线安装、`pip check` 通过、仓库外导入位置与 Studio 静态资源核验通过。 |
| B7 | CLI | 已验证 | 体检、基线、规格、验收、回归、Studio 与 MCP 命令实测；错误路径、缺工程、坏 JSON 给中文提示，退出码 1；不会输出假 PASS。 |
| B8 | MCP | 已验证 | 13 个只读工具；真实 stdio 会话绑定正常 PASS、错误绑定 ERROR；`structuredContent` 与 `outputSchema` 协议 2024-11-05 / 2025-03-26 / 2025-06-18。 |
| B9 | Studio 本地工作台 | 已验证（本机 WebView2） | 仅监听 `127.0.0.1`；打开工程、三内置案例、双画布、失败定位、约束锁定、HTML/JSON 导出、并发实例、正常退出、端口释放；独立验收用真实 WebView2 DOM 与 CLI 对照。 |
| B10 | Windows 便携版 ZIP | 已验证并随 Release 提供 | `EPRJ3-Doctor-Studio-Windows-x64.zip`，SHA256 `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260`，1230 项内容哈希全过；74 项本机回归 0 失败；独立验收核对内置八视图、四外部工程 CLI 对照、双实例八份并发报告与退出。干净 Windows 虚拟机未复验。 |
| B11 | 嘉立创 EDA 扩展 | 已验证并随 Release 提供 | `eprj3-doctor_v0.3.1.eext`，SHA256 `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39`；真实客户端 V4.1.123 验证 R1 物料冲突与定位回读。独立重建按源码形态区分：发行源码 ZIP 原始字节重建 **14/14 entry 内容字节一致**；Git LF 检出树重建 **9/14 entry 字节一致**，另 5 个仅 CRLF→LF 差异，规范化后内容一致。比较的是逐 entry 内容哈希，不是 ZIP 容器哈希；独立验收未重新安装扩展。 |
| B12 | Project REAL 证据包（V2.1 历史） | 内部研究展示，非全量可复现 | 旧包 `Project-REAL-Evidence-v2.1.zip` 哈希 `ae381b50…11137` 是历史附件身份；作者加工报告/结果内部自洽，原始规格、交付、runs、官方回执未公开，不能据此给第三方独立验证满分；文件级非实物。 |
| B13 | REAL 新核心复跑 | 内部研究记录，非最终验收 | 原核心首轮 65/15/5 是 V2.1 内部研究数字；新核心列 75/8/2、十次 8 FAIL+2 INC 来自内部 `<R3_ACCEPTANCE>/summary.json`，**正式最终 JSON 尚未产出**，且当前 main 核心已再修改。仅列内部对照，不标「已验证」，不作为 CC1 新核心最终独立验收。见 [RELIABILITY_COMPARISON](../evidence/RELIABILITY_COMPARISON.md)。 |
| B14 | 物料快照 | 已验证 | 立创商城公开产品页 C23186 / C23189 / C25804 的事实性参数，含来源 URL、查询时间与内容哈希；判定不联网。 |
| B15 | 无模型 API 也能运行核心 | 已验证 | 核心仅 Python 标准库；三案例与全量离线测试不需要模型 API Key。 |

## C. 状态边界、正式实测与未执行项

| 编号 | 项目 | 状态 | 说明 |
|---|---|---|---|
| C1 | CC1 发行后补充诊断案例 | 作者加工案例，未独立认证 | 渠道返回七个模型 ID，作者记录 28 份加工回答、27 份符合其判据、六个模型 ID 归档 4/4、MiniMax 归档 3/4（M2 把输入 C3 的 ID `878b7700aa00b06f` 写成 `878b7704aa00b06f`，可由机械探针确认）。原始 HTTP 回执/请求头/渠道签名未公开，上游身份未认证；非官方认证，当前修复版未重测，不写「六家全部通过/最新版兼容」。见 [案例归档](../../cc1-matrix/README.md)。 |
| C2 | 干净 Windows 10/11 虚拟机 | 未执行 | 本机最小 PATH 模拟不等于干净系统实证，公开材料不把这一项写成已验证。 |
| C3 | 真实 EDA 客户端重新导入最终扩展 | 未重做 | v0.3.1 已有真实客户端 V4.1.123 验收与独立包/源码重建核验；最终验收轮次未操作用户的 EDA 客户端。 |
| C4 | MCP 外部宿主端到端 | 未全面覆盖 | 已做真实 stdio 协议与工具枚举；具体宿主（Claude Code、DSH 等）的完整 UI 流程未逐一验证。 |
| C5 | Project REAL 全部十组实验第三方复刻 | 不可全量复现 | 公开包是加工报告/结果/索引；冻结规格基线、交付副本、原始 runs/workspaces 与官方原始回执在内部档案。缺这些材料不能重做十次交付或独立核验内部统计，不宣称开箱/全量可复现。 |
| C6 | 实物打样/上电验证 | 未执行 | 文件级静态验收不等于实物电气验证，不对真实产品完成度作超出证据的承诺。 |
| C7 | 正式主视频与赛事申报 | 视频已公开；申报看官网 | V2.1 正式主视频已在 B 站发布；赛事申报由项目负责人在官网操作，仓库不声称已提交。 |
| C8 | 扩展广场与 GitHub Release | v0.2.0 已作为 unsigned Pre-release 发布；旧 CC1 历史 | **v0.2.0 Release id486568183 已发布**（`caa6932…`、tag对象 `ccaf0dc…`）含 wheel/Windows/扩展v0.3.2/源码/SHA256SUMS 实际资产；Windows两EXE NotSigned、未做独立干净VM；扩展已上传且内嵌原文（附件digest `f0fa…1c38`；洁净HEAD本地重建新字节 `4c6a…d49bc` 非上传资产），真实EDA客户端v0.3.2未复验、扩展广场上架未宣称。旧 `competition-rc1` Release id485689953 原tag/附件未动，正文已PATCH替代/缺陷声明；旧v0.3.1包未内嵌。模型未重测、REAL最终JSON待产出、许可/视频简介限制见状态页。 |
| C9 | 扩展审核 SLA | 未知 | 官方未公开确定时长；上架须留复审余量，比赛不强制上架。 |

## D. 已知局限

1. **不是完整官方 DRC**：离线 DFM 只是有限几何范围预检查，不替代投板前官方 DRC 与制造商审查，不保证完整电气正确性，不做完整电路仿真。
2. **格式覆盖有限**：仅支持已验证的专业版 V3 文件夹工程；云端工程、2.x、加密变体与全部 EDA 格式不覆盖。
3. **几何语义有限**：器件外形是焊盘推导包围盒；曲线板框 → INCONCLUSIVE；铺铜、完整引脚级网表映射与层次/多板全部语义未覆盖。
4. **采购权威范围有限**：仅 3 条贴片电阻冻结快照；其余器件「待核实」，不猜测电气参数。
5. **扩展是轻量检查层**：不包含完整 18 种断言与 v2 完整信任锚，未与 Windows 便携版/CLI 完整联动，不替代完整引擎。
6. **基线迁移是保护行为**：旧基线/旧规格采购锁定可能返回 `baseline_migration_required` / `baseline_full_anchor_required`，属于预期未决，不是静默 PASS；需重建 v2 基线或补齐外部完整锚。
7. **历史数字不混用**：RC3 的 537 项测试、RC2/RC3 模型记录均为历史版本材料，且 RC2 归档含原位覆盖的 RC3 重跑与脱敏，具体见[证据对账](../../../evidence/RECONCILIATION.md)；CC1 的 686 项是旧项目方 B2 记录，C1 是作者加工诊断案例而非官方认证或当前修复版兼容。历史 [STATUS.json](../compatibility/STATUS.json) 只是准备快照，不用于当前计分；当前 main 未验收。
8. **展示≠复刻**：Project REAL 展示包不能单独让外部用户复刻全部十组实验；可能复刻的公开子集与限制在[复现说明](../../project-real/REPRODUCE.md)和[许可审计](../../legal/THIRD_PARTY_LICENSES.md)中列出。
9. **未签名**：Windows 二进制未做代码签名，公开分发以 Release 附件 SHA256 和来源说明核验。
10. **许可与历史风险**：P01/P02/P03改版设计源不分发；CC1/v0.2.0/v0.2.1旧easyeda示例及旧派生风险保留于旧tags/附件/Git历史，未由权利方确认、未撤回；v0.2.2已发布，当前树台账/门禁`--all-tree`实测1116扫描/unresolved=0、12 approved MIT roots（原typec、mit-example＋10个由mit-example原创性再派生的新样例，各NOTICE/SPDX/哈希，新字节/新ID，非旧数据改名）＋5 first-party（drc-cases自创合成＋4个原自有最小样例），旧10 board-shaped fixtures 292旧文件、4 docs闭环副本52文件不再当前树（旧v0.2.1旧树11目录/265文件等仅历史未撤回）；最终新发行物provenance全PASS；旧v0.3.1未内嵌Apache；rc3标签/旧归档14张旗舰PNG未清偿/未撤回；非法律意见。可选BOM归一未实施、继续保守拆行。详见[许可审计](../../legal/THIRD_PARTY_LICENSES.md)与[来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)。
11. **Windows 冻结包的构建来源不是洁净标签**：包内 `_internal/_build_info.json` 记录历史 RC3 `0270307…` 基线、`working_tree_dirty=true`（14 个修改文件、2 个未跟踪路径）及实际输入指纹 `9aaaac…`。Release ZIP 的 SHA256 与公布值一致，但该哈希只证明附件完整性；后续发行须从洁净标签重建并更新包内构建元数据。

## E. 复现入口

```bash
python scripts/verify.py --offline
python scripts/verify.py --integration   # 需要 Node.js 与外部 easyeda-format-skill，缺失记 SKIP
python scripts/verify.py --all           # 追加归档证据完整性校验
```

完整独立验收证据与每项检查的结果保存在冻结交付的 `review/` 与 `evidence/` 目录；公开发行附件以 [`competition-rc1` Release](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)及根 README 为准。
