# 第三方来源可核事实与整改接口（FIX-25）

> 工程合规核对，不是法律意见；不替代权利方确认或律师意见。本页记录 2026-12-17 的核对与 v0.2.1 许可处置结果。**v0.2.1 已作为 unsigned prerelease 发布**（提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`）；两 EXE 实测 `NotSigned`，签名不列为目标。状态分为「事实已核」「仓库文本已补」「当前发布树替换已落地，但仍有残余未清偿」「外部动作未执行」「权利仍待确认」，不得混写；v0.2.0/v0.2.1 已发布资产不因本页改写。

## 1. `typec-breath-led`：已统一作者来源

- 来源：`https://github.com/linxi27667/agent-eda-flow`，子目录 `examples/case1-555-typec-breath-led/board_eprj3`；作者 Jeason Liu（linxi27667）；固定 revision `fb441236815e7c0d1c26ed79307064250c25a8cc`；许可是仓库 `LICENSE` 的 MIT（Copyright (c) 2026 Jeason Liu (linxi27667)）。仓库现有 `tests/fixtures/typec-breath-led/NOTICE.md` 已补作者 URL、revision、LICENSE 全文；旧 `easyeda/agent-eda-flow` 不再作为来源名，仅可在「历史更正说明」中解释。仓库内 `docs/real-projects-manifest.json` 和 MIT 原文是同一来源锚；未修改 fixture 工程字节。

## 2. easyeda 示例 fixture：历史许可待确认的定位，与 v0.2.1 以 MIT 样本替换

### 2.1 逐字节比对证据

- 上游仓库：`https://github.com/easyeda/easyeda-eprj3-format`，revision `211ebee8cb269a7c7b05950e4f9f1d443b293859`（2026-10-28 的 `main` HEAD，也是仓库 `docs/real-projects-manifest.json` 的 `official-eprj3-example` 修订）。上游目录 `example/eprj3-example/` 共 13 个文件。
- 历史 v0.2.0 树中 `tests/fixtures/eprj3-example/` 同路径 13 个文件与上述 revision 的对应 blob 逐个比较：**12 个原始字节完全一致**；唯一内容差异为 `sch/Schematic1/schematic1.ecfg`（上游文件名为 `Schematic1.ecfg`）：当时在首行 `DOCHEAD` 内部增加 `"ticket":2`，由 756 字节变为 767 字节；另因大小写将文件名规范为小写。该差异是真实修改，不称原样未改。对应历史 NOTICE 名为 `tests/fixtures/eprj3-example/NOTICE.md`；**v0.2.1 当前树已无该目录/文件及当前工程引用**，仅旧 Git 历史/已发布冻结附件可追溯。
- **旧来源名/许可错误**：旧审计把来源写为 `easyeda-format-skill` 并声称 MIT。实际 `easyeda-format-skill` 的树中无 `eprj3-example` 路径；上述文件实际来自 `easyeda-eprj3-format`。在固定 revision `211ebee…`，后者树中只有 `README.md` 与 `example/**`，**没有 LICENSE、NOTICE 或明确授予 MIT 的文本**。`easyeda-format-skill` 的 MIT 许可不能自动套到另一个仓库的示例工程。仓库仍保留 `docs/legal/licenses/MIT-easyeda-format-skill.txt` 作为那个仓库自身的文本，但不以此声称 fixture 已获 MIT。
- v0.2.0 历史处置只是在当时新增 Notice 并标示「上游固定 revision 未提供 LICENSE，第三方示例再分发许可待权利方确认」，保留 fixture 字节以维持当时测试/冻结一致性；没有取得旧权利方许可，也不称已清偿。

### 2.2 v0.2.1 当前发布版本处置：新增明确 MIT 派生样例，残余未清偿

