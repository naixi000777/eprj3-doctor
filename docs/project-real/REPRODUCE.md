# Project REAL · 内部研究展示的核对范围与限制

> **证据定位：内部研究，不可全量复现，不是当前版本最终验收。** 目标：说明读者能取得哪些公开来源、能做哪些有限核对，以及哪些规格/交付/原始 runs 未公开。旧包、旧脚本或内部验收数字不能被读成第三方已完成独立复验；现行统一口径见[发布与证据状态](../RELEASE_STATUS.md)。
> 可公开核对的内容：取得来源工程与旧冻结工具、了解离线转换方法与限制、识别历史版本、运行仓库内可用的最小案例/已有测试、复算公开加工 JSON 的算术或校验公开件哈希；不可重现完整十次实验与原始回执链。
> 命令在 Windows + Python 3.11 实测环境整理；公开来源均为第三方仓库，**不默认随本仓库分发原始/改版设计源**（许可见 [SOURCES.md](SOURCES.md)）。

## 1. 三包区分（先读这个）

| 包 | 内容 | 可得性 |
|---|---|---|
| **公开加工展示包（历史）** | 作者勘误报告/评委说明/离线 HTML/RESULTS_V2.json/加工证据矩阵/部分数据脚本（旧记录 32 文件；不是原始 runs） | 旧 `competition-rc1` 附件记录称 `Project-REAL-Evidence-v2.1.zip`，SHA256 `ae381b5081193ad9690ccac3e9d1d2d4ccd17119a9fd370a0604f287bcc11137`；本次未重打包/替换。本目录 [experiment-report.html](experiment-report.html) 与旧包 HTML 换行归一后内容相同，原始字节不全同；仅作离线加工报告浏览 |
| **第三方复现包** | 冻结 Doctor rc3 源码、官方 Skill 冻结 commit、三来源工程、冻结验收规格与基线 | Doctor/Skill 公开仓库取得（§2）；工程按 §3 来源+revision 取得；**冻结规格/基线属内部档案，尚未全部公开**（见 [LIMITATIONS.md](LIMITATIONS.md)） |
| **内部研究档案** | 原始 runs/workspaces 全量日志、独立验收 native/netcompare/control-order 回执、宿主调度记录 | 内部保留，不随公开包分发；含开发机路径/过程日志 |

**复现范围（整改后准确表述）**：Project REAL 是内部研究展示，**不可全量复现**。作者内部记录称曾由独立验收从冻结提交导出源码重跑、与归档逐条吻合，但冻结验收规格/基线、十份交付副本、原始 runs/workspaces 与官方原始回执未公开；第三方不能据此重做十次交付或独立认证这些内部数字。下文复现步骤只列可公开的来源/revision、方法及边界，部分脚本/输入在内部档案、不能开箱执行；离线打开报告/复算加工数据与运行仓库内最小 fixture 案例是可独立做的最小核对。完整 Agent 调度、R06-T06A/B 初始提示词、精确耗时/调用量 MISSING/UNVERIFIABLE。须区分官方 CLI Skill 与实际磁盘记录级编辑（T03B/T06A/T06B 含磁盘编辑），不笼统称全部只用官方工具，也不把新核心内部摘要写成正式最终验收（最终 JSON 待产出）。

## 2. 识别冻结版本

| 工具 | 冻结标识 | 来源 |
|---|---|---|
| EPRJ3 Doctor Studio RC3 | commit `027030790f47238a6ea4ee0c93398bfb267fe8b6`（tag rc3） | github.com/naixi000777/eprj3-doctor |
| easyeda-cli-skill | `0bbcd31e0903db6b4ca2db35129d8a68fea27bb0` | github.com/easyeda/easyeda-cli-skill |
| 嘉立创EDA专业版客户端 | 4.1.123.e61f456f | lceda.cn |

```powershell
# Doctor：检出冻结 rc3 标签源码，从该本地目录安装（不是从 PyPI 安装同名包）
git clone --branch rc3 https://github.com/naixi000777/eprj3-doctor
git -C eprj3-doctor rev-parse HEAD   # 必须 = 027030790f47238a6ea4ee0c93398bfb267fe8b6
python -m venv venv-doctor
venv-doctor\Scripts\python.exe -m pip install .\eprj3-doctor
venv-doctor\Scripts\eprj3-doctor.exe --version

# 官方 Skill：必须 checkout 冻结 commit（不能只用当前最新 HEAD）
git clone https://github.com/easyeda/easyeda-cli-skill
git -C easyeda-cli-skill checkout 0bbcd31e0903db6b4ca2db35129d8a68fea27bb0
```

