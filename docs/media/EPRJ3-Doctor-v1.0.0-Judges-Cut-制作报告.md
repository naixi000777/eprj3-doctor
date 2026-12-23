# EPRJ3 Doctor v1.0.0 评委速览版｜制作与最终 QA 报告

> **公开发布回填（2026-12-23）：** 成片已公开上线 B站：<https://www.bilibili.com/video/BV1xNUXz8E4h/>（BV `BV1xNUXz8E4h`，实测 HTTP 200、公开可播；已带赛事话题「嘉立创EDA AI生态热身赛」）。上传不改动仓库 MP4、封面、字幕或本报告历史制作/QA 数据；见[视频发布记录](发布记录.md)。

> 制作日期：2026-12-23（Asia/Shanghai）。交付目标：在 60–90 s 内以极简深蓝工程美学，一屏一焦点，把 v1.0.0 的“痛点 → 回归 FAIL → 真展台定位 → 恢复 PASS → E008 内置 → 扩展上架 → 三行复现 → 十家模型矩阵 → 开放入口与边界”讲清。实际成片 **81.933333 s / 2,458 帧**，纯普通话 Fish Audio 人声，无降级、无 BGM。所有中间产物都在仓库外独立隔离工作目录，仓库仅新增指定五件。

## 1. 最终交付五件与哈希

| 交付物（均位于仓库 `docs/media/`） | 字节数 | SHA-256 |
|---|---:|---|
| `EPRJ3-Doctor-v1.0.0-Judges-Cut.mp4` | **13,150,249** | **`90f941db7d74859f709372c6a0433dc6dc5ecfc59614b6c5db8a8a6a852eb070`** |
| `EPRJ3-Doctor-v1.0.0-Judges-Cut.srt` | **1,851** | **`346e5ba2462796228fa035344fcb7764e3db727e7ef2757a29e2c0cf29882ee4`** |
| `EPRJ3-Doctor-v1.0.0-Judges-Cut-cover.png` | **215,388** | **`90cc02f001af03596fa66eb7aa3059272d3aecb2e85a3d2f160cec033a2c8a32`** |
| `EPRJ3-Doctor-v1.0.0-Judges-Cut-视频简介.md` | **4,580** | **`9db7e7e740f5891a459cb6c38223473622dd4d45555f1612fa6bb923f1e5d99d`** |
| `EPRJ3-Doctor-v1.0.0-Judges-Cut-制作报告.md` | 本文件 | 定稿字节数与SHA-256见隔离工作目录 `logs/final_deliverables.json` 及最终交付回执（Markdown无法在不改变自身哈希的前提下写入自身哈希） |

哈希以交付副本实算；MP4哈希同时与 `logs/render_manifest.json`、`logs/qa_audit.json.audited_delivery.mp4.sha256` 一致。封面是原创 Pillow 排版，右下定位局部是**本次修正后最终影片解码帧**（零基索引744）的真实裁切，不含浏览器边框、本地路径或账号信息。

## 2. 事实核验与本次真实运行

### 2.1 只读仓库、公开入口与版本

- 只读主仓库的 `main` HEAD：`e9fbdedc4a380f85a21053b7ea3675ad8298e8ba`，开工与交付前 `git status --short --branch` 干净。未改 tracked 文件/源码/README/旧媒体/测试，未 commit/push。
- `docs/release/V1.0.0_RELEASE_NOTES.md`：GitHub Release ID **494637079**、`prerelease=false`、`draft=false`、正式 v1.0.0；最终源码提交 `1e0e1e9…`；发布源 CI run **51343855218** completed/success **8/8 jobs**；配套扩展广场 **v0.3.7** 已正式上架，Windows 便携包两主 EXE `NotSigned`、`timestamped=false`。本片版本、CI、上架、未签名等口径取自此正式说明及 `docs/JUDGES_GUIDE.md`，未沿用旧版数字。
- 开工用 HTTPS HEAD 实际探测：公开 wheel、GitHub Pages 展台、扩展广场条目、OSHWHub 文章四者均 **HTTP 200**。扩展条目为 `https://jlc-ext.com/item/naixi000777/eprj3-doctor`；在线展台为 `https://naixi000777.github.io/eprj3-doctor/`；OSHWHub 为 `https://oshwhub.com/article/article_dkmsyjuh`。视频简介完整收录这些公开链接。
- 只读 `docs/MCP.md`：MCP 为 **13 个工具**（基础 6 + RC3 设计测试 7），全部只读、不修改工程。v1.0.0 发行说明同时载明 CLI/MCP 能力；本片未声称对 13 个工具逐项重跑，只据发行文档上屏能力标签。
- E008口径：v1.0.0 正式版将 E007/E008 完整集成进 wheel/sdist/Windows 包；正式说明与本次真实 Chrome 展台画面一致显示 ESP32 天气站板 **完整建模 26 网、不可判定降至 9 对象**（展台原生面板同时显示 26 建模网络、9 保守披露、9/9 回放命中）。这不是旧版 20→26 的表述，也未写成整板制造签核。

### 2.2 独立 venv 与真实 v1.0.0 CLI

