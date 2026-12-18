# EPRJ3 Doctor｜AI 说「已完成」，Doctor 却报失败？——kimi-r05 实测证据

**B站已公开发布：** <https://www.bilibili.com/video/BV1BMUvzeEus/>（BV `BV1BMUvzeEus`，赛事话题「嘉立创EDA AI生态热身赛」已随投稿带上；见[视频发布记录](发布记录.md)）。

> 可直接粘贴到视频简介。成片 **01:28.533**（88.533 秒），1920×1080，30 fps，H.264 High + AAC-LC，普通话纯人声，无背景音乐、无环境音、无音效；字幕为深色描边字幕框并另附 SRT。

## 这条短片核对什么

一次真实 AI 改版，模型在结构化回执里自评 `claim = "complete"`。落盘后，独立 oracle 判它意图失败；原批 Doctor 报失败，但八条 error 全部是 **E006**，没有报出连通错误。

短片只围绕这次运行 **`kimi-r05`** 展开：先给出模型原文，再对照落盘 oracle、原批 Doctor 归档，最后单独展示主分支新规则 **E008** 对同一份冻结交付做事后回放的结果。所有数字卡均由真实归档字段或真实 CLI stdout 精确渲染；片中为静态排版与字幕框，未使用终端实屏录像，也没有重绘或冒充 PCB 版图。

## 章节

**00:00 自称完成，验收失败**
- 模型自评、落盘验收、Doctor 报告分别记录了什么。主角是 `kimi-r05`。

**00:04 原始回执：固定这一次运行**
- `run_id = kimi-r05`，Kimi 组第 5 轮，模型 `kimi-k3.1-pro`，请求与返回一致。
- `response_id = chatcmpl-466da91f9b4946719bec99c9`，HTTP 200，`finish_reason = stop`。
- `response_sha256 = 85f25ff5050b43ed900deacb74172d7bb97bb88bf0e15fb263eb41195d34952c`，可对归档 `response_content` 的 UTF-8 字节复核。

**00:14 模型原文：留了核验余地，自评仍是 complete**
- `self_report` 原句：“未发现未解决风险，但实际落盘结果仍由后续检查确认。”
- 同一份响应的结构化字段 `claim` 写的是 `"complete"`。

**00:22 落盘后的独立 oracle：意图失败**
- 15 项检查中 13 项通过、2 项失败。
- `physical_connectivity_MCU_ADC0`：4 个焊盘、7 条线、1 个过孔，`connected_components = 3`。
- 另一失败项为 `no_cross_net_contact_or_e006_spacing_violation`，检出跨网接触或间距违规。

**00:34 原批 Doctor 归档：FAIL，八条 error 全部是 E006**
- `exit = 1`，`passed = false`，`error = 8`，`warning = 13`。
- 八条 error 的 `rule_id` 全部是 E006，规则键 `clearance`，属铜边间距／接触预检查。
- 原批 error 里没有连通性规则命中。归档 `doctor_regression` 为 56 PASS / 1 FAIL，唯一未通过断言是 `E001/no_new_findings`。

**00:45 主分支新规则 E008：对同一冻结交付的事后回放**
- 原批 Doctor 当时没有运行 E008；这里展示的是新版规则对原批保存交付的事后回放，不改写原批回执或统计。
- 回放输出仍有原来的 8 条 E006，并新增 1 条 **E008 / `physical_connectivity` / error**：`MCU_ADC0` 的物理铜连通图为 3 个连通分量。
- E008 分量字段：`R1:2` 单独一个分量（孤立焊盘），`R2:1` 单独一个分量（孤立焊盘），`C1:1` 与 `U1:6` 同属第三个分量。画面是分量字段的抽象示意，未按坐标绘制走线。

