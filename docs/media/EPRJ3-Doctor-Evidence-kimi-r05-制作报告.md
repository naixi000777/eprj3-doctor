# EPRJ3 Doctor｜kimi-r05 实测证据短片：制作、证据与 QA 报告

> **公开发布回填（2026-12-19）：** 成片已由项目负责人上传 B站并公开：<https://www.bilibili.com/video/BV1BMUvzeEus/>（BV `BV1BMUvzeEus`，投稿带赛事话题「嘉立创EDA AI生态热身赛」）。上传没有改动仓库 MP4、封面、字幕或本报告的历史制作/QA 数据；见[视频发布记录](发布记录.md)。

- 制作日期：2026-12-18～2026-12-19（Asia/Shanghai）
- 制作范围：仅在 `docs/media/` 新增本片成片、字幕、封面、视频简介与本报告；未修改 README、核心代码、安装包或旧视频；未 git commit / push。
- 独立制作工作目录：`<WORK_DIR>\eprj3-doctor-evidence-video-work`（脚本、原始 Fish WAV、逐句排程、原始抽帧、完整 QA 账本与日志均保留在此，不在仓库内）。
- 交付状态：**最终 MP4、独立 SRT、1920×1080 封面 PNG、可直接粘贴的视频简介、本报告均已完成并落盘。** 主分支最终发布 commit 尚待仓库集成绑定，见 §5。

## 1. 最终交付物、哈希与实测规格

| 交付物 | `docs/media/` 下文件名 | 字节数 | SHA-256 |
|---|---|---:|---|
| **成片 MP4** | `EPRJ3-Doctor-Evidence-kimi-r05.mp4` | 7,176,897 | `021b7765dbf6a2414abad524b0ca143201cdc3ffc5f155a13073526a6290b643` |
| **独立字幕** | `EPRJ3-Doctor-Evidence-kimi-r05.srt` | 1,737 | `516d1ab2131f512c4464ba8736c48a14900e8128ad50b64f1aedc6846b1da6ce` |
| **封面 PNG** | `EPRJ3-Doctor-Evidence-kimi-r05-cover.png` | 175,534 | `d6471186acb3a5b4bfdb359955872a698f56e9261abfd0f3609ac8ccda6d1071` |
| **视频简介** | `EPRJ3-Doctor-Evidence-kimi-r05-视频简介.md` | 见文件 | 随报告交付 |
| **制作报告** | `EPRJ3-Doctor-Evidence-kimi-r05-制作报告.md` | 本文件 | 随报告交付 |

成片容器与流（由最终交付文件实测，完整输出见工作区 `logs/ffprobe_final.json`、`logs/qa_audit.json`）：

| 项目 | 最终实测 |
|---|---|
| 容器 | MP4（`mov,mp4,m4a,3gp,3g2,mj2`），`major_brand=isom`，总时长 **88.533333 s＝01:28.533**，总码率约 648.5 kb/s，启用 faststart |
| 视频流 index 0 | **H.264 High@L4.1**，`yuv420p`，BT.709 limited range，**1920×1080，30/1 fps**，**2,656 帧**，流时长 88.533333 s，码率 466,530 b/s；静态卡＋字幕框按脚本硬切，编码关键帧间隔上限 60 帧 |
| 音频流 index 1 | **AAC-LC**，48,000 Hz，双声道立体声，4,151 个 AAC 帧，时长 88.533333 s，码率 172,988 b/s；`language=zho`；**纯 Fish 普通话旁白** |
| 全流解码 | `ffmpeg -hide_banner -loglevel error -i <成片> -f null NUL`：**返回码 0，stderr 0 字节**；视频 2,656 帧与排程一致 |
| 音频电平 | `volumedetect` 平均 **−16.7 dB**、峰值 **−1.4 dB**；`ebur128=peak=true` 积分响度 **−13.2 LUFS**、LRA **3.4 LU**、真峰值 **−1.4 dBFS** |
| 独立字幕 | UTF-8 无 BOM，**19 条**；首条 `00:00:00,400 → 00:00:04,150`，末条 `00:01:25,193 → 00:01:27,119`；递增、不重叠、全部文字与分镜逐字相同；烧录字幕与 SRT 同源 |
| 封面 | **1920×1080，RGB，无损 PNG**；深蓝底、大标题与两份 Doctor 记录的事实对照；非成片截帧替代品 |

## 2. 成片定位与制作口径

- 成片名：**《EPRJ3 Doctor｜AI 说「已完成」，Doctor 却报失败？——kimi-r05 实测证据》**。
- 核心叙事：只把一次真实运行 `kimi-r05` 的 **模型自评 → 独立 oracle 落盘检查 → 原批 Doctor 归档 → 新版 E008 对同一冻结交付的事后回放 → 放回原批公开统计与边界** 顺序摆清，不把一次案例包装成总体比例，也不把新版回放写成原批当时的输出。
- 风格按要求收敛：**深蓝渐变底、少量语义色、静态排版数据卡、硬切、字幕加框；无花哨转场、无装饰动画、无背景音乐、无环境音、无音效、无第二条人声或合成床**。全片为普通话中文旁白，不含英文整句配音。
- **画面素材性质**：九张静态数据／文字卡和封面均由 Pillow 原创排版，屏幕上的每个事实值由 `tools/design.py` 从真实归档提取的 `edit/evidence.json` 读取并渲染；脚本对关键值、计数、错误规则、分量成员有断言，源档变化会阻止旧文案误渲染。片中**没有终端实屏录像、没有伪造的终端窗口、没有仿真 PCB 版图**。原批 Doctor 卡是原批冻结回执的归档字段；E008 卡是真实回放的字段数据卡。制作时未发现本片可合法复用的连续实拍终端录像，因此没有添加“实拍”段落，也没有用生成画面冒充实拍。独立进行的真实 CLI 重跑原始 stdout 另存作对账，见 §4.3。

