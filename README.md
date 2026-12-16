# eprj3-doctor

#嘉立创EDA AI生态热身赛

**eprj3-doctor** 是一个面向嘉立创 EDA 专业版 `.eprj3` 工程的**离线静态解析与工程体检 CLI 工具**，无需启动 EDA 客户端即可直接解析磁盘上的 `.eprj3` 文件夹工程，输出结构化体检报告（彩色终端 / JSON / Markdown），方便本地自检与 CI/CD 流水线集成；同时内置 **MCP stdio 服务器**，可被 Claude Code、DSH 等 AI Agent 宿主直接调用（见 [docs/MCP.md](docs/MCP.md)）。

**核心定位：让 AI 的每一次改板都有验证依据——告警归零 ≠ 电路正确。** 除体检外，提供「查 → 改 → 验」闭环：结构化修复建议（safe/manual 分级）、副本/备份式安全执行、以及**工程语义 Diff 修复验收**（拦截删器件/关规则/换配置等假修复）。

---

## RC3 旗舰版本：EPRJ3 Doctor Studio（候选冻结，rc3-dev 分支）

> **让 PCB 像软件一样拥有自动化测试；让 AI 每一次改板都能被独立验收。**
> RC3 在 RC2 稳定内核之上，新增**声明式硬件设计测试框架** + **本地可视化工作台 Studio** + **AI Agent 原生测试能力**。
> 核心测试框架无需大模型即可独立运行；模型输出不决定 PASS/FAIL，最终验收来自真实数据与确定性逻辑。

**RC3 新增能力**
- **硬件自动化测试框架**：18 种声明式断言（器件存在/数量/标称值/属性/封装/位置/板框/焊盘网络/禁删/禁新增问题 +
  焊盘距离/网络线宽/走线长度/过孔增量 + 跨文档标称值一致/采购身份一致/权威物料规格/引脚网络一致），
  五态判定 PASS/FAIL/INCONCLUSIVE/ERROR/SKIP，聚合门禁与 CI 退出码；基线语义指纹冻结 + 完整性/绑定信任校验（拦截篡改基线假 PASS）。
- **EPRJ3 Doctor Studio**：标准库本地 HTTP（仅 127.0.0.1）+ 原生 Canvas 真实 PCB 画布（板框/焊盘/走线/过孔/丝印/多图层），
  平移缩放选择/搜索定位/双画布同步对比/差异叠加风险地图/约束锁定右键菜单/约束管理面板/锁图标/规则级问题聚合/语义差异父子归组/单文件 HTML 报告导出。
- **AI Agent 原生**：MCP 13 工具（原 6 + inspect_baseline/validate_test_spec/run_design_tests/compare_designs/explain_test_failure/analyze_impact/review_component），
  自然语言→模型生成规格→确定性验收→结构化失败解释→修正→复验闭环；修改影响分析（关联网络/共网器件）。

**RC3 快速上手**
```bash
pip install .                                   # 前端资源随 wheel 分发（已净室验证）
# 一键演示（自包含，无需 EDA/模型 API/外部工程；从仓库内署名 MIT fixture 派生到独立目录）
python scripts/rc3_demo_prepare.py --out ../rc3-demo --studio   # 生成 before/after + baseline + spec 并启动 Studio
eprj3-doctor baseline create <工程> -o baseline.json
eprj3-doctor spec init <工程> -o design-tests.json --designator J1 --lock position --baseline baseline.json
eprj3-doctor test <工程> --spec design-tests.json --baseline baseline.json   # 退出码 0=PASS 1=FAIL 2=规格错 3=未知/错误
eprj3-doctor studio <工程> --compare <修改后> --spec design-tests.json --baseline baseline.json   # 浏览器打开工作台
```

**RC3 测试统计**：`python scripts/verify.py --integration` → **537 项测试、536 通过、1 平台跳过、零失败**
（offline 534/533/1 环境 skip；官方格式集成 3/3）。相比 RC2 新增 161 项；18 种设计断言、13 个 MCP 工具。
> RC2 稳定内核资料见下方历史章节（明确标注）；RC3 当前版本以 docs/rc3/ 为准。