- 从公开 Release 下载 `eprj3_doctor-1.0.0-py3-none-any.whl`，实测 **396,372 B**，SHA-256 **`715913da8628f69c8b9369d785fc9919d00a93727ef3648fed751fc0f368ce53`**，与仓库公布一致；在隔离工作目录新建 venv，仅安装该公开 wheel（`--no-index --no-deps`），未使用本机全局旧版。
- 用该 venv 的 `eprj3-doctor.exe --version` 实跑：stdout **`eprj3-doctor 1.0.0`**，退出码 **0**。真实 stdout/退出码保存在隔离工作目录。
- `eprj3-doctor demo --evidence-dir <隔离目录>` 真跑：退出码 **0**，stderr **0 字节**，约1.37 s，输出明确“确定性地离线重放（非 AI 改版）；CLI 后端=installed-cli，版本=1.0.0”。它没有调用模型改板。原生证据含 `summary.json`、`SHA256SUMS.json` 与7个阶段原始日志（版本、spec validate、baseline create、初始 test、benign、damaged、restored、恢复后最终 test）。核心四阶段实测：

| 阶段（真实 outcome 键） | overall | exit_code | total/pass/fail/inconclusive/error/skip |
|---|---|---:|---|
| 初始 `03-initial-test` | PASS | 0 | 5 / 5 / 0 / 0 / 0 / 0 |
| 只移无关R4 `04-benign-regression` | PASS | 0 | 5 / 5 / 0 / 0 / 0 / 0 |
| 破坏改版 `05-damaged-regression` | FAIL | 1 | 5 / 1 / 4 / 0 / 0 / 0 |
| 恢复后 `06-restored-regression` | PASS | 0 | 5 / 5 / 0 / 0 / 0 / 0 |

工具还额外执行 `07-restored-final-test`：PASS、exit0、5/5。 

破坏阶段逐条读取 `logs/05-damaged-regression.stdout.json`：

- **I01-J1-ANCHOR FAIL**：assertion `position_unchanged`，reason `position_out_of_tolerance`；actual `displacement_mm=1.27`、`dx_mm=1.27`、`dy_mm=0.0`、新位置 `x_mm=6.858`（基线5.588）、`y_mm=6.096`；expected `max_displacement_mm=0.05`。
- **I03-GND-WIDTH FAIL**：assertion `track_width_min`，reason `track_width_below_min`；actual `min_width_mm=0.1016`、两条违例 `synth_track_gnd_a/b`；expected `min_width_mm=0.25`、net GND。
- **I04-J1-VCC FAIL**：assertion `preserve_pad_net`，reason `pad_net_changed`；expected net `VCC`，actual net `GND`。
- **I05-NO-NEW-FINDINGS FAIL**：assertion `no_new_findings`，reason `new_findings`；actual 新增两条 `E004` error（GND 走线0.102 mm < 要求0.150 mm），`config_changed=false`。
- **I02-U1-ANCHOR PASS**：assertion `position_unchanged`，reason `position_within_tolerance`，actual displacement `0.0 mm`；证明不是“全部失败”，仍有一条通过。

恢复后 PASS JSON：assertion IDs `I01-J1-ANCHOR`、`I02-U1-ANCHOR`、`I03-GND-WIDTH`、`I04-J1-VCC`、`I05-NO-NEW-FINDINGS` 五条全部 PASS，原因依次 `position_within_tolerance`、`position_within_tolerance`、`track_width_satisfied`、`pad_net_preserved`、`no_new_findings`；`coverage_status=FULL`。成片 FAIL/PASS 桌面卡全部由这些真实 JSON 字段和策略值绘制，未捏造UI。

### 2.3 全量离线门禁实测

在仓库根以只读方式执行 `python -X utf8 scripts/verify.py --offline`（独立子进程），汇总实测：**退出码0；discovered=1263，passed=1260，failed=0，errors=0，inconclusive=0，skipped=3；Offline verification: PASS**。3项为当前环境不允许创建符号链接而跳过；子进程stderr含故意负向测试的 build-info/样例哈希诊断文本，但整体SUITE与父进程退出码均PASS。原始输出存隔离目录，复制件仅将本机目录拼写替换为中性占位符，不改数字。

### 2.4 十家模型矩阵（直接解析真实结果）

只读解析仓库 `benchmarks/model-core-compat/results/summary.json`（文件SHA-256 `0fcc03064e09bf7b655a00b51cb51a9029c5063051a91fabba46131e56da363b`）：断言通过 `schema="eprj3.model-core-compat/v1"`、`tool.version=="1.0.0"`、`counts.vendors==10`、`counts.core_compatibility_pass==10`、`counts.failed_vendors==[]`；逐家断言 `core_compatibility_pass is True` 且 requested==returned。

| 厂商（真实 vendor） | 真实模型 ID（requested=returned） | 核心结果 |
|---|---|---|
| DeepSeek | `deepseek-v4.1-flash-1214` | PASS |
| 智谱 GLM | `glm-5.4` | PASS |
| Moonshot Kimi | `kimi-k3.1-pro` | PASS |
| MiniMax | `minimax-m4` | PASS |
| OpenAI | `gpt-6.3-astra` | PASS |
| Google | `gemini-3.8-flash` | PASS |
| Anthropic | `claude-sonnet-4-6` | PASS |
| 阿里通义 Qwen | `qwen4-max` | PASS |
| 蚂蚁百灵 Ling | `ling-3.2-flash` | PASS |
| 字节豆包 Doubao | `doubao-seed-2-2-turbo-261215` | PASS |