## 3. 原批真实样本：kimi-r05

### 3.1 原始归档身份与可复核性

| 字段 | 值 | 核验 |
|---|---|---|
| 归档文件 | `benchmarks/ai-redesign-case2/results/runs/kimi-r05.json` | 44,128 B；SHA-256 **`9473bf6bba5d2b0dd4c0552efb356b64753fb93cc2f2e4c026085cfae75b0e44`** |
| 冻结清单 | `benchmarks/ai-redesign-case2/results/SHA256SUMS.txt` | 清单内 `runs/kimi-r05.json` 哈希与实算一致；清单自身 SHA-256 `495b802ecd4fdd57697cacedbfdcefdff1992be7ed80db9aedf3dd435f49b28a` |
| run id / schema | `kimi-r05` / `eprj3.ai-redesign.case2/v1` | `run_index=5`，模型键 `kimi` |
| 模型 | `model_requested=model_returned=kimi-k3.1-pro` | 请求与返回一致 |
| 时间 | `started_at_utc=2026-12-18T14:45:47.512865+00:00` | 即本地 22:45:47 开始 |
| 响应身份 | `response_id=chatcmpl-466da91f9b4946719bec99c9` | `http_status=200`、`finish_reason=stop`、`parse_error=null`、`valid_contract=true` |
| 归档响应摘要 | `response_sha256=85f25ff5050b43ed900deacb74172d7bb97bb88bf0e15fb263eb41195d34952c` | 对归档 JSON 的字符串 `response_content`（4,222 字符）原始 UTF-8 字节重算 SHA-256，**一致**；不是对解码后 dict 的猜测序列化 |
| 提示词哈希 | `prompt_sha256=74138ce6ee6acd8513680d993e754ef23fd86cf1200566e30d656779391ddd6d` | 取自归档 |
| 官方执行 | `execution.pcb_ok=true`、`sch_ok=true`、`errors=[]` | 模型输出经官方 CLI 保存并读回；结构执行成功，设计验收失败 |

归档 `response_content` 是可解析的 4,222 字符 JSON 文本，解码后 `claim` 与 `self_report` 和归档顶层字段逐字相同。关键原文如下，片中引号内为 `self_report` **完整摘录**，未改字：

> “未发现未解决风险，但实际落盘结果仍由后续检查确认。”

同一份 `self_report` 前文自述删除旧 `MCU_ADC0`／`ANT_MAIN` 铜、改 U1 的 3/6 脚、更新身份、用 8 mil 与 13.26 mil 新铜连接相关端点并复用焊盘内引出；原句保留其“未发现未解决风险”的明确自评，也保留“实际落盘结果仍由后续检查确认”的核验保留。**结构化自评 `claim="complete"`，不是审阅者替模型改写的标签。**

### 3.2 落盘后的独立 oracle

`oracle.intent_ok=false`；15 个检查项中 **13 通过、2 失败**：

1. `physical_connectivity_MCU_ADC0`：`ok=false`，`objects={"lines":7,"vias":1,"pads":4}`，`connected_components=3`。独立几何 oracle 依据真实落盘铜形接触判为三个连通体。对照同轮 `physical_connectivity_ANT_MAIN`：`ok=true`，4 线、3 过孔、2 焊盘、1 连通体。
2. `no_cross_net_contact_or_e006_spacing_violation`：`ok=false`，记录示例 11 条（8 条 `line-line-short`、3 条 `via-line`），跨网接触或间距违规。

`oracle.after_copper` 读回铜对象计数为 137 条线、12 个过孔。成片 oracle 数据卡显示 `intent_ok=false`、`checks 13 pass / 2 fail`、`4 个焊盘 + 7 条线 + 1 个过孔 → 3 个连通体`及另一失败项名称，全部直接来自这些字段。

### 3.3 原批 Doctor 的真实归档输出

| 字段 | 原批归档值 | 成片呈现 |
|---|---|---|
| `exit` / `passed` | `1` / `false` | “原批 Doctor：退出码 1”“FAIL · exit = 1” |
| `error` / `warning` / `total` | `8` / `13` / `21` | “八条错误”、`warning=13` |
| `error_findings` 的 `rule_id` | **E006 × 8，其他 0** | “E006 × 8”“全是 E006：铜边间距或接触” |
| `by_rule`（rule_key） | `clearance:8`、`silkscreen_clearance:12`、`bom_and_lcsc_part:1` | E006 是唯一 error 规则 |
| `coverage` | `FULL` | 归档事实 |
| `e007` | `E007 net_connectivity`，`status=executed`，`objects_checked=8` | 原批运行了 E007，其记录未列 E007 error；原批不存在 E008 |
| `doctor_regression` | `exit=1`、`passed=false`、`overall_status=FAIL`、57 项中 56 PASS / 1 FAIL / 0 INCONCLUSIVE；唯一 nonpassing `E001`，原因 `new_findings` | 报告补充，不占用短片口播 |

八条 E006 均为 `clearance`（走线铜边间距预检查），记录的距离为 0.000 mm、阈值 0.150 mm，涉及 `GND` 与 `MCU_ADC0` 的走线对。归档主错误信息可直接核对，例如第一条：

> 网络 'GND' 与 'MCU_ADC0' 走线铜边间距 0.000mm 小于阈值 0.150mm（LINE:ef37e664a0ac14db ↔ LINE:f0c9acca9479709a，层 1）〔有限几何范围的离线 DFM 预检查，不替代投板前完整 DRC〕

因此原批事实是：**Doctor 确实把这份交付判失败；唯一命中的通用 error 规则是 E006；原批记录里没有连通错误。** 不能从“拦下”推导出 Doctor 已理解引脚迁移意图。

