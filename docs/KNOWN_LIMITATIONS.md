# 已知局限与适用范围

> 本文与报告中的 `coverage` 字段（[docs/COVERAGE.md](COVERAGE.md)）配合：报告标注当次检查的覆盖范围，本文说明已知能力边界。

## 1. 解析覆盖边界
- 仅支持**已验证的嘉立创 EDA 专业版 V3 文件夹工程**（.eprj3 索引 + sch/pcb/panel 源文件）；云端工程、2.x JSON 行格式、加密/私有化变体不在覆盖内。
- 铺铜（FILL/铜区）与热焊盘不在 E006 间距、E004 载流及 `verify_fix` 语义 Diff 覆盖范围内（仅 E008 在 `v1.0.0` 支持实心已覆铜 `SOLID POUR/POURED` 建图）。
- ARC 板框、RECT 板框、R 路径旋转 bbox 未实现（真实压测 5 工程未触发；列为待办）。
- 畸形数值字段降级为 warning 并记入 parse_warnings/skipped_objects，不崩溃但**该对象相关检查记 NA**。
- 末行无行尾终止符的删除标记（`...||`）被记为 head_parse_error_records（单列，不计 unknown）；good-board 仍 FULL，局限在 COVERAGE.md §6 披露。
- 碎片化开放 POLY 板框合并为并集 bbox（带 fragment_count 溯源）；合并是近似，非精确轮廓。

## 2. 规则语义边界
- **E001 悬空检测**：已实现显式 `NO_CONNECT` 引脚豁免（见 [NC_AND_MULTIBOARD.md](NC_AND_MULTIBOARD.md)）；隐藏电源引脚、多单元器件、层次网络/总线/Net Port 的完整语义尚未覆盖，当前把「未连导线/网络标识/同坐标引脚且无 NC 标记」判悬空，真实设计中可能存在正常例外，严重度 error 的适用性欢迎反馈校准。
- **E002/E005 位号作用域**：已按 `.eprj3` 的 `board_uuid` 实现板级作用域隔离（见 [NC_AND_MULTIBOARD.md](NC_AND_MULTIBOARD.md)）；当板关联缺失或不明时，保守退化为按单页/单 PCB 分组并将 `coverage_status` 降为 `PARTIAL`，不作跨板误比。
- **E004 线宽/载流**：网络名匹配（VCC/5V…）仅为**用户配置的策略提醒**（width_policy_violation）；IPC-2221 估算（estimated_ampacity_warning）依赖铜厚/温升假设，名称不代表真实电流；缺电流/铜厚/温升依据时记 insufficient_input 语义（extra.violation_kind 区分）。
- **E006/W004/W005**：有限几何范围预检查/同心孔子集/统计建议，见 docs/DFM_RULES.md 不覆盖声明；不替代投板前完整 DRC 与制造商审查。**v0.3.2 已校准两类边界**：报告间隔与阈值相差在 0.0005mm（报告显示 0.001mm 的半显示步长）内时不报 E006；短于 0.002mm 的近零 LINE 源片段不参与 E006（官方 4.1.123 运行时未加载相应四个 0.001016–0.001626mm 片段）。更深的真实间距不足仍会报告。公开原生工程重跑见 [OFFICIAL_DRC_BENCHMARK.md](OFFICIAL_DRC_BENCHMARK.md)：主样本门禁粗一致率仍为 8/12=66.7%；E006 候选由 v0.3.1 的 47 降为 **0**，官方 Track↔Track 正例同为 0，误报率分母为零不可估计。该结果不证明 E006 等同官方、召回率或整体正确率；新增/其它工程或其它客户端版本的边界行为仍需实测。
- **E007 未布线网络（v0.4.1 随包提供）**：仅覆盖同一 PCB 已知网络、≥2 个已分配网络的铜焊盘、且没有任何带该网络的 LINE/ARC/VIA 的保守下限；默认 `enabled=false`，公开样例配置启用。只要已有任一布线对象就不下结论，故不断言端到端连通、未落焊盘、错层、断线、铺铜、铜皮完整性或制造签核；通过 E007 或未启用该规则都不能当作完整连通性证明。范围与真实样例见 [DFM_RULES.md](DFM_RULES.md) 与 [examples/unrouted-typec-555](../examples/unrouted-typec-555/README.md)。
- **E008 物理连通（v0.4.1 随包提供；v0.4.2 增加旋转焊盘与 Inner1–32 内层铜线；v1.0.0 正式版完整包含 DOT 圆弧与 SOLID POUR/POURED 铜皮支持）**：只对同一 PCB、已布线且全部同网对象可完整建模的多焊盘网络建图。当前版本支持层 Top(1)/Bottom(2)/Inner1–32(15–46) 铜层的 `LINE`、两点圆弧 `DOT` `ARC`、带实心填充 `POURED` 结果的 `SOLID` `POUR`（按奇偶规则与独立 `pourFill` 铜岛建图）、圆形 `NORMAL` 全贯通 `VIA` 及任意有限旋转角（逆时针世界系）的无孔 `RECT`、`ELLIPSE`、`OVAL` SMD 焊盘；电镀、`pad_type=NORMAL`、`layer_id=Multi(12)`、圆形 `ROUND` 钻孔且外铜为任意有限旋转角 `RECT`/`ELLIPSE`/`OVAL` 的通孔焊盘以完整外铜实心轮廓贯通 Top/Bottom 与 Inner1–32 参与同网接触，孔壁不单独扣除，与既有贯通 `VIA` 同口径；钻孔须完整位于外铜内。`CENT`/未知 `ARC`、未覆铜 `POUR`（无 `POURED`）、非实心/描边网格覆铜、`POURED` 单位或边界不匹配、`POLY`/`FILL`、`POLYGON`/未知异形、缺失或非有限旋转角、槽孔或非圆孔、非 `Multi(12)` 或父层不明的有孔焊盘、圆角/偏移超容差/特殊焊盘、盲埋孔、非铜层线或任何未知带网铜对象仍会使整网列入不可判定，不输出断路 finding，也不计入已检查。`executed` 仅表示该保守子集完成；E008 不检查异网间距或短路，不覆盖器件内部导通、制造孔铜、热/电气/EMC 或完整 DRC。默认 `enabled=false`；推荐门禁必须带配置启用 E007/E008，真实布线样例见 [routed-emc-good](../examples/routed-emc-good/README.md)。对第二次公开板的 30 个落盘交付只读回放（v0.4.1 已发布包基准）：每轮 20 网完整建图、25 个不可判定对象，E008 报出 3 轮 9 条断路并逐项匹配独立 oracle，20 个守约解零新增；v0.4.2 在原始天气站板上完整建模 26 网（11 个不可判定对象），v1.0.0 将 L1/L2 `POUR`+`POURED` 纳入建模后不可判定对象进一步降至 9 个，v1.2.0 补齐闭合原生 `POLYGON` 焊盘与电镀 `Multi(12)` `SLOT` 槽孔通孔焊盘后，ESP32 天气站原板达 **29/29 全网建模 / 0 不可判定 / 0 finding**（另支持 `SUTURE` 缝合孔与实心覆铜热焊盘直线辐条；背面贴片器件 `comp.layer_id==2` 与 `TEARDROP` 泪滴对象仍保守披露为 `indeterminate`，详见 [WILD_BOARD_COMPATIBILITY.md](WILD_BOARD_COMPATIBILITY.md)）。v0.4.0 原包保持原字节，其每轮 8 网/44 对象/0 E008 finding 与放行 GLM 两次的漏检记录继续冻结。
- **W001 丝印包围盒**：按字数×字号估算文本宽度，非真实字形轮廓；旋转按 origin+angle 变换包围盒，保守近似。

