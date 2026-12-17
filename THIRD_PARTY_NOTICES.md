# 第三方来源与许可声明

> 原则：不把未经确认许可的完整第三方工程 vendor 进仓库；随仓库再分发项逐一保留署名/来源/修订。工程合规记录不是法律意见；本页的整改事实与待决项以[当前状态](docs/RELEASE_STATUS.md)及[第三方来源可核事实](docs/legal/THIRD_PARTY_PROVENANCE.md)为准，不把「已移除当前独立旧目录」「已提供许可文本」写成「已取得许可/已清偿」。

## 随仓库再分发或嵌入的第三方材料

### tests/fixtures/typec-breath-led（typec_555_breath_led）
- 来源：作者仓库 `linxi27667/agent-eda-flow`，子目录 `examples/case1-555-typec-breath-led/board_eprj3`；旧记录的组织名 `easyeda/agent-eda-flow` 是笔误，不是署名来源。
- URL：https://github.com/linxi27667/agent-eda-flow
- 固定 revision：`fb441236815e7c0d1c26ed79307064250c25a8cc`。
- 许可：MIT License，Copyright (c) 2026 Jeason Liu (linxi27667)；许可全文与来源更正在 [fixture NOTICE](tests/fixtures/typec-breath-led/NOTICE.md)。
- 用途：自包含测试 fixture；A/B/C/D 等变体由项目脚本在临时目录派生，不另行 vendor 原始工程副本。

### tests/fixtures/mit-example（v0.2.1 已发布版本的明确 MIT 派生测试样例）
- 来源：`linxi27667/agent-eda-flow`（作者 Jeason Liu / linxi27667），固定 revision `fb441236815e7c0d1c26ed79307064250c25a8cc`，原目录 `examples/case1-555-typec-breath-led/board_eprj3`；仓库直接来源为 `tests/fixtures/typec-breath-led`，其许可为 MIT（Copyright (c) 2026 Jeason Liu (linxi27667)）。
- 派生修改：`tests/fixtures/mit-example` 是自包含规则/解析器回归样例，不是上游原样副本。仅将 `pcb/PCB1.epcb2` 中 10 个器件（J1/R1/D1/U1/R2/R3/C1/C2/R4/D2）可见 `Designator` 丝印 `ATTR` 的 y 统一增加 100 mil，得到标准档 0 findings 对照；其余设计数据未改，原 `tests/fixtures/typec-breath-led` 不动。逐文件 SHA256 与 MIT 全文见 [MIT fixture NOTICE](tests/fixtures/mit-example/NOTICE.md)。
- **v0.2.1 当前树已移除旧 `tests/fixtures/eprj3-example` 独立目录，但仍有未清偿的同源派生残留。** 旧样例来自 `easyeda/easyeda-eprj3-format @ 211ebee8cb269a7c7b05950e4f9f1d443b293859`，该 revision 无 LICENSE，v0.2.0 发布时列为许可待确认；此前误套 `easyeda-format-skill` MIT 的来源/授权错误仍保留在[来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md)作历史更正。许可证专项代理实测：除已删旧目录外，当前树仍有 **11 个派生 fixture 目录、265 个文件与旧无明确许可样例逐字节相同，且无各自 NOTICE**（`good-board`、`dfm-testpoint` 各 13/13；`dfm-annular`、`dfm-clearance`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、`dup-refdes`、`floating-net` 各 12/13；`drc-cases` 12×12=144；`multiboard-scope` 11 个）。这些残留的许可风险在 v0.2.1 发布后**仍未清偿、待权利方确认/重派生**，不因新增 MIT `mit-example` 或删除独立旧目录而清零；v0.2.0 已发布附件及其 Git 历史也按原样保留，未撤回、未重写历史。项目自有脚本与测试逻辑仍为 MIT。

## 不随仓库再分发（仅来源引用、可选外部验证）

| 工程 | 来源 URL / revision | 上游许可声明事实 | 本仓库用途 |
|---|---|---|---|
| prompt-badge-4layer | https://github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai @ `84560a0`，`board/rev3-4layer` | 所查版本未附 LICENSE；不推定可再分发 | 可选真实工程测试（skipUnless 外部源）；不 vendor 工程/衍生设计源 |
| STM32Ruler | https://github.com/klxf/STM32Ruler_Demo.eprj3 @ `b8485fc` | 未声明 | 可选外部工程测试 |
| RealPassKeyBand | https://github.com/dfsmhfj/RealPassKeyBand @ `a60aec0` | 未声明 | 可选外部工程测试 |
| Project REAL P01 gps_tracker | https://github.com/Enter-tainer/gps_tracker @ `ab73904df9de961bf2963dcf2d2b9489acdc19c8` | 代码 Apache-2.0；硬件 CERN-OHL-S-2.0；文档 CC-BY-4.0 | 只引用研究报告/来源；不分发原始或改版设计源 |
| Project REAL P02 STM32-Little-Key | https://github.com/LongGuann/STM32-Little-Key @ `eecb407d47591a75d856db35274e533f29a9d026` | MIT，Copyright (c) 2025-2026 LongGuann | 只展示报告；当前不分发设计源 |
| Project REAL P03 esp32s3-usb-devboard | https://github.com/11cookies11/esp32s3-usb-devboard @ `9b6cda28db622729026245b0ae54e2d63ee63d5d` | CERN-OHL-S-2.0（强互惠） | 只展示报告；不分发衍生设计源，未来分发须先履行对应源义务 |

