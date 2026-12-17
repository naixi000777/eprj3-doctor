# 第三方许可、来源与再分发审计（整改后记录）

> **状态口径（v0.2.1 已发布 unsigned prerelease）：** 本页记录 CC1 历史发行审计事实、v0.2.0 历史发布事实及 v0.2.1 许可整改；历史冻结附件未因本页改写。**v0.2.1 已作为 GitHub unsigned prerelease 发布**：提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、annotated tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>；两 EXE 实测 `NotSigned`，签名不列为目标。现行状态见[发布与证据状态](../RELEASE_STATUS.md)。历史 **v0.2.0 已作为 GitHub unsigned Pre-release 发布**（提交 `caa6932…`、annotated tag `v0.2.0`、Release id `486568183`）；当时 Windows 两 EXE `0.2.0.0/0.2.0`、`NotSigned`，扩展 v0.3.2 已上传并内嵌 Apache 原文/声明，v0.2.1 复用同一 v0.3.2 资产（扩展源码 diff 为空；历史洁净重建本地 ignored 字节 `4c6a…` 非上传附件）。**历史 easyeda 示例许可待确认问题：v0.2.1 已删除旧 `tests/fixtures/eprj3-example` 独立目录并新增明确 MIT 派生 `mit-example`，但实测仍有 11 个派生 fixture 目录、265 个文件与旧无明确许可样例逐字节相同且无 NOTICE，残余风险发布后仍未清偿、待权利方确认/重派生；这不是旧权利方授权或所有历史清偿。真实 EDA 客户端 v0.3.2、独立干净 Windows 虚拟机、模型/REAL 最终验收未完成；历史旗舰 PNG 仍未清偿。** 本页是工程审计，不是法律意见。
> 实测来源、提交、文件哈希、修改声明与新包接口详见[第三方来源可核事实](THIRD_PARTY_PROVENANCE.md)。

## 1. 结论摘要与未决项

