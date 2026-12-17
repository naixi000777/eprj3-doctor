# EPRJ3 Doctor Studio v0.2.1 公开发行说明（unsigned prerelease）

#嘉立创EDA AI生态热身赛

> **实际发布状态：** v0.2.1 已作为 GitHub **Pre-release（unsigned prerelease，未签名预发行）** 公开发行。`prerelease=true`、`draft=false`；Release id `486652121`；地址 <https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>。本文是实际发布后的正式发行说明；历史 v0.2.0 说明见 [v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)，旧 CC1 材料仅作历史追溯。

## 1. 版本、提交与 tag

- 产品源码基线提交：`36d5e0d5917a20dbd5409f51c18d130006722a7e`，已推送到 `main`；该提交含 v0.2.1 运行时修复、测试/打包/CI 维护、文档与证据隐私撤回。
- annotated tag `v0.2.1`：tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`，解引用到 `36d5e0d5917a20dbd5409f51c18d130006722a7e`，已推送。
- 本文档回填只记录已经发生的发布事实，不移动 `v0.2.1`/`v0.2.0` 标签，不替换已上传资产。tag 源 `36d5e0d…` 干净树本地全量 `verify.py --all` exit0；其首次托管 CI 未绿仅因两个测试跨平台假设，详见 §3；发布后 tests-only 维护提交 `a4dee41` 的托管 CI run `50098405085` 已全部 6 jobs 成功，不改产品运行时/已发布资产。
- 产品版本：源码 `pyproject.toml`、`src/eprj3_doctor/__init__.py` 为 0.2.1；隔离 venv 安装的 Release wheel 实测 `__version__`/METADATA/CLI 均 0.2.1，31 个产品文件与 tag 提交逐字节一致、0 失配。
- 扩展组件独立版本 v0.3.2；Project REAL 仍为历史 v2.1 内部研究材料（见限制）。v0.2.1 没有独立的新扩展版本号，复用已实测且扩展源码 diff 为空的 v0.3.2 包。

## 2. 已发布资产（实际资产名/大小/digest）

下载以 [v0.2.1 Release 页面](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1) 为准；下表为已上传资产身份。

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.1-py3-none-any.whl` | 296,378 | `f9d02857047e518308143e64d4b3aee863e703d111ae3f93587fd7c5aa2584c5` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,326,801 | `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.1-source.zip` | 18,555,885 | `717fdb045fb429ee8ae0d6112f61577a7a203296ab52e3b68a79b88d625cf08c` |
| `SHA256SUMS.txt` | 395 | `31d22321b48641f4f559a8a646bd18fbd3f47c138b4ddae7f35555b7b490c46b` |

- 扩展资产 `eprj3-doctor_v0.3.2.eext` 的大小与 SHA256 与 v0.2.0 Release 的历史附件一致：扩展源码 v0.2.0→v0.2.1 diff 为空，复用已实测的同一个 `.eext`；不把它伪称 v0.2.1 重新构建的新文件，也不扩大为真实 EDA 客户端已复验。
- wheel/Windows/源码 ZIP/SHA256SUMS 均为 v0.2.1 Release 新上传资产；历史 v0.2.0 的哈希不用于本版。

## 3. 本版内容与实际验证

