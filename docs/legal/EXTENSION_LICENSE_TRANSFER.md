# EDA 扩展许可传递说明（历史 v0.3.1 与本地候选 v0.3.2）

> **状态（extension-fixes 完成后同步）：** 历史冻结 `eprj3-doctor_v0.3.1.eext`（SHA256 `762a535fdf5627d1ee16184504091306c66eff1f6874424873af91b299165f39`）没有内嵌 Apache-2.0 全文，旧 Release 的独立许可 companion 不改变旧包事实。新候选 **v0.3.2** 已由 extension-fixes 在本地构建、lead 确认版本，已将完整原文与声明放进包内；**仍是待发布候选：未上传 Release/扩展广场、未在真实 EDA 客户端复验**。工程说明不是法律意见。

## 1. 已核事实

- 上游模板 `https://github.com/easyeda/easyeda-api-sdk`，`package.json` 版本 `1.6.32`、`license: Apache-2.0`、作者 `JLCEDA <support@lceda.cn>`；审计时 HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。
- **初始化清单锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`**：`extensions/lceda/.sdk-manifest.json`（641 B）与该提交的 `.sdk-manifest.json` 原字节一致（`version=1.6.32`、`generatedAt=2026-12-08T09:32:53.466Z`、六个框架文件哈希）；旧稿「精确 commit 未记录」已由实际比对更正。清单锚不等同整个扩展来自该单一提交。
- `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt` 与上游 LICENSE 原文逐字节一致：10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`；旧稿 `4fc23796…` 不实已更正。上游所查 HEAD 无 NOTICE，只覆盖审计 revision。
- 相对上游框架基线，最终修改为两文件，均有显著文件头 `Modified by EPRJ3 Doctor contributors` 声明：
  - `build/utils.ts`：上游 2,449 B / SHA256 `2b6a3b52b0b2b0381fac0b9b68ce00ff05643753c76c4a157304b3009e76beb7` → 先前仅行内 `ensureDirSync` 修复 2,620 B / `ecb07640…7754b` → **最终 2,907 B / `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`**（顶部声明保留目录确保功能）。
  - `build/packaged.ts`：上游 1,280 B / `c28f6dd4c7b777cd8e1bc83edcb640b3903a980cb8476b1961ffd724cf7d27ce` → **最终 2,059 B / `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`**（顶部声明 + 打包前校验必需许可/声明存在）。
- 其余 `build/`+`config/` 10 文件与上游 HEAD 字节一致；`build/build.ts`、`dev-repack.ts`、`version-utils.ts`、`version.ts` 是较晚上游引入。修改声明与逐项比较见[来源事实](THIRD_PARTY_PROVENANCE.md)。

## 2. v0.3.2 候选包内嵌实测（本地已构建，未发布）

文档代理读盘/解包核对（测试数字另为扩展代理报告）：

| 项目 | 实测 |
|---|---|
| 本地候选 | `extensions/lceda/build/dist/eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| ZIP 结构 | 16 个文件项 + 6 个目录项；根 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt` 均在包内；不存在旧中间路径 `licenses/Apache-2.0-easyeda-api-sdk.txt` |
| 内嵌许可 | `LICENSES/Apache-2.0.txt` 10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`，与仓库 canonical 及上游原文逐字节一致；构建前脚本校验后原字节复制，不改换行 |
| 根声明 | `LICENSE` 1,475 B，SHA256 `d3c70bb837972c62c6ed7c00a8951401ffd271b6bf7e0c644ebf60cc61f961f6`；`THIRD_PARTY_NOTICES.md` 2,261 B，SHA256 `fe2b62a7be41a8aed6d917a1edb77eaf7ab320e9af18a0fa0d7cc1b0a46c4ee1`，写明模板 1.6.32、Apache-2.0、作者、清单 commit、审计范围、许可哈希与两处修改声明 |
| 版本/产物 | `package.json`、`extension.json`、`package-lock.json` 根版本 `0.3.2`；`dist/index.js` 48,591 B SHA256 `b52a2d297f4fb6d9b99ef959a8655ef534461f39ba0074d134b58698c286e7f0`；`iframe/doctor.html` 60,681 B SHA256 `db522de7c1d02378cd2d6a53d4dcb99cd9473228ace7c32faf28aba01dfab6d9`，与工作树对应文件一致 |
| 扩展代理自测（报告值） | 最终 `npm.cmd run verify` 全绿：legacy 22/22、menu 26/26、browser 18/18 Chrome、mutation 4/4，key lint exit 0；根 unittest 6/6。Playwright 缺失场景模拟为条件 skip 1、其余 5 过。文档代理未重跑 npm/浏览器测试 |
| 尚未完成 | 上传/附到 GitHub Release 或扩展广场、由平台实际分发；**真实嘉立创 EDA 客户端复验 v0.3.2 未执行**（旧 v0.3.1 V4.1.123 历史记录不自动覆盖新候选）；是否将候选纳入下一版由 lead 决定并实际发布 |

## 3. 历史 v0.3.1 与外部边界

- 历史冻结 v0.3.1 包字节与旧附件哈希不由本仓库文档更新；旧 Release 的 companion 只属旧分发补救，不使旧包变内嵌，也不能替代新候选已内嵌事实。扩展代理工作区已移除旧中间 0.3.1 产物，不代表 GitHub 旧附件已被撤回；线上旧 Release 是否编辑/撤回由 lead 操作。
- 扩展广场审核、上架、是否支持附加附件以平台实际为准；本仓库未代上传或联系平台。新候选源码/构建需在干净提交后按版本化流程重建、复验和登记实际附件哈希，发布前不将本地哈希写成已发布附件值。