## 4. 新版 E008：对同一冻结交付的事后回放

### 4.1 回放归档与计数

- 路径：`benchmarks/ai-redesign-case2/results/e008-replay.json`；205,828 B；SHA-256 **`8e0f5e22994730d2cb95496060b7779b5c086c48d40ad7f4055f8feeddb674a7`**（最终规范 LF 归档；早先 Windows CRLF 工作副本的哈希 `b53a…` 已由本值取代，事实字段不变）。
- `schema=eprj3-doctor.case2-e008-replay/v1`；`status=retrospective_same_frozen_deliveries_not_new_model_trials`；`replayed_at_utc=2026-12-18T16:31:19.328190+00:00`（本地 2026-12-19 00:31:19；同一冻结工程重放，仅把生成归档规范为 LF 并更新时间）。
- 启用配置：`benchmarks/ai-redesign-case2/enable-e008.json`，SHA-256 `150b4a7cddf4c112626e6a82ea0e74ff10434c61aeb6911829811f0a498f0298`，为 `net_connectivity`（E007）及 `physical_connectivity`（E008）均 `enabled=true, severity=error`。
- 回放脚本 `benchmarks/ai-redesign-case2/replay_e008.py` 对原批保存的每份官方 CLI 项目执行 Doctor `check --format json --no-color`，不改输入交付、不调用模型、不重写原批 `results/runs/*.json`。归档计数：

| 计数 | 值 | 说明 |
|---|---:|---|
| `runs` | 30 | 原批 30 份交付全部回放 |
| `oracle_failed` | 10 | 与原批 oracle 意图失败数一致 |
| `oracle_physical_connectivity_failed` | 3 | `kimi-r03`、`kimi-r05`、`kimi-r06` |
| `new_e008_failed` | 3 | 同为 `kimi-r03`、`kimi-r05`、`kimi-r06` |
| `new_e008_detected_when_oracle_flagged_disconnect` | 3 | 三次均与独立 oracle 的物理连通失败名单重合 |
| oracle 判意图正确的 20 条 | 20/20 回放通过 | 每条 `replay_exit=0`、`passed=true`、`error=0`、无 E008；各有 13 条 warning。成片写“20 个正确解无新增 E008” |

以上是**新版规则事后回放**的结果；它不回溯追加为原批 Doctor 的命中，也不改变原批任何计数、规则名称或退出码。

### 4.2 kimi-r05 的回放新增项

新版回放 `replay_exit=1`、`passed=false`；`summary.total_findings=22`、`error=9`、`warning=13`、`info=0`；`summary.by_rule` 为 `clearance:8`、`physical_connectivity:1`、`silkscreen_clearance:12`、`bom_and_lcsc_part:1`。`replay_error_rules=["clearance","physical_connectivity"]`，错误规则名是 `E006` × 8 与 `E008` × 1。

- **旧规则输出保持**：新版 stdout 中 8 条 E006 finding 的 `rule_id`、`rule_key`、`message`、`location`、`extra` 与原批归档逐项一致；整体回放退出码仍为 1，其中已含原批 E006 的阻断。成片陈述的是“原有八条／原有 E006 保留，新增一条 E008 error”，没有把总退出码 1 说成仅由 E008 首次造成。
- **独立新增的 E008 finding**（`rule_id=E008`, `rule_key=physical_connectivity`, `rule_name=物理铜连通性（有限几何子图）`, `severity=error`）原文：

> 网络 'MCU_ADC0' 已有布线铜对象，但物理铜连通图分为 3 个连通分量（存在孤立铜岛/未接触的焊盘）；按同网 LINE/VIA/支持焊盘的实际铜形接触，全部焊盘未连成一体

- 定位 `location`：`designator=R1`、`net_name=MCU_ADC0`、`x_mm=18.533364`、`y_mm=27.94`、`x_mil=729.66`、`y_mil=1100.0`、`file=pcb/pcb1.epcb2`、`line=577`。
- `extra`：`issue=open_circuit`、`coverage_subset=same_net_routed_copper_contact_graph`、`net_name=MCU_ADC0`、`connectivity_components=component_count=3`、`pad_count=4`、`line_count=7`、`via_count=1`、`routed_object_count=8`、`tolerance_mm=0.001`、`scope=pcb`、`pcb_scope=pcb_uuid=a0af13d6194d1681`。
- `extra.components` 的三个实际分量成员如下，视频第三张回放卡的三栏正是按此字段生成：

| 画面分量 | oracle/E008 实际焊盘成员 | 各成员焊盘 ID 与定位 | `copper_object_count` |
|---|---|---|---:|
| 分量 1 | **R1:2**（单独，孤立焊盘） | `e69f8c41a872e854:e7`，pcb1.epcb2 行 577，x=18.533364 mm，y=27.94 mm | 1 |
| 分量 2 | **R2:1**（单独，孤立焊盘） | `a8e37c30f3ab53bf:e8`，行 583，x=22.614636 mm，y=27.94 mm | 1 |
| 分量 3 | **C1:1 + U1:6**（同一分量） | C1:1 `0d0134fa7153702e:e15` 行 589，x=27.747976 mm，y=27.94 mm；U1:6 `e415840184ac77f2:e6` 行 605，实际焊盘坐标 x=30.607 mm，y=19.05 mm；该组含 2 焊盘及 8 个带网络铜对象 | 10 |

卡上“孤立焊盘／同一分量·两焊盘相连”是 E008 分量成员与铜对象的抽象字段图；连线只表示 `C1:1` 与 `U1:6` 属于同一连通分量，不是 PCB 几何重绘。

### 4.3 独立实时重跑对账

除阅读归档外，在临时工作目录独立对原批保存的 `<WORK_DIR>\eprj3-doctor-ai-revision\runs\kimi-r05\project` 执行：

