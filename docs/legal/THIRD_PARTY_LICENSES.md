# 第三方许可、来源与再分发审计（整改后记录）

> **状态口径：** 本页记录 CC1 历史发行时的审计事实及本次文档/来源整改结果；历史冻结附件未因本页改写。记录时修复源码已升 **0.2.0**、集成候选本地离线验证 PASS（867/865/2 skip）；Windows 两个 EXE 本地实构候选版本资源 0.2.0.0/0.2.0、仍 `NotSigned`；扩展本地候选 v0.3.2 已内嵌 Apache 原文/声明并自测。**全部尚未 commit/上传/发布；真实 EDA 客户端 v0.3.2、干净 Windows 虚拟机、模型/REAL 最终验收仍未完成**，见[当前发布与证据状态](../RELEASE_STATUS.md)。本页是工程审计，不是法律意见；权利方确认、法务意见与外部平台操作没有被本页代替。
> 实测来源、提交、文件哈希、修改声明与新包接口详见[第三方来源可核事实](THIRD_PARTY_PROVENANCE.md)。

## 1. 结论摘要与未决项

| 材料 | 可核事实 | 整改后状态/限制 |
|---|---|---|
| 项目自有代码与文档 | 根 `LICENSE`/扩展 `LICENSE`：MIT | 保留版权/许可；扩展中第三方模板按各自许可以下分列 |
| `typec-breath-led` fixture | 作者 `linxi27667/agent-eda-flow` @ `fb441236815e7c0d1c26ed79307064250c25a8cc`，子目录 `examples/case1-555-typec-breath-led/board_eprj3`，MIT，Copyright (c) 2026 Jeason Liu | 已统一 NOTICE/说明的作者 URL、revision 与全文；旧 `easyeda/agent-eda-flow` 仅作更正说明 |
| `eprj3-example` 及派生 fixture | 实际来自 `easyeda/easyeda-eprj3-format` `example/eprj3-example` @ `211ebee8cb269a7c7b05950e4f9f1d443b293859`；12/13 原始字节一致，一处 `DOCHEAD` 加 `"ticket":2` 并小写文件名 | **许可待权利方确认**：该 revision 无 LICENSE；不能把 `easyeda-format-skill` 的 MIT 套过来；已加 fixture NOTICE，不称已获许可/已清偿 |
| EDA 扩展模板 `easyeda-api-sdk` | v1.6.32，Apache-2.0；初始化清单精确锚 `4a474e7299f604e636ec97c11627cd5b69bf64b3`，本地 `.sdk-manifest.json` 与该提交逐字节一致；最终修改 `build/utils.ts`、`build/packaged.ts`（均加声明） | 精确 Apache 原文已在仓库（SHA256 `4822eb00…622e4`）；**旧冻结 v0.3.1 未内嵌**；**新候选 v0.3.2 已本地构建**，ZIP 内嵌原文/声明并自测，尚未发布或真实 EDA 复验；候选事实见 §2.4 与[来源核对](THIRD_PARTY_PROVENANCE.md) §3.2 |
| Windows 便携版依赖 | 历史冻结包内含第三方许可声明；新版本地构建候选（安全/打包代理报告版本资源0.2.0.0/0.2.0、NotSigned）仍须由 packaging 重新核验依赖许可清单；PyInstaller/Python/WebView 等见 §4 | 旧包文本保留；本地候选未签名、未上传正式 Release；不把旧包或本地候选当已发布修复版；正式发布所需许可文本/依赖声明按新包实际内容复核 |
| P01 gps_tracker | 代码 Apache-2.0、硬件 CERN-OHL-S-2.0、文档 CC-BY-4.0 | 当前不分发原始/改版设计源；仅报告与事实引用，不触发强互惠再分发的判断由发布方/法务确认，不声称获法律放行 |
| P02 STM32-Little-Key | MIT，Copyright (c) 2025-2026 LongGuann | 当前不分发设计源；若未来分发保留版权/许可 |
| P03 esp32s3-usb-devboard | CERN-OHL-S-2.0 | 当前不分发改版设计源；未来分发须准备完整对应源等义务 |
| `prompt-badge-4layer` 等真实工程/截图 | 上游无明确许可；当前 main/CC1 树已无旗舰布局 PNG，但 `rc3` 标签仍含 14 张、Git 历史保留 | **未清偿**：未改写历史、未撤回线上旧 Release；不能称已从所有归档清除 |
| 扩展 UI/项目原创截图 | 项目原创图按 MIT；界面含嘉立创 EDA 商标，仅说明兼容性 | 非官方产品/无背书；第三方界面与商标权利不主张为我方所有 |

### 1.1 当前开放的合规/分发事项