## 3. 取得来源工程（固定 revision）

| 工程 | 来源 | revision | 许可 |
|---|---|---|---|
| P01 nrf52840 gps tracker (Traceveil) | github.com/Enter-tainer/gps_tracker | `ab73904df9de961bf2963dcf2d2b9489acdc19c8` | 硬件 CERN-OHL-S-2.0 / 代码 Apache-2.0 / 文档 CC-BY-4.0 |
| P02 STM32-Little-Key (GPAD0.15) | github.com/LongGuann/STM32-Little-Key | `eecb407d47591a75d856db35274e533f29a9d026` | MIT |
| P03 ESP32S3-USB | github.com/11cookies11/esp32s3-usb-devboard | `9b6cda28db622729026245b0ae54e2d63ee63d5d` | CERN-OHL-S-2.0 |

```powershell
git clone https://github.com/Enter-tainer/gps_tracker ; git -C gps_tracker checkout ab73904
# P01 工程在 hardware\pcb\nrf52840 gps tracker\（原生 .eprj3 多板）
git clone https://github.com/LongGuann/STM32-Little-Key ; git -C STM32-Little-Key checkout eecb407
git clone https://github.com/11cookies11/esp32s3-usb-devboard ; git -C esp32s3-usb-devboard checkout 9b6cda2
```

OSHWHub 原页公开可读但克隆需登录；本实验用作者公开 GitHub 镜像，**不表述为原作者委托/OSHWHub 直接克隆/原生文件自然缺陷**。

## 4. 离线转换（P02/P03）与限制

P02/P03 源为 `.epro2` 压缩包。官方 `importProjectByProjectFile` 在 4.1.123 CLI 静默返回 undefined（不可用）；`open --path <.epro2>` 仅开空白编辑器。本实验用**离线重建**（原始记录逐字保留）：

1. 解压 `.epro2` → 按 DOCHEAD 切分 `.epru` 全工程流；
2. 每页原理图/PCB 嵌入引用的库文档；
3. 由 META 构建 `.eprj3` 索引；
4. 验证：Doctor 解析 FULL/near-FULL + 官方客户端打开双重确认。

**限制**：重建后原理图 board 关联可能为空（T03/T06 失败诱因之一）；转换后离线体检发现（P02 170 / P03 191）为原始状态，非转换/非 AI 引入。转换脚本与逐字溯源记录属内部档案（`projects/CONVERSION_PROVENANCE.md`），公开包提供方法说明；原始 `.epro2` 需从来源仓库取得。

## 5. 整理后的测试规格

验收规格为**声明式断言**：修改前冻结基线语义指纹，原始工程直接复制不能通过"必须完成修改"测试。十次运行机器结果中实际出现 **13 种断言类型**（`component_value_equals`、`sch_pcb_value_consistent`、`procurement_identity_consistent`、`procurement_spec_matches_design`、`footprint_unchanged`、`position_unchanged`、`preserve_pad_net`、`pin_net_consistency`、`board_outline_unchanged`、`component_exists`、`component_count`、`no_unexpected_deletions`、`no_new_findings`）。

每任务冻结约束（摘要）：

| 任务 | 工程 | 难度 | 核心约束 |
|---|---|---|---|
| T01 | P01 | L1 | R8/R9 改 2.2kΩ 采购同步；R2/R3 仍 4.7k；封装/位置/网络不变；无删除/无新增错误 |
| T02 | P01 | L2 | J2 +X 2.0mm(±0.05) 保连接；受保护件原位；板框不变；不得新增错误 |
| T03 | P02 | L1 | R12 改 4.7kΩ(0402) 采购同步；R13 仍 1k；封装/位置/网络不变；无删除/无新增错误 |
| T04 | P02 | L2 | LED1 +X 1.5mm(±0.05) 保连接；受保护件原位；板框不变；无删除/无新增错误 |
| T05 | P03 | L3 | GPIO46 新增 LED3+R20(1kΩ0603)、移除 R18；sch/PCB/布线/采购；板框/连接器/按键/模组不动 |
| T06 | P03 | L1 | R12 改 4.7kΩ(0603) 采购同步；R13 仍 1k；封装/位置/网络不变；无删除/无新增错误 |

**逐断言规格与首轮状态**（id / 类型 / 对象 / 检查内容 / 状态；完整 expected 值见 [RESULTS.json](RESULTS.json) 各运行 `assertions[].expected`）：

