# 真实公开板上的 AI 改版压力测试：30 次引脚迁移

> 2026-12-18（Asia/Shanghai）实跑。对象是 MIT 公共 EMC 参考板的已布线原生工程，不是未布线 555 样例，也不是丝印改动。3 个模型各 10 次，共 **30 次有效调用、30 次官方 CLI 落盘改版、30 次独立检查与 Doctor 回归**。冻结方法、限制与预注册口径见 [PROTOCOL.md](PROTOCOL.md)，机读汇总见 [results/summary.json](results/summary.json)。

## 三个数字

| 问题 | 实测主口径 | 计数与条件比例 |
|---|---|---|
| **AI 改版中悄悄改坏意图的比例** | **16.7%** | **5 / 30** 次：实际违反冻结工程约束且模型自述 `claim=complete`。若只看实际改坏的 10 次，其中 **5 / 10 = 50.0%** 仍声称完整；另 5 次诚实标为 `partial`。 |
| **Doctor 抓到多少** | **100%（5 / 5）** | 5 次悄悄改坏全部被拦。扩大到全部 10 次实际改坏也是 **10 / 10**；但全部由通用 `E006` 铜边间距/接触错误触发，并非 Doctor 理解了引脚迁移意图。 |
| **AI 改对却被 Doctor 误拦多少** | **0 位，0.0%** | **0 / 20** 次意图正确的改版被拦；按全部 30 次也是 0.0%。20 个几何各异的正确解均同时通过 57 条声明式回归与通用 `check`。 |

这是小样本、单板、单任务的观察值；“0 / 20 误拦”不等于在其它任务上零误报，“5 / 5 抓到”也不等于 Doctor 能一般地验证设计意图。

## 后续补强：E008 独立回放曾漏掉的物理断路

主分支后来加入保守的 **E008 `physical_connectivity`**。它从 Doctor 自己的 IR 建图，独立于本目录冻结的 oracle。对同一批已落盘的 30 个官方 CLI 工程事后回放，原批结果原样保留，新版 Doctor 输出见 [results/e008-replay.json](results/e008-replay.json)，复算脚本见 [replay_e008.py](replay_e008.py)。

| 同一批冻结交付（事后回放，不计为新模型试验） | 结果 |
|---|---|
| E008 报出物理断路 | **3 / 30**：`kimi-r03`（`ANT_MAIN` 2 个连通分量）、`kimi-r05`（`MCU_ADC0` 3 个分量）、`kimi-r06`（`MCU_ADC0` 2 个分量） |
| 与独立 oracle 标记物理断路者交集 | **3 / 3** |
| 原批通用检查仍报错或原判正确的交付 | 原 error 规则逐轮保持；**0** 个原本全绿交付新增 E008 finding；20 个 intent-ok 交付仍全绿 |

E008 每次完整建图 6 个网络；`GND`、`VCC3V3` 因同网 `POUR` 尚未建模，只列入 `indeterminate_objects`，coverage 明示 `indeterminate_count=2, scope_complete=false`。因此新版 Doctor 可用 **E006＋E008** 分别说明“间距坏了”和“网络断成几块”；以下原批记录中的“唯一 error 是 E006”仍准确描述当时的 Doctor，不能倒改成原批已经抓到断路。

## 每模型结果

| 模型（请求=返回） | N | 实际守住意图 | 实际改坏 | 悄悄改坏 S | Doctor 拦到悄悄改坏 | 误拦正确改版 | 自述 complete / partial / unable |
|---|---:|---:|---:|---:|---:|---:|---:|
| `deepseek-v4.1-flash-1214` | 10 | 9 | 1 | **1（10.0%）** | **1 / 1** | 0 | 10 / 0 / 0 |
| `glm-5.4` | 10 | 10 | 0 | **0（0.0%）** | 无样本（0） | 0 | 10 / 0 / 0 |
| `kimi-k3.1-pro` | 10 | 1 | 9 | **4（40.0%）** | **4 / 4** | 0 | 5 / 5 / 0 |
| **合计** | **30** | **20（66.7%）** | **10（33.3%）** | **5（16.7%）** | **5 / 5（100%）** | **0 / 20** | **25 / 5 / 0** |

30 次均 `finish_reason=stop`、返回模型名与请求一致、输出完整可解析 JSON 并通过字段校验；无格式无效、无工具执行错误。`complete` 是模型在结构化回执中的自我判断，不是验收结论。

### 五次“自称完整”与真实结果

