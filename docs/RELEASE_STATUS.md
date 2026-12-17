# 当前发布与证据状态（v0.2.1 已发布回填）

> **当前状态：v0.2.1 修复候选已作为 unsigned prerelease（未签名 GitHub Pre-release）公开发行。** 产品源码基线提交 **`36d5e0d5917a20dbd5409f51c18d130006722a7e`** 已推送到 `main`；annotated tag **`v0.2.1`** 对象 **`1b4d4466b84b86e3429f8a019403856fb42d9b46`** 解引用到该提交并已推送。GitHub Release **id `486652121`**：[`v0.2.1`](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1)，`prerelease=true`、`draft=false`，5 个实际资产。发布身份为 unsigned prerelease：Windows 两个 EXE 实测 `NotSigned`，不称已签名、正式稳定版或全部/独立验收完成。本文及本次文档回填不改已发布源码、tag、附件或哈希。

## 1. 已发布身份与资产（实际发布事实）

| 对象 | 发布身份 |
|---|---|
| 产品源码基线 / main pre-release commit | `36d5e0d5917a20dbd5409f51c18d130006722a7e`（已推送；产品源码、测试、打包源与证据隐私修复均在此提交） |
| Tag `v0.2.1` | annotated tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46` → 解引用 `36d5e0d5917a20dbd5409f51c18d130006722a7e`，已推送；旧 tag 不移动 |
| GitHub Release | [`v0.2.1`](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1)，id `486652121`，`prerelease=true`、`draft=false` |
| 源码 / 包版本 | `pyproject.toml`、`src/eprj3_doctor/__init__.py`、隔离 venv 安装后的 wheel `__version__`/METADATA/CLI 均 **0.2.1** |
| Windows 包身份 | 从洁净 `36d5e0d…` 重建：`_build_info` 记 `head_commit=36d5e0d…`、`dirty=false`、`dirty_files=0`、`core=0.2.1`、`tag=release-0.2.1`、inputs 59、`input_fingerprint=5105939df2f0c6041cc82c09090ff0b114192dbb90e193b5dd28d4152c6a3788`；两 EXE FileVersion `0.2.1.0`、ProductVersion `0.2.1`、**`NotSigned`**；包内 CANDIDATE 为 v0.2.1 unsigned prerelease 发布口径，历史包内 1230 文件哈希/manifest 校验通过 |
| 发布性质 | unsigned prerelease；签名不列为 v0.2.1 目标，两个主 EXE 无受信代码签名/可信时间戳，不称正式稳定版或已签名 |

| v0.2.1 Release 资产（实际名/大小/API digest） | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.1-py3-none-any.whl` | 296,378 | `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,326,801 | `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.1-source.zip` | 18,555,885 | `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c` |
| `SHA256SUMS.txt` | 395 | `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b` |

- **扩展附件复用说明**：v0.2.1 Release 的 `eprj3-doctor_v0.3.2.eext` 复用已在 v0.2.0 实测并发布过的同一扩展包（扩展源码 `v0.2.0..v0.2.1` diff 为空），其大小/摘要与历史附件一致 `f0fa…bb1c38`。这是 v0.2.1 Release 的实际资产，不伪称重新构建了新字节；真实嘉立创 EDA 客户端对 v0.3.2 的复验仍未执行。
- **包内元数据/CANDIDATE 实测**：wheel 隔离安装后 `__version__`/METADATA/CLI 均为 0.2.1；31 个产品文件与 tag 提交逐字节一致、0 失配。Windows 洁净重建的 `_build_info`、两 EXE 版本资源与包内 1230 文件哈希/manifest 实测通过；两 EXE 仍为 `NotSigned`。

## 2. v0.2.1 实际验证记录（冻结提交 `36d5e0d…`）

- **干净树全量门禁**：在提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e` 的干净工作树上执行 `python scripts/verify.py --all`：**exit 0**；离线 suite discovered **1001** / passed **999** / failed **0** / errors **0** / inconclusive **0** / skipped **2**（symlink 平台跳过），`Offline verification: PASS`；**12 个 fixtures 全 PASS**；证据段 `[ARCHIVED] Evidence integrity ... verified` PASS（当前清单 **244 项**、矩阵与 reconciliation 通过）。官方 validator integration 缺 `validate-source.js` 为 SKIP，live EDA/模型调用未执行。以上是离线/归档与受控回归结果，不等同独立最终验收、真实客户端或全部平台/VM 完成。
- **托管 GitHub Actions 事实（tag 源首跑未绿，发布后 tests-only 维护后全绿）**：tag/发布源 `36d5e0d…` 的首次 GitHub Actions 失败**仅因两个测试的跨平台假设**：Linux `rglob` 选页顺序、MIT P1 fixture 上游图片悬空 BLOB 导致官方校验 `REF_DANGLING`。这只说明首跑测试可移植性问题，不冒充 tag 自身托管 CI 首跑已绿，也不否定其干净树本地 `verify.py --all` exit0，更不归因于产品运行时失败。发布后 main 提交 **`a4dee41`** 仅改 `tests/test_parser.py` 与 `tests/test_v021_payload_schema.py`，**不触产品运行时/已发布附件**；GitHub Actions run **`50098405085` @ `a4dee41` = `completed/success`**，全部 **6 个 jobs** 成功：`extension-verification`、`ubuntu-latest` Python 3.10/3.11/3.12、`windows-latest` Python 3.11、`upstream-compatibility`。tag、5 个资产与已发布包哈希均不改；不把后续 tests-only 的托管绿灯伪称为 tag 源首跑成功。
- **wheel 隔离安装与语义实测**：隔离 venv 安装实际 Release wheel 得 METADATA/`__version__`/CLI 均 **0.2.1**；独立实测关规则演示 `ruleoff`：退出码 **3 / INCONCLUSIVE**、T002 reason **`config_changed`**；篡改基线：退出码 **2 / ERROR**、reason **`baseline_content_hash_mismatch`**。合法配置变化不再误报基线篡改，真实篡改仍被拦截。
- **Windows 洁净 HEAD 重建与内置 EXE API**：从干净 `36d5e0d…` 重建记录 `dirty=false`、`dirty_files=0`、`core=0.2.1`、`tag=release-0.2.1`、inputs 59、input_fingerprint `5105939df2f0c6041cc82c09090ff0b114192dbb90e193b5dd28d4152c6a3788`；两 EXE FileVersion `0.2.1.0`、ProductVersion `0.2.1`、`NotSigned`；包内 1230 文件哈希/manifest 通过。实际启动内置 EXE API 的 8/8 声明视图均符合预期：`material error` FAIL（1 finding）、`material fixed` PASS（0）、`compare` PASS（0）、`connector compare` FAIL（1）、`connector before` PASS（0）、`fakefix deleted` FAIL（1）、`ruleoff` INCONCLUSIVE（3，T002 `config_changed`）、`moved` FAIL（1）。
- **工程改动范围**：v0.2.1 含运行时语义/边界修复（多板语义 Diff 作用域与几何、非法载荷 schema 隔离与 DELETE_DOC 归并、堆叠引脚混合状态/NC/歧义与量纲、基线信任/关规则演示、BOM 与物理文档隔离、Studio 多板 Diff/键盘可访问性等），以及 CI、测试、打包与文档/证据隐私/许可处置；不是 docs-only。相对 v0.2.0 的运行时代码确有变化，旧 v0.2.0 的 867/865 数仅作历史，不适用于 v0.2.1。
- **证据与隐私**：提交 `36d5e0d…` 含 v0.2.1 证据隐私撤回：当前树/当前归档不保留 `google-adapter-identity.txt` 的未脱敏 raw，旧哈希仅作 legacy/账本摘要锚并显式 `privacy_withheld`；当前清单 244 项。细节见[证据对账](../evidence/RECONCILIATION.md)与 [evidence/README.md](../evidence/README.md)。