- **v0.2.1 当前发布树已删除 `tests/fixtures/eprj3-example/` 整个旧目录**（含原 Notice 与 13 个旧工程文件），当前解析/规则/DFM 测试引用改为新 `tests/fixtures/mit-example`；冻结提交 `36d5e0d…` 干净树全量实测见[发布状态](../RELEASE_STATUS.md)（离线 1001/999/2 skip，12 fixtures PASS），不在来源页混写为许可已清偿。
- **新样例来源**：`tests/fixtures/mit-example` 自包含派生自仓库内明确 MIT 的 `tests/fixtures/typec-breath-led`，其上游为作者仓库 `https://github.com/linxi27667/agent-eda-flow`、固定 revision `fb441236815e7c0d1c26ed79307064250c25a8cc`、目录 `examples/case1-555-typec-breath-led/board_eprj3`，MIT License，Copyright (c) 2026 Jeason Liu (linxi27667)。
- **实际修改与哈希**：仅将 `pcb/PCB1.epcb2` 中 10 个元件（J1/R1/D1/U1/R2/R3/C1/C2/R4/D2）可见 `Designator` 丝印 `ATTR` 的 y 统一增加 100 mil（保持 x/内容不变），得到 standard 档 0 findings 的干净对照；其余工程数据与来源 sample 一致，原始 `tests/fixtures/typec-breath-led` 不动。新目录 5 个工程文件 + Notice 的逐文件 SHA256 与 MIT 全文见 [MIT fixture NOTICE](../../tests/fixtures/mit-example/NOTICE.md)；文档代理已从磁盘重算核对 Notice 所列 5 个工程文件与 Notice 本身哈希。该样例不是上游原样副本，不把派生修改写成上游原始状态。
- **残余风险（许可证专项代理实测，发布后仍未清偿）**：删除独立旧目录并增加 `mit-example` 不等于当前发布树许可全部闭合。除已删目录外，当前树仍有 **11 个派生 fixture 目录、265 个文件与旧无明确许可样例逐字节相同，且没有各自 NOTICE**：`good-board`、`dfm-testpoint` 各 13/13；`dfm-annular`、`dfm-clearance`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、`dup-refdes`、`floating-net` 各 12/13；`drc-cases` 12×12=144；`multiboard-scope` 11 个。这些残留须由 lead 另行评估重派生/替换/许可处置，当前不称已清偿或全部风险清零。新 `mit-example` 自身有明确 MIT 来源和修改声明，但不是旧权利方授权，也不表示历史 v0.2.0 附件、旧 Git 对象/历史提交已清除或撤回。历史旗舰 PNG 未清偿事实仍见 §4。

## 3. Apache-2.0 扩展模板：初始化 commit、修改声明与 v0.3.2 候选包内嵌事实

### 3.1 事实锚（实际核对）

- 上游：`https://github.com/easyeda/easyeda-api-sdk`，`package.json` 版本 `1.6.32`，`license: Apache-2.0`，作者 `JLCEDA <support@lceda.cn>`。审计时 `main` HEAD 为 `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。
- **初始化/生成清单的精确提交：`4a474e7299f604e636ec97c11627cd5b69bf64b3`**（2026-12-08T17:32:54+08:00，提交说明 `ci(deps): #100000 update pro-api-types`）。实测本仓库 `extensions/lceda/.sdk-manifest.json` 与该提交的 `.sdk-manifest.json` **原始字节完全一致**（641 字节）：`version=1.6.32`、`generatedAt=2026-12-08T09:32:53.466Z`、`frameworkFiles` 六项哈希全部相同。该时间与提交只差记录上 1 秒，结合清单字节相同可把此提交作为已核实的模板清单初始化锚；不再沿用旧审计「精确 commit 未记录」的说法。它不等同于声称整个 `extensions/lceda` 目录由此单一提交直接拷贝。
- 上游该提交 `LICENSE` 为 Apache-2.0，原始字节 10,882 字节，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`。本仓库 `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt` 与其**逐字节一致**、哈希相同。旧文本 `4fc23796…716` 与实件不符，已更正为上述实测值。仓库另有根 `docs/legal/licenses/Apache-2.0.txt`（11,357 字节、SHA256 `c71d239d…0ab4`），新包应内嵌与上游一致的 `LICENSE-easyeda-api-sdk-Apache-2.0.txt` 全文，不以节选或链接替代。
- 上游 `4a474e…` 树内相关框架文件为 `build/{create.js,dev.ts,manifest.ts,packaged.ts,update.ts,utils.ts}` 与 `config/{esbuild.common.ts,esbuild.prod.ts}`；`build/build.ts`、`dev-repack.ts`、`version-utils.ts`、`version.ts` 是后续上游 `a74bb5…` 才出现的文件。本仓库 `build/`+`config/` 共 12 个文件，最终有 **10 个与上游 `a74bb5…` 字节一致**，**2 个修改：`build/utils.ts`、`build/packaged.ts`**（文档初稿时的「仅 utils 2620 B 行内修复、packaged 与上游一致」是扩展代理后续修改前的历史状态，已过时）。
- **最终修改源码事实（extension-fixes 实施，lead 确认 v0.3.2；本次文档代理核对文件字节/哈希）**：
  - `build/utils.ts`：上游基线 2,449 B、SHA256 `2b6a3b52b0b2b0381fac0b9b68ce00ff05643753c76c4a157304b3009e76beb7`；先前项目行内修复（`fs.ensureDirSync(path.dirname(outputPath));` + 中文注释）为 2,620 B、SHA256 `ecb07640b8d59803ffef608449c5ea698b39062f73b78979e80ecfda2537754b`；**最终 2,907 B、SHA256 `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`**。顶部第 1–4 行新增 `/* Modified by EPRJ3 Doctor contributors ... */` 显著声明，写明衍生自 `easyeda-api-sdk v1.6.32`、模板 commit `4a474e…`、参见 Apache 全文与包内 NOTICE；原 `ensureDirSync` 调用位于约第 82 行。
  - `build/packaged.ts`：上游基线 1,280 B、SHA256 `c28f6dd4c7b777cd8e1bc83edcb640b3903a980cb8476b1961ffd724cf7d27ce`；**最终 2,059 B、SHA256 `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`**。顶部新增 `Modified by EPRJ3 Doctor contributors` 声明；新增 `getPackageFileList` 打包前校验根 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt` 必在包内。两文件均保留 Apache-2.0 许可性质，声明属于 eprj3-doctor contributors 的修改，不冒充上游原文。
