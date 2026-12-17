# 竞赛发行质量门测试计划（发布前历史记录）

> **归档说明：** 本计划记录 CC1 正式实测与发行前内部质量门的检查设计；下文“真实状态 NOT_RUN_FINAL_VERSION”“等待授权”等只描述当时内部准备阶段，不是 CC1 最终结果。CC1 正式兼容性见 [CC1 多模型实测](../../cc1-matrix/README.md)，最终产品与发布状态见[目标验收表](../product/ACCEPTANCE_TABLE.md)。

> 状态口径见 QUALITY_GATE.md §4。本计划描述**检查项与预期**；真实执行结果以
> `<LAB_DIR>/test-results/qa/qa-*.json` 与内部报告为准。

## A 源码身份（offline 组）

| ID | 检查 | 预期 |
|---|---|---|
| A1 | base commit 核对 | HEAD==公开基线 RC3 commit，HEAD:src==RC3 src tree（整合阶段禁止 commit） |
| A2 | git 未提交状态枚举 | 全部改动落在所有权授权范围；无删除；范围外改动=FAIL |
| A3 | 源码输入指纹（哈希树） | 排除生成物/缓存/自引用清单；相对基线的变化仅共享层三文件、授权错误提示修复或已授权迁移根；其余产品源码变化=FAIL |
| A4 | 新增文件完整性/生成物排除 | 未跟踪文件中无 wheel/exe/eext/zip/node_modules/venv 等；本地构建缓存必须被 .gitignore 覆盖 |
| A5 | 版本追溯 | pyproject==`__init__`==0.1.0；index.html 引用 app.js/style.css，app.js 引用 canvas.js（ES module）且文件齐备 |
| A6 | 合入身份核验（仅 final-candidate 且门禁已开） | 批准补丁 SHA256 重算一致；批准清单 src/tests 逐文件哈希一致；studio.py 合并结果与独立预演字节一致 |

## B 安装分发（offline 组 + windows/extension 组）

| ID | 检查 | 预期 |
|---|---|---|
| B1 | 声明核对 | requires-python==">=3.10"，dependencies==[] |
| B2 | 实际 import 扫描 | 核心 src 仅 stdlib+eprj3_doctor；构建/宿主层依赖须为本地模块或 requirements-build.txt 声明；未声明第三方=FAIL |
| B3 | wheel 实际构建 | `python -m pip wheel --no-deps -w <LAB_DIR>/wheelhouse .` 成功（`build` 模块缺失不安装它）；记录 SHA256 |
| B4 | 全新 venv | 每轮重建 `<LAB_DIR>/venvs/qa-wheel`；`--no-index --no-deps` 安装；pip list 仅 pip/setuptools/wheel/eprj3-doctor |
| B5 | 隔离 CLI + 全局旧包防护 | 仓库外 cwd + 清空 PYTHONPATH + PYTHONNOUSERSITE=1：module 入口与 Scripts exe `--version`==`eprj3-doctor 0.1.0`；**`eprj3_doctor.__file__` 必须位于全新 venv 内**，实际路径写入 JSON |
| B6 | MCP stdio | 最小 JSON-RPC 客户端：initialize 协商、serverInfo.version、必需 4 工具⊆实际工具集、好板 passed、坏板 isError+E005、ping、未知 method -32601、stdout 纯 JSON、EOF 退出 0 |
| B7 | 静态资源 | 安装态 studio_static 四件齐备非空且与源码哈希一致 |
| B8 | 中文空格路径 | 实验目录下「中文 空格工程」副本：CLI 与 MCP 均正常且好板结论不变 |
| B9 | MCP 信任绑定 | 正常绑定 run_design_tests overall=PASS；错误绑定（替换基线）overall=ERROR（真实 stdio） |
| W0–W8 | Windows ZIP | 就位才执行；结构/CRC/LICENSE/NOTICES/门禁声明；哈希对照登记身份；运行时无绝对路径依赖；最小 PATH CLI 抽测；回归证据复核；浏览器回退；干净 VM=SIMULATED；统一核心新包七B 抽测 |
| X0–X4 | .eext | 就位才执行；SHA256 冻结身份；extension.json/uuid/version 0.3.1/dist/index.js；X4 复核重建等价与验收复跑。**能力边界**：轻量 TS 检查非完整 Python 引擎、无全部 18 断言、未与 Windows 完整联动、companion 仅原型 |
| M1–M4 | 兼容性准备（offline，惰性 subprocess） | 样例哈希 --verify exit 0；--selftest exit 0（SELFTEST/MOCK 不计实测）；--live 拒绝 exit 3 零付费调用；真实状态 NOT_RUN_FINAL_VERSION |

## C 用户体验（offline C1–C4 + integration C5–C16/I3）

