# EPRJ3 Doctor｜公开原生工程官方 DRC × Doctor 基准

- **生成时间（UTC）**：2026-12-18T12:59:46Z
- **清单**：[`benchmarks/official-drc-vs-doctor/manifest.json`](../benchmarks/official-drc-vs-doctor/manifest.json)（SHA256 `8747ab27fa…`，完整值见 `summary.json`）
- **机器可读汇总**：[`benchmarks/official-drc-vs-doctor/summary.json`](../benchmarks/official-drc-vs-doctor/summary.json)
- **原始数据目录**：[`benchmarks/official-drc-vs-doctor/raw/`](../benchmarks/official-drc-vs-doctor/raw/)（脱敏；每案 `official.json` / `doctor.json`（单案 >5MB 时无损存为 `doctor.json.gz`） / `doctor-default.json` / `project_features.json` / `run.json` / `doctor-config.json`）
- **测量对象**：eprj3-doctor 当前工作树 `src/`（0.3.2），嘉立创 EDA 专业版桌面客户端 4.1.123 内置 CLI，`eda.pcb_Drc.checkDetailed({includeGroups:true})`。
- **不含模型输出**：所有指标均来自固定版本客户端/Doctor 的实测 JSON；校准说明与人工复核单独列出，不混入原始 API 结果。

## 1. 一页 headline（主样本 = 独立公开仓库，每仓一案）

- **样本可用性**：清单 20 案（独立仓库主样本 N=13；官方格式参考 1 案；同仓库其它设计 6 案）。主样本中单 PCB 且官方结果完整的可比工程 **12 个**；多 PCB 或失败/未就绪者在 §5 单列。其中 3 个工程官方当前配置不是默认 Two Layers（`esp32-weather-station` 表格 5 mil→0.127mm、`cube10-usb-hub` 0.09500108mm、`audio-eq` 0.3999992mm），已按各工程实际当前矩阵及单位换算逐案对齐 Doctor。
- **项目级门禁二分类一致率**：8/12 = 66.7%（Wilson 95% CI 39.1%–86.2%）。其中双方 pass 2，双方 fail 6，Doctor pass/官方 fail 1，Doctor fail/官方 pass 3。这是粗粒度门禁方向指标：双方都有较多 fail 时，一致率本身不证明逐条规则正确、误报低或制造可签核。
- **可比对象域（仅 E006 LINE↔LINE vs 官方 Safe Spacing Track↔Track）**：纳入 12 个工程；Doctor 候选 **0** 对，官方同口径正例 **0** 对；TP=0，官方未同报 FP=0，Doctor 未同报 FN=0。
  - **v0.3.2 校准结果：双方候选都为 0。** v0.3.1 基线在该域曾有 47 个 Doctor 未同报候选；v0.3.2 加入 0.0005mm 半显示步长容差，并过滤长度小于 0.002mm 的近零 LINE 源片段后重跑，上述 31 对舍入边界与 16 对涉及官方未加载极短 LINE 的候选均不再产生。这里没有官方正例可检验召回，不能把 0 候选解读为高准确率或与官方 DRC 等价。
  - 官方参照误报率（FP/Doctor 候选，主口径）：**0/0（N/A，分母 0）**。
  - 精确率 vs 官方：0/0（N/A，分母 0）；官方正例召回率：0/0（N/A，分母 0）；漏报率：0/0（N/A，分母 0）；Jaccard 重合：N/A（union=0）。
  - 差异敏感计数：官方未同报候选 **0** 对，其中边界带内 0、边界带外 0；无候选时比例按 N/A，不把 0/0 写成 0%。v0.3.1 基线历史裁决与 v0.3.2 复核见 §4。
  - 临时敏感性（仅作探索、非主口径）：若去掉自定义配置/超短线段争议案 `cube10-usb-hub`，E006 候选 0、官方正例 0、未同报 0、边界带内 0、边界带外 0；样本更小且为事后敏感性，不替代主数字。
- **W004 孔环（辅助、不是误报率）**：Doctor 报过孔候选 2351 个、焊盘候选 0 个；官方 Via Size 违规 0 个；按对象 ID 重叠 0。官方 DRC 无 annular-ring 规则、官方 DFM API 在本机构建不可用（`EXECUTION_ERROR/UNSUPPORTED`），故 W004 **不计误报率**。

