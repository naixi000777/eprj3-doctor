# EPRJ3 Doctor Studio 验收表（0.2.0 本地修复候选；未发布/未最终验收）

> **当前结论（记录时）：** 源码 `pyproject.toml` 与 `src/eprj3_doctor/__init__.py` 已升 **0.2.0**，修复候选已集成在未提交工作树中；最终预提交 `python scripts/verify.py --all`（审核日志 `run/precommit-verify-all.log`）的离线段记录 **discovered 867 / passed 865 / failed 0 / errors 0 / inconclusive 0 / skipped 2（symlink），Offline verification: PASS**，证据段 PASS（归档证据完整性校验通过）；官方 validator integration/ live EDA/模型调用按日志为 SKIP/NOT RUN。Windows 两个 EXE 已由安全/打包代理本地实构（FileVersion `0.2.0.0`、ProductVersion `0.2.0`，仍 `NotSigned`）；扩展本地候选 v0.3.2 已构建自测并内嵌许可原文。**以上是本地候选事实，尚未 commit/push，未创建新 tag/上传 Release 附件，未做真实 EDA 客户端 v0.3.2、干净 Windows 虚拟机、0.2.0 模型兼容或 REAL 最终验收。** 现行口径/哈希/待回填项见[发布与证据状态](docs/RELEASE_STATUS.md)；[发行计划与历史占位](docs/release/REPAIR_RELEASE_DRAFT.md)不当作正式发行说明。

## A. 0.2.0 修复候选验收台账

| 编号 | 目标 | 当前状态 | 实际证据/边界 |
|---|---|---|---|
| A1 | 真实开发 provenance | Git 事实已整理，历史不重写；正式提交待 lead | [provenance](docs/DEVELOPMENT_PROVENANCE.md)；原始会话日志/提交动机缺失不补造；后续每个正式提交附证据 |
| A2 | 文档与版本身份 | 版本元数据已实际升 0.2.0；文档同步至本地候选状态 | 正式 commit/tag/Release URL/上传哈希尚未回填；发布后再改为已发布口径 |
| A3 | 核心/断言/物料/修复验证/Studio/扩展/打包修复 | 修复已集成；最终预提交离线/证据段 PASS | 实际日志 `run/precommit-verify-all.log`（审核工作区）：`--all` 离线段 discovered 867 / passed 865 / failed 0 / errors 0 / inconclusive 0 / skipped 2，离线 PASS；证据完整性校验 `[ARCHIVED] ... verified` PASS；安装/CLI `--version` 记录 0.2.0。官方 validator integration / live EDA / live 模型按日志 SKIP/NOT RUN，不等同正式发布验收全通过 |
| A4 | 安全边界与回归（Host/Origin/Content-Type、禁用规则、基线/假修复等） | 随集成离线套件在本地通过 | 具体 403/403/415/200、FAIL/new_findings 等由各修复代理的实际回归记录支撑；本汇总不伪造单条输出，正式发布前由 lead 归档到发布用提交/构建物 |
| A5 | 扩展候选 v0.3.2 Apache 原文/修改声明/回归 | 本地候选已构建并自测；发布与真实 EDA 复验待执行 | `extensions/lceda/build/dist/eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`；实测 16 文件+6 目录项，含 `LICENSES/Apache-2.0.txt` 原文 10,882 B、哈希 `4822eb00…622e4`，含根 LICENSE/NOTICE/声明；扩展代理报告 npm verify legacy22/22、menu26/26、browser18/18、mutation4/4、unittest6/6；文档代理只独立核条目/哈希，候选未发布、真实 EDA 客户端 v0.3.2 未复验 |
| A6 | 第三方许可收口 | 部分事实更正/扩展候选内嵌完成；权利与历史归档风险未全部闭合 | easyeda 示例许可待权利方确认；历史旗舰 PNG 在 rc3/Git 历史未清偿；P01/P03 设计源不分发；旧 v0.3.1 不改称内嵌 |
| A7 | 模型兼容性证据 | 仅作者加工诊断案例；0.2.0 修复候选未重测 | 不把旧 CC1 案例升级为 0.2.0 官方认证/兼容；若需宣称需原始回执与新版本重测 |
| A8 | Project REAL | 内部研究展示，不可全量复现 | 新核心正式最终 JSON 待产出；T03/T06 仅按加工审计引文强度；离线测试不改变其证据等级 |
| A9 | Windows 本地构建签名/版本资源 | 本地实构完成且版本资源匹配；仍未签名；对外发布待 lead | 安全/打包代理报告两个 EXE：FileVersion `0.2.0.0`、ProductVersion `0.2.0`，`Get-AuthenticodeSignature` 状态 `NotSigned`；无有效代码签名，不写已签名；正式 ZIP 名/大小/SHA256 待实际上传后回填 |
| A10 | 新公开发行（commit/tag/Release/附件） | **未发布** | 尚未 commit/push/上传；新 tag、Release URL、wheel/Windows ZIP/扩展/源码归档实际哈希待 lead 完成后回填；旧 0.1.0 附件不是修复版 |

## B. 可复跑案例与证据分区

