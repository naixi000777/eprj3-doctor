# EPRJ3 Doctor｜公开原生工程官方 DRC × Doctor 基准

- **生成时间（UTC）**：2026-12-18T11:22:33Z
- **清单**：[`benchmarks/official-drc-vs-doctor/manifest.json`](../benchmarks/official-drc-vs-doctor/manifest.json)（SHA256 `8747ab27fa…`，完整值见 `summary.json`）
- **机器可读汇总**：[`benchmarks/official-drc-vs-doctor/summary.json`](../benchmarks/official-drc-vs-doctor/summary.json)
- **原始数据目录**：[`benchmarks/official-drc-vs-doctor/raw/`](../benchmarks/official-drc-vs-doctor/raw/)（脱敏；每案 `official.json` / `doctor.json`（单案 >5MB 时无损存为 `doctor.json.gz`） / `doctor-default.json` / `project_features.json` / `run.json` / `doctor-config.json`）
- **测量对象**：eprj3-doctor 当前工作树 `src/`（0.3.1），嘉立创 EDA 专业版桌面客户端 4.1.123 内置 CLI，`eda.pcb_Drc.checkDetailed({includeGroups:true})`。
- **不含模型输出**：所有指标均来自固定版本客户端/Doctor 的实测 JSON；人工裁决单独列出，不混入原始 API 结果。

## 1. 一页 headline（主样本 = 独立公开仓库，每仓一案）

- **样本可用性**：清单 20 案（独立仓库主样本 N=13；官方格式参考 1 案；同仓库其它设计 6 案）。主样本中单 PCB 且官方结果完整的可比工程 **12 个**；多 PCB 或失败/未就绪者在 §5 单列。其中 3 个工程官方当前配置不是默认 Two Layers（`esp32-weather-station` 表格 5 mil→0.127mm、`cube10-usb-hub` 0.09500108mm、`audio-eq` 0.3999992mm），已按各工程实际当前矩阵及单位换算逐案对齐 Doctor。
- **项目级门禁二分类一致率**：8/12 = 66.7%（Wilson 95% CI 39.1%–86.2%）。其中双方 pass 2，双方 fail 6，Doctor pass/官方 fail 1，Doctor fail/官方 pass 3。**解释警告**：若双方都以 fail 为主，该高一致率不证明误报低或整体正确，只说明两者都是严门禁。
- **可比对象域（仅 E006 LINE↔LINE vs 官方 Safe Spacing Track↔Track）**：纳入 12 个工程；Doctor 候选 **47** 对，官方同口径正例 **0** 对；TP=0，官方未同报 FP=47，Doctor 未同报 FN=0。
  - 官方参照误报率（FP/Doctor 候选，主口径）：**47/47 = 100.0%（Wilson 95% CI 92.4%–100.0%）**。
  - 精确率 vs 官方：0/47 = 0.0%（Wilson 95% CI 0.0%–7.6%）；官方正例召回率：0/0（N/A，分母 0）；漏报率：0/0（N/A，分母 0）；Jaccard 重合：0.0（union=47）。
  - 边界带敏感性：FP 中 **31** 对的报告间距落在阈值 ±0.001mm 内；边界带外实质未同报 **16** 对（实质未同报率 16/47 = 34.0%（Wilson 95% CI 22.2%–48.3%））。人工裁决见 §4。
  - 临时敏感性（仅作探索、非主口径）：若去掉自定义配置/超短线段争议案 `cube10-usb-hub`，E006 候选 31、官方正例 0、未同报 31、边界带内 31、边界带外 0；样本更小且为事后敏感性，不替代主数字。
- **W004 孔环（辅助、不是误报率）**：Doctor 报过孔候选 2351 个、焊盘候选 0 个；官方 Via Size 违规 0 个；按对象 ID 重叠 0。官方 DRC 无 annular-ring 规则、官方 DFM API 在本机构建不可用（`EXECUTION_ERROR/UNSUPPORTED`），故 W004 **不计误报率**。

| 分层 | 可比工程 n | 门禁 双pass/双fail/Dr.pass&Off.fail/Dr.fail&Off.pass | 门禁一致率 | Dr E006 候选 | 官方 Track↔Track | TP | FP | FN | 官方参照 FP 率 |
|---|---:|---|---|---:|---:|---:|---:|---:|---|
| 主样本·独立仓库 | 12 | 2/6/1/3 | 8/12 = 66.7%（Wilson 95% CI 39.1%–86.2%） | 47 | 0 | 0 | 47 | 0 | 47/47 = 100.0%（Wilson 95% CI 92.4%–100.0%） |
| 官方格式参考 | 1 | 0/0/1/0 | 0/1 = 0.0%（Wilson 95% CI 0.0%–79.3%） | 0 | 0 | 0 | 0 | 0 | 0/0（N/A，分母 0） |
| 同仓库其它设计 | 6 | 0/2/4/0 | 2/6 = 33.3%（Wilson 95% CI 9.7%–70.0%） | 0 | 0 | 0 | 0 | 0 | 0/0（N/A，分母 0） |
| 全部清单案（仅单 PCB 完整） | 19 | 2/8/6/3 | 10/19 = 52.6%（Wilson 95% CI 31.7%–72.7%） | 47 | 0 | 0 | 47 | 0 | 47/47 = 100.0%（Wilson 95% CI 92.4%–100.0%） |