- **本版内容**：多板语义 Diff 作用域复合身份与全几何检漏；V3 非法载荷 schema 校验隔离与 DELETE_DOC 高低票归并；堆叠引脚完整状态/NC/歧义优先级与未知量纲 fail-closed；关规则演示配置变化 `config_changed` 与基线存储信任分离；BOM 分组按有效值/MPN 和物理 PCB 文档隔离；Studio 多板 Diff 分组与语义行键盘可访问性；CI/测试/打包输入加固；证据归档隐私撤回与明确 MIT 派生样例迁移。逐项设计与边界以实际源码、规范与测试为准，不扩大成所有软件缺陷或外部认证完成。
- **干净树全量门禁（提交 `36d5e0d…`）**：`python scripts/verify.py --all` **exit 0**；离线 discovered **1001** / passed **999** / failed **0** / errors **0** / inconclusive **0** / skipped **2**（symlink 平台跳过），`Offline verification: PASS`；**12 个 fixtures 全 PASS**；证据段 `[ARCHIVED] Evidence integrity ... verified` PASS（SHA-256 清单 **244 项**、兼容矩阵覆盖/行元数据与 reconciliation 均通过）。官方 validator integration 缺 `validate-source.js` 为 SKIP、live EDA/模型调用未执行；这些结果不等同独立最终验收、真实客户端或全部平台/VM 验证。
- **托管 CI 与发布后 tests-only 可移植性维护**：tag/发布源 `36d5e0d…` 首次 GitHub Actions 失败仅因两个测试跨平台假设：Linux `rglob` 选页顺序、MIT P1 fixture 上游图片悬空 BLOB 官方校验 `REF_DANGLING`；不否认其干净树本地全量 exit0，也不伪称 tag 自身托管 CI 首跑已绿。发布后 main 提交 `a4dee41` 仅改 `tests/test_parser.py` 与 `tests/test_v021_payload_schema.py`，不触产品运行时/已发布附件；GitHub Actions run `50098405085` @ `a4dee41` = `completed/success`，全部 6 jobs（`extension-verification`、ubuntu-latest Python 3.10/3.11/3.12、windows-latest Python 3.11、`upstream-compatibility`）成功。tag/资产未改。
- **wheel 隔离安装与语义实测**：Release wheel 在隔离 venv 安装后 `__version__`/METADATA/CLI 均 0.2.1；独立实测关规则演示 `ruleoff` 得 **退出码 3 / INCONCLUSIVE**、T002 reason **`config_changed`**；真正篡改基线得 **退出码 2 / ERROR**、reason **`baseline_content_hash_mismatch`**。合法显式配置变化不误报基线篡改，真正基线篡改仍被拦截。
- **Windows 洁净 HEAD 重建**：从 `36d5e0d…` 干净树重建的 `_build_info` 记 `dirty=false`、`dirty_files=0`、`core=0.2.1`、`tag=release-0.2.1`、inputs 59、`input_fingerprint=5105939df2f0c6041cc82c09090ff0b114192dbb90e193b5dd28d4152c6a3788`；两个主 EXE 的 FileVersion `0.2.1.0`、ProductVersion `0.2.1`，Authenticode **两 EXE `NotSigned`**；包内 CANDIDATE 为 v0.2.1 unsigned prerelease 口径，包内 1230 文件哈希/manifest 校验通过。
- **内置 EXE API 实测**：实际启动内置 EXE API，8/8 声明视图符合预期：`material error` FAIL（1 finding）、`material fixed` PASS（0）、`material compare` PASS（0）、`connector compare` FAIL（1）、`connector before` PASS（0）、`fakefix deleted` FAIL（1）、`ruleoff` INCONCLUSIVE（3，T002 `config_changed`）、`moved` FAIL（1）。
- **发布后维护**：v0.2.0 发布后先有文档回填，随后 CI、测试、打包可移植性维护**无运行时变化、含 CI/测试/打包维护**，不改已发布资产（不是仅 docs-only）；再进入包含运行时修复的 v0.2.1。v0.2.1 的源码/资产固定后，后续文档回填不改产品运行时或已上传附件。

## 4. 明确保留的限制与未完成项（发布不消除）