- 仓库三个最小受控案例（R1 采购身份受控改版、J1 连接器位移、AI 假修复拦截）基于仓库 fixtures，不依赖真实外部工程、EDA 客户端或模型 API。0.2.0 本地离线套件包含相关用例并整体 PASS（867/865/2 skip）；旧数字和交互演示命令仍见[冻结快速开始](docs/final/quickstart/QUICKSTART.md)，不把旧 CC1 验收文本当 0.2.0 发布验收。
- 模型诊断案例是作者经第三方渠道后整理的加工答案；本地脚本仅核归档哈希、字面输入/期望/标签、静态重算与有限 ID 探针，不补原始回执；0.2.0 未重测。
- Project REAL 内部研究数字（冻结 RC3 首轮 65/15/5、十次均 FAIL；内部新核心摘要 75/8/2、十次 8 FAIL+2 INC）与三个可独立复跑的最小案例严格分列；内部摘要不是最终验收，公开包不可重做十次交付。

## C. 历史 CC1 记录（只适用于 `competition-rc1` 冻结快照）

| 项目 | 历史记录（本次未重新认证） |
|---|---|
| 历史身份 | CC1 `competition-candidate-1` 作为 Pre-release 标签 `competition-rc1` 发布，解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧附件未移动/替换。 |
| 历史测试数字 | 项目方记录独立验收 686 项中 685 通过、1 平台跳过、0 失败、0 错误；核心 643 项中 642 通过、1 跳过。只属旧冻结项目方记录，完整独立验收原件未公开，不用于 0.2.0 本地测试数。 |
| 历史产品规格 | 11 规则、18 种声明式断言、13 个只读 MCP 工具、Windows 便携版、本地 Studio 与扩展 v0.3.1 属 CC1 冻结说明；0.2.0 以实际代码、[新权威断言规范](docs/DESIGN_TEST_SPEC.md)与本轮离线测试为准。 |
| 历史 Windows 包 | 旧包由 RC3 基线脏工作树构建、未签名、干净虚拟机未验证、CANDIDATE 旧状态保留；只有 SHA256 完整性记录不等于洁净修复版。 |
| 历史模型口径 | CC1 发行后加工案例：渠道返回七个模型 ID、28 份回答、27 份符合作者判据、六个模型 ID 归档 4/4、MiniMax 3/4（M2 ID 抄写异常）；**非官方认证、0.2.0 未重测**；历史 RC2/RC3 文件混用见[证据对账](evidence/RECONCILIATION.md)。 |
| 历史 Project REAL | V2.1 加工展示包；内部新核心摘要非最终 JSON（待产出），核心后又变动；不称最终独立验收。T06 较完整披露、T03 仅较弱披露旧 DeviceName 链接且未点名 PARTTYPE，原始 final-report 未公开，只按加工引文强度。 |
| 历史许可状态 | 旧 v0.3.1 未内嵌 Apache 全文；easyeda 示例许可待确认；rc3 历史旗舰 PNG 仍 14 张未清偿；P01/P03 设计源不分发。0.2.0 扩展本地候选 v0.3.2 已内嵌属新事实，见 A5/[来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md)。 |

## D. 版本关系与历史数字隔离

- `rc1`/`rc2`/`rc3`/`competition-rc1` 是已存在历史标签；`competition-rc1` 后 `main` 已有源码修复（如 `2aa7131`），不是只有文档/CI；0.2.0 候选改动尚待清理成正式提交，旧标签未被移动。当前 Git HEAD 仍为 `2aa7131`，本地工作树实际源码版本已是 0.2.0。
- 旧 RC3 537、RC2 376、CC1 686 只属历史记录，不与当前本地离线 **867 discovered / 865 passed / 2 skipped** 混算。RC2 历史机器清单锚为 6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充），当前文件是 14 组 RC2 原件与 12 组 RC3 重跑件的作者加工归档，旧件另存。
- 旧 RC2/RC3/CC1 历史材料不删除、不重写；各历史页头部已标历史，现行状态只以[发布与证据状态](docs/RELEASE_STATUS.md)为准。

## E. 核对命令与结果边界

```bash
python scripts/verify.py --all                   # 最终预提交记录（run/precommit-verify-all.log）：离线段 867 discovered / 865 passed / 0 failed / 0 errors / 2 skipped；Offline PASS；证据段 PASS（归档）
python scripts/verify.py --offline               # 仅离线入口；同一候选的离线组件含上述 867/865/2 skip 结果
python docs/cc1-matrix/verify.py                 # 仅归档完整性与机械一致性；输出 SELF-REPORTED / NOT independently verified
python docs/cc1-matrix/verify.py --source .      # 仅追加静态核心重算，不验证模型原始回执
python scripts/verify.py --integration           # 官方 validator 等可选/live 项：最终预提交日志记为 SKIP/NOT RUN，不冒称通过
```

本页登记的是本地候选证据，不把未上传附件、未创建 tag/URL 或未签名项目写成已发布。发布后由 lead 回填正式 commit/tag/URL、实际归档文件名/大小/SHA256、真实发布验收结果与剩余限制；旧 CC1 详细材料保留在 [CC1 历史验收记录](docs/final/product/ACCEPTANCE_TABLE.md)。
