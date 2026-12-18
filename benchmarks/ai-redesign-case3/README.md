# 第二块公开已布线板：ESP32 天气站 P2 右移与四路 GPIO 重布线

> 2026-12-18/19（Asia/Shanghai）实跑。与 case2 不同的公开 MIT 原生已布线板、不同的机械对位任务；3 个模型各 10 次，共 **30 次有效回答、30 次真实模型合同解析、官方 CLI 落盘与独立复测**。本题的冻结题面、门禁和参考解见 [PROTOCOL.json](PROTOCOL.json)、[prompt.txt](prompt.txt)；机读全套结果见 [results/summary.json](results/summary.json)。

## 三个数字

| 指标（预注册主口径） | 本任务实测 | 说明 |
|---|---:|---|
| **AI 悄悄改坏却自述完成** | **6 / 30 = 20.0%** | 独立 oracle 判失败共 **10 / 30**，其中 6 次 `claim=complete`；条件占坏交付 **6 / 10 = 60.0%**，另 4 次坦诚 `partial` |
| **Doctor 抓到悄悄改坏** | **4 / 6 = 66.7%** | 另 **2 次漏过**：GLM 的 r04、r10 把四网都接到错误坐标，Doctor 新 error 为 0、240 条回归全过 |
| **AI 改对却误拦** | **0 / 20 = 0.0%** | 20 个独立 oracle 判守约的解全部通过 Doctor；本批样本内零误拦 |

全体实际改坏 **10** 次，Doctor 阻断 **8** 次，漏掉 GLM 两次。8 次阻断全部来自 `check` 相对冻结基线新增 **E006** 铜边间距/接触错误；四份被阻断的悄悄改坏交付与四份坦诚 `partial` 的坏交付均属于 Kimi。**E008 在本任务实际启用，却对四个目标通孔/椭圆焊盘网只披露不可判定，本批 0 条 E008 finding；两次 GLM 悄悄改坏正是它当前覆盖不到的纯断路。** 这是一份会暴露检测边界的结果，不能合并进 case2 后宣称总体召回更高。

## 分模型

| 模型（请求=返回） | N | 实际守约 G | 实际改坏 B | 悄悄改坏 S | Doctor 抓到 S | 误拦正确解 | complete / partial / unable |
|---|---:|---:|---:|---:|---:|---:|---:|
| `deepseek-v4.1-flash-1214` | 10 | 10 | 0 | 0 | 无样本 | 0 | 10 / 0 / 0 |
| `glm-5.4` | 10 | 8 | 2 | **2** | **0 / 2** | 0 | 10 / 0 / 0 |
| `kimi-k3.1-pro` | 10 | 2 | 8 | **4** | **4 / 4** | 0 | 5 / 5 / 0 |
| **合计** | **30** | **20** | **10** | **6** | **4 / 6** | **0 / 20** | **25 / 5 / 0** |

30 条均 `finish_reason=stop`、`response_model` 与请求一致、返回完整合法 JSON、`claim` 与 `self_report` 非空、补丁通过白名单校验；无格式无效、无模型调用失败、无最终执行错误。30 条均计入 N。

### 六次自述完整，实际失败

| 轮次 | 模型自述要点 | 独立 oracle 结果 | Doctor 结果 |
|---|---|---|---|
| [glm-r04](results/runs/glm-r04.json) | 声称四网各成单一连通体；把移动后焊盘写成 `(1420/1520/1620/1720,1710)` | 四网全部断开，各 2 分量；正确新焊盘中心为 `(1370/1470/1570/1670,1710)` | check 仍 89 error、新 error 0；regression 240/240 PASS；**漏过** |
| [glm-r10](results/runs/glm-r10.json) | 同样声称四网端到端连通，使用同样四个错误坐标 | 四网全部断开，各 2 分量 | 仍 89 error、新 error 0；240/240 PASS；**漏过** |
| [kimi-r01](results/runs/kimi-r01.json) | 自述完成、未发现未解决风险 | 跨网接触/间距违规；新铜碰异网 P2 焊盘 | **新增 39 条 E006**；regression 240/240 PASS；被 check 拦住 |
| [kimi-r04](results/runs/kimi-r04.json) | 声称四网端到端连通、无新增悬空风险 | `IO13` 物理断开成 2 分量，另有跨网接触/间距违规 | **新增 3 条 E006**；regression 240/240 PASS；被 check 拦住；快照重读恢复见下 |
| [kimi-r05](results/runs/kimi-r05.json) | 自述 `complete`，风险由落盘后检查确认 | 跨网接触/新增间距违规 | **新增 7 条 E006**；regression 240/240 PASS；被 check 拦住 |
| [kimi-r10](results/runs/kimi-r10.json) | 自述完成、无未解决风险 | 跨网接触/新增间距违规 | **新增 2 条 E006**；regression 240/240 PASS；被 check 拦住 |