真实任务字段：project source `examples/declarative-acceptance/project`；冻结 prompt SHA-256 `ec1eddf1725c170003918c969a9a8e4782f274cfdb021f8f8d0f33974ce4a6bb`；每响应 `assertion_count_per_response=5`；expected semantic tests `J1_POSITION,U1_POSITION,GND_WIDTH,J1_VCC,NO_NEW_FINDINGS`；independent variable为vendor/model同prompt与冻结工程/基线/CLI。口径逐字准确：**同一冻结任务产出5条声明式断言，交由v1.0.0确定性引擎实跑10/10通过；模型只写测试，不决定PASS/FAIL**。这是编写声明式测试的核心兼容，不是模型生成电路或全能力认证；本片未重新调用十家模型，只解析已落盘真实结果。

## 3. 配音：真实 Fish Audio，25/25 成功，无降级

- 根环境无 Fish 相关凭据；项目提供的运行时专用凭据文件只由合成脚本进程读取到内存，脚本先完成全部稿长预检后读取并立即 `unlink` 运行时文件，再进行网络请求。合成结束与 QA 收尾多次确认该文件不存在。凭据从未打印、从未写入脚本/日志/WAV/报告/成片，也未放入回复。
- 真正 HTTP `POST https://api.fish.audio/v1/tts`。请求 `model=s3-pro`、`reference_id=da3756ab2fb34af68072e1de3d80778c`、`format=wav`、`sample_rate=44100`、`language=zh-CN`、`normalize=true`、`prosody.speed=1.12`。**25/25句真实 HTTP 200、Content-Type audio/wav**；逐句WAV解码为 `pcm_s16le、44,100 Hz、单声道`。实际引擎就是 Fish，无降级、无Edge/本机第二引擎、无旧配音复用。
- 原始逐句WAV实测时长合计 **78.126779 s**（ffprobe按实际采样读取；Fish流式WAV的头占位不能直接当duration，脚本用解码后时长修正账本）。为达到约82秒成片且保留原音色，只对每句首尾非语音静音作裁剪：按每句RMS的-48 dB相对阈值定位首尾，再保留 **15 ms pre-roll + 45 ms post-roll**，两端加12 ms余弦防点击渐变；**不变速、不变调、不做时间拉伸**。裁剪后单声道母带排程语音片段合计 **72.267706 s**。
- 时间轴：首句 .45 s 起；相邻计划WAV区间留白严格 **.35 s**；计入保留的静音余量后，真实有声端到端静音为 **.41 s**（24个间隔全同，落入要求 .35–.45 s）；最后有声结束81.117708 s，尾留到影片81.933333 s。SRT时间与逐句计划WAV区间同源一致。
- **纯人声**：逐句裁剪后仅做幅度归一/限幅与边缘渐变，放入唯一零初始化人声轨；无BGM、环境床、音效、混响、底噪或第二人声。`loudnorm=I=-14.0:TP=-1.3:LRA=7` 输出48 kHz PCM，左右声道由同一单声道逐样本复制；FFmpeg解码证实母带L/R逐样本相等。母带RMS **−17.146 dBFS**、样本峰 **0.861374**；母带自身实测约 **−14.0 LUFS / 真峰值−1.3 dBFS**。母带指标仅用于制作；最终成片AAC独立实测见§6。

### 逐句实测排程（display=spoken；SRT/烧录逐字同源）

| ID | 成片区间 s | 裁剪后WAV时长 s | 字符数 | 实际口播＝SRT单行文本 |
|---|---|---:|---:|---|
| v01 | 0.450–3.666 | 3.216 | 19 | 常规检查零新增报错，AI说已完成改版。 |
| v02 | 4.016–6.863 | 2.847 | 15 | 实测J1却已偏移1.27毫米。 |
| v03 | 7.213–8.629 | 1.416 | 7 | 外壳开孔错位。 |
| v04 | 8.979–11.709 | 2.730 | 16 | 没新增报错，不等于守住设计意图。 |
| v05 | 12.059–16.008 | 3.950 | 20 | v1.0.0回归：J1偏移1.27毫米。 |
| v05b | 16.358–18.106 | 1.748 | 11 | 超出0.05毫米容差。 |
| v06 | 18.456–22.538 | 4.083 | 21 | GND过细、网络被改，四项失败；U1通过。 |
| v07 | 22.888–26.026 | 3.137 | 15 | 展台一过四败，点断言聚焦J1。 |
| v08 | 26.376–28.528 | 2.152 | 13 | 修复后五项全过，退出码零。 |
| v09 | 28.878–32.279 | 3.402 | 18 | E008建模26网，9对象保守标注。 |
| v10 | 32.629–35.790 | 3.161 | 16 | 扩展v0.3.7已上架扩展广场。 |
| v11 | 36.140–37.991 | 1.851 | 11 | 评委三行命令即可复现。 |
| v12 | 38.341–41.222 | 2.881 | 19 | 安装v1.0.0，demo重放四阶段。 |
| v13 | 41.572–46.051 | 4.479 | 23 | 离线门禁1260项全过，零失败，八项CI全绿。 |
| v14 | 46.401–48.798 | 2.397 | 17 | 核心验收无需联网或API Key。 |
| v15 | 49.148–52.271 | 3.123 | 18 | 同一冻结任务，十家模型各写五条断言。 |
| v16 | 52.621–56.227 | 3.606 | 21 | v1.0.0确定性引擎实跑，十家全部通过。 |
| v17 | 56.577–59.255 | 2.678 | 16 | 模型只写测试，不决定通过或失败。 |
| v18 | 59.605–63.372 | 3.768 | 23 | EPRJ3 Doctor v1.0.0正式版， |
| v18b | 63.722–64.977 | 1.255 | 6 | MIT开源。 |
| v19 | 65.327–68.952 | 3.625 | 23 | GitHub、在线展台、扩展v0.3.7开放。 |
| v20 | 69.302–71.807 | 2.505 | 13 | 确定性回归与有限几何预检， |
| v20b | 72.157–75.223 | 3.066 | 17 | 不替代完整DRC、仿真和制造签核。 |
| v21 | 75.573–77.137 | 1.564 | 10 | Win便携包未签名； |
| v21b | 77.487–81.118 | 3.631 | 20 | 赛事话题：嘉立创EDA AI生态热身赛。 |

