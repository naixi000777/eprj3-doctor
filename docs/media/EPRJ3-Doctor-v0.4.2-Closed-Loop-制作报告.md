# EPRJ3 Doctor v0.4.2 × 扩展 v0.3.5 实机闭环短片：制作与 QA 报告

> **B站投稿回填（2026-12-19）：** 成片已投稿至 B站：<https://www.bilibili.com/video/BV1A2UjzdE5v/>（BV `BV1A2UjzdE5v`；提交后创作中心显示上传完成、360P/480P/720P/1080P 转码已完成、稿件审核进行中；已带赛事话题「嘉立创EDA AI生态热身赛」）。投稿不改动 MP4、封面、字幕或本报告历史制作/QA 数据；见[视频发布记录](发布记录.md)。

- 制作日期：2026-12-19（Asia/Shanghai）；**QA 修订 R2：独立复核后修正结尾卡话题标签与字幕框重叠，替换成片，并从新交付 MP4 重抽全部 QA 帧、重做目检与全部门禁（详见 §5.1、§9.1）。文字勘误 R3：仅修正本报告 §9.1 一处视频码率笔误并澄清音频帧口径，成片、帧与其它交付物未改。**
- 定位：面向 B站／OSHWHub 的 73 秒实机闭环演示；本说明不等同于已上传 B站或已更新 OSHWHub。
- 生产隔离：副本、录屏原片、Fish WAV、设计脚本、抽帧与 QA 日志均在独立制作工作目录（不随库交付），仓库只新增 5 个 `docs/media/` 文件；未改源码、README、旧视频、`evidence/`、`tests/fixtures/` 或安装包，未 commit/push。文中只给公开相对路径与公开网址，不含本机用户名、绝对本地路径或任何 API Key。

## 1. 最终交付物与实测规格

| 交付物（`docs/media/`） | 字节数 | SHA-256 |
|---|---:|---|
| `EPRJ3-Doctor-v0.4.2-Closed-Loop.mp4` | **16,029,990** | **`c507790ec4e1a56d873087d4d05c5a83e071fb1982eb8671dd575049b104e232`** |
| `EPRJ3-Doctor-v0.4.2-Closed-Loop.srt` | 1,562 | `d1dbe73c3d26f4bcb968b03adb608778054265f9bc56c7b55c2fc1492b0cf3fd` |
| `EPRJ3-Doctor-v0.4.2-Closed-Loop-cover.png` | 257,239 | `e5652dcb6eb7c714114455b99e18fea448364f6e2e75043ec1f8c91f2cbcac1c` |
| `EPRJ3-Doctor-v0.4.2-Closed-Loop-视频简介.md` | 本报告同批交付 | — |
| `EPRJ3-Doctor-v0.4.2-Closed-Loop-制作报告.md` | 本文件 | — |

> 三个媒体文件哈希与隔离工作目录 `logs/final_deliverables.json`、交付副本实算一致；Markdown 为可发布说明，不含凭据或本机路径。

成片实测：

| 项目 | 最终成片值 |
|---|---|
| 容器 | MP4（`isom`，`isomiso2avc1mp41`），**73.000000 s＝01:13.000**，总码率 **1,756,711 b/s**；`moov` 位于 `mdat` 前，`-movflags +faststart` |
| 视频 | **H.264 High@L4.1**、`yuv420p`、BT.709（colour_space／primaries／transfer 均 bt709，range tv），**1920×1080、30/1 fps、2,190 帧**；视频码率 **1,582,435 b/s** |
| GOP | 从成片查关键帧 73 个，PTS 0,1,…,72 s；**每个关键帧间隔严格 30 帧＝1.000 s ≤60**（编码 `-g 30 -keyint_min 30 -sc_threshold 0`） |
| 音频 | **AAC-LC、48,000 Hz、立体声、73.000000 s**，ffprobe 逐帧读出 3,422 个 AAC 帧（容器头 `nb_frames=3,423`），码率 165,259 b/s；音视频时长差 0.000 s |
| 全流解码 | `ffmpeg -hide_banner -loglevel error -i <成片> -f null NUL`：**退出码 0，stderr 0 字节**，完整日志 `logs/final_decode.stderr.txt` |
| 响度（成片 AAC 解码） | `ebur128=peak=true`：**I＝−13.7 LUFS**（要求 −14.0～−13.0）、LRA 2.1 LU、**True peak＝−1.4 dBFS ≤−1.0**；`volumedetect` mean −17.2 dB、max −1.4 dB |
| 旁白电平 | 纯人声母带双声道 L/R 逐样本相等，RMS −17.19 dBFS、峰值 0.8421；最终 AAC 解码逐句 RMS −15.92～−13.14 dBFS，18 个句间 0.45 s 窗峰值均为 0.0 |
| SRT | UTF-8 无 BOM，19 条单行字幕，每条 ≤24 字符（最长 24）；19 条与烧录同源、与口播稿逐字一致；严格递增不重叠，句间留白全部 0.45 s，满足 0.25–0.45 s |
| 封面 | 原创 Pillow 排版 **1920×1080 RGB 无损 PNG**；右侧嵌入本次实拍原始帧 `raw/finaltake_13_50.png` 的 J1 2000% 定位局部（真实截图像素只做等比放大与圆角裁切，不改 CAD 内容），已目检无路径/用户名/水印；见 `edit/assets/cover.png` |