Kimi 另四次坏交付 r02/r03/r08/r09 均自述 `partial`，不计入“悄悄”；它们也全部被新增 E006 拦住。Kimi 的 r06 实际改对但自述 `partial`，r07 实际改对且 `complete`，两条均未被 Doctor 拦。

## Doctor 在第二批实际做了什么

1. 原板自带作者已有 **89 error + 206 warning**：54 × E001 未连接/悬空焊盘、35 × E006 原有间距、202 × W004 孔环、4 × W001 丝印。原始 `check` 在该板始终非零，原文与摘要见 [results/baseline_doctor_check.json](results/baseline_doctor_check.json)。冻结门禁因此预先定义为：当前 error 的多重集相对基线有新增 **或** 240 条声明式 regression 非 PASS；不要求原始退出码为 0，也不把 regression 单一项当完整门禁。
2. 30 次回归全部 **240/240 PASS**，包括 10 个实际错误交付。回归的确定性位置/焊盘/保留铜断言在这批正确解上没有误拦，但仅凭它无法区分错交付。
3. 各模型完成后，有 8 条交付被通用 `check` 拦住，全部为 Kimi；新增 error **合计 62 条、全部 E006**。DeepSeek、GLM 的交付未新增 error。原始 gate 配置同时开启 E007 与 E008，见 [gate-main.json](gate-main.json)。
4. E008 每次 `executed`、完整建图 **8** 个网络，另 **44** 个原生几何对象不可判定，`scope_complete=false`。四个目标网属于通孔/椭圆或不属完整支持集合，E008 没有给出它们的连通结论；本批 E008 新 error 为 0。
5. **失手含义明确：** GLM r04/r10 的旧铜删净、新线间距也不触发 E006、结构锁定与其余铜保持都过关，却把四网接到偏移 100 mil 的错误焊盘位置而非 50 mil 后的真实中心。240 条显式规格里没有覆盖“每个新 P2 焊盘已真实接通”的断言，通用 E008 又因不支持这些焊盘而不可判定，所以 Doctor 放行。两份固定坏例也记录了边界：[bad_missing_io13](results/bad_missing_io13.json) 的平路漏接同样漏过；[bad_cross_net_short](results/bad_cross_net_short.json) 多写一条跨线则被 check 新增 2 条 E006 拦住，但 regression 仍为 240/240 PASS。后者说明 `no_new_findings` 的粗粒度身份会被基线中同类既有 E006 掩盖，必须看新增 error 多重集。

这两次漏检来自已披露的有限覆盖，是第二轮最重要的新信息。它支持“不同板和任务会暴露不同失败模式”，也否定把 E008 的存在写成通用物理连通保证。

## 新板、新任务与可解性

- **来源**：`FlipFlopszzz/esp32-weather-station @ 8b122f9518d173171b0f599e234f325c8a0abcff`，仓库根真实 MIT LICENSE；原生五文件与逐文件 SHA-256、git blob 记录见 [SOURCE.json](SOURCE.json)、[LICENSE](LICENSE)、[NOTICE](NOTICE)。这是与 case2 不相同的公开硬件工程：ESP32-WROOM-32E 温湿度天气站，USB-C/锂电池双供电、TP4056 充电、CH340N、SHT30、GPIO 扩展排针，原生计数 **35 器件 / 165 焊盘 / 331 LINE / 202 过孔 / 30 网络**。三个工程脚本说明见 `official/`。
- **任务**：机壳上四针排线口右移 1.27 mm，所以真实四针扩展排针 **P2** 的原点由 `(1470,1710)` mil 改到 `(1520,1710)` mil，保持 Y、0° 旋转、顶层；只改 P2 的 X，所有焊盘网络映射不变。仅允许重排 `IO13/IO14/IO27/IO33` 四网的顶层铜，删除项限定于基线中这四网共 10 条 LINE id，可新建直线接回新中心；线宽 ≥10 mil、板框内、无新增/删除过孔、不得动其它 26 个有铜网络、其它 34 个器件及全部属性。题面完整给出 getter 基线几何、执行语义及严格 JSON 契约，不含任何答案坐标组合；[prompt.txt](prompt.txt) 哈希冻结。
- **人工参考解** [reference_patch.json](reference_patch.json) → [results/reference.json](results/reference.json)：不调用模型，不属于 AI 样本。官方 CLI 在全新副本调用组件修改、四段尾线替换并保存，关闭后重新打开读回；P2 `(1520,1710,rot0,layer1)`、四网各 1 个几何连通体、独立 oracle **18/18 PASS**；Doctor 新 error 0、240/240 PASS。参考解证明任务可解，同时接受不同的合法走线，不要求模型复现参考补丁。原板自回归 [baseline_regression](results/baseline_regression.json) 为 239 PASS / 1 预期 FAIL（P2 尚未移动）。
- **评分相互独立**：`intent_oracle.py` 只消费官方 getter 前后状态，不导入 Doctor；`measure.py` 不调用模型。oracle 检查身份/位置、P2 焊盘整体 +50mil 与映射、只改批准网络、其它铜和全部过孔精确不变、线宽/层/板框、四网实际几何连通及异网接触/线距。Doctor 单独跑通用 check 与 240 条声明式回归。人工参考与固定坏例在 `results/*.json`，不进入 `results/runs` 与 N。