> 主数字只取第一行（独立公开仓库、每仓一案、单 PCB、官方结果完整）。官方 `state=failed` 是“检查完整且有违规”的状态，不是检查失败；`failedItems=0` 才表示没有规则执行失败。

## 2. 样本、版本与来源

### 2.1 运行环境

| 项目 | 实测 |
|---|---|
| Doctor 版本 | `0.3.1`（当前工作树 `src/`；不是旧 pip console script） |
| Python | `3.11.9`（venv，`<REPO>-venv\Scripts\python.exe`） |
| Doctor repo git HEAD | `78a2f7fffc0923c349319c2df0573a4fadcab0c3`；src dirty=`否`；src tree SHA256 `9858be2c0f0df10618e3bd6794f63f089b0ac7c856fd893b2fdaad828295af0f` |
| 官方客户端 | `JLCEDA Pro 4.1.123.e61f456f`；bridge `4.1.123.e61f456f`；versionMatch=True；mode `HALF_OFFLINE` |
| 官方 DRC API | `eda.pcb_Drc.checkDetailed({includeGroups:true})`（beta；返回 state/totalCount/failedItems/violations/groups） |
| DFM API 探针 | `{"code": "EXECUTION_ERROR", "message": "扩展 API 不可用（extensionApi.PCB_Dfm.getDfmAvailability）：Error: 指定的主题消息在对应的画布内没有相关订阅", "cause": {"name": "SYS_ApiError", "code": "UNSUPPORTED", "extraKeys": ["details"]}}`（不可用，未把 DFM 结果冒充 DRC） |
| Doctor 对齐配置 | 逐案 `raw/<id>/doctor-config.json`（SHA256 见各案 `run.json`），按官方当前矩阵值及单位动态生成，只覆盖 `clearance.min_clearance_mm`；`benchmarks/official-drc-vs-doctor/doctor-official-threshold.json`（SHA256 `17766c20696c695c3092b51ffce626ca03cc185ec7564cab13374145e7399c4b`）仅作默认 0.10199878mm 模板 |

### 2.2 工程清单（全部为公开原生 `.eprj3` 文件夹工程；不 vendor 第三方源码）