| ID | 场景 | 自动化方式 | 预期 |
|---|---|---|---|
| C1 | 三案例预期结果 | 安装态 CLI + expected.json | good-board exit0/0/0；sch-pcb-mismatch exit1/E005；silk-over-pad strict exit1/W001 |
| C2 | 错误目录/空/损坏工程 | CLI 实测 | 非零退出、绝不输出 passed 报告 |
| C3 | 错误输入优雅报错 | CLI stderr 检查 | 可识别中文错误信息、无未处理 traceback（基线若 traceback 如实 FAIL；最小修复后重验） |
| C4/C14 | 原工程哈希不变 | 执行前后全树 SHA256 | fixture 工程零改动 |
| C5 | 无工程启动 | CLI `studio` 无参 + 裸启动（无规格/基线） | 无参 exit2 明确报错；裸启动 spec/results 均 null |
| C6 | 真实画布数据 | /api/state IR | pads/tracks/board_outlines>0，doc 计数>0，schematics 非空 |
| C7 | 体检真实 findings | /api/state.inspection vs CLI | findings 数与 CLI 一致 |
| C8 | 生成规格→运行 | /api/spec/generate→validate→run | 规格合法；计数↔总判定确定性一致；good-board 对自家基线期望 PASS |
| C9 | 导出 HTML↔JSON | /api/export/html 嵌入 JSON | counts/overall/逐条 id+status 与 /api/run 一致 |
| C10 | 修改规格后结果失效 | /api/spec/save 修改版 | state.results 必须 null |
| C11 | 取消编辑/外层校验无副作用 | /api/spec/validate 非法规格 | 拒绝且规格文件字节不变、不产生结果 |
| C12 | 切换工程不残留 | 重启/切换至 silk-over-pad | root 已切换、results/spec null、W001 warning≥1 |
| C13 | 退出后端口释放 | terminate 后 connect_ex | 端口拒绝连接 |
| C15 | GUI-only（画布渲染/点击/WebView2） | 不自动化 | INCONCLUSIVE/MANUAL，以真实 DOM 回归与截图为准 |
| C16 | 无工程参数启动 | CLI | exit2 + argparse 明确报错 |
| I3 | 外层校验无副作用 | 安装态 CLI validate（Node） | 工程哈希不变 + 退出码↔ok 语义一致 + 报告结构有效。good-board 非格式零错误 fixture（实测 error/warning 如实记录，不得宣称零错误）；格式干净最小 fixture 属批准快照核验项，缺失列合入后补齐，本轮不自行构造 |

## D 核心可信度（real 组 R1，门禁约束）

用例清单见 `CORE_RELIABILITY_CASES.md`（CR-01…CR-12）。门禁未开期间**只准备计划与用例，
不执行、不重写可靠性实现**。门禁开启后以批准快照在隔离目录用安装态 wheel 执行，
与独立技术复验证据逐项核对；判定目标=正确且可解释，**不得全 PASS**。

## E 真实工程回归（real 组 R2，门禁约束）

接收冻结工程清单（来源 `<ACCEPTANCE_DIR>/REAL*` 与真实实验目录，只读复制到实验目录）：

1. 3 条基线工程 + 基线 JSON 与 semantic_sha256 记录；
2. 6 份首次交付副本（R01-T01…R06-T06）；
3. 4 份 A/B 复核副本（R03-T03A/B、R06-T06A/B）；
4. 独立反例（conflict/inverse/emptySP/emptyMP/emptyVal/nullSP/wrong-board/multi-drop 等，
   人工构造反例**不计入**十次自然实验统计）；
5. 冻结证据 ZIP SHA256 接收核验（R3）；
6. 判定目标：**正确且可解释**，不是全 PASS——新核心首轮 85→75P/8F/2I、十次严格整体
   8 FAIL/2 INCONCLUSIVE 为独立复验事实；T05 保守失败保留；逐 run 与独立复验证据核对；
7. 不重跑 AI 实验、不改冻结原始；含本机物料快照路径的规格仅限本地内部验收。

## F 公开质量（documentation + release-artifacts 组）

链接/图片存在性（相对路径）、展示图片非空、发行包命名、版本号一致性、
LICENSE/THIRD_PARTY_NOTICES、开发机路径（工作区根/用户目录模式）、API 密钥模式、
私钥块、大体积依赖目录/临时工程副本混入源码树、仅本机存在的虚假复现依赖、
**中性化**（内部角色名/决定编号/内部验收对话/过程词不得进入公开文档）。
扫描范围：根 README + docs/final（qa/ 内部文档除外）+ docs/project-real + 发行产物文本条目。
历史 RC3 文档不在公开面扫描范围。冻结已验收产物内的疑点标 INCONCLUSIVE 待裁决，不擅自改冻结包。

补充约定：根 README 草稿按根放置校验链接；扩展公开洁净度跟进范围内的路径/断链记已知跟进
（INCONCLUSIVE，待复扫报告复核归零）；release-artifacts 核验预集成隔离（绝不混入最终附件集），
最终附件集未就位项 NOT_RUN。
