# eprj3-doctor 离线解析器 × 嘉立创EDA专业版客户端 交叉验证报告

> **历史归档说明：** 本报告是 2026-12-16 RC1/RC2 时点以旧 `tests/fixtures/eprj3-example` 为载体的历史实测，不是 v0.2.0 或 v0.2.1 的独立验证。v0.2.1 发布树已删除 `tests/fixtures/eprj3-example` 独立目录，专项测试改用明确 MIT 派生的 `tests/fixtures/mit-example`；下文命令/路径/样本名中的 `eprj3-example`、`tests/fixtures/eprj3-example` 均为历史记录，**不可按当前仓库路径原样重跑**。同源派生夹具许可风险仍属 v0.2.1 发布后未清偿项，见[第三方声明](../THIRD_PARTY_NOTICES.md)。本报告不据旧样例重新认证当前版本。

- **验证日期**：2026-12-16
- **验证对象**：`eprj3-doctor` 离线解析器 `src/eprj3_doctor/project_parser.py`（`parse_eprj3_project`）的 `summary` 统计口径
- **基准工程**：`tests/fixtures/eprj3-example`（客户端仅打开其临时副本，原件零接触）
- **参照客户端**：嘉立创EDA专业版（JLCEDA Pro / `lceda-pro`）桌面客户端内置 CLI
- **方法依据**：`<workspace>\easyeda-cli-skill\SKILL.md`（先检测安装；命令/API 一律以本机 `--help` 与 `doc` 实时输出为准；渐进式查询；异步 API 等待屏障；用完关闭自建会话）
- **总体结论**：**9 项核心指标全部一致**。在正确取数口径下，离线解析器统计与客户端 4.1.123 实测逐项吻合；唯一需要记录的口径差异（`allSchematicPages=true` 会纳入仿真文档）经源码与逐页计数证实，属客户端 API 统计范围问题，**非解析器缺陷**。全程无阻塞。

---

## 1. 客户端环境（检测脚本实测）