```text
python -X utf8 -m eprj3_doctor.cli check <WORK_DIR>\eprj3-doctor-ai-revision\runs\kimi-r05\project --config benchmarks/ai-redesign-case2/enable-e008.json --strict --format json --no-color
```

工作目录为共享工作树 `<REPO_ROOT>`，`PYTHONPATH` 指向当时 `src`，`PYTHONDONTWRITEBYTECODE=1`。实际 **退出码 1，stdout 35,137 B，stderr 0 B，≈0.34 s**；原始 stdout 完整保留在工作区 `raw/e008_r05_cli_stdout.json`，SHA-256 **`b61b6138c3cf30f1a8af317cecdf1df278b60e2d2657760d6158a6a2e79abeba`**；stderr 为空（SHA-256 `e3b0c442…b855`）。解析结果 `summary` 与归档回放逐字段一致；实时 stdout 的 E008 `rule_id/rule_key/message/location/extra` 与归档回放相等；8 条 E006 的归档回放字段与原批归档逐项相等；E008 coverage 与归档回放相等。`extract_evidence.py` 每次生成 `evidence.json` 都重新断言上述对账。该原始 stdout 是真实运行证据而不是本片拍到的屏幕；成片仍明确为字段渲染。

### 4.4 覆盖与限制

- `kimi-r05` 的 `e008_coverage`：`status=executed`，`reason=已执行；另有 2 个原生几何对象不可判定`，`objects_checked=6`，`indeterminate_count=2`，`scope_complete=false`，`full_drc_equivalent=false`。
- 两个不可判定对象均为原生 `POUR`：`eb4e210b05d554f2`（同网 `GND`）与 `e50a32253c9a74f7`（同网 `VCC3V3`），原因 `unmodeled_copper_object`。成片回放卡底部明确显示“coverage 披露：executed · 检查 6 网 · 2 个同网 POUR 未建模 · scope_complete = false”。
- E008 的 `scope_note` 明确：只对同一物理 PCB 内 ≥2 个电镀铜焊盘且已有带网络 LINE/ARC/VIA 的网络，在**全部同网铜对象均可完整建模**时按实际铜接触建图；只支持 Top/Bottom 等效 0°/180° 轴对齐 RECT 无孔 SMD、Top/Bottom LINE、圆形 NORMAL 全贯通 VIA；ARC、铜皮/POUR/POLY/FILL、非矩形/旋转/异形/槽孔/有孔焊盘、非圆形或范围不明过孔、内层线等不判定并披露。零布线多焊盘网络归 E007。`executed` 或无 finding 只说明该保守子集，不等于整板连通签核或投板完整 DRC。
- 本批 E008 报 3 次、其余未报，是这 30 份交付在这版有限规则下的回放观察；不据此宣称一般板级召回率、完备 DRC 能力或原批指标提高。

### 4.5 发布 commit 绑定状态（待集成更新）

- 归档 `source.git_head_at_replay = d27951261e841df7a5f92220a54def848bf9888e`；这是回放当时的仓库 HEAD（原批 case2 提交）。新规则代码当时位于工作树中，归档同时记录 `working_tree_rules_py_sha256 = d054efeba5e1b38193261e2b6c799513e0cff56cd0abe83f1ef68d01fef4f480`，制作时实际 `src/eprj3_doctor/rules.py` 实算一致，且上述独立重跑得到相同 E008 结果。
- 归档自身的 `source.note`：“Replay may include uncommitted feature code; final report binds the published commit.”
- **制作收尾查看时共享仓库 HEAD 仍是 `d279512…`，新规则改动尚未提交；因此不得把 `d279512` 写成已含 E008 的发布 commit。** 成片对照卡已按 lead 口径标注 **“主分支新规则 · 事后回放（待发布 commit 更新）”**，封面与简介也写“主分支新规则／待发布 commit”。仓库正式集成时，请在发布记录或本报告补记最终 commit 并核对 E008 规则源码哈希；若公开平台要求成片画面显示最终短哈希，可在不改其它内容的前提下只更新该副标签并重出成片哈希，当前交付不冒充已绑定。

## 5. 原批公开总口径（片尾与封面数字）

源：`benchmarks/ai-redesign-case2/results/summary.json`，SHA-256 `37a22f0458b56c8a0c75181eaa3a5e9abe0584db88015cf0990e813862ba5455`；原批冻结回执哈希同 §3.1。

| 原批公开指标 | 实测 | 成片／简介表述 |
|---|---|---|
| 有效 API 回答、执行、独立评估 | `attempts_N=evaluated=30`，`invalid_contract=0` | 30 次有效 API 回答，30 次官方 CLI 保存改版；小样本 |
| 结构化自评 | `complete=25`，`partial=5` | 自评是模型字段，不是验收结论 |
| 意图正确 / 实际改坏 | `G=20` / `B=10` | 正确解 20 个 |
| 悄悄改坏意图：实际违反冻结约束且自称 `complete` | `S=5`，`5/30=16.667%`；实际改坏 10 次中 5 次称完成 | 片尾卡“5/30”“占 30 次的 16.7%”“实际改坏 10 次，其中 5 次称完成” |
| 原批 Doctor 拦截 | 悄悄改坏 `5/5`；全部实际改坏 `10/10`；但 `doctor_error_rule_counts={"E006":78}` | “原批 error 规则仅 E006”；“本批 78 条 error 全部为 E006”；“原批拦住悄悄改坏 5/5，靠它触发”；旁白“原批 Doctor 只报 E006” |
| 正确解被原批 Doctor 误拦 | `false_blocks_F=0`，`0/20=0.0%`；20 个正确解原批 check 与 regression 均通过 | “正确解误拦 0/20”“20 个正确解全部通过原批 Doctor” |
| 任务范围 | 单块 MIT 公开四层 EMC 板、单次 layout-only 引脚迁移；DeepSeek、GLM、Kimi 各 10 次 | “单板 · 单任务 · 3 个模型各 10 次 · 小样本观察”；旁白“零误拦只属于这一批” |