| 材料 | 可核事实 | 整改后状态/限制 |
|---|---|---|
| 项目自有代码与文档 | 根 `LICENSE`/扩展 `LICENSE`：MIT | 保留版权/许可；扩展中第三方模板按各自许可以下分列 |
| `typec-breath-led` fixture | 作者 `linxi27667/agent-eda-flow` @ `fb441236815e7c0d1c26ed79307064250c25a8cc`，子目录 `examples/case1-555-typec-breath-led/board_eprj3`，MIT，Copyright (c) 2026 Jeason Liu | 已统一 NOTICE/说明的作者 URL、revision 与全文；旧 `easyeda/agent-eda-flow` 仅作更正说明 |
| `mit-example`（v0.2.1 已发布版本的明确 MIT 派生样例） | 来源 `linxi27667/agent-eda-flow` @ `fb441236815e7c0d1c26ed79307064250c25a8cc`，经仓库 MIT `typec-breath-led` 派生；仅 10 个位号可见丝印 y 增加 100 mil，其他设计数据未改 | **许可明确为 MIT**（Copyright (c) 2026 Jeason Liu），新样例含完整 LICENSE/NOTICE 与逐文件 SHA256，见 [fixture NOTICE](../../tests/fixtures/mit-example/NOTICE.md)。当前旧 `tests/fixtures/eprj3-example` 已从发布树删除，不作为当前测试样例；不收回旧历史/不称旧许可已清偿 |
| 残留同源派生 fixtures（未清偿） | 专项代理实测当前仍存 11 个目录、265 个文件与旧无明确许可样例逐字节相同且无 NOTICE（`good-board`、`dfm-testpoint` 13/13；`dfm-annular`、`dfm-clearance`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、`dup-refdes`、`floating-net` 各 12/13；`drc-cases` 144；`multiboard-scope` 11） | **许可风险未闭合**：新增 MIT `mit-example` 与删除旧独立目录不消除这些派生文件的同源风险；须由 lead 另评重派生/替换/权利确认，不称已清偿或全部清零 |
| EDA 扩展模板 `easyeda-api-sdk` | v1.6.32，Apache-2.0；初始化清单精确锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`，本地 `.sdk-manifest.json` 与该提交逐字节一致；最终修改 `build/utils.ts`、`build/packaged.ts`（均加声明） | 精确 Apache 原文已在仓库及**已发布 v0.3.2 包内**（SHA256 `4822eb00…622e4`）；**旧冻结 v0.3.1 未内嵌**；v0.3.2 已随 v0.2.0 Release 上传（API digest `f0fa7dc0…bb1c38`），洁净 HEAD 重建本地 ignored 新字节 `4c6a8594…debd49bc` 非上传资产；真实 EDA 客户端 v0.3.2 复验未执行；见 §2.4 与[来源核对](THIRD_PARTY_PROVENANCE.md) §3.2 |
| Windows 便携版依赖 | 历史冻结包含旧声明；已发布 v0.2.0 Windows ZIP 由洁净 HEAD `caa6932…` 重建（`_build_info` dirty=false、两 EXE 版本资源0.2.0.0/0.2.0/产品名/公司正确、**NotSigned**；包内1230文件哈希/输入清单通过，仅当前CANDIDATE无PRE-INTEGRATION）；PyInstaller/Python/WebView 等见 §4及包内声明 | v0.2.0 ZIP 已上传 Release（SHA `c6a18232…beef6`），不是旧脏包；仍无有效签名，未做独立干净 Windows VM 最终验收；旧包文本保留历史；未把构建/包完整性通过扩称为全部法律/独立验收完成 |
| P01 gps_tracker | 代码 Apache-2.0、硬件 CERN-OHL-S-2.0、文档 CC-BY-4.0 | 当前不分发原始/改版设计源；仅报告与事实引用，不触发强互惠再分发的判断由发布方/法务确认，不声称获法律放行 |
| P02 STM32-Little-Key | MIT，Copyright (c) 2025-2026 LongGuann | 当前不分发设计源；若未来分发保留版权/许可 |
| P03 esp32s3-usb-devboard | CERN-OHL-S-2.0 | 当前不分发改版设计源；未来分发须准备完整对应源等义务 |
| `prompt-badge-4layer` 等真实工程/截图 | 上游无明确许可；当前 main/CC1 树已无旗舰布局 PNG，但 `rc3` 标签仍含 14 张、Git 历史保留 | **未清偿**：未改写历史、未撤回线上旧 Release；不能称已从所有归档清除 |
| 扩展 UI/项目原创截图 | 项目原创图按 MIT；界面含嘉立创 EDA 商标，仅说明兼容性 | 非官方产品/无背书；第三方界面与商标权利不主张为我方所有 |

### 1.1 当前开放的合规/分发事项

1. **旧 easyeda 示例及其派生残留的许可问题**：v0.2.1 已按发布负责人决策新增明确 MIT 的 `tests/fixtures/mit-example` 并删除旧 `tests/fixtures/eprj3-example` 独立目录；但专项实测仍有 11 个派生 fixture 目录、265 个文件与旧无明确许可样例逐字节相同且无 NOTICE，残余同源许可风险发布后仍未清偿、待权利方确认/重派生。旧权利方并未授权，历史 v0.2.0 附件/Git 历史未清除。不能把“新增 MIT 样例/删除独立旧目录”写成“当前已无旧字节/旧许可已获确认/所有风险已清零”。
2. **扩展新包许可传递与发布**：旧 v0.3.1 companion 只作旧发布补救。新 v0.3.2 已实际作为 v0.2.0 Release 附件发布（发布 digest `f0fa…1c38`），包内嵌 Apache 原文（10,882 B）与声明；洁净 HEAD 重跑 npm verify 通过、本地新字节 `4c6a…d49bc` 非上传资产。真实 EDA 客户端 v0.3.2 复验未执行，扩展广场上架未由本仓库宣称；旧 v0.3.1 不改称内嵌。
3. **历史旗舰 PNG**：当前版本移除不等于历史归档清除；`rc3` 标签/旧归档/可能缓存的副本仍存在。是否取得授权或撤回/替换旧归档是 lead/权利方决策，本次无外部操作。
4. **强互惠设计与商标说明性使用**：继续保守不分发 P01/P03 衍生设计源；精确边界如需法律定论由主办方/律师确认，不写“已获法务确认”。

## 2. 逐项依据

### 2.1 项目自有部分

- 作者：eprj3-doctor contributors（扩展 LICENSE 署名含 naixi000777）；来源本仓库；自有代码/文档/脚本 MIT。
- 历史 CC1、已发布 v0.2.0 与已发布 v0.2.1 身份分开；v0.2.1 含运行时、测试、CI/打包和文档/许可修复，不是仅 docs-only；旧冻结附件不改写、标签不重写。

### 2.2 `typec-breath-led`

- 固定 revision、许可与原文见 [fixture NOTICE](../../tests/fixtures/typec-breath-led/NOTICE.md) 及 [real-projects-manifest](../real-projects-manifest.json) 的 `case1-555` 记录。
- 原始工程用于只读测试；A/B/C/D/control 变体由脚本运行时在临时/用户数据目录派生，不另行 vendor。Windows 冻结包内 `samples/typec-breath-led/NOTICE.md` 属于旧附件，其文本不能由本次仓库更新伪称已改；新构建时由打包代理带入新 NOTICE。

### 2.3 `mit-example`（当前发布版本）与历史 `eprj3-example`

- 新增样例为 [tests/fixtures/mit-example NOTICE](../../tests/fixtures/mit-example/NOTICE.md)：来源为 MIT `typec-breath-led`/`agent-eda-flow @ fb4412…a8cc`，自包含派生，仅 10 个位号的可见 Designator 丝印 y 增加 100 mil 以离开焊盘，其他数据保持一致；原始 `typec-breath-led` 不改。新目录逐文件哈希和 MIT 全文可来自 Notice 直接核对，详见[来源事实](THIRD_PARTY_PROVENANCE.md) §2.2。
- 旧 `tests/fixtures/eprj3-example`（`easyeda/easyeda-eprj3-format @211ebee…`，12/13 一致、原 `ecfg` 有 `ticket:2` 修改、许可待确认）已从 v0.2.1 发布树删除，专项测试引用改到 MIT 样例；旧历史 Notice 仅属过去版本，不指向当前文件。**但当前树仍有 11 个派生 fixture 目录、265 个文件与旧无明确许可样例逐字节相同且无 NOTICE（明细见[来源事实](THIRD_PARTY_PROVENANCE.md) §2.2），残余许可风险发布后仍未清偿、待权利方确认/重派生；不称当前发布版本所有 fixture 都有明确许可。**
- `easyeda-format-skill` 仍是可选的格式校验工具来源，其自身 LICENSE 为 MIT（[其原文](licenses/MIT-easyeda-format-skill.txt)）；这只能说明该工具仓库的许可，不能证明旧 `easyeda-eprj3-format` 示例按 MIT 授权。旧审计混淆两者，已更正。
- 其余派生夹具/项目修改的测试逻辑仍为项目自有或按各自 Notice；不宣称 MIT 新样例为上游原样。

### 2.4 EDA 扩展模板与自有代码

- 作者/来源：模板 `easyeda-api-sdk`（JLCEDA/EasyEDA，Apache-2.0）；扩展自有 `src/` 等为项目 MIT。
- 模板清单生成锚与逐文件比较见 [第三方来源可核事实](THIRD_PARTY_PROVENANCE.md)。初始化清单的精确提交是 `4a474e7299f604e636ec97c11627cd5b69bf64b3`；审计时 HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。最终本地 `build/`+`config/` 12 文件中 10 个与该 HEAD 字节一致，修改为 `build/utils.ts`（2,907 B、SHA256 `0af2c307…05d43f`：目录确保修复加顶部修改声明）与 `build/packaged.ts`（2,059 B、SHA256 `23db5356…8df3ec`：顶部声明加打包前必需许可/声明校验）。其中 4 个文件是较晚上游提交引入，不冒充初始模板所含；早期「仅 utils 2,620 B」记录已过时。
- 精确 Apache 文本 `licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt` 为上游 LICENSE 原文（10,882 B、SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`）。根独立的 `licenses/Apache-2.0.txt` 是 11,357 B 的标准附录版，不应把两者哈希混写。
- 审计 HEAD 未发现上游 NOTICE；只对已查 revision 作事实陈述。保留版权、许可全文，对修改给予显著声明；新包自行携带许可文本，不靠外链/companion 替代。**已发布 v0.3.2**（`eprj3-doctor_v0.3.2.eext`，69,382 B，**GitHub API digest `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`**）实测 16 文件+6 目录项，根含 `LICENSE` 与 `THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt` 与上游原文逐字节一致；旧错误路径不在包内。**洁净 HEAD `caa6932` 重建**：`npm.cmd ci` exit0，`npm.cmd run verify` exit0（legacy22/22、fix-menu26/26、Chrome iframe18/18、mutation4/4：FIX-21变体21/26 exit1、FIX-20变体14/18 exit1；lint exit0、根契约unittest6/6，扩展代理报告、文档代理未重跑）；本地 ignored 新 `.eext` 同69,382 B、SHA256 `4c6a859403cac95ef0bbe0beccc50b032c3d43a28674737bc9653b67debd49bc`，JSZip 当前时间戳导致 ZIP 容器非字节可复现，**本地当前文件是 `4c6a…`，已上传 Release 附件是 `f0fa…`**。旧 v0.3.1 附件未撤；真实 EDA 客户端 v0.3.2 未复验，扩展广场上架未宣称。