检测命令：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File <workspace>\easyeda-cli-skill\scripts\detect-easyeda-cli.ps1 -Text
```

| 项目 | 实测值 |
| --- | --- |
| 发行版 | `lceda-pro`（mainland，嘉立创EDA专业版 / JLCEDA Pro） |
| 安装目录 | `<lceda-install>` |
| 可执行文件 | `<lceda-install>/lceda-pro.exe` |
| 客户端版本（`--help` 头） | `JLCEDA Pro 4.1.123.e61f456f` |
| buildId（安装目录 version 文件） | `v41.2.1-jlc-sa-win-x64.6` |
| 在 PATH 上 | 是 |
| CLI 可用 | 是 |
| 编辑器运行时版本（`sys_Environment.getEditorCurrentVersion()`） | `4.1.123` |
| `isClient()` / `isJLCEDAProEdition()` | `true` / `true` |
| bridge endpoint（`doctor`） | `JLCEDAPro295c6f61` |
| bridgeVersion / versionMatch（打开工程后） | `4.1.123.e61f456f` / `true` |
| 运行模式（`mode query`） | `ONLINE`（桌面客户端在线模式，CLI 全模式可用） |

- 打开工程前 `doctor` 为 `connected:false`（无编辑器运行）；`open` 后 `connected:true`、`versionMatch:true`。
- 本次以 `--headless true` 打开副本，**未出现登录弹窗或任何需要人工交互的 GUI 步骤**，`open` 695 ms 返回会话 ID。
- 会话：`ba3664b7-e4b5-422a-87dc-02d9d01edff9`（`origin:cli`，`headless:true`，路径指向临时副本）。

> Windows 注意事项（已遵循）：PowerShell 直接 `$x = & lceda-pro ...` 捕获不到 stdout，本次全部经 `| Out-String` 管道捕获并落盘留证。

## 2. fixture 副本与打开方式

为避免客户端双向同步写回污染原件，先完整复制再打开副本：

```powershell
Copy-Item -Recurse -Force <workspace>\eprj3-doctor\tests\fixtures\eprj3-example <workspace>\tmp-eda\eprj3-example
```

```powershell
lceda-pro open --path <workspace>/tmp-eda/eprj3-example/eprj3-example.eprj3 --headless true
```

副本 13 个文件齐全（3 张原理图页 P1/P2/P3、2 个仿真页 Simulide1/NGspice1、1 个 PCB、1 个面板、清单/配置/变体/说明）。

## 3. 实际使用的关键命令与 API

命令族由本机 `--help` 实时发现（`open / session(list|close|abort) / invoke / doctor / mode / doc(api|external|format) / format(validate) / functions / activate / stop`）。`doc api` 按 `--search → --class-name → --method-name` 渐进查询，未做全命名空间 dump。

| 用途 | 命令 / API（均经本机 `doc api` 核对签名后调用） |
| --- | --- |
| 工程/文档树 | `dmt_Project.getCurrentProjectInfo`、`dmt_Schematic.getAllSchematicsInfo`、`dmt_Schematic.getAllSchematicPagesInfo`、`dmt_Pcb.getAllPcbsInfo` |
| 打开/激活/就绪 | `dmt_EditorControl.openDocument`、`activateDocument`、`waitForDocumentReady`、`getSplitScreenTree` |
| 一致性屏障 | `sch_Document.waitForAllDocsConsistent({timeoutMs:60000})` → `{ok:true, timeout:false}` |
| 原理图器件计数 | `sch_PrimitiveComponent.getAll(componentType?, allSchematicPages?)`，类型枚举 `part/sheet/netflag/...`（`ESCH_PrimitiveComponentType`） |
| 原理图网表 | `sch_Netlist.getNetlist('JLCEDA')`（JSON，网络在 `components{}.pinInfoMap`）、`getNetlist('Protel2')`（文本，按网络分块） |
| PCB 元件/焊盘 | `pcb_PrimitiveComponent.getAll`、`pcb_PrimitiveComponent.getAllPinsByPrimitiveId`、`pcb_PrimitivePad.getAll` |
| PCB 走线 | `pcb_PrimitiveLine.getAll`、`pcb_PrimitiveArc.getAll`、`pcb_PrimitiveVia.getAll` |
| PCB 网络 | `pcb_Net.getAllNetsName` |
| 关闭会话 | `lceda-pro session close --session <id> --destroy true` |

invoke 一律走 `--code-file`（脚本存于 `<workspace>\tmp-eda\invoke1.js … invoke4.js`），避免命令行长度限制；每次先查 `ok`，再校验 `value`。

离线对照值取数（**未走 cli.py**，直接调用稳定的 `project_parser`）：

```powershell
$env:PYTHONPATH = '<workspace>\eprj3-doctor\src'
python -c "from eprj3_doctor.project_parser import parse_eprj3_project; import json; print(json.dumps(parse_eprj3_project(r'<workspace>\eprj3-doctor\tests\fixtures\eprj3-example').to_dict()['summary'], ensure_ascii=False, indent=2))"
```

## 4. 逐项对照表（客户端实测 vs 离线解析）

| # | 指标 | 客户端实测 | 客户端取数方式 | 离线解析值 | 结论 |
| --- | --- | --- | --- | --- | --- |
| 1 | 原理图页数 `schematic_pages` | **3** | `getAllSchematicPagesInfo` → P1/P2/P3（仿真页不在设计树图页内） | 3 | ✅ 一致 |
| 2 | 原理图真实器件 `schematic_device_components` | **12** | 逐页激活后 `getAll('part')`：P1=4(R1,R2,L1,C1)、P2=4(R5,R6,L3,C3)、P3=4(R3,R4,L2,C2)，合计 12；网表 12 器件佐证 | 12 | ✅ 一致 |
| 3 | 原理图原始器件 `schematic_raw_components` | **21** | 逐页 `getAll()`：每页 7（4 part + 1 sheet + 2 netflag），合计 21 | 21 | ✅ 一致 |
| 4 | 原理图网络 `schematic_nets` | **2**（GND, VCC） | JLCEDA 网表 `pinInfoMap[].net` 去重 = {GND,VCC}；Protel2 网表两个网络块各挂 12 引脚 | 2 | ✅ 一致 |
| 5 | PCB 文档数 `pcb_documents` | **1** | `getAllPcbsInfo` → PCB1 | 1 | ✅ 一致 |
| 6 | PCB 元件 `pcb_components` | **12** | `pcb_PrimitiveComponent.getAll()` → C1/C2/C3/L1/L2/L3/R1…R6 | 12 | ✅ 一致 |
| 7 | PCB 焊盘 `pcb_pads` | **25** | `pcb_PrimitivePad.getAll()`=25（含 24 元件焊盘 + 1 独立焊盘）；`getAllPinsByPrimitiveId` 逐元件求和=24 交叉验证 | 25（24 `footprint_instance` + 1 `standalone`） | ✅ 一致 |
| 8 | PCB 走线（LINE）`pcb_tracks` | **2** | `pcb_PrimitiveLine.getAll()`=2（均挂 GND）；`pcb_PrimitiveArc.getAll()`=0、`pcb_PrimitiveVia.getAll()`=0 | 2（LINE=2，ARC/VIA=0） | ✅ 一致 |
| 9 | PCB 网络 `pcb_nets` | **2**（GND, VCC） | `pcb_Net.getAllNetsName()` → ["GND","VCC"] | 2 | ✅ 一致 |
| 10 | 全局唯一网络 `total_unique_nets` | **2** | 原理图网络 ∪ PCB 网络 = {GND,VCC} | 2 | ✅ 一致 |

离线解析器本次实跑 `summary`（与既有单测基准完全相同）：

```json
{
  "schematic_pages": 3,
  "schematic_device_components": 12,
  "schematic_raw_components": 21,
  "schematic_nets": 2,
  "pcb_documents": 1,
  "pcb_components": 12,
  "pcb_pads": 25,
  "pcb_tracks": 2,
  "pcb_nets": 2,
  "total_unique_nets": 2
}
```

离线分类明细（佐证口径）：每页 `device=4 / net_flag=2 / drawing_frame=1`；器件位号集合 {C1,C2,C3,L1,L2,L3,R1,R2,R3,R4,R5,R6}；焊盘来源 `footprint_instance=24 / standalone=1`；走线类型 `LINE=2`；原理图网络与 PCB 网络均为 {GND,VCC}。

## 5. 口径差异与原因分析（重点）

### 5.1 `allSchematicPages=true` 会纳入仿真文档（27 ≠ 21，非解析器错误）

- 客户端 `sch_PrimitiveComponent.getAll(undefined, true)`（全图页口径）实测：**total=27、part=16、sheet=5、netflag=6**；part 位号含 `U1,U2,U1,U2` + 12 个 R/L/C。
- 但**逐页激活**后按当前页计数求和为 **21（part 12 / sheet 3 / netflag 6）**，与解析器完全一致；`getSplitScreenTree` 显示已加载标签页仅 `Start Page + P1/P2/P3`，**并无仿真页标签**。
- 差值 6 = 4 个 part（U1/U2 各 2 次）+ 2 个 sheet，恰好来自两个**仿真文档**：
  - 源码证据：`sch/Simulation1/Simulide1.esch2` 与 `sch/Simulation2/NGspice1.esch2` 的主段 `docType="SIMULATION"`（非 `SCH_PAGE`），各含 3 个 `COMPONENT` 原子——图框 `Drawing-Symbol_A4`（带 Border/Title Block/Page Size 属性）+ `U1` + `U2`（74XX104(Sim) / 74HC02_1(Sim)）。
  - 解析器只统计 `docType=="SCH_PAGE"` 的段，仿真段被正确排除；客户端设计树 `getAllSchematicPagesInfo` 同样只返回 3 页。
- **结论**：解析器口径（SCH_PAGE）与客户端设计树/逐页画布口径一致且正确。`getAll(allSchematicPages=true)` 在 4.1.123 上把仿真文档源数据也计入（即使其标签页未加载），这是该 API 的统计范围特性；做交叉验证时**应以逐页计数或设计树为准**，不能直接拿 `allSchematicPages=true` 的总数对比解析器。

### 5.2 PCB 焊盘 `getAll()` 已含元件焊盘（勿重复累加）

- `pcb_PrimitivePad.getAll()` 实测 **25**，并非只返回独立焊盘；它包含 24 个元件焊盘 + 1 个独立焊盘。
- 其 help 备注“不包含封装内嵌的图元”指的是封装内 **非 Pad** 图元（如 FILL、定位孔），**不是**元件焊盘。
- 若把 `getAll()`(25) 与逐元件 `getAllPinsByPrimitiveId` 求和(24) 相加会得到 49（重复计数，错误）。正确总数 = `getAll()` = 25，与解析器 `24 footprint_instance + 1 standalone = 25` 精确对应。

### 5.3 网表格式差异（取数注意点）

- `getNetlist('JLCEDA')` 返回 JSON，`components` 是**对象映射**（键如 `gge1`），连接关系在 `pinInfoMap`（本次实测每个引脚 `{name,number,net,...}`），**没有顶层 `nets` 字段**；按数组解析会失败。
- `getNetlist('Protel2')` 返回按网络分块的文本（`[器件块]` + `(网络块)`），本次清晰给出 VCC、GND 两个网络、各挂 12 个引脚。
- 两种格式字段集合不同，不能互相替代解析；本次以 JLCEDA `pinInfoMap[].net` 去重得到 {GND,VCC}，并用 Protel2 网络块交叉印证。

## 6. 数据完整性与副作用（副本写回检查）

关闭会话后对原件与副本逐文件 SHA256 比对（`eprj3-intro.md` 被客户端进程加写共享锁，改用 `FileShare.ReadWrite` 共享读成功取哈希）：

- **11/13 文件字节级完全一致**，包括全部设计源文件（`P1/P2/P3.esch2`、`Simulide1/NGspice1.esch2`、`PCB1.epcb2`、`Panel1.epan2`、`Schematic1.evar`、两个仿真 `.ecfg`）与 `eprj3-intro.md`。
- **2 个文件仅行尾差异**：`eprj3-example.eprj3`（3375B CRLF → 3246B LF）与 `sch/Schematic1/schematic1.ecfg`（770B CRLF → 767B LF）。按行尾规范化（CRLF→LF）后内容**逐字一致**，属客户端打开工程时的序列化重写（簿记），**无任何语义/设计数据改动**。
- 副本目录**未新增任何文件**。
- 原件 fixture 全程未被客户端打开，零接触。

> 结论：客户端双向同步确实会在打开时重写清单/配置的行尾，这正是“必须先复制再打开”的价值；设计数据本身未被触碰，离线解析结果不受影响。

## 7. 会话清理与残留

- `lceda-pro session close --session ba3664b7-e4b5-422a-87dc-02d9d01edff9 --destroy true` → `ok:true, status:"closed"`，自建 headless 窗口已销毁。
- `session list` 中该会话保留为 `closed` 记录（正常现象，非活动窗口）；无 `origin:user` 会话被触碰。
- 按 SKILL.md 规则**未执行 `stop`**（需用户明确要求）。`open` 启动的客户端服务进程仍在（4 个 `lceda-pro` 进程，`doctor` 仍 `connected:true`），其对临时副本 `eprj3-intro.md` 的文件锁即来源于此；临时副本按任务约定保留在 `<workspace>\tmp-eda\`。

## 8. 阻塞点

**无。** 检测、发现命令、复制、headless 打开、逐页/PCB 计数、网表读取、离线对照、会话关闭、完整性校验全部成功；未遇到登录弹窗、GUI 交互或超时。唯一需人工留意的现象是客户端进程对 `intro.md` 的文件锁（已用共享读绕过，不影响结论）。

## 9. 证据文件

**关键证据已随仓库归档于 [`docs/eda-evidence/`](eda-evidence/)**（检测输出、会话生命周期、4 个 invoke 脚本及其客户端原始返回、离线 summary、完整性比对），评委可直接核验；其余过程性查询记录（`doc api` 渐进查询、`--help` 输出等共 60 余个文件）保留在作者本机临时区 `<workspace>\tmp-eda\`，可按需索取。

完整证据清单（临时区 `<workspace>\tmp-eda\`，带 📦 者已归档进仓库）：

| 文件 | 内容 |
| --- | --- |
| `detect.txt` 📦 | 检测脚本 `-Text` 输出 |
| `help.txt` / `help-open.txt` / `help-invoke.txt` / `help-session-close.txt` / `help-session-list.txt` | 本机 `--help` 实时输出 |
| `doctor.txt` / `doctor-after-open.txt` / `doctor-after-close.txt` / `mode.txt` | bridge 与运行模式探测 |
| `search-*.txt` / `class-*.txt` / `method-*.txt` / `doc-*.txt` | `doc api` 渐进查询记录 |
| `open.txt` 📦 / `session-list.txt` / `session-list-after.txt` / `session-close.txt` 📦 | 会话生命周期 |
| `invoke1.js … invoke4.js` 📦 | 实际执行的编辑器 API 脚本 |
| `invoke1-result.json … invoke4-result.json` 📦 | 客户端实测原始返回（含逐页计数、PCB 全量计数、网表） |
| `offline-summary.json` 📦 / `offline-detail.json` / `offline_detail.py` | 离线解析器实跑 summary 与分类明细 |
| `hash-compare.json` / `hash-compare-final.json` 📦 / `byte-diff.json` | 原件 vs 副本完整性比对 |

## 10. 最终结论

在嘉立创EDA专业版 **4.1.123.e61f456f**（build `v41.2.1-jlc-sa-win-x64.6`）上，以 headless CLI 会话打开 fixture 副本并通过编辑器 API 实测：**eprj3-doctor 离线解析器的 9 项核心 summary 指标（原理图页数/真实器件/原始器件/网络、PCB 文档/元件/焊盘/走线/网络）与客户端逐项一致**，全局唯一网络数亦一致。发现的唯一口径差异（`allSchematicPages=true` 纳入仿真文档导致 27 vs 21）已用逐页计数 + 源码定位证实为客户端 API 统计范围特性，解析器按 `SCH_PAGE` 的口径正确。副本完整性检查确认设计数据零改动。**交叉验证通过。**

---

## 11. 客户端新建工程实测（2026-12-16 追加）

**目的**：证明 eprj3-doctor 能解析「客户端真实新建的工程」，而不仅是手工 fixture。本节用 lceda-pro CLI 编辑器 API 从零新建一个工程、放入最少真实内容，再跑离线工具三命令。

### 11.1 新建方式与环境

- **运行模式**：本轮 `mode query` 为 **HALF_OFFLINE**（第 1 节时为 ONLINE；ONLINE 既不可切换、又忽略 `fileFormat` 参数，HALF_OFFLINE 下 `fileFormat=eprj3` 生效）。运行时标志 `isHalfOfflineMode=true / isOnlineMode=false` 与之一致。
- **新建命令链**（编辑器 API，签名均经本机 `doc api` 核对）：
  - `dmt_Project.createProject(friendlyName, name, …, fileFormat='eprj3')`
  - `dmt_Project.openProject(uuid)` → `dmt_Project.waitForReady(uuid)`（置为当前工程）
  - `dmt_Schematic.createSchematic()`（自带图页 P1）、`dmt_Pcb.createPcb()`
  - 放置器件：`lib_Device.search('0402')` + `sch_PrimitiveComponent.create(device, 400, 400, …, addIntoBom=true, addIntoPcb=true)`
  - 放置焊盘：`pcb_PrimitivePad.create(1, '1', 1000, 1000, 0, ['ELLIPSE',60,60], 'GND', null, …)` 与同形 `'VCC'` 焊盘
  - 保存：`sch_Document.save()` / `pcb_Document.save()`（均返回 true，并经磁盘文件增长核验）
- **踩坑与处置（如实记录）**：
  1. 裸会话（无工程上下文）`createProject` 返回 UUID，但 `waitForReady=false`、`getAllProjectsUuid=[]`、磁盘无文件夹——工作区未加载，工程未真正落地。
  2. 改用「打开 fixture 副本」的会话建立工作区上下文；以固定工程名重试返回 `undefined`（首次尝试已占用该名，工程名不可重复）。
  3. 用时间戳唯一名 `eprj3-xcheck-<ts>` 重试**成功**：`openProject`/`waitForReady`=true，当前工程建立，磁盘出现客户端原生 `.eprj3` 文件夹工程。
  4. `createProject` 实测**自动初始化**了 Board1 + Schematic1/P1 + PCB1 + Panel1（与 doc「不初始化任何文档」表述不符，以实测为准）；我额外创建的 Schematic2/PCB2 已用 `deleteSchematic`/`deletePcb` 删除，精简为 1 图页 + 1 PCB。
- **落地与清理**：客户端原生工程位于 `<home>\Documents\LCEDA-Pro\projects\xcheck eprj3-xcheck-1797397237884\`；按 SHA256 逐文件一致复制到 `<workspace>\tmp-eda\new-project\` 后，`deleteProject` API 对本地文件夹工程返回 `false`（该 API 面向云端工作区，不处理本地文件夹工程），遂按**已核验的精确路径**用文件系统删除自建原件；用户工程目录恢复为 1 个自有工程、无 xcheck 残留。自建会话以 `session close --destroy true` 关闭。

### 11.2 工程内容（客户端原生序列化）

| 文件 | 大小 | 内容 |
| --- | --- | --- |
| `xcheck eprj3-xcheck-1797397237884.eprj3` | 2490B | 客户端序列化的工程清单 |
| `sch/Schematic1/p1.esch2` | 98901B | 1 图页：1 图框 + 1 个**未标注**器件（API 位号 `U?`，立创编号 C9900015844） |
| `pcb/pcb1.epcb2` | 32954B | 2 个独立焊盘（挂 GND / VCC）+ 2 个网络 |
| `panel/panel1.epan2` | 269B | 面板 |
| `sch/Schematic1/schematic1.ecfg` | 306B | 原理图配置 |
| `eprj3-intro.md` | 5831B | 工程说明 |

> 客户端使用**小写文件名**（`p1.esch2`/`pcb1.epcb2`/`panel1.epan2`），清单文件名含空格且与交付目录名 `new-project` 不同——解析器均正确处理（`rglob` 在 Windows 大小写不敏感；`_find_index_file` 回退到唯一 `*.eprj3`）。

### 11.3 离线工具三命令实测

全局命令 `eprj3-doctor.exe`（`<home>\AppData\Local\Programs\Python\Python311\Scripts\`）：

```powershell
eprj3-doctor parse <workspace>\tmp-eda\new-project -o <workspace>\tmp-eda\new-project-ir.json
eprj3-doctor check <workspace>\tmp-eda\new-project --format json
$env:EPRJ3_VALIDATE_SOURCE_JS='<workspace>\easyeda-format-skill'; eprj3-doctor validate <workspace>\tmp-eda\new-project --lenient
```

| 命令 | 退出码 | 结果摘要 |
| --- | --- | --- |
| `parse` | **0** | 成功生成 IR `new-project-ir.json` |
| `check --format json` | **1** | `total_findings=3`（error 2 / warning 1），`passed=false`：E001 悬空单端网络 GND、VCC 各 1 个焊盘；W003 PCB1 缺板框。工程名/格式/文件清单均正确识别 |
| `validate --lenient` | **0** | `ok=true`，`files_checked=3`，`total_errors=0 / warnings=8 / infos=2`；三个源文件均 `ok:true` |

`parse` 得到的 IR `summary`：

```json
{
  "schematic_pages": 1,
  "schematic_device_components": 0,
  "schematic_raw_components": 2,
  "schematic_nets": 0,
  "pcb_documents": 1,
  "pcb_components": 0,
  "pcb_pads": 2,
  "pcb_tracks": 0,
  "pcb_nets": 2,
  "total_unique_nets": 2
}
```

`check` 的 2 error + 1 warning 是**最小工程的合理设计告警**（两个孤立焊盘各自构成单端网络、PCB 无板框），**不是解析失败**；退出码 1 是「存在 error 级发现」的正常语义。`pcb_pads=2 / pcb_nets=2 / pcb_documents=1 / schematic_pages=1` 与客户端实际放置内容吻合。

### 11.4 发现的兼容问题（精确定性）

1. **未标注器件被归类为 `other`，`schematic_device_components` 偏低（实质问题）**
   - 放置器件实例 `1f43909cc2d0e6f7` 的**实例级** `Designator` ATTR 序列化为 **`value=null`**（`p1.esch2` 第 164 行，`parentId=1f43909cc2d0e6f7`）。API `getState_Designator()` 返回的 `U?` 是未标注器件的**运行时占位符，并未落盘**。
   - 文件中 `value="U?"` 的 Designator ATTR（第 57/115 行）`parentId` 为空，属**符号库模板**而非元件实例，不会被 `_index_attrs_by_parent` 关联到该器件。
   - 解析器 `_extract_sch_page` 仅凭「实例 `Designator` 非空字符串」判 `device`；该器件虽有 `Device` uuid=`6f56c7ed796e29fe`、`Symbol` uuid、`Add into BOM=yes`、`Convert to PCB=yes`，仍因 Designator=null 被归为 `other`：`schematic_raw_components=2` 含它，但 `schematic_device_components=0`。
   - **影响范围**：对**已标注**工程（fixture、成品板，器件有真实位号）无影响；对含未标注器件的工程会少计 device。
   - **建议**（供 lead 参考，本次未改任何代码）：device 判定可辅以 `Device`/`Symbol` uuid 存在或 `Add into BOM`/`Convert to PCB`=yes，而非仅依赖 Designator 非空。
2. **校验器 schema 与客户端输出漂移（warning 级，非 error）**
   - 客户端 4.1.123 原生输出中：SCH_PAGE/PANEL 段缺 `CANVAS` 伴随段（`COMPANION_MISSING`）；PCB 的 META/PREFERENCE/PRIMITIVE 缺 schema 标必填的 `folder`/`preferenceConfig`/`display` 字段（`SCHEMA_REQUIRED`）。
   - `--lenient` 下均为 warning（`total_errors=0`、`ok=true`），不影响解析；提示 `easyeda-format-skill` 的必填约束比真实客户端输出更严格，可考虑按客户端实际行为放宽或分级。

### 11.5 结论

**eprj3-doctor 对客户端原生生成的工程可用**：`parse`/`check`/`validate` 三命令均正常运行，正确识别工程结构（小写文件名、含空格清单名、`BLOB` 段、新增字段 `yAxisDirection` 等），`check` 给出合理设计告警，`validate` 零错误。发现 1 个实质兼容问题（未标注器件的 device 分类）与 1 个校验器 schema 漂移（warning 级），均已精确定性并附证据与建议。

### 11.6 证据文件（临时区 `<workspace>\tmp-eda\`）

| 文件 | 内容 |
| --- | --- |
| `invoke8.js … invoke15.js` / `invoke8-result.json … invoke15-result.json` | 新建工程全过程脚本与客户端原始返回（含裸会话/重名失败诊断、创建、放置、保存、删除原件） |
| `open-bare.txt` / `open-copy2.txt` / `session-close-new.txt` | 本轮会话生命周期 |
| `method-DMT_Project.createProject.txt` / `method-DMT_Project.openProject.txt` / `doc-SCH_PrimitiveComponent.create.txt` / `doc-PCB_PrimitivePad.create.txt` / `doc-LIB_Device.search.txt` / `doc-PCB_Document.txt` 等 | 创建/放置/保存 API 签名（本机 `doc api` 实时输出） |
| `cmd-parse.txt` / `cmd-check.txt` / `cmd-validate.txt` | 三命令原始输出 |
| `new-project-ir.json` / `new-project-ir-summary.txt` | `parse` 生成的 IR 与 summary/分类明细 |
| `new-project/` | 客户端原生新建工程（交付副本，6 文件，与原件哈希一致） |

### 11.7 修复后复测（2026-12-16，lead 实施）

针对 11.4 第 1 项实质问题已修复 `project_parser.py` 的器件判定：在 Designator / Global Net Name / 图框属性之后，新增「带 `Device` 库引用（`Device` 属性或 `DeviceName` 解析 uuid）即判为 device」分支，未标注器件不再静默归入 `other`。

- 原生工程复测：`schematic_device_components` **0 → 1**；`check`  findings **3 → 6**（新增 E002 位号缺失 ×1、该器件 2 个悬空引脚 E001 ×2），全部为合理设计告警；官方样例回归 **12/21 计数不变**。
- 该原生工程已固化为第 7 个可运行 fixture `tests/fixtures/client-native-minimal/`（expected：exit 1，error=5，warning=1，rules E001/E002/W003），并新增回归测试 `tests.test_parser.ClientNativeProjectTest` 与 `tests.test_rules.RulesGoodAndBadCasesTest.test_native_unannotated_device_reports_e002`。
- 11.4 第 2 项校验器 schema 漂移维持 warning 级定性不变（官方校验器约束严于客户端实际输出，`--lenient` 语义已覆盖）。

---

## 12. apply-fix round-trip 客户端确认（2026-12-16）

**目的**：验证「直接修改 `.eprj3` 文本日志后的工程，客户端能否无损打开」。对象为 lead 归档的闭环证据 `docs/closed-loop/after-project/`（silk-over-pad 样例经 `apply-fix` 平移丝印后的副本），动作 A001 把丝印对象 `af904f310668056ee18`（C1 位号文本）从 (7.337781, 7.221982) mm 平移到 **(6.987781, 6.644582) mm**。

### 12.1 方法与打开结果

- 先把 `after-project` 完整复制到 `<workspace>\tmp-eda\roundtrip-after\`（13 文件 SHA256 逐一一致），**不直接打开仓库内副本**。
- `lceda-pro open --path <workspace>/tmp-eda/roundtrip-after/eprj3-example.eprj3 --headless true` → 会话 `dfb54f84-031a-449e-bcb0-61f0a61dc32e`（alive，origin cli）。
- `doctor`：`connected:true`、`bridgeVersion:4.1.123.e61f456f`、**`versionMatch:true`**；`mode query`：HALF_OFFLINE。
- 打开 Schematic1/P1 并激活后 `sch_Document.waitForAllDocsConsistent({timeoutMs:60000})` → **`{ok:true, timeout:false}`**。
- **结论：直接文本修改后的工程客户端可正常 headless 打开，无报错、无登录弹窗。**

### 12.2 PCB 计数对照（客户端 API vs 离线 IR）

| 指标 | 客户端实测 | 离线 `parse_eprj3_project(after-project)` | 结论 |
| --- | --- | --- | --- |
| PCB 元件 | 12 | 12 | ✅ |
| PCB 焊盘 | 25 | 25 | ✅ |
| 走线 LINE | 2 | 2 | ✅ |
| ARC / VIA | 0 / 0 | 0 / 0 | ✅ |
| 网络 | 2（GND, VCC） | 2 | ✅ |
| 丝印文本对象 | 12（ATTR）+ 0（STRING） | 12 | ✅ |

客户端取数：`pcb_PrimitiveComponent/Pad/Line/Arc/Via.getAll`、`pcb_Net.getAllNetsName`、`pcb_PrimitiveAttribute.getAll`（层 3 且 valueVisible）、`pcb_PrimitiveString.getAll`。

### 12.3 被平移丝印坐标核对（重点）

客户端 `pcb_PrimitiveAttribute.get('af904f310668056ee18')` 读回：

| 字段 | 客户端值 | 换算 mm | run-log 目标 mm | 偏差 |
| --- | --- | --- | --- | --- |
| x | 275.1095 mil | 6.9877813 | `to_x_mm` 6.987781 | ≈3e-7 mm |
| y | 261.5977 mil | 6.64458158 | `to_y_mm` 6.644582 | ≈4e-7 mm |

- 换算关系 1 mm = 1/0.0254 mil；偏差远小于 **0.001 mm 容差**（实际 < 0.000001 mm，仅 mil 4 位小数舍入）。
- 该对象 `parentId=af904f310668056e`（C1）、`key=Designator`、`value=C1`、`layer=3`、`valueVisible=true`，与源码 `pcb/PCB1.epcb2` 第 361 行 ATTR 记录一致。
- 离线 IR 中该丝印 `x_mm=6.987781 / y_mm=6.644582`，与客户端、run-log 三方一致；其余 11 个丝印坐标客户端与 IR 也逐一吻合。
- **结论：平移量被客户端精确读回，文本修改无损保留。**

### 12.4 validate --lenient 结果（如实记录：非 0 error，但为 fixture 固有）

`EPRJ3_VALIDATE_SOURCE_JS=<workspace>\easyeda-format-skill eprj3-doctor validate after-project --lenient` → 退出码 **1**，`ok=false`，`files_checked=7`，**errors=6 / warnings=47 / infos=11**。

**关键对照：`before-project` 的 validate 结果与 `after-project` 完全相同（errors=6 / warnings=47 / infos=11，错误签名一致）→ apply-fix 零新增错误。** 6 个 error 均为 silk-over-pad fixture 固有：

| 错误码 | 数量 | 位置 | 定性 |
| --- | --- | --- | --- |
| `REF_DANGLING` | 5 | P1/P2/P3/Simulide1/NGspice1.esch2 第 29 行 | A4 图框 SYMBOL 段 `OBJ.content` 引用未内嵌的图片 BLOB `56eab000…`（fixture 未携带该 BLOB 数据） |
| `HEAD_NOT_JSON` | 1 | PCB1.epcb2 第 565 行 | 尾记录 `{"type":"LINE",…,"id":"8dabda20d23c9152"}||` 数据段为空（截断记录）；解析器稳健跳过，故 `pcb_tracks=2` 仅计第 563/564 两条有效 LINE |

> lead 预期的「0 error」未达成，原因是 **fixture 本身固有的 6 个校验错误**（悬空图片 BLOB 引用 ×5、截断 LINE 尾记录 ×1），**与本次丝印平移修复无关**；修复前后错误集合完全一致。这两类错误不影响客户端打开与解析器计数。

### 12.5 打开后完整性（客户端写回检查）

关闭会话后逐文件 SHA256 对照「仓库 after-project vs 打开过的副本」：

- **11/13 字节级一致**，含**全部设计源文件**（`PCB1.epcb2` 连同被改丝印坐标、所有 `.esch2/.ecfg/.evar/.epan2`）——客户端打开**未改动任何设计数据**，修复完整保留。
- 差异仅 `eprj3-example.eprj3` 清单：3375B CRLF → 3246B LF，行尾规范化后内容逐字一致（客户端打开时的簿记重写，与第 6 节一致）；`eprj3-intro.md` 字节一致（曾被客户端进程加写共享锁，共享读核验）。
- 副本无新增文件。

### 12.6 结论

**直接文本修改保持客户端兼容**：apply-fix 后的工程可被客户端 4.1.123 无损 headless 打开（connected/versionMatch true、一致性屏障 ok），PCB 计数与离线 IR 逐项一致，被平移丝印坐标精确等于 run-log 目标（偏差 < 0.000001 mm ≪ 0.001 mm 容差），设计数据零改动。validate 的 6 个 error 为 fixture 固有（before/after 完全相同），非修复引入。**round-trip 协议成立：文本日志修改 → 客户端无损打开 → 坐标/计数精确保持。**

### 12.7 证据文件（临时区 `<workspace>\tmp-eda\`）

| 文件 | 内容 |
| --- | --- |
| `roundtrip-after/` | after-project 交付副本（13 文件，打开前与仓库哈希一致） |
| `roundtrip-open.txt` / `roundtrip-doctor.txt` / `roundtrip-close.txt` | 打开/bridge/关闭会话原始输出 |
| `invoke16.js` / `invoke16-result.json` | 一致性屏障 + PCB 计数 + 丝印 ATTR/STRING 坐标脚本与客户端原始返回 |
| `offline_after.py` / `offline-after-ir.json` | 离线 IR summary 与 12 个丝印坐标明细 |
| `cmd-validate-after.txt` / `cmd-validate-before.txt` | after/before validate 原始输出（错误集合对照） |
| `roundtrip-hash.json` | 打开后副本 vs 仓库 after-project 哈希对照 |
| `class-PCB_PrimitiveAttribute.txt` / `method-PCB_PrimitiveAttribute.getAll.txt` / `method-PCB_PrimitiveAttribute.get.txt` | 属性图元 API 签名（本机 doc api） |

---

## 13. 官方 DRC API 探针（2026-12-16）

**目的**：在 4.1.123 headless 上探测 `pcb_Drc` 能否触发真实 DRC、拿到完整原始结果、明细映射到图元/层/网络，并验证保存重开稳定性。**结论：可用**（方法标记 beta，但在 4.1.123 headless 实测功能完整）。

### 13.1 API 发现（本机 doc api）

- `PCB_Drc`（callPath `pcb_Drc`，visibility public，方法多 beta）：`check`、`checkDetailed`（执行并返回展平明细，ADD since v4.1.93）、`getDrcResult`（读最近一次结果，未检查时 `state=notChecked`）、`getAllRuleConfigurations`、`getCurrentRuleConfiguration`、实时 DRC（`startRealTimeDrc/stopRealTimeDrc/getRealTimeDrcStatus`）等。
- `IPCB_DrcResult`：`state ∈ {notChecked, checking, passed, failed, incomplete}`、`totalCount`（违规总数）、`failedItems`（**检查失败的规则数，>0 表示结果不完整**）、`violations[]`、`checkedAt?`、`groups?`（`checkDetailed({includeGroups:true})` 返回）。
- `IPCB_DrcViolation`：`ruleName`、`errorType`、`layerIds[]`、`position{x,y}`（mil）、`obj1`/`obj1Type`、`obj2?`/`obj2Type?`、`explanation`、`minDistance?`/`clearance?`（**单位 10mil，×10 换算 mil**）、`globalIndex`（图元 ID）。
- `checkDetailed` 备注明确：**存在检查失败的规则时以 `INCOMPLETE_RESULT` 错误抛出，不得视为检查通过**。

### 13.2 ① 受控违规构造与对照

载体：第 11 节最小工程副本 `tmp-eda\drc-probe\`（PCB1 含 2 个独立焊盘 GND/VCC，无走线）。用 `pcb_PrimitiveLine.create` 加平行异网走线，改变边缘间隙：

| 场景 | GND/VCC 走线边缘间隙 | Clearance Error 计数 | 说明 |
| --- | --- | --- | --- |
| 干净对照（仅 2 焊盘） | — | **0** | 无间距违规（仅 1 个 Netlist Error 背景噪声） |
| 中心距 15mil / 线宽 10mil | 5 mil | **0** | 5mil > 默认间距 4.016mil，**不违规**（首轮误判已纠正） |
| 中心距 12mil / 线宽 10mil | **2 mil** | **1** | 2mil < 4.016mil，**成功构造已知异网间距违规** |

> 关键校准：默认 Track-Track 安全间距为 **0.10199878 mm ≈ 4.0157 mil**（取自当前规则配置矩阵 `content[0][0]`），而非经验猜测的 10mil；构造违规必须小于该值。

### 13.3 ② 官方规则配置原始输出（已归档）

- `getAllRuleConfigurations(true)` → 6 个系统配置：`JLCPCB Capability(Two Layers Board / Single Layer Board / Multiple Layers Board / High Frequency Board / Aluminum Substrate Board / Copper Substrate Board)`。
- `getCurrentRuleConfiguration()` → `name="JLCPCB Capability(Two Layers Board)"`，`config` 顶层键：`Spacing / Physics / Plane / Expansion / Copper Analysis / Drill Hole Analysis / Silkscreen Analysis / Solder Mask Analysis`；`Spacing.Safe Spacing.copperThickness1oz`（isSetDefault）含 Track/SMD Pad/TH Pad/Via/… 的间距矩阵。
- **原始输出归档**：`tmp-eda\drc-rule-configurations.json`（90699 B，含 allRuleConfigurations + currentRuleConfig 全文）；亦见 `invoke17-result.json`。

### 13.4 ③ 真实 DRC 完整原始结果与状态机

- 检查前 `getDrcResult()` → **`state="notChecked"`**（符合预期）。
- `checkDetailed({includeGroups:true})`（2mil 违规场景）→ **`state="failed"`、`totalCount=6`、`failedItems=0`**（failedItems=0 表示结果**完整**，非 incomplete；未触发 `INCOMPLETE_RESULT` 抛出）。违规构成：1× Safe Spacing（间距）+ 4× No Connection（孤立焊盘/走线）+ 1× Netlist Error（最小工程原理图/PCB 不匹配，背景噪声）。`groups`：Clearance Error=1、Connection Error=2、Netlist Error=1，其余 0。
- **状态机要点（协议遵循）**：`failedItems>0` 或 `state=incomplete` 时结果不完整，`checkDetailed` 会抛 `INCOMPLETE_RESULT`，**不得把空 violations 当通过**；本次 `failedItems=0` 且 `totalCount=6`，是「完整且确有违规」的 `failed`，与「通过」严格区分。
- 间距违规原始项（归档 `invoke18-result.json`）：

```json
{ "ruleName": "copperThickness1oz", "errorType": "Safe Spacing", "layerIds": [1],
  "position": {"x":1000,"y":3006}, "obj1": "7c029af233ab14a7", "obj1Type": "Track",
  "obj2": "781ef69028b1e82e", "obj2Type": "Track", "explanation": "copperThickness1oz",
  "minDistance": 0.19999999999998863, "clearance": 0.40157, "globalIndex": "err7" }
