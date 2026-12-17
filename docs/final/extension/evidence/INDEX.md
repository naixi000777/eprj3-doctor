# 公开精选验收证据（v0.3.1）

> **历史口径（发布回填）：** 下列目录/截图/哈希是旧 v0.3.1 项目方历史验收材料，不是 v0.3.2 的验收/重跑目录；旧包未内嵌 Apache 全文。**v0.3.2 已随 v0.2.0 unsigned Pre-release 发布**：Release 附件 69,382 B、SHA256 `f0fa7dc0…bb1c38`（GitHub API digest）；洁净 HEAD `caa6932` 重跑 npm verify exit0 并把本地 ignored 包覆盖为同大小新字节 `4c6a8594…debd49bc`（JSZip时间戳非确定性，非上传资产）。已解包核验包内含 `LICENSES/Apache-2.0.txt` 原文10,882 B与声明；扩展代理回归报告见当前状态。**真实 EDA 客户端 v0.3.2 未复验、扩展广场上架未宣称**，不把本地重建写成上传资产或客户端/法务全部认证。见[发布与证据状态](../../../RELEASE_STATUS.md)、[第三方来源事实](../../../legal/THIRD_PARTY_PROVENANCE.md)。

> 本目录为公开发行候选中的 EDA 扩展验收证据子集，供评委/用户查阅。
> **来源**：冻结 v0.3.1 扩展独立验收（真实客户端嘉立创EDA专业版 V4.1.123）。
> 全量 147 文件中有未脱敏运行记录，不在公开仓库分发；本目录保留可公开的 10 份 acceptance 与 10 张截图。

## 脱敏说明

-  acceptance JSON 的 `meta.projectPath` 字段已脱敏：原本机绝对路径前缀 → 相对 fixture 标识 `tmp-eprj3-ext/projects/…`（与 `scripts/acceptance/build-inputs.mjs` 约定一致）。
- **仅改路径字段**；`verdict` / `assertions` / 快照哈希 / 其余数据一律未动（逐文件 JSON 对照核验通过）。
- 8 处脱敏（01/02/03/04/04b/05/06/07）；08/12 的 projectPath 本为 `(bare editor)`/`(empty)`，无本机路径。
- 原始未脱敏版不在公开仓库分发；公开目录仅保留脱敏后的精选证据。

## 核验结论

- 精选 acceptance：**10 份**（逻辑级验收案例 01/02/03/04/04b/05/06/07/08/12）。
- 精选截图：**10 张**（关键验收截图）。
- verdict 与原始一致：**是**；断言与原始一致：**是**；除 projectPath 外数据一致：**是**；无本机绝对路径残留：**是**。
- 截图与冻结原始证据逐字节一致：**是**。
- 总体核验：**PASS**。

## 逐文件 SHA256

### acceptance/（脱敏后）

| 文件 | 字节 | SHA256 | verdict |
|---|---|---|---|
| acceptance/01-good-board.json | 58328 | `D7C562320ED107650634A415A92DBD8A03B86CE7DE131F2DAF80E276C73E27AA` | PASS |
| acceptance/02-flagship-api.json | 56648 | `F76AC174216518D2308F12114D245D5ADF2AFDAC8BA942F61C39F588F325528F` | PASS |
| acceptance/03-schematic-only.json | 7333 | `7FA2DA23EA8AEB6C79F096F25C1C1F97F37A0518E48AF9F4EEDFD11298DB0F8C` | PASS |
| acceptance/04b-same-board-dup.json | 91056 | `8A3D32DA4CB5AAFBDC324D87C56D00CC809D366460C83A15FA3D8B47A4D81FC0` | PASS |
| acceptance/04-multiboard.json | 112497 | `65A36FD9FAA4816E1EFDA09EEB8A56F9600D32B4580D8193F48B454E180855E5` | PASS |
| acceptance/05-missing-designator.json | 94852 | `F573DD4A7CA1F37696CB7E815D326260C2023DDCF450343E64CCD168CB2E59FA` | PASS |
| acceptance/06-missing-supplier.json | 124172 | `CDD54AF69C378EA558EF31326234AD181ED6A73795B051268C8D640878FBD918` | PASS |
| acceptance/07-material-r1.json | 9963 | `4FF51AE56A1386C17C0A9A338FB466D9EE9B140AF6283FA2117B88F1D6A84608` | PASS |
| acceptance/08-bare-editor.json | 2250 | `AFFD0EFBB6F7F4438A8D32DEFA8870449109AA858AB1435003471DBCF9667517` | PASS |
| acceptance/12-empty-getall.json | 3498 | `A82E28063729D395BCD031921D9416643D2EE005E166F92696B9A1C8598F015E` | PASS |

### screenshots/

| 文件 | 字节 | SHA256 |
|---|---|---|
| screenshots/02-advanced-menu.png | 57190 | `011A083149F201EC6F4AAA04153E974044F849F0F06EECBC2CEA6BCBF619332A` |
| screenshots/03-extension-manager.png | 108138 | `F946A332D7B0C946D2D0DE76551C9EBAD28022B838C5D114E8EA16313DB6B2D4` |
| screenshots/11-installed-tab.png | 63968 | `8071F198E76A2E1225E8E8DD7E9A59C73F10018E284C425C4DFF0EDA13476C2A` |
| screenshots/38-submenu-8items.png | 174891 | `546C9582E4EF74DDF852E3A5ABEBFB9A26417D7B9CEF0C6656C0347AAD254A9A` |
| screenshots/48-panel-inline.png | 176418 | `34A0B4F1E4EBB2113A0156414D9C54EC1957B2BD53D8220D51B70E05A6AABFCB` |
| screenshots/49-r1-error.png | 175975 | `85CBAA8FD26E18D5A60646EA9A0FAF4F247E6B0CEE4E8E35583ECD4938E438A3` |
| screenshots/56-r1-030-mfr-evidence.png | 169376 | `0925EFCCDBD6764A52B8E27446D9528D2F163C9AA0762DF327E093BDF49CFC0D` |
| screenshots/58-not-ready-display.png | 217488 | `2298287A0EBE7480EC8C134AA0414806186FE34BDF1345B2814EE34842FF6DBD` |
| screenshots/59-import-031-dialog.png | 148584 | `27B6F8AE56FD066847E285C6930155357DCE4692D3F90218FF3DAEE22CEFDDBA` |
| screenshots/60-locate-031-readback.png | 160162 | `0694FEE23989228A811D933664E96E2A70B5422C684CBA13785B5597C621E587` |

## 覆盖的关键验收行为

- 01 正常PCB 0 错误；02 旗舰 R1 MATERIAL 错误；03 纯原理图守卫；04 多Board 跨板同名不误报；04b 同板重复才报；05 缺位号 E002；06 缺C号 W002（尊重BOM）；07 采购身份不一致独立证据；08 无工程守卫；12 空值/失败不崩溃。
- 截图：菜单/导入/面板/R1错误/制造商反查证据/未就绪红字/v0.3.1 定位回读。

> 行为核对表见 `docs/final/extension/VERIFIED_BEHAVIORS.md`；全量证据（含 raw API 输出、一致性对照、其余截图）不在公开仓库分发。
