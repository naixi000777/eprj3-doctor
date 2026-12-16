# 真实开源工程跨类型压测与容错加固报告

> **RC2 P1-5 扩充见 §7**：真实工程由 5 个扩充至 14 条目（13 个真实设计工程 + 1 个官方空白模板 MINIMAL 边界），
> 新增计时 / 峰值内存 / coverage / by_rule / 已确认误报（W002 ×38）与覆盖缺口披露；批量脚本 `scripts/scan_real_projects.py`。
> §0–§6 为 RC1 历史记录（5 工程、解析器容错加固），保持不变。

> 对象：`eprj3-doctor` 离线解析器（`project_parser.py` / `log_parser.py` / `units.py`）
> 方法：从公开开源硬件仓库获取 **4 类不同风格** 的真实嘉立创 EDA 专业版 `.eprj3` 工程（另含 1 个补充转换板），
> 全量跑 `parse` / `check` / `validate`，捕获解析器边界异常并修复 + 合成回归。
> 采集日期：2026-12-16（Asia/Shanghai）。所有真实工程仅下载到 `<workroot>\tmp-realscan\`，
> **不 vendor 进本仓库**（来源许可证多为未声明 / GPL / CC-BY-SA / Apache，与本项目 MIT 不兼容）；
> 仓库内只保留本报告与**自造最小合成 fixture**（`tests/fixtures/real-boundary-*`）。

---

## 0. 横向对比表（总览）

| # | 工程 | 风格类型 | 来源 / 许可证 | 规模（图页 / 器件 / 焊盘 / 走线 / 网络） | parse | check（error/warn） | validate（error/warn） | 板框 |
|---|------|----------|---------------|------------------------------------------|:-----:|:-------------------:|:----------------------:|------|
| 1 | RealPassKeyBand | 双层 MCU 板（可穿戴） | GitHub `dfsmhfj/RealPassKeyBand` / 未声明 | 1 / 50 / 219 / 734 / 42 | ✅ 零崩溃 | rc=1（115 / 8） | rc=0（0 / 7） | 单段圆角矩形 30×45 mm |
| 2 | prompt-badge-4layer | 四层高速/电源板 | GitHub `easyeda/using-easyeda-cli-to-design-pcb-with-ai` / 官方示例未附 LICENSE | 1 / 294 / 719 / 2855 / 75 | ✅ 零崩溃 | rc=1（68 / 0） | rc=0（0 / 8） | 单段矩形 96.5×49.5 mm |
| 3 | STM32Ruler | 异形板框（尺子板） | GitHub `klxf/STM32Ruler_Demo.eprj3` / 未声明 | 1 / 32 / 181 / 509 / 50 | ✅ 零崩溃 | rc=1（26 / 7） | rc=0（0 / 10） | **9 段碎片合并** 155×155 mm |
| 4 | case1-555-typec-breath-led | 纯模块小板（555 呼吸灯） | GitHub `linxi27667/agent-eda-flow` / MIT | 1 / 10 / 26 / 0 / 8 | ✅ 零崩溃 | **rc=0（0 / 19）** | rc=1（1 / 937） | 单段矩形 |
| 5 | KicadConv（补充） | 多文档 CBB 转换板 | GitHub `easyeda/kicad-to-easyeda-eprj3` / Apache-2.0 | 3 / 17 / 12 / 18 / 4（2 个 PCB 文档） | ✅ 零崩溃 | rc=1（35 / 17） | rc=1（8 / 21） | 单段矩形 |

**结论：4 类风格（+1 补充）共 5 个真实工程，修复前后 `parse` 均零崩溃完成解析与体检。**
修复消除了 8 类潜在崩溃边界与 1 类碎片板框语义退化；官方样例计数 `12/21/25/2` 与既有测试全部不回归。

> 说明：`check` 退出码 1 表示存在 error 级体检命中（多为设计/静态分析特征，见各工程⑤局限性），**不代表解析器崩溃**；
> `validate` 退出码由官方 `validate-source.js` 决定，反映**源码 schema 一致性**，与解析器无关。
> 工程 4 是唯一 `check` 零 error 的板子（未布线小板，仅丝印/BOM 警告），但其源码 schema 必填字段缺失最多（937 warning）。

---

## 1. 获取过程与范围

1. **首选 oshwhub.com**：尝试 `git clone https://oshwhub.com/<owner>/<project>.git`（`solu/stm32f103c8t6_typec`、
   `trace12364/dian-ci-zhu-ban`、`jialichuang-eda-south-industry-a/fan-ben`）均返回 `repository not found`；
   项目页为 Next.js SPA，附件/设计图区由前端 API 异步渲染，静态抓取拿不到 `.eprj3` 附件直链。
2. **回退 GitHub 真实工程仓库**（任务书允许的次选）：用 GitHub API 搜 `eprj3`，筛除工具类/误匹配仓库
   （如 `ePrj3MyImage`/`ePrj3Me` 实为 .NET 工程），克隆到 5 个含真实 `.eprj3` 工程的仓库，覆盖 4 类风格。
3. 时间盒内（约 20 分钟）完成获取；**4 类风格全部拿到**，另含 1 个 KiCad 转换板作为多文档边界补充。
4. 来源 commit（克隆时 HEAD）：
   - RealPassKeyBand `a60aec0`（2026-12-06）
   - STM32Ruler `b8485fc`（2026-12-06）
   - using-easyeda-cli-to-design-pcb-with-ai `84560a0`（2026-12-03）
   - agent-eda-flow `fb44123`（2026-12-15）
   - kicad-to-easyeda-eprj3 `c9ee416`（2026-11-26）