```

### 13.5 ④ 明细映射能力

- **图元**：`obj1=7c029af233ab14a7`（VCC 走线）、`obj2=781ef69028b1e82e`（GND 走线），`obj1Type/obj2Type="Track"`，`globalIndex="err7"`——与 `pcb_PrimitiveLine.create` 返回的图元 ID 精确对应。
- **层**：`layerIds=[1]`（顶层铜）。**位置**：`position=(1000,3006)` mil（两走线间隙中点）。
- **间距量**：`minDistance=0.2`（×10=**2 mil** 实测间隙）、`clearance=0.40157`（×10=**4.0157 mil** 要求），与构造值及规则矩阵一致。
- **网络**：违规项不直接携带网络名，但 `obj1/obj2` 图元 ID 可经 `pcb_PrimitiveLine.getAll`/`getState_Net` 解析为 VCC/GND，实现网络级映射。

### 13.6 ⑤ 保存重开 3 次稳定性

`open → checkDetailed → pcb_Document.save → session close --destroy` 循环 3 次（脚本 `invoke19.js`，含工程树就绪等待）：

| 轮次 | state | totalCount | failedItems | Clearance | obj1/obj2 | minDistance / clearance | trackCount | saved |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | failed | 6 | 0 | 1 | 7c029af2…/781ef690… | 0.2 / 0.40157 | 2 | true |
| 2 | failed | 6 | 0 | 1 | 7c029af2…/781ef690… | 0.2 / 0.40157 | 2 | true |
| 3 | failed | 6 | 0 | 1 | 7c029af2…/781ef690… | 0.2 / 0.40157 | 2 | true |

三轮**完全一致**（图元 ID、层、位置、间距量、计数均稳定）。注：重开后须先 `dmt_Project.waitForReady` + 重试 `getAllPcbsInfo`，否则工程树异步未就绪会取到空列表（首轮已踩坑并修正）。

### 13.7 结论

`pcb_Drc.checkDetailed / getDrcResult / getAllRuleConfigurations` 在 4.1.123 headless **可用且稳定**：能触发真实 DRC、返回完整原始结果（state/totalCount/failedItems/violations/groups）、违规明细精确映射到图元 ID/层/位置/间距量（网络可经图元解析），保存重开 3 次结果一致。方法虽标 beta，实测无 BETA 功能缺失；唯一须遵守的语义是 `failedItems>0 / incomplete / INCOMPLETE_RESULT` 不得当作通过。

### 13.8 证据文件（临时区 `<workspace>\tmp-eda\`）

| 文件 | 内容 |
| --- | --- |
| `drc-probe/` | DRC 实验工程副本（含 2mil 间隙异网走线） |
| `class-PCB_Drc.txt` / `search-Drc.txt` / `drc-PCB_Drc.checkDetailed.txt` / `drc-PCB_Drc.getDrcResult.txt` / `drc-PCB_Drc.getAllRuleConfigurations.txt` / `drc-IPCB_DrcResult.txt` / `drc-IPCB_DrcViolation.txt` / `drc-IPCB_DrcCheckDetailedOptions.txt` | DRC API/接口签名（本机 doc api） |
| `drc-rule-configurations.json` | **官方规则配置原始输出归档**（90699 B） |
| `invoke17.js` / `invoke17-result.json` | 规则配置 + 对照 DRC + 5mil 场景原始返回 |
| `invoke18.js` / `invoke18-result.json` | 2mil 间隙违规构造 + 完整 DRC 原始结果 |
| `invoke19.js` / `drc-stability-1.json` / `drc-stability-2.json` / `drc-stability-3.json` | 保存重开 3 次稳定性原始返回 |
| `method-PCB_PrimitiveLine.create.txt` / `drc-open.txt` | 走线创建签名 / 打开输出 |

---

## 14. 官方 API 写入可行性（2026-12-16）

**目的**：验证能否经编辑器**对象 API（非改文本）**稳定完成「移动一个独立丝印文本」，为 apply-fix 的 `move_silkscreen` 选定正式后端。**结论：稳定可行（feasible）**，已给出可复用 invoke 脚本。

### 14.1 载体与方法

- 载体：`tmp-eda\api-write-probe\`（`tests/fixtures/eprj3-example` 的独立副本，PCB 含 12 元件/25 焊盘/2 走线/12 位号丝印，便于「无关对象零变化」对照）；仓库原件不触碰。
- API（本机 doc api 核对）：`pcb_PrimitiveString.create/modify/get/getAll`、`pcb_PrimitiveAttribute.modify/get/getAll`；`IPCB_PrimitiveStringModifyOptions` 与 `IPCB_PrimitiveAttributeModifyOptions` 均含可选 `x`/`y`，故 `modify(id,{x,y})` 可**只改坐标**。对象另有 `setState_X/setState_Y`+`done()` 路径（备选）。

### 14.2 逐项可行性

| 步骤 | 结论 | 证据 |
| --- | --- | --- |
| 定位 object_id | **可行** | `pcb_PrimitiveString.create` 返回独立文本 id `9ba9eada33567e36`；`get(objectId)` 可按 id 精确定位 |
| 只改 x/y | **可行** | `modify(id,{x:5100,y:5050})` 后重新 `get`：x/y 5000/5000→5100/5050，`text/fontSize/layer/lineWidth/alignMode/rotation` 全不变，`onlyXYChanged=true` |
| 另存独立副本 | **可行** | 全程在独立副本 `api-write-probe` 操作，`pcb_Document.save()=true` 落盘；磁盘 `PCB1.epcb2` 新增 `STRING` 记录 `x:5100,y:5050,text:XCHECK-MOVE`；仓库原件零接触 |
| 保存关闭重开保留修改 | **可行** | 3 次 `open→get→close` 均读回 x=5100/y=5050，其余属性不变 |
| 无关对象零变化（计数+坐标） | **可行** | 计数 comp12/pad25/line2/arc0/via0/net2/silkAttr12 不变（仅 string 0→1）；3 次重开快照与基线**逐项坐标完全一致**（comps/pads/lines/silkAttr/nets 全等） |

### 14.3 稳定性（3 次保存关闭重开）

| 轮次 | targetString x/y | text/fontSize/layer | 计数 | 无关坐标 |
| --- | --- | --- | --- | --- |
| 重开 1 | 5100 / 5050 | XCHECK-MOVE / 45 / 3 | comp12 pad25 line2 silkAttr12 string1 | 与基线全等 |
| 重开 2 | 5100 / 5050 | 同上 | 同上 | 与基线全等 |
| 重开 3 | 5100 / 5050 | 同上 | 同上 | 与基线全等 |

### 14.4 可复用 invoke 脚本（供 apply-fix 后端）

**`tmp-eda\move-silkscreen-api.js`**（参数化，`__CLI__.args`）：

```powershell
lceda-pro invoke --session <id> --code-file <workspace>/tmp-eda/move-silkscreen-api.js `
  --args '{"objectId":"<图元ID>","x":<新X mil>,"y":<新Y mil>,"pcbUuid":"<可选>","save":true}'
```

