# 当前发布与证据状态（v0.2.0 已发布回填）

> **现状：v0.2.0 修复候选已作为未签名 GitHub Pre-release 公开发行。** 产品源码基线提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8` 已推送到 `main`（此前 5 个修复提交已推送），annotated tag `v0.2.0` 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` 解引用到该提交并已推送。GitHub Release `id=486568183`：<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>，`prerelease=true`、`draft=false`。**发布身份为 unsigned prerelease：Windows 两个 EXE 仍 `NotSigned`，不称正式稳定版、已签名或全部独立验收完成。** 发布后 `main` 先有 `a006af0` 的 docs-only 回填，再有 `4cdbfb1`/`63649b2`/`f318d60` 等 CI 与测试可移植性维护（不改运行时判定或已发布资产；本文件回填提交由 Git 记录）。

## 1. 已发布身份与资产（实际发布事实）

| 对象 | 发布身份 |
|---|---|
| 已发布产品源码基线 / main | `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`（`docs: reconcile evidence and separate historical claims from 0.2.0 candidate`）；此前 5 个修复提交 `2aa7131`、`3e7e73b`、`d59c207`、`e397c12`、`1012499` 已推送。其后 `main` 的 `a006af0` 回填发布文档，`4cdbfb1`/`63649b2`/`f318d60` 提升 CI 与测试在无打包附加依赖、多 Python 平台的兼容性；均不改 tag、附件或已发布运行时，发行物仍以 `caa6932`/`v0.2.0` 为源 |
| Tag `v0.2.0` | annotated tag 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` → 解引用 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`，已推送；不移动旧标签 |
| Release | [v0.2.0](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0)，id `486568183`，Pre-release=`true`，draft=`false` |
| 版本状态 | 源码 `pyproject.toml`、`__init__.py`、安装验证 `__version__`/`METADATA`/CLI 均为 **0.2.0**；Windows 两个 EXE FileVersion `0.2.0.0`、ProductVersion `0.2.0`、ProductName `EPRJ3 Doctor Studio`、Company `eprj3-doctor contributors`，**Authenticode 两 EXE `NotSigned`** |

| Release 资产 | 大小（字节） | SHA256 / API digest |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