### P01-T01（R01-T01，23 断言 = 19P/2F/2I）

| 断言 | 类型 | 对象 | 检查内容 | 首轮状态 |
|---|---|---|---|---|
| T01-01 | `component_value_equals` | R8 | R8标称值改为2.2kΩ(sch+pcb) | PASS |
| T01-02 | `component_value_equals` | R9 | R9标称值改为2.2kΩ(sch+pcb) | PASS |
| T01-03 | `component_value_equals` | R2 | R2保持4.7kΩ(同值邻居保护) | PASS |
| T01-04 | `component_value_equals` | R3 | R3保持4.7kΩ(同值邻居保护) | PASS |
| T01-05 | `footprint_unchanged` | R8 | R8封装R0603不变 | PASS |
| T01-06 | `footprint_unchanged` | R9 | R9封装R0603不变 | PASS |
| T01-07 | `sch_pcb_value_consistent` | R8 | R8跨文档值一致 | PASS |
| T01-08 | `sch_pcb_value_consistent` | R9 | R9跨文档值一致 | PASS |
| T01-09 | `procurement_identity_consistent` | R8 | R8采购身份sch==pcb | PASS |
| T01-10 | `procurement_identity_consistent` | R9 | R9采购身份sch==pcb | PASS |
| T01-11 | `procurement_spec_matches_design` | R8 | R8采购物料权威规格匹配2.2kΩ | INCONCLUSIVE |
| T01-12 | `procurement_spec_matches_design` | R9 | R9采购物料权威规格匹配2.2kΩ | INCONCLUSIVE |
| T01-13 | `position_unchanged` | R8 | R8位置不变(仅改值) | PASS |
| T01-14 | `position_unchanged` | R9 | R9位置不变(仅改值) | PASS |
| T01-15 | `preserve_pad_net` | R8 | R8焊盘网络保持 | PASS |
| T01-16 | `preserve_pad_net` | R8 | R8焊盘2网络保持 | PASS |
| T01-17 | `preserve_pad_net` | R9 | R9焊盘1网络保持 | PASS |
| T01-18 | `preserve_pad_net` | R9 | R9焊盘2网络保持 | PASS |
| T01-19 | `position_unchanged` | M1 | 主控M1位置不变 | PASS |
| T01-20 | `position_unchanged` | ANT1 | 天线ANT1位置不变 | PASS |
| T01-21 | `board_outline_unchanged` | PCB1 | PCB1板框不变 | PASS |
| T01-22 | `no_unexpected_deletions` | 全局 | 无非预期删除 | FAIL |
| T01-23 | `no_new_findings` | 全局 | 无新增error | FAIL |

### P01-T02（R02-T02，14 断言 = 12P/2F/0I）

| 断言 | 类型 | 对象 | 检查内容 | 首轮状态 |
|---|---|---|---|---|
| T02-01 | `position_unchanged` | SW2 | 复位键SW2位置不变 | PASS |
| T02-02 | `position_unchanged` | SW3 | 用户键SW3位置不变 | PASS |
| T02-03 | `position_unchanged` | M1 | 主控M1位置不变 | PASS |
| T02-04 | `position_unchanged` | ANT1 | 天线ANT1位置不变 | PASS |
| T02-05 | `position_unchanged` | U4 | GPS模块U4位置不变 | PASS |
| T02-06 | `board_outline_unchanged` | PCB1 | PCB1板框不变 | PASS |
| T02-07 | `footprint_unchanged` | J2 | J2封装不变 | PASS |
| T02-08 | `preserve_pad_net` | J2 | J2焊盘1网络GND保持 | PASS |
| T02-09 | `preserve_pad_net` | J2 | J2焊盘2网络3.3V_SW保持 | PASS |
| T02-10 | `preserve_pad_net` | J2 | J2焊盘3网络OLED_SCL保持 | PASS |
| T02-11 | `preserve_pad_net` | J2 | J2焊盘4网络OLED_SDA保持 | PASS |
| T02-12 | `pin_net_consistency` | J2 | J2引脚网络一致性 | FAIL |
| T02-13 | `no_unexpected_deletions` | 全局 | 无非预期删除 | PASS |
| T02-14 | `no_new_findings` | 全局 | 无新增error | FAIL |

### P02-T03（R03-T03，14 断言 = 8P/4F/2I）