| 案 id | 层级 | 仓库（URL） | 固定 commit | subdir | 许可事实 | 文件树 SHA256（前 16） |
|---|---|---|---|---|---|---|
| `realpasskeyband` | 主样本·独立来源 | https://github.com/dfsmhfj/RealPassKeyBand | `a60aec0e1fa69644d1ed1023a649b5bb384db430` | `.` | 未声明 | `46bcbd96ac…` |
| `prompt-badge-4layer` | 主样本·独立来源 | https://github.com/easyeda/using-easyeda-cli-to-design-pcb-with-ai | `84560a02a06ae3804fc7fb548f816f890463e947` | `board/rev3-4layer` | 未声明（官方示例未附 LICENSE） | `30e03e68c3…` |
| `stm32ruler` | 主样本·独立来源 | https://github.com/klxf/STM32Ruler_Demo.eprj3 | `b8485fc911f9e98571d5891d1356d8e5d9f0f178` | `.` | 未声明 | `5df4838282…` |
| `case1-555` | 主样本·独立来源 | https://github.com/linxi27667/agent-eda-flow | `fb441236815e7c0d1c26ed79307064250c25a8cc` | `examples/case1-555-typec-breath-led/board_eprj3` | MIT | `be6d745c6a…` |
| `kicadconv` | 主样本·独立来源 | https://github.com/easyeda/kicad-to-easyeda-eprj3 | `c9ee416a8cf52bae403d70e8fabe6d6b08e52ddd` | `example/easyeda/easyeda-eprj3-project` | Apache-2.0 | `c4f864d411…` |
| `esp32-music-player` | 主样本·独立来源 | https://github.com/iyangming/esp32-music-player | `dedf86c9390adb3f396346bea97fa5c5d0d9a530` | `MusicPlayer` | 未声明 | `be26ce84c5…` |
| `blackbox-data-logger` | 主样本·独立来源 | https://github.com/YunMo-yanyu/blackbox_project | `0fe1b15ec54208a6e8b5da68792986985301c7d3` | `blacbox_project` | 未声明 | `751486d525…` |
| `gemini-hajimi-card` | 主样本·独立来源 | https://github.com/WXFffff666/Gemini-Hajimi-PCB-Card | `faa91c504586889f7f56e34794772a00177562a3` | `projects/PlanA_ColorSilkscreen/Gemini_Hajimi_Card_v1_eprj3` | 未声明 | `1b75e9623f…` |
| `rei-00-pcb-art` | 主样本·独立来源 | https://github.com/daiz95526-lang/rei-00-pcb-art | `2d9c77804a8a002372e7ea15e71034635c0e1c38` | `REI-00-Standalone-Starter/Rei-Ayanami/04-EDA-Project/Native-Final/REI-00-Phase1` | 未声明 | `7949e8cca2…` |
| `esp32-weather-station` | 主样本·独立来源 | https://github.com/FlipFlopszzz/esp32-weather-station | `8b122f9518d173171b0f599e234f325c8a0abcff` | `esp32-weather-station` | MIT | `b0f841d526…` |
| `cube10-usb-hub` | 主样本·独立来源 | https://github.com/mrlimuzi/CUBE-10-Pro-GL3590 | `99d2d655ef66e53b6e664848b8cdee555048ee27` | `hardware/USB32_10Port_HUB_98x98_GL3590_Pro` | 未声明 | `06a4577499…` |
| `pcb-practice` | 主样本·独立来源 | https://github.com/pluteed/pcb-practice | `ff3346765052a3dcf7fe9fef531c70f88da086c2` | `my_project/New Project_2026-10-25_14-36-22` | 未声明 | `f2d0bb0138…` |
| `audio-eq` | 主样本·独立来源 | https://github.com/maanikjoshy/3-band-audio-equalizer | `6c23ff79a84f7d5ea5a76ba7bbbfdf8687a97617` | `AUDIO_EQ` | 未声明 | `bf2dee2adc…` |
| `official-eprj3-example` | 官方参考样例 | https://github.com/easyeda/easyeda-eprj3-format | `211ebee8cb269a7c7b05950e4f9f1d443b293859` | `example/eprj3-example` | 未声明（官方格式示例，仅 README） | `82bfb453a4…` |
| `case2-emc-faulty` | 同仓库其它设计 | https://github.com/linxi27667/agent-eda-flow | `fb441236815e7c0d1c26ed79307064250c25a8cc` | `examples/case2-4layer-mcu-emc-audit/faulty_board` | MIT | `316043b69a…` |
| `case2-emc-fixed` | 同仓库其它设计 | https://github.com/linxi27667/agent-eda-flow | `fb441236815e7c0d1c26ed79307064250c25a8cc` | `examples/case2-4layer-mcu-emc-audit/fixed_board` | MIT | `c95ede3eaf…` |
| `case3-io-reva` | 同仓库其它设计 | https://github.com/linxi27667/agent-eda-flow | `fb441236815e7c0d1c26ed79307064250c25a8cc` | `examples/case3-industrial-io-spice-handoff/rev_a` | MIT | `654a4bcc8e…` |
| `case3-io-revb` | 同仓库其它设计 | https://github.com/linxi27667/agent-eda-flow | `fb441236815e7c0d1c26ed79307064250c25a8cc` | `examples/case3-industrial-io-spice-handoff/rev_b` | MIT | `2b9e007749…` |
| `case4-before` | 同仓库其它设计 | https://github.com/linxi27667/agent-eda-flow | `fb441236815e7c0d1c26ed79307064250c25a8cc` | `examples/case4-4layer-industrial-signoff/before_signoff` | MIT | `f66f0a5a7a…` |
| `case4-after` | 同仓库其它设计 | https://github.com/linxi27667/agent-eda-flow | `fb441236815e7c0d1c26ed79307064250c25a8cc` | `examples/case4-4layer-industrial-signoff/after_signoff` | MIT | `3cd4a973a8…` |

- 许可列是来源仓库许可证的实测/未声明事实；**未声明不等于可再分发**，本仓只保存下载器、清单、派生测量结果与必要诊断摘录，不复制第三方工程内容。完整证据文字在 `manifest.json` 的 `license_evidence`。
- 独立样本定义：`primary_independent` 每仓一案；`linxi27667/agent-eda-flow` 只取 `case1-555` 计入独立来源，其余 6 个路径列 `secondary_same_repo` 不增加 N；`easyeda/easyeda-eprj3-format` 是官方格式样例，单列 `official_reference` 不计独立产品。
- 公开检索于 2026-12-18；先用 GitHub 仓库搜索、浅克隆 `--filter=blob:none --no-checkout` 枚举树，只保留 HEAD 中存在原生 `.eprj3` 且含实际 `.epcb2` 的工程。大量候选只含 `.epro2/.epro/.eprj` 或压缩包，未拿来充数；已见但不满足展开原生 `.eprj3` 的候选（如仅 `.zip` 的 `daiz95526-lang/cassell-college-pcb-card`、仅原理图无 PCB 的样例）不计入。

## 3. 方法、口径与指标定义

### 3.1 运行与完整性检查