## 2. 真实环境、版本与源证据

| 对象 | 实际核验 |
|---|---|
| 仓库 | `main` HEAD `eae21fc`（docs publish），发布准备提交 `68bf78b`；公开发行标识 v0.4.2 / lceda-v0.3.5，unsigned prerelease |
| v0.4.2 CLI | 仅在独立制作目录从公开 Release 资产 `eprj3_doctor-0.4.2-py3-none-any.whl`（386,681 B，SHA-256 `2137dbe8663057ed3ac79400877321c8c7c6d10604ee4684d8300d2a6b5496dd`）离线装入独立 venv；实际 `eprj3-doctor --version` → **`eprj3-doctor 0.4.2`**。未使用机器上旧全局命令。 |
| 扩展资产 | 公开 Release 资产 `eprj3-doctor_v0.3.5.eext` **77,150 B**，SHA-256 **`81aefb976608dc3311806ea305ace025146218db2080dd8e92f31768e4cb3804`**，只读校验，未改包。 |
| 实机 EDA | 本机官方 **嘉立创EDA(专业版) V4.1.123.e61f456f**（界面/离线 CLI 自报）。运行时官方 `functions` 返回实际已启用扩展 `eprj3-doctor`、displayName `EPRJ3 Doctor · 工程体检与验收`、**version 0.3.5**、publisher naixi000777。 |
| 操作隔离 | 只对自己用官方 `lceda-pro open --path <隔离副本索引>` 返回的测试会话操作，panel、导入、点击均指该会话窗口；收尾只对该 SID 执行官方 `session close --destroy true`。**从未调用 `lceda-pro stop` 或强杀任何后台进程**，未操作原有空白用户窗口。 |
| 演示工程 | 从仓库公开样例 `examples/declarative-acceptance` 复制到隔离目录；用已装入 v0.4.2 的原始确定性改版函数对副本施加 J1 位移/削细 GND/误改 J1.1 网络，生成 `bad`；`ok` 从坏副本恢复 PCB1 为初始文件。原仓库样例只读。 |
| 真实 JSON 报告 | `stage/reports/regression-report.json` 5,926 B SHA-256 `85ec35989817f33accec3599e0b3ca905c1a9817ba7673038a4f92906b71c569`；`check-report.json` 10,872 B SHA-256 `10ac0d1f638393f0fc1957213715c469bfce207071ef525eea7d2aef8a2e3398`；`restored-regression-report.json` 4,811 B SHA-256 `a266396154d3c006011151fe21327ee014a35c64cd32bd0c5c9ecc5aa7f73360`。均由隔离 venv 的 v0.4.2 真实 CLI 捕获原始 stdout（UTF-8），并作为 EDA 导入或排版依据。 |
| 真实 EDA 原片 | 独立制作目录 `raw/eda_full_take.mp4`，2560×1392、30 fps、866 帧、时长 28.867 s，40,137,636 B，SHA-256 `83601efcc29eaebcd34d9574dceeb5dc676b0ab5459dffecf94909e468b70fb5`。gdigrab 原机高分实采，仅录本次测试窗口，含真实鼠标交互。 |
| 真实展台原片 | `raw/booth_take.mp4`，2560×1392、30 fps、248 帧、8.267 s，8,969,117 B，SHA-256 `6e2f80aad88e2b2018e1e8af32d54d54aa588ce87c6ae64047b3cecccc66840c`。Chrome 实屏打开公开展台 <https://naixi000777.github.io/eprj3-doctor/>；实际点击声明式改版回归、EMC真板与E008断路、ESP32真板与26网建模等交互。 |

### 2.1 实际终端命令结果（高分排版依据）

在隔离 `stage` 相对目录实际执行并保存 stdout、退出码（脚本 `tools/design_cards.py` 仅从已保存实测字段排版，不编造输出）：

1. `eprj3-doctor regression base\project bad\project --spec base\spec.json --baseline base\baseline.json -f json` → **exit 1**，`overall_status="FAIL"`，counts `1 PASS / 4 FAIL / 0 INCONCLUSIVE / 0 error`，schema `eprj3-doctor.design-test-result/v1`。`I01-J1-ANCHOR` 实际 `displacement_mm=1.27`（容差0.05）；`I04-J1-VCC` `pad_net_changed`，expected VCC actual GND；`I03-GND-WIDTH` `min_width_mm=0.1016`（下限0.25）；`I05-NO-NEW-FINDINGS` 新增两条 E004、`config_changed=false`；`I02-U1-ANCHOR` 仍 PASS。
2. `eprj3-doctor check bad -f json` → **exit 1**，schema `eprj3-doctor.report/v1`，`summary.error=2, warning=0, passed=false`；两条 `E004 [GND]`：宽0.102 mm <0.150 mm，首条坐标 `x_mm=13.208, y_mm=19.304, x_mil=520, y_mil=760, pcb/PCB1.epcb2:584, synth_track_gnd_a`，第二条 `x_mil=820,y_mil=760,line586`。注意该 JSON 的 `project.root_dir` 含本机绝对路径，成片**从未展示原始整段 JSON**；终端幕仅投影无隐私的脱敏字段与数值。默认 check 的 E008 coverage 为 `disabled`，因此片内 **20→26 网**角标明确标成 v0.4.2 E008 对天气站板的**版本统计**，不伪装成该 good-board 输出的 finding；该统计来自仓库 `docs/release/V0.4.2_RELEASE_NOTES.md` 及公开展台真实 ESP32 面板（26 建模网络、11 待核实）。成片关于 E008 的陈述是真实版本能力与真实展台显示，不称默认 check 对本样例运行 E008。
3. 恢复后 `eprj3-doctor regression base\project ok\project --spec base\spec.json --baseline base\baseline.json -f json` → **exit 0**，`overall_status="PASS"`，counts `total=5, pass=5, fail=0, inconclusive=0, error=0, skip=0`，`coverage_status="FULL"`；五条实际都 PASS（原因分别为 position_within_tolerance ×2、track_width_satisfied、pad_net_preserved、no_new_findings）。同时实际执行 `-f text` 得 “设计测试验收: PASS (退出码 0) … 通过5/失败0…” 核对。

