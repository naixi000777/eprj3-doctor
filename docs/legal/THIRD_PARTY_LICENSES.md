# 第三方许可、来源与再分发审计（v0.2.2 已发布 unsigned prerelease）

> **状态口径：** **v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>、`prerelease=true`、`draft=false`；两 EXE 实测 NotSigned/timestamped=false，签名不作为目标/成果）。本页区分：①当前 v0.2.2 发布树按机器台账完成的许可迁移与 provenance 门禁；②v0.2.0/v0.2.1 已发布历史事实与保留风险；③Apache-2.0 扩展模板事实。历史冻结附件、旧 tag、旧附件与 Git 历史不改写；旧风险不因当前树整改自动消失。本页是工程审计，不是法律意见，也不代替权利方确认/法务意见。

## 1. 当前 v0.2.2 发布树结论与未关闭边界

| 材料/检查面 | 可核事实 | 当前状态/边界 |
|---|---|---|
| 当前树旧 easyeda 内容 | `evidence/license_fixture_audit.json` + `evidence/license_legacy_blocklist.json`；`scripts/verify_provenance.py --all-tree` 实测 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`violations=0` | **当前 v0.2.2 发布树扫描未命中旧无许可样例原样/同源残余**；这只覆盖当前树/台账，不是法律意见或旧历史清偿。`--release-zips` 最终发行物复核已实际 PASS，见下表 |
| 最终发行物 provenance 扫描 | 脚本修复真实 setuptools sdist 目录成员误报后，接受安全目录成员、仍拒绝 link/special（新增回归在最终 tag `c27e1f0`）；wheel **37**、sdist **115**（内部未发布）、source ZIP **1116**、eext **16**、Win ZIP **1223**、解包目录 **1223** 全部 PASS、violations0 | 最终 tag/发行物实际结果；文档回填提交的新托管 CI 由 lead 推送后核验，不预称已绿 |
| 原 `typec-breath-led` | 作者 `linxi27667/agent-eda-flow @ fb441236815e7c0d1c26ed79307064250c25a8cc`，MIT，Copyright (c) 2026 Jeason Liu；`tests/fixtures/typec-breath-led/NOTICE.md` 有来源/MIT 全文 | 当前 approved MIT 原始样例，不修改；旧 `easyeda/agent-eda-flow` 仅为历史更正说明 |
| `mit-example` | 从 `typec-breath-led` 明确派生，仅 10 个位号可见 Designator 丝印 y +100 mil；5 工程文件＋NOTICE（MIT/修改/逐文件哈希） | 当前 approved MIT 派生样例，非上游原样；原始 typec 不动 |
| 10 个新派生样例 | `good-board`、`dfm-annular`、`dfm-clearance`、`dfm-testpoint`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、`dup-refdes`、`floating-net`、`multiboard-scope` 由 `scripts/build_synthetic_fixtures.py` 从 `mit-example` 原创性再派生，新字节/新 ID、每目录独立 NOTICE/SPDX/逐文件 SHA256 | 当前 approved MIT roots（加入原 typec、mit 共 12 个）；旧 10 个 board-shaped fixtures 的 292 旧文件不再保留当前树，**不是旧 easyeda 数据改名**；旧历史对象/附件未清除 |
| `drc-cases` 与 4 个自有最小样例 | `drc-cases` 自创合成 12 场景；`client-native-minimal`、`nc-minimal`、`real-boundary-fragmented-outline`、`real-boundary-malformed-fields` 为原本项目自有最小数据 | 5 个 first-party roots，按项目 MIT；台账逐文件哈希/审批依据 |
| 旧 easyeda/history | 旧样例来源 `easyeda/easyeda-eprj3-format @211ebee8cb269a7c7b05950e4f9f1d443b293859` 无 LICENSE；v0.2.1 发布树当时仍有旧派生 11 目录/265 文件等未清风险；旧 v0.2.0/v0.2.1 tags、Release 附件、Git 历史、旧源码包/缓存仍保留 | **历史风险不撤回、不称已清偿/已从所有归档清除**；本轮未改旧 tag、未重写历史、未平台下架；旧权利方未授权；旧 v0.2.1 wheel 内嵌预发布草案不改 |
| 历史 `rc3` 旗舰 PNG | `rc3` 标签仍存 14 张 `docs/rc3/evidence/flagship-*.png`/`m3-flagship-*.png`，Git 历史保留 | **未清偿**；当前树不含不改变旧标签/旧归档风险，未撤回旧归档 |
| Apache 扩展模板 `easyeda-api-sdk` | v1.6.32，Apache-2.0；清单锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`；精确原文 SHA `4822eb00…622e4`（10,882 B）；修改 `build/utils.ts` 2,907 B `0af2c307…d43f`、`build/packaged.ts` 2,059 B `23db5356…8f3ec` 并有声明 | 历史 v0.3.2 已上传包内嵌原文/声明；v0.2.2 Release 复用同一 `.eext` 资产（extensions diff v0.2.0..v0.2.2 为空，不是新构建字节），真实 EDA 客户端 v0.3.2 复验未执行 |
| Project REAL P01/P02/P03 | P01 代码 Apache-2.0/硬件 CERN-OHL-S-2.0/文档 CC-BY-4.0；P02 MIT；P03 CERN-OHL-S-2.0 | 不分发原始/改版设计源、不扩散强互惠衍生源；只报告引用，不称法律全部确认 |
| 扩展 UI/项目原创截图 | 项目原创图按 MIT；界面含嘉立创 EDA 商标仅说明兼容 | 非官方产品/无背书，不主张第三方界面/商标权利 |

### 1.1 当前仍需保留的边界

1. **当前树/新发行物扫描 PASS 不等于旧历史清偿**：旧 v0.2.0/v0.2.1 tags、Release 附件、Git 历史对象、旧源码包/缓存及历史旗舰 PNG 仍保留旧内容/风险；旧权利方未确认旧 easyeda 样例，不把“当前再派生/清扫”写成法律意见或旧授权。
2. **闭环工程副本**：4 个 docs 闭环工程副本 52 文件已从当前 v0.2.2 树移除，`docs/closed-loop` 保留派生脚本/报告/哈希，`docs/rc2-closed-loop` 由脚本临时重建；旧历史/附件不清除。
3. **历史 AI 输出**：`docs/ai-runs-frozen-report-facts.json` 仅派生位号/网络/token 事实（无工程字节/模型原文复制）；`scripts/validate_ai_runs.py` 对 4 个历史 fixture 用冻结事实，不用新样例重算冒充旧输出。
4. **扩展与外部验证**：真实 EDA 客户端 v0.3.2 复验未执行；v0.2.2 已发布为 unsigned prerelease，两 EXE NotSigned/timestamped=false，不称已签名或新客户端验证；扩展广场上架未由本仓库宣称；旧 v0.3.1 未内嵌。
5. **法务边界**：本页为工程事实披露，不是法务放行；强互惠设计源/商标等如需法律定论由权利方/法务确认。**可选 BOM 归一未实施，继续保守拆行**，不属已交付许可/技术增强。

## 2. Apache-2.0 扩展模板与 v0.3.2 历史包事实

- 上游模板 `https://github.com/easyeda/easyeda-api-sdk`，`package.json` `1.6.32`、`license: Apache-2.0`、作者 `JLCEDA <support@lceda.cn>`；审计 HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。初始化清单精确提交 `4a474e7299f604e636ec97c11627cd5b69bf64b3`，仓库 `.sdk-manifest.json`（641 B）与该提交清单逐字节一致（version/generatedAt/六框架文件哈希）；清单锚不等同整个扩展来自该单一提交。
- 许可原文：`docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt` 与上游逐字节一致，10,882 B，SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`；旧错值 `4fc23796…716` 已更正。仓库另有标准 `Apache-2.0.txt`；历史 v0.3.2 包内嵌上游精确原文 `LICENSES/Apache-2.0.txt`。
- 相对上游框架基线，本仓库 `build/`+`config/` 12 文件中 10 个与 `a74bb5…` 字节一致，修改两文件并含 `Modified by EPRJ3 Doctor contributors` 声明：`build/utils.ts` 最终 2,907 B / SHA256 `0af2c307bc904ad496c234c475b31bf187d4fbacca0a3502883a0e43bc05d43f`；`build/packaged.ts` 最终 2,059 B / SHA256 `23db5356fba6ba64735aca0ac0bd3364da978ae7a6aa7427976fd46aeb8df3ec`。
- **历史已上传扩展资产事实**：v0.3.2 `.eext`（69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`）已作为 v0.2.0 Release 附件上传，并在 v0.2.1/v0.2.2 Release 复用同一资产（extensions 源码 v0.2.0..v0.2.2 diff 为空，不是新构建字节）。ZIP 16 文件条目 + 6 目录含 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt`（10,882 B，`4822eb00…622e4`）与修改/版本声明；旧错路径 `licenses/Apache-2.0-easyeda-api-sdk.txt` 不在包内。历史洁净 HEAD `caa6932` 本地重建的 ignored 新字节 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`（同 69,382 B，JSZip 时间戳非确定性）非上传资产，只是历史本地重建记录；本地旧候选文件曾被覆盖。
- **最终 v0.2.2 边界**：Release 已发布，复用的 v0.3.2 扩展资产在最终发行物 provenance 扫描为 16 文件 PASS violations0；不是新构建字节。旧 v0.3.1 未内嵌全文、旧 Release companion 不改变旧事实；真实 EDA 客户端 v0.3.2 未复验、扩展广场上架未宣称。模板内嵌事实不等于其他许可/法务全部确认。

## 3. 许可文本位置与后续动作

- 仓库自有许可：[根 LICENSE](../../LICENSE)（MIT）；扩展模板原文：`docs/legal/licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`。
- 其他第三方许可文本：`docs/legal/licenses/MIT-easyeda-format-skill.txt`（仅格式工具自身，不覆盖旧 easyeda 示例）、`MIT-STS...`、Project REAL 相关保留文本、`Apache-2.0-gps_tracker-code.txt`、`CERN-OHL-S-2.0.txt`、`CERN-OHL-S-2.0-esp32s3-usb-devboard.txt`、`CC-BY-4.0.txt` 等；未随当前树再分发的外部源仅保留许可/来源记录。
- **已执行/待后续**：最终 v0.2.2 已构建发布，`verify_provenance.py --all-tree --release-zips` 对最终树与发行物复核 PASS（见 §1）；旧 tags/Release/Git 历史旧风险未撤回、不称已清偿；文档回填提交的新 CI 由 lead 推送后核验，不在本页预称已绿；若有新的权利方确认/法务意见或历史归档处置，另以实际证据记录，不用本页替代。