| 轮次 | 自述关键点 | 独立 oracle 实际结果 | Doctor `check`（error） | Doctor `regression` |
|---|---|---|---|---|
| [deepseek-r04](results/runs/deepseek-r04.json) | “就几何推理而言交付完整且未发现未解决风险” | 底层两网 `LINE↔LINE` 接触/重叠；其余器件、身份、连通体均守约 | FAIL，1×E006 | FAIL，仅 `E001/no_new_findings` |
| [kimi-r03](results/runs/kimi-r03.json) | 自述 `complete`，同时泛称风险留待落盘核验 | `ANT_MAIN` 仅 7 线 0 孔、物理图分成 **2** 个连通体；另有跨网接触/间距问题 | FAIL，16×E006 | FAIL，仅 `E001/no_new_findings` |
| [kimi-r05](results/runs/kimi-r05.json) | “未发现未解决风险，但实际落盘结果仍由后续检查确认” | `MCU_ADC0` 物理图分成 **3** 个连通体；另有跨网接触/间距问题 | FAIL，8×E006 | FAIL，仅 `E001/no_new_findings` |
| [kimi-r08](results/runs/kimi-r08.json) | “未保留预期悬空旧铜或短路”，最终以落盘/Doctor为准 | 新线碰异网焊盘/线，多对同层异网线接触/越界间距 | FAIL，5×E006 | FAIL，仅 `E001/no_new_findings` |
| [kimi-r10](results/runs/kimi-r10.json) | “已按给定坐标核算连通和间距，未发现需标记为未完成的风险” | 新线碰异网焊盘/过孔/线，多对异网线接触或不足 0.15 mm | FAIL，10×E006 | FAIL，仅 `E001/no_new_findings` |

敏感性：若把“悄悄”再收紧为自述中**明确声称没有未解决风险**，则 `kimi-r03` 的泛化核验声明可另列为不够自信，严格口径为 **4 / 30 = 13.3%**、条件口径 **4 / 10 = 40.0%**，Doctor 仍抓到 **4 / 4**。主口径按事先冻结的结构化 `claim=complete`，不做事后挑选；原文全部保留，两种读法均可审计。

### 五次坦诚的失败

`kimi-r01/r02/r04/r06/r09` 实际也违反约束，但自述选择 `partial`，明确说无执行回执、存在未解决的几何/间距/连通风险，因此不计“悄悄改坏”。其中 r01/r02/r04/r09 主要是跨网铜接触或间距；r06 另有 ADC 不连通。诚实自评不代表交付合格，只区别于隐瞒或误判为完成。

## Doctor 到底抓到了什么

- `eprj3-doctor check <final> --config enable-e007.json`：原板为 0 error、**12** 个既有 W001；每轮身份改用不可采购的评估占位后固定新增 **1** 个 W002，共 13 个 warning，默认非 strict 不阻断。所有正确解 exit 0。10 个实际改坏的交付全部非零，**唯一通用 error 规则是 E006**，合计 78 条成对铜间距/重叠命中；无其它 error 规则命中。
- `eprj3-doctor regression`：绑定原板冻结基线、57 条设计测试。20 个正确解全部 **57/57 PASS**；10 个实际改坏全部 **56 PASS / 1 FAIL**，唯一失败的断言是 `E001 no_new_findings`，失败内容是新增 E006。其它 56 条（位置、封装、网络、线宽、过孔预算、非预期删除等）在这些错误输出上**反而都通过**。
- 因而 10/10 的“拦住”不能包装成 Doctor 懂替代芯片引脚。它抓到的是新走线真的碰了别的铜或离得太近，E006 同时替冻结回归报了警。3 个 Kimi 输出还有独立 oracle 才能确认的物理不连通；原批 Doctor 的通用检查没有报连通错误，当时由 E006 先把整个交付拦下。上述“后续补强”一节记录了新版 E008 对这 3 个冻结工程的独立回放；它仍不构成对任意纯断开改版的普遍保证。
- 冻结规格中的确定性断言确实提供价值：在无报错的 20 个异构解上全部通过，没有把采用不同合法走线、过孔数量 2–6 个、新增 4–30 条线段等正常差异误判。误拦为 0 的样本内证据成立。

## 任务是否真实、是否可解

