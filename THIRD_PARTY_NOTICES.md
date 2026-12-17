# 第三方来源与许可声明

> 原则：不把未经确认许可的完整第三方工程 vendor 进仓库；随仓库再分发项逐一保留署名/来源/修订。工程合规记录不是法律意见。**v0.2.2 已作为 unsigned prerelease 发布**（最终源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>；两 EXE 实测 NotSigned/timestamped=false，签名不作为目标/成果），旧 v0.2.1/v0.2.0 真实发布事实及遗留风险保留为历史。当前树许可事实以机器台账 `evidence/license_fixture_audit.json`、`evidence/license_legacy_blocklist.json`、`scripts/verify_provenance.py` 门禁及[当前状态](docs/RELEASE_STATUS.md)为准；最终发行物 wheel37/sdist115/source ZIP1116/eext16/Win ZIP1223/解包目录1223 全部 PASS violations0（脚本修复真实 sdist 目录成员误报并拒绝 link/special，回归在最终 tag）。不把“当前树/新发行物扫描 PASS”扩大成“旧 tags/已发布附件/Git 历史已清偿或清除”。

## 1. 当前 v0.2.2 树：明确来源的 fixtures 与原创合成样例

### 1.1 `tests/fixtures/typec-breath-led`（原始作者 MIT 样例）
- 来源：作者仓库 `linxi27667/agent-eda-flow`，子目录 `examples/case1-555-typec-breath-led/board_eprj3`；旧记录的组织名 `easyeda/agent-eda-flow` 是笔误，不是署名来源。
- URL：https://github.com/linxi27667/agent-eda-flow
- 固定 revision：`fb441236815e7c0d1c26ed79307064250c25a8cc`。
- 许可：MIT License，Copyright (c) 2026 Jeason Liu (linxi27667)；许可全文与来源更正见 [fixture NOTICE](tests/fixtures/typec-breath-led/NOTICE.md)。它是当前 12 个 approved MIT roots 中的原始样例，本身不修改。

### 1.2 `tests/fixtures/mit-example`（从原始 MIT 样例明确派生）
- 来源：`tests/fixtures/typec-breath-led`（上游 `linxi27667/agent-eda-flow @ fb441236815e7c0d1c26ed79307064250c25a8cc`，MIT，Copyright (c) 2026 Jeason Liu / linxi27667）。
- 派生修改：`pcb/PCB1.epcb2` 中 10 个器件（J1/R1/D1/U1/R2/R3/C1/C2/R4/D2）可见 `Designator` 丝印 `ATTR` 的 y 统一增加 100 mil，得到标准档无告警对照；其他设计数据保持一致，原始 `typec-breath-led` 不动。新目录有独立 [NOTICE](tests/fixtures/mit-example/NOTICE.md)（SPDX、来源、修改声明、逐文件 SHA256、MIT 全文），不是上游原样副本。

### 1.3 由 `mit-example` 原创性再派生的 10 个新样例（当前树替换旧数据依赖）
- 目录：`good-board`、`dfm-annular`、`dfm-clearance`、`dfm-testpoint`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、`dup-refdes`、`floating-net`、`multiboard-scope`。
- 生成方式：由 `scripts/build_synthetic_fixtures.py` 从 MIT [mit-example](tests/fixtures/mit-example/NOTICE.md) 原创性再派生，**新字节、新 ID**、每个目录有独立 `NOTICE.md`（含 SPDX/MIT、派生来源、修改说明与逐文件 SHA256），并登记为台账的 approved roots；**不是旧 easyeda 数据改名，也不是旧无许可字节仅换文件名**。
- 与 v0.2.1 历史残留的关系：v0.2.1 发布树当时仍有 11 个旧 easyeda 派生目录、265 个文件与旧无许可例逐字节相同等风险；**这些旧数据不再保留在当前 v0.2.2 树，旧 10 个 board-shaped fixtures 的 292 个旧文件已由新派生替换**。旧 v0.2.0/v0.2.1 tags、Release 附件、Git 历史对象仍可能含旧文件，未撤回、未重写历史，不称历史已清偿。