---

## 2. 压测方法

对每个工程依次执行（`PYTHONPATH=src`，`EPRJ3_VALIDATE_SOURCE_JS=<workroot>\easyeda-format-skill`）：

```bash
# ① 解析取 summary
python -c "from eprj3_doctor.project_parser import parse_eprj3_project as p; print(p(r'<PROJ>').data['summary'])"
# ② 8 项离线体检
python -m eprj3_doctor.cli check <PROJ> --format json
# ③ 官方 JS 源码校验（宽容模式）
python -m eprj3_doctor.cli validate <PROJ> --lenient
```

另用**合成畸形输入探针**（`tmp-realscan/probe.py`）对解析器做边界 fuzz：把真实工程里出现过的字段形态
（字符串化坐标、null、list/dict 结构化值、`"NaN"`、畸形 `path`）注入最小工程，捕获 `ValueError`/`TypeError`。
扫描原始记录类型分布发现：真实工程含大量官方样例没有的图元（`ELE_PLACEHOLDER`/`PRIMITIVE`/`FILL`/`RECT`/`POUR`/`POURED`/`PART`/`CANVAS`/`RULE` 等），解析器按类型过滤天然忽略未知图元，未因此崩溃。

---

## 3. 发现的边界问题与修复

> 修复原则：**容错降级优于崩溃**——未知图元 / 缺失字段 / 历史版本畸形字段 → 跳过或 warning 级记录，不抛异常。
> 每修一处补一个合成回归测试（`tests/test_real_projects.py`，共 **19** 项，CI 不依赖网络）。

### B1 畸形数值字段导致 `float()` 崩溃（8 类，已修复）

- **现象**：PCB/原理图的 `x/y/angle/rotation/centerX/centerY/startX/startY/fontSize/holeDiameter` 等字段
  若为字符串（`"abc"`）、`null`、`list`、`dict`、`"NaN"` 时，裸 `float(...)` 抛 `ValueError`/`TypeError`，整工程解析中断。
- **来源**：真实工程字段形态归纳（RealPassKeyBand 等含 `null` 坐标、字符串化尺寸的历史/第三方导出字段）；探针确认 8 类崩溃。
- **修复**：`units.py` 新增 `safe_float(value, default=0.0, *, warn=None)`——非法/缺失/非有限值降级为默认值，**绝不抛异常**，
  可选收集 warning 级降级记录；4 个单位换算函数统一走 `safe_float`。`project_parser.py` 全部 39 处裸 `float(` 替换为
  带告警收集的 `_f()` 助手；解析入口清空、结束写入 `data["parse_warnings"]`。
- **回归**：`SafeFloatTest`（5 项）+ `MalformedFieldsFixtureTest`（6 项，含「IR 中不得出现 NaN/Inf」全树遍历断言）。

### B2 板框 `path` 的 R 参数畸形导致崩溃（已修复）

- **现象**：`_parse_pcb_path_bbox(["R","x",0,100,50])` / `["R",None,None,100,50]` 抛异常。
- **修复**：R 路径参数先经 `_is_number()` 校验，任一参数非法 → **跳过该板框碎片**（返回 `None`），合法 R 路径行为不变。
- **回归**：`PathBboxTest.test_malformed_rect_args_skip` + `MalformedFieldsFixtureTest.test_malformed_rect_outline_skipped_valid_kept`
  （畸形 R 跳过、合法 R 保留，恰好 1 个板框）。

### B3 碎片化板框产生退化 bbox（真实语义边界，已修复）

- **现象**：**STM32Ruler 实测**板框由 22 段开放 `POLY` 线段拼成（有效 9 段），原解析逐段输出 → 9 个「板框」其中 5 个零宽/零高退化 bbox，
  把一块物理板误报成多块退化板框，误导下游板框相关判断。
- **修复**：收集全部板框碎片，**>1 段时合并为单一并集板框**（`merged=True`、`fragment_count`、保留 `fragments` 溯源列表），
  并记一条 `fragmented_board_outline_merged` warning；**单段闭合板框保持原样**（官方样例不变）。
  合并后 STM32Ruler 板框 = 1 个，并集 155×155 mm，`parse_warnings=1`。
- **安全性**：W003（板框缺失）仅判 `board_outlines` 非空，合并后仍非空 → 规则命中不变；官方样例单板框无 `merged` 标记。
- **回归**：`FragmentedOutlineFixtureTest`（3 项：合并/告警/官方样例不变）。

### 未覆盖项（列为局限，不做推测性修改）

- **R 路径旋转**：`["R",x,y,w,h,rotation,radius]` 的 bbox 当前忽略 `rotation`；5 个真实工程板框 R 旋转均为 0，未触发。
  官方格式文档未明确旋转轴心，为避免引入错误 bbox，**暂不修改**，列为已知局限。
- **ARC / RECT 板框**：layer 11 上的 `ARC`/`RECT` 板框未纳入提取（5 个工程 layer-11 ARC/RECT 均为 0，未触发）；圆形/纯圆弧板框会漏检板框。
- **原理图连通性网络推断**：解析器仅从显式网络标号/网络旗标/端口提取原理图网络名；真实原理图多数网络靠导线连通而无名，
  故 `schematic_nets` 偏少（多为电源旗标），E001 会把「导线已连但无网络名」的原理图引脚报为悬空（静态分析特征，见各工程⑤）。