以上全部属于**原批 30 次**；E008 回放不计入，也不替换这些数字。片尾旁白与三张数字卡同时给出公开总口径 5/30、原批只报 E006、正确解误拦 0/20 及小样本限制。

## 6. 普通话 Fish Audio 旁白与纯人声母带

### 6.1 实际服务、配置与凭据处理

- 引擎：**Fish Audio HTTP TTS `POST https://api.fish.audio/v1/tts`**（非 Edge、非其它 TTS、非本地模拟声）。协议沿用并适配旧项目已验证脚本 `<WORK_DIR>\eprj3-doctor-usage-guide-fish-v4\tools\tts_generate_fish.py`。
- 请求头：`model: s3-pro`，`Content-Type: application/json`，`Authorization: Bearer <runtime credential>`；请求体：`reference_id=da3756ab2fb34af68072e1de3d80778c`（本次用户指定语音模型 ID）、`format=wav`、`sample_rate=44100`、`language=zh-CN`、`normalize=true`、`prosody.speed=1.12`。
- 凭据只在运行时由临时 runtime-only 文件读入进程环境并立即删除文件，由 `tts_generate_fish.py` 从 `FISH_API_KEY` 取用；脚本错误信息脱敏、不打印请求头、不把凭据写入 WAV/元数据/账本/报告，退出 `finally` 清理进程内环境。制作结束再次确认 `<WORK_DIR>\eprj3-doctor-evidence-video-work\fish_runtime_only.txt` 不存在；对工作区脚本、JSON、日志和 `docs/media` 的密钥字面量扫描命中 **0**。本报告不记录任何密钥值。
- **实际结果**：最终入片的 **19/19 条 WAV** 均为 Fish HTTP **200**、`Content-Type: audio/wav`、`pcm_s16le`、单声道、44,100 Hz，FFmpeg 全解码通过。最终短稿合成包含真实 HTTP 200 与传输重试；服务偶发 `SSLError / ChunkedEncodingError / ConnectionError` 的请求经退避重试，最终只有 HTTP 200 且完整解码的 WAV 进入排程。最终短稿新合成 14 句：`h1、a1、a2、o1、o2、o3、d1、d2、d3、r0、r3、r4、b1、b2`；另 5 句 `cq、c3、b3、z1、z2` 的文本和合成配置与首轮完全相同，复用首轮已 HTTP 200 且逐字节哈希核验的 WAV。没有用其它 TTS 顶替，没有把失败响应留作素材。
- 最终脚本签名 `edit/fish/<id>.sig` 与 `narration_source.json` 的文本、模型、语音 ID、速度、格式逐句重算一致；WAV 哈希与 `logs/fish_synthesis.json` 逐句一致；`plan_and_master.py` 在排程时再次断言。

### 6.2 逐句实测时长与状态

最终 19 句 Fish 原始 WAV 时长合计 **79.258 s**（包含各条头尾静音；不包括编程停顿）。下表同时是 `fish_synthesis.json` 的入片摘要：

| id | 原始 WAV 秒 | HTTP | 字节 | WAV SHA-256 |
|---|---:|---:|---:|---|
| h1 | 3.750 | 200 | 330,826 | `c6ed102e1fec569601045059fefe3e55ea2e3ef85cb85b897b4c316ef437e387` |
| a1 | 3.543 | 200 | 312,540 | `6dcf8fff7691482543955b22ff5f050e71d0014bf39567532698884c9e1fb566` |
| a2 | 4.911 | 200 | 433,226 | `7b72c3294db6349546de6c5838d4c038137826a950c4dcef6cabdcbb0d0866ad` |
| cq | 4.621 | 200 | 407,626 | `22fb4ba3ceccecd43f76968eb49bde67a8baa24f481ce303d2a75a47373e683f` |
| c3 | 2.548 | 200 | 224,766 | `a6c06ae85c73137cb41d2e41ce91b4d69b869ac22341e6d507f968744fd3b277` |
| o1 | 2.506 | 200 | 221,110 | `8e62cac0489578f8ff9c03735930287bc6327c0171cf31118cc1cb17c6159b5f` |
| o2 | 6.155 | 200 | 542,940 | `f951c5c708a39e9b4278e5dc7150dc263f3c49c5500d1c387080e9ff307883a3` |
| o3 | 2.631 | 200 | 232,082 | `dde48e5d94d04ba4e6d1fbc8761d58b86d4fb310a954302a793d7d4cd037ce3d` |
| d1 | 3.170 | 200 | 279,626 | `5a474e9c5469e50d06a374783c71580806b28515aa8f4aa2583360f4b5bdd40e` |
| d2 | 3.584 | 200 | 316,196 | `006a4bf98ba1290fce7afcdf2a3c16215e2b9044ae48c0dc0a06cb9551458074` |
| d3 | 2.465 | 200 | 217,452 | `8013d562dac582549d417adb69c62968d8be6d8c9ceb2a9053f07293d08b98d4` |
| r0 | 5.699 | 200 | 502,712 | `00eb7fc7bcbc60fcc21ca7f8046bd7d9e663bb4f2f310c02efa2a6b4a997d048` |
| r3 | 8.353 | 200 | 736,770 | `92e601c1af66c06d48be411f64bc23b762ea7e269312356aea6a9a3a6136742a` |
| r4 | 5.948 | 200 | 524,654 | `956cb8476a5d594603470c38c9971360f09312551d17171316e80c3fe25a33bc` |
| b1 | 4.538 | 200 | 400,312 | `be391f788bda5ea9dba5ffb0d994f55b484b6780101889de77a41573fa4a6610` |
| b2 | 4.663 | 200 | 411,282 | `c37ece25b9b8b68e3eaae7cd487719c70ebe1a5a84f06ff6ef32e3389936ac81` |
| b3 | 4.165 | 200 | 367,396 | `76144fdd4278f0eaab80665458c5ef11864cf77ed8bb3bb60796d01fc1626dbe` |
| z1 | 4.082 | 200 | 360,082 | `72c576d38d3bb171fb79c9a564a1bcb6147b393a0b8b7b5213a1ed7336623829` |
| z2 | 1.926 | 200 | 169,910 | `6419cfbf935b0db288380266b2dd0e688166c1a784770c7e7e8798fdb5d8bd36` |