1. **unsigned prerelease**：Windows 主程序与 CLI 两 EXE 实测 `NotSigned`，无受信代码签名/可信时间戳；签名不列为 v0.2.1 目标，不称已签名、正式稳定版或全部独立验收完成。
2. **真实 EDA 客户端 v0.3.2 未复验**：v0.2.1 Release 复用与 v0.2.0 相同的已发布 `.eext`（扩展源码 diff 为空），但未在真实嘉立创 EDA 客户端重新安装验证 v0.3.2；旧 v0.3.1 的 V4.1.123 历史记录不能套给 v0.3.2；扩展广场上架未由本仓库宣称。
3. **未做独立干净 Windows 10/11 虚拟机最终验收**：本次完成的是从干净提交重建 Windows 包、版本资源/签名实测、包完整性/哈希及内置 EXE API 8/8 视图，不替代独立干净 VM 的完整端到端验收。
4. **v0.2.1 未重测模型兼容性**：CC1 后的 4 输入/28 份加工回答仅是作者经第三方渠道调用后整理的诊断案例，渠道返回型号未经上游独立认证，原始完整回执未公开；不等同任何厂商官方认证，不代表 v0.2.0 或 v0.2.1 兼容，也不宣称全部兼容、通用准确率或官方认证。
5. **Project REAL 正式最终 JSON 待产出**：V2.1 是内部研究加工展示，不可全量复现；冻结规格/基线、交付副本、原始 runs/workspaces、官方原始回执未公开；内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 不是最终独立验收，也不是 v0.2.0/v0.2.1 发布验收。T06 披露较完整、T03 仅较弱披露旧 DeviceName 链接且未点名 PARTTYPE，原始报告未公开，只按加工审计引文强度；不据此作全量认证或隐瞒判定。
6. **许可仍未全部闭合（v0.2.1 发布后未清偿残余风险）**：`typec-breath-led` 作者 MIT/来源已统一；旧 easyeda 独立样例在 v0.2.0 发布时无明确许可，v0.2.1 已删除旧 `tests/fixtures/eprj3-example` 独立目录并新增明确 MIT 派生 `tests/fixtures/mit-example`、迁移相关引用；但专项逐 SHA256 审计发现当前发布树仍有 **11 个旧 easyeda 派生 fixture 目录、265 个文件与无明确许可旧例逐字节相同且无 NOTICE**（good-board/project、dfm-testpoint 各 13；dfm-annular、dfm-clearance、sch-pcb-mismatch、silk-over-pad、no-outline、dup-refdes、floating-net 各 12；drc-cases 12 场景 144；multiboard-scope 约 11+）。**当前仅 `typec-breath-led` 与 `mit-example` 来源已确认；残余派生待权利方确认/重派生，不得称全部替换/许可风险清零/已清偿**；详见[第三方声明](../THIRD_PARTY_NOTICES.md)与[来源事实](legal/THIRD_PARTY_PROVENANCE.md) §2.2，不混写为已取得旧权利方许可。历史 `rc3` 标签仍有 14 张未明确许可的旗舰布局 PNG、Git 历史保留，**未清偿**，未撤回旧 rc3 归档或重写历史；P01/P03 强互惠设计源不随包分发。历史 v0.2.0 扩展 v0.3.2 内嵌 Apache 全文仅属该历史资产事实，不代表许可全部确认。
7. **FIX40 视频简介未改**：B 站历史视频及简介保留原发布素材，简介中的旧版本/旧口径未更新为 v0.2.0 或 v0.2.1；不把历史视频当作 v0.2.1 签名、模型重测或全部验收证据。
8. **历史 CC1/旧附件**：旧 `competition-rc1` Release（id `485689953`）原 tag/附件保留未撤，正文已加历史预发行/已知缺陷/由 v0.2.0 替代声明；旧 CC1 686/643 等项目方数字只属历史，不与 v0.2.0 的 867/865/2 或 v0.2.1 的 1001/999/2 skip 混算。
9. 离线有限 DFM 不替代完整官方 DRC/实物验证；官方 validator integration 因缺脚本 SKIP、live EDA/模型未跑；未签名、真实客户端、干净 VM 等限制不因发布说明而消失。

## 5. 现行入口与证据

- 现状与资产身份唯一口径：[发布与证据状态](RELEASE_STATUS.md)；验收台账：[ACCEPTANCE](../ACCEPTANCE.md)；版本关系：[VERSION_RELATIONS](final/product/VERSION_RELATIONS.md)。
- 证据归档隐私：当前树/当前清单已撤回含未脱敏用户目录路径的 raw（旧哈希只作历史锚，244 项清单）；旧 raw 仍可能存在于未重写的 Git 历史对象或旧冻结附件，本声明不扩大为历史对象清除。详见[证据对账](../evidence/RECONCILIATION.md)与 [evidence/README.md](../evidence/README.md)。
- 历史材料：[v0.2.0 历史发行说明](release/V0.2.0_RELEASE_NOTES.md)、[CC1 预发行记录](final/release/RELEASE_CANDIDATE.md)、[CC1 历史验收记录](final/product/ACCEPTANCE_TABLE.md)、[CC1 加工诊断案例归档](cc1-matrix/README.md)。
