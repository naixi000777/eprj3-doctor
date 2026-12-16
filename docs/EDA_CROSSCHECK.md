# eprj3-doctor 离线解析器 × 嘉立创EDA专业版客户端 交叉验证报告

- **验证日期**：2026-12-16
- **验证对象**：`eprj3-doctor` 离线解析器 `src/eprj3_doctor/project_parser.py`（`parse_eprj3_project`）的 `summary` 统计口径
- **基准工程**：`tests/fixtures/eprj3-example`（客户端仅打开其临时副本，原件零接触）
- **参照客户端**：嘉立创EDA专业版（JLCEDA Pro / `lceda-pro`）桌面客户端内置 CLI
- **方法依据**：`D:\dshwork\easyeda-cli-skill\SKILL.md`（先检测安装；命令/API 一律以本机 `--help` 与 `doc` 实时输出为准；渐进式查询；异步 API 等待屏障；用完关闭自建会话）
- **总体结论**：**9 项核心指标全部一致**。在正确取数口径下，离线解析器统计与客户端 4.1.123 实测逐项吻合；唯一需要记录的口径差异（`allSchematicPages=true` 会纳入仿真文档）经源码与逐页计数证实，属客户端 API 统计范围问题，**非解析器缺陷**。全程无阻塞。

---

## 1. 客户端环境（检测脚本实测）

检测命令：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File D:\dshwork\easyeda-cli-skill\scripts\detect-easyeda-cli.ps1 -Text
```

| 项目 | 实测值 |
| --- | --- |
| 发行版 | `lceda-pro`（mainland，嘉立创EDA专业版 / JLCEDA Pro） |
| 安装目录 | `D:/lceda-pro` |
| 可执行文件 | `D:/lceda-pro/lceda-pro.exe` |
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
Copy-Item -Recurse -Force D:\dshwork\eprj3-doctor\tests\fixtures\eprj3-example D:\dshwork\tmp-eda\eprj3-example
```

```powershell
lceda-pro open --path D:/dshwork/tmp-eda/eprj3-example/eprj3-example.eprj3 --headless true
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

invoke 一律走 `--code-file`（脚本存于 `D:\dshwork\tmp-eda\invoke1.js … invoke4.js`），避免命令行长度限制；每次先查 `ok`，再校验 `value`。

离线对照值取数（**未走 cli.py**，直接调用稳定的 `project_parser`）：

```powershell
$env:PYTHONPATH = 'D:\dshwork\eprj3-doctor\src'
python -c "from eprj3_doctor.project_parser import parse_eprj3_project; import json; print(json.dumps(parse_eprj3_project(r'D:\dshwork\eprj3-doctor\tests\fixtures\eprj3-example').to_dict()['summary'], ensure_ascii=False, indent=2))"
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
- 按 SKILL.md 规则**未执行 `stop`**（需用户明确要求）。`open` 启动的客户端服务进程仍在（4 个 `lceda-pro` 进程，`doctor` 仍 `connected:true`），其对临时副本 `eprj3-intro.md` 的文件锁即来源于此；临时副本按任务约定保留在 `D:\dshwork\tmp-eda\`。

## 8. 阻塞点

**无。** 检测、发现命令、复制、headless 打开、逐页/PCB 计数、网表读取、离线对照、会话关闭、完整性校验全部成功；未遇到登录弹窗、GUI 交互或超时。唯一需人工留意的现象是客户端进程对 `intro.md` 的文件锁（已用共享读绕过，不影响结论）。

## 9. 证据文件

**关键证据已随仓库归档于 [`docs/eda-evidence/`](eda-evidence/)**（检测输出、会话生命周期、4 个 invoke 脚本及其客户端原始返回、离线 summary、完整性比对），评委可直接核验；其余过程性查询记录（`doc api` 渐进查询、`--help` 输出等共 60 余个文件）保留在作者本机临时区 `D:\dshwork\tmp-eda\`，可按需索取。

完整证据清单（临时区 `D:\dshwork\tmp-eda\`，带 📦 者已归档进仓库）：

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
- **落地与清理**：客户端原生工程位于 `C:\Users\Osaka\Documents\LCEDA-Pro\projects\xcheck eprj3-xcheck-1797397237884\`；按 SHA256 逐文件一致复制到 `D:\dshwork\tmp-eda\new-project\` 后，`deleteProject` API 对本地文件夹工程返回 `false`（该 API 面向云端工作区，不处理本地文件夹工程），遂按**已核验的精确路径**用文件系统删除自建原件；用户工程目录恢复为 1 个自有工程、无 xcheck 残留。自建会话以 `session close --destroy true` 关闭。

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

全局命令 `eprj3-doctor.exe`（`C:\Users\Osaka\AppData\Local\Programs\Python\Python311\Scripts\`）：

```powershell
eprj3-doctor parse D:\dshwork\tmp-eda\new-project -o D:\dshwork\tmp-eda\new-project-ir.json
eprj3-doctor check D:\dshwork\tmp-eda\new-project --format json
$env:EPRJ3_VALIDATE_SOURCE_JS='D:\dshwork\easyeda-format-skill'; eprj3-doctor validate D:\dshwork\tmp-eda\new-project --lenient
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

### 11.6 证据文件（临时区 `D:\dshwork\tmp-eda\`）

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