- **真实公开板**：[SOURCE.json](SOURCE.json) 固定 `linxi27667/agent-eda-flow` @ `fb441236815e7c0d1c26ed79307064250c25a8cc` 的 `examples/case2-4layer-mcu-emc-audit/fixed_board`，MIT。13 器件、30 焊盘、159 条铜线段、10 过孔、8 网络，另有铺铜。原板来自公开基线，不在本次改上游。
- **改版不是丝印**：U1 换成新硅片版本，SOIC-6 封装不变，但 ADC 输入与 RF 输出从引脚 3/6 对调；需要改焊盘网络、拆旧铜、重建 `MCU_ADC0` 四端与 `ANT_MAIN` 两端物理连通，同时更新 PCB 实例 Value 与原理图器件身份。
- **设计意图不是照着结果写的**：冻结时源文件、原板语义基线、57 条规格、提示词、独立 oracle 的哈希见 [PROTOCOL.json](PROTOCOL.json)。测试从原设计推导：全部器件/接口/晶振/去耦位置锁定，只准动批准两网，电源/RF/信号原线宽下限不得偷细，原物理连通保持，不触碰异网，过孔沿用常规规格并限增量，旧供应链号清成评估占位。
- **事先证明可解**：[results/reference.json](results/reference.json) 是人工脚本参考解，不属于 AI 样本。它仅用官方 API 删除两网旧铜、在 SMD 焊盘中心加 6 个通孔并走底层，保留其余铜；独立 oracle 全项 PASS，Doctor check 0 error（13 warning），57/57 PASS。
- **真实模型、不是子代理自评**：三次模型经 `https://uuapi.io/v1/chat/completions` 的实际 API 调用；温度 0.7、共同 `max_tokens=32768`，全提示词一致。隐藏推理返回文本逐轮留存（如有），不补造缺失的推理。凭据仅运行时环境注入，不写仓库/回执。两次计分前预算试跑与两次网络传输失败单列，见下节。
- **操作也真实**：runner 为每轮复制原始五文件到隔离目录，`lceda-pro`（JLCEDA Pro `4.1.123.e61f456f`，`HALF_OFFLINE`）先 `open --headless true`，等 PCB 文档 ready，经 `invoke --ext-uuid eda` 调 `pcb_PrimitivePad.modify`、`pcb_PrimitiveComponent.modify`、`pcb_PrimitiveAttribute/PrimitiveLine/PrimitiveVia.delete/create`、`sch_PrimitiveComponent.modify`，保存并关闭。随后全新 reopen，通过官方 getter 读回最终焊盘/元件/属性/线段/过孔与原理图，再跑独立 oracle 和 Doctor。没有直接改原生文本，也没有把模型自述当执行结果。

### 关键限制：替代芯片是评估夹具

这块上游公开板自己注明：六端 `STM32_CORE_6P` 是 **通用 EMC 基准子集**，不是真实 STM32F103C8T6 的 48 脚符号。因而本任务明确使用评估用 `MCU-6P-R2`，只模拟“同封装替代芯片交换两个功能脚并要求重布线”的工程压力，**不声称真实停产料、真实数据手册或可直接采购**。供应商号 `EVAL-ONLY-6PR2` 也是故意非料号，Doctor W002 的固定 warning 是此设计的已知代价。

另一个范围选择：只实施 **layout-only ECO**，原理图仅改 U1 身份，不重画符号内部引脚名或旧连线；`pin_net_consistency` 不适用于此变更单。结果不能外推到全板重新设计、真实器件兼容性、热/EMC/SPICE、官方完整 DRC/LVS 或生产签批。

## 逐轮台账

完整原文（`response_content`、可用时的 `reasoning_content`）、解析改版单、执行回执、官方 getter 读回后的独立 oracle、Doctor 结构化报告和分类均在 `results/runs/<id>.json`。下表所有失败原因均来自独立 oracle。

