# 《EPRJ3 Doctor v1.0.0 评委速览版》发布包

**B站已公开发布：** <https://www.bilibili.com/video/BV1xNUXz8E4h/>（BV `BV1xNUXz8E4h`，实测 HTTP 200 公开可播；已挂载赛事话题「嘉立创EDA AI生态热身赛」，见[视频发布记录](发布记录.md)）。

> 成片 **01:21.933**，1920×1080 / 30 fps / H.264 High + AAC-LC 48 kHz 立体声，普通话纯人声，无 BGM、音效或第二人声。

## B站标题

**AI 说改完了，J1 却偏了 1.27 mm｜EPRJ3 Doctor v1.0.0 正式版评委速览**

## B站完整简介（可直接粘贴）

体检没新增报错，AI 说改版完成，连接器 J1 却已经偏了 **1.27 mm**——外壳开孔错位。**EPRJ3 Doctor v1.0.0 正式版**用声明式断言与冻结语义基线，把“改版有没有偷偷改坏设计意图”变成可复现的回归验收。

这支 82 秒评委速览只讲清四件事：

① **痛点**：常规检查 0 新增报错，不等于守住了设计意图。真实 `v1.0.0` 离线回归在破坏改版上判 **1 PASS / 4 FAIL、退出码 1**：J1 实测位移 1.27 mm，超过 0.05 mm 容差；GND 走线最小宽 0.1016 mm，低于 0.25 mm；J1 焊盘网络由 VCC 变为 GND，并新增两条 E004；U1 仍通过。恢复后回归 **5/5 PASS、退出码 0、coverage_status FULL**。

② **实机与生态**：在真实 Chrome 打开在线展台，实际点击破坏改版与 I01 断言，画布高亮偏位的 J1；焦点环和偏位文字是后期语义标注，原始实机状态与计数未被改写。随后展示 **v1.0.0 同步内置 E008 物理铜连通**：ESP32 天气站板 **26 网建模、9 个对象保守标注**。配套原生扩展 **v0.3.7 已在嘉立创EDA扩展广场正式上架，支持一键安装**。

③ **三行命令即可复现**：

```powershell
python -m pip install https://github.com/naixi000777/eprj3-doctor/releases/download/v1.0.0/eprj3_doctor-1.0.0-py3-none-any.whl
eprj3-doctor demo
python -X utf8 scripts/verify.py --offline
```

公开 v1.0.0 wheel 零第三方运行时依赖。`eprj3-doctor demo` 实际重放四阶段：**5/5 PASS → 5/5 PASS → 1 PASS/4 FAIL（退出码 1）→ 5/5 PASS（退出码 0）**。仓库离线全量门禁本次实跑 **1,263 项发现 / 1,260 项通过 / 0 失败 / 0 错误 / 3 项环境跳过**，发布源 CI **8/8 jobs 全绿**；`eprj3-doctor mcp` 提供 **13 个只读工具**。核心验收离线运行，无需联网或 API Key；免安装在线展台、扩展一键装。

④ **10/10 模型核心兼容，但裁决不在模型**：同一冻结任务产出 5 条声明式断言，交由 **v1.0.0 确定性引擎实跑，10/10 家通过**；模型只写测试，不决定 PASS/FAIL。矩阵逐家展示 DeepSeek、智谱 GLM、Moonshot Kimi、MiniMax、OpenAI、Google、Anthropic、阿里通义 Qwen、蚂蚁百灵 Ling、字节豆包 Doubao 的真实模型 ID。这是模型编写声明式测试的核心兼容结果，不代表模型生成电路或全能力认证。

**公开入口**

- GitHub 开源仓库（MIT）：<https://github.com/naixi000777/eprj3-doctor> — v1.0.0 正式版
- 在线交互展台（免安装）：<https://naixi000777.github.io/eprj3-doctor/> — v1.0.0，本次实录真实访问
- 嘉立创EDA扩展广场：<https://jlc-ext.com/item/naixi000777/eprj3-doctor> — v0.3.7 已上架
- OSHWHub 参赛文章：<https://oshwhub.com/article/article_dkmsyjuh>

**重要边界**：Doctor 是确定性约束回归与有限几何预检，**不替代官方完整 DRC、仿真、热/EMC 或制造签核**；E008 对圆弧、铜皮及部分旋转/异形/有孔焊盘等保留保守不可判定。Windows 便携包主 EXE **未代码签名**。终端、回归、PASS、扩展与矩阵卡是对真实 CLI/仓库实测字段的原创排版渲染，不是实屏终端；Chrome 展台为实机录屏高光剪辑，浏览器外框为原创中性样式，只展示公开 URL。旁白为 Fish Audio 普通话纯人声。

**#嘉立创EDA AI生态热身赛**

## B站标签（逐项填入即可）

`EPRJ3 Doctor`、`嘉立创EDA`、`PCB设计`、`DRC`、`声明式测试`、`回归测试`、`开源工具`、`AI工程`、`硬件工程`、`ESP32`、`电子设计自动化`、`嘉立创EDA AI生态热身赛`

## 投稿备查

- 成片标题：EPRJ3 Doctor v1.0.0 评委速览版
- 时长／规格：81.933333 s，1920×1080，30 fps，H.264 High@L4.1 / yuv420p / BT.709，AAC-LC 48 kHz stereo
- 口播／字幕：25 条，纯普通话音色（Fish Audio `s3-pro`，未降级），字幕与口播逐字同源；单条最长 23 字符
- 推荐封面：本目录 `EPRJ3-Doctor-v1.0.0-Judges-Cut-cover.png`（1920×1080 RGB 无损 PNG）
- 上传状态：已公开上线 B站 <https://www.bilibili.com/video/BV1xNUXz8E4h/>（BV `BV1xNUXz8E4h`）。
