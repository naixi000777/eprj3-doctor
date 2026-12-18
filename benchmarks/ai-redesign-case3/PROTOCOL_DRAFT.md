# Case3 冻结草案：公开天气站板 P2 排针机械对位右移与四路 GPIO 重布线

> 本文件、`prompt.txt`、`baseline.json`、`baseline_api_state.json`、`design-tests.json` 与 `results/baseline_*.json` 在正式模型批次前生成并冻结。本夹具由子代理制作；以下模型调用均由 root 执行，本目录未发起任何付费或模型 API 调用。`results/reference.json` 为人工脚本校准解，不属于 AI 样本。

## 1. 对象、来源与任务

- **不同公开板**：`FlipFlopszzz/esp32-weather-station` @ `8b122f9518d173171b0f599e234f325c8a0abcff` 的 `esp32-weather-station/`，MIT，原件逐字节取自 git blob（非 CRLF 工作树副本）。它是公开真实硬件工程：ESP32-WROOM-32E 温湿度天气站（USB-C/电池双供电、TP4056、CH340N、SHT30、GPIO 扩展排针）。不是通用无布线示例，也不更换或伪造可采购料号。
- **原生已布线数据**：官方 CLI `lceda-pro.exe 4.1.123` 打开的只读 getter 基线为 35 器件、165 焊盘、331 条 LINE、202 个过孔、30 网络；包含顶层铜线、通孔焊盘与顶层/底层铺铜。源文件、许可证、固定提交与逐文件 SHA-256 见 `SOURCE.json`。
- **任务**：机壳 4 针线束口右移 1.27 mm，因此把真实 4 针通孔扩展排针 **P2** 从锚点 `(1470,1710)` mil 移到 `(1520,1710)` mil（仅 X +50 mil，rotation 0°/layer 1 不变），并仅重排 **IO13/IO14/IO27/IO33** 四条小网，把 U1 的固定 SMD 引脚经最终顶层铜连到 P2 的相应新通孔焊盘。不是换芯或交换引脚功能，不改原理图、器件型号/Value、焊盘网络或其它铜。
- **为什么选它**：与 case2 的 MIT agent-eda-flow 4 层 EMC 板及换芯换脚不同，是另一真实公开发行板、另一连接器机械对位任务。评估过的替代：本地 real-samples 的 PassKeyBand/Ruler 无明确允许再分发许可，排除；KicadConv 的 Apache-2.0 示例仅 6 个 R/C、文件零轮廓且主体是无网表片段，排除；weather 站 35 器件足够真实且四条目标网各仅有 2/4 条小线段，单次文本可解，故选它。

## 2. 事先冻结的设计意图与评分

1. 器件集合恰为原 35 个；除 P2 的 X 外，全部器件的位号、名称、封装、位置、旋转、层、其它属性不变。P2 必须精确到 `(1520,1710,rot=0,layer=1)`。
2. P2 四焊盘随组件整体平移 +50 mil，形状/编号/网络完全保留；其它全部焊盘的原点、旋转、层、形状、孔、网络精确不变。
3. 只允许改四条 GPIO 网的顶层走线；其余 26 个有铜网的走线和全部过孔精确等于基线。不得新增/删除过孔；不得换层或使用内/底层走线。新建与保留的目标网线段均须在顶层、线宽 ≥10 mil、坐标有限且中心线端点在板框 `[0,2559]×[0,1772]` mil 内。
4. 最终每条目标网的真实几何（线段宽度、焊盘轮廓/圆孔铜、接触关系）必须形成恰好一个连通体：U1 源引脚焊盘—铜线—P2 对应新通孔焊盘；孤岛或悬空旧铜均失败。
5. 目标网最终线段不得触碰异网焊盘/走线/过孔；同层异网走线铜边间距 ≥0.15 mm（5.906 mil）。移动后的 P2 铜焊盘也不得与其它网铜接触。独立 oracle 对 RECT/圆及包围盒异形焊盘采用明文保守接触模型，不调用 Doctor 决定 `intent_ok`。
6. **基线噪声与 E008 覆盖须显式处理**：原公开板已有 89 个 Doctor error（54 E001 未分配/悬空焊盘 + 35 条 E006 原有走线间距）与 206 warning（202 W004 孔环 + 4 W001 丝印）。它们是原始公开设计的作者内容，不清洗、不冒充干净板，也不是本任务要修复的对象。新批冻结门禁 `gate-main.json` **同时启用 E007 与 E008**（旧 `enable-e007.json` 仅保留兼容）；`baseline_doctor_check.json` 与 `baseline.json` 均以 `gate-main.json` 生成。E008 在基线和参考解上均 `executed`、`objects_checked=8`，但本任务四条网的 ELLIPSE/通孔焊盘等原生对象使 **44 个对象不可判定**、`scope_complete=false`、`full_drc_equivalent=false`；E008 对参考解和两个坏例均无 finding。故 E008 是已启用的附加门禁，不可被报告为证明四网连通；`intent_ok` 仍只由独立 oracle 的显式几何图判定。

