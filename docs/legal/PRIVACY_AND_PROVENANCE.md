# 公开材料隐私、路径与来源说明（v0.2.2 已发布 unsigned prerelease）

#嘉立创EDA AI生态热身赛

> **当前口径：** **v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>、`prerelease=true`、`draft=false`；两 EXE 实测 NotSigned/timestamped=false，签名不作为目标/成果）。本页记录当前树隐私整改、历史阶段事实与不可撤回边界，不是法律意见。**历史 v0.2.1** 已作为 unsigned prerelease 发布（提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`），v0.2.0/CC1 等历史见[发布与证据状态](../RELEASE_STATUS.md)；历史发布事实与旧风险不因当前树整改追改。

## 1. 当前 v0.2.2 树证据隐私：7/7 撤回

- 机器入口：[evidence/README.md](../../evidence/README.md)、[evidence/RECONCILIATION.md](../../evidence/RECONCILIATION.md)、`evidence/reconciliation.json`、`evidence/checksums.sha256` 与 `scripts/verify_evidence.py`（均由证据代理维护；本页只作人类可读说明）。
- **7/7 脱敏前 raw 已撤回**：v0.2.1 只撤回了 `google-adapter-identity.txt` 的 raw（当时清单 244 项）；v0.2.2 再撤回其余 6 份（closed-loop 2、eda-evidence 2、verify-evidence 2）。当前 `evidence/reconciliation.json` 仍 31 条逐项记录，7 个 `redaction_*` 条目全部显式 `privacy_withheld: true`、`original_bytes_available: false`、非空 `privacy_reason`；旧 `old_sha256` 只作 legacy/账本历史摘要锚，不伪称为可取得原件，不改写/伪造旧哈希。
- **当前清单与档案**：`evidence/checksums.sha256` **238 项**；`evidence/archive/**` **27 个文件**＝24 个 RC3 重跑前原件（非隐私，继续硬校验）＋2 个 legacy 版本锚（旧 RC2 清单/旧矩阵快照）＋`.gitattributes`；`archive/pre-publication/` 当前无 raw。7 份已脱敏当前文件保持原 `new_sha256` 且独立登记、不改写为旧哈希。
- **校验门禁**：`verify_evidence.py` 正负回归含 `privacy_withheld`/`original_bytes_available`/原因必须正确、raw 原路径/目录/symlink 出现报错、原字节改名复制到其它受管路径报 `PRIVACY_ORIGINAL_BYTES_PRESENT`、脱敏副本篡改失败、`--write` 仅允许精确撤回行移除；原 24 项重跑原件缺失/损坏仍失败，不放宽其它项。证据代理测试；文档代理本地实测 `python scripts/verify_evidence.py` → `evidence integrity OK (238 files; compat matrix coverage/rows verified; reconciliation OK)`。
- **旧历史不可撤回**：当前树/清单/归档/后续新发行物不再携带 7 份 raw；旧 Git 历史对象/提交/tag（含 v0.2.1 `36d5e0d` 及更早）、已发布旧 tag/Release 附件/源码包、缓存/镜像/他人克隆仍可能含原始字节。本次未重写历史、未改旧 tag、未撤回旧 Release、未做平台下架，不称已从所有历史或外部分发清除；强合规处置（干净重建、下架等）由发布负责人另行评估。

## 2. 其他公开材料路径与密钥处理

- 第二轮发行整改时点的文档/公开证据路径脱敏记录仍属历史事实（`<repo>`/`<workspace>`/`<home>`/`<temp>` 等占位），当前新 raw 撤回以上节为准；不把当时“路径已脱敏”的结论当作历史 raw 已清除。记录性当前脱敏副本只改环境路径字段，不改判定/断言/计数，其独立哈希按 `new_sha256` 绑定。
- 内部验收对话/调度记录/旧草稿等移除事实保留于历史审计记录；当前 v0.2.2 许可/隐私整改新增的机器台账/门禁见 [第三方来源事实](THIRD_PARTY_PROVENANCE.md)、[许可审计](THIRD_PARTY_LICENSES.md)与 [evidence/README.md](../../evidence/README.md)。
- 凭据扫描：测试里的合成假密钥（如 mock key 字符串/假私钥头）不是实际凭据；AI 密钥仅从环境变量读取、不入仓库。未发现真实 GitHub/云凭据或私钥；不把扫描器的合成自测行当真实泄漏。
- 旧 easyeda 样例、v0.2.1 旧派生残留、历史 `rc3` 旗舰 PNG 等属许可/历史风险，见 §3；旧附件/旧 tag 不改写，历史截图/视频仍保留原素材。

## 3. 旧样例、旧附件与历史风险的边界

- **旧 easyeda 来源**：`easyeda/easyeda-eprj3-format @211ebee8cb269a7c7b05950e4f9f1d443b293859` 的旧样例 revision 无 LICENSE，旧稿误套 `easyeda-format-skill` MIT 已更正；v0.2.1 发行树当时仍有旧 easyeda 派生 11 目录/265 个旧文件等未清偿问题。v0.2.2 已发布，当前树按 `evidence/license_fixture_audit.json`/`license_legacy_blocklist.json` 与 `scripts/verify_provenance.py` 迁移：旧 10 个 board-shaped fixtures 的 292 个旧文件、4 个 docs 闭环工程副本 52 文件已不再保留当前树；`--all-tree` 当前实测 1116 扫描/unresolved=0、12 approved roots、5 first-party roots；最终发行物 `--release-zips` 复核 wheel37/sdist115/source1116/eext16/Win1223/解包1223 全 PASS violations0。旧历史对象/旧附件不清除、不称旧历史已清偿。
- **历史旗舰 PNG**：`rc3` 标签仍保有 14 张未明确许可的 `docs/rc3/evidence/flagship-*.png`/`m3-flagship-*.png`，Git 历史保留；当前树不含不改变旧标签/历史归档风险，未重写历史/未撤回旧归档，不称已清偿。
- **视频/FIX40**：历史 B 站视频仍保留原发布素材，简介旧口径未更新为 v0.2.0/v0.2.1/v0.2.2；不把历史视频当作新版本签名/模型重测/全部验收证据。公开仓库不含内部录制 runbook；公开截图来源/哈希历史见 `docs/final/assets/provenance.json`，含嘉立创 EDA 商标的界面仅作兼容说明，非官方产品/无背书。
- 历史冻结附件内旧文本保持原样；当前 v0.2.2 文档与打包源按 unsigned prerelease 草案/最终发布回填维护，不把历史包内文字或旧草案当作当前状态。现行状态唯一以[发布与证据状态](../RELEASE_STATUS.md)与根 [README](../../README.md)为准。