- 以上为 GitHub Release 实际资产名/大小/API digest；下载入口以 Release 页面为准。发布后回填文档不改变这些资产、tag 或 digest。
- **旧 `competition-rc1` Release `id=485689953`**：旧 tag `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，旧 tag/附件原样保留未撤；发布负责人已 PATCH 其正文，加入「历史预发行/已知缺陷/由 v0.2.0 替代」声明并保留原正文。旧附件仅作历史追溯，不再作为修复版推荐。

## 2. 实际验证证据（发布前后）

- **最终本地全量 `python scripts/verify.py --all`**：审核工作区日志 `run/final-verify-all.log`（发布后 `4cdbfb1` 上重跑）仍为离线 discovered **867** / passed **865** / failed **0** / errors **0** / inconclusive **0** / skipped **2**（symlink 平台跳过），`Offline verification: PASS`；fixtures 全 PASS；证据段 PASS：`[ARCHIVED] Evidence integrity — checksums + archive reconciliation + compat matrix coverage/rows verified`。官方 validator integration 因本机缺 `validate-source.js` 为 **SKIP**，live EDA/模型调用未执行。此数来自本地验证；发布后的文档/CI 可移植性提交未改产品运行时，也不扩大为所有托管平台已验证。
- **Windows 洁净 HEAD 重建与包校验（安全/打包代理实际结果）**：从 `head=caa6932…` 洁净重建，`_build_info.json` 记录 `dirty=false`、`dirty_files=0`、`core=0.2.0`、`tag=release-0.2.0`、`input_fingerprint=83dc25853fae0736dafaf12da2d3b583b5b36d6a0ad2121f9e4e7ddcf7832991`；两 EXE 文件版本/产品版本/产品名/公司匹配上述 0.2.0，`Get-AuthenticodeSignature` 两 EXE **NotSigned**。包内 **1230 文件哈希/输入清单校验通过**；ZIP 只包含当前 `CANDIDATE` 文本，不含历史 `PRE-INTEGRATION` 残留。Windows ZIP 实际 Release digest 见上表。
- **wheel 隔离 venv 实测（发布负责人/安全代理结果）**：`__version__`、METADATA、CLI `--version` 均 0.2.0；恶意 `Host` → **403**、跨 `Origin` → **403**、无 `Origin` 的 `text/plain` → **415**、正常同源 JSON 保存 → **200**；启用 W001 出现新 finding 时得 `FAIL/new_findings`，依赖规则被禁用时得 `INCONCLUSIVE/relied_rule_disabled`。wheel 实际 Release digest 见上表。
- **托管 GitHub Actions（维护线）**：提交 `f318d60` 的 CI 运行 [`50088557427`](https://github.com/naixi000777/eprj3-doctor/actions/runs/50088557427) 已 `completed/success`；`ubuntu-latest` Python 3.10/3.11/3.12、`windows-latest` Python 3.11、`extension-verification` 与 `upstream-compatibility` 全部成功。该运行验证的是维护线在托管 runner 上的离线/集成/fixture/证据与扩展门禁；仍不等同 live EDA 客户端、模型重测或 Windows 干净 VM 人工验收。
- 以上为实际本地/构建验证汇总；本页文档回填不把它们扩大为「全部独立验收/全部平台完成」。

## 3. 扩展、模型与 Project REAL 的证据等级

- **EDA 扩展 v0.3.2 已随 v0.2.0 Release 发布**：GitHub API 实际发布附件 `eprj3-doctor_v0.3.2.eext` 为 69,382 B，**发布附件 SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**（由发布时上传的本地候选构建；旧本地 `f0fa…` 文件后来被覆盖，不改变已上传附件）。扩展代理随后在洁净 HEAD `caa6932` 执行 `npm.cmd ci` exit0 并重跑 `npm.cmd run verify` exit0：legacy 22/22、fix-menu 26/26（artifact `dist/index.js` SHA256 `b52a2d297f4fb6d9b99ef959a8655ef534461f39ba0074d134b58698c286e7f0`）、Chrome iframe 18/18（artifact `iframe/doctor.html` SHA256 `db522de7c1d02378cd2d6a53d4dcb99cd9473228ace7c32faf28aba01dfab6d9`）、mutation 4/4（FIX-21 变体 21/26 exit1、FIX-20 变体 14/18 exit1）、lint exit0、根契约 unittest 6/6。**洁净重建的本地 ignored 包仍 69,382 B，但 JSZip 写入当前时间戳使 ZIP 字节非确定性，新 SHA256 为 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`；这是本地新字节，不是已上传附件哈希，也不把当前本地文件仍写 `f0fa…`。** 两次构建同源码同内容：ZIP 16 文件条目（另 6 目录项），含根 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt`（10,882 B，上游原字节，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`）；`package.json`/`extension.json`/`package-lock.json` 根版本均 0.3.2；`build/utils.ts`（2,907 B，`0af2c307…05d43f`）与 `build/packaged.ts`（2,059 B，`23db5356…8df3ec`）相对上游修改且含文件头声明。扩展代理报告 `npm run verify` legacy22/22、menu26/26、browser18/18 Chrome、mutation4/4、key lint exit0、根 unittest6/6。**真实嘉立创 EDA 客户端对 v0.3.2 的新包复验尚未执行**；旧 v0.3.1 历史 V4.1.123 记录不能直接当作 v0.3.2 实测；扩展广场上架未由本表声称。旧 v0.3.1 历史包未内嵌全文，不改称已内嵌。
- **模型兼容性**：仍是作者经第三方渠道调用后整理的 CC1 加工诊断案例（4 输入、渠道返回 7 个模型 ID、28 份加工回答；作者记录 27 份符合作者判据、6 个模型 ID 归档 4/4、MiniMax 3/4，M2 有可机械复核的对象 ID 抄写异常）。原始 HTTP 请求/响应与渠道签名未公开，型号为渠道返回名，非官方认证；**0.2.0 发布前/后均未重测模型兼容性**，旧案例不构成 v0.2.0 兼容性认证。历史 RC2 机器清单旧冻结源码锚为 `c287c768936e2ba87a3ec150c8842e5104a4fb48`，当前归档混合口径见[证据对账](../evidence/RECONCILIATION.md)，详见[CC1 案例归档](cc1-matrix/README.md)。
- **Project REAL**：仍是内部研究展示，不可全量复现。冻结规格/基线、十份交付副本、原始 runs/workspaces、官方原始回执未公开；历史 RC3 首轮 65/15/5、十次机器均 FAIL 属内部研究摘要；作者内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 来自内部 summary，**正式最终 JSON 待产出**，既非独立最终验收，也非 v0.2.0 发布验收。T03/T06 只按公开加工审计引文强度：T06 较完整披露旧绑定/PARTTYPE 与 R13 共享风险；T03 第 47 行仅较弱披露旧 `DeviceName` 链接残留，未显式点名 Protel2 PARTTYPE 后果且完成声明仍 success，原始报告未公开；不写二者同等充分披露，也不据此断言隐瞒。三个仓库 fixture 最小案例可独立复跑，与 REAL 十次实验分开。
- **FIX40 视频简介未改**：历史 B 站视频仍按原发布素材保留；视频简介中的旧口径/旧版说明未随 v0.2.0 回填修改，不把视频当作 v0.2.0 已签名或全部验收/模型重测证据。本仓库未执行平台视频简介编辑。

