# Project REAL · 工程来源、许可与隐私核查

> 逐个核实第三方工程许可义务。**不擅自联系作者、不对外上传**；公开分发前按证据包内 `PUBLICATION_CHECKLIST.md` 复核。

## 1. 三工程来源（已核实，固定 revision）

| 工程 | 作者 | 来源（GitHub 镜像） | revision | 许可 | 格式 |
|---|---|---|---|---|---|
| P01 nrf52840 gps tracker (Traceveil) | Enter-tainer | github.com/Enter-tainer/gps_tracker | `ab73904df9de961bf2963dcf2d2b9489acdc19c8` | 硬件 **CERN-OHL-S-2.0** / 代码 Apache-2.0 / 文档 CC-BY-4.0 | 原生 `.eprj3` 多板（v1 已打样 2 层 + v2.1 现行 4 层），多页原理图 |
| P02 STM32-Little-Key (GPAD0.15) | LongGuann | github.com/LongGuann/STM32-Little-Key | `eecb407d47591a75d856db35274e533f29a9d026` | **MIT** | `.epro2` → 离线重建 `.eprj3`，单板已布线，STM32F103C8T6 6 键 QMK |
| P03 ESP32S3-USB | 11cookies11 | github.com/11cookies11/esp32s3-usb-devboard | `9b6cda28db622729026245b0ae54e2d63ee63d5d` | **CERN-OHL-S-2.0**（Strongly Reciprocal） | `.epro2` → 离线重建 `.eprj3`，单板已布线，八页原理图 |

- 许可文件已在来源仓库核实：P01 `LICENSE`(Apache) / `hardware/LICENSE-CERN-OHL-S-2.0.txt` / `hardware/LICENSE-CC-BY-4.0.txt`；P02 `LICENSE`(MIT)；P03 `LICENSE`(CERN-OHL-S-2.0)。
- OSHWHub 原页公开可读但克隆需登录；本实验用**作者公开 GitHub 镜像**，不表述为原作者委托/OSHWHub 直接克隆/原生文件自然缺陷。
- 获取命令见 [REPRODUCE.md](REPRODUCE.md) §3。

## 2. 许可关键义务

### CERN-OHL-S-2.0（P01 硬件 / P03）——强互惠
若**修改并 convey（传播/分发）**硬件设计，须以 CERN-OHL-S-2.0 提供**修改后设计的完整对应源**（Complete Source），附许可证、署名、修改声明。本实验对副本做了改版（衍生设计）；**若公开分发这些改版 `.eprj3`，须满足上述义务**。仅展示截图/报告/统计（不分发设计源）通常不构成 convey 设计源，但仍须署名与许可声明；具体边界建议作者/法务确认。

### MIT（P02）——宽松
分发副本/衍生须保留版权声明与 MIT 许可文本；公开改版 `.eprj3` 须附 MIT 许可 + 原作者版权（LongGuann）。

### Apache-2.0（P01 代码）/ CC-BY-4.0（P01 文档）
引用固件代码须 Apache-2.0 义务；引用文档/图片须 CC-BY-4.0 署名。本实验主要用硬件设计，代码/文档引用需分别注明。

## 3. 本仓库再分发分类

| 类别 | 处理 |
|---|---|
| 本审计原创报告/HTML/数据（本目录与 [../final/evidence/](../final/evidence/README.md)） | 可公开；引用第三方数据已署名 |
| 第三方**原始**工程（未改版） | **不默认打包再分发**；给来源 URL + revision + 获取方法（REPRODUCE §3） |
| 第三方**改版** `.eprj3` 及衍生 | **未进 Git**；公开分发前须满足 CERN-OHL-S-2.0/MIT 义务（对应源 + 许可 + 署名 + 修改声明），由项目方决定 |
| 内部研究档案（过程日志/原始回执/宿主记录） | 不随公开包分发；含开发机路径，公开前需脱敏 |

## 4. 个人信息与隐私核查结论

**冻结审计已核查（V2.1 公开候选）**：
- 递归检查 17 个相对链接，0 失效；HTML 0 外部资源；脚本全 stdlib；0 残留隐私/密钥/开发机绝对路径（`checksums/public-scan.json`）。
- 原始实验证据 10216 文件 SHA256 前后清单一致，0 改动（`checksums/integrity-check.json`）。

**本次整合复核（真实证据整合方，真实执行）**：
- 公开候选 ZIP 实际 SHA256 = `AE381B5081193AD9690CCAC3E9D1D2D4CCD17119A9FD370A0604F287BCC11137`，与冻结值一致；ZIP 内容与 `public-candidate/` 目录逐文件哈希一致（32 文件）。
- [experiment-report.html](experiment-report.html) 为冻结 HTML 字节级副本；扫描确认 0 开发机绝对路径、0 外部资源标签；内嵌统计与 [RESULTS.json](RESULTS.json) 一致。
- Edge headless 真实浏览器校验 ALL_PASS（6 任务/10 运行切换、证据展开、无 JS 异常、离线无外部请求）。
- 本目录文档全部使用仓库相对路径与公开 URL/参数化外部目录，不含开发机绝对路径。

## 5. 待项目方决定（不可擅自执行）

- 是否公开分发改版 `.eprj3`（触发 CERN-OHL-S-2.0 完整对应源披露义务）。
- 是否联系作者确认许可边界（P01 混合许可范围、工程内图片/照片/3D 模型权利、OSHWHub 页面截图权利）。
- 公开发布时机与渠道（比赛截止 2027-02-12；本阶段仅备稿，不发布）。

---

*许可分析原件见公开证据包 `Project-REAL-Evidence-v2.1.zip`（已随 GitHub Pre-release `competition-rc1` 发布）内 `LICENSE_AND_REDISTRIBUTION.md`；发布前检查记录见 `PUBLICATION_CHECKLIST.md`。*