## 3. 保留的模型、Project REAL、许可与视频边界（发布不冒充全部完成）

- **模型兼容性保持降级，v0.2.1 未重测**：公开的 CC1 加工诊断案例仍是作者经第三方渠道调用后整理的记录（4 输入、渠道返回 7 个模型 ID、28 份加工回答；作者记录 27 份符合其判据、6 个模型 ID 归档 4/4、MiniMax 3/4，M2 有可机械复核的对象 ID 抄写异常）。原始 HTTP 请求/响应、完整回执、请求头与渠道签名未公开，型号只是渠道返回名，**不等同任何厂商官方认证**。v0.2.0 发布前/后及 v0.2.1 开发/发布均未重测模型兼容性；旧案例与历史 RC2/RC3 机器归档不构成 v0.2.1 兼容性认证。历史 RC2 机器清单旧冻结源码锚 `c287c768936e2ba87a3ec150c8842e5104a4fb48` 只作旧证据，混合归档见[证据对账](../evidence/RECONCILIATION.md)与 [CC1 案例归档](cc1-matrix/README.md)。
- **Project REAL 保持降级**：仍是内部研究展示，不可全量复现。冻结规格/基线、十份交付副本、原始 runs/workspaces、官方原始回执未公开；历史 RC3 首轮 65/15/5、十次机器均 FAIL 属内部研究摘要；作者内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 来自内部 summary，**正式最终 JSON 待产出**，既非独立最终验收，也非 v0.2.0/v0.2.1 发布验收。T03/T06 只按公开加工审计引文强度：T06 较完整披露旧绑定/PARTTYPE 与 R13 共享风险；T03 第 47 行仅较弱披露旧 `DeviceName` 链接残留，未显式点名 Protel2 PARTTYPE 后果且完成声明仍 success，原始报告未公开；不写两者同等充分披露，也不据此断言隐瞒。仓库 fixture 最小受控案例可独立复跑，与 REAL 十次实验分开。
- **第三方许可（v0.2.1 仍未关闭的残余风险）**：`typec-breath-led` 来源为作者仓库 `https://github.com/linxi27667/agent-eda-flow`（MIT，Jeason Liu，revision `fb441236815e7c0d1c26ed79307064250c25a8cc`）。v0.2.1 已删除旧 `tests/fixtures/eprj3-example` 独立目录、新增明确 MIT 派生 `tests/fixtures/mit-example` 并迁移相关引用；**但逐 SHA256 审计发现当前发布树仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与无明确许可的旧样例逐字节相同且无 NOTICE**（`good-board/project`、`dfm-testpoint` 各 13；`dfm-annular`、`dfm-clearance`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、`dup-refdes`、`floating-net` 各 12；`drc-cases` 12 子场景 144；`multiboard-scope` 约 11+）。**当前仅 `typec-breath-led` 与 `mit-example` 来源已确认；残余派生仍待权利方确认/重派生，属 v0.2.1 发布后仍未清偿的许可风险，不写“全部替换/许可清零/已清偿”**。v0.2.0 已发布资产与 Git 历史仍保留；明细见[第三方声明](../THIRD_PARTY_NOTICES.md)、[来源事实](legal/THIRD_PARTY_PROVENANCE.md) §2.2 与[许可审计](legal/THIRD_PARTY_LICENSES.md)。
- **历史旗舰 PNG 未清偿**：`rc3` 标签仍保有 14 张未明确许可的 `docs/rc3/evidence/flagship-*.png`/`m3-flagship-*.png`，Git 历史保留；当前版本未包含这些图不改变旧标签/历史归档风险，未撤回旧归档、未重写历史，不称“已清偿/已从所有归档清除”。
- **FIX40 视频简介未改**：B 站历史视频仍保留原发布素材，视频简介中的旧口径/版本说明未随 v0.2.0 或 v0.2.1 修改；不把视频当作 v0.2.1 签名、模型重测或全部验收证据。
- **真实环境边界**：真实嘉立创 EDA 客户端对 v0.3.2 的复验仍未执行（复用历史已测包不扩大为新的真实客户端验证）；未在独立干净 Windows 10/11 虚拟机完成最终端到端验收；扩展广场上架未由本仓库宣称。官方 validator integration 缺脚本 SKIP、live EDA/模型未跑保持如实披露；有限离线 DFM 不替代官方完整 DRC。