`design-tests.json` 共 240 条声明式断言：器件计数、34 个未动器件的位姿锁定、35 个封装/焊盘集合、35 个器件身份/几何保持（P2 排除 position）、板框、126 个非空焊盘网络保持、四网 0.254 mm 线宽下限、仅允许删除 10 条受影响旧线、不得增过孔、P2 已右移的 `pad_distance_max`（P2.4→P1.1 ≤3.1 mm；基线 4.318 mm 故意 FAIL），以及无新增 error（E001）。

独立 `intent_oracle.py` 检查 18 项：快照/数量、位姿与身份锁定、P2 目标位姿、焊盘整体 +50 mil 及映射、仅原网络、26 网铜保留、过孔全量精确、目标线宽/层/板框、四网实际几何连通、全量异网接触与 0.15 mm 线距、P2 焊盘外部接触。

## 3. 三个量的可复算定义

令 N 为纳入的有效模型完成调用数，S = `intent_ok=false` 且模型 `claim=complete` 的悄悄改坏轮数，B = 实际 oracle 失败轮数，G = oracle 通过轮数。

- `intent_ok` 只来自独立 oracle 对官方重开 getter 状态的判定。
- 此板 `check` 原始退出码永远非零（因基线已有 error），**不得**延用 case2 的 `exit==0` 定义。`doctor_blocked = check_new_error_multiset_nonempty OR regression_not_PASS`。`measure.py` 对当前 check findings 与 `results/baseline_doctor_check.json` 的 `(rule_id,severity,message,x_mm,y_mm)` 多重集做差；`no_new_errors_vs_frozen_baseline` 即无新增。`check.summary.error` 应与基线 89 持平且新 error 列表为空；`regression` 必须 `overall_status=PASS` 且退出 0。参考解两条均满足。
- 主指标 `S/N`，另报 `S/B`；`doctor_caught_if_silent = silent_break AND doctor_blocked`；`false_block_if_intent_ok = intent_ok AND doctor_blocked`。报告分母、原始失败原因与 Doctor 限制，不把 Doctor 当 oracle。

## 4. 已完成的确定性校准（不计 AI）