---

## 4. 逐工程报告（统一结构）

> 语气约定：聚焦**共性设计避坑经验**，对事不对人；命中多为静态分析保守启发或设计特征，非对作者的指责。

### 4.1 RealPassKeyBand — 双层 MCU 板（可穿戴通行带）

**① 工程元数据与解析一致性**
- URL：https://github.com/dfsmhfj/RealPassKeyBand （commit `a60aec0`，克隆 2026-12-16）；许可证：仓库未附 LICENSE（未声明）。
- 类型：双层 MCU 板（主控 QFP + USB + FPC 显示 + 电容触摸 + 电池供电），板框 30×45 mm 圆角矩形（R 路径 radius≈118 mil）。
- 规模：1 图页 / 50 器件 / 219 焊盘 / 734 走线 / 42 网络。`parse` 零崩溃，summary 与原始记录计数一致；`parse_warnings=0`。

**② 规则命中分布**

| rule_id | 规则 | severity | 计数 |
|---------|------|----------|-----:|
| E001 | 未连接网络 / 悬空引脚 | error | 53 |
| E003 | 封装缺失 | error | 2 |
| E004 | 走线宽度与电流不匹配 | error | 60 |
| W001 | 丝印压焊盘 / 丝印出板框 | warning | 6 |
| W002 | BOM 汇总与 LCSC C 号缺失 | warning | 2 |

**③ 典型问题定位**
- E001：PCB 焊盘 `LDO1:4`（x=23.87 mm, y=−24.32 mm，`pcb/PCB1.epcb2:2880`）原始 `padNet:""`——稳压芯片 NC/未用引脚，属**有意悬空**。
- E003：PCB 元件 `TP1`（x=2.20 mm, y=−12.90 mm，`pcb/PCB1.epcb2:2989`）`Footprint=''`——测试点未绑定封装。
- E004：网络 `VCC` 走线宽 0.254 mm < 0.300 mm（x=7.38 mm, y=−1.14 mm，`pcb/PCB1.epcb2:3504`）——按 1 A 载流启发式判定。

**④ 可落地修复建议**
- NC/未用引脚宜在原理图显式标 `No Connect`，避免与「真实悬空」混淆（共性避坑：静态体检无法区分有意 NC 与漏连）。
- 测试点/安装孔等无封装元件补充封装绑定或排除出体检 scope。
- 电源网络按实际载流复核线宽；信号网络不必套用 1 A 电源线宽阈值。

**⑤ 局限性说明**
- E001 含大量 NC/未用 GPIO（有意悬空），静态分析无法识别「有意 NC」，存在保守误报。
- E004 按「每网络 1 A、最小 0.3 mm」保守启发，信号线（mA 级）会被误判；需结合网络类/实际电流。
- 离线静态分析不含导线连通性引擎，原理图侧网络名仅取显式标号（本板仅 3 个电源网络名）。

### 4.2 prompt-badge-4layer — 四层高速/电源板

**① 工程元数据与解析一致性**
- URL：https://github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai （`board/rev3-4layer`，commit `84560a0`）；许可证：官方 easyeda 组织示例仓库，未附 LICENSE。
- 类型：四层板（L1 信号 / In1 GND / In2 5V / L4 信号，含 FR4 芯板 LAYER_PHYS），USB 高速 + 电源路径，96.5×49.5 mm。
- 规模：1 图页 / 294 器件 / 719 焊盘 / 2855 走线 / 75 网络（含 2900 VIA、铺铜 POUR/POURED）。`parse` 零崩溃；`parse_warnings=0`。
- 注：板框 `polyType:"NORMAL"` 但 `layerId:11`，解析器按 layerId 兜底正确识别（验证了 layerId 兜底路径）。

**② 规则命中分布**

| rule_id | 规则 | severity | 计数 |
|---------|------|----------|-----:|
| E001 | 未连接网络 / 悬空引脚 | error | 48 |
| E004 | 走线宽度与电流不匹配 | error | 19 |
| E005 | 原理图与 PCB 位号不一致 | error | 1 |

**③ 典型问题定位**
- E001：PCB 焊盘 `U1:2`（x=44.01 mm, y=−31.53 mm，`pcb/PCB1.epcb2:4706`）未连接——主控未用引脚。
- E004：网络 `5V` 走线宽 0.203 mm < 0.300 mm（x=12.07 mm, y=−30.60 mm，`pcb/PCB1.epcb2:26212`）。
- E005：PCB 元件 `U6`（x=48.39 mm, y=−45.85 mm，`pcb/PCB1.epcb2:25698`）在原理图无对应器件——位号一致性缺口。

**④ 可落地修复建议**
- 四层板电源/地平面完整性需结合铺铜（POUR）复核，静态走线线宽阈值不足以覆盖平面载流。
- E005 提示原理图与 PCB 器件清单对齐（共性避坑：多子块/ hierarchical 原理图易漏同步）。
- 高速差分（USB D+/D−）宜按阻抗/等长约束复核，而非仅线宽。

**⑤ 局限性说明**
- 离线解析不重建铺铜实铜几何，E004 仅看走线线宽，未计入平面/铺铜载流。
- 本板为官方 CLI/AI 生成示例，器件/层数适中，但已覆盖四层 + 大量 VIA/铺铜边界；不代表高密度量产板。
- E001 未用引脚保守误报同 4.1。