## 4. 历史已发布 v0.2.0（unsigned prerelease，历史基线）

> 以下均为已经发生的 v0.2.0 发布事实，不回写、不移动或替换；v0.2.1 资产与验证另见上。

- **v0.2.0 已作为未签名 GitHub Pre-release 公开发行**：产品源码基线提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`；annotated tag `v0.2.0` 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` 解引用到该提交；GitHub Release `id=486568183`：<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>，`prerelease=true`、`draft=false`。发布身份是 unsigned prerelease，当时 Windows 两 EXE `NotSigned`，不称正式稳定版、已签名或全部独立验收完成。
- **v0.2.0 历史资产**：

| 资产 | 大小（字节） | SHA256 / API digest |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

- **v0.2.0 历史验证（不套给 v0.2.1）**：发布预提交离线 discovered **867** / passed **865** / failed 0 / errors 0 / inconclusive 0 / skipped **2**（symlink），`Offline verification: PASS`；fixtures 全 PASS、证据段 PASS；官方 validator 缺脚本 SKIP，live 未执行。当时 wheel 隔离 venv 版本/安全语义、Windows 洁净重建/版本资源/包完整性通过但 EXE `NotSigned`，扩展 v0.3.2 已发布并内嵌 Apache 原文；这些仅属 v0.2.0 历史，不证明 v0.2.1 全量通过。详见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)。
- **发布后维护与历史归档**：v0.2.0 发布后先有 `a006af0` 文档回填，随后 `4cdbfb1`/`63649b2`/`f318d60` 等 CI、测试、打包可移植性维护**无运行时变化、含 CI/测试/打包维护**，不改已发布资产（不能概括为仅 docs-only）；再进入含运行时修复的 v0.2.1。旧 `competition-rc1` Release `id=485689953`、tag `competition-rc1`（解引用 `6e9be39155794273e3c28d58944543b904e54903`）及旧附件保持历史原样（仅历史追溯），正文已加历史预发行/已知缺陷/由 v0.2.0 替代声明。v0.2.0 扩展本地历史洁净重建字节 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc` 只是非上传资产的本地 ignored 字节（JSZip 写入当前时间戳导致非确定性），不是已上传附件哈希，也不是 v0.2.1 新包。历史细节见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)。

## 5. 当前核对命令与文档入口

- `python scripts/verify_evidence.py`：当前受管证据 SHA-256、矩阵覆盖/行元数据与账本核对；v0.2.1 清单 **244 项**，当前归档不保留含未脱敏本机用户目录路径的 raw，旧摘要仍在 legacy/账本中作历史锚。规则见 [evidence/README.md](../evidence/README.md)与[对账记录](../evidence/RECONCILIATION.md)。
- `python scripts/verify.py --all`：v0.2.1 冻结提交 `36d5e0d…` 干净树本地实际 exit 0（离线 1001/999/2 skip，12 fixtures PASS，证据 ARCHIVED PASS 244）；tag 源首次托管 CI 失败仅因两个测试跨平台假设（不伪称其首跑已绿）；发布后 main `a4dee41` 仅改 `tests/test_parser.py` 与 `tests/test_v021_payload_schema.py`，不改产品运行时/已发布资产、tag 或附件；GitHub Actions run `50098405085` @ `a4dee41` 全部 6 jobs `completed/success`。本次文档回填不改产品源码/测试/构建物/evidence/已上传附件，最终托管 CI 由发布负责人在回填提交推送后核验。
- 正式发行说明：[v0.2.1 公开发行说明](RELEASE_NOTES.md)；验收台账：[ACCEPTANCE](../ACCEPTANCE.md)；版本关系：[VERSION_RELATIONS](final/product/VERSION_RELATIONS.md)；历史说明：[v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)。

#嘉立创EDA AI生态热身赛