**实拍/渲染边界**：第 02 幕终端和第 05 幕恢复后的 PASS 终端是“**真实 CLI stdout 字段的高分排版渲染**”，不是实屏终端录像；画面标题栏明确标“真实 CLI stdout 字段渲染 · 非伪造终端”。第 03/04 幕 EDA 与第05幕前半浏览器是实机录屏。未把旧版视频画面当新版；未生成假 PCB 或假输出。

### 2.2 EDA 原始录屏事件（本次 `eda_full_take`，相对录制开始秒）

读取真实 native 操作日志 `logs/eda_capture_events.json`：录制开始 → `高级`1.00 → `EPRJ3 Doctor`1.81 → `检查当前PCB`2.64（真实面板随后显示 v0.3.5 与原生 INCONCLUSIVE 0错误/20警告报告；视频后导入离线回归视图）→ `导入离线报告(JSON)`5.83 → 选择 `regression-report.json`7.53（面板真实显示 FAIL I01-J1-ANCHOR [J1]、PASS I02 [U1]、FAIL I03 [GND]、FAIL I04 [J1]）→ 点击 I01「画布定位」9.86 → 画布实际选中 J1、确认行显示“已定位器件 J1（板 d9c5b34c145e606b）”、右侧属性“选中数量 1、位号 J1、原点X 270mil、原点Y 240mil” → 见下节 HUD 读数同步 → 清除标记17.00 → 导入 `check-report.json`17.72 → 选择19.44（面板切到离线体检报告 E004-1/E004-2 [GND]，两错误/0警告/0提示，coverage披露保留）→ 点击 E004-1 画布定位21.72 → 约22s状态稳定：面板显示“已缩放至坐标 (520,760) mil（板 d9c5b34c…）”，画布大倍率居中 J1/GND 一带，右侧属性窗已清空；同步调用实际返回 `selectedIds` 空、右属性消失 → 一键清除标记26.45 → 录制止28.81。 

**读数同步与后期标注如实披露**：扩展点击后真实调用 `zoomTo(x,y,20)`；制作时独立读取官方 API 返回的 viewport bounds 宽约100.85 mil，对应画布视口约20 px/mil（即2000%量级），原生 J1 选中与右属性回读也真实。但本机这次会话底部 HUD 初始仍停留操作前1188%读数，这是 UI 显示滞后；为使成片底部真实读数显示2000%，操作员在点击定位后用左下角**内置缩放预设菜单**选择“2000%”（原片可见），之后底部 HUD 真实显示2000%，J1 仍居中选中、右属性保持回读一致。第04幕 E004 定位后底部 HUD 同样真实显示2000%。该操作是真实视图操作，不是后期贴字。片内底部绿/青色胶囊“已定位器件 J1 · 画布2000% · 选中数量1 · 原点270/240mil”“E004-1 [GND] →(520,760)mil…”“已清除定位标记…”均为**后期语义高亮标注**，不是原生面板文字；原生确认行文字颜色为界面默认浅灰，不存在把后期胶囊说成原生绿字。原生文字本身在成片仍可见，绿色/琥珀色为不遮挡读数的标注层。

## 3. 分镜与音画逐句对应（成片时间）

全片 8 个视觉段，对应 6 个叙事幕；除在线展台的透明剪辑外均按实录动作时间轴硬切。旁白起始 lead 0.75s，任意相邻句间静音均为 **0.45 s**，末句后尾留 1.85 s。总时长 73.000 s＝2190 帧。