- 上游仓在审计时 HEAD 未发现 NOTICE 文件；只证明所查 revision 的范围，不对全部历史作绝对断言。许可全文已随仓库 `docs/legal/licenses/` 提供；**历史冻结 v0.3.1 `.eext` 未改且未内嵌全文**。

### 3.2 v0.3.2 已随 v0.2.0 发布，及洁净 HEAD 本地重建（两个 ZIP 哈希须区分）

适用对象：**v0.3.2 已作为 GitHub Release id `486568183` 的 [`v0.2.0` unsigned Pre-release](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0) 资产发布**。旧 `eprj3-doctor_v0.3.1.eext`（SHA256 `762a535f…5f39`）与旧 `competition-rc1` Release id `485689953` 保持历史冻结；旧 Release tag/附件未撤，其正文已 PATCH 加历史预发行/已知缺陷/由 v0.2.0 替代声明并保留原正文；旧 v0.3.1 包不描述为已内嵌。

证据分三层：发布资产 digest 由 GitHub API 核实并回填；包条目/哈希/本地新字节由文档代理或扩展代理读盘核对；npm/Chrome/unittest 回归数字为扩展代理报告，文档代理未重跑。

1. **已上传发布资产**：`eprj3-doctor_v0.3.2.eext`，69,382 B，**GitHub Release API digest `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**。该 digest 对应发布时上传的本地候选构建；不要误称已上传附件是重建后的 `4c6a…`。ZIP 16 个文件条目 + 6 个目录项；根有 `LICENSE`（1,475 B，SHA256 `d3c70bb837972c62c6ed7c00a8951401ffd271b6bf7e0c644ebf60cc61f961f6`）、`THIRD_PARTY_NOTICES.md`（2,261 B，SHA256 `fe2b62a7be41a8aed6d917a1edb77eaf7ab320e9af18a0fa0d7cc1b0a46c4ee1`）、`LICENSES/Apache-2.0.txt`（10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`，与 canonical 及上游原文逐字节一致）。旧错误路径 `licenses/Apache-2.0-easyeda-api-sdk.txt` 不在包内；`dist/index.js` 48,591 B、`iframe/doctor.html` 60,681 B 与工作树对应文件哈希一致。`scripts/prepare-licenses.mjs` 在构建前校验原文长度/哈希并原字节复制，不改换行。
2. **包内声明**：`THIRD_PARTY_NOTICES.md` 已写明 `easyeda-api-sdk 1.6.32`、Apache-2.0、作者 `JLCEDA <support@lceda.cn>`、初始化 commit `4a474e…`、641 B `.sdk-manifest.json` 同字节锚、仅限审计 HEAD 的无 NOTICE 事实、许可字节/SHA、`build/utils.ts` 与 `build/packaged.ts` 修改及文件头声明；根 `LICENSE` 保留自有 MIT 与第三方归属说明。
3. **版本、洁净 HEAD 重建与回归**：`package.json`、`extension.json`、`package-lock.json` 根版本均为 `0.3.2`。扩展代理在洁净 HEAD `caa6932` 修正 PATH 后执行 `npm.cmd ci` exit0、`npm.cmd run verify` exit0：legacy 22/22、fix-menu 26/26（`dist/index.js` SHA256 `b52a2d297f4fb6d9b99ef959a8655ef534461f39ba0074d134b58698c286e7f0`）、Chrome iframe 18/18（`iframe/doctor.html` SHA256 `db522de7c1d02378cd2d6a53d4dcb99cd9473228ace7c32faf28aba01dfab6d9`）、mutation 4/4（FIX-21 变体 21/26 exit1、FIX-20 变体 14/18 exit1）、lint exit0、根契约 unittest 6/6。**此次重建覆盖了本地 `extensions/lceda/build/dist/` 旧候选（原 `f0fa…` 文件已不在本地），新 ignored `.eext` 仍 69,382 B，但 JSZip 写入当前时间戳使 ZIP 容器哈希非确定性，新 SHA256 为 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`。** 包内 LICENSE/NOTICE/Apache 原文、dist/index.js、iframe 的条目哈希与工作树未变，同源码同内容；`4c6a…` 只代表这次本地重建字节，已上传 Release 附件仍以 API digest `f0fa…1c38` 为准，本地当前文件也不再是 `f0fa…`。
4. **仍未完成/未扩大宣称**：v0.3.2 已在 GitHub Release 作为 v0.2.0 附件提供，并在 v0.2.1 Release 复用同一资产（扩展源码 diff 为空，不是新构建字节），扩展广场上架状态未由本仓库/文档代理宣称；**真实嘉立创 EDA 客户端对 v0.3.2 的复验尚未执行**（旧 v0.3.1 的 V4.1.123 历史验收不能直接套给新包，复用同包也不扩大为新验证）。旧 rc3 历史归档与旧 v0.3.1 附件不作内嵌声明；v0.2.0 发布时回填及随后 CI/测试/打包维护未改已上传资产（维护无运行时变化、不仅是 docs-only）；v0.2.1 实际发布身份/资产见[发布状态](../RELEASE_STATUS.md)，后续若再发布须重新登记真实 hash。许可开放项见 §4，不因模板内嵌事实而视为法务全部确认。

## 4. Project REAL 的 P01/P03 与历史旗舰 PNG

- P01 `gps_tracker`：代码 Apache-2.0、硬件 CERN-OHL-S-2.0、文档 CC-BY-4.0；P03 `esp32s3-usb-devboard`：CERN-OHL-S-2.0。当前策略是**不分发原始/改版硬件设计源、不扩散衍生设计源**，只做来源引用与研究报告；不主张因此已获得权利方确认或法律意见。若未来要分发衍生/对应源，先履行相应许可并留存证据。
- 无明确许可的历史 `prompt-badge-4layer` 布局图：实际执行 `git ls-tree` 核对，当前 `HEAD` 与 `competition-rc1` 树无 `flagship-*.png`/`m3-flagship-*.png`/`studio-flagship*`；但历史 `rc3` 标签仍保有 **14 张**：`docs/rc3/evidence/flagship-01-main-1920.png`、`flagship-02-select-J1.png`、`flagship-03-tests-run.png`、`flagship-04-fail-focus.png`、`flagship-05-dual-compare.png`、`flagship-06-overlay-diff.png`、`flagship-07-zoomed.png`、`flagship-08-spec-json.png`、`flagship-09-main-1440.png`、`flagship-10-main-1366.png`、`m3-flagship-diff-grouped.png`、`m3-flagship-issues-aggregated.png`、`m3-flagship-j1-2mm.png`、`m3-flagship-run-fail.png`。提交 `6e9be39` 的相对删除清单可重算。
- 因此状态为：**未清偿**。当前发布版本/CC1 树已移除；rc3 历史树、Git 对象/历史 commit 与可能的旧归档分发仍含该批图，Git 历史保留这些对象。本次文档代理不修改历史、不删除 Git 对象、不操作线上 rc3 Release；旧 Release 未撤回、旧附件未删除，是否撤回由 lead 决策并实际执行。结论不是「已清偿」「已关闭」「已从所有历史清除」；若需彻底清零，只能由权利方确认许可或由发布负责人制定历史归档替换/撤回方案并核验外部分发点。