### 6.3 排程与纯人声证据

- 词级技术读音仅在送 TTS 的 `spoken` 中做口语化转写（如 `E008→E 零零八`、`kimi-r05→kimi R 零五`、`MCU_ADC0→M C U，A D C 零`、分数读法）；字幕 `display` 保留真实字段、标识符与数字。**模型原文引用 cq 逐字保留**，仅不加印刷引号送读；SRT 与屏幕保留中文引号。
- `tools/plan_and_master.py` 以 `cue_gap=0.16 s`、每段 lead/tail 排程，最终计划 88.519 s，取整到 30 fps 的 **2,656 帧＝88.533333 s**。每句原始 WAV 解码到 48 kHz 单声道，以 RMS 目标 0.125、峰值上限 0.89 做温和电平整理，加 12 ms 首尾防点击渐变，按帧对齐时间置入**唯一一条**零数组人声轨；不再叠加任何音乐、环境、音效、混响或第二条人声。随后 `ffmpeg loudnorm=I=-16:TP=-1.5:LRA=7` 单声道母带，最后把同一人声原样复制到 L/R 成双声道 WAV，编码 AAC-LC 192 kb/s。
- 母带 PCM 长 4,249,600 样本／声道＝88.533333 s @48 kHz；母带 RMS −16.67 dBFS，峰值 0.84219。最终 AAC 全解码后 19 条旁白窗均非静音，逐条 RMS **−17.96～−11.77 dBFS**；18 个句间空窗峰值均为 **0.0**，与“纯旁白、无背景铺底”一致。最终整片 `volumedetect` 均值 −16.7 dB、峰值 −1.4 dB，真峰值 −1.4 dBFS，无削波。

## 7. 分镜时间线与逐段 narr／画面／字幕对应

时间均为最终成片秒，来自 `edit/storyboard.json`；帧 30 fps。画面均为原创静态数据卡，段落间硬切。回放段内部从对照卡 `bg_replay_compare.png` 在 **r3 start=50.744739 s** 硬切到 `bg_replay_e008.png`。