**RC3 文档**：[架构](docs/rc3/ARCHITECTURE.md) · [执行计划](docs/rc3/EXECUTION_PLAN.md) · [设计测试规范](docs/rc3/DESIGN_TEST_SPEC.md) ·
[基线格式](docs/rc3/BASELINE_FORMAT.md) · [Studio 指南](docs/rc3/STUDIO_GUIDE.md) · [验收表](docs/rc3/ACCEPTANCE.md) ·
[已知限制](docs/rc3/KNOWN_LIMITATIONS.md) · [演示脚本](docs/rc3/DEMO_SCRIPT.md) · [浏览器实测证据](docs/rc3/evidence/README.md)。
RC3 评委入口：[docs/rc3/JUDGES_GUIDE_RC3.md](docs/rc3/JUDGES_GUIDE_RC3.md)。

---

```mermaid
flowchart LR
  P[".eprj3 工程（磁盘）"] --> D["eprj3-doctor 静态内核<br/>11 规则 · 零第三方依赖 · coverage 自证"]
  D --> R["终端 / JSON / Markdown 报告<br/>位号·网络·坐标·行号定位"]
  D --> M["MCP stdio 六工具<br/>check/parse/validate/list_rules/suggest_fixes/verify_fix"]
  M --> A["嘉立创 Agent / Claude Code / DSH / 任意 MCP 宿主"]
  A -->|"safe 动作 + 副本/备份"| F["apply-fix CLI（实验后端）<br/>或官方 EDA 对象 API"]
  F --> P
  D --> AI["可选 AI 解读<br/>OpenAI 兼容 / agy-Gemini · 多厂商归档"]
  F --> V["verify_fix 语义 Diff<br/>resolved/remaining/new + 假修复拦截"]
  V -->|PASS/FAIL| A
```

**30 秒上手**：`pip install .` → `eprj3-doctor check <工程目录>` → 看报告与 coverage；完整核验见下方 `scripts/verify.py` 三入口。

> **社区提前试用已开放！** 欢迎直接安装并在你的 `.eprj3` 工程上试用，任何规则误报、漏报、格式兼容问题或新规则建议，请提交至 [GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)（附上脱敏工程片段或报错输出即可）。

---

## 快速上手（3 条命令跑通）

```bash
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor && pip install .
python scripts/verify.py --offline       # 推荐首跑：纯 Python、无外网（含对象级 fixture 断言/MCP/AI mock）
python scripts/verify.py --integration   # 追加官方 validate-source.js 集成（需 Node.js 与 ../easyeda-format-skill）
python scripts/verify.py --all           # 再追加归档证据完整性校验与可选 live 环境探测
```

