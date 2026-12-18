# 官方 EasyEDA CLI 实跑：公开证据与复现说明

日期：2026-12-18（Asia/Shanghai）。被测客户端：嘉立创 EDA 专业版 `JLCEDA Pro 4.1.123.e61f456f`，运行模式 `HALF_OFFLINE`。

## 1. 结论

**已取得真实、可复核的官方制造导出，以及一条经官方 API 修改真实公开工程、独立 Doctor 严格门禁、受控回归、官方 API 修复、重新打开并导出的闭环。** 所有证据都是从官方 CLI 回执和落盘文件整理的，不把 API 签名、参考脚本或空返回值当成成功。

| 工作线 | 真实公开工程 | 结果 |
|---|---|---|
| A. 导出可行性 | `STM32Ruler_Demo.eprj3` | 原始公开副本经 `open --headless true`、显式加载 PCB 文档并等待就绪后，官方 getter 与保存 API 生成 Gerber ZIP、BOM XLSX、贴片坐标 XLSX，三件均落盘并打开验证。**该工程只用于 A；其原始版本未通过 Doctor 严格检查，不宣称 A 是完整门禁闭环。** |
| B. 严格门禁闭环 | `agent-eda-flow` 的 `case2-4layer-mcu-emc-audit/fixed_board` | 公开副本原始严格检查 `exit=1`（12 条 W001 警告）→ 官方 API 清理 12 个位号丝印 → 严格检查 `exit=0, 0 findings, FULL` → 受控回归一条 W001，严格 `exit=1` → 官方 API 修复 → 严格 `exit=0, 0 findings, FULL` → 关闭编辑会话、从磁盘全新重开核对 → 官方导出 Gerber/BOM/贴片坐标三件全部成功。 |

原始机器可读清单见 [manifest.json](../evidence/official-cli-loop/manifest.json)，运行环境及版本事实见 [environment.json](../evidence/official-cli-loop/environment.json)，一次独立从零重跑摘要见 [reproducibility.json](../evidence/official-cli-loop/reproducibility.json)。

## 2. 先纠正版本与路径前提

- 指定 venv 的 `D:\new\eprj3-doctor-test-venv\Scripts\eprj3-doctor.exe --version` 实测输出 **`eprj3-doctor 0.3.0`**，其发行元数据也是 `0.3.0`；它不是 0.3.1 可执行文件的证据。
- 仓库 `pyproject.toml` 和 `src/eprj3_doctor/__init__.py` 声明 **0.3.1**。本文的严格门禁使用该 venv 的 Python 加载仓库 `src` 下实际 0.3.1 源码（`PYTHONDONTWRITEBYTECODE=1`，不写仓库）。安装的可执行文件 0.3.0 对 EMC 原始副本也给出同样的 `exit=1, 12×W001, FULL`，其原始报告保留为对照；0.3.0 不与 0.3.1 混称。详见 [environment.json](../evidence/official-cli-loop/environment.json)。
- 首次检查时已有 `lceda-pro` 进程与服务，bridge 已连接且版本匹配。本次只 `doctor`、`mode query`、`session list`、`open`、`invoke`、`session close --destroy true`；从未调用 `stop`、`session abort`、`activate`，未启动/停止共享服务，未触碰他人自建会话。**冷启动服务本身不是本次实测范围**；本次证明的是在可用官方 bridge 上，全程无需手工 GUI 的 headless 流程。

## 3. 先前空 Gerber 的根因与修正

不是 getter 名称问题，也不是合成板就必然无救。决定性的运行时事实是：**headless `open` 成功只表示会话建立，PCB 文档尚未加载。** 初始标签只有 `Start Page`；此时直接调用制造 getter 不可靠。显式执行：

```javascript
const tabId = await eda.dmt_EditorControl.openDocument(pcbUuid);
const ready = await eda.dmt_EditorControl.waitForDocumentReady(tabId, 90000);
// ready === true，且 getSplitScreenTree() 出现 Ruler1 / PCB1 后，再调用制造 getter
const file = await eda.pcb_ManufactureData.getGerberFile(fileName);
const saved = await eda.sys_FileSystem.saveFileToFileSystem(outDir + "/" + storedName, file);
```

脱敏的就绪对比见 [open_pcb_readiness_summary.json](../evidence/official-cli-loop/invoke/open_pcb_readiness_summary.json)；可执行调用代码见 [open_pcb.js](../evidence/official-cli-loop/calls/open_pcb.js)、[export_one.js](../evidence/official-cli-loop/calls/export_one.js)。本次所有官方调用保留 `--ext-uuid eda`（本机 `invoke --help` 的默认值及内置 eda 扩展要求）。

