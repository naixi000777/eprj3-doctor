# 第三方来源可核事实与 v0.2.2 整改记录

> 工程合规核对，不是法律意见；不替代权利方确认或律师意见。**v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>、`prerelease=true`、`draft=false`；两 EXE 实测 NotSigned/timestamped=false，签名不作为目标/成果）。本文分开记录：当前 v0.2.2 发布树许可迁移与门禁、历史 easyeda 残留的准确来源、旧 tags/Release/Git 历史不可撤回的边界，以及 Apache 扩展资产事实。旧 v0.2.0/v0.2.1 发布事实不因当前树整改追改。

## 1. 当前 v0.2.2 树：明确 MIT、原创性再派生与 provenance 门禁

### 1.1 机器事实与当前门禁
- 台账：`evidence/license_fixture_audit.json`（schema 1，source_snapshot `easyeda/eprj3-format@211ebee8cb269a7c7b05950e4f9f1d443b293859`、source_license `NO_LICENSE_DECLARED`、approved_roots/first_party_roots 与每文件哈希/审批依据）与 `evidence/license_legacy_blocklist.json`（旧无许可样例哈希/token 指纹 blocklist）。
- 门禁：`scripts/verify_provenance.py` 已硬接入 `verify.py --all` 与 CI；支持 `--all-tree` 扫当前工作树/受管集与 `--release-zips` 扫最终发行 ZIP。最终 v0.2.2 发布树本地实测：**`files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`RESULT: PASS violations=0`**。脚本修复真实 setuptools sdist 目录成员误报后接受安全目录成员、仍拒绝 link/special（新增回归在最终 tag `c27e1f0`）；最终发行物实际复核：wheel37、sdist115（内部未发布）、source ZIP1116、eext16、Win ZIP1223、解包目录1223 全部 PASS violations0。文档回填提交的新托管 CI 由 lead 推送后核验，不预称已绿。
- **approved_roots=12（明确 MIT）**：原 `tests/fixtures/typec-breath-led`、`tests/fixtures/mit-example`，以及 10 个由 `mit-example` 原创性再派生的新样例：`good-board`、`dfm-annular`、`dfm-clearance`、`dfm-testpoint`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、`dup-refdes`、`floating-net`、`multiboard-scope`。每个目录有独立 `NOTICE.md`（SPDX/来源/修改/逐文件 SHA256）。
- **first_party_roots=5**：`drc-cases` 自创合成 12 场景，及 4 个原本项目自有最小样例（`client-native-minimal`、`nc-minimal`、`real-boundary-fragmented-outline`、`real-boundary-malformed-fields`），按仓库 MIT。当前树 `unresolved=0` 只陈述台账/门禁事实，不是法律意见或对旧权利方的授权。

### 1.2 `typec-breath-led` 与 `mit-example`
- `tests/fixtures/typec-breath-led` 来源 `https://github.com/linxi27667/agent-eda-flow` 子目录 `examples/case1-555-typec-breath-led/board_eprj3`，固定 revision `fb441236815e7c0d1c26ed79307064250c25a8cc`，MIT，Copyright (c) 2026 Jeason Liu (linxi27667)；来源/全文见 [NOTICE](../../tests/fixtures/typec-breath-led/NOTICE.md)。
- `tests/fixtures/mit-example` 是自包含派生，不是上游原样副本：仅将 `pcb/PCB1.epcb2` 中 10 个元件（J1/R1/D1/U1/R2/R3/C1/C2/R4/D2）可见 `Designator` 丝印 `ATTR` 的 y 统一增加 100 mil，其他设计数据与源样例一致；原始 `typec-breath-led` 不动。新目录 5 个工程文件＋NOTICE 含逐文件 SHA256 与 MIT 全文，见 [MIT fixture NOTICE](../../tests/fixtures/mit-example/NOTICE.md)。

### 1.3 10 个新派生样例与旧数据依赖清除（非旧数据改名）
- v0.2.1 发布树当时仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与无明确许可旧例逐字节相同等风险；历史来源为 `https://github.com/easyeda/easyeda-eprj3-format` revision `211ebee8cb269a7c7b05950e4f9f1d443b293859`（`example/eprj3-example`，该 revision 无 LICENSE/NOTICE；旧稿曾误套 `easyeda-format-skill` 的 MIT，已更正）。v0.2.1 已删除旧 `tests/fixtures/eprj3-example` 独立目录并新增 `mit-example`，但当时其他派生残留未清；**这些是历史事实，不写成 v0.2.2 当前树仍如此。**
- **v0.2.2 当前树迁移**：旧 10 个 board-shaped fixtures 的 **292 个旧文件不再保留在当前树**；10 个目录由 `scripts/build_synthetic_fixtures.py` 从 MIT `mit-example` 原创性再派生，**新字节、新 ID、独立 NOTICE/SPDX/逐文件哈希**，不是旧 easyeda 数据改名。`drc-cases` 为自创合成 12 场景（first-party）。
- **闭环副本**：`docs/closed-loop`、`docs/rc2-closed-loop` 的 4 个工程副本共 **52 个文件已从当前树移除**；`docs/closed-loop` 保留派生脚本/报告/哈希，`docs/rc2-closed-loop` 由脚本在临时目录重建，不随当前树保存旧工程副本。旧历史归档/旧 Release/Git 历史对象不因此清除。
- **历史 AI 归档输出**：新增 `docs/ai-runs-frozen-report-facts.json` 只派生位号/网络/token 事实，不复制工程字节或模型原文；`scripts/validate_ai_runs.py` 对这 4 个历史 fixture 用冻结事实校验，不拿新派生样例重算冒充旧输出；历史输出/矩阵非新版本重测或官方认证。
- **法律/历史边界**：以上整改只针对当前 v0.2.2 树与后续新发行物，不取得旧 easyeda 权利方授权，不追改 v0.2.0/v0.2.1 已发布 tags、Release 附件或 Git 历史对象，不表示旧历史归档已清偿。旧历史旗舰 PNG 等未清偿事实见 §3。