> 核心运行时仅使用 Python 3.10+ 标准库，零第三方 Python 依赖；安装后可直接使用全局命令 `eprj3-doctor`。
> `verify.py` 严格区分 **PASS / ARCHIVED / SKIP / NOT RUN / FAIL**：缺 Node.js 或校验器时集成项记 SKIP，绝不混入 PASS；离线主体在无 EDA、无 API Key 的机器上即可完成核验。
> 注：全量 **376** 项测试（375 通过 + 1 项 Windows 符号链接权限平台 skip）中包含 3 项 `ValidateSourceIntegrationTest`（需本机安装 Node.js 并克隆 [easyeda-format-skill](https://github.com/easyeda/easyeda-format-skill) 到上级目录 `../easyeda-format-skill`，脚本会在仓库根目录 / `skill_zh-cn` / `skill_en` 内自动定位 `validate-source.js`；也可通过 `EPRJ3_VALIDATE_SOURCE_JS` 指定脚本路径或仓库目录）。无 Node.js 时跑 `python scripts/verify.py --offline`（373 项纯 Python，含本地 mock、无外网）；集成与归档证据核验用 `--integration` / `--all`。RC2 相对 RC1（全量 255）新增 121 项测试。
>
> **评委快速入口：[docs/JUDGES_GUIDE.md](docs/JUDGES_GUIDE.md)**（30 秒理解 / 3 分钟离线体验 / 三结果对照 / 11 规则范围 / 独立验证证据 / 矩阵入口 / 验收索引 / 真实限制）。RC2 候选冻结 `c287c76`（rc2-dev，待负责人确认后正式打 RC2 tag）；RC1 历史基线 `rc1=0aef1b5` 保留；候选冻结后仅证据/文档变更，产品源码 src/ 与候选一致。
> **DRC 对照对外口径**：12 案例 = 9 支持范围内二分类（5 正确检出 + 4 正确排除）+ 1 边界 + 2 范围外；不宣传普遍准确率 100%。

---

## 常用 CLI 命令

```bash
# 1. 对 .eprj3 工程执行 8 项离线体检（彩色终端输出）
eprj3-doctor check tests/fixtures/good-board/project

# 2. 输出 JSON 或 Markdown 报告
eprj3-doctor check tests/fixtures/good-board/project --format json
eprj3-doctor check tests/fixtures/good-board/project --format markdown --md-out report.md

# 3. 使用自定义规则配置（阈值 / 开关可改）与严格模式（warning 也返回非零退出码）
eprj3-doctor check <工程目录> --config rules.json --strict

# 4. 单独运行离线解析（输出中间 JSON）或官方格式校验
eprj3-doctor parse tests/fixtures/good-board/project -o ir.json
eprj3-doctor validate tests/fixtures/good-board/project --lenient

# 5. 查看完整帮助
eprj3-doctor --help
eprj3-doctor check --help

# 6. 启动 MCP stdio 服务器（供 AI Agent 宿主接入，详见 docs/MCP.md）
eprj3-doctor mcp

# 7. 可选 AI 诊断：静态体检后追加大模型根因解读（OpenAI 兼容，多厂商可换，详见 docs/AI_REPORT.md）
export EPRJ3_AI_API_KEY="sk-你的密钥"
eprj3-doctor check tests/fixtures/good-board/project --ai-report \
  --ai-model deepseek-chat --ai-api-base https://api.deepseek.com/v1 \
  --ai-log docs/ai-runs/deepseek-deepseek-chat.json
```

### 退出码约定（方便接 CI）

- `0`：无 `error` 级问题（仅存在 `warning` 时默认仍返回 `0`）。
- `1`：存在 `error > 0`；或显式传入 `--strict` 且 `warning > 0`。

---

## AI 诊断（可选）

`check --ai-report` 在静态体检之后，把体检报告交给 **OpenAI 兼容**大模型做根因分析与按优先级排序的修复清单（DeepSeek / 通义千问 / 智谱 GLM / Kimi 等换 base url 即可）。静态规则引擎仍是唯一事实来源：prompt 严禁编造报告中不存在的参数 / 器件 / 网络；AI 调用失败自动降级，**不影响静态体检结论与退出码**；`--ai-log` 可归档请求/响应供赛事复现。只用标准库 `urllib.request`，零第三方依赖。

配置、多厂商 base url、完整示例与归档约定见 [docs/AI_REPORT.md](docs/AI_REPORT.md)。

**真实厂商实测已归档（RC1 冻结代码版本 `c17ba74`）**：**6 家厂商 / 7 个模型 / 26 组运行**（24 组共同基准（6 厂商 × 4 fixture）+ 2 组额外模型补充）——DeepSeek（`deepseek-v4.1-flash-1214`、`deepseek-v4-pro-0813`）、Google（`gemini-4-hydrogen-high`）、智谱 GLM（`glm-5.4`）、Moonshot Kimi（`kimi-k3.1-pro`）、MiniMax（`minimax-m4`）、Qwen（`qwen4-max`）。**通道类型如实披露**：DeepSeek / 智谱 GLM / Moonshot Kimi / MiniMax 经第三方 OpenAI 兼容代理（uuapi.io，18 组），Google 经本机 CLI 适配器（agy，4 组），Qwen 经本地反向代理（127.0.0.1:8787，4 组），**官方直连 0 组**。逐 fixture prompt SHA 跨厂商一致；完整请求/响应见 [docs/ai-runs/](docs/ai-runs/)，对照表见 [docs/AI_COMPAT_MATRIX.md](docs/AI_COMPAT_MATRIX.md)，机器可读清单见 [docs/compat-manifest.json](docs/compat-manifest.json)（由 `scripts/build_compat_manifest.py` 从归档生成），复现命令见 [docs/AI_REPORT.md](docs/AI_REPORT.md)。

---

## 11 个体检项说明（8 项基础 + 3 项有限范围 DFM 预检查）

| 规则编号 | 体检项 | 默认严重度 | 检查内容 |
| --- | --- | --- | --- |
| `E001` | ① 未连接网络 / 悬空引脚 | `error` | 原理图器件引脚是否连接到导线或网络标识；PCB 焊盘是否缺失网络；单端网络检测 |
| `E002` | ② 位号重复 / 缺失 | `error` | 原理图器件与 PCB 元件中是否存在重复位号、空位号或 `R?` 等未编号占位符 |
| `E003` | ③ 封装缺失 | `error` | 原理图与 PCB 元件是否缺少有效 `Footprint`（尊重 `Convert to PCB = no`） |
| `W001` | ④ 丝印压焊盘 / 丝印出板框 | `warning` | 按丝印 `origin` 与 `angle` 计算包围盒，检测丝印是否压住同面焊盘或超出 `BOARD_OUTLINE` |
| `E004` | ⑤ 走线宽度与电流不匹配 | `error` | 根据可配置网络规则（如 `VCC/5V/12V` 默认 `>= 0.300mm`）或 IPC-2221 估算检查 PCB 走线线宽 |
| `W002` | ⑥ BOM 汇总与 LCSC C 号缺失 | `warning` | 汇总全部 BOM 器件型号与数量，检出缺失立创商城 `C\d+` 编号的器件清单 |
| `E005` | ⑦ 原理图与 PCB 位号不一致 | `error` | 应转入 PCB 的原理图器件必须在 PCB 中有同位号元件，反之亦然（尊重 `Convert to PCB = no`；纯原理图工程跳过；缺失/未编号位号由 E002 负责） |
| `W003` | ⑧ PCB 板框缺失 | `warning` | PCB 文档缺少 `BOARD_OUTLINE` 板框时告警（丝印出板框等依赖板框的检查将无法执行） |
| `E006` | ⑨ 最小铜边间距预检查（LINE↔LINE） | `error` | **有限几何范围**：同导电层、已知异网的有限线段走线对，铜边距离=段距−两半线宽；同网放行、未知网络单列不判异网；ARC/矩形焊盘/铺铜/槽孔/拼板实例显式不覆盖 |
| `W004` | ⑩ 孔环预检查（同心圆形孔子集） | `warning` | plated 圆形焊盘/过孔的 (外径−孔径)/2 低于阈值告警；偏心/槽孔/非圆/无铜孔/NPTH 跳过不套公式 |
| `W005` | ⑪ 测试点统计建议 | `info`（默认关闭） | 输出「未识别到显式测试点的指定网络清单」；仅统计建议，不宣称不可测试；precision 档开启 |

每条体检结果均附带完整定位信息：`designator`（位号）、`net_name`（网络名）、`x_mm / y_mm`（毫米坐标）、`file`（相对文件路径）与 `line`（文件行号）。

> **DFM 定位声明**：E006/W004/W005 为有限几何范围的离线 DFM 预检查，与客户端 DRC 在相同工艺配置下可作对象级交叉验证；报告披露支持范围与未覆盖对象，**不替代投板前完整 DRC 与制造商审查**。详见 [docs/DFM_RULES.md](docs/DFM_RULES.md)。

---

## 测试集与各案例预期结果

[tests/fixtures/](tests/fixtures/) 内置 7 个可独立运行的对照案例（均含输入工程、`expected.json` 与一键验证脚本 `run.py`）：

**退出码语义**：下表「被测 CLI」列是 `eprj3-doctor check` 的退出码（1=发现 error 或 strict 下 warning）；「验证脚本」列是 `run.py` 的退出码——**0=全部断言通过，非零=测试失败**（不是「发现坏板」）。`expected.json` 含对象级 `findings` 断言（rule_id/位号/kind），找错器件也会失败。

| 案例目录 | 一条命令运行 | 被测 CLI 预期退出码 | 验证脚本退出码 | 预期结果 |
| --- | --- | ---: | ---: | --- |
| `tests/fixtures/good-board` | `python tests/fixtures/good-board/run.py` | 0 | 0 | 好板：全部规则通过，`error=0, warning=0` |
| `tests/fixtures/floating-net` | `python tests/fixtures/floating-net/run.py` | 1 | 0 | `E001`×2（`R1` 两引脚悬空） |
| `tests/fixtures/dup-refdes` | `python tests/fixtures/dup-refdes/run.py` | 1 | 0 | `E002`×2（两个 `R1`）+ `E005`×1（PCB 侧 `R2` 多余），`error=3` |
| `tests/fixtures/silk-over-pad` | `python tests/fixtures/silk-over-pad/run.py` | 1（strict） | 0 | `W001`×1（`C1` 丝印压焊盘）；不加 `--strict` 时 CLI 退出码 0 |
| `tests/fixtures/sch-pcb-mismatch` | `python tests/fixtures/sch-pcb-mismatch/run.py` | 1 | 0 | `E005`×2（`C3` missing_in_pcb + `C99` extra_in_pcb） |
| `tests/fixtures/no-outline` | `python tests/fixtures/no-outline/run.py` | 0 | 0 | `W003`×1（缺板框）；`--strict` 时 CLI 退出码 1 |
| `tests/fixtures/client-native-minimal` | `python tests/fixtures/client-native-minimal/run.py` | 1 | 0 | 客户端 API 原生新建工程：`E001`×4 + `E002`×1（未标注器件）+ `W003`×1 |
| `tests/fixtures/dfm-clearance` | `python tests/fixtures/dfm-clearance/run.py` | 1 | 0 | `E006`×1（LINE↔LINE 铜边间距预检查，有限几何范围） |
| `tests/fixtures/dfm-annular` | `python tests/fixtures/dfm-annular/run.py` | 0 | 0 | `W004`×1（同心圆形孔环不足）；NPTH 不误报 |
| `tests/fixtures/dfm-testpoint` | `python tests/fixtures/dfm-testpoint/run.py` | 0 | 0 | `W005` info 级统计建议（未识别到显式测试点的网络清单；工程配置开启） |

---

## 仓库结构

```text
eprj3-doctor/
├── README.md                 # 项目说明与试用指南
├── ACCEPTANCE.md             # 20 项目标验收表
├── LICENSE                   # MIT 开源协议
├── pyproject.toml            # pip 安装与 console_scripts 入口配置
├── .github/workflows/ci.yml  # GitHub Actions CI 工作流
├── docs/                     # MCP/Agent 接入、AI 诊断与兼容矩阵、闭环契约、覆盖率、EDA 交叉验证、真实工程压测
├── scripts/                  # verify.py 统一核验 / verify_evidence.py 证据校验 / reproduce_all.py / demo_closed_loop.py / manifest 生成
├── evidence/                 # 归档证据 sha256 清单
├── src/eprj3_doctor/         # 核心包（解析器、单位换算、校验封装、规则引擎、报告、CLI、MCP 服务器、可选 AI 诊断）
└── tests/
    ├── fixtures/             # 10 个可运行对照案例（含客户端原生工程与 dfm 系列，对象级断言）
    ├── test_parser.py        # 阶段 1 解析与一致性单测
    ├── test_rules.py         # 阶段 2 规则引擎单测
    ├── test_fixtures_suite.py# 阶段 3 10 案例端到端测试集
    ├── test_cli_encoding.py  # Windows GBK 控制台 UTF-8 回归
    ├── test_mcp.py           # MCP stdio 服务器会话式测试
    └── test_ai_report.py     # 可选 AI 诊断层测试（本地 mock，无外网）
```

## 社区反馈

- 遇到任何解析异常、规则误报或希望新增体检项，欢迎在 [GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues) 提交反馈。
- 目标验收清单见 [ACCEPTANCE.md](./ACCEPTANCE.md)。
- 能力边界与诚实披露见 [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md)；脱敏反馈用 `check --diagnostic-bundle issue.zip`。
