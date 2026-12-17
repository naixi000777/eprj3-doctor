# 版本关系与发布命名（v0.2.2 整改候选；历史已发布 v0.2.1）

> **当前口径：** 当前源码是 **v0.2.2 代码/合规整改候选（unsigned prerelease 草案，尚未发布）**：静态版本 **0.2.2**（`pyproject.toml`、`src/eprj3_doctor/__init__.py`），`pyproject.toml` 的 `readme` 使用稳定 `packaging/PYPI_README.md`。**尚无 `v0.2.2` tag、Release URL/id、最终资产哈希或最终全量/构建/CI 结论**；最终发布事实由 lead 冻结/发布后回填。最近一次已发布为历史 **v0.2.1** unsigned prerelease（提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>）；更早 v0.2.0 为历史。现行状态见[发布与证据状态](../../RELEASE_STATUS.md)，当前候选见 [v0.2.2 整改与候选说明](../../RELEASE_NOTES.md)，历史见 [v0.2.1 历史说明](../../release/V0.2.1_RELEASE_NOTES.md)与 [v0.2.0 历史说明](../../release/V0.2.0_RELEASE_NOTES.md)。

## 1. 当前整改候选与组件关系

| 层次 | 当前标识/版本 | 说明 |
|---|---|---|
| 当前整改候选 | **v0.2.2（尚未发布，unsigned prerelease 草案）** | 静态版本 0.2.2；整改含 N-01 基线真值/外部锚、C-R09 引脚精度、P2 投影 v4/logical+raw board_uuid、稳定 wheel 长描述、许可 provenance 与 7/7 隐私撤回；无 tag/Release/最终资产/最终 CI，不称已发布/已签名/已通过。 |
| Python 包元数据/CANDIDATE | 候选源 0.2.2 | `pyproject.toml` 静态 version 0.2.2、readme `packaging/PYPI_README.md`（稳定内容不含时间性发布状态）；打包源 `CANDIDATE.txt` 按 0.2.2 unsigned prerelease 口径维护（由打包代理负责）。**旧 v0.2.1 wheel 不改**，其版本字段正确但内嵌长描述是构建时冻结的预发布草案，属历史附件；v0.2.2 实际 wheel/METADATA/CLI/长描述/包内版本资源待最终构建实测。 |
| 历史已发布产品 | **v0.2.1（unsigned prerelease）** | 提交 `36d5e0d…`，tag 对象 `1b4d446…`，Release id `486652121`，5 个历史实际资产见 §3；两 EXE 当时实测 NotSigned，不称已签名或正式稳定版。历史残留风险不追改。 |
| 历史扩展组件 | **v0.3.2** | 已作为 v0.2.0 附件发布，并在 v0.2.1 Release 复用同一资产（扩展源码 v0.2.0→v0.2.1 diff 为空，非新构建字节）；SHA256 `f0fa…bb1c38`。真实 EDA 客户端 v0.3.2 复验未执行。**v0.2.2 是否复用/新构建及最终资产待发布回填。** |
| 历史更早版本 | **v0.2.0（unsigned prerelease）** | 提交 `caa6932…`，tag 对象 `ccaf0dc…`，Release id `486568183`；历史资产/验证见 §4。 |
| Project REAL | 内部研究展示，冻结材料标为 v2.1 | 不可全量复现，正式最终 JSON 待产出，不是 v0.2.0/v0.2.1 或 v0.2.2 发布验收/资产。 |

- 组件身份独立：v0.2.2 是当前整改中的 Python/Windows 候选；扩展组件目前只有历史 v0.3.2 已发布事实；Project REAL 不随产品发布号上升。
- 旧 `0.1.0` wheel/便携版、v0.3.1 扩展与旧 CC1 资产只属历史，不是当前修复版。旧 `competition-rc1` 正文已补注历史预发行/由 v0.2.0 替代声明，旧 tag/资产未撤。

## 2. 发布阶段待回填（不预填 v0.2.2 数字/哈希）