1. **easyeda 示例许可**：需权利方澄清/授权，或由发布负责人决定用有明确许可的自研/合成 fixture 替换并重跑。文本更正和 NOTICE 不消除权利不确定性。
2. **扩展新包许可传递与发布**：冻结 v0.3.1 既有 Release 的独立许可 companion 只作旧发布补救；新本地候选 v0.3.2 已由 extension-fixes 内嵌 Apache 原文（10,882 B、SHA 同上游）与声明并构建自测，文档代理已核 ZIP 条目/哈希。仍需 lead 实际纳入发布/平台分发及真实 EDA 客户端复验；未实际发布/复验前不称已上架或客户端已验证，旧 v0.3.1 不改称内嵌。
3. **历史旗舰 PNG**：当前候选移除不等于历史归档清除；`rc3` 标签/旧归档/可能缓存的副本仍存在。是否取得授权或撤回/替换旧归档是 lead/权利方决策，本次无外部操作。
4. **强互惠设计与商标说明性使用**：继续保守不分发 P01/P03 衍生设计源；精确边界如需法律定论由主办方/律师确认，不写“已获法务确认”。

## 2. 逐项依据

### 2.1 项目自有部分

- 作者：eprj3-doctor contributors（扩展 LICENSE 署名含 naixi000777）；来源本仓库；自有代码/文档/脚本 MIT。
- 历史 CC1 与当前修复开发线身份分开；本次只改文档/测试/Notice，不改变旧冻结附件或重写标签。

### 2.2 `typec-breath-led`

- 固定 revision、许可与原文见 [fixture NOTICE](../../tests/fixtures/typec-breath-led/NOTICE.md) 及 [real-projects-manifest](../real-projects-manifest.json) 的 `case1-555` 记录。
- 原始工程用于只读测试；A/B/C/D/control 变体由脚本运行时在临时/用户数据目录派生，不另行 vendor。Windows 冻结包内 `samples/typec-breath-led/NOTICE.md` 属于旧附件，其文本不能由本次仓库更新伪称已改；新构建时由打包代理带入新 NOTICE。

### 2.3 `eprj3-example` 与派生 fixture

- 见 [fixture NOTICE](../../tests/fixtures/eprj3-example/NOTICE.md)：固定 `211ebee8…3859`、13 文件逐项哈希、一处实际修改、许可待确认。
- `easyeda-format-skill` 仍是可选的格式校验工具来源，其自身 LICENSE 为 MIT（[其原文](licenses/MIT-easyeda-format-skill.txt)）；这只能说明该工具仓库的许可，不能证明另一个 `easyeda-eprj3-format` 仓库的示例按 MIT 授权。旧审计混淆两者，已更正。
- 派生的 `good-board`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、DFM/DRC 夹具等应理解为项目修改的测试派生，不宣称为上游原样。

### 2.4 EDA 扩展模板与自有代码