### 1.4 项目原创/合成的 first-party roots（5 个）
- `tests/fixtures/drc-cases`：项目自创合成的 12 个子场景（每场景 human-truth/工程/PCB 等），按项目 MIT 声明，独立 NOTICE/SPDX/哈希入台账。
- 原本项目自有最小样例：`client-native-minimal`、`nc-minimal`、`real-boundary-fragmented-outline`、`real-boundary-malformed-fields`；均为项目原创最小测试数据，按仓库 MIT，登记为 first-party roots。

### 1.5 当前许可门禁与历史边界
- 台账/门禁：`evidence/license_fixture_audit.json` 记录 approved_roots=12、first_party_roots=5 与逐文件哈希；`evidence/license_legacy_blocklist.json` 记录旧 easyeda 来源/相似性 blocklist。`scripts/verify_provenance.py` 已硬接入 `verify.py --all` 与 CI，支持 `--all-tree`（当前工作树/受管集）与 `--release-zips`（最终发行 ZIP 复扫）。当前 v0.2.2 发布树实测：`files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`RESULT: PASS violations=0`；最终发布物复扫实际 PASS：wheel37、sdist115（内部未发布）、source ZIP1116、eext16、Win ZIP1223、解包目录1223，全部 violations0；如实保留安全目录成员修复回归与最终 tag 事实，不预称文档回填提交 CI 已绿。
- 历史不追改：v0.2.0/v0.2.1 已发布资产、tag、Git 历史、旧 easyeda 示例/旧同源派生/旧 raw 均未从历史中清除；原 easyeda 权利方并未向项目授权，v0.2.2 当前树整改不是法律意见或对所有旧历史的清偿声明。历史 `rc3` 标签仍有 14 张无明确许可的 `prompt-badge-4layer`/旗舰布局截图，Git 历史保留，未撤回旧归档/Release、未重写历史，不称“已清偿/已从所有归档清除”。

### 1.6 历史 AI/RUN 输出与闭环归档
- 为保留历史模型输出对旧冻结 sample 的真实校验，新增 `docs/ai-runs-frozen-report-facts.json`（只派生位号/网络/token 事实，不复制工程字节或模型原文）；`scripts/validate_ai_runs.py` 对 4 个历史 fixture 使用冻结事实，不用新派生样例重算冒充旧输出。历史模型归档/矩阵非新版本重测或官方认证。
- 4 个 docs 闭环工程副本（`docs/closed-loop`、`docs/rc2-closed-loop` 的旧样例工程）共 52 个文件已从当前 v0.2.2 树移除；`docs/closed-loop` 保留派生脚本/报告与哈希，`docs/rc2-closed-loop` 由脚本在临时目录重建，不随当前树保存旧工程副本。旧历史归档仍按原样存在，不反写旧声明。

## 2. 不随仓库再分发（仅来源引用、可选外部验证）

| 工程 | 来源 URL / revision | 上游许可声明事实 | 本仓库用途 |
|---|---|---|---|
| prompt-badge-4layer | https://github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai @ `84560a0`，`board/rev3-4layer` | 所查版本未附 LICENSE；不推定可再分发 | 可选真实工程测试（skipUnless 外部源）；不 vendor 工程/衍生设计源 |
| STM32Ruler | https://github.com/klxf/STM32Ruler_Demo.eprj3 @ `b8485fc` | 未声明 | 可选外部工程测试；不 vendor |
| RealPassKeyBand | https://github.com/dfsmhfj/RealPassKeyBand @ `a60aec0` | 未声明 | 可选外部工程测试；不 vendor |
| Project REAL P01 gps_tracker | https://github.com/Enter-tainer/gps_tracker @ `ab73904df9de961bf2963dcf2d2b9489acdc19c8` | 代码 Apache-2.0；硬件 CERN-OHL-S-2.0；文档 CC-BY-4.0 | 只引用研究报告/来源；不分发原始或改版设计源 |
| Project REAL P02 STM32-Little-Key | https://github.com/LongGuann/STM32-Little-Key @ `eecb407d47591a75d856db35274e533f29a9d026` | MIT，Copyright (c) 2025-2026 LongGuann | 只展示报告；当前不分发设计源 |
| Project REAL P03 esp32s3-usb-devboard | https://github.com/11cookies11/esp32s3-usb-devboard @ `9b6cda28db622729026245b0ae54e2d63ee63d5d` | CERN-OHL-S-2.0（强互惠） | 只展示报告；不分发衍生设计源；未来分发须先履行对应源义务 |

- 完整来源见 [docs/real-projects-manifest.json](docs/real-projects-manifest.json)；外部源缺失时测试 skip，不计 PASS。历史旗舰 PNG 未清偿事实见 §1.5 及[来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md)。

## 3. EDA 扩展模板（Apache-2.0）与历史已发布资产

- 来源：https://github.com/easyeda/easyeda-api-sdk ，package.json `1.6.32`，Apache-2.0，作者 JLCEDA/EasyEDA。
- 初始化清单锚：`4a474e7299f604e636ec97c11627cd5b69bf64b3`；本仓库 `extensions/lceda/.sdk-manifest.json` 与该提交清单逐字节一致（version/generatedAt/六个框架文件哈希）；审计时上游 HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。该锚不等同整个扩展来自单一提交。
- 许可全文：`docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`（10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`，与上游原字节一致）；旧记录 `4fc23796…` 不实，已更正。所查上游 HEAD 未发现 NOTICE。
- 修改事实：`build/utils.ts` 最终 2,907 B / SHA256 `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`；`build/packaged.ts` 最终 2,059 B / SHA256 `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`。二者均含 `Modified by EPRJ3 Doctor contributors` 文件头声明；其余 `build/`+`config/` 10 文件与上游审计 HEAD 一致。详见[来源核对](docs/legal/THIRD_PARTY_PROVENANCE.md)。
- **历史附件事实（不改）**：v0.3.1 `.eext` 未内嵌 Apache 全文；v0.3.2 `.eext`（69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`）已作为 v0.2.0 附件发布，并在 v0.2.1、v0.2.2 Release 复用同一资产（extensions 源码 v0.2.0..v0.2.2 diff 为空，非新构建字节）；包内 16 文件条目（另 6 目录）含根 `LICENSE`、`THIRD_PARTY_NOTICES.md` 与 `LICENSES/Apache-2.0.txt`（10,882 B，SHA256 `4822eb00…622e4`），包内声明覆盖版本/commit/修改。历史洁净 HEAD `caa6932` 重跑 npm verify exit0 重建的本地 ignored 新字节 SHA256 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`（同 69,382 B，JSZip 时间戳非确定性；非上传资产，不是已上传附件哈希）保留为历史本地重建记录。真实嘉立创 EDA 客户端 v0.3.2 复验未执行（历史复用不扩大为新验证）、扩展广场上架未宣称；v0.2.2 Release 已实际复用同包并在最终发行物扫描 eext16/provenance PASS；回填提交 CI 由 lead 推送后核验，不预称已绿。