1. **可复现拉取**：按 URL + 40 位 commit SHA 以 `git archive` 导出 `subdir`，计算文件树 SHA256（相对路径 bytes‖文件 SHA256 再聚合，跳过 `.git`），与 manifest 比对；不修改原始克隆。实际测量再把工程复制到一次性工作目录。
2. **Doctor**：用 venv Python + `PYTHONPATH=<repo>/src` 执行 `python -m eprj3_doctor.cli check <copy> --format json`；`--config raw/<id>/doctor-config.json` 仅把 E006 `min_clearance_mm` 对齐到该工程官方当前矩阵换算后的 mm 值（默认 Two Layers 0.10199878mm；自定义配置按原表和 unit 换算），保存完整 `summary|findings|coverage` 原样 JSON；另跑未改默认配置作敏感性。Doctor 退出码 1 表示存在 error 级发现，不等于进程失败；JSON 无效才算测量无效。
3. **官方客户端**：`open --headless true` 打开一次性副本后，调用 JS 依次 `dmt_Project.getCurrentProjectInfo/waitForReady`、`dmt_Pcb.getAllPcbsInfo`、`dmt_EditorControl.openDocument/waitForDocumentReady/activateDocument`（打开并等待首个 PCB 文档就绪），读取 `getCurrentRuleConfigurationName/getCurrentRuleConfiguration/getAllRuleConfigurations` 名称列表，最后 `pcb_Drc.checkDetailed({includeGroups:true})`。保存实际规则矩阵、所有 groups 与 violations。
4. **会话礼仪**：只关闭本脚本创建的 `sessionId`（`session close --session <id> --destroy true`）；不执行 `stop/abort/activate`，不关闭 `origin=user` 或其他 runner 的会话；启动/调用竞争时等待重试，最多 3 次。
5. **失败语义**：`INCOMPLETE_RESULT`、`value.error` 非空、`state∈{notChecked,checking,incomplete}`、`failedItems>0`、`totalCount != len(violations)`、超时/非 JSON → `official_complete=false`，不当作 pass、不纳入工程门禁或对象指标。`state=failed && failedItems==0` 是完整结果。
6. **官方配置（重要）**：逐案读取 `getCurrentRuleConfigurationName()` 与 `getCurrentRuleConfiguration()`；17 案为 `JLCPCB Capability(Two Layers Board)`，当前 `Safe Spacing.copperThickness1oz.tables['1'].content[0][0]` = **0.10199878**（unit=mm）；但 `esp32-weather-station` 为 `自定义配置`（表格 5，unit=mil→**0.127mm**）、`cube10-usb-hub` 为 `自定义配置1`（**0.09500108**，unit=mm）、`audio-eq` 配置名空（**0.3999992**，unit=mm）。本基准不假定默认配置，不擅自切 profile，逐案按实际 unit 换算后生成 Doctor 对齐配置；W004/其它规则未改。

### 3.2 规则映射：什么能比、什么绝不拿来算误报

| Doctor 规则 | 官方 DRC 对应/相关项 | 是否进入本基准主误报率 | 说明 |
|---|---|---|---|
| E006 走线铜边间距（仅同导电层异网 LINE↔LINE） | `Safe Spacing`，且双方 `objType=='Track'` 且 ID 都在 Doctor IR LINE 集 | **是（唯一对象级主域）** | 阈值逐案对齐官方当前矩阵（默认 0.10199878mm；自定义配置按实际 unit 换算）。官方 `Track↔SMD Pad`、`Board Outline↔Line/铜线`、Via/Pad、Other Spacing 等不在 E006 范围，不计 FN/FP |
| W004 孔环不足（仅同心圆孔电镀焊盘/过孔） | 官方 DRC 无 annular-ring 规则；`Via Size` 仅查外径/内径上下限 | 否（仅辅助重叠） | `(外径-孔径)/2 < 0.15mm` 与 Via Size 上下限不是同一谓词；DFM API 本机不可用。W004 全部 warning 不纳入误报分母 |
| E001 未连接网络/悬空 | 官方 `No Connection` | 否（语义/粒度不同） | Doctor 含原理图悬空引脚与 PCB 未分配/单端网络；官方 No Connection 是连通性检查。只作描述 |
| E005 原理图-PCB 位号一致 | 官方 `Netlist Error / Import Changes` | 否 | Doctor 只比位号集合，官方比整网表；不能对象级对齐，只作工程信号描述 |
| E002/E003/E004/W001/W002/W003/W005 | 无同口径官方 DRC violation | 否 | 不在本基准对象域，不因官方未报而算误报；W005 默认 disabled；E004 电流启发与官方最小线宽不同义 |

### 3.3 指标精确定义