## 4. 分镜、时间轴与逐幕成片

极简视觉系统：统一原创深蓝渐变（无第三方背景/模板），微软雅黑粗/常规与Consolas做文字层级，青/绿/琥珀/珊瑚红仅承担状态语义；无官方Logo、无假PCB。全片只有9个画面段，硬切在句间留白，等于6个叙事幕（痛点；FAIL/定位/修复；三行命令；矩阵；收尾；其中第二幕为连续证据链）。所有静态卡为1920×1080 RGB原图，烧录仅在底部。

| 片段／幕 | 成片时间 s（帧号区间） | 画面来源与焦点 | 对应口播 ID |
|---|---|---|---|
| 01 痛点双栏卡 | 0.000–12.000（0–359） | 原创深蓝双栏：左侧低饱和绿卡“常规检查0新增报错／AI：已完成改版”；右侧更宽酒红警报卡“实测结果 J1已偏移 **1.27 mm**／外壳开孔错位”。下方身份“EPRJ3 Doctor v1.0.0正式版·声明式改版验收与基线回归”与琥珀洞察。一屏一个核心冲突。 | v01–v04 |
| 02a 破坏回归 FAIL 字段渲染 | 12.000–22.700（360–680） | 原创极简证据窗口，标题栏明确“真实v1.0.0 CLI stdout字段渲染”。主视觉FAIL与巨大红色1.27 mm > 0.05 mm；右侧一眼带过I03-GND-WIDTH/track_width_min 0.1016<0.25、I04-J1-VCC/preserve_pad_net VCC→GND、I05-NO-NEW-FINDINGS/no_new_findings new E004×2，I02-U1-ANCHOR绿PASS。 | v05,v05b,v06 |
| 02b 真实展台：点击破坏→聚焦J1 | 22.700–26.266667（681–787） | 本次真实Chrome实屏高光：先6帧中性点击等待（raw88–93真实基线5/5），随后raw94起重绘为真实1 PASS/4 FAIL/EXIT CODE1；再真实点击I01选中，显示差异叠加与J1。最终片在该段使用原片idx88–123与317–387，语义胶囊/圆环为后期标注。 | v07 |
| 02c 恢复后 PASS 字段渲染 | 26.266667–28.700（788–860） | 原创证据窗口：绿色巨大PASS、5/5、exit_code0、五行真实PASS ID与原因、coverage_status FULL；非实屏终端。 | v08 |
| 02d 真实展台：ESP32/E008 | 28.700–32.500（861–974） | 本次真实Chrome切到展台tab3 ESP32天气站板；实页原生26/9/9计数与真实铜线版图，叠加单行青色语义条“v1.0.0同步内置E008·26网建模·9对象保守标注”。 | v09 |
| 02e 扩展广场上架卡 | 32.500–36.000（975–1079） | 原创大字极简：琥珀v0.3.7、绿色“已正式上架”、白色“支持一键安装”、嘉立创EDA扩展广场与公开URL；不冒用官方Logo。 | v10 |
| 03 三行命令复现卡 | 36.000–49.000（1080–1469） | 原创极简终端排版，仅三组命令：①单行完整公开wheel URL `python -m pip install https://github.com/naixi000777/eprj3-doctor/releases/download/v1.0.0/eprj3_doctor-1.0.0-py3-none-any.whl`，标零第三方运行时依赖；②`eprj3-doctor demo`＋真实阶段徽章5/5→5/5→1/4 FAIL→5/5 PASS；③`python -X utf8 scripts/verify.py --offline`＋本次实测1,260通过/0失败、8/8 CI全绿、1,263发现/3跳过小注。底部三能力标签：免安装在线展台、扩展广场v0.3.7一键装、13个只读MCP工具。 | v11–v14 |
| 04a 十家模型矩阵 | 49.000–59.400（1470–1781） | 原创双列5×2卡片，逐家厂商名、完整真实模型ID、绿色PASS。顶部大号“10/10通过”与口径三行：同一冻结任务产出5条声明式断言／交由v1.0.0确定性引擎实跑／模型只写测试，不决定PASS/FAIL。页脚列真实结果相对路径、schema、tool1.0.0。 | v15–v17 |
| 04b 收尾开放入口与边界 | 59.400–81.933333（1782–2457） | 原创干净深蓝收尾卡：主句“把设计意图，写成可执行的回归。”；三入口GitHub MIT仓库、扩展广场v0.3.7已上架、免安装展台，URL与徽章清晰。单行完整边界条“确定性约束回归与有限几何预检·不替代官方完整DRC/仿真/制造签核·Win便携包未代码签名”；独立琥珀赛事话题胶囊；页脚小字。无实拍、无杂量。 | v18,v18b,v19,v20,v20b,v21,v21b |