## 2. Apache-2.0 扩展模板与 v0.3.2 历史资产事实

- 上游 `https://github.com/easyeda/easyeda-api-sdk`，`package.json` `1.6.32`、Apache-2.0、作者 JLCEDA/EasyEDA；审计 HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。初始化清单精确锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`：本仓库 `.sdk-manifest.json`（641 B）与该提交清单逐字节一致（version/generatedAt/六个框架文件哈希），不等同整个扩展来自单一提交。
- 上游该提交 LICENSE 原文 10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`；仓库 `docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt` 与上游逐字节一致。旧错误哈希 `4fc23796…716` 不实，已更正；所查上游 HEAD 无 NOTICE。
- 本仓库 `build/`+`config/` 12 文件中 **10 个与上游 `a74bb5…` 字节一致**，修改为 `build/utils.ts` 与 `build/packaged.ts`：`build/utils.ts` 最终 2,907 B、SHA256 `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`；`build/packaged.ts` 最终 2,059 B、SHA256 `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`；两者顶部均有 `Modified by EPRJ3 Doctor contributors` 声明。详见[许可审计](THIRD_PARTY_LICENSES.md)与[扩展许可传递](EXTENSION_LICENSE_TRANSFER.md)。
- **历史已上传包事实**：v0.3.2 `.eext` 的 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`（69,382 B）为 v0.2.0 实际上传附件，v0.2.1 Release 复用同一资产（扩展源码 v0.2.0→v0.2.1 diff 为空，非新构建字节）。ZIP **16 个文件条目 + 6 个目录项**；含根 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt`（10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`，原字节一致）、`LICENSES`/声明/修改；旧错误路径 `licenses/Apache-2.0-easyeda-api-sdk.txt` 不在包内。历史洁净 HEAD `caa6932` 本地重建的 ignored 新字节 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`（同 69,382 B；JSZip 时间戳非确定性）不是已上传附件哈希，属历史本地重建记录。v0.2.2 的新扩展/复用决定、包内声明与最终哈希待发布回填，不预先声称。
- **仍未执行**：真实嘉立创 EDA 客户端 v0.3.2 复验尚未执行（旧 v0.3.1 V4.1.123 记录不能套给新包，复用同包也不扩大为新验证）；扩展广场上架未宣称。旧 v0.3.1 `.eext` 未内嵌 Apache 全文，旧 Release companion 不改变旧包事实；模板许可内嵌不等于其他许可/法务全部确认。

## 3. 旧 tags/发布附件/Git 历史中的风险与 Project REAL 来源

- P01 `gps_tracker`：代码 Apache-2.0、硬件 CERN-OHL-S-2.0、文档 CC-BY-4.0；P03 `esp32s3-usb-devboard`：CERN-OHL-S-2.0。策略为不分发原始/改版硬件设计源、不扩散衍生设计源，仅报告引用；不主张因此取得权利方确认或法律意见。P02 `STM32-Little-Key` MIT、不分发设计源。
- **历史 `rc3` 旗舰 PNG 未清偿**：历史 `rc3` 标签仍保有 14 张未明确许可的 `docs/rc3/evidence/flagship-*.png`/`m3-flagship-*.png`，Git 对象/历史 commit 与可能的旧归档分发仍含这些图；当前 v0.2.2 发布树（及旧 CC1/当前历史树）不含这些图不改变旧标签/历史风险。未改旧 tag、未撤回旧 Release、未重写历史，不称“已清偿/已从所有归档清除”。是否取得授权或撤回/替换旧归档由权利方/发布负责人另行决定；本页是事实记录，不是法律意见。
- **旧隐私原件与旧样例边界**：v0.2.2 只保证当前工作树、当前清单、当前 `archive/**` 与新发行物不含已撤回 raw/旧残留；v0.2.0/v0.2.1 已发布 tags、附件、Git 历史对象、旧源码包及缓存可能仍含旧样例/旧 raw/旧风险，本轮未撤回或平台下架，不能宣称所有历史/外部分发已清除。详见 [evidence/README.md](../../evidence/README.md)、[证据对账](../../evidence/RECONCILIATION.md)与[隐私说明](PRIVACY_AND_PROVENANCE.md)。