- **official_complete**：outer.ok==true 且 value.error 为空、value.result.state∈{passed,failed}、failedItems==0、violations 为数组、totalCount==len(violations)。failed 表示检查完整且存在违规，不是检查失败。
- **official_gate**：official_complete 且 state=='passed' 才为 pass；incomplete/timeout/failedItems>0 为 inconclusive，不算 pass。
- **doctor_gate**：Doctor JSON 有效且 summary.error==0 才为 pass；warning/info 不阻断。
- **gate_agreement**：单 PCB 且双方有效的工程中，(双方 pass + 双方 fail)/N；Wilson 95% CI。所有工程皆 fail 时 100% 一致但无区分力，不能据此称准确率高。
- **e006_comparable_domain**：Doctor E006 候选对象对 vs 官方 errorType=='Safe Spacing' 且双方 objType=='Track' 且两个 ID 均属于 Doctor IR 的 LINE 轨迹集合的对象对；排除焊盘/板框/铺铜等非 LINE↔LINE 对象；仅完整官方结果且单 PCB；Doctor min_clearance_mm 按项目当前官方矩阵值（含单位换算）逐案覆盖，要求对齐值在 1e-9mm 内等于官方值。
- **official_reference_fp_rate**：官方未同报的 Doctor E006 可比候选对数 / 全部 Doctor E006 可比候选对数。这里把官方 DRC 当参照，不预设有绝对真值；另披露阈值边界带与人工裁决。
- **precision_vs_official**：TP / 全部 Doctor E006 可比候选对数。
- **recall_of_official_positives**：TP / 官方 LINE↔LINE Track 正例对数；官方正例总数为 0 时不可估计（null），不写 0% 或 100%。
- **boundary_band**：Doctor 候选报告 distance_mm 与生效 threshold_mm 的差绝对值 ≤0.001mm；用于识别浮点/坐标精度/阈值边界型差异，不替代主口径 official_reference_fp_rate。
- **wilson_ci**：二项比例 Wilson score 95% CI，pooled items 粒度；忽略工程内聚类，是保守/朴素区间，不应当成制造公差意义上的显著性检验。

- 不把不同范围差异叫误报：对官方 Safe Spacing 中焊盘/板框等违规，Doctor E006 不覆盖，既不记 FN，也不因 Doctor 未报而算漏检；对 Doctor 的 E001/E005/W004 等，官方未启用/规则不同义，不以官方为真值计误报。
- **主误报率不是“确认 Doctor 错了”**：它定义为官方 DRC 同口径未同报比例，是参照式上界指标。人工裁决另列，尤其识别阈值边界差异；最终不夸大为制造正确率。

## 4. 对象级差异与人工裁决（E006 / 官方 Track↔Track）

### 4.1 主样本中 Doctor-only 候选的逐案汇总

| 案 id | Doctor E006 候选 | 官方 LINE↔LINE Track 对 | TP | FP(官方未同报) | FN | 边界带内 FP ≤0.001mm | 实质未同报 | W004过孔候选 / 官方ViaSize / ID重叠 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `realpasskeyband` | 22 | 0 | 0 | 22 | 0 | 22 | 0 | 55 / 0 / 0 |
| `prompt-badge-4layer` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 380 / 0 / 0 |
| `stm32ruler` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 18 / 0 / 0 |
| `case1-555` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `kicadconv` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `esp32-music-player` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `blackbox-data-logger` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 120 / 0 / 0 |
| `gemini-hajimi-card` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `rei-00-pcb-art` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `esp32-weather-station` | 9 | 0 | 0 | 9 | 0 | 9 | 0 | 202 / 0 / 0 |
| `cube10-usb-hub` | 16 | 0 | 0 | 16 | 0 | 0 | 16 | 1576 / 0 / 0 |
| `pcb-practice` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `audio-eq` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |

### 4.2 人工复核/裁决记录（来自 `adjudications.json`）

主样本 E006 可比域中，自动口径的 47 对官方未同报候选全部保留在 official_reference_fp_rate 分母/分子中（47/47=100%，Wilson 95% CI 92.4%–100%）。人工复核后未确认一例纯属 Doctor 几何算错：31/47 是官方阈值边界/数值精度差异（RealPassKeyBand 22、esp32-weather-station 9），16/47 是加载/规范化表示差异（cube10-usb-hub，全部至少涉及 1 个官方运行时 pcb_PrimitiveLine.get 返回 null 的超短 LINE 源片段）。因此另披露边界带外未同报率 16/47=34.0% 作为敏感性指标，而不把 16 例直接定为 Doctor 错报或官方漏报。官方 DRC 没有 Track↔Track 正例，故召回率/漏报率 N/A。