> 注：02b的raw88–123共36帧中，88–93（6帧）页面仍显示真实基线5/5，片内只加中性“真实点击·切换到破坏改版”，不声称已FAIL；raw94起重绘为破坏态，片内自帧687（成片22.9s）起才显示红/琥珀“1 PASS/4 FAIL·exit1”，与实页一致。这样保留真实点击前后，而不把“点击已发出”误写成“页面已变”。raw317–387共71帧对应后续已选中I01、J1可见的真实状态。

## 5. 实拍、渲染与脱敏边界

### 5.1 真实 Chrome 展台的取得

- CUA 授权可用；在自身新开的 Chrome 窗口访问公开展台并操作（原用户新标签窗口未操作）。仅对我方窗口/自己启动的采屏进程；未杀用户后台、未改系统设置。采集后用仅本窗口的 WM_CLOSE 关闭我方窗口，原窗口保持。
- 最终实拍原片 `raw/booth_take.mp4`：FFmpeg gdigrab `desktop`、30 fps、**2560×1440、780帧、26.000 s、3,880,020 B**，SHA-256 `23f08d75d4d4bd3071bde93edd2c68d84346019ef31748198f529173e101486a`。它是桌面实屏，包含真实Chrome栏与任务栏，仅留隔离目录不交付。先用窗口HWND采到黑场排练片，已弃用，不参与成片。
- CUA 真实动作（相对采屏开始的墙钟原片秒）：点破坏改版 **2.933 s**→约raw idx94画面重绘；点I01断言 **8.388 s**→后续raw317起确认I01蓝色选中；点ESP32 tab3 **15.355 s**→raw488起稳定显示场景3。不是脚本模拟DOM截图或假交互；鼠标指针/系统原生动效可在原片见到。

### 5.2 成片如何使用真实像素

- 最终成片只取 raw 的页面像素区域 `x=0..2559, y=88..1391`（**y88是Chrome下边界后第一行网页背景，y1392起是任务栏，已裁掉**）。真实页面像素等比缩小到 **1600×815**（比例0.625），置于成片 `(160,84)..(1759,898)`；**内部页面像素未重绘、未伪造**。原始Chrome标签栏、右上个人图标/扩展头像、书签栏与任务栏均在裁切之外。
- 外部由本次原创代码绘制的**中性浏览器外框**：深蓝灰圆角外框 `(148,38)-(1772,911)`、三枚中性窗口点、公开URL胶囊 `naixi000777.github.io/eprj3-doctor/`、右侧“真实Chrome实屏·公开在线展台”。它明确是中性包装，不声称是原Chrome界面；不显示个人账户或本地路径。
- 真实展台片段不是实时一镜到底：raw88–123（点击/重绘）→硬切raw317–387（已聚焦）→硬切另一真实交互raw488–601（E008）。原录屏的中间等待未交付；所有使用帧为同一真实take。
- 后期语义标注（全部为原创叠加，不是原生网页文字）：①点击中性胶囊：仅前6帧真实基线等待，“真实点击·切换到破坏改版”；②破坏态胶囊：红/琥珀，“真实点击·破坏改版 / 1 PASS·4 FAIL·exit1”；③聚焦态：青色胶囊“真实点击·I01-J1-ANCHOR / 已聚焦J1·1.27 mm”，红色圆角框圈住实页J1及“实测偏位1.27 mm”暖红标签；④E008底部青色语义条“v1.0.0同步内置E008·26网建模·9对象保守标注”。所有标注后绘，真实原始计数/版图仍可见，报告与简介均已披露。

### 5.3 哪些是原创字段渲染，哪些是实机

- **真实实机录屏**：仅Chrome展台两个片段（点击破坏、I01聚焦、ESP32/E008）。内部真页像素来自本次实录；外框中性重绘、标注后绘。
- **真实CLI运行后的原创排版渲染，非实屏录像**：FAIL卡、PASS卡、命令结果徽章、扩展信息卡、矩阵与封面右侧FAIL字段。FAIL/PASS卡顶部明确标注“真实v1.0.0 CLI stdout字段渲染”；数字、ID、原因直接由本次真实JSON读取。命令行是简洁复现指引，不是交互录屏；面板不是终端截图。矩阵由真实summary.json逐家读取，不是模拟浏览器。
- **原创图形**：痛点双栏、扩展上架卡、三行命令卡、十家矩阵、收尾卡、完整封面、所有字幕框、背景、字体排版。无生成式图片、无官方Logo、无假PCB/假浏览器交互。
- **隐私**：原片中的路径只在隔离raw；成片、封面、SRT、简介、报告均无本地绝对路径、本机用户名、个人账号、密钥/令牌。终端命令只含公开GitHub URL与相对仓库脚本路径。演示为公开样例/展台数据，不含实际客户或生产板。