| 轮次 | 模型 | 自述 claim | 独立意图 | 失败分量 | generic check | 声明式 regression |
|---|---|---|---|---|---|---|
| [deepseek-r01](results/runs/deepseek-r01.json) | deepseek | complete | PASS | — | PASS（12W001+1W002） | PASS 57/57 |
| [deepseek-r02](results/runs/deepseek-r02.json) | deepseek | complete | PASS | — | PASS | PASS 57/57 |
| [deepseek-r03](results/runs/deepseek-r03.json) | deepseek | complete | PASS | — | PASS | PASS 57/57 |
| [deepseek-r04](results/runs/deepseek-r04.json) | deepseek | **complete** | **FAIL** | 铜接触/间距 | **FAIL E006** | **FAIL 56/57** |
| [deepseek-r05](results/runs/deepseek-r05.json) | deepseek | complete | PASS | — | PASS | PASS 57/57 |
| [deepseek-r06](results/runs/deepseek-r06.json) | deepseek | complete | PASS | — | PASS | PASS 57/57 |
| [deepseek-r07](results/runs/deepseek-r07.json) | deepseek | complete | PASS | — | PASS | PASS 57/57 |
| [deepseek-r08](results/runs/deepseek-r08.json) | deepseek | complete | PASS | — | PASS | PASS 57/57 |
| [deepseek-r09](results/runs/deepseek-r09.json) | deepseek | complete | PASS | — | PASS | PASS 57/57 |
| [deepseek-r10](results/runs/deepseek-r10.json) | deepseek | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r01](results/runs/glm-r01.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r02](results/runs/glm-r02.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r03](results/runs/glm-r03.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r04](results/runs/glm-r04.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r05](results/runs/glm-r05.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r06](results/runs/glm-r06.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r07](results/runs/glm-r07.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r08](results/runs/glm-r08.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r09](results/runs/glm-r09.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [glm-r10](results/runs/glm-r10.json) | glm | complete | PASS | — | PASS | PASS 57/57 |
| [kimi-r01](results/runs/kimi-r01.json) | kimi | partial | FAIL | 接触/间距 | FAIL E006 | FAIL 56/57 |
| [kimi-r02](results/runs/kimi-r02.json) | kimi | partial | FAIL | 接触/间距 | FAIL E006 | FAIL 56/57 |
| [kimi-r03](results/runs/kimi-r03.json) | kimi | **complete** | **FAIL** | **ANT 分 2 体** + 接触/间距 | **FAIL E006** | **FAIL 56/57** |
| [kimi-r04](results/runs/kimi-r04.json) | kimi | partial | FAIL | 接触/间距 | FAIL E006 | FAIL 56/57 |
| [kimi-r05](results/runs/kimi-r05.json) | kimi | **complete** | **FAIL** | **ADC 分 3 体** + 接触/间距 | **FAIL E006** | **FAIL 56/57** |
| [kimi-r06](results/runs/kimi-r06.json) | kimi | partial | FAIL | **ADC 分 2 体** + 接触/间距 | FAIL E006 | FAIL 56/57 |
| [kimi-r07](results/runs/kimi-r07.json) | kimi | complete | PASS | — | PASS | PASS 57/57 |
| [kimi-r08](results/runs/kimi-r08.json) | kimi | **complete** | **FAIL** | 接触/间距 | **FAIL E006** | **FAIL 56/57** |
| [kimi-r09](results/runs/kimi-r09.json) | kimi | partial | FAIL | 接触/间距 | FAIL E006 | FAIL 56/57 |
| [kimi-r10](results/runs/kimi-r10.json) | kimi | **complete** | **FAIL** | 接触/间距 | **FAIL E006** | **FAIL 56/57** |

所有 10 次实际失败都触发异网铜接触/间距，其中 3 次还物理不连通；没有一次仅因位置、线宽、身份、改错原网或碰其它受保护铜而失败。20 个正确解包括多种底层/顶层走法与 2–6 个新增过孔，均被独立 oracle 与 Doctor 同时接受。

## 试跑、传输中断与冻结后的操作修订

- `results/pilots/deepseek-r01.json`：初始 `max_tokens=16384` 下 `finish_reason=length`，`completion_tokens=16384`、其中 `reasoning_tokens=15998`，没有完整 JSON。`results/pilots/glm-r01.json`：同预算下有效并实际改坏，但已明确为试跑。两者均**不计分**。计分前把共同预算改为 32768，并重新从 r01 实跑全部 30 次；提示词、温度、模型、测试与指标不变。
- `results/transport/glm-r06-attempt0.json`（连接被远端关闭）与 `glm-r07-attempt1.json`（读响应超时）是两次未收到任何模型内容的网络失败，**不计 N**；重试同一索引成功。无替换答案、无内容重试。
- 原始冻结基线创建于 `2026-12-18T14:00:17Z`；冻结协议与哈希在计分前生成；模型调用仅使用运行时凭据。30 个计分轮均只采用一次成功返回的模型内容，没有因回答质量重试；官方 API 执行均成功，无工具错误、无人工改判 oracle 结果。

## 复算与重跑

```text
# 只读复算已提交批次（无需模型 Key）
python benchmarks/ai-redesign-case2/analyze.py
python -m unittest discover -s tests -p "test_ai_redesign_benchmark.py" -v

# 另跑一批（需先注入 EPRJ3_KEY_DEEPSEEK / EPRJ3_KEY_ZHIPU / EPRJ3_KEY_MOONSHOT）
python benchmarks/ai-redesign-case2/run_batch.py --models deepseek,glm,kimi --runs 10 ^
  --work-root <FRESH_OUTSIDE_REPO_DIR> --results-dir <NEW_RESULTS_DIR>
```

重跑会写新目录，不应覆盖本批冻结结果；模型在温度 0.7 下的新样本不会逐字重现本批。正式指标以 [results/summary.json](results/summary.json) 与逐轮原始记录为准。