- 流程：工程树就绪等待 → 打开/激活 PCB → `get(objectId)` 自动识别 STRING/ATTR → `modify(id,{x,y})` 只改坐标 → 重新 `get` 验证 `onlyXYChanged` → `pcb_Document.save()`。返回 `{objectId,kind,before,after,target,onlyXYChanged,saved}`。
- **实测通用性**：① 独立 STRING `9ba9eada33567e36`（invoke20/21）；② 元件位号丝印 `af904f310668056ee18`（C1）往返移动 +10/+5 再精确还原（`reuse-attr-forward.json`/`reuse-attr-back.json`，`onlyXYChanged=true`、`saved=true`）。
- **API 细节（如实记录）**：位号对象在文件中是 `ATTR` 记录（`key=Designator`），但 `pcb_PrimitiveString.get/modify` 也能按 id 解析并修改它（客户端跨类解析），修改正确持久化到底层 ATTR 记录（磁盘核验还原 x=261.2182）。脚本 STRING 优先、ATTR 兜底，两条 `modify` 路径均接受 `{x,y}`，对两类丝印对象都有效。

### 14.5 结论

经官方对象 API 移动独立丝印文本**稳定可行**：定位/只改 x/y/独立副本保存/重开保留/无关对象零变化五项全部通过，3 次重开一致。推荐 `move-silkscreen-api.js`（`pcb_PrimitiveString.modify`/`pcb_PrimitiveAttribute.modify` 只改 `{x,y}`）作为 apply-fix `move_silkscreen` 的**官方 API 后端**，相较直接改文本日志可避免行尾/元数据规范化噪声（参见第 15 节空操作基线）。