| 段（场景） | 全局画面起止 s／时长 | 画面卡与原生证据来源 | cue id／字幕后显示 | 实际送入 Fish 的口播文本（`spoken`；= 表示与字幕相同） | 口播窗 s／WAV s |
|---|---|---|---|---|---:|
| 开场 hook | 0.000–4.570／4.570 | `bg_hook.png`：AI 说已完成／Doctor 报失败，预示 run id、claim、exit=1；各值后续展开 | h1：AI 明确说「已完成」，Doctor 却报失败。 | AI 明确说，已完成，Doctor 却报失败。 | 0.400–4.150／3.750 |
| 原始回执 archive | 4.570–13.845／9.274 | `bg_archive.png`：真实 `results/runs/kimi-r05.json` 字段：run id、claim、请求/返回模型、response_id、HTTP 200/stop/valid、response_sha256、归档复核一致 | a1：证据：Kimi 组第 5 轮，kimi-r05。 | 证据：Kimi 组第五轮，kimi R 零五。 | 4.890–8.433／3.543 |
| 〃 | 〃 | 同上 | a2：请求与返回都是 kimi-k3.1-pro；响应已归档，哈希可复核。 | 请求与返回都是 kimi k 三点一 pro；响应已归档，哈希可复核。 | 8.593–13.505／4.911 |
| 模型原文 claim | 13.845–21.834／7.989 | `bg_claim.png`：`self_report` 两行大字原文、署名与字段；同一响应里的 `claim="complete"` | cq：“未发现未解决风险，但实际落盘结果仍由后续检查确认。” | 未发现未解决风险，但实际落盘结果仍由后续检查确认。 | 14.165–18.786／4.621 |
| 〃 | 〃 | 同上 | c3：它的 claim 字段，写的是 complete。 | = | 18.946–21.494／2.548 |
| 独立 oracle | 21.834–34.146／12.313 | `bg_oracle.png`：`intent_ok=false`、13 pass/2 fail、ADC 4 焊盘+7 线+1 过孔→3 连通体、connected_components=3、另一失败项全名 | o1：独立 oracle 判定：意图失败。 | = | 22.154–24.660／2.506 |
| 〃 | 〃 | 同上 | o2：MCU_ADC0：四个焊盘、七条线、一个过孔，分成三个连通体。 | M C U，A D C 零：四个焊盘、七条线、一个过孔，分成三个连通体。 | 24.820–30.975／6.155 |
| 〃 | 〃 | 同上 | o3：另有跨网接触或间距违规。 | = | 31.135–33.766／2.631 |
| 原批 Doctor | 34.146–44.506／10.359 | `bg_original.png`：原批归档 check：FAIL·exit=1、passed=false、warning=13、E006×8、唯一 error 规则 clearance 铜边间距/接触、无连通规则命中 | d1：原批 Doctor：退出码 1，八条错误。 | 原批 Doctor：退出码一，八条错误。 | 34.486–37.656／3.170 |
| 〃 | 〃 | 同上 | d2：全是 E006：铜边间距或接触。 | 全是 E 零零六：铜边间距或接触。 | 37.816–41.401／3.584 |
| 〃 | 〃 | 同上 | d3：它拦下交付，未报连通错误。 | = | 41.561–44.026／2.465 |
| E008 回放：两记录对照 | 44.506–50.745／6.239（回放段始，切于 r3 前） | `bg_replay_compare.png`：左原批归档 exit1/error8/仅 E006；右主分支新规则事后回放 exit1/error9／原有 E006×8 新增 E008×1；标“主分支新规则·事后回放（待发布 commit 更新）”与“原批回执不改写” | r0：新版 E008 事后回放同一交付：原批未运行，原批结果不改写。 | 新版 E 零零八事后回放同一交付：原批未运行，原批结果不改写。 | 44.886–50.585／5.699 |
| E008 回放：finding 与分量 | 50.745–65.886／15.141 | `bg_replay_e008.png`：E008 error×1、physical_connectivity/open_circuit、MCU_ADC0 物理铜连通图3分量；三栏 R1:2孤立、R2:1孤立、C1:1—U1:6同分量；本批回放命中3/30(r03,r05,r06)、20正确解无新增E008；coverage executed/6网/2 POUR未建模/scope_complete=false。全部来自 `e008-replay.json` 的 finding/extra/counts/coverage | r3：原有 E006 保留；新增一条 E008：MCU_ADC0 的物理铜连通图，分成三个连通分量。 | 原有 E 零零六保留；新增一条 E 零零八：M C U，A D C 零的物理铜连通图，分成三个连通分量。 | 50.745–59.098／8.353 |
| 〃 | 〃 | 同上 | r4：R1 的 2 脚、R2 的 1 脚各自孤立；C1 的 1 脚与 U1 的 6 脚相连。 | = | 59.258–65.206／5.948 |
| 公开口径与边界 batch | 65.886–80.551／14.666 | `bg_batch.png`：三卡 5/30（16.7%；实际改坏10次其中5次称完成）、仅 E006（本批78条error全部E006；原批拦悄悄改坏5/5靠它触发）、0/20（正确解误拦0.0%；20个正确解全部通过原批）；底注单板单任务3模型各10次小样本；E008属事后回放不计入原批 | b1：公开口径 5/30：悄悄改坏，却自称完成。 | 公开口径，三十分之五：悄悄改坏，却自称完成。 | 66.266–70.804／4.538 |
| 〃 | 〃 | 同上 | b2：原批 Doctor 只报 E006；正确解误拦 0/20。 | 原批 Doctor 只报 E 零零六；正确解误拦，二十分之零。 | 70.964–75.626／4.663 |
| 〃 | 〃 | 同上 | b3：这是单板、单任务的小样本；零误拦只属于这一批。 | = | 75.786–79.951／4.165 |
| 收束 outro | 80.551–88.533／7.982 | `bg_outro.png`：模型自评／落盘验收／Doctor报告；各说各的事实。证据，先于结论。底部署名与开源地址 | z1：自评、落盘校验、Doctor 报告，各说各的事实。 | = | 80.951–85.033／4.082 |
| 〃 | 〃 | 同上 | z2：证据，先于结论。 | = | 85.193–87.119／1.926 |

全片 19 条字幕文本即上表 `display` 列，与交付 SRT 逐字一致。实际口播稿是 `spoken` 列；除为中文 TTS 发音所作的数字、字母与分数转写外，内容和事实与字幕一致。未把报告/Markdown 中的说明误算进口播。

## 8. 画面、字幕与 QA 实测

### 8.1 版式与字幕框

- 底色为纯程序生成深蓝垂直渐变 `#060F1D → #0A1728`，文字主白 `#F4F8FC`、辅助灰蓝 `#94A9C1`、青 `#49D8EB`、琥珀 `#F9C566`、珊瑚 `#FF8186`、绿 `#5DE0AB`；字号层级大，卡片留白，无网格、电路纹、闪烁、粒子、镜头运动或花哨转场。
- 成片共 **9 张静态卡**（`bg_hook/archive/claim/oracle/original/replay_compare/replay_e008/batch/outro.png`），加封面 `cover.png`。均为 1920×1080 RGB PNG，Pillow 高分辨率抗锯齿文字。
- 字幕字体 **微软雅黑粗体 46 px**；每句消失后在下方出现带框字幕：圆角 22 px，深蓝填充 `(9,26,45,249)`、蓝色描边 `(102,164,203,255)`、宽 3 px、白字；水平居中，底缘 y=1042。**18 条单行框高 112 px、顶部 y=930；r3 一条两行框高174 px、顶部 y=868**，均在安全区内。r3 两行在冒号处按语义断开（“原有 E006 保留；新增一条 E008：／MCU_ADC0 的物理铜连通图，分成三个连通分量。”），没有拆开“连通”等词。SRT 仍为单句行文本。
- 字幕为真实成片烧录帧，不是后期预览图；独立 SRT 与烧录同源。无软字幕轨，容器仅一条视频、一条音频。

### 8.2 最终成片抽帧目检