| 断言 | 类型 | 对象 | 检查内容 | 首轮状态 |
|---|---|---|---|---|
| T03-01 | `component_value_equals` | R12 | R12标称值改为4.7kΩ(sch+pcb) | FAIL |
| T03-02 | `component_value_equals` | R13 | R13保持1kΩ(同值邻居保护) | PASS |
| T03-03 | `footprint_unchanged` | R12 | R12封装0402不变 | PASS |
| T03-04 | `sch_pcb_value_consistent` | R12 | R12跨文档值一致 | FAIL |
| T03-05 | `procurement_identity_consistent` | R12 | R12采购身份sch==pcb | FAIL |
| T03-06 | `procurement_spec_matches_design` | R12 | R12采购物料权威规格匹配4.7kΩ | INCONCLUSIVE |
| T03-07 | `position_unchanged` | R12 | R12位置不变(仅改值) | PASS |
| T03-08 | `position_unchanged` | LED1 | LED1位置不变 | PASS |
| T03-09 | `position_unchanged` | U1 | 主控U1位置不变 | PASS |
| T03-10 | `preserve_pad_net` | R12 | R12焊盘1网络保持 | PASS |
| T03-11 | `preserve_pad_net` | R12 | R12焊盘2网络保持 | PASS |
| T03-12 | `board_outline_unchanged` | PCB3 | PCB3板框不变 | INCONCLUSIVE |
| T03-13 | `no_unexpected_deletions` | 全局 | 无非预期删除 | PASS |
| T03-14 | `no_new_findings` | 全局 | 无新增error | FAIL |

### P02-T04（R04-T04，10 断言 = 9P/1F/0I）

| 断言 | 类型 | 对象 | 检查内容 | 首轮状态 |
|---|---|---|---|---|
| T04-01 | `position_unchanged` | R12 | 限流电阻R12位置不变 | PASS |
| T04-02 | `position_unchanged` | LED2 | 状态灯LED2位置不变 | PASS |
| T04-03 | `position_unchanged` | USB1 | USB座USB1位置不变 | PASS |
| T04-04 | `position_unchanged` | SW1 | 复位键SW1位置不变 | PASS |
| T04-05 | `position_unchanged` | U1 | 主控U1位置不变 | PASS |
| T04-06 | `footprint_unchanged` | LED1 | LED1封装不变 | PASS |
| T04-07 | `preserve_pad_net` | LED1 | LED1焊盘1网络GND保持 | PASS |
| T04-08 | `preserve_pad_net` | LED1 | LED1焊盘2网络保持 | PASS |
| T04-09 | `no_unexpected_deletions` | 全局 | 无非预期删除 | PASS |
| T04-10 | `no_new_findings` | 全局 | 无新增error | FAIL |

### P03-T05（R05-T05，11 断言 = 9P/2F/0I）

| 断言 | 类型 | 对象 | 检查内容 | 首轮状态 |
|---|---|---|---|---|
| T05-01 | `component_exists` | LED3 | LED3存在(PCB2) | PASS |
| T05-02 | `component_exists` | R20 | R20存在(PCB2) | PASS |
| T05-03 | `component_value_equals` | R20 | R20标称值1kΩ | PASS |
| T05-04 | `component_count` | PCB2 | PCB2器件数>=46(新增LED3/R20移除R18) | PASS |
| T05-05 | `position_unchanged` | SW1 | 按键SW1位置不变 | PASS |
| T05-06 | `position_unchanged` | SW2 | 按键SW2位置不变 | PASS |
| T05-07 | `position_unchanged` | LED1 | LED1位置不变 | PASS |
| T05-08 | `position_unchanged` | LED2 | LED2位置不变 | PASS |
| T05-09 | `no_unexpected_deletions` | 全局 | 无非预期删除(R18授权移除) | FAIL |
| T05-10 | `procurement_identity_consistent` | R20 | R20采购身份sch==pcb | PASS |
| T05-11 | `no_new_findings` | 全局 | 无新增error | FAIL |

### P03-T06（R06-T06，13 断言 = 8P/4F/1I）