| 案 id | 候选对数 | 边界带内数 | 实质未同报数 | 裁决 | 复查证据/说明 |
|---|---:|---:|---:|---|---|
| `realpasskeyband` | 22 | 22 | 0 | 阈值/数值边界差异（非确认错报） | Doctor 对齐配置 0.10199878mm（官方当前 Two Layers 配置同值）；22 对报告间距 0.101717–0.101999mm，距阈值最大约 0.000282mm，全部落在 ±0.001mm 边界带。官方完整结果 state=failed、failedItems=0、totalCount=1，唯一违规为 Netlist Error / Import Changes；无任何 Safe Spacing。补充探针 diagnostics/realpasskeyband_line_probe.json 显示至少抽检的候选 LINE ID 在官方运行时存在且网络名不同（如 $1N75 vs $1N86、T_TX vs T_RX），说明不是对象不存在；归为严格阈值附近的数值/官方容差口径差异，不当作确认的 Doctor 几何误报。 |
| `esp32-weather-station` | 9 | 9 | 0 | 阈值边界/浮点舍入差异（非确认错报） | 官方当前配置名为自定义配置，原始表值 5、unit=mil，换算后 0.127mm；Doctor 逐案对齐文件 raw/esp32-weather-station/doctor-config.json 设 0.127mm。9 对 finding 的报告 distance_mm 均为 0.127、threshold_mm=0.127（报告值相等仍因未舍入实际值略小于阈值触发严格 <）；全部在 ±0.001mm 边界带内。官方完整结果 failedItems=0、仅 1 条 Netlist Error / Import Changes，无 Safe Spacing。 |
| `cube10-usb-hub` | 16 | 0 | 16 | 加载/规范化表示差异（非确认 Doctor 几何错报；待工程跟进） | 官方当前配置为自定义配置1，Safe Spacing Track↔Track=0.09500108mm；Doctor 对齐同值。官方完整结果 state=passed、failedItems=0、totalCount=0；Doctor E006 报 16 对（部分距离 0.0，另有 0.000287/0.000615/0.069663/0.069870mm）。诊断文件 diagnostics/cube10_object_visibility.json 记录：对候选的 12 个唯一 LINE ID 逐个调用官方 pcb_PrimitiveLine.get(id)，8 个返回运行时对象、4 个返回 null（9a012ab2f9109c8c、fda561b6a7b34204、fdfb9636b892df12、ffd594e04f0eb63c）；源文件 pcb/PCB1.epcb2 第 20043、20045、28024、28025 行确有这些 LINE，长度约 0.04–0.064mil（极短微线段），Doctor 按字面几何解析；16/16 未同报对都至少涉及其中一个 null ID。因此是源文件存在但官方运行时未暴露该对象的加载/规范化差异；不排除 Doctor 应忽略极短退化段的工程改进空间，但不足以判为 Doctor 几何算错。 |
| `case1-555` | 0 | 0 | 0 | 门禁差异：官方物理连通性 vs Doctor 静态规则（非 E006） | Doctor summary.error=0（仅 9 条 W001 warning，门禁 pass）；官方完整结果 state=failed、failedItems=0、totalCount=27：1 条 Netlist Error/Import Changes + 26 条 No Connection/SMD Pad。板为未布线模型（Doctor IR pcb_tracks=0，26 pads），物理连通性 No Connection 不是 E001“未分配网络/静态悬空”同义谓词，故算项目级门禁不一致但不计对象级误报/漏报，也不称 Doctor 整板通过。 |
| `blackbox-data-logger` | 0 | 0 | 0 | 门禁差异：规则集/覆盖不同（非 E006） | Doctor 门禁 fail：summary.error=44，全为 E001，其中消息统计 22 条“PCB 焊盘 … 未分配网络”、22 条其它静态未连接/悬空；另有 W001×5 与 W004×120 warnings。官方完整结果 state=passed、totalCount=0、failedItems=0。官方 DRC 通过不覆盖 Doctor E001 的全部未分配/静态引脚谓词；44 条未逐条核实是否铺铜/连接器机械脚/有意 NC，故只认定门禁口径不同，不判官方漏报或 Doctor 错报。 |
| `gemini-hajimi-card` | 0 | 0 | 0 | 门禁差异：独立焊盘/规则集不同（非 E006） | Doctor 门禁 fail：summary.error=4，均为 E001，消息为独立焊盘 H1/H2/H3/H4 未分配网络（机械/装饰独立焊盘形态，未核实是否安装孔）；官方完整结果 state=passed、totalCount=0、failedItems=0。属于 E001 保守静态告警/官方 DRC 规则集差异，不是 E006 对象级误报。 |

- 自动口径 official_reference_fp_rate 始终保留 47/47；人工裁决只用于解释与敏感性，不回写 ratio 分子/分母来美化结果。
- 主样本 12 个单 PCB 可比工程中，无任何官方 Track↔Track Safe Spacing 正例；因此 Doctor E006 在此批样本上的召回率/漏报率分母为 0（N/A），不可宣称“无漏报”。
- cube10-usb-hub 同时有 29,356 条 Doctor error（大量 E002/E003/E004/E006）而官方 passed；其中 E004 线宽策略、E002/E003 空位号/缺封装不在官方 DRC 同义规则域，不能用官方 pass 判它们为误报，也不能用 Doctor 报错直接判整板错误。
- 同仓库 secondary_same_repo 未纳入独立来源主指标；其 4 个 Doctor pass/官方 fail 也主要来自 Netlist Error/No Connection/Via Size 等非 E006 口径，完整原样见 raw 与逐案表。

### 4.3 官方违规构成（说明口径边界，不计入 E006 误报/漏报）