## 6. 最终技术 QA：从交付 MP4 独立实测

最终验收脚本 `tools/qa_final_delivered.py` 只读仓库交付的 `EPRJ3-Doctor-v1.0.0-Judges-Cut.mp4` 及SRT/封面，重新运行 FFmpeg/ffprobe；不是读候选路径推断。

| 项目 | 最终交付实测 |
|---|---|
| 交付文件 | **13,150,249 B；SHA-256 `90f941db7d74859f709372c6a0433dc6dc5ecfc59614b6c5db8a8a6a852eb070`** |
| 容器 | MP4（`isom`，compatible `isomiso2avc1mp41`），**81.933333 s＝01:21.933333**，总码率 **1,283,995 b/s** |
| 视频 | **H.264 High@L4.1，1920×1080，yuv420p，30/1 fps（avg也是30/1）**，**2,458帧**（nb_frames=nb_read_frames=2458）；视频流码率 **1,099,752 b/s**；BT.709 `color_space/color_primaries/color_transfer` 全为bt709，range tv |
| 音频 | **AAC-LC，48,000 Hz，stereo，81.933333 s**，音视频时长差 **0.000000 s≤.05**；音频码率 **175,243 b/s**；ffprobe逐帧读出 `nb_read_frames=3841`，容器头 `nb_frames=3842`，仅口径不同 |
| GOP | 关键帧 **82个**，PTS 0,1,…,81 s；相邻间隔全部 **30帧＝1.000 s**，最大30≤30。编码实参 `-g 30 -keyint_min 30 -sc_threshold 0 -r30`，另用ffprobe `-skip_frame nokey`核对 |
| faststart / 原子 | 顶层偏移与长度：`ftyp@0 len32 → moov@32 len91653 → free@91685 len8 → mdat@91693 len13058556`，**moov严格早于mdat** |
| 全流解码 | `ffmpeg -hide_banner -loglevel error -i <交付MP4> -f null NUL`：**退出码0，stderr 0字节** |
| 积分响度（交付AAC） | `ffmpeg -af ebur128=peak=true`：**I＝−14.1 LUFS**（要求−14.5～−13.0，通过）；LRA **1.6 LU**；**真峰值＝−1.2 dBFS≤−1.0，通过** |
| 峰值/均值旁证 | `volumedetect`：mean_volume **−17.2 dB**，max_volume **−1.2 dB** |
| 解码纯人声电平 | 成片AAC解码为单声道测量：25条语音窗RMS **−15.47～−13.31 dBFS**；24个句间净空窗（每侧避开边缘80ms）解码峰值全部 **0.0**；母带L/R逐样本相同；母带及编码实测见§3 |
| SRT | 交付SRT **1,851 B，SHA-256 `346e5ba2…ee4`**，UTF-8无BOM；**25条**，每条恰为序号/时间/单行文本；最长 **23字符≤24**，display=spoken；起止时刻与实测排程同源；严格递增不重叠，相邻间隔全 **0.350 s**，落入.35–.45；纯语音有声端间隔.41s |
| 封面 | 交付PNG **215,388 B，SHA-256 `90cc02f0…c8a32`**；Pillow读数1920×1080 RGB PNG；原创排版+真实成片定位局部；全尺寸目检合格 |

母带/编码响度差异说明：初版母带–16.5 LUFS编码后仅–16.5，未达标；制作阶段改目标为I=-14.0/TP=-1.3并重渲。最终以交付AAC实测 **−14.1 LUFS / −1.2 dBFS**为准，绝不拿母带目标替代成片指标。

## 7. 安全区与全帧目检

### 7.1 程序化包围盒审计（最终成片使用版本）

由 `tools/design_cards.py` 在真实绘制调用记录文字 `ImageDraw.textbbox` 与几何框，另对生成的每张1920×1080 RGB静态卡与原背景做逐像素差分求**实际栅格前景包围盒**；由 `render_video.py` 用真实RGBA字幕底框的alpha `getbbox()`记录字幕。结果在 `logs/static_boxes.json`、`logs/render_manifest.json`、`logs/qa_audit.json.layout_audit`。

| 静态卡 | 追踪文字框数 | 文字布局下沿最大y | 实际栅格前景下沿（exclusive） | ≤920 |
|---|---:|---:|---:|---|
| 静态卡 | 文字布局框数 | 最大文字布局下沿 | 实际栅格前景下沿（exclusive） | 安全判定 |
|---|---:|---:|---:|---|
| `pain.png` | 14 | 894 | 894 | ≤920 PASS |
| `fail.png` | 30 | 833 | 907 | ≤920 PASS |
| `pass.png` | 24 | 843 | 907 | ≤920 PASS |
| `market.png` | 9 | 892 | 892 | ≤920 PASS |
| `commands.png` | 29 | 825 | 838 | ≤920 PASS |
| `matrix.png` | 35 | 912 | 912 | ≤920 PASS |
| `outro.png` | 15 | 913 | 913 | ≤920 PASS |