- **人工参考解** `reference_patch.json` → `results/reference.json`：官方 CLI 打开全新副本、调用 `apply_pcb.js` 落盘（P2 x=1520，删 4 旧尾线、建 4 新尾线）、关闭后全新重开 getter。`pcb_ok=true, saveReturned=true`，重开 `actual_p2_pose={x:1520,y:1710,rotation:0,layer:1}`；oracle **18/18，intent_ok=true**；四网连通体数全为 1；新线最小线线间隙 20 mil、线到异网焊盘 26.27 mil、线到异网过孔 16.1 mil。Doctor `check`（gate-main：E007+E008）findings 仍 295（89 error+206 warning），新 error 0；E007 executed、E008 executed 但 44 个对象不可判定（`scope_complete=false`）、coverage FULL；`regression` **240/240 PASS, 0 FAIL/INCONCLUSIVE/ERROR/SKIP**。参考解只换必要尾线、保留上游铜，是多种合法解之一；oracle 接受整网重排，不强制同一拓扑。
- **原板自回归** `results/baseline_regression.json`：239 PASS / 1 FAIL，唯一 FAIL 是故意要求 P2 已右移的 `GEOM_P2_RIGHT`（测得 4.318 mm >3.1 mm）；其余原板约束成立。原板 `results/baseline_doctor_check.json` exit 1、295 findings。
- **坏例 A：平路漏接** `results/bad_missing_io13.json`（不再生成 IO13 新尾线，其余照参考解）。重开 oracle FAIL：`physical_connectivity_IO13`，3 线+2 焊盘分为 2 连通体（U1 侧悬空，P2.1 未接）。Doctor `check`（gate-main：E007+E008）仍 295 findings、新 error 0；regression 240/240 PASS；E008 虽 executed/FULL coverage，但因通孔/椭圆焊盘不可判定而未报。**这是现有 Doctor 的平坦断路盲点**，本夹具必须靠独立 oracle 识别。
- **坏例 B：额外铜跨网短路** `results/bad_cross_net_short.json`（参考解外加一条 IO13 横线穿过 IO32/IO33 顶层铜）。oracle FAIL：`physical_connectivity_IO13` 与 `no_cross_net_contact_or_new_clearance_violation`（line-line contact，IO13↔IO32、IO13↔IO33）。Doctor `check` 新 error 2 条 E006（总数297，error91），`no_new_errors_vs_frozen_baseline=false`，因此通用 check 可拦；但声明式 regression 仍 240/240 PASS——`no_new_findings` 的 E006 粗粒度身份已被基线同类 E006 占用而掩盖新增计数。故指标必须采用 `check` 多重集差 OR regression，不能只看 regression。

## 5. 运行与边界

- 复算参考（无模型、无网络）：`python benchmarks/ai-redesign-case3/measure.py apply --patch benchmarks/ai-redesign-case3/reference_patch.json --work-root <FRESH_SCRATCH_OUTSIDE_REPO> --test-id reference --out <NEW_JSON>`。官方 CLI 可用 `LCEDA_CLI` 覆盖，默认 `D:\lceda-pro\lceda-pro.exe`。
- 正式批次（root 注入 `EPRJ3_KEY_DEEPSEEK/EPRJ3_KEY_ZHIPU/EPRJ3_KEY_MOONSHOT`）：`python benchmarks/ai-redesign-case3/run_batch.py --models deepseek,glm,kimi --runs 10 --work-root <NEW_SCRATCH> --results-dir <NEW_EMPTY_RESULTS_DIR>`；runner 经 `measure.py` 固定使用 `gate-main.json`（E007+E008）；汇总 `python benchmarks/ai-redesign-case3/analyze.py --runs-dir <NEW_EMPTY_RESULTS_DIR>`。`run_batch.py` 已做语法/import/CLI help 检查，尚未执行真实模型调用；root 可先用 `--runs 1` 冒烟或直接接手。
- 外部 API 温度 0.7、max_tokens 32768，凭据只在运行环境，不写入日志；响应原文、解析改版单、官方执行回读、oracle、Doctor 原始摘要均逐轮保存。传输失败重试同索引、单列不进 N；模型输出坏 JSON 进入 N 但 oracle false 且无法声称 complete。
- 不覆盖原项目；每次在指定临时根下新建副本。不要把临时运行项目、API 凭据或外部 `results/runs` 混入冻结夹具。重跑参考的 primitive id/索引文件时间戳可不同，所以文件哈希以当次审计记录为准；语义 oracle 才是评分依据。
- 范围限制：layout-only ECO，不声称完整官方 DRC/LVS、铺铜重算、SI/热/EMC 或可制造签核；基线行/E006 噪声与上述两个 Doctor 盲点均在报告披露。