| 案 id | 官方 state / failedItems / total | 官方违规分类计数 |
|---|---|---|
| `realpasskeyband` | failed / 0 / 1 | Netlist Error / Import Changes / Schematic Netlist↔PCB Netlist×1 |
| `prompt-badge-4layer` | failed / 0 / 1 | Netlist Error / Import Changes / Schematic Netlist↔PCB Netlist×1 |
| `stm32ruler` | failed / 0 / 151 | Safe Spacing / copperThickness1oz / Board Outline↔Line×151 |
| `case1-555` | failed / 0 / 27 | Netlist Error / Import Changes / Schematic Netlist↔PCB Netlist×1; No Connection / Common / SMD Pad↔×26 |
| `kicadconv` | failed / 0 / 1 | Netlist Error / Import Changes / Schematic Netlist↔PCB Netlist×1 |
| `esp32-music-player` | failed / 0 / 1 | Netlist Error / Import Changes / Schematic Netlist↔PCB Netlist×1 |
| `blackbox-data-logger` | passed / 0 / 0 | — |
| `gemini-hajimi-card` | passed / 0 / 0 | — |
| `rei-00-pcb-art` | passed / 0 / 0 | — |
| `esp32-weather-station` | failed / 0 / 1 | Netlist Error / Import Changes / Schematic Netlist↔PCB Netlist×1 |
| `cube10-usb-hub` | passed / 0 / 0 | — |
| `pcb-practice` | passed / 0 / 0 | — |
| `audio-eq` | failed / 0 / 14 | Netlist Error / Import Changes / Schematic Netlist↔PCB Netlist×1; Other Spacing / otherClearance / Device↔Device×13 |

## 5. 逐项目结果与可比性/排除清单

| 案 id | 层 | 官方 state/failedItems/total | 官方 PCB 数/Doctor PCB 文档数 | 官方配置名 / 实际阈值mm (unit) | Doctor E006（对齐/默认） | Doctor error/warn/info | 单PCB完整可比 | 排除/失败原因 |
|---|---|---|---|---|---|---|---|---|
| `realpasskeyband` | 主样本·独立来源 | failed / 0 / 1 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 22 / 60 | 137/63/0 | 是 | — |
| `prompt-badge-4layer` | 主样本·独立来源 | failed / 0 / 1 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 68/380/0 | 是 | — |
| `stm32ruler` | 主样本·独立来源 | failed / 0 / 151 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 26/25/0 | 是 | — |
| `case1-555` | 主样本·独立来源 | failed / 0 / 27 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/9/0 | 是 | — |
| `kicadconv` | 主样本·独立来源 | failed / 0 / 1 | 2 / 2 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 33/18/0 | 否 | not_single_pcb(official=2,doctor_docs=2) |
| `esp32-music-player` | 主样本·独立来源 | failed / 0 / 1 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 143/15/0 | 是 | — |
| `blackbox-data-logger` | 主样本·独立来源 | passed / 0 / 0 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 44/125/0 | 是 | — |
| `gemini-hajimi-card` | 主样本·独立来源 | passed / 0 / 0 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 4/0/0 | 是 | — |
| `rei-00-pcb-art` | 主样本·独立来源 | passed / 0 / 0 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/1/0 | 是 | — |
| `esp32-weather-station` | 主样本·独立来源 | failed / 0 / 1 | 1 / 1 | '自定义配置' / 0.127 (mil) | 9 / 35 | 63/206/0 | 是 | — |
| `cube10-usb-hub` | 主样本·独立来源 | passed / 0 / 0 | 1 / 1 | '自定义配置1' / 0.09500108 (mm) | 16 / 10370 | 29356/2456/0 | 是 | — |
| `pcb-practice` | 主样本·独立来源 | passed / 0 / 0 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/1/0 | 是 | — |
| `audio-eq` | 主样本·独立来源 | failed / 0 / 14 | 1 / 1 | '' / 0.39999919999999994 (mm) | 0 / 0 | 77/47/0 | 是 | — |
| `official-eprj3-example` | 官方参考样例 | failed / 0 / 15 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/0/0 | 是 | — |
| `case2-emc-faulty` | 同仓库其它设计 | failed / 0 / 32 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/13/0 | 是 | — |
| `case2-emc-fixed` | 同仓库其它设计 | failed / 0 / 4 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/12/0 | 是 | — |
| `case3-io-reva` | 同仓库其它设计 | failed / 0 / 13 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 7/5/0 | 是 | — |
| `case3-io-revb` | 同仓库其它设计 | failed / 0 / 18 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 3/6/0 | 是 | — |
| `case4-before` | 同仓库其它设计 | failed / 0 / 31 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/18/0 | 是 | — |
| `case4-after` | 同仓库其它设计 | failed / 0 / 31 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/16/0 | 是 | — |

- `state=failed` 且 `failedItems=0` 的案属于官方检查完整、确有违规；尤其 `Import Changes/Netlist Error` 说明原理图与 PCB 网表在官方眼中有差异，不等于工程已通过，也不等于 DRC 进程失败。
- 多 PCB 的 `kicadconv`：Doctor 聚合两个 PCB 文档，而官方 API 本次按约定只打开 `getAllPcbsInfo()[0]`（CBB1 或按项目枚举）；因此不可直接当单工程全板比较，保留 raw 但不计入主指标。

## 6. 全部规则描述统计（覆盖边界，不作误报率）

### 6.1 Doctor（对齐阈值；全部清单案汇总）

| 规则 key | findings 总数 |
|---|---:|
| `annular_ring` | 2354 |
| `board_outline_missing` | 2 |
| `bom_and_lcsc_part` | 904 |
| `clearance` | 47 |
| `duplicate_or_missing_designator` | 858 |
| `missing_footprint` | 856 |
| `sch_pcb_consistency` | 8 |
| `silkscreen_clearance` | 156 |
| `track_width_current` | 27440 |
| `unconnected_net_or_pin` | 752 |