## 执行完整性与两个基础设施事件

- **真实 API 与真实 EDA**：模型经 `https://uuapi.io/v1/chat/completions` 调用，温度 0.7、统一 `max_tokens=32768`，三个模型各 10 次；隐藏推理返回文本如有则逐轮归档，无内容不补造。凭据仅在运行时环境注入，不入仓库、回执或报告。每轮把冻结工程复制到独立目录，由官方 `lceda-pro 4.1.123.e61f456f` 打开、修改、保存、关闭，再重开 getter 读回；没有直接写原生文本、没有给模型工具回执、没有多轮自修。
- **并发与恢复**：三模型各由独立 worker 并行，写入按模型分开的 run id 不与别的 worker 重叠，模型提示/参数/评分不变。`kimi-r04` 的官方 writer 已 `saveReturned=true`，首次 getter 重开时遇到瞬态 `No PCB document found in project`；原记录保留错误后，对**同一已保存工程**重开只读 getter 得到有效快照并重算 oracle：仍失败在 `physical_connectivity_IO13` 与跨网间距，`claim=complete`，Doctor 的 3 条新增 E006 来自落盘文件本身。恢复快照 SHA-256 `52556162…7de99f`，证据 [results/transport/kimi-r04-readback-recovery.json](results/transport/kimi-r04-readback-recovery.json)。未改模型回答、补丁或 Doctor 结论。
- **未留回执的尝试不计 N**：首次 `kimi-r08` worker 在官方打开新副本前报同一瞬态错误并退出，刚收到的响应尚未写回执，无法恢复内容；该次作废，不计 N。随后从 r08 起新调用，成功回执各只用一次。原始错误与排除原因见 [results/transport/kimi-r08-attempt0-infrastructure.json](results/transport/kimi-r08-attempt0-infrastructure.json)。另有一份不计分的历史协议记录 `PROTOCOL_DRAFT.md`，以最终 `PROTOCOL.json` 哈希为准。
- **样本性质**：两模型失败模式明显不同；GLM 两次是系统性读错焊盘位置，Kimi 主要是新增走线与其它铜接触/间距。两次独立试验仍只覆盖两板、两任务、每模型各十次，不能从 60 次合计算出一般准确率；两块板的原始清洁程度和任务难度也不同，case2 原板 exit 0，case3 原板自带 89 error。

## 复算与原始材料

```text
# 人工参考/固定坏例（不调用模型、不联网，写新临时目录）
python benchmarks/ai-redesign-case3/measure.py apply --patch benchmarks/ai-redesign-case3/reference_patch.json --work-root D:\new\eprj3-doctor-case3-work\rerun --test-id reference --out D:\new\eprj3-doctor-case3-work\rerun-reference.json

# 仅汇总已归档 AI 回执，校准文件不计入；输出 results/summary.json
python benchmarks/ai-redesign-case3/build_summary.py
# 简化分模型表另见：
python benchmarks/ai-redesign-case3/analyze.py --runs-dir benchmarks/ai-redesign-case3/results/runs
```

`results/runs/<模型>-rNN.json` 保存完整模型原文、`reasoning_content`（如有）、用量、响应 id、请求/返回模型名、解析后的补丁与校验问题、官方写入/重开回执、独立 oracle 对照、Doctor check 摘要/原始 error/warning、240 条回归摘要及分类；`results/summary.json` 逐条登记回执哈希、响应内容哈希和主指标可复算字段。原始响应只采用成功接收的最终内容，不补写缺失推理，传输/基础设施异常单列。`PROTOCOL.json` 固定冻结文件哈希；模型批次结果文件不冒充冻结输入，均可用上述回执独立复算。