其他经实测的边界：

- `saveFileToFileSystem` 的目标目录必须已存在，否则即使 getter 得到非空 `File` 也返回 `false`；不是非空即成功。
- `eda.pcb_Document.save()` 返回 `true` 只表示保存链路受理，**不保证磁盘已更新**。一次自动重跑中修复调用返回 `saved:true`、内存读回 R1 `y=1150`，紧接着独立 Doctor 仍从旧磁盘读到 `y=1100` 并报 W001；因此必须在门禁或关闭会话前轮询实际 `.epcb2` 内容。见 [reproducibility.json](../evidence/official-cli-loop/reproducibility.json)。
- 安装文档注明 BOM/贴片 CSV 是 UTF-16LE 等特殊编码；本次三类统一使用官方 `File` + 官方保存 API，BOM/PNP 选择原生支持且可核验的 `xlsx`。
- 稳定 API 为 `eda.pcb_ManufactureData.getGerberFile`、`getBomFile`、`getPickAndPlaceFile`；`getManufactureData` 文档注明仅私有化部署版有效，未作为成功路径。

## 4. 工作线 A：STM32Ruler 原始公开板直接导出

- 来源：<https://github.com/klxf/STM32Ruler_Demo.eprj3>，固定提交 `b8485fc911f9e98571d5891d1356d8e5d9f0f178`。
- 许可事实：克隆树无 `LICENSE`、`COPYING`、`NOTICE`，仓库未声明开放许可；仅作为公开可加载样本复制到独立工作目录研究，未改上游，也不把副本对外再分发。
- 原始公开副本未进行设计修改。Doctor 严格基线在安装的 0.3.0 下 `exit=1`，26 error + 25 warning，故不用于“通过后导出”的宣称。

官方导出回执保存在 `evidence/official-cli-loop/invoke/stm32_export_*_invoke.json`，三件二进制存于 [artifacts/stm32-original](../evidence/official-cli-loop/artifacts/stm32-original)：

| 产物 | 字节数 | SHA-256（归档这次运行） | 官方 API 事实 | 内容核验 |
|---|---:|---|---|---|
| `stm32ruler_gerber.zip` | 254816 | `a8d4aaa86e22bd0b830559fa947ff72afc92a337315464b4df65cc68e1149fb3` | `ok:true, saved:true`，返回 `[object File]`，`application/zip`，getter 805 ms，save 6 ms | ZIP CRC 全通过，15 项；含 Top/Bottom 铜层 GTL/GBL、Top/Bottom 丝印 GTO/GBO、Top/Bottom 阻焊 GTS/GBS、Top/Bottom 钢网 GTP/GBP、外形 GKO、钻孔图 GDD、文档 GDL，另有 PTH 与 Via 两个 `.DRL` 和飞针 JSON/说明。GTL 含 4461 个 D01、201 个 D03、8 个 G36 区域并正常 M02 结束；GBL 含 2698 个 D01、84 个 D03。 |
| `stm32ruler_bom.xlsx` | 8191 | `f8383474399dc9bdf19cb54f20f2ea024dfb3422303285bbef2c11160d8ac786` | `ok:true, saved:true`，OOXML MIME，getter 78 ms，save 3 ms | ZIP CRC 通过；工作表 `STM32Ruler_BOMxlsx`，标题+18 组物料行、10 列，含位号、封装、值、厂商料号、LCSC C 号，例如 C1,C2 1uF C52923、U1 STM32F103C8T6 C8734。 |
| `stm32ruler_pnp.xlsx` | 10092 | `b752f819f56f8de903cea33dc7813f3ea1909b0cb97ea5acf994a7b641b8178e` | `ok:true, saved:true`，`getPickAndPlaceFile(name,'xlsx','mm')`，getter 16 ms，save 3 ms | ZIP CRC 通过；工作表 `STM32Ruler_PnP`，标题+32 行元件，18 列，含 Designator、Mid X/Y(mm)、Ref X/Y、Layer、Rotation、Comment、Value 等。 |

## 5. 工作线 B：EMC 公开功能板的初始清理、回归、修复、导出

来源：<https://github.com/linxi27667/agent-eda-flow>，固定提交 `fb441236815e7c0d1c26ed79307064250c25a8cc`，子目录 `examples/case2-4layer-mcu-emc-audit/fixed_board`。仓库根 `LICENSE` 为 MIT。它是该 MIT 仓库的公开功能示例板，不冒称量产产品或本机手工设计；本次真实操作对象是其独立副本。