| 分层 | 可比工程 n | 门禁 双pass/双fail/Dr.pass&Off.fail/Dr.fail&Off.pass | 门禁一致率 | Dr E006 候选 | 官方 Track↔Track | TP | FP | FN | 官方参照 FP 率 |
|---|---:|---|---|---:|---:|---:|---:|---:|---|
| 主样本·独立仓库 | 12 | 2/6/1/3 | 8/12 = 66.7%（Wilson 95% CI 39.1%–86.2%） | 0 | 0 | 0 | 0 | 0 | 0/0（N/A，分母 0） |
| 官方格式参考 | 1 | 0/0/1/0 | 0/1 = 0.0%（Wilson 95% CI 0.0%–79.3%） | 0 | 0 | 0 | 0 | 0 | 0/0（N/A，分母 0） |
| 同仓库其它设计 | 6 | 0/2/4/0 | 2/6 = 33.3%（Wilson 95% CI 9.7%–70.0%） | 0 | 0 | 0 | 0 | 0 | 0/0（N/A，分母 0） |
| 全部清单案（仅单 PCB 完整） | 19 | 2/8/6/3 | 10/19 = 52.6%（Wilson 95% CI 31.7%–72.7%） | 0 | 0 | 0 | 0 | 0 | 0/0（N/A，分母 0） |

> 主数字只取第一行（独立公开仓库、每仓一案、单 PCB、官方结果完整）。官方 `state=failed` 是“检查完整且有违规”的状态，不是检查失败；`failedItems=0` 才表示没有规则执行失败。

## 2. 样本、版本与来源

### 2.1 运行环境

| 项目 | 实测 |
|---|---|
| Doctor 版本 | `0.3.2`（当前工作树 `src/`；不是旧 pip console script） |
| Python | `3.11.9`（venv，`<REPO>-venv\Scripts\python.exe`） |
| Doctor repo git HEAD | `7bcdf87f7311f360cc3d0dc7ef0828c11d4a2c83`；src dirty=`M src/eprj3_doctor/examples/declarative-acceptance/README.md`；src tree SHA256 `155021e3b895ae42bfe0430ffacd238a27606041d424c78214ec48881d834822` |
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
- **主误报率是参照指标**：它定义为官方 DRC 同口径未同报比例；无候选时报告 N/A。v0.3.2 已按测量边界校准比较与加载过滤，仍不把有限 E006 外推为完整官方 DRC 或制造正确率。

## 4. 对象级候选、校准与人工复核（E006 / 官方 Track↔Track）

### 4.1 主样本中 Doctor-only 候选的逐案汇总

| 案 id | Doctor E006 候选 | 官方 LINE↔LINE Track 对 | TP | FP(官方未同报) | FN | 边界带内 FP ≤0.001mm | 实质未同报 | W004过孔候选 / 官方ViaSize / ID重叠 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `realpasskeyband` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 55 / 0 / 0 |
| `prompt-badge-4layer` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 380 / 0 / 0 |
| `stm32ruler` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 18 / 0 / 0 |
| `case1-555` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `kicadconv` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `esp32-music-player` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `blackbox-data-logger` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 120 / 0 / 0 |
| `gemini-hajimi-card` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `rei-00-pcb-art` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `esp32-weather-station` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 202 / 0 / 0 |
| `cube10-usb-hub` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1576 / 0 / 0 |
| `pcb-practice` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| `audio-eq` | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |

### 4.2 v0.3.2 复核与历史校准证据（来自 `adjudications.json`）

v0.3.2 校准后，主样本 E006 对齐阈值的 Doctor 候选为0，官方同口径正例为0，故 official_reference_fp_rate、precision、recall、miss rate 与 Jaccard 的分母均为0，按 null/N/A 报告。v0.3.1 基线曾产生47个未同报候选：31对为≤0.0005mm的显示舍入边界，16对均涉及官方运行时未加载的超短LINE；其逐案人工分析归档于 adjudications-v0.3.1.json，供校准溯源，不回写为新版实测。

