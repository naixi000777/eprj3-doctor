<!--
发布元数据（不进入正文；发布时从“正文开始”标记之后复制）

已上线文章地址：https://oshwhub.com/article/article_dkmsyjuh
当前文章标题（已过审，4–40 字符）：AI 改完板，除了 DRC，还该验收什么？
备选标题：
1. 把“别动 J1”写成测试：EPRJ3 Doctor 的改版验收实践
2. 没新增 error，J1 却偏了 0.127 mm：给改版做一次确定性回归

建议分类：技术干货
建议简介（91 字符，平台简介上限 100）：
AI 改完板，告警没新增就代表验收通过吗？EPRJ3 Doctor 把连接器位置、封装等设计意图写成可执行测试，用基线回归给出可复核的 PASS/FAIL/INCONCLUSIVE。

封面已就绪（原创排版，不含官方 Logo）：
- oshwhub-cover.png（1150×800，PNG RGB，343139 字节）
- oshwhub-cover.jpg（1150×800，JPEG RGB，238022 字节）
均严格 23:16、小于 1 MiB。正文已同步升级至 v1.2.0 正式版 + 扩展 v0.4.1（广场线上已上架 v0.4.1；线上文章已过审，暂不二次编辑以防重新入审：https://jlc-ext.com/item/naixi000777/eprj3-doctor），
且全部外链均采用标准 Markdown `[标题](URL)` 写法（避免尖括号 `<URL>` 被平台 HTML 过滤器移除）。
-->

<!-- 正文开始 -->

# 把“别动 J1”写成测试：EPRJ3 Doctor 的改版验收实践

## AI 说改完了，板子真能直接打吗？

你让 AI 帮忙改块板，它回复“改好了，DRC 没报错”。但打开一看，Type-C 口偏了 `1.27 mm` 对不上外壳，电源线顺手给你削细了一半，或者焊盘网络悄悄接错——这种翻车，靠单条 DRC 或肉眼翻 Diff 很难一眼抓住。

EPRJ3 Doctor 干的就是这一件小事：把“J1 别动、GND 线宽别低于 0.25 mm、这个焊盘还是 VCC”写成 JSON 断言，改完跑一遍，直接告诉你哪条守住了、哪条改坏了，不信 AI 嘴上说的“已完成”。

## 两行命令就能跑，免安装也能直接看