### 14.6 证据文件（临时区 `<workspace>\tmp-eda\`）

| 文件 | 内容 |
| --- | --- |
| `api-write-probe/` | 写入实验独立副本（含移动后的独立 STRING） |
| `str-PCB_PrimitiveString.create.txt` / `str-PCB_PrimitiveString.modify.txt` / `str-IPCB_PrimitiveString.txt` / `str-IPCB_PrimitiveStringModifyOptions.txt` / `method-PCB_PrimitiveAttribute.modify.txt` / `str-IPCB_PrimitiveAttributeModifyOptions.txt` | STRING/ATTR 创建/修改/选项签名 |
| `invoke20.js` / `invoke20-result.json` | 基线快照 + 创建 STRING + 只改 x/y + 保存 + 无关零变化对照 |
| `invoke21.js` / `apiwrite-reopen-1.json` / `apiwrite-reopen-2.json` / `apiwrite-reopen-3.json` | 3 次重开读回与快照 |
| `move-silkscreen-api.js` | **可复用参数化移动脚本** |
| `reuse-attr-forward.json` / `reuse-attr-back.json` | 可复用脚本 ATTR 往返移动实测 |
| `apiwrite-open.txt` | 打开输出 |

---

## 15. 空操作对照抖动基线（2026-12-16，EPRJ3-RTV v1 §2.4 对照组 B）