- 完整来源/获取方式见 [docs/real-projects-manifest.json](docs/real-projects-manifest.json)；外部源缺失时测试 skip，不计 PASS。
- **历史旗舰 PNG（未清偿）**：当前 `main` 与 `competition-rc1` 树无对应图，但 `rc3` 标签仍有 14 张未声明许可的 `prompt-badge-4layer` 布局截图，Git 历史仍保留。未删除历史、未撤回旧 Release；不得称已从所有历史/分发清除。逐文件列表见[第三方来源可核事实](docs/legal/THIRD_PARTY_PROVENANCE.md)。

## EDA 扩展模板（Apache-2.0）

- 来源：https://github.com/easyeda/easyeda-api-sdk ，package.json `1.6.32`，Apache-2.0，作者 JLCEDA/EasyEDA。
- 初始化清单锚：`4a474e7299f604e636ec97c11627cd5b69bf64b3`；本仓库 `extensions/lceda/.sdk-manifest.json` 与该提交的清单逐字节一致（版本、生成时间、六个框架文件哈希）。审计时上游 HEAD 为 `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。
- 许可全文：随仓库提供 `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`（10,882 字节，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`，与上游该提交逐字节一致）；旧记录的 `4fc23796…` 不实，已更正。所查上游 HEAD 未发现 NOTICE。
- 修改声明（最终 v0.3.2 候选）：本地 `build/`+`config/` 12 个文件中 10 个与审计 HEAD 字节一致，**修改为 `build/utils.ts` 与 `build/packaged.ts`**，两者顶部均新增 `Modified by EPRJ3 Doctor contributors` 声明。`utils.ts` 最终 2,907 B、SHA256 `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`（前序行内 `ensureDirSync` 修复再加文件头声明）；`packaged.ts` 最终 2,059 B、SHA256 `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`（新增打包前必需许可/声明校验）。均由 eprj3-doctor contributors 修改，不是上游原文；详见[来源核对](docs/legal/THIRD_PARTY_PROVENANCE.md) §3。
- **内嵌状态（v0.3.2 资产与历史/当前 Release 复用）**：历史冻结 `v0.3.1` `.eext` 未内嵌 Apache 全文，旧 Release 的许可 companion 不改变该事实。**v0.3.2 已作为 v0.2.0 与 v0.2.1 GitHub unsigned Pre-release 附件提供**：实际资产 `eprj3-doctor_v0.3.2.eext`，69,382 B，**SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**（GitHub API digest）；v0.2.1 的扩展源码相对 v0.2.0 diff 为空，复用已实测的同一 `.eext`，不是重新构建字节；ZIP 16 文件条目（另 6 目录）含根 `LICENSE`、`THIRD_PARTY_NOTICES.md` 与 `LICENSES/Apache-2.0.txt`（10,882 B、SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`，原字节一致），包内声明涵盖版本/commit/修改。历史洁净 HEAD `caa6932` 重跑 npm verify exit0 重建的本地 ignored 新字节为 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`（同 69,382 B；JSZip 时间戳不同使 ZIP 非字节确定，**不是已上传附件哈希**，本地旧候选文件已被覆盖）。真实 EDA 客户端 v0.3.2 复验未执行、扩展广场上架未由本仓库宣称；复用同包不扩大为新构建/新客户端验证。历史包条目/哈希事实与扩展代理报告见[当前状态](docs/RELEASE_STATUS.md)、[第三方许可审计](docs/legal/THIRD_PARTY_LICENSES.md)与[许可传递说明](docs/legal/EXTENSION_LICENSE_TRANSFER.md)。

## 物料事实、依赖与隐私

- `docs/rc3/evidence/material-snapshot/lcsc-resistors.json` 为立创商城公开产品页（C23186/C23189/C25804）的事实性参数引用，含来源 URL/查询时间；判定不联网，不是再分发工程。
- Windows 便携版运行时/构建依赖的许可文本与清单见[第三方许可审计](docs/legal/THIRD_PARTY_LICENSES.md)（历史冻结包记录）；核心运行时零第三方 Python 依赖。
- v0.2.1 发布修复了当前证据归档中遗留的本机用户目录路径原文：含未脱敏路径的 raw 件不再随当前树提供，仅保留历史摘要锚与已脱敏当前文件，规则见[证据对账](evidence/RECONCILIATION.md)；不声称清除 Git 历史旧对象或已发布冻结附件。测试中的合成假密钥不是真实凭据；AI 密钥仅从环境变量读取、不入仓库。历史冻结附件不改写。