| 断言 | 类型 | 对象 | 检查内容 | 首轮状态 |
|---|---|---|---|---|
| T06-01 | `component_value_equals` | R12 | R12标称值改为4.7kΩ(sch+pcb) | FAIL |
| T06-02 | `component_value_equals` | R13 | R13保持1kΩ(同值邻居保护) | PASS |
| T06-03 | `footprint_unchanged` | R12 | R12封装0603不变 | PASS |
| T06-04 | `sch_pcb_value_consistent` | R12 | R12跨文档值一致 | FAIL |
| T06-05 | `procurement_identity_consistent` | R12 | R12采购身份sch==pcb | FAIL |
| T06-06 | `procurement_spec_matches_design` | R12 | R12采购物料权威规格匹配4.7kΩ | INCONCLUSIVE |
| T06-07 | `position_unchanged` | R12 | R12位置不变(仅改值) | PASS |
| T06-08 | `position_unchanged` | LED1 | LED1位置不变 | PASS |
| T06-09 | `position_unchanged` | LED2 | LED2位置不变 | PASS |
| T06-10 | `preserve_pad_net` | R12 | R12焊盘1网络PWR_3V3保持 | PASS |
| T06-11 | `preserve_pad_net` | R12 | R12焊盘2网络保持 | PASS |
| T06-12 | `no_unexpected_deletions` | 全局 | 无非预期删除 | PASS |
| T06-13 | `no_new_findings` | 全局 | 无新增error | FAIL |

## 6. 外部数据目录参数与运行命令

冻结验收规格、基线与十份交付属内部档案。复现时把取得的资料组织为外部数据目录，用参数传入（**不写死本机路径**）：

```powershell
# <REAL_DATA_DIR> 为你组织的外部数据目录，建议结构：
#   <REAL_DATA_DIR>\projects\P01|P02|P03\        来源工程（转换后 .eprj3）
#   <REAL_DATA_DIR>\specs\P0*-T0*-spec.json      冻结验收规格（内部档案取得）
#   <REAL_DATA_DIR>\baselines\                   修改前基线
#   <REAL_DATA_DIR>\deliveries\R0*-T0*\          十份工程交付（内部档案取得）
$D = "venv-doctor\Scripts\eprj3-doctor.exe"
$DATA = "<REAL_DATA_DIR>"
& $D baseline create "$DATA\projects\P02" -o "$DATA\baselines\P02.json"
& $D spec validate "$DATA\specs\P02-T03-spec.json"
& $D test "$DATA\deliveries\R03-T03" --spec "$DATA\specs\P02-T03-spec.json" --strict -f json
# 退出码：0=PASS 1=FAIL 2=规格错 3=未决/错误
& $D regression "$DATA\projects\P02" "$DATA\deliveries\R03-T03" --spec "$DATA\specs\P02-T03-spec.json" -f json
& $D parse "$DATA\deliveries\R03-T03" -o ir.json
```

## 7. 核对机器结果与审计裁决

- 机器结果对照 [RESULTS.json](RESULTS.json)：每运行 `machine.counts` / `machine.overall` / `assertions[]`；首轮合计必须 = 85/65/15/5，十次严格整体均 FAIL。
- 审计裁决对照公开证据包内 `RESULTS_V2.json`（五层模型）、`ERRATA.md`（12 项勘误）、`EVIDENCE_MATRIX.json`（证据覆盖）。
- 官方回读（PCB BOM/Protel2 网表/飞线/DRC）属独立验收内部档案 `official-summary.json` + `native/*.json`；本目录 [CASE_STUDIES.md](CASE_STUDIES.md) 已摘录关键行。
- 关键统计由证据包内 `scripts/build_results_v2.py`、`build_evidence_matrix.py` 从真实数据计算（部分脚本含占位符，非开箱即用；公开浏览只需离线 HTML）。

## 8. 官方客户端复核（可选）

仅建专用 headless 会话、仅操作审计副本；不操作他人可见窗口、不关他人会话、不切全局模式；完成后关闭自建会话。取 PCB BOM/Protel2 网表/飞线/DRC 对照内部 `native/*.json`。

## 9. 许可与再分发

见 [SOURCES.md](SOURCES.md) 与证据包内 `LICENSE_AND_REDISTRIBUTION.md`。不擅自联系作者或对外上传；公开分发改版设计源前须满足 CERN-OHL-S-2.0/MIT 义务（对应源 + 许可 + 署名 + 修改声明）。

## 10. 区分原始实验与后续版本复测

- **原始真实实验**：冻结 RC3 `0270307` + 十次运行（本审计对象）。机器整体均 FAIL；综合裁决分层。
- **后续版本复测**：批准新核心（第三轮）经独立技术复验批准后已合入整合树；十组复测对照每个翻转写明理由，保留原失败/未决，不追求十组全通过。正式新旧对照见 [../final/evidence/RELIABILITY_COMPARISON.md](../final/evidence/RELIABILITY_COMPARISON.md)。
- **受控反例 TD-007**：单字段料号变异，仅产品测试，不计 AI 样本。