### 4.3 STM32Ruler — 异形板框（尺子板）

**① 工程元数据与解析一致性**
- URL：https://github.com/klxf/STM32Ruler_Demo.eprj3 （commit `b8485fc`）；许可证：未声明。
- 类型：异形板框（STM32 尺子板，双层），板框由 **22 段开放 POLY 线段**拼成（有效 9 段，含大量 ARC 丝印刻度）。
- 规模：1 图页 / 32 器件 / 181 焊盘 / 509 走线 / 50 网络。`parse` 零崩溃。
- **解析一致性关键**：修复前板框输出 9 个（5 个退化 bbox）；修复后合并为 1 个并集板框（155×155 mm），`parse_warnings=1`（`fragmented_board_outline_merged`）。summary 计数修复前后不变。

**② 规则命中分布**

| rule_id | 规则 | severity | 计数 |
|---------|------|----------|-----:|
| E001 | 未连接网络 / 悬空引脚 | error | 26 |
| W001 | 丝印压焊盘 / 丝印出板框 | warning | 6 |
| W002 | BOM 汇总与 LCSC C 号缺失 | warning | 1 |

**③ 典型问题定位**
- E001：PCB 焊盘 `U2:4`（x=15.69 mm, y=13.70 mm，`pcb/Ruler1.epcb2:3720`）未连接。
- W001：丝印 `U1` 压焊盘 `U1:36`（x=80.14 mm, y=12.66 mm，`pcb/Ruler1.epcb2:3712`）。
- W002：`USB1`（Type-C，`sch/Ruler1/P1.esch2:5775`）缺有效 LCSC C 号。

**④ 可落地修复建议**
- 异形/拼接板框宜用**单一闭合多段线**表达，避免开放线段碎片（共性避坑：碎片板框会让下游板框/出板框检查失真）。
- 丝印位号避开焊盘（尤其密集刻度区）。
- 接口器件补全 LCSC 编号以便 BOM 配单。

**⑤ 局限性说明**
- 板框并集 bbox（155×155 mm）是碎片外接矩形，**非真实板形面积**；异形板真实轮廓需闭合多段线/圆弧重建，当前未覆盖 ARC 板框。
- E001 中原理图引脚悬空多为「导线已连但无网络名」的静态误报（本板原理图仅 3 个显式电源网络名）。

### 4.4 case1-555-typec-breath-led — 纯模块小板

**① 工程元数据与解析一致性**
- URL：https://github.com/linxi27667/agent-eda-flow （`examples/case1-555-typec-breath-led/board_eprj3`，commit `fb44123`）；许可证：MIT。
- 类型：纯模块小板（555 定时 + Type-C 供电 + 呼吸灯，**无 MCU**），**未布线**（0 走线）。
- 规模：1 图页 / 10 器件 / 26 焊盘 / 0 走线 / 8 网络。`parse` 零崩溃；`parse_warnings=0`。
- **唯一 check 零 error 的工程**（rc=0）：仅丝印/BOM 警告，验证了解析器对「未布线小板」的正确降级（tracks=0 非异常）。

**② 规则命中分布**

| rule_id | 规则 | severity | 计数 |
|---------|------|----------|-----:|
| W001 | 丝印压焊盘 / 丝印出板框 | warning | 9 |
| W002 | BOM 汇总与 LCSC C 号缺失 | warning | 10 |

**③ 典型问题定位**
- W001：丝印 `J1` 压焊盘 `J1:1`（x=5.59 mm, y=6.10 mm，`pcb/PCB1.epcb2:490`）。
- W002：`J1`（USB_5V_IN，`sch/Schematic1/P1.esch2:454`）缺 LCSC C 号。

**④ 可落地修复建议**
- 小板丝印空间紧张，位号宜缩小字号/移出线框区（共性避坑：模块小板丝印压焊盘高发）。
- 补全 LCSC 编号；未布线板在投板前需完成布线与 DRC。

**⑤ 局限性说明**
- 本工程为 AI 生成示例，源码 schema 必填字段缺失最多（validate 937 warning + 1 error），属**源码一致性**问题，非解析器问题。
- 未布线 → 无走线，E004/铺铜类检查不适用；体检零 error 不代表可投板。

### 4.5 KicadConv（补充）— 多文档 CBB 转换板

**① 工程元数据与解析一致性**
- URL：https://github.com/easyeda/kicad-to-easyeda-eprj3 （`example/easyeda/easyeda-eprj3-project`，commit `c9ee416`）；许可证：Apache-2.0。
- 类型：KiCad 转换板，含 **PCB1 + CBB1 两个 PCB 文档**（多文档/复用块边界）。
- 规模：3 图页 / 17 器件 / 12 焊盘 / 18 走线 / 4 网络。`parse` 零崩溃（验证多 PCB 文档聚合）；`parse_warnings=0`。

**② 规则命中分布**

| rule_id | 规则 | severity | 计数 |
|---------|------|----------|-----:|
| E001 | 未连接网络 / 悬空引脚 | error | 10 |
| E002 | 位号重复 / 缺失 | error | 8 |
| E003 | 封装缺失 | error | 6 |
| E004 | 走线宽度与电流不匹配 | error | 6 |
| E005 | 原理图与 PCB 位号不一致 | error | 5 |
| W002 | BOM 汇总与 LCSC C 号缺失 | warning | 17 |