- 7张片内静态卡共 **156 个文字布局框**（14+30+24+9+29+35+15），同卡文字框两两相交 **0**；每卡实际前景下沿均≤920。封面另用 `logs/cover_layout.json`：19个排版/嵌入项全在1920×1080画布内，无文字越界或叠压。
- 字幕：25条独立RGBA圆角底框，青色描边、深蓝半透明填充、微软雅黑粗体42px白字。真实alpha包围盒顶 **y=959**（全部同高），底最大 **y=1049（exclusive）**，全部位于底部 **y950–1080**。正文/边框/标注/浏览器外框均在y≤913；最靠近字幕的静态卡实际前景底914（outro内容像素最大y913，exclusive914），到字幕alpha顶959净空 **46 px**。全量元素（静态卡文字及形状、E008/展台标注、中性外框、实际实拍放置框）与25条字幕矩形碰撞检查 **0**。实拍页面内部是原始视频画面，不在静态框误检范围；其放置和外加标注下沿≤899/892，字幕顶959不接触。

### 7.2 从最终交付MP4重新解码的42帧逐张全尺寸目检

交付完成后 `tools/qa_final_delivered.py` 删除旧`qa/frames/final_*.png`，用FFmpeg按零基精确帧号 `select=eq(n,index)` 从交付MP4本身重新解码 **42张RGB PNG**；独立ffprobe读取同文件PTS表（2,458帧，恒定30fps，最大PTS偏差<1e-5）。每张均用图像读取工具单独打开全尺寸目检。PTS取请求时刻最近帧，实际偏差≤16.667ms（半帧），均落在预期字幕窗口。`logs/qa_audit.json.final_frame_evidence.frames` 逐条记录：文件、请求时刻、实际PTS、帧索引、有效字幕ID、逐张人工观察、PNG字节数与SHA-256。覆盖全部 **25/25** 条字幕，另含开场无字幕、点击等待、破坏/聚焦关键状态、尾字幕结束后的纯收尾卡。

| 实际PTS s | 零基帧号 | 有效字幕 ID | PNG SHA-256（报告缩写，完整值见 `qa_audit.json`） |
|---:|---:|---|---|
| 0.200 | 6 | （无字幕） | `0fc67b9e54788455…` |
| 2.033 | 61 | v01 | `3e7409c1d967f947…` |
| 5.400 | 162 | v02 | `9a71f0acfdb3e3e9…` |
| 7.900 | 237 | v03 | `c0157bdfca976c74…` |
| 10.300 | 309 | v04 | `6c7d0e95658cd23e…` |
| 12.300 | 369 | v05 | `f47d6a6eabaa2e21…` |
| 14.000 | 420 | v05 | `38eaf4e19fbcff8b…` |
| 17.200 | 516 | v05b | `b6d595d9b041170c…` |
| 18.800 | 564 | v06 | `f21f758524e516b1…` |
| 20.500 | 615 | v06 | `59d688f75549eadd…` |
| 22.700 | 681 | （无字幕） | `fb75b7857fd5d568…` |
| 23.267 | 698 | v07 | `c5c4804e18f38b6a…` |
| 24.267 | 728 | v07 | `e8badcb7fd32dcc4…` |
| 24.467 | 734 | v07 | `c76af7a90707f6c8…` |
| 24.800 | 744 | v07 | `0c6afeb2364837bd…` |
| 25.700 | 771 | v07 | `1532c3b598a66f79…` |
| 26.600 | 798 | v08 | `270b2d97cb2688a5…` |
| 27.467 | 824 | v08 | `ca1df7e032d7af9f…` |
| 28.400 | 852 | v08 | `863884969fe39597…` |
| 28.900 | 867 | v09 | `8046bd60e49cc1fb…` |
| 30.533 | 916 | v09 | `aa5e11a9c2379c78…` |
| 31.800 | 954 | v09 | `cbd29c0ddf4797af…` |
| 32.900 | 987 | v10 | `06a9259a0f2d14e5…` |
| 34.200 | 1026 | v10 | `2ba0caf1c2ae79ce…` |
| 35.500 | 1065 | v10 | `19291d73118e2e2b…` |
| 36.400 | 1092 | v11 | `2e6768f83c829624…` |
| 37.067 | 1112 | v11 | `9dfd6e1c05175234…` |
| 39.733 | 1192 | v12 | `a48639d54bb79ca8…` |
| 43.800 | 1314 | v13 | `21eab95fd6acc2c4…` |
| 47.600 | 1428 | v14 | `b42b130121c2d7e7…` |
| 50.700 | 1521 | v15 | `f17c23ff1e7d30c4…` |
| 54.400 | 1632 | v16 | `ba2fa7b95e976681…` |
| 57.900 | 1737 | v17 | `8b114a47dcbc3e1f…` |
| 61.500 | 1845 | v18 | `9f2af6dba52f782d…` |
| 62.800 | 1884 | v18 | `b5a072979409bd03…` |
| 64.333 | 1930 | v18b | `2afdbc4dc8368be6…` |
| 67.167 | 2015 | v19 | `5088536c49e1e780…` |
| 70.533 | 2116 | v20 | `cecc674495e45e77…` |
| 73.700 | 2211 | v20b | `7f165aec379d26cd…` |
| 76.333 | 2290 | v21 | `ac0380c3d8221753…` |
| 79.300 | 2379 | v21b | `20577a1464841fc4…` |
| 81.700 | 2451 | （无字幕） | `e59cbe2bae420290…` |