| 幕／视觉段 | 成片起止 s（时长） | 实际画面来源与后期处理 | 实际口播（与同句 SRT 逐字一致）｜时间 s |
|---|---|---|---|
| 01 开场标题卡 | 0.000–9.340（9.340） | 原创深蓝标题卡 `title.png`：EPRJ3 Doctor v0.4.2 × 嘉立创EDA专业版扩展 v0.3.5；痛点“AI 改板后没新报错，怎么确认没悄悄改坏？” | v01「开源工具EPRJ3 Doctor 0.4.2上新」0.750–4.583；v02「离线断言、物理断路检测，直达嘉立创EDA画布。」5.033–9.115 |
| 02 离线 CLI 实跑高分渲染 | 9.340–20.887（11.547） | 原创深色终端渲染 `term_phase0/1.png`。9.34–12.70 显示真实命令与“执行中”；12.70 起显示回归及 check 的真实 JSON 字段（见§2.1），底部 v0.4.2 E008 20→26网角标。非实屏录像，画面标题明示。 | v03「离线一条命令，无需联网或API Key。」9.565–12.403；v04「冻结基线直接拦住：J1偏移1.27毫米。」12.853–16.562；v05「焊盘网络被改、走线过细，导出标准JSON报告。」17.012–20.887 |
| 03 EDA 实屏：v0.3.5 导入回归、定位 J1 | 20.887–37.245（16.358） | `eda_full_take.mp4` 同一连续实拍。成片时间`t`对应原片`raw≈t−20.437 s`，本段用原片0.45–16.808s未剪接。展示真实菜单/检查当前PCB/v0.3.5面板；原生文件选择器出现时放大裁切真实原片并脱敏重写面包屑与仅文件名；解析后回到全屏实拍。导入 regression-report 后点 I01 定位；色标胶囊/2000%同步见§2.2。 | v06「回到嘉立创EDA专业版。」21.337–23.470；v07「打开v0.3.5扩展面板，导入离线JSON。」23.920–27.961；v08「点击J1的画布定位，编辑器选中J1，」28.411–32.078；v09「把视野拉到2000%居中；」32.528–34.620；v10「右侧属性栏实时回读一致。」35.070–37.245 |
| 04 EDA 连续实屏：E004 纯坐标与清除 | 37.245–48.436（11.191） | **仍是同一次 `eda_full_take.mp4` 的连续实拍**，成片时间无缝衔接原片16.808→27.999s，无变速/插帧。真实导入 check-report，点 E004-1；坐标提示、2000%、红色问题区域与 GND/走线可视化；随后真实点清除。隐私放大裁切同前。 | v11「走线或断路没有位号，扩展自动换算mil，」37.695–41.114；v12「缩放至精确坐标，一眼锁定问题铜线。」41.564–44.402；v13「纯视图操作，不改工程文件，一键清除标记。」44.852–48.436 |
| 05a 在线展台实录 | 48.436–53.294（4.858） | 本次真实 Chrome `booth_take.mp4` 的实屏**高光剪辑**：原片1.10–2.40s（声明式改版回归：切到破坏改版后 5/5→1/4，指标变1 PASS/4 FAIL/EXIT CODE 1，点击断言面板）；3.55–4.95s（真实 EMC 好板与 E008 断路场景，显示 E007检查8网/E008建模6网/2 POUR未建模）；5.22–7.378s（ESP32天气站板26网/11待核实界面并真实滚轮缩放画布）。裁切仅取真实像素并等比缩小，保留浏览器真实URL条，未展示本机路径；三段之间硬切压缩等待，标注为真实交互高光剪辑。 | v14「评委可直接打开免安装在线展台，体验全部场景。」48.886–52.844 |
| 05b 恢复后真实回归 PASS 高分渲染 | 53.294–57.725（4.431） | 原创终端渲染 `pass.png`：真实 `restored-regression-report.json` 字段，`overall_status="PASS", exit_code=0, 5/5`及五条PASS原因、FULL；标题栏标明恢复后复验与字段渲染。 | v15「修复改版后重新回归：五项断言全过，退出码零。」53.294–57.500 |
| 06 结尾卡 | 57.725–73.000（15.275） | 原创深蓝 `outro.png`：GitHub `naixi000777/eprj3-doctor`、在线展台URL；`v0.4.2`/`lceda-v0.3.5`；pip、Windows便携版、MCP、扩展包；MIT开源；显著边界条“未签名预发行 · 有限几何预检 · 不替代官方完整 DRC”；话题标签。底面无实拍。 | v16「代码、测试与实机证据已在GitHub开源。」57.950–61.327；v17「支持pip、Windows便携版、」61.777–64.283；v18「还有MCP服务和扩展包安装。」64.733–67.281；v19「确定性预检门禁，不替代官方完整DRC。」67.731–71.150 |

版式：1920×1080 深蓝底；实拍以等比 1722×936 嵌于左上安全区（x99,y10），底部留字幕区不遮 EDA 底部 HUD；字幕为微软雅黑粗体42px白字，半透明深蓝圆角底 `(7,21,37,238)`＋蓝描边 `(105,169,204,255)`，底缘y=1052；每条单行，19条均可读。原创标题/结尾/终端文字用系统微软雅黑、Cascadia Mono/Consolas（仅用于本身含字形的拉丁/数值 glyph；发现 phase0 中文 tofu 后已改中文字体并重渲，最终目检无缺字）。

## 4. 配音：真实 Fish Audio，无降级

