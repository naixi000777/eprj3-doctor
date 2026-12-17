# EDA 扩展许可传递说明（v0.3.2 已随 v0.2.0 发布）

> **状态（v0.3.2 资产由 v0.2.0 发布，并在 v0.2.1 Release 复用）：** 本页记录扩展 **v0.3.2** 的许可传递事实：已作为 v0.2.0 GitHub unsigned Pre-release（Release id `486568183`，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>）资产 `eprj3-doctor_v0.3.2.eext` 上传，69,382 B，**SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**（GitHub API digest）。v0.2.1 已作为 unsigned prerelease 发布（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id `486652121`）；扩展源码 v0.2.0→v0.2.1 diff 为空，v0.2.1 Release 复用同一 `.eext` 资产，不是新构建字节，不扩大为新的真实客户端验证；两产品版本 EXE 实测 `NotSigned`，签名不列为 v0.2.1 目标。历史冻结 v0.3.1 `.eext` 没有内嵌 Apache-2.0 全文，旧 Release 的 companion 不改变旧包事实；旧 `competition-rc1` Release id `485689953` 的 tag/附件未撤，正文已加历史预发行/缺陷/由 v0.2.0 替代声明并保留原正文。工程说明不是法律意见；模板许可内嵌事实不等于其他许可/法务全部确认。

## 1. 已核来源事实

- 上游模板 `https://github.com/easyeda/easyeda-api-sdk`，`package.json` 版本 `1.6.32`、`license: Apache-2.0`、作者 `JLCEDA <support@lceda.cn>`；审计时 HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。
- **初始化清单锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`**：`extensions/lceda/.sdk-manifest.json`（641 B）与该提交的 `.sdk-manifest.json` 原字节一致（`version=1.6.32`、`generatedAt=2026-12-08T09:32:53.466Z`、六框架文件哈希）；旧稿「精确 commit 未记录」已由实际比对更正。清单锚不等同整个扩展来自该单一提交。
- `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt` 与上游 LICENSE 原文逐字节一致：10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`；旧稿 `4fc23796…` 不实已更正。所查上游 HEAD 无 NOTICE，只覆盖审计 revision。
- 相对上游框架基线，最终修改两文件，均含显著文件头 `Modified by EPRJ3 Doctor contributors` 声明：`build/utils.ts` 上游 2,449 B / `2b6a3b52…76beb7` → 先前仅行内 ensureDirSync 2,620 B / `ecb07640…37754b` → **最终 2,907 B / `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`**；`build/packaged.ts` 上游 1,280 B / `c28f6dd4…7d27ce` → **最终 2,059 B / `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`**（新增打包前必需许可/声明校验）。其余 `build/`+`config/` 10 文件与上游 HEAD 字节一致；详见[来源事实](THIRD_PARTY_PROVENANCE.md)。

## 2. v0.3.2 已发布包与洁净重建（两个哈希区分）

| 项目 | 实测/发布事实 |
|---|---|
| 已上传 Release 资产 | `eprj3-doctor_v0.3.2.eext`，69,382 B，**发布 SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**（GitHub API digest；发布时上传构建） |
| 洁净 HEAD 本地重建 | 扩展代理在 `caa6932…` 跑 `npm.cmd ci` exit0、`npm.cmd run verify` exit0；重建覆盖本地 ignored 文件，新 `.eext` 仍69,382 B，因 JSZip 写当前时间戳 ZIP 字节非确定，**本地新 SHA256 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`**；不是已上传附件哈希，本地当前文件也不再是 `f0fa…` |
| ZIP 结构/许可原文 | 16 文件条目+6 目录项；根 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt`；旧错误路径 `licenses/Apache-2.0-easyeda-api-sdk.txt` 不在包内。Apache 原文 10,882 B，SHA256 `4822eb00…622e4`，与 canonical/上游原字节一致 |
| 根声明/包内内容哈希 | `LICENSE` 1,475 B `d3c70bb837972c62c6ed7c00a8951401ffd271b6bf7e0c644ebf60cc61f961f6`；`THIRD_PARTY_NOTICES.md` 2,261 B `fe2b62a7be41a8aed6d917a1edb77eaf7ab320e9af18a0fa0d7cc1b0a46c4ee1`；`dist/index.js` `b52a2d29…c286e7f0`、`iframe/doctor.html` `db522de7…ab6d9`；重建前后条目哈希/工作树一致，仅 ZIP 容器时间戳字节变化 |
| 版本 | `package.json`、`extension.json`、`package-lock.json` 根版本均 0.3.2 |
| 扩展代理回归报告（文档代理未重跑） | 洁净 HEAD `npm.cmd run verify` exit0：legacy 22/22、fix-menu 26/26、Chrome iframe 18/18、mutation 4/4（FIX-21 变体 21/26 exit1、FIX-20 变体 14/18 exit1）、lint exit0、根契约 unittest 6/6 |
| 仍未完成/边界 | **真实嘉立创 EDA 客户端对 v0.3.2 未复验**（旧 v0.3.1 V4.1.123 历史记录不自动套给新包）；扩展广场上架未由本仓库/文档代理宣称；其他许可/法务开放项不因本次包内嵌而全部确认；旧 v0.3.1 不改称内嵌 |

## 3. 分发边界

- v0.3.2 已随 v0.2.0 unsigned Pre-release 实际提供，并在已发布的 v0.2.1 unsigned Pre-release 中复用同一资产，下载以 [v0.2.1 Release 页面](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1)与 API digest 为准；v0.2.0 发布时回填和随后 CI/测试/打包维护未改上传资产（维护无运行时变化、含 CI/测试/打包，不只是 docs-only）。v0.2.1 复用原因与资产摘要见[发布状态](../RELEASE_STATUS.md)；不复称新构建，不覆盖已上传资产身份。
- 旧 v0.3.1 历史附件保留未撤，旧 Release 正文已有替代/缺陷声明；旧 companion 只属历史发布补救。
- 历史 rc3 旗舰 PNG 未清偿仍开放；旧 easyeda 示例在 v0.2.0 发布时许可待确认，v0.2.1 已删除旧独立目录并新增明确 MIT 派生 `mit-example`，但专项审计仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与无明确许可旧例逐字节相同且无 NOTICE，残余许可风险发布后仍未清偿、待权利方确认/重派生；旧权利方未确认、历史附件/Git 历史未清除（见[来源事实](THIRD_PARTY_PROVENANCE.md) §2.2）。详见[发布与证据状态](../RELEASE_STATUS.md)与[许可审计](THIRD_PARTY_LICENSES.md)。