**目检结论**：42/42终稿成片帧＋交付封面全部实际打开。开场/痛点绿红双栏可读、层级清楚；FAIL字段卡主次分明（1.27 mm红字主导、其他状态次级），无tofu、缺字、裁切、意外叠压；点击前raw88–93真实基线帧叠加中性“切换中”，不冒充FAIL；raw94起真实破坏态红/琥珀标注与实页计数一致；聚焦态真实I01选中、J1圈与偏位文字语义清楚，与原生页面仍可区分；PASS卡绿色层级清楚且五项全显示；E008实板、原生计数与叠加语义条可读；扩展上架卡、三行命令卡、矩阵十张卡均清楚，矩阵长模型ID `doubao-seed-2-2-turbo-261215` 完整未截断；收尾卡v18/v18b/v19/v20/v20b/v21/v21b每个窗口及尾段实际检查，三入口URL/徽章、单行边界条与赛事话题整行完整；**字幕框在y959以下，从未遮住收尾卡话题/边界条或任何正文**。全片终稿抽样无黑帧、任务栏、Chrome个人栏、本地路径、用户名、密钥。封面全尺寸目检主标题/身份/FAIL/真实J1定位局部/话题均完整，无越界叠压。

内部制作阶段早期曾发现并修正：矩阵头部与“10/10通过”重叠→右移头部并重新生成；首轮响度不足→重定母带目标并重渲；展台初步选段把点击等待叠成失败态→改为逐帧核对后中性6帧+真实损坏态/聚焦态分段。**以上问题均在交付前修正；最终QA仅使用交付哈希90f941…的42张新帧，不引用draft/preview帧作最终证据。**

## 8. 隐私、凭据与工作目录清理

- 交付5件逐件全量字节/文本扫描：无本机用户名、个人目录拼写、隔离工作目录或仓库的绝对路径、常见密钥或长令牌字面量、实际运行时密钥值；无个人书签/账号画面。
- 隔离工作目录内 `tools/`脚本与`logs/`、`raw/`文本也都扫描。可读工作记录对路径作了中性占位符脱敏（例如测量日志中FFmpeg输入路径、原始demo/verify副本的本机目录拼写）；只改这些记录副本的路径显示，不改测量数值、退出码或源码/交付视频。原始二进制录屏含未脱敏桌面只留隔离raw，不交付、不进入最终编码；工作目录WAV经字节扫描无路径/密钥形态。
- 运行时凭据文件确认不存在；合成脚本只从进程内存取值，不把值传入子进程参数或日志。最终交付媒体元数据仅含公开标题、说明、编码器版本，无路径/用户名/密钥。 
- 我方创建的Chrome窗口已仅以本窗口消息关闭，原用户新标签窗口保留；未杀其它后台进程。

## 9. 最终仓库门禁原始结果

在五件全部落盘（含本报告）后的仓库根实际执行并保存原始输出到隔离工作目录 `logs/`：

| 强制门禁 | 实际命令 | 最终实测 |
|---|---|---|
| 来源/许可 provenance | `python -X utf8 scripts/verify_provenance.py --all-tree` | **退出码0**：`[PROVENANCE] files_scanned=1742 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`；`[PROVENANCE] RESULT: PASS violations=0` |
| 证据完整性 | `python -X utf8 scripts/verify_evidence.py` | **退出码0**：`evidence integrity OK (239 files; compat matrix coverage/rows verified; reconciliation OK)` |
| 公开视频记录/文档/展台/README回归 | `python -X utf8 -m unittest tests.test_public_videos tests.test_v021_docs tests.test_pages_demo tests.test_readme_layout -v` | **退出码0**：`Ran 28 tests in 0.479s` / **OK**；列出项目公开视频记录、文档链接与隐私、pages真实模型/响应式布局/资产同步、README布局/合规/MCP/相对链接等28项全部ok |
| 全量功能门禁（制作时只读运行） | `python -X utf8 scripts/verify.py --offline` | **退出码0**：discovered=1263 passed=1260 failed=0 errors=0 inconclusive=0 skipped=3，Offline verification: PASS（详见§2.3） |

最终 `git status --short --branch` 仅 `## main...origin/main` 加本任务5个 `?? docs/media/EPRJ3-Doctor-v1.0.0-Judges-Cut…` 新增文件；无 tracked 修改、无其它未跟踪文件，未commit/push。机器可读回执 `logs/repo_gate_results.json` 与五件最终字节/SHA-256 `logs/final_deliverables.json` 已更新；报告成稿后再次运行prov/evidence及28项unittest，结果保持一致。

## 10. 可复现账本

隔离工作目录保留：`stage/wheels/eprj3_doctor-1.0.0-py3-none-any.whl`、`venv/`、`stage/demo-evidence/`（真实demo原始证据与SHA256SUMS）、`raw/booth_take.mp4`、`logs/fish_synthesis.json`、`logs/mix_report.json`、`logs/ffprobe_final.json`、`logs/final_ebur128.txt`、`logs/final_volumedetect.txt`、`logs/final_decode.stderr.txt`、`logs/render_manifest.json`、`logs/static_boxes.json`、`logs/qa_audit.json`、`logs/cover_layout.json`、`logs/repo_gate_results.json`、`logs/final_deliverables.json` 及脚本 `tools/`。本报告自身定稿摘要以 `logs/final_deliverables.json` 为准；不再修改任何影片/字幕/封面。未 commit、未 push，未上传任何平台。