- **实际引擎 Fish Audio HTTP `POST https://api.fish.audio/v1/tts`，全部 19 句真实合成，19/19 HTTP 200、audio/wav、PCM s16le／44,100 Hz／单声道**；未降级到本机中文TTS，未用 Edge，未借用旧配音。请求头 `model=s3-pro`；请求体 `reference_id=da3756ab2fb34af68072e1de3d80778c`、`format=wav`、`sample_rate=44100`、`language=zh-CN`、`normalize=true`、`prosody.speed=1.12`。
- 凭据仅在运行时由环境内存提供，不打印、不写日志/脚本/WAV/元数据/报告；使用后立即删除 runtime 临时文件，收尾确认不存在。`logs/fish_synthesis.json`只含引擎、模型、时长、字节数、WAV散列与HTTP状态，无凭据。
- 原始 19 句时长逐条实测（秒）：v01 3.833、v02 4.082、v03 2.838、v04 3.709、v05 3.875、v06 2.133、v07 4.041、v08 3.667、v09 2.092、v10 2.175、v11 3.419、v12 2.838、v13 3.584、v14 3.958、v15 4.206、v16 3.377、v17 2.506、v18 2.548、v19 3.419，合计 **62.300 s**。先逐句WAV解码/哈希/签名验证，再排时间轴；音频与视觉事件在成片中按上述实测段对齐。
- **纯人声母带**：逐句解码到48kHz单声道、RMS归一到0.125并限峰0.89、加12ms首尾防点击渐变，只放到唯一零数组人声轨；不添加BGM、环境床、音效、混响、第二人声；`loudnorm=I=-16.5:TP=-1.5:LRA=7` 后复制同一人声至左右声道，存48kHz/16bit stereo WAV；最终编码AAC-LC192kb/s。成品实测响度−13.7LUFS、真峰值−1.4dBFS（±3dB双声道因子与AAC微调后实测，未以母带参数代替成品实测）。
- 口播音画同步：v09在片32.528s开始“把视野拉到2000%居中”，原片约raw11.688开菜单、12.313选预设、12.5后HUD2000，对唱片32.528s→raw12.091–14.183，HUD已正确显示；v10 35.070–37.245对应raw14.633–16.808，右属性与选中J1保持到raw17.0清除，全部覆盖；v12 41.564–44.402对应raw21.127–23.965，E004点后raw22.15状态稳定；v13 44.852–48.436对应raw24.415–27.999，clear事件raw26.453位于末句后半，清洁状态保持至片切走；PASS幕v15期间真实结果渲染全程可见。

## 5. 隐私脱敏与画面 QA