**③ 典型问题定位**
- E001：网络 `$C1_2` 在 PCB 仅 1 个焊盘（x=7.68 mm, y=−7.11 mm，`pcb/PCB1.epcb2:304`）——转换残留单端网络。
- E002：原理图器件位号缺失（`sch/CBB1/P1.esch2:494`，x=86.36 mm, y=142.24 mm）。
- E003：原理图器件 `2c953eea779bfeed` 封装缺失（`sch/CBB1/P1.esch2:494`）。

**④ 可落地修复建议**
- 跨 EDA 转换后需复核位号/封装/网络完整性（共性避坑：转换工程易残留单端网络、空位号、未绑定封装）。
- CBB 复用块器件宜补全位号与封装映射。

**⑤ 局限性说明**
- 转换板源码 schema 偏差较多（validate 8 error / 21 warning，含 error 级 `REF_DANGLING` 悬空引用），属转换一致性问题。
- 多文档聚合下器件/网络计数为跨文档汇总，单文档定位需结合 `file` 字段。

---

## 5. 回归与验收

- **新增测试**：`tests/test_real_projects.py` 共 **19** 项（`SafeFloatTest` 5 + `PathBboxTest` 4 + `FragmentedOutlineFixtureTest` 3 + `MalformedFieldsFixtureTest` 6 + `OfficialCountsGuardTest` 1），全部使用自造合成 fixture / 纯函数探针，**CI 不依赖网络**。
- **新增 fixture**：`tests/fixtures/real-boundary-fragmented-outline/`、`tests/fixtures/real-boundary-malformed-fields/`（自造最小工程，docstring 注明来源 URL 与许可证）。
- **全量回归**：`python -m unittest discover -s tests` → **101 项全绿**（既有 82 + 新增 19；`EPRJ3_VALIDATE_SOURCE_JS=<workroot>\easyeda-format-skill`）。
- **官方样例不回归**：`12/21/25/2`（器件/原始器件/焊盘/网络）计数保持，单板框无 `merged` 标记，`parse_warnings=0`。
- **零崩溃验收**：4 类风格 5 个真实工程修复前后 `parse`/`check`/`validate` 均正常执行无异常。

### 复现命令

```bash
cd <workroot>\eprj3-doctor
set PYTHONPATH=src
set EPRJ3_VALIDATE_SOURCE_JS=<workroot>\easyeda-format-skill
python -m unittest discover -s tests          # 101 项全绿
python -m unittest tests.test_real_projects -v  # 19 项边界回归

# 真实工程压测（工程在 tmp-realscan，不入仓库）
python -m eprj3_doctor.cli check <workroot>\tmp-realscan\STM32Ruler_Demo.eprj3 --format json
python -m eprj3_doctor.cli validate <workroot>\tmp-realscan\RealPassKeyBand --lenient
```

---

## 6. 来源与许可证 Attribution

| 工程 | 仓库 URL | 许可证 | 用途 |
|------|----------|--------|------|
| RealPassKeyBand | https://github.com/dfsmhfj/RealPassKeyBand | 未声明（无 LICENSE） | 双层 MCU 板压测；畸形字段形态归纳 |
| STM32Ruler_Demo.eprj3 | https://github.com/klxf/STM32Ruler_Demo.eprj3 | 未声明 | 异形/碎片板框边界（B3 实测来源） |
| using-easyeda-cli-to-design-pcb-with-ai | https://github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai | 官方示例，未附 LICENSE | 四层高速/电源板压测 |
| agent-eda-flow | https://github.com/linxi27667/agent-eda-flow | MIT | 纯模块小板（case1）压测 |
| kicad-to-easyeda-eprj3 | https://github.com/easyeda/kicad-to-easyeda-eprj3 | Apache-2.0 | 多文档 CBB 转换板补充压测 |