## 4. 许可与仍开放事项

- `typec-breath-led` NOTICE 已统一为作者仓库 `https://github.com/linxi27667/agent-eda-flow`（MIT，Jeason Liu，revision `fb441236815e7c0d1c26ed79307064250c25a8cc`）。
- easyeda 示例 fixture：实际 `easyeda/easyeda-eprj3-format` @ `211ebee8cb269a7c7b05950e4f9f1d443b293859`，12/13 原字节一致、一处修改已披露；该 revision 无 LICENSE，**许可待权利方确认**，旧稿误套 MIT 已更正；已加 fixture NOTICE，不称已清偿。项目自研脚本 MIT 不改变第三方示例权利状态。
- Apache-2.0 扩展模板：初始化清单锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`（清单原字节一致），本地修改声明与 v0.3.2 已发布包内嵌原文事实见 §3 及[来源核对](legal/THIRD_PARTY_PROVENANCE.md)。这是模板许可传递的仓库事实，不等于其他许可全部确认。
- **历史旗舰 PNG 未清偿**：`rc3` 标签仍保有 14 张未明确许可的 `docs/rc3/evidence/flagship-*.png`/`m3-flagship-*.png`，Git 历史保留；旧 rc3 归档/分发风险未清除。当前 v0.2.0 源码与发布 ZIP 未包含这些曾移除图，但本次未撤回 rc3 旧归档、未重写历史；不称「已清偿/已从所有归档清除」。
- P01/P03 等强互惠设计源继续不随包分发；精确法律边界由发布方/法务确认，不作法务全部放行声明。

## 5. 发布后状态与仍未完成项

- **已完成**：v0.2.0 源码提交/tag/main 推送；GitHub unsigned Pre-release 与 5 个实际资产发布；洁净 HEAD Windows 重建/版本资源/包完整性；wheel 隔离安装与安全语义实测；旧 Release 正文已加替代/缺陷声明且旧 tag/资产未动；发布后 docs-only 回填及 CI 无打包附加依赖环境可移植性修正均不改变已发布资产；本地在无 site-packages 的 `-S` 模拟下打包回归 22 项通过（1 项按依赖跳过）；维护线 `f318d60` 的托管 CI 六 job 全部成功。
- **未完成/不得扩大宣称**：真实 EDA 客户端 v0.3.2 复验未执行；未做独立干净 Windows 虚拟机最终验收；未做 0.2.0 模型兼容性重测；Project REAL 正式最终 JSON 待产出；easyeda 示例许可与历史旗舰 PNG 仍未闭合；FIX40 视频简介未改；Windows 主程序/CLI 仍未签名（`NotSigned`），不作有效签名/稳定正式版宣称。离线与归档证据通过、安装/安全回归通过均不等同「全部验收/独立验收完成」。
- 本页为当前状态唯一口径；历史 CC1 686/643 等只属旧冻结项目方记录，保留在各历史页，不与 v0.2.0 本轮 867/865/2 skip 或发布资产混算。