### 6.2 官方 DRC（全部清单案汇总）

| errorType / ruleName / 对象对 | 违规条数 |
|---|---:|
| Netlist Error / Import Changes / Schematic Netlist↔PCB Netlist | 14 |
| No Connection / Common / SMD Pad↔ | 125 |
| No Connection / Common / Track↔ | 12 |
| No Connection / Common / Via↔ | 4 |
| Other Spacing / otherClearance / Device↔Device | 13 |
| Safe Spacing / copperThickness1oz / Board Outline↔Line | 151 |
| Safe Spacing / copperThickness1oz / Track↔SMD Pad | 19 |
| Via Size / viaSize / ↔ | 3 |

W004 的官方相关项 `Via Size` 与 Doctor 孔环不是等价规则；`No Connection` 与 E001、`Netlist Error` 与 E005 也不是对象级同义。上述全部仅作覆盖/背景披露，未计入主误报率。

## 7. 已知限制与诚实披露

1. **官方 DRC 不是绝对真值**：它受工程导入状态、网表变更、默认规则配置与实际加载影响。11 个先行探针案中 10 个含 Netlist Error；`state=failed` 多为这些非目标规则触发。本文严格只把官方作为参照并披露构成。
2. **主对象域很小/官方正例为 0**：若官方 Track↔Track 正例为 0，召回率/漏报率返回 `null`（分母 0），不得写成 100%/0%。Doctor E006 是离线有限 LINE↔LINE 子集，不是官方完整 DRC；其默认阈值 0.15mm 与各项目官方当前阈值不同，所以主对比逐案按官方矩阵对齐，未对齐默认仅敏感性披露。
3. **阈值/浮点边界**：E006 用 mil→mm 坐标计算并只在 finding 中保存到 6 位小数；与官方矩阵值的差异可能在 1e-6mm 级。边界带（±0.001mm）是敏感性分析，不用来替换主口径或隐藏未同报。自定义配置单位不同（如 5 mil）必须先换算，不能把 raw 表格数字直接当 mm。
4. **配置持久性/层数/项目自定义**：默认项目当前配置名为 Two Layers Board，但并非所有工程如此；`esp32-weather-station`、`cube10-usb-hub`、`audio-eq` 实测为自定义配置，且前两者 `copperThickness1oz.status=0`、`tables['1'].status=1` 等状态字段在默认配置中也存在；本基准保存原始配置全文并逐案对齐，不擅自 switch profile 或改工程规则。数据仅适用于 4.1.123 测量时点。
5. **DFM API**：本机 build `PCB_Dfm.getDfmAvailability()` 返回 `EXECUTION_ERROR / UNSUPPORTED`，故 W004 无官方同类结果；不能把 Via Size 当 annular ring。
6. **样本代表性**：公开 GitHub 原生 `.eprj3` 工程不是随机抽样，含艺术板/练习板/官方示例/AI 生成案例，不能外推到全部硬件工程或生产 DFM 准确率；独立公开仓库主样本仅 13 个（单 PCB 完整者更少），没有凑合成 fixture。
7. **Wilson CI 粒度**：对 pooled 对象/工程做朴素二项 Wilson 区间，忽略同一工程内对象相关性、设计异质性和测量不确定性；应视为描述性精度而非制造公差推断。
8. **许可/隐私**：第三方工程源码不入仓；raw 内仅客户端/Doctor API 返回（图元 UUID、网名、规则、违规/诊断摘录），已脱敏本机工作目录路径。未声明许可证项目仅供本地复现，不能从本仓再分发工程源码。

## 8. 复现命令

```powershell
$repo = '<REPO>'
$doctorPython = '<DOCTOR_VENV>/Scripts/python.exe'
$client = '<LCEDA_PRO_EXE>'
cd $repo
# 1) 拉取并校验 pinned 工程（缓存到仓库外工作目录，不改原始克隆）
& $doctorPython scripts/benchmark_official_drc.py fetch --work-root '<WORK_ROOT>'
# 2) 实跑官方 DRC + Doctor（副本；保存 raw/；结束时仅关闭自建会话）
& $doctorPython scripts/benchmark_official_drc.py run --work-root '<WORK_ROOT>' --doctor-python $doctorPython --client $client
# 3) 离线重算指标与报告（无需网络/客户端）
& $doctorPython scripts/benchmark_official_drc.py summarize
# 4) 离线单测：指标算术、Wilson、空/失败语义、manifest 哈希、仓内证据
& $doctorPython -m unittest tests.test_official_drc_benchmark -v
```

环境备注：本次实际使用仓库同级的 `<REPO>-venv\Scripts\python.exe`（Python 3.11.9）并设置 `PYTHONPATH=<REPO>\src`，报告 §2.1 记录版本与源码哈希；公开复现时用你自己的 `<REPO>/<DOCTOR_VENV>` 路径（脚本不依赖本机绝对路径，脱敏原始证据中不保留本机目录）。