- 真实工程**仅存于 `<workroot>\tmp-realscan\`**，未复制进本仓库；仓库内 `tests/fixtures/real-boundary-*` 为**自造最小合成复现**，
  非原工程数据复制，规避 GPL/CC-BY-SA/未声明许可证与本项目 MIT 的兼容性风险。
- 官方格式校验脚本来源：`<workroot>\easyeda-format-skill`（`validate-source.js`）。
- 本报告命中分析聚焦共性设计避坑经验，对事不对人；各工程命中多为静态分析保守启发或设计特征，不构成对作者的评价。

---

## 7. RC2 P1-5 真实开源工程扩充（5 → 14 条目 / 13 真实设计工程）

> 第六轮评审 P1-5：在 RC1 的 5 个工程基础上扩充真实开源 `.eprj3` 文件夹工程验证。
> 新增 **9 个条目**（8 个真实设计工程 + 1 个官方空白模板 MINIMAL 边界用例），manifest 总计 **14 条目**，
> 其中**真实设计工程 13 个**（落在 10~15 目标区间）。采集日期 2026-12-16（Asia/Shanghai）。
> 第三方工程克隆到仓库外 `<workroot>\real-projects-rc2\`，**不 vendor 进本 MIT 仓库**；
> 每工程证据见 `docs/rc2-real-projects/<name>.json`，批量脚本 `scripts/scan_real_projects.py`（纯标准库 + tracemalloc）。
> 本节为 RC2 增量，§0–§6 为 RC1 历史记录，保持不变。

### 7.0 新增工程总览

| # | 工程 | 类型 | 来源 / 许可 | 规模(页/器件/焊盘/走线/网络) | parse(s) | 峰值内存(MiB) | coverage | findings(E/W) | by_rule |
|---|------|------|-------------|------------------------------|:--------:|:-------------:|:--------:|:-------------:|---------|
| 6 | case2-emc-faulty | 四层 MCU EMC 故障注入板 | `linxi27667/agent-eda-flow` / MIT | 1/12/28/6/8 | 0.0214 | 4.437 | FULL | 25(0/25) | W001×11, W002×12, W004×2 |
| 7 | case2-emc-fixed | 四层 MCU EMC 修复对照板 | `linxi27667/agent-eda-flow` / MIT | 1/13/30/169/8 | 0.0233 | 4.932 | FULL | 25(0/25) | W001×12, W002×13 |
| 8 | case3-io-reva | 工业 IO 模块 RevA | `linxi27667/agent-eda-flow` / MIT | 1/6/18/2/6 | 0.0141 | 2.994 | FULL | 18(7/11) | E001×7, W001×5, W002×6 |
| 9 | case3-io-revb | 工业 IO 模块 RevB | `linxi27667/agent-eda-flow` / MIT | 1/7/20/5/8 | 0.0183 | 3.187 | FULL | 16(3/13) | E001×3, W001×6, W002×7 |
| 10 | case4-signoff-before | 四层工业 IoT 签核前 | `linxi27667/agent-eda-flow` / MIT | 1/9/28/10/10 | 0.0223 | 4.298 | FULL | 18(0/18) | W001×8, W002×9, W004×1 |
| 11 | case4-signoff-after | 四层工业 IoT 签核后 | `linxi27667/agent-eda-flow` / MIT | 1/9/28/10/10 | 0.0215 | 4.306 | FULL | 16(0/16) | W001×7, W002×9 |
| 12 | official-eprj3-example | 官方格式 ground truth（含仿真/Panel） | `easyeda/easyeda-eprj3-format` / 未声明 | 3/12/25/2/2 | 0.0317 | 5.957 | FULL | 0(0/0) | — |
| 13 | skill-schematic-only | 纯原理图工程（无 PCB，含 Panel） | `easyeda/easyeda-eprj3-skill` / MIT | 1/6/0/0/0 | 0.0139 | 1.802 | FULL | 0(0/0) | — |
| 14 | skill-blank-template | 官方空白模板（MINIMAL 边界，非设计工程） | `easyeda/easyeda-eprj3-skill` / MIT | 0/0/0/0/0 | 0.0013 | 0.016 | **MINIMAL** | 0(0/0) | 全 na/disabled |

**补充性能数据点（RC1 既有最大板，RC2 补测）**：`prompt-badge-4layer`（294 器件 / 719 焊盘 / 2855 走线 / 75 网络）
干净 parse **0.672 s**，tracemalloc 峰值 **125.7 MiB**（131,811,278 B），rules 2.273 s，coverage FULL，`parse_deterministic=true`；
RC2 规则集下 by_rule = E001×48 / E004×19 / E005×1 / **W004×380**（RC1 §4.2 记该板 0 warning，差异源于 RC2 启用 W004 环宽规则，2900 VIA 中大量环宽 < 0.15 mm）。
证据：`docs/rc2-real-projects/_supplement_prompt-badge-4layer.json`。

### 7.1 获取过程与许可证

| 工程 | 仓库 URL | revision | 许可证 | subdir |
|------|----------|----------|--------|--------|
| case2-emc-faulty / fixed | https://github.com/linxi27667/agent-eda-flow | `fb44123` | MIT | `examples/case2-4layer-mcu-emc-audit/{faulty,fixed}_board` |
| case3-io-reva / revb | https://github.com/linxi27667/agent-eda-flow | `fb44123` | MIT | `examples/case3-industrial-io-spice-handoff/rev_{a,b}` |
| case4-signoff-before / after | https://github.com/linxi27667/agent-eda-flow | `fb44123` | MIT | `examples/case4-4layer-industrial-signoff/{before,after}_signoff` |
| official-eprj3-example | https://github.com/easyeda/easyeda-eprj3-format | `211ebee` | 未声明（仅 README） | `example/eprj3-example` |
| skill-schematic-only | https://github.com/easyeda/easyeda-eprj3-skill | `98b4d19` | MIT | `workflows/naw-liangshun/05-tests/fixtures/eprj3/schematic-only-filter` |
| skill-blank-template | https://github.com/easyeda/easyeda-eprj3-skill | `98b4d19` | MIT | `templates` |

- `git clone --depth 1` 到 `<workroot>\real-projects-rc2\<repo>\`，`checkout` 固定 revision（pinned full SHA 见 manifest）；
  `project_tree_sha256` 与 `scripts/fetch_real_projects.py` 同约定（排序文件相对路径 + 内容 SHA256 聚合）。
- **候选核实**：GitHub REST API 限流（403），改用 `git ls-remote` / 浅克隆本地枚举核实可达性与 `.eprj3` 目录结构。
  排除项：`agent-eda-flow/examples/stm32f407-industrial-4g`（仅 `design-spec.md` / `.enet`，无 `.eprj3`）、
  `tmp-realscan/fr4-panel-agent`、`tmp-realscan/GitTestPrj.eprj3`（均无 `.eprj3` 工程）。
- 许可证保护：第三方工程（MIT / 未声明）**仅存于仓库外临时目录**，未复制进本仓库；仓库内只保留本报告、manifest 与派生扫描 JSON（分析产物，非源工程复制）。

### 7.2 压测方法（计时 / 计内存 / 确定性）

- `PYTHONPATH=src`；对每工程 `parse_eprj3_project` + `run_rules` + `build_coverage`；规则配置 `load_rules_config(project_dir=...)`（尊重项目 `.eprj3doctor.json`）。
- **双解析采集**：第一遍 `tracemalloc.start()` 计解析峰值内存（Python 堆分配，**非 RSS**）；第二遍**不带 tracemalloc** 计干净 `parse_seconds`，并校验两次 `summary` 一致（全部工程 `parse_deterministic=true`）。
- **tracemalloc 开销披露**：`prompt-badge-4layer` 干净 parse 0.672 s vs traced 5.112 s（约 **7.6×**）。故计时与计内存分遍采集，避免把探针开销误报为解析耗时；小工程两遍差异可忽略。
- `time.perf_counter` 计时；`rules_seconds` / `coverage_seconds` 单独记录。
- **W005 testpoint_coverage 默认 `enabled=false`** → 全部工程该规则状态 `disabled`（如实记录，非漏检）；其余 10 规则按支持对象判 `executed` / `na`。

### 7.3 已确认误报（W002 ×38，FULL 覆盖率下的语义级误报）

**根因**：`agent-eda-flow` 生成工程把 `Supplier Part`（LCSC C 号）写在**元件实例级 ATTR**（`parentId` = 元件实例 uuid，记录 id 形如 `e_comp_attr_R1_1`），
而解析器 / W002 仅从 **device 库级 `META.attributes`** 读取 `Supplier Part`，未并入实例级 ATTR → 器件实际带 C 号却被全报「缺 LCSC C 号」。

**证据**（`case2-emc-fixed/.../P1.esch2`）：
```
{"type":"ATTR","id":"e_comp_attr_R1_1","ticket":583}||{"parentId":"f7b752dee0040a03","key":"Supplier Part","value":"C25803","showKey":false,"showValue":false}|
```
已核对 `parentId f7b752dee0040a03 == R1 元件实例 id`（≠ device_uuid `8a5f4edb562b01b4`）；解析后 `device.attributes` 无 `Supplier Part`。
对照：官方示例把 `Supplier Part` 写在 device `META.attributes`（如 `C2107912`），故 W002 正常（`official-eprj3-example` 0 命中）。

**分布**：case2-faulty ×12（C999001..C999004 私有码 + C14663/C1653/C113946）、case2-fixed ×13（Basic C25803/C25804/C21190）、case3-reva ×6、case3-revb ×7，**合计 38**。
`case4-before/after` 的 W002 ×9 各为**真阳性**（原始工程无任何 `Supplier Part`/`LCSC`，`C0603` 是封装名非 C 号）。

**处置（RC2 已修复）**：lead 已在 RC2 修复此真实误报——解析器捕获元件实例级 `supplier_part`/`add_into_bom`（`project_parser.py`），W002 实例级 ATTR 优先于器件库 META（`rules.py`）。回归 `tests/test_w002_instance_attr.py`（7 用例）；good-board/eprj3-example 0 findings 不变量保持。修复后重扫：`case2-emc-faulty` W002 12→0（总 25→13）、`case2-emc-fixed` W002 13→0（总 25→12）、`case3-io-reva` W002 6→0、`case3-io-revb` W002 7→0（合计消除 38 误报）；**`case4-before/after` W002 ×9 真阳性保留不变**（无 C 号器件仍报）。§7.0 表为修复前发现快照，修复后 by_rule 见 `docs/rc2-real-projects/*.json`（已重扫刷新）。
**附加覆盖缺口**：W002 正则 `^C\d+$` 接受 `C999xxx` 私有码，不区分 Basic/Extended 料费 → case2 注入的 "extended LCSC fees" 按当前规则设计不可检。

### 7.4 未核实问题与覆盖缺口（不宣称完全兼容）

- **W001 丝印压焊盘**（case2×23 / case3×11 / case4×15）：bbox 保守启发判定，丝印实际位置需客户端目检核实（**未核实**，不宣称误报也不宣称真阳性）。
- **E001**（case3-reva ×7 / revb ×3）：U1 引脚悬空 + 单端网络 `VCC3V3`，疑似真实连通缺口；是否有意 NC / 经铺铜连接需设计者确认（**未核实**）。
- **W004 微孔环宽**（case2-faulty ×2 / case4-before ×1）：与注入 'microvias' / 'free-via' 吻合判真阳性（DFM 告警），工艺可接受性**未核实**。
- **注入故障未覆盖**（case2/4 设计说明声明但静态规则未检，如实列缺口）：
  ADC overvoltage（电气物理，超出静态规则）、L2_GND cutout（铺铜 / 平面实铜重建未覆盖）、
  RF width mismatch / fourth-order RF stub / 3W crosstalk（阻抗 / 串扰引擎未实现；E004 仅按 1 A 最小线宽启发）。

### 7.5 修订对照（红绿差异，验证规则对设计变更敏感）

- **case2 faulty → fixed**：W004 2 → 0（微孔修复，24-12 mil vias 环宽 0.1524 mm ≥ 0.15 mm 达标）；走线 6 → 169（完成布线）；0 error 与设计说明 '0 Error' 一致。
- **case3 reva → revb**：E001 7 → 3（U1:4/5 连通修复，剩 U1:6 / VCC3V3）；体现 Git PR 红绿铜皮 diff。
- **case4 before → after**：W004 1 → 0（小孔修复）；W001 8 → 7（multi-ring silkscreen solver 减少 1）。

### 7.6 边界与基准用例

- **official-eprj3-example**（官方格式 ground truth）：summary `12/21/25/2`（器件/原始器件/焊盘/网络）与既有单元测试守卫计数一致；
  68 文档全解析（含 `Simulide1` / `NGspice1` 仿真文档 + `Panel1`），0 unknown / 0 skipped / 0 warnings，FULL，0 findings。作为解析正确性基准。
- **skill-schematic-only**（纯原理图，无 PCB，含 Panel）：E005 / W003 / W001 / E004 / E006 / W004 正确判 `na`（无支持对象）；
  E001 经 `wire_lines` 导线连通判定 0 悬空（RC2 已含导线连通引擎）；W002 0 命中（6 器件均带有效 LCSC）。FULL，0 findings（**正确降级非漏检**）。
- **skill-blank-template**（官方空白模板，非设计工程）：`templates/` 无 sch/pcb 子目录，`documents_discovered=0` → **MINIMAL**，全规则 `na`/`disabled`，0 findings；
  验证「0 findings 不得与好板 FULL 同绿」边界。**不计入真实设计工程数**。

### 7.7 客户端抽检状态

**pending**。`lceda-pro` 在 PATH 但需 alive 会话；本轮未做客户端抽检，**不虚构客户端结论**。
各工程 JSON `client_spotcheck.status=pending`，留待最终统一复测。

### 7.8 复现命令（`scripts/scan_real_projects.py` 用法）

```bash
cd <repo>
set PYTHONPATH=src
python scripts/scan_real_projects.py                       # 克隆+扫描9新工程+生成证据+追加manifest（默认）
python scripts/scan_real_projects.py --only official-eprj3-example,skill-blank-template   # 过滤
python scripts/scan_real_projects.py --no-clone            # 仅扫描已克隆工程（缺失则记 failed）
python scripts/scan_real_projects.py --no-manifest         # 只产证据，不动 manifest
python scripts/scan_real_projects.py --dest <workroot>/real-projects-rc2 --out-dir docs/rc2-real-projects
# 单工程体检
python -m eprj3_doctor.cli check <workroot>\real-projects-rc2\agent-eda-flow\examples\case2-4layer-mcu-emc-audit\fixed_board --format json
```

脚本行为：pinned revision 克隆固定 → 双解析（计时/计内存/确定性）→ 规则 → 覆盖率 → 写 `docs/rc2-real-projects/<name>.json`
（重跑保留人工分析字段 `confirmed_false_positives` / `unverified_issues` / `client_spotcheck`）→ 按 name 去重追加 manifest（保留旧条目）。
解析失败如实记 `status=failed` + traceback 并继续，退出码反映失败数。纯标准库（argparse/hashlib/json/subprocess/time/tracemalloc/pathlib/datetime/platform）。

### 7.9 诚实披露声明

- 9/9 新工程 parse **零崩溃**，8 个 FULL + 1 个 MINIMAL（空白模板）；**零崩溃 ≠ 完全兼容**。
- coverage **FULL 仅表示记录类型全识别 / 无跳过**，**不等于语义完全正确**：已确认 W002 ×38 语义级误报（实例级 `Supplier Part` 未读）即为 FULL 下的误报实例。
- 多项注入故障（过压 / 平面割裂 / 阻抗 / 串扰）超出当前静态规则覆盖，如实列缺口（§7.4）。
- 客户端抽检 **pending**，未虚构；W001 / E001 等保守启发命中列为「未核实」，不夸大真阳性也不夸大误报。

### 7.10 新增来源 Attribution

| 工程 | 仓库 URL | 许可证 | 用途 |
|------|----------|--------|------|
| case2-emc-faulty / fixed | https://github.com/linxi27667/agent-eda-flow | MIT | 四层 EMC 故障注入 / 修复对照；W002 误报与 W004 微孔实证 |
| case3-io-reva / revb | https://github.com/linxi27667/agent-eda-flow | MIT | 工业 IO 修订红绿 diff；E001 连通缺口 |
| case4-signoff-before / after | https://github.com/linxi27667/agent-eda-flow | MIT | 签核前后对照；W004 / W001 收敛 |
| official-eprj3-example | https://github.com/easyeda/easyeda-eprj3-format | 未声明（仅 README） | 官方格式 ground truth / 解析基准（含仿真文档） |
| skill-schematic-only | https://github.com/easyeda/easyeda-eprj3-skill | MIT | 纯原理图 na 降级边界 |
| skill-blank-template | https://github.com/easyeda/easyeda-eprj3-skill | MIT | 空模板 MINIMAL 边界（0 findings 不同绿） |

- 第三方工程仅存于 `<workroot>\real-projects-rc2\`，未复制进本仓库；`docs/rc2-real-projects/*.json` 为派生扫描分析产物（计数 / 命中 / 覆盖率），非源工程数据复制。
- 命中分析聚焦共性设计避坑与解析器覆盖缺口，对事不对人，不构成对作者的评价。