### 2.5 历史冻结 Windows 包/构建依赖

历史 CC1 包内声明曾列（不表示本次重验或重新分发源码）：PyInstaller 6.22.3（GPL-2.0-or-later + bootloader exception）、pyinstaller-hooks-contrib 2026.11、pywebview 6.2.1（BSD-3-Clause）、pythonnet/typing_extensions、clr_loader/cffi/pycparser、proxy_tools/bottle、altgraph/pefile/pywin32-ctypes/packaging、pillow（仅构建期）、tkinterdnd2+tkdnd、Python 3.11.9、Tcl/Tk 8.6、VCRUNTIME140.dll 与系统 WebView2。各自版权/许可以对应上游文本和实际新包清单为准；禁止删除包内许可文件。新版本构建应重新生成并核验依赖清单与文本（由 packaging 代理负责），本页不声称新包已完成。

### 2.6 界面、商标与图像

扩展 `images/logo.png`、`banner.jpg` 为项目构建资源，按项目 MIT；扩展验收截图含嘉立创 EDA 客户端界面/品牌，仅说明兼容性与真实操作，不表示官方背书、不单独主张第三方 UI/商标权。公开新入口继续声明「第三方开源工具，非嘉立创官方产品」；说明性使用边界如需确定意见由法务确认。