| 案 id | 候选对数 | 边界带内数 | 实质未同报数 | 复核分类 | 复查证据/说明 |
|---|---:|---:|---:|---|---|
| `realpasskeyband` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1 基线22对均落在0.0005mm显示舍入容差内；v0.3.2对齐阈值0.10199878mm重跑 Doctor E006=0，无待裁决候选。原始探针保留于 diagnostics/realpasskeyband_line_probe.json。 |
| `prompt-badge-4layer` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1基线及v0.3.2重跑的Doctor E006候选均为0；无需差异裁决。 |
| `stm32ruler` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1基线及v0.3.2重跑的Doctor E006候选均为0；无需差异裁决。 |
| `case1-555` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1基线及v0.3.2重跑的Doctor E006候选均为0；无需差异裁决。 |
| `esp32-music-player` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1基线及v0.3.2重跑的Doctor E006候选均为0；无需差异裁决。 |
| `blackbox-data-logger` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1基线及v0.3.2重跑的Doctor E006候选均为0；无需差异裁决。 |
| `gemini-hajimi-card` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1基线及v0.3.2重跑的Doctor E006候选均为0；无需差异裁决。 |
| `rei-00-pcb-art` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1基线及v0.3.2重跑的Doctor E006候选均为0；无需差异裁决。 |
| `esp32-weather-station` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1 基线9对为阈值0.127mm显示相等/近界差异；v0.3.2半显示步长容差生效，重跑 Doctor E006=0。 |
| `cube10-usb-hub` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1 基线16对均至少涉及1个官方运行时返回null的超短LINE源片段；v0.3.2过滤短于0.002mm的近零LINE后重跑 Doctor E006=0。原诊断 diagnostics/cube10_object_visibility.json 保留。 |
| `pcb-practice` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1基线及v0.3.2重跑的Doctor E006候选均为0；无需差异裁决。 |
| `audio-eq` | 0 | 0 | 0 | 无 Doctor-only 候选（v0.3.2 校准后） | v0.3.1基线及v0.3.2重跑的Doctor E006候选均为0；无需差异裁决。 |

- 自动口径 official_reference_fp_rate 在v0.3.2为0/0 N/A；保留空分母，不用0%或100%替代不可估计。
- 主样本12个单PCB可比工程中无任何官方Track↔Track Safe Spacing正例；召回率/漏报率仍N/A，不能宣称无漏报或完全一致。
- 校准只移除两类已定位的未加载/分辨不清的边界报告；距离小于阈值减0.0005mm的真实短缺点仍报告，长度≥0.002mm的普通LINE照常几何检查。
- 同仓库secondary_same_repo与官方格式参考不计独立来源主指标；W004与其它非同谓词规则不计误报率。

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
| `realpasskeyband` | 主样本·独立来源 | failed / 0 / 1 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 60 | 115/63/0 | 是 | — |
| `prompt-badge-4layer` | 主样本·独立来源 | failed / 0 / 1 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 68/380/0 | 是 | — |
| `stm32ruler` | 主样本·独立来源 | failed / 0 / 151 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 26/25/0 | 是 | — |
| `case1-555` | 主样本·独立来源 | failed / 0 / 27 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/9/0 | 是 | — |
| `kicadconv` | 主样本·独立来源 | failed / 0 / 1 | 2 / 2 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 33/18/0 | 否 | not_single_pcb(official=2,doctor_docs=2) |
| `esp32-music-player` | 主样本·独立来源 | failed / 0 / 1 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 143/15/0 | 是 | — |
| `blackbox-data-logger` | 主样本·独立来源 | passed / 0 / 0 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 44/125/0 | 是 | — |
| `gemini-hajimi-card` | 主样本·独立来源 | passed / 0 / 0 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 4/0/0 | 是 | — |
| `rei-00-pcb-art` | 主样本·独立来源 | passed / 0 / 0 | 1 / 1 | 'JLCPCB Capability(Two Layers Board)' / 0.10199878 (mm) | 0 / 0 | 0/1/0 | 是 | — |
| `esp32-weather-station` | 主样本·独立来源 | failed / 0 / 1 | 1 / 1 | '自定义配置' / 0.127 (mil) | 0 / 35 | 54/206/0 | 是 | — |
| `cube10-usb-hub` | 主样本·独立来源 | passed / 0 / 0 | 1 / 1 | '自定义配置1' / 0.09500108 (mm) | 0 / 10259 | 29340/2456/0 | 是 | — |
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
2. **主对象域很小/官方正例为 0**：本批官方 Track↔Track 正例为 0，v0.3.2 Doctor 候选亦为 0，所有比例分母为 0，返回 `null`/N/A，不得写成 0%或100%，也不得宣称无漏报。Doctor E006 是离线有限 LINE↔LINE 子集，不是官方完整 DRC；其默认阈值 0.15mm 与各项目官方当前阈值不同，所以主对比逐案按官方矩阵对齐，未对齐默认仅敏感性披露。
3. **阈值与未加载记录校准**：E006 仅在铜边距离比生效阈值低超过 0.0005mm 时报告（报告分辨率 0.001mm 的半显示步长）；短于 0.002mm 的近零 LINE 源片段不参与该规则。v0.3.1 的 47 个候选边界复核保留于 `adjudications-v0.3.1.json` 与原始 diagnostics；v0.3.2 原始 Doctor JSON 显示22对边界与16对极短线的对应工程 E006 均为0。校准只减少不可靠边界报告，不提供官方正例召回证据；其它工程/版本仍需实测。自定义配置单位不同（如 5 mil）必须先换算，不把 raw 表格数字直接当 mm。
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