- 作者/来源：模板 `easyeda-api-sdk`（JLCEDA/EasyEDA，Apache-2.0）；扩展自有 `src/` 等为项目 MIT。
- 模板清单生成锚与逐文件比较见 [第三方来源可核事实](THIRD_PARTY_PROVENANCE.md)。初始化清单的精确提交是 `4a474e7299f604e636ec97c11627cd5b69bf64b3`；审计时 HEAD `a74bb5bc2646dc3f9a43dd8f24c33937cf01a5f0`。最终本地 `build/`+`config/` 12 文件中 10 个与该 HEAD 字节一致，修改为 `build/utils.ts`（2,907 B、SHA256 `0af2c307…05d43f`：目录确保修复加顶部修改声明）与 `build/packaged.ts`（2,059 B、SHA256 `23db5356…8df3ec`：顶部声明加打包前必需许可/声明校验）。其中 4 个文件是较晚上游提交引入，不冒充初始模板所含；早期「仅 utils 2,620 B」记录已过时。
- 精确 Apache 文本 `licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt` 为上游 LICENSE 原文（10,882 B、SHA256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`）。根独立的 `licenses/Apache-2.0.txt` 是 11,357 B 的标准附录版，不应把两者哈希混写。
- 审计 HEAD 未发现上游 NOTICE；只对已查 revision 作事实陈述。保留版权、许可全文，对修改给予显著声明；新包自行携带许可文本，不靠外链/companion 替代。**本地候选 v0.3.2**（`extensions/lceda/build/dist/eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`）实测 16 文件+6 目录项，根含 `LICENSE` 与 `THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt` 与上游原文逐字节一致；旧错误路径不在包内。`package.json`/`extension.json`/`package-lock.json` 版本均 0.3.2；扩展代理报告 `npm run verify` legacy22/22、menu26/26、browser18/18、mutation4/4 全绿及 unittest6/6（文档代理未重跑）。候选未上传 Release/扩展广场、真实 EDA 客户端 v0.3.2 复验未执行；旧线上 v0.3.1 附件未被本仓库撤回。

### 2.5 历史冻结 Windows 包/构建依赖

历史 CC1 包内声明曾列（不表示本次重验或重新分发源码）：PyInstaller 6.22.3（GPL-2.0-or-later + bootloader exception）、pyinstaller-hooks-contrib 2026.11、pywebview 6.2.1（BSD-3-Clause）、pythonnet/typing_extensions、clr_loader/cffi/pycparser、proxy_tools/bottle、altgraph/pefile/pywin32-ctypes/packaging、pillow（仅构建期）、tkinterdnd2+tkdnd、Python 3.11.9、Tcl/Tk 8.6、VCRUNTIME140.dll 与系统 WebView2。各自版权/许可以对应上游文本和实际新包清单为准；禁止删除包内许可文件。新版本构建应重新生成并核验依赖清单与文本（由 packaging 代理负责），本页不声称新包已完成。

### 2.6 界面、商标与图像

扩展 `images/logo.png`、`banner.jpg` 为项目构建资源，按项目 MIT；扩展验收截图含嘉立创 EDA 客户端界面/品牌，仅说明兼容性与真实操作，不表示官方背书、不单独主张第三方 UI/商标权。公开新入口继续声明「第三方开源工具，非嘉立创官方产品」；说明性使用边界如需确定意见由法务确认。

### 2.7 Project REAL 三方工程与历史图

- P01/P02/P03 作者、URL、固定 revision 与许可见 [第三方声明](../../THIRD_PARTY_NOTICES.md)；当前公开的是研究报告/加工结果/来源索引，原始改版设计源不随仓库分发，REAL 展示包是否完整/可复现见[当前状态](../RELEASE_STATUS.md)。
- 无明确许可的 `prompt-badge-4layer`：当前 `main`/`competition-rc1` 树无相关 PNG；`rc3` 树仍含 14 张（列表及 `git ls-tree` 复核见来源核对 §4），Git 历史保留。不得再写「第二轮已关闭、不再阻断」「15 张已全部清偿」；实际跟踪数按 `git ls-tree` 为 14，旧文中 `studio-flagship-2mm.png` 不在 rc3 树，不把它当作已核归档计数。公开现行材料保持不引用这些图；旧归档风险向 lead/发布负责人回报。

## 3. 分发范围分类（保守）

1. 自有 MIT 源码与测试脚本：按根 `LICENSE` 分发并保留第三方署名。
2. 仓库内 fixture：`typec-breath-led` MIT 已核；`eprj3-example` 及其派生中第三方表达的再分发仍待权利方确认，不称许可已闭合。
3. Project REAL 研究展示：只含报告、统计、来源索引；不含冻结规格/基线、交付/原始 logs 与官方原始回执，不能宣称全量复现。
4. 扩展源码：自有 MIT + Apache-2.0 模板；修改已记录；新二进制包内嵌全文为新版本门禁。

## 4. 随仓库提供的许可文本

- `licenses/MIT-agent-eda-flow.txt`（对应作者 linxi27667/agent-eda-flow）
- `licenses/MIT-easyeda-format-skill.txt`（对应格式工具仓库自身，不覆盖 easyeda-eprj3-format 示例）
- `licenses/MIT-STM32-Little-Key.txt`
- `licenses/Apache-2.0.txt`（标准附录版）
- `licenses/LICENSE-easyeda-api-sdk-Apache-2.0.txt`（上游扩展模板精确原文）
- `licenses/Apache-2.0-gps_tracker-code.txt`、`licenses/CERN-OHL-S-2.0.txt`、`licenses/CERN-OHL-S-2.0-esp32s3-usb-devboard.txt`、`licenses/CC-BY-4.0.txt`

## 5. 后续/外部动作（已完成候选构建与仍未执行项分开）

- 权利方确认 easyeda 示例再分发或替换；历史旗舰图实际授权或旧归档处置，不能只改文字。
- 扩展代理已完成本地候选 v0.3.2 内嵌原文、修改/第三方声明、重建与自测（事实见 §2.4；旧 v0.3.1 不改称已内嵌）。**尚未做**：lead/发布负责人实际附到 Release/扩展广场、真实 EDA 客户端复验、若后续洁净重建则重新登记发布附件哈希；这些未被记为已发布或已复验。
- packaging 在新 Windows 包带入新第三方声明与许可文本、PE 版本资源与代码签名（有证书才可写签名有效）；发布后再更新外部发行页。
- 法务问题保留为开放项，不作「已清偿」断言。

#嘉立创EDA AI生态热身赛