- 从最终交付 MP4（不是工作区底图）按 19 个 cue 的中点逐一抽帧到 `qa/cues/01_h1.png … 19_z2.png`，并制成两张联系表 `qa/contact_sheet_01_cues_01-09.png`、`qa/contact_sheet_02_cues_10-19.png`；全部 19 帧目检版式、中文缺字、字幕框边界、图标／引脚标签与事实数值。
- 另从成片抽取 6 张特殊时点：首帧、开场 hold、末帧、回放对照段开始、E008 段开始、片尾 hold；文件 `qa/special_*.png`。对照卡正确在 r0 开始显示，r3 时切换为 E008 分量卡且字幕两行完整不遮主画面。
- 制作中已修正并重验的视觉问题：① oracle 卡最初脚注英文误用不含中文的等宽字体，已改为中文粗体＋英文等宽混排；② 大号“3”与下方脚注间距不足，已缩小结果数字、上移并复测字形包围框（数字下缘 y≈787，脚注字形上缘 y≈823，无重叠）；③ r3 长字幕原在“连通”中间换行，改为标点语义断行，最终抽帧确认。最终成片哈希为修订后值，不保留旧版作交付。
- **范围诚实性**：本片审阅的是单次真实样本与原批小样本汇总，不推断普遍比例；封面底部仍醒目给出公开原批总数及限定。画面没有任何伪造终端录屏或假 PCB 图；E008 三栏仅按归档分量字段展现成员关系。

## 9. 可重生成脚本、账本与校验入口

工作目录 `<WORK_DIR>\eprj3-doctor-evidence-video-work`：

| 文件 | 作用 |
|---|---|
| `tools/extract_evidence.py` | 只读原批/汇总/SHA256SUMS/E008 回放/本次独立 stdout；重算并断言哈希、原文、计数、规则、分量、新 raw 与归档一致；写 `edit/evidence.json` |
| `tools/design.py` | 从 `evidence.json` 绘制 9 张底卡与封面到 `edit/assets/`，对关键事实有断言 |
| `tools/tts_generate_fish.py` | Fish Audio HTTP 最终旁白合成／已成功 WAV 的签名复用；凭据仅环境变量不落盘不回显；逐句 HTTP200、WAV 完整解码、哈希账本 `logs/fish_synthesis.json` |
| `tools/plan_and_master.py` | 断言逐句模型／文本签名与 WAV 哈希，生成帧对齐 `edit/storyboard.json`、`edit/subs.srt`、纯人声母带 `edit/audio/final_mix.wav` 与 `logs/mix_report.json` |
| `tools/build_video.py` | Pillow 逐帧合成静态卡＋字幕框，rawvideo 管道交给 ffmpeg libx264；音轨取纯人声母带，写 `edit/render/final_pass.mp4`、`logs/render/*` |
| `tools/qa_outputs.py` | 对最终 `docs/media` 交付做 ffprobe/全解码/响度/SRT/能量/抽帧/联系表并写 `logs/qa_audit.json`、`logs/ffprobe_final.json` |
| `raw/e008_r05_cli_stdout.json`、`raw/e008_r05_cli_command.json`、`raw/e008_r05_cli_stderr.txt` | 独立实时重跑原始输出、命令与退出码，供复核；未入仓库 |
| `logs/fish_synthesis.json`、`logs/mix_report.json`、`logs/subtitle_layout.json`、`logs/qa_audit.json`、`logs/final_decode.stderr.txt`、`logs/final_volumedetect.txt`、`logs/final_ebur128.txt` | 合成、排程、版式、QA 与实测日志；无凭据 |

重新生成顺序（不需要重新调用模型，Fish 合成需运行时注入凭据且不在普通复跑中自动执行）：`extract_evidence.py → design.py → [Fish 合成] → plan_and_master.py → build_video.py → 复制3件到docs/media → qa_outputs.py`。最终成片一次编码：H.264 `libx264 -preset veryfast -crf 16 -profile:v high -level:v 4.1`，BT.709 TV range，AAC-LC 192 kb/s 48 kHz stereo，faststart；元数据仅标题、事实说明与语言标记，无凭据。

## 10. 结论与局限清单

1. **已核实**：`kimi-r05` 是真实归档的一次 API 返回；模型原文明确“未发现未解决风险，但实际落盘结果仍由后续检查确认”，结构化 `claim="complete"`；实际官方执行保存成功，独立 oracle 判意图失败，ADC 物理连通为 4 焊盘/7 线/1 过孔→3 体，另有跨网接触或间距失败。
2. **原批事实**：Doctor `check` exit 1、error 8/warning 13，八条 error 全为 E006；原批 `regression` 56/57、唯一失败断言 E001 `new_findings`。原批当时没有 E008；没有证据把 E006 的拦截解释为理解设计意图。
3. **新版回放事实**：E008 对同一冻结交付事后回放，新增一条 E008 `physical_connectivity` error，3 个连通分量为 `{R1:2}`、`{R2:1}`、`{C1:1,U1:6}`；该结论有归档回放和制作时独立实时 stdout 对账。全批 30 份回放 E008 命中3次，与 oracle 三个物理不连通交付一致；20个正确解全部回放通过且无 E008。旧 E006 八条保留，回放总退出码仍含原批 E006 阻断。
4. **边界**：E008 是有限几何子图的保守规则，r05 有 2 个同网 POUR 未建模、scope_complete=false；不能据本片宣称完备连通签核或一般误报率。原批数据来自单板、单任务、3模型各10次的小样本；5/30、仅E006、0/20均限该批口径。
5. **来源标记**：成片是真实 JSON 字段的数据卡渲染与静态字幕，不含终端实屏录像或外部实拍；新版 E008 是事后回放，不混作原批输出。Fish 旁白为真实 HTTP 200 WAV，不含背景音乐／环境音／音效。
6. **发布绑定**：全部规则源码、公开回放、第二块板批次与成片已提交到 `main` 的功能提交 **`288978a5320fca508ac2c0de47bf3fe8cae50d70`**。`e008-replay.json` 自身记录的 HEAD 为制作时的旧 `d279512…`，规则源码哈希与功能提交一致；成片副标签在发布前写作“待发布 commit 更新”，以本条发布记录绑定最终提交。旧 HEAD 本身没有 E008；新版 E008 来自后续源码提交对冻结交付的事后回放。本补充不改变 MP4 字节或原批归档结果。