### 5.1 各阶段独立 Doctor 结果

报告均为仓库 0.3.1 源码的原始 `check --strict --format json` 输出；`--strict` 使 warning 也非零退出。注意报告里的 `summary.passed` 只按 error 计算，不能替代严格退出码。

| 阶段 | 动作 | 退出码 | total / error / warning | by_rule | coverage | 原始报告 |
|---|---|---:|---|---|---|---|
| 原始公开副本 | 官方 API 改前基线 | 1 | 12 / 0 / 12 | W001 ×12 | FULL，64 docs / 1928 records | [original_v031.json](../evidence/official-cli-loop/doctor/emc_original_v031.json) |
| 初始清理后 | 官方 API 移动 12 个位号到焊盘外，保存并确认落盘 | 0 | 0 / 0 / 0 | — | FULL | [cleaned_pass_v031.json](../evidence/official-cli-loop/doctor/emc_cleaned_baseline_pass_v031.json) |
| 受控回归后 | 官方 API 仅把 R1 位号移回原中心位置 | 1 | 1 / 0 / 1 | W001 `丝印 'R1' 压到焊盘 R1:1`，`silk_on_pad` | FULL | [regression_fail_v031.json](../evidence/official-cli-loop/doctor/emc_regression_fail_v031.json) |
| 官方 API 修复后 | 仅把 R1 位号移回已验证的清晰位置 | 0 | 0 / 0 / 0 | — | FULL | [repaired_pass_v031.json](../evidence/official-cli-loop/doctor/emc_repaired_pass_v031.json) |

安装的 0.3.0 可执行文件同样在原始副本报 `exit=1, 12×W001, FULL`，见 [emc_original_v030_installed_exe.json](../evidence/official-cli-loop/doctor/emc_original_v030_installed_exe.json)。

严格通过不是空跑：清理后的 coverage 显示 10 类规则 `executed`（未连接网络/引脚检查 60 对象、重复/缺失位号 26、缺封装 26、丝印 13、线宽电流 159、BOM/LCSC 13、原理图-PCB 一致 26、板框 1、同层铜间距 159、孔环 10），测试点规则依默认配置 `disabled`；无未决对象。它是有限静态规则的 PASS，不等于完整官方 DRC/DFM/电气签核。

### 5.2 真实改了什么

原始 12 个可见顶层丝印位号（`PCB_PrimitiveAttribute`，`key=Designator`，`layerId=3`，`valueVisible=true`）恰好压在封装焊盘中心。初始清理通过官方 `eda.pcb_PrimitiveAttribute.modify(id,{y})` 逐个上移，保留 visible、文字、字号、旋转、X 锚点、元件位置和全部铜；每次调用后 `get` 读回核对。单位按文件/API 为 mil：

| 位号 | 原始 Y | 清理后 Y | 回归注入 | 修复后 Y |
|---|---:|---:|---|---:|
| CN1 | 1100 | 1150 | — | 1150 |
| D1 | 960 | 1010 | — | 1010 |
| R1 | 1100 | 1150 | **回到 1100** | **1150** |
| R2 | 1100 | 1150 | — | 1150 |
| C1 | 1100 | 1150 | — | 1150 |
| C4 | 775 | 820 | — | 820 |
| X1 | 700 | 750 | — | 750 |
| C2 | 520 | 560 | — | 560 |
| C3 | 520 | 560 | — | 560 |
| R3 | 960 | 1000 | — | 1000 |
| CN2 | 960 | 1020 | — | 1020 |
| D2 | 1160 | 1210 | — | 1210 |
| U1 | 700 | 未动 | — | 700 |

“回归”是清理通过后**刻意进行的可逆故障注入**，以独立证明同一规则随后能检出并被官方 API 修复；不把它包装成正常功能迭代。完整对照见 [before_after_designators.json](../evidence/official-cli-loop/before_after_designators.json)（原始 13 组件/39 属性；修复后新会话读回仍 13/39）。

官方调用代码与结构化参数见 [relocate_designators.js](../evidence/official-cli-loop/calls/relocate_designators.js) 和 [requests](../evidence/official-cli-loop/calls/requests)。原始 CLI `invoke` JSON（外层 `ok:true, exit 0`，内层 move 读回及 `saveReturned` 均为真）：