### 2.7 Project REAL 三方工程与历史图

- P01/P02/P03 作者、URL、固定 revision 与许可见 [第三方声明](../../THIRD_PARTY_NOTICES.md)；当前公开的是研究报告/加工结果/来源索引，原始改版设计源不随仓库分发，REAL 展示包是否完整/可复现见[当前状态](../RELEASE_STATUS.md)。
- 无明确许可的 `prompt-badge-4layer`：当前 `main`/`competition-rc1` 树无相关 PNG；`rc3` 树仍含 14 张（列表及 `git ls-tree` 复核见来源核对 §4），Git 历史保留。不得再写「第二轮已关闭、不再阻断」「15 张已全部清偿」；实际跟踪数按 `git ls-tree` 为 14，旧文中 `studio-flagship-2mm.png` 不在 rc3 树，不把它当作已核归档计数。公开现行材料保持不引用这些图；旧归档风险向 lead/发布负责人回报。

## 3. 分发范围分类（保守）

1. 自有 MIT 源码与测试脚本：按根 `LICENSE` 分发并保留第三方署名。
2. 仓库内当前 fixture：`typec-breath-led` 与新增 `mit-example` 有明确 MIT 来源/Notice/全文；但另有 11 个派生目录、265 个文件与旧无明确许可样例逐字节相同且无 NOTICE，残余同源风险发布后仍未清偿、待权利方确认/重派生。历史 `eprj3-example` 独立目录已不在当前树，不把新增 MIT 样例或删除目录写成已取得旧授权/当前已无旧字节/全部风险清零。
3. Project REAL 研究展示：只含报告、统计、来源索引；不含冻结规格/基线、交付/原始 logs 与官方原始回执，不能宣称全量复现。
4. 扩展源码：自有 MIT + Apache-2.0 模板；修改已记录；新二进制包内嵌全文为新版本门禁。

