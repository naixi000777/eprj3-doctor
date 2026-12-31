# 社区文章与可复现传播素材

这里保存面向硬件工程师的公开技术文章、23:16 封面和使用说明。文章先从“没新增 error，连接器位置却变了”的受控反例讲清**声明式验收 + 基线回归**，再给出真实官方 CLI 改板与制造导出证据。

- [OSHWHUB_ARTICLE.md](OSHWHUB_ARTICLE.md)：已上线文章的同步升级版底稿（Markdown），包含实际命令、终端输出、适用范围和仓库入口。
- [oshwhub-cover.png](oshwhub-cover.png)：1150×800（23:16）、RGB PNG、343,139 字节，小于平台 1 MiB 封面限制。原创排版，依据已实跑的 T001 失败输出，不含官方 Logo。
- [share-copy.txt](share-copy.txt)：用于技术分享的纯文本短文，包含赛事链接与统一话题。

## B站视频已公开发布（2026-12-19）

- [64 秒 v1.2.0 更新亮点](https://www.bilibili.com/video/BV1xB2szjEbe/)（BV `BV1xB2szjEbe`）、[82 秒 v1.0.0 评委速览](https://www.bilibili.com/video/BV1xNUXz8E4h/)（BV `BV1xNUXz8E4h`）、[73 秒 v0.4.2 × 扩展 v0.3.5 实机闭环](https://www.bilibili.com/video/BV1A2UjzdE5v/)（BV `BV1A2UjzdE5v`）、[完整项目使用指南](https://www.bilibili.com/video/BV1qMUvzeEma/)（BV `BV1qMUvzeEma`）与 [kimi-r05 实测证据短片](https://www.bilibili.com/video/BV1BMUvzeEus/)（BV `BV1BMUvzeEus`）均由项目负责人实际发布，投稿带赛事话题「嘉立创EDA AI生态热身赛」。规范地址与仓库同版成片见 [视频发布记录](../media/发布记录.md)；`OSHWHUB_ARTICLE.md` 与 `share-copy.txt` 的演示链接已指向这五支公开视频。

## 开源硬件平台文章已公开发布（2026-12-21）

- **公开文章地址**：[AI 改完板，除了 DRC，还该验收什么？](https://oshwhub.com/article/article_dkmsyjuh)（作者 `奈汐`，2026-12-21 10:27:11 过审公开，规范链接已去除分享追踪参数）。
- **版本与链接说明**：2026-12-27 提交的 `v1.1.1` 更新版已过审上线（线上文章暂不二次编辑以防重新入审）；仓库底稿已进一步同步至 **`v1.2.0`**（E008 补齐 `POLYGON`/`SLOT`/热焊盘辐条/`SUTURE` 缝合孔，ESP32 `29/29` 全建模 `0` 不可判定 + 5 块野生开源大板压测解析误报 `34 → 0`）；扩展广场已正式上架 `v0.4.1`。

## 活动信息与素材说明

- 活动调研：官方“全民传播有礼”页为 2026-12-11 至 2027-01-15；主赛为 2026-12-03 至 2027-02-12。具体提交以主办方页面与审核为准。
- **发布记录**：2026-12-18 初次提交因封面上传未完成未入审，2026-12-21 已由项目负责人完成封面上传并过审公开（见上方文章链接）。
- 文章前半的 J1 位移 0.127 mm 是公开测试样例的离线受控位移；后半的官方 CLI 闭环是对公开 MIT 功能板副本通过官方 API 改丝印、由 Doctor 检出 W001、修复通过后导出的独立实测证据。两段分别统计。
- 文章、封面与代码均为原创或按上游许可署名引用；欢迎通过 [GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues) 提交脱敏工程与真实兼容性反馈。