- 初始清理 12 个： [emc_relocate_silks_invoke.json](../evidence/official-cli-loop/invoke/emc_relocate_silks_invoke.json)（813 ms CLI）。
- 回归 R1 `1150→1100`： [emc_regress_r1_invoke.json](../evidence/official-cli-loop/invoke/emc_regress_r1_invoke.json)（1047 ms）。
- 修复 R1 `1100→1150`： [emc_repair_r1_invoke.json](../evidence/official-cli-loop/invoke/emc_repair_r1_invoke.json)（1031 ms）。
- 修复后关闭编辑会话，重新 `open` 同一路径并显式加载 PCB；[emc_inspect_repaired_fresh_invoke.json](../evidence/official-cli-loop/invoke/emc_inspect_repaired_fresh_invoke.json) 是全新会话从磁盘读到的 13 个位号及 12 个目标 Y，证实导出对象是从磁盘重载后的修复版本。

**落盘与规范化事实：** 官方第一次保存将 `PCB1.epcb2` 规范化为小写 `pcb1.epcb2`、重写 PCB 源并生成新的文档/内嵌封装 UUID；因此不同保存状态的整文件字节哈希不同，不能声称“修复后字节等于清理基线”。但清理通过报告与修复通过报告 JSON 完全相等；最终磁盘哈希在 Doctor 修复通过后至导出期间保持一致（本次手工记录 `0edc462e65ff5a73ebc7952c24724537ca40fdbac6e5aa206ae284dd80fdbfc0`，原始副本 `e06de367…`）。保存返回后以实际落盘内容和新会话读回为准。

### 5.3 修复后版本的三类官方导出

回执原文在 `invoke/emc_repaired_export_*_invoke.json`，二进制归档在 [artifacts/emc-repaired](../evidence/official-cli-loop/artifacts/emc-repaired)：

| 产物 | 字节数 | SHA-256（归档这次运行） | 官方回执与内容核验 |
|---|---:|---|---|
| `emc4layer_gerber.zip` | 20559 | `0eddfbb0372c330e903e18f9499de3e661bd1b36c33311b2d2aede37d7485e54` | `ok:true,saved:true`，`[object File]`, `application/zip`，getter 469 ms/save 3 ms；CRC 全通过，16 项，12 个 Gerber 层文件 + 2 个 `.DRL` + JSON/说明。含 GTL、GBL、GTO、GBO、GTS、GBS、GTP、GKO、G1、G2、GDL、GDD。GTL 有 150 D01/40 D03，GBL 有 9 D01/10 D03，内层 G1/G2 各 10 D03（过孔焊盘），GTO 有 391 D01/4 G36，板框 GKO 4 D01，均正常 M02 结束。 |
| `emc4layer_bom.xlsx` | 7013 | `5129666025419537231045470328605ca4fe1bb1edb48a11417f9b1bb56d67d4` | `ok:true,saved:true`，OOXML，getter 78 ms/save 3 ms；CRC 通过，工作表 `EMC4Layer_BOMxlsx`，标题+7 组、10 列，共覆盖 13 个位号；原件是稀疏示例，厂商/LCSC/值列为空，不是可采购成品 BOM。 |
| `emc4layer_pnp.xlsx` | 7805 | `8add50d3998e8c7eae04cea60ac63f155b92616b9046e09eca03de9850deb51e` | `ok:true,saved:true`，OOXML，`getPickAndPlaceFile(name,'xlsx','mm')`，getter 13 ms/save 4 ms；CRC 通过，工作表 `EMC4Layer_PnP`，标题+13 行、18 列，含位号、Mid/Ref/Pad X/Y(mm)、层 T、旋转角、SMD 等。 |

[artifact_checks.json](../evidence/official-cli-loop/artifact_checks.json) 是从归档的六份二进制实际打开后生成的机读核验；官方返回的字节数与落盘 stat 一致，ZIP 无坏 CRC，XLSX 为合法 OOXML。BOM 的语义质量只反映输入：EMC 示例字段稀疏，而 STM32Ruler 的 BOM 有真实料号；两者均不与“生产签核”混同。

## 6. 公开可重跑脚本与测试

- [scripts/reproduce_official_cli_loop.py](../scripts/reproduce_official_cli_loop.py)：跨平台 Python 标准库脚本；`pathlib` 处理路径、无 shell 引号拼接，Windows 下经 CLI argv 传结构化 JSON 由 [cli_capture.py](../evidence/official-cli-loop/repro/cli_capture.py) 转成 `@json:<file>` 展开。脚本内嵌两份公开仓库 URL 与固定完整 commit，在新的 `--run-root` 克隆/复制到自有目录，不修改源或用户项目；只关闭自己新建的 session。
- 回调代码在公开证据 `evidence/official-cli-loop/calls/`，核验器 [verify_artifacts.py](../evidence/official-cli-loop/repro/verify_artifacts.py) 在公开证据 `repro/`，不依赖私有目录。