**目的**：对 silk-over-pad 副本做「打开→保存→关闭→重开」**不做任何设计修改**，重复 3 次，测出客户端**自身保存抖动**（行尾/元数据/排序/改名），作为区分「apply-fix 修复引起的变化」与「客户端规范化噪声」的关键基线。

### 15.1 方法

- 原始 A（基线）：`tests/fixtures/silk-over-pad/project`（全文件 CRLF；PCB1.epcb2 132583 B；丝印 C1 在 288.889/284.33 mil 未修复位）。
- 工作副本：`tmp-eda\noop-control\`（A 的完整复制）。
- 每轮：`open --headless` → `invoke22.js`（逐图页 `sch_Document.save()` P1/P2/P3 + `pcb_Document.save()`，**无任何设计修改**）→ `session close --destroy` → 重开。共 3 轮。
- 每轮对照：逐文件 SHA256（共享读绕过文件锁）+ 字节数/CR 数 + 离线 `parse_eprj3_project` 设计指纹（summary + 元件/焊盘/走线/丝印坐标 + 图页计数）。

### 15.2 设计指纹：3 轮完全一致（零设计变化）

`summary` 全程 `{schematic_pages:3, schematic_device_components:12, schematic_raw_components:21, schematic_nets:2, pcb_documents:1, pcb_components:12, pcb_pads:25, pcb_tracks:2, pcb_nets:2, total_unique_nets:2}`；元件/焊盘/走线/丝印坐标逐项与原始 A 全等（丝印 C1 始终 288.889/284.33 mil）。**空操作保存不改任何设计数据。**

### 15.3 文件抖动分类（客户端规范化噪声）

| 文件 | 抖动类型 | 细节 |
| --- | --- | --- |
| `eprj3-example.eprj3`（清单） | **行尾规范化** | CRLF→LF，3375→3246 B（-129=CR 数），内容逐字一致 |
| `pcb/PCB1.epcb2` → `pcb/pcb1.epcb2` | **改名 + 行尾 + 元数据 + 坏记录清理** | ① 文件名小写化；② CRLF→LF；③ 记录新增 `ticket` 字段（如 DOCHEAD `ticket:463`）；④ 删除 1 条空尾 LINE 记录（LINE 129→128，即第 12 节 `HEAD_NOT_JSON` 截断记录被客户端自愈）；132583→133008 B；`updateTime/version` 不变；其余 27 类记录计数全同 |
| `sch/Schematic1/P1/P2/P3.esch2`、`Simulation1/2`、`*.ecfg`、`*.evar`、`panel/Panel1.epan2`、`eprj3-intro.md` | **字节不变** | 无设计修改时 `sch_Document.save()` 不重写 `.esch2`；其余文件未被触碰 |

> 记录级直方图对照（`noop-pcb-diff.txt`）：ORIG LINE=129 / NEW LINE=128，其余记录类型计数完全一致；ORIG CRLF(565 CR) / NEW LF(0 CR)；DOCHEAD 由无 ticket 变为带 ticket。

### 15.4 幂等性（一次性抖动，后续零漂移）

| 文件 | 轮1 | 轮2 | 轮3 | 跨轮一致 |
| --- | --- | --- | --- | --- |
| `pcb1.epcb2` SHA256(前16) / 字节 | C69713829A41EDDF / 133008 | 同 | 同 | ✅ |
| `eprj3-example.eprj3` | FFA09628574487BF / 3246 | 同 | 同 | ✅ |
| `P1.esch2` | 5D6244A515778B74 / 148108 | 同 | 同 | ✅ |

首轮 open+save 完成规范化后，第 2/3 轮**无任何进一步变化**（哈希逐字一致）——抖动是**一次性**的，非累积漂移。

### 15.5 结论与协议意义

- 客户端空操作保存引入的是**非设计规范化噪声**：清单行尾、PCB 文件名小写化、PCB 行尾 + ticket 元数据 + 截断坏记录自愈；**设计计数与坐标零变化**，且抖动一次性幂等。
- **对 EPRJ3-RTV 协议的意义**：判断 apply-fix 是否「只改目标、无损其余」时，**不能以整文件哈希/字节相等为准**（客户端保存本身就会改名/改行尾/加 ticket/清坏记录），应以**设计指纹（计数 + 图元坐标）**为不变量。第 12 节 round-trip 与第 14 节 API 写入均采用此口径：目标丝印坐标精确改变、无关设计对象逐项不变，即判无损；文件层面的行尾/改名/元数据差异归入本基线描述的客户端噪声，不算修复副作用。
- 官方 API 后端（§14）与直接改文本（§12）一样经客户端保存，都会触发上述规范化；本基线为两者提供共同的噪声扣除参照。

### 15.6 证据文件（临时区 `<workspace>\tmp-eda\`）

| 文件 | 内容 |
| --- | --- |
| `noop-control/` | 空操作工作副本（3 轮 open+save+close 后） |
| `noop-baseline-hash.json` / `noop-baseline-fp.json` | 原始 A 基线哈希（含字节/CR）与设计指纹 |
| `invoke22.js` / `noop-cycle-1-save.json` / `noop-cycle-2-save.json` / `noop-cycle-3-save.json` | 空操作保存脚本与 3 轮保存返回（schSaved/pcbSaved/counts） |
| `noop-cycle-1-hash.json` / `noop-cycle-2-hash.json` / `noop-cycle-3-hash.json` / `noop-final-hash.json` | 各轮与最终逐文件哈希 |
| `noop-cycle-1-fp.json` / `noop-cycle-2-fp.json` / `noop-cycle-3-fp.json` | 各轮设计指纹 |
| `noop-cycle-1-compare.txt` / `noop-cycle-2-compare.txt` / `noop-cycle-3-compare.txt` / `noop-final-compare.txt` | 各轮 vs 原始 A 抖动分类与指纹一致性 |
| `noop_fingerprint.py` / `noop_compare.py` / `noop_pcb_diff.py` / `noop-pcb-diff.txt` | 指纹/对照/PCB 记录级差异分析脚本与输出 |