- v0.2.2 冻结构建 commit、annotated tag 对象及解引用、推送状态、Release id/URL、`prerelease`/`draft`。
- 5 类实际资产名称/大小/SHA256；wheel 隔离安装 METADATA/CLI/长描述；Windows `_build_info`/input_fingerprint/版本资源/Authenticode/1230 清单/内置 EXE API 视图。
- 干净树最终 `verify.py --all` 全量计数、12 fixtures、证据/许可/隐私门禁、新专项全套、`verify_provenance.py --all-tree --release-zips` 对最终新发行物复扫、托管 CI run/jobs。以上真实执行前保持“待回填”，不沿用 v0.2.1 的 1001/999/2、244 项或旧资产哈希。

## 3. 历史已发布 v0.2.1 资产（仅历史，不用于 v0.2.2）

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.1-py3-none-any.whl` | 296,378 | `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,326,801 | `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.1-source.zip` | 18,555,885 | `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c` |
| `SHA256SUMS.txt` | 395 | `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b` |

- v0.2.1 历史验证：提交 `36d5e0d…` 干净树本地 `verify.py --all` exit0，离线 discovered **1001** / passed **999** / failed0/errors0/skipped2（symlink），12 fixtures PASS、证据 ARCHIVED PASS（当时 244 项）；wheel 隔离安装/版本/语义、Windows 洁净重建 0.2.1.0/0.2.1/NotSigned/1230 清单、内置 EXE 8/8 通过。仅属 v0.2.1。
- v0.2.1 托管 CI：tag 源首跑未绿仅因两处测试跨平台假设（Linux rglob 选页顺序、MIT P1 上游图片悬空 BLOB `REF_DANGLING`），不伪称 tag 自身托管 CI 首跑已绿；发布后 main `a4dee41` 仅改 `tests/test_parser.py` 与 `tests/test_v021_payload_schema.py`，不触产品运行时/附件，run `50098405085` 全部 6 jobs `completed/success`。tag/资产未改。
- v0.2.1 保留风险：旧 wheel 内嵌预发布草案长描述不改；v0.2.1 发布树当时仍有旧 easyeda 派生残余（11 目录/265 文件等）未清、旧 raw 仅撤回 google 1 份、旧 tags/附件/Git 历史/历史 rc3 PNG 未撤回；详见 [v0.2.1 历史说明](../../release/V0.2.1_RELEASE_NOTES.md)。

## 4. 历史已发布 v0.2.0 资产与 v0.2.2 合规整改边界

| v0.2.0 历史资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

- v0.2.0 发布后先有文档回填，随后 CI/测试/打包维护**无运行时变化、含 CI/测试/打包维护**（不只是 docs-only），不改已发布资产；再进入 v0.2.1。v0.2.0 历史离线 867/865/2 skip；历史 CC1 686/643 等仅历史，不与 v0.2.1 的 1001/999/2 或 v0.2.2 混算。
- **当前 v0.2.2 树许可/隐私/模型边界**：台账/门禁当前 `--all-tree` 实测 1116 扫描、unresolved=0、12 approved MIT roots（原 typec-breath-led、mit-example＋10 个新再派生样例，各 NOTICE/SPDX/哈希；不是旧数据改名）、5 first-party roots（drc-cases 合成＋4 个原本自有）；旧 292 旧文件/52 闭环副本不再保留当前树，最终新发行物 `--release-zips` 复扫待构建。当前树 7/7 隐私撤回、238 清单/27 archive 文件；旧 tags/附件/Git 历史/旧 easyeda 风险/历史 rc3 PNG 未撤回、不称旧历史清偿；均非法律意见。模型全版本未重测、非官方认证；Project REAL 内部研究不可全量复现、正式最终 JSON 待产出；真实 EDA 客户端/干净 VM 最终验收及 v0.2.2 最终验证待回填；FIX40 视频简介未改。

#嘉立创EDA AI生态热身赛