## 4. 证据隐私、物料事实与密钥

- 当前 v0.2.2 树证据隐私整改：7/7 脱敏前 raw 均 `privacy_withheld: true`、`original_bytes_available: false`、原因非空；`evidence/checksums.sha256` 238 项、`archive/**` 27 文件（24 RC3 重跑前原件＋2 legacy＋`.gitattributes`），`archive/pre-publication` 无 raw；7 份脱敏当前副本独立绑定原 `new_sha256`，旧 `old_sha256` 仅历史摘要锚，不伪造哈希。旧 Git 历史对象/旧 tags/旧 Release 附件、旧源码包/缓存可能仍含旧 raw，未重写历史、未改旧 tag、未撤回旧 Release，不称所有历史/外部分发已清除。详见 [evidence/README.md](evidence/README.md)、[证据对账](evidence/RECONCILIATION.md)及[隐私与 provenance](docs/legal/PRIVACY_AND_PROVENANCE.md)。
- `docs/rc3/evidence/material-snapshot/lcsc-resistors.json` 为立创商城公开产品页（C23186/C23189/C25804）事实性参数引用，含来源 URL/查询时间；判定不联网，不是再分发工程。
- Windows 便携版运行时/构建依赖的许可文本与清单见[第三方许可审计](docs/legal/THIRD_PARTY_LICENSES.md)（历史冻结包记录）；核心运行时零第三方 Python 依赖。v0.2.2 的新构建依赖/包内声明最终以冻结构建后的 `make_notices.py` 产物实测为准。
- 测试中的合成假密钥不是真实凭据；AI 密钥仅从环境变量读取、不入仓库。当前树整改不改写历史冻结附件或旧 tag。