- 实拍 EDA 正常段保留 UI 菜单、项目树（good-board/Board1）、面板、右侧属性、底部HUD；未包含任务栏/系统托盘/用户名标题栏。终端幕是相对目录隔离副本的字段渲染，不出现本地目录；URL条只显示公开GitHub Pages域名路径。 
- 原生文件选择器在两段真实打开时（原片帧190–225、546–588）成片做**放大裁切**到真实选择器并彻底脱敏：地址栏本地父目录面包屑替换为“已脱敏 · … > stage > reports”；左侧导航窗格个人文件夹名被覆盖为“导航窗格／已脱敏”；文件名输入框的绝对路径被覆盖，只由后期重新排字显示被选中的 basename `regression-report.json` 或 `check-report.json`。原始未脱敏录屏只留隔离工作目录不交付；终稿抽帧 `final_27_10.png`、`final_39_00.png`及放大裁切复核均无路径残余、无乱码/截断/重叠；遮罩纯色与后期字为合规隐私脱敏重写，不冒充原生字段。 
- 后期对真实画面唯三改动：①等比缩小/隐私放大裁切；②对话框脱敏重写；③底部胶囊语义高亮（见§2.2）与烧录字幕框；未改 CAD 内容，未生成假界面、假终端或假数字。
- **R2 最终抽帧证据（全部源自当前交付 MP4，SHA-256 `c507790e…104e232`）**：先用 `tools/qa_final_delivered.py` 删除旧的 `qa/frames/final_*.png`，再用 FFmpeg `select=eq(n,index)` 从仓库实际交付文件逐帧解码输出 **35 张** RGB PNG；独立 `ffprobe` 读取该交付文件全部2,190帧 PTS，记录每帧零基索引、PTS、与请求时间差（全部0.000 ms）、输出 PNG SHA-256；`logs/qa_audit.json` 的 `qa_frames` 逐条保存。以下 **15 张**由图像读取工具在重抽后逐张打开全尺寸实际核验（覆盖六幕＋封面，不把更早渲染的 PNG 充作终稿证据）：
  - `final_00_80.png`（PTS 0.800 s，索引24，PNG SHA-256 `f82293d3…00948`）标题卡：v0.4.2／专业版扩展 v0.3.5、痛点问句与副行完整；v01 字幕框完整，无截断或重叠。
  - `final_10_50.png`（PTS 10.500 s，索引315）终端执行态：真实命令两行与“# 执行中…”中文清晰无 tofu；v03 字幕完整，无重叠。
  - `final_18_00.png`（PTS 18.000 s，索引540）终端字段态：`FAIL`、`I01-J1-ANCHOR displacement_mm 1.27`、`I04-J1-VCC`、`I03-GND-WIDTH`、`E004 (520,760) mil`、E008 20→26 网统计角标全部完整；v05 字幕完整。
  - `final_33_80.png`（PTS 33.800 s，索引1014）EDA：真实 J1 选中、右侧“选中数量1／原点270mil、240mil”、底部 HUD **2000%**、青绿语义胶囊完整且不遮 HUD；v09 字幕完整。
  - `final_45_50.png`（PTS 45.500 s，索引1365）EDA：**仍为 E004 已定位**，底部左侧为琥珀色胶囊“E004-1 [GND] → (520,760) mil · 已缩放至坐标 · 2000%”；右侧为图层列表、无元件属性选中；v13 字幕完整。此前旧 QA 目录错放“已清除”帧的问题已消除。
  - `final_47_50.png`（PTS 47.500 s，索引1425）EDA：**已清除**，青色胶囊“已清除定位标记 · 纯视图操作，不改工程文件”；右侧属性/选中已清空、HUD 2000%仍在；v13 字幕完整。与45.500 s状态正确区分。
  - `final_50_10.png`（PTS 50.100 s，索引1503）真实 Chrome 展台：EMC 真板与 E008 断路场景、coverage披露与真实版图可见；v14 字幕完整，无本机路径。
  - `final_51_30.png`（PTS 51.300 s，索引1539）真实展台：ESP32 天气站板、26 网建模指标与多网 PCB 可见；v14 字幕完整。
  - `final_54_00.png`（PTS 54.000 s，索引1620）恢复后 PASS 字段渲染：`PASS`、`exit_code 0`、`5/5`、五条 PASS 与 coverage FULL 全部可见；v15 字幕完整无 tofu，不碰终端框。
  - `final_58_20.png`（PTS 58.200 s，索引1746）结尾卡，v16 字幕“代码、测试与实机证据已在GitHub开源。”：**赛事话题整行完整清晰**，位于边界条下方、字幕框上方；MIT、两版本徽标、GitHub/展台 URL 与边界条均完整，无重叠。
  - `final_60_00.png`（PTS 60.000 s，索引1800）仍在 v16：**话题标签全字符可见**，与字幕框有清晰间隙，边界条与字幕均完整。
  - `final_62_00.png`（PTS 62.000 s，索引1860）v17“支持pip、Windows便携版、”：**话题标签仍完整可见**，不被较窄的居中字幕框遮挡，无任何文字互压。
  - `final_65_00.png`（PTS 65.000 s，索引1950）v18“还有MCP服务和扩展包安装。”：**话题标签仍完整可见**，边界条/字幕分离清楚。
  - `final_68_00.png`（PTS 68.000 s，索引2040）v19“确定性预检门禁，不替代官方完整DRC。”：**话题标签完整未被遮挡**，全部文案无截断。
  - `final_70_50.png`（PTS 70.500 s，索引2115）v19 尾段：**话题标签完整**，与边界条、字幕框均有清楚间隙，无叠字、黑帧或乱码。
  - 交付封面 `docs/media/…-cover.png`（SHA-256 `e5652dcb…cbcac1c`）再次全尺寸图像读取目检：主标题、指定副标题、真实 J1 2000% 局部、左下“MIT开源·零依赖·实机核验”、底部边界条与赛事话题全部完整，无溢出、无路径/用户名/水印。
- 最终 QA 帧中未逐一重新目检的其余20张仅作为同批技术抽帧/备用证据保留，不列入上述人工签核清单；六个叙事幕与封面均由上述已看终稿帧覆盖。此前制作轮次曾发现并修正的缺字/脱敏/展台切点/封面重叠问题保留于历史记录，最终结论只依 R2 新帧与新成片。

### 5.1 独立复核问题的修正与程序化包围盒审计

1. **结尾卡话题标签被字幕框压住（已修复）**：独立复核在旧成片约58.2 s发现标签后半被烧录字幕底框遮住。旧版 `outro.png` 将 `#嘉立创EDA AI生态热身赛` 画在 y=916；Pillow 布局包围盒为 **[140,926,589,962)**，而字幕 RGBA 框实际 alpha 顶 y=959，确有纵向重叠。R2 将标签改为 **y=900**，重生成 `outro.png`（SHA-256 `acfa72bd45b48e236d44340e0e32aaae33d07c3fc6855d6640764b1b9453cd1e`），保留所有文案/边界条/字号/颜色，仅上移。新标签包围盒 **[140,910,589,946)**；边界条矩形底 y=889，到标签顶净21坐标单位（20行空白）；四句字幕 RGBA 框真实矩形：v16 `[526,959,1394,1051)`、v17 `[637,959,1283,1051)`、v18 `[636,959,1284,1051)`、v19 `[535,959,1384,1051)`，与标签底 y=946 均有 **13 px 净间隙**；标签与边界条、其它文字、四句字幕碰撞均为 **0**。随后重渲整片并替换交付 MP4；上述58.2/60/62/65/68/70.5六张新成片实抽帧逐张目检确认。
2. **程序化所有静态卡文字包围盒 vs 字幕框碰撞检查**：`tools/design_cards.py` 在真实绘制处记录 Pillow `ImageDraw.textbbox` 文字布局框（保守、半开区间 `[x0,y0,x1,y1)`），写 `logs/static_text_bboxes.json`；`tools/qa_static_collisions.py` 用 `render_video.py` 同一批 RGBA 字幕底框真实 alpha 包围盒逐个对活动字幕比较。结果写 **`logs/static_collision_audit.json`**：共 **191 次文字框×字幕框检查，碰撞 0**；其中 `title.png` 10 个文字框对 v01/v02、`term_phase0.png` 6 个对 v03、`term_phase1.png` 40 个对 v04/v05、`pass.png` 29 个对 v15、`outro.png` 14 个对 v16–v19；`cover.png` 17 个文字框全在画布内（封面无烧录字幕，作画布边界校验）。全部静态卡文字框在1920×1080画布内；outro 专项检查见上。
3. **QA 抽帧过期（已纠正）**：上一轮最终重渲后未重新从交付文件抽帧，旧 `qa/frames` 残留不同迭代的 PNG，而报告/`qa_audit`误写成最终成片实抽，这是 QA 证据落盘缺陷；成片本身的45.5s E004琥珀标注与47.5s已清除青色标注时序正确。R2 删除全部旧 `qa/frames/final_*.png`，实际交付替换后由 `tools/qa_final_delivered.py` 从**当前交付 MP4 本身**重新解码生成35张新帧；`logs/qa_audit.json` 记录被审 MP4 SHA-256 `c507790e…104e232`、解码帧号、真实 PTS、PNG 摘要及基于新帧的人工观察。修正/重做内容不靠时间戳推断，`qa_audit.json` 的 `visual_review` 与 `correction_history` 留痕。 