## 4. 随仓库提供的许可文本

- `licenses/MIT-agent-eda-flow.txt`（对应作者 linxi27667/agent-eda-flow）
- `licenses/MIT-easyeda-format-skill.txt`（对应格式工具仓库自身，不覆盖 easyeda-eprj3-format 示例）
- `licenses/MIT-STM32-Little-Key.txt`
- `licenses/Apache-2.0.txt`（标准附录版）
- `licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`（上游扩展模板精确原文）
- `licenses/Apache-2.0-gps_tracker-code.txt`、`licenses/CERN-OHL-S-2.0.txt`、`licenses/CERN-OHL-S-2.0-esp32s3-usb-devboard.txt`、`licenses/CC-BY-4.0.txt`

## 5. 后续/外部动作（已发布与仍未执行项分开）

- 旧 easyeda 示例的当前发布版本处置已落地一部分：删除独立旧目录并新增 MIT 派生 `mit-example`、相关专项测试迁移；v0.2.1 冻结树全量验证与发布事实见[发布状态](../RELEASE_STATUS.md)。但 11 个残留同源派生 fixture 目录/265 文件发布后仍未清偿，须由权利方确认或 lead 另评重派生/替换。旧权利方确认、历史 v0.2.0 附件与 Git 历史并未消除。历史旗舰图实际授权或旧归档处置仍未清偿，不能只改文字或仅删当前副本。
- 扩展 v0.3.2 已上传为 v0.2.0 Release 资产并内嵌原文/声明，旧 v0.3.1 不改称已内嵌；洁净 HEAD 重建自测通过，本地新字节 `4c6a…` 与上传附件 digest `f0fa…` 区分记录（事实见 §2.4）。**尚未做**：真实 EDA 客户端 v0.3.2 复验、扩展广场上架（本仓库不宣称）。
- 历史 v0.2.0 packaging 曾在洁净 HEAD 重建 Windows ZIP、带入版本资源/许可文本/包完整性校验并上传；当时两 EXE `NotSigned`，未做独立干净 Windows 虚拟机最终验收；旧 Release 正文已加替代/缺陷声明且旧附件未撤。v0.2.1 已发布 unsigned prerelease（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id `486652121`），两 EXE 实测 `NotSigned`、签名不列为目标；已发布资产/验证见[发布状态](../RELEASE_STATUS.md)。若未来取得证书/再发版，须另行实测更新真实 hash，不改已上传 v0.2.0/v0.2.1 资产。
- 法务问题保留为开放项，不作「已清偿」断言。

#嘉立创EDA AI生态热身赛