从仓库根运行（全部为占位或自动发现，按平台传真实值）：

```text
python scripts/reproduce_official_cli_loop.py ^
  --client "<OFFICIAL_CLIENT_EXE>" ^
  --doctor-src "<THIS_REPO>/src" ^
  --run-root "<FRESH_EXTERNAL_WORK_DIR>"
# POSIX 用 \ 续行；也可设 LCEDA_CLI / EPRJ3_DOCTOR_SRC；--only stm32|emc 可分开跑
python evidence/official-cli-loop/repro/verify_artifacts.py ^
  --out "<FRESH_EXTERNAL_WORK_DIR>/artifact_checks.json" ^
  "<FRESH_EXTERNAL_WORK_DIR>/exports/stm32-orig" ^
  "<FRESH_EXTERNAL_WORK_DIR>/exports/emc-final"
```

需要 Python 3.10+、git、可连接的官方客户端/CLI bridge；脚本不调用 `activate/stop/abort`，不承诺在无 bridge 的冷机自行启动服务。成功返回 0 并写 `<run-root>/summary.json`，其中含每次原始 stdout/stderr 路径、退出码、耗时、Doctor 摘要、产物哈希；失败时 finally 仍关闭自己已开的 session。

**独立重跑实测：** 将仓库脚本在仓库外新目录运行，退出码 0；再次得到同四阶段 `1(12W001)→0→1(1W001 R1)→0`，两通过报告相等，6 个新产物均非空且结构验证通过。完整摘要摘录在 [reproducibility.json](../evidence/official-cli-loop/reproducibility.json)。

**不要跨运行比较字节哈希。** Gerber 文本内嵌生成时间（如 `G04 EasyEDA Pro v4.1.123, 2026-12-18 18:55:47`），OOXML/ZIP 也有时间戳；同一公开板连续运行的 STM32 Gerber 分别为 254816 / 254819 / 254834 字节，BOM/PNP 哈希也随 ZIP 元数据变化；EMC 官方保存的 UUID 与导出类似。归档三件套的 SHA-256 只绑定归档的这个 manual run；每次重跑应核验该次 `summary.json` 自己的字节数/哈希、ZIP CRC、制造层与非空表行，不能把旧 SHA 当确定性固化。

## 7. 失败、迭代与遗留边界

1. 合成 `good-board` 的先前空返/超时没有被当作成功，也未用伪造文件补位；成功证据全部来自真实公开工程克隆及官方 getter 返回的 Blob。
2. 脚本从零调试中真实遇到的失败：① headless open 后立即读项目树偶发 `undefined` → 轮询 `waitForReady` 且类型检查；② 目标导出目录不存在时 getter 非空但 save 返回 false → 先创建目录；③ save 返回 true 但磁盘滞后 → 轮询实际 `.epcb2` 位号后才运行门禁；④ 仓库脚本首次调用 helper 的相对路径错误 → 修正 `CALLS_DIR` 后在仓库外新目录整跑 exit 0。这些是工程事实，不能以“API 说保存成功”掩盖。
3. 公开 Art PCB `RenataZer0/pcb-art-zero` 也曾被筛到原始 strict `0 findings/FULL`，但 coverage 显示只有板框规则有对象、其它多为 `na`，不适合作为功能性改板闭环主证据；未以其真空通过替代 EMC 板。其它扫描候选（STM32Ruler 原始、iMUSIC/信标/眼镜工程等）有大量真实 E01/W 告警，未伪称通过。
4. 客户端只验证本机 Windows 官方 `4.1.123.e61f456f` + HALF_OFFLINE；未据此保证其它版本、ONLINE 模式或其它 OS。最初运行环境准备由先前既有进程完成，不是本次脚本冷启动证明。
5. 官方保存会规范化并重写工程，不是最小行级补丁；修改意图仅是位号属性 Y，但字节级全文件 UUID/序列化变化已披露。EMC BOM 字段稀疏、STM32Ruler 许可未声明及 Doctor 原始失败均是真实限制。没有 git commit/push，没有改上游仓库。

自动一致性测试见 [tests/test_official_cli_loop_evidence.py](../tests/test_official_cli_loop_evidence.py)。