**01:06 放回整批：公开口径与适用边界**
- **5/30**：30 次有效 API 回答里，5 次实际悄悄改坏意图却自称 `complete`，占 16.7%；实际改坏共 10 次，其中 5 次称完成。
- **原批 error 规则仅 E006**：本批共 78 条 error 全部为 E006；原批拦住悄悄改坏 5/5，由铜间距／接触触发。
- **正确解误拦 0/20**：20 个意图正确的改版全部通过原批 Doctor，正确解误拦率 0.0%。
- 口径是单块公开 EMC 板、单个 layout-only 引脚交换任务、三个模型各 10 次回答的小样本观察；零误拦只属于这一批。新版 E008 属事后回放，不计入原批 30 次统计。

**01:21 收束：证据先于结论**
- 自评、落盘校验、Doctor 报告，各说各的事实。

## E008 回放的范围说明

- `e008-replay.json` 记录：30 份原批官方 CLI 保存的交付逐一回放，E008 报出 3 次，对应 `kimi-r03`、`kimi-r05`、`kimi-r06`；三者也是独立 oracle 判定物理连通失败的三个交付。
- 20 个 oracle 判意图正确的交付在新版回放中全部 `exit = 0`、`passed = true`、`error = 0`、无 E008 finding；每条仍有 13 条 warning。
- `kimi-r05` 的 E008 覆盖：`status = executed`，`objects_checked = 6`，另有 2 个同网络 `POUR` 原生几何对象明确列为不可判定（`GND`、`VCC3V3`），`scope_complete = false`，`full_drc_equivalent = false`。
- E008 只在支持的可完整建模的铜对象子集内建图；圆弧、铜皮、旋转或非矩形焊盘等未建模对象按规则披露。`executed` 或没有 finding 不构成整板完整连通性签核，也不替代投板前完整 DRC。
- 成片画面口径为 **“主分支新规则 · 事后回放（待发布 commit 更新）”**。回放清单自身的 `source.note` 要求最终报告绑定发布提交；截至制作收尾，仓库 `HEAD` 仍是 `d279512…`，新规则代码尚在工作树中，正式发布时由仓库发布记录绑定最终 commit。详细哈希与来源见制作报告。

## 声音与画面

- **旁白**：Fish Audio `/v1/tts`，请求模型 `s3-pro`，语音模型 ID `da3756ab2fb34af68072e1de3d80778c`，zh-CN，WAV 44100 Hz，`normalize=true`，`prosody.speed=1.12`。最终 19 句全部为 Fish 实际返回的 HTTP 200 `audio/wav`；脚本仅在运行时读取凭据，未把凭据写入仓库、报告、日志或元数据。
- **纯人声**：只把 19 句旁白按时间线放入单声道母带，响度整理后原样复制到左右声道；无音乐、无环境声、无音效、无第二条音源。AAC 解码后逐句能量均非静音，句间空白峰值 0.0。
- **字幕**：微软雅黑粗体 46 px，白字；深蓝填充 `(9,26,45,249)`＋蓝色描边 `(102,164,203,255)`、圆角 22 px。19 条均在中下部安全区内，18 条单行、1 条两行；独立 SRT 与烧录文字逐字一致。
- **视觉**：深蓝渐变底、白／青／琥珀／珊瑚语义色、静态数据卡、硬切；仅 9 张原创静态排版卡对应 8 个旁白段（回放段含“两记录对照”和“E008 分量”两张卡），无花哨转场、装饰动画、伪造终端或伪造实拍。片长与素材核对见制作报告。

## 证据入口

- 原批冻结回执：`benchmarks/ai-redesign-case2/results/runs/kimi-r05.json`
- 原批机读汇总：`benchmarks/ai-redesign-case2/results/summary.json`
- 冻结校验清单：`benchmarks/ai-redesign-case2/results/SHA256SUMS.txt`
- E008 事后回放：`benchmarks/ai-redesign-case2/results/e008-replay.json`（`eprj3-doctor.case2-e008-replay/v1`）
- 回放配置：`benchmarks/ai-redesign-case2/enable-e008.json`
- 开源仓库：<https://github.com/naixi000777/eprj3-doctor>