## 6. 强制 QA 与仓库门禁

工作目录账本（全部由 R2 交付 MP4 重新实测）：`logs/qa_audit.json`、`logs/ffprobe_final.json`、`logs/final_ebur128.txt`、`logs/final_volumedetect.txt`、`logs/final_decode.stderr.txt`、`logs/static_text_bboxes.json`、`logs/static_collision_audit.json`、`logs/final_deliverables.json`。实测汇总：

- A 全流解码：退出码 **0**、stderr **0 B**。
- B ffprobe：1920×1080、30/1、yuv420p、H.264 High L4.1、BT.709；视频/音频/容器时长均73.000000s、差0.000s；AAC-LC48k stereo；faststart moov@32早于mdat；关键帧73个每30帧一枚，最大间隔30≤60。
- C 响度：I **−13.7 LUFS**在−14.0～−13.0；真峰值 **−1.4 dBFS**≤−1.0。
- D 抽帧/封面：从最终交付 MP4 重抽 **35 张**；其中 **15 张**逐张全尺寸图像读取目检＋交付封面全尺寸目检，覆盖全六幕；v16–v19 六张新终稿帧确认话题标签完整无遮挡。终稿抽帧无黑帧、截断、叠字、缺字、任务栏、用户名、本地路径或key；封面 RGB1920×1080。全部帧的零基帧号、真实 PTS、PNG SHA-256、解码命令和人工观察已入 `logs/qa_audit.json`。
- E 仓库三验证：见文末“最终落盘与验证回执”（落盘后实际运行并记录）。

## 7. 已知限制

1. 核心与扩展均为**unsigned prerelease**；未声称签名、稳定正式版、扩展广场上架或其它EDA版本兼容。实机仅本机Windows＋V4.1.123.e61f456f。 
2. E008为保守有限几何子图，旋转焊盘/内层铜皮支持不等同完整铜皮/任意几何/热/EMC或制造签核；天气站20→26网是版本统计，不是本片good-board的输出结论；Doctor不替代官方完整DRC、仿真、制造签核。 
3. 终端幕是实跑JSON字段的高分排版，不是屏幕实录；数值/状态/原因来自真实v0.4.2运行，但排版隐藏了默认check报告中的绝对路径与无关字段，不能当作原始stdout逐字节副本。 
4. EDA实拍在单次连续原片完成，HUD读数需用内置2000%预设同步属本次界面显示实际行为，已如实披露；后期绿色等胶囊为标注，原生确认文本保持原色。在线展台段为真实录屏的透明高光剪辑，三段之间跳切压缩等待，不是全流程无剪接实时录像；断言点击等动作在保留段真实可见。 
5. 旁白纯Fish人声；WAV/MIDI等指标按成片实测。发布文案未声称已上传B站/OSHWHub；若后续上传，另行记录平台链接与发布凭证。

## 8. 可重生成与交付

独立制作目录脚本：`tools/tts_generate_fish.py`（Fish合成、脱敏账本）；`tools/plan_and_mix.py`（真实时长时间轴、SRT、纯人声母带）；`tools/design_cards.py`（标题/结尾/终端字段渲染/封面，并记录全部文字绘制包围盒）；`tools/capture_eda.py`、`tools/capture_booth.py`（本次实录驱动与事件日志）；`tools/render_video.py`（合成、字幕、隐私重写、语义标注）；`tools/qa_static_collisions.py`（文字框×字幕框碰撞）；`tools/qa_final_delivered.py`（从实际交付 MP4 重抽35帧并重测全技术指标，写 `logs/qa_audit.json`）。交付只含 `docs/media/` 下五个新文件；原始视频/临时凭据不交付、凭据已清除。

## 9. 最终落盘与验证回执