EPRJ3 Doctor 面向嘉立创 EDA 专业版 `.eprj3` 工程，纯 Python 标准库、离线只读、MIT 开源，现已发到 **`v1.2.0`**（已上 PyPI，Windows 便携包未代码签名），配套扩展 **`v0.4.1`** 已正式上架 [嘉立创 EDA 扩展广场](https://jlc-ext.com/item/naixi000777/eprj3-doctor)（内含本地直连桥与双主题新面板，`v1.2.0` Release 同步提供离线包）。

- **直接点开看效果**：打开 [在线交互展台（GitHub Pages，免安装）](https://naixi000777.github.io/eprj3-doctor/)，浏览器里切换三个真实案例，手机和电脑都适配了新版 Monochrome Precision 界面，点断言直接高亮画布对象。
- **扩展广场一键装**：在 [嘉立创 EDA 扩展广场（EPRJ3 Doctor v0.4.1）](https://jlc-ext.com/item/naixi000777/eprj3-doctor) 或专业版扩展管理器里搜索安装。
- **本地两行跑通**：

```sh
pip install eprj3-doctor
eprj3-doctor demo
```

随包 `demo` 会自动重放四步：初始 `5/5 PASS` → 只移了无关电阻 R4 还是 `5/5 PASS` → 故意挪偏 J1 `1.27 mm`、削细 GND、改焊盘网络后抓出 `1 PASS / 4 FAIL (exit 1)` → 恢复后回到 `5/5 PASS`。

想用 `v1.1.1` 新加的本地直连桥在 EDA 画布里实时联动，跑 `eprj3-doctor bridge --demo` 把打印的 `127.0.0.1` 链接粘进扩展 `v0.4.1` 面板就行（仅本机只读、带随机令牌）。给 AI Agent 用也补好了现成的 [`skills/eprj3-doctor/SKILL.md`](https://github.com/naixi000777/eprj3-doctor/blob/main/skills/eprj3-doctor/SKILL.md)，配合 `eprj3-doctor mcp` 的 13 个只读工具，可以先离线把板子查干净，不用一直守在客户端里点授权弹窗。

如果想在自己的工程副本上从零冻结基线，可以对公开测试样例 `tests/fixtures/typec-breath-led` 副本执行 `spec init` 与 `regression`：

```text
mkdir work
python -c "import shutil; shutil.copytree('tests/fixtures/typec-breath-led', 'work/board-before')"
eprj3-doctor baseline create ./work/board-before -o ./work/baseline.json
eprj3-doctor spec init ./work/board-before -o ./work/design-tests.json --designator J1 --lock position --lock footprint --lock no_delete --baseline ./work/baseline.json
eprj3-doctor spec validate ./work/design-tests.json
eprj3-doctor test ./work/board-before --spec ./work/design-tests.json --baseline ./work/baseline.json
```

在 `work/board-after` 副本中把 J1 的 X 坐标增加 5 个工程文件单位（位移 `0.127 mm`，超过演示容差 `0.050 mm`），再运行 `eprj3-doctor regression ./work/board-before ./work/board-after --spec ./work/design-tests.json --baseline ./work/baseline.json`：

```text
设计测试验收: FAIL  (退出码 1)
  通过 3 / 失败 1 / 未知 0 / 错误 0 / 跳过 0  (共 4)
  ✘ [FAIL] T001 position_unchanged 目标=J1 原因=position_out_of_tolerance
      实际: {"displacement_mm": 0.127, "dx_mm": 0.127, "dy_mm": 0.0, "x_mm": 5.715, "y_mm": 6.096}
      建议: 恢复连接器原始位置（位移 0.127mm 超过容差 0.050mm）
  ✔ [PASS] T002 footprint_unchanged 目标=J1 原因=footprint_unchanged
  ✔ [PASS] T003 no_unexpected_deletions 目标=* 原因=no_unexpected_deletions
  ✔ [PASS] T004 no_new_findings 目标=* 原因=no_new_findings
```

**T004“禁止新增 error”仍然 PASS，但 J1 已经偏了 0.127 mm，基线回归把这条被破坏的设计意图单独判为 FAIL。**

## 物理铜连通 E008、60 次真板 AI 压测与 10 家模型核心兼容

- **60 次真实 AI 落盘改版压测**：我们在两块公开 MIT 板上各做 30 次真实模型官方落盘改版压测。case2 拦住悄悄改坏 `5/5`、误拦 `0/20`；case3 如实公开 `v0.4.0` 放行两次 GLM 纯断路的漏检，修补 E008 后回放匹配独立 oracle `9/9`、守约 20 零误拦。
- **E008 有限几何升级**：当前 **`v1.2.0` 正式版**已原生支持任意角度旋转 `RECT/ELLIPSE/OVAL` 焊盘、闭合 `POLYGON` 焊盘、`Multi(12)` `ROUND/SLOT` 通孔、`Inner1–32` 内层铜线、`DOT ARC` 圆弧走线、`NORMAL/SUTURE` 缝合孔与已覆铜 `SOLID POUR/POURED`（含热焊盘直线辐条）；ESP32 天气站真板达 **29/29 全网建模 / 0 不可判定**，5 块野生开源大板解析误报 **34 → 0**（见 [野生大板兼容报告](https://github.com/naixi000777/eprj3-doctor/blob/main/docs/WILD_BOARD_COMPATIBILITY.md)）。
- **10 家模型核心兼容与 MCP**：DeepSeek / 智谱 GLM / Kimi / MiniMax / OpenAI / Google / Anthropic / 阿里通义 Qwen / 蚂蚁百灵 Ling / 字节豆包 Doubao 同任务卡核心路径实测 **10/10 通过**；支持 `eprj3-doctor mcp` 启动 13 个只读工具的 stdio MCP 服务。
- **5 界面统一重构**：`v1.1.1` 把在线展台、Windows 启动器、本地 Web Studio、EDA 扩展双主题面板和单文件 HTML 报告全部按 Monochrome Precision 体系重构，并修了 Studio 左栏折叠遮挡问题和浅色对比度。

## 真实嘉立创 EDA 客户端闭环：官方 CLI 导出 + 扩展广场画布定位

1. **官方 CLI 改板与制造导出闭环**：在官方嘉立创 EDA 专业版 CLI `4.1.123.e61f456f`（`HALF_OFFLINE`）上，对 MIT 公开示例板副本完成“AI 移动 12 处压焊盘丝印 → Doctor exit 0 → 刻意把 R1 移回焊盘中心触发 W001 exit 1 → 修复重开读回 exit 0 → 导出 Gerber ZIP（20,559 字节）/ BOM / PnP 并逐项核验”。

| 阶段 | 官方 API 的真实动作 | Doctor 严格检查 |
|---|---|---|
| 原始副本 | — | exit 1；12 条 W001，丝印位号压焊盘 |
| AI 清理 | 逐个移动 12 个位号丝印，保存并核对落盘 | **exit 0**；0 finding，`FULL` |
| 受控回归 | 官方 API 刻意把 R1 位号移回焊盘中心 | **exit 1**；1 条 W001，定位“丝印 R1 压到焊盘 R1:1” |
| 修复与导出 | R1 移回清晰位置，重开从磁盘读回，再调用官方制造 getter | **exit 0**；0 finding，`FULL`，随后导出成功 |

2. **原生扩展 `v0.4.1` 实机画布定位与本地直连**：扩展 **`v0.4.1`** 已正式上架 [嘉立创 EDA 扩展广场](https://jlc-ext.com/item/naixi000777/eprj3-doctor)（可在专业版扩展管理器直接搜索安装，`v1.1.1` Release 同步提供离线包；此前 `v0.3.5` 离线包 77,150 字节完成 V4.1.123 实机定位核验）。在真实 **嘉立创 EDA 专业版 V4.1.123** 中导入启用后，可直接在面板导入离线 Doctor JSON 报告：点击 `I01-J1-ANCHOR` 自动选中画布中的 **J1** 并以 **2000%** 居中（属性栏回读选中数量 1、位号 J1），点击 `E004` 纯坐标 `(520, 760) mil` 也能直接缩放定位。

## 适用边界、仓库与演示入口

EPRJ3 Doctor 是社区 MIT 开源项目（主程序 `v1.2.0` 已上线 PyPI，Windows 便携包 EXE 未代码签名；扩展 `v0.4.1` 已正式上架扩展广场，`v1.2.0` Release 同步提供离线包），只做离线设计约束与有限几何回归，投板前还是得跑嘉立创官方完整 DRC/DFM 和工艺签核。

- 开源仓库：[GitHub 开源仓库](https://github.com/naixi000777/eprj3-doctor)
- 扩展广场安装：[嘉立创 EDA 扩展广场（v0.4.1）](https://jlc-ext.com/item/naixi000777/eprj3-doctor)
- 免安装体验：[在线交互展台（免安装）](https://naixi000777.github.io/eprj3-doctor/)
- 评委速览视频：[82 秒 v1.0.0 正式版评委速览（BV1xNUXz8E4h）](https://www.bilibili.com/video/BV1xNUXz8E4h/)
- 实机闭环视频：[73 秒 v0.4.2 × 扩展 v0.3.5 实机闭环（BV1A2UjzdE5v）](https://www.bilibili.com/video/BV1A2UjzdE5v/)
- 完整使用指南：[完整项目使用指南（BV1qMUvzeEma）](https://www.bilibili.com/video/BV1qMUvzeEma/)
- 真实压测证据：[88 秒 kimi-r05 实测证据短片（BV1BMUvzeEus）](https://www.bilibili.com/video/BV1BMUvzeEus/)

欢迎拿专业版 `.eprj3` 工程副本试用，并通过仓库 Issue 模板反馈真实兼容性与误报/漏报体验（请先脱敏，勿上传未公开原理图/BOM）。

本项目参加嘉立创 EDA AI 生态热身赛工具生态赛道。**#嘉立创EDA AI生态热身赛**

<!-- 正文结束 -->