## 3. 修复与验证边界
- apply-fix 仅 safe 动作（丝印平移/线宽加宽/位号分配），**副本输出或强制备份**；位号分配后需人工同步 PCB（否则 E005，前置条件已声明）。
- 直接文本修改为实验后端；正式写入后端以官方对象 API 探针结论为准（EDA_CROSSCHECK §14）。
- verify_fix 语义 Diff 覆盖 PCB 侧拓扑/对象/丝印；**原理图连通性（引脚→网络映射）不在 IR**，sch 侧语义变化仅覆盖器件增删/位号/封装属性。
- round-trip 容差为建议初始值（坐标 0.001mm 等），非嘉立创官方精度承诺；空操作对照抖动基线见 EDA_CROSSCHECK §15。

## 4. AI 层边界
- 系统 prompt 反幻觉是**约束而非保证**；事后事实校验 scripts/validate_ai_runs.py 对归档输出做位号/网络越界检查（示例性引用单独标注）。
- 静态结论与退出码永不依赖模型；AI 调用失败只降级到确定性报告。AI 诊断是可选辅助，不替代官方 DRC/DFM、电气确认或人工复核。
- temperature=0 不保证逐字复现，也不保证所有模型都能自然结束。v0.3.1 的 `--ai-report` 当前不透传 `max_tokens`；要求显式输出预算的渠道可能超时或返回异常。各模型按不同输出预算、上下文窗口与推理开销计费，不能把一次调用的行为外推到同厂商其他模型。
- 模型兼容口径分两层：核心断言/回归路径见 [MODEL_CORE_COMPATIBILITY.md](MODEL_CORE_COMPATIBILITY.md)（10 家厂商、10 个模型 10/10 核心通过，不调用 `--ai-report`）；可选 `--ai-report` 解读层见 [MODEL_COMPATIBILITY.md](MODEL_COMPATIBILITY.md)（v0.3.1 实测 7 家 28 份脱敏日志与质量备注）。
- 历史 RC2/RC1 的 agy 身份链、重放记录与归档只用于追溯，见[历史归档](history/README.md)；不再用作当前模型矩阵或当前版本兼容结论。