仅将上述五个交付物复制到仓库 `docs/media/` 后，在仓库根目录实际运行并保存原始 stdout/stderr 于工作目录 `logs/`：

| 门禁 | 命令 | 实测结果 |
|---|---|---|
| 许可与来源 provenance | `python -X utf8 scripts/verify_provenance.py --all-tree` | **exit 0**；`[PROVENANCE] files_scanned=1714 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`；`[PROVENANCE] RESULT: PASS violations=0` |
| 证据完整性 | `python -X utf8 scripts/verify_evidence.py` | **exit 0**；`evidence integrity OK (239 files; compat matrix coverage/rows verified; reconciliation OK)` |
| 既有公开视频记录与文档回归 | `python -X utf8 -m unittest tests.test_public_videos tests.test_v021_docs -v` | **exit 0**；**Ran 16 tests … OK**（全部16项通过；旧两个公开发布记录、链接、证据隐私与版本事实保持不变） |

最终落盘只读检查：五个指定文件名均在 `docs/media/`；原有旧视频、旧字幕、旧封面及旧制作报告哈希未变；旧 `evidence/` 及 `tests/fixtures/` 未改；未创建 commit/push。交付包不包含原始录屏、原始 WAV、临时凭据或工作脚本；工作目录账本 `logs/final_deliverables.json` 记录五件最终字节数与SHA-256，`logs/repo_gate_results.json` 记录三项门禁退出码与耗时。 

### 9.1 R2 修正后最终复验（取代上一轮旧成片回执）

- 被审与交付对象均为修正后的 `docs/media/EPRJ3-Doctor-v0.4.2-Closed-Loop.mp4`：**16,029,990 B，SHA-256 `c507790ec4e1a56d873087d4d05c5a83e071fb1982eb8671dd575049b104e232`**；旧版 `bd4a6d8c…` 已由本版替换，不再作为交付或 QA 对象。SRT、封面哈希保持不变。
- R2 重跑 `qa_final_delivered.py`（从交付文件解码）：全流解码 rc0/stderr0；视频码率 **1,582,435 b/s**；视频/音频/容器时长均73.000000 s；音频AAC-LC48k双声道165,259 b/s（逐帧读出3,422个AAC帧，容器头`nb_frames=3,423`）；`ebur128` **I −13.7 LUFS、LRA 2.1 LU、真峰值 −1.4 dBFS**；`volumedetect` mean −17.2 dB/max −1.4 dB；关键帧73个、全部间隔30帧；MP4原子 `ftyp(0)→moov(32)→free(81814)→mdat(81822)`；SRT 19条/最长24字符/间隔全0.45 s；成片解码逐句RMS −15.92～−13.14 dBFS，18个句间窗峰值全0.0。日志 `logs/qa_audit.json`、`logs/ffprobe_final.json`、`logs/final_ebur128.txt`、`logs/final_volumedetect.txt`、`logs/final_decode.stderr.txt` 均为R2新值。
- R2 重新实际抽取的 `qa/frames/final_*.png` 共 **35 张**、全部新解码自上述交付哈希；人工读取工具最终签核 **15 张成片帧＋封面**。指定复验：`final_45_50.png`（PTS45.500 s，索引1365，PNG SHA-256 `883cd93b415f4fde6e5001e2d8be511b7dea92644d1960b7a3827a764a33c13c`）为琥珀色 E004-1 已定位；`final_47_50.png`（PTS47.500 s，索引1425，PNG SHA-256 `bfe118a866a14bb9a19010fa4293a20f538b886da7d3e5deee0e7a95664c1d12`）为青色已清除、右侧属性/选中清空。六张结尾终稿帧 `final_58_20.png`（PTS58.200s）、`final_60_00.png`（60.000s）、`final_62_00.png`（62.000s）、`final_65_00.png`（65.000s）、`final_68_00.png`（68.000s）、`final_70_50.png`（70.500s）逐张目检话题标签整行完整、无遮挡；各自PNG SHA-256逐条见 `logs/qa_audit.json.qa_frames` 与 `visual_review`。
- R2 在最终报告落盘后重新执行并保存三项门禁：`verify_provenance --all-tree` **exit0，files_scanned=1714，unresolved=0，PASS violations=0**；`verify_evidence` **exit0，evidence integrity OK（239 files）**；`unittest tests.test_public_videos tests.test_v021_docs -v` **exit0，16 tests OK**。`logs/final_deliverables.json` 与 `logs/repo_gate_results.json` 已按最终五件重写；仓库 `git status --short --branch` 仅五个 `docs/media/` 新增交付物。

### 9.2 R3 文字勘误（仅报告）

独立复核指出 §9.1 原将视频流码率的百位数字误写（该误值不是实测结果）；已按 `ffprobe_final.json` 的实际 `bit_rate=1582435` 更正为 **1,582,435 b/s**，与 §1 和最终交付说明一致。另将 AAC 帧口径写清：`stream.nb_read_frames=3,422`（逐帧读出），容器头 `stream.nb_frames=3,423`，二者为不同字段，不矛盾。此次仅修改 Markdown，交付 MP4（SHA-256 `c507790e…104e232`）、SRT、封面、简介、QA 帧、技术日志与测量值均未变，无需也不应重渲或重抽。