## 5. 第三方工程复现边界
- 真实工程不 vendor 进 MIT 仓库（许可证不兼容）；docs/real-projects-manifest.json 提供 source_url/pinned revision/license/retrieved_at/project_tree_sha256/复现命令；评委自行克隆核对哈希后复现。
- 需登录/不可再分发/版本无法固定的案例标为**外部实测记录**，并附自造最小回归 fixture（tests/fixtures/real-boundary-*）。
- 报告匿名化聚合、不挂人；二次公开单独征得同意。

## 6. 隐私与安全
- MCP 全工具只读；可选 EPRJ3_MCP_ALLOWED_ROOTS 允许根 + 符号链接越界拒绝 + 单文件 64MB 上限。
- 工程内文本字段一律按数据处理，不拼入有指令权的 AI 消息；AI 诊断默认关闭。
- 脱敏诊断包 --diagnostic-bundle 默认去除路径/用户名/工程名/网络名/位号/型号/BOM/坐标；写包后打印清单供预览。
- API key 仅环境变量；归档/日志/示例零密钥（每次运行扫描断言）。

## 7. 发行、客户端与证据口径
- **开源正式版与未代码签名说明：** 主产品 v1.2.0 为 GitHub 开源正式版（Windows 两 EXE 为 `NotSigned`、无受信时间戳，未完成独立干净 Windows 10/11 VM 端到端验收）；历史 v0.4.2 及更早版本与独立扩展 GitHub Release `lceda-v0.3.5` 为 unsigned prerelease，扩展 v0.4.1 已正式上架[嘉立创 EDA 扩展广场](https://jlc-ext.com/item/naixi000777/eprj3-doctor)。不是签名版或独立第三方认证。
- **独立扩展的有限实机范围：** v0.3.5 已在本机嘉立创 EDA 专业版 V4.1.123 上完成 `.eext` 导入启用、离线 `regression`/`check` JSON 报告读取（原生 `#32770` 文件框）、`J1` 器件选中回读与 `E004` `(520, 760) mil` 纯坐标 `2000%` 缩放定位核验，见 [v0.3.5 证据](../extensions/lceda/docs/evidence-v0.3.5/README.md)；历史 v0.3.3 单板冒烟见 [v0.3.3 证据](../extensions/lceda/docs/evidence-v0.3.3/README.md)。扩展 v0.4.1（[扩展广场页](https://jlc-ext.com/item/naixi000777/eprj3-doctor)）在 v0.3.5/v0.3.7 离线定位基础上新增本地直连桥与 Monochrome Precision 双主题面板。仍不能外推到其他 EDA 版本、多板跨切矩阵、独立干净 VM 或主产品核心认证。
- **官方 CLI 闭环已有实测，但仍限范围：** 早期合成样例空返/超时的根因已定位为 headless 后 PCB 文档尚未就绪；显式 `openDocument` + `waitForDocumentReady` 后，实际闭环与三类制造导出已跑通并独立重跑，见 [OFFICIAL_CLI_LOOP.md](OFFICIAL_CLI_LOOP.md)。仍限本机 Windows、`4.1.123.e61f456f`、`HALF_OFFLINE`、已可用 bridge；不称冷启动验证、官方联合、上游采用或可投产签核。官方保存会规范化工程字节，Gerber/ZIP 含时间戳，不将跨运行哈希不同当失败；EMC 示例的 BOM 字段稀疏。
- **Project REAL：** 属于内部研究展示，依赖未公开的运行过程与材料，**不可全量复现**，正式最终 JSON 待产出；不把它当作独立第三方结果、完整统计或当前模型兼容证据。机器人/Agent 的改动、误报、返工与未采纳结果均保留相应边界。
- **自动修复范围：** `apply-fix` 仅覆盖已文档化的窄范围 safe 动作，输出副本或强制备份，改后仍需复检与人工核对；它不是通用自动改板，也不保证消除全部问题。
- **历史不追溯清零：** 旧标签、Release、附件和 Git 历史不重写；旧样例许可/隐私事项（例如 v0.2.1 当时 11 个旧派生目录/265 个文件、历史 rc3 14 张 PNG 等）未撤回，不称已清偿，详见[历史索引](history/README.md)、[第三方来源说明](legal/THIRD_PARTY_PROVENANCE.md)和[证据入口](../evidence/README.md)。v0.3.1 的精确资产哈希、CI 与逐项验收见 [ACCEPTANCE.md](../ACCEPTANCE.md) 和[版本状态](RELEASE_STATUS.md)。
