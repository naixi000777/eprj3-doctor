# 竞赛发行统一质量门（发布前历史记录）

> **归档说明：** 本页记录发布前内部质量门的设计与阶段语义，属于冻结工程记录。“兼容性准备”“NOT_RUN_FINAL_VERSION”“门禁未开”等只描述当时阶段，不是 CC1 正式结果；CC1 已完成 7 家参测、6 家完整通过，见 [CC1 多模型实测](../../cc1-matrix/README.md)。

> 入口 `scripts/verify_competition_release.py`，分组实现 `scripts/competition/`
> （**不含模型矩阵子目录**，入口不在模块加载期 import 它，对其仅惰性 subprocess 调用）。
> 仅 Python 标准库；零第三方运行时依赖；不触发任何付费模型调用。
>
> **路径参数化约定**：本目录公开面文档用 `<REPO_ROOT>`（整合工作树）、`<LAB_DIR>`
> （整合实验目录，不随仓库分发）、`<ACCEPTANCE_DIR>`（独立验收资产根，**内部验收资产，
> 不随仓库分发**）、`<WORKSPACE_ROOT>`（开发工作区根）占位；本机实际值见每轮 JSON 的
> environment/repo/lab_dir 字段。内部报告（handoff/test-results）可保留绝对路径。

## 1. 用法

```powershell
cd <REPO_ROOT>
# 预集成全组
python scripts/verify_competition_release.py --phase pre-integration
# 选组
python scripts/verify_competition_release.py --phase pre-integration --groups offline,integration
# 指定 JSON 输出与实验目录
python scripts/verify_competition_release.py --phase pre-integration --json <LAB_DIR>/test-results/qa/result.json --lab-dir <LAB_DIR>
# 最终候选（核心门禁未开时拒绝裁决：BLOCKED，退出码 2）
python scripts/verify_competition_release.py --phase final-candidate
```

参数：`--phase pre-integration|final-candidate`（默认 pre-integration）、
`--groups`（逗号多选或 `all`，默认 all）、`--json`（默认
`<LAB_DIR>/test-results/qa/qa-<phase>-<runid>.json`）、`--lab-dir`、`--repo`（默认入口所在仓库）。

## 2. 两阶段裁决

| 阶段 | 含义 | 必需组 | 核心门禁要求 |
|---|---|---|---|
| PRE-INTEGRATION | 仅公开基线 RC3 + 已验收 Windows 共享层 + 扩展 v0.3.1 源码；候选标识 `competition-candidate-1` | offline、integration、documentation | 无（real 组核心执行 BLOCKED 为预期） |
| FINAL-CANDIDATE | 核心可靠性通过独立技术复验并**实际合入**后才可裁决 | 全部七组 | `CORE_GATE.json` 必须 `status=APPROVED` 或 `APPROVED_FOR_INTEGRATION` 且 `approved_fingerprint` 非空；否则整轮拒绝（BLOCKED，退出码 2）。合入后 offline 组追加 A6 合入身份核验（批准补丁 SHA256 + 批准清单逐文件哈希 + studio.py 合并结果与独立预演字节一致） |

门禁读取 `<LAB_DIR>/integration/CORE_GATE.json`；文件缺失/不可读按关闭处理（fail-safe）。
门禁未开期间：**严禁合入可靠性新实现，本门不执行任何可靠性新代码**。

## 3. 分组与覆盖

| 组 | 覆盖 | 关键检查 |
|---|---|---|
| offline | A 源码身份 + B 安装分发（Python 侧）+ C CLI 体验 + M 兼容性准备 | A1 基线 commit/src tree；A2 未提交枚举与所有权范围；A3 产品指纹（哈希树，排除生成物/缓存/自引用清单）与基线差异归因；A4 生成物排除；A5 版本追溯；A6 合入身份核验（仅 final-candidate）；B1 声明核对；B2 import 扫描（核心 src 零第三方；构建/宿主层依赖须声明）；B3 `pip wheel --no-deps` 真实构建；B4 全新 venv `--no-index --no-deps` 安装；B5 仓库外+清空 PYTHONPATH CLI + **断言 import 位置在全新 venv 内**（防全局旧包冒充）；B6 MCP stdio JSON-RPC；B7 安装态静态资源；B8 中文空格路径；B9 MCP 真实 stdio 信任绑定（正常 PASS/错误绑定 ERROR）；C1 三案例；C2 错误输入不得假 PASS；C3 错误输入优雅报错；C4 原工程哈希不变；M1 样例哈希核验；M2 离线 mock 自测（不计实测）；M3 --live 拒绝 exit 3；M4 真实兼容性 NOT_RUN_FINAL_VERSION |
| integration | 官方校验器 + 统一回归 + Studio HTTP 体验 | I0 安装态隔离断言；I1 Node/校验器可用性；I2 调用既有 `scripts/verify.py --integration`（不重复堆砌；PYTHONPATH 钉住候选 src 防全局旧包污染，等价 CI 安装当前候选）；C5–C16 Studio 实测；I3 官方 validate 无副作用且语义一致 |
| windows | Windows 便携包（复核回归证据，不重跑全部 GUI 套件） | W0 产物就位；W1 ZIP 结构/CRC/许可/门禁声明；W2 哈希与登记身份；W3 运行时绝对路径依赖；W4 最小 PATH CLI 抽测；W5 回归证据复核；W6 浏览器回退实测；W7 干净 VM=SIMULATED；W8 统一核心新包七B 抽测（中文空格/无Python/三案例/错误提示/导出/端口/只读） |
| extension | EDA 扩展包 | X0 .eext 就位；X1 SHA256 冻结身份；X2 extension.json/版本/入口；X3 重建等价归属方；X4 重建等价与验收复跑证据复核 |
| real | 核心可信度 + 真实工程回归 + 证据完整性 | 门禁未开：R1/R2 BLOCKED；门禁开启：R1a–R1g 核心反例实际执行、R2 逐运行 REAL 回归与独立复验核对、R2z 聚合裁决；R3 冻结 ZIP 哈希；R4 反例资产；R5 RESULTS 独立重算；R6 crosscheck 一致；R7 HTML 洁净 |
| documentation | 公开质量（文档侧） | F1 链接/图片存在性；F2 开发机路径；F3 密钥模式；F4 LICENSE/NOTICES；F5 展示图片；F6 中性化（内部角色/决定编号/过程词） |
| release-artifacts | 公开质量（产物侧） | RA1 清单+SHA256；RA2 冻结哈希；RA3 命名；RA4 ZIP 路径/密钥；RA5 wheel 命名/版本；RA6 预集成隔离与最终附件集边界 |

## 4. 状态语义（绝不混淆）

- **PASS**：真实执行且断言全部成立。
- **FAIL**：真实执行且断言失败（含未处理异常）。
- **SKIP**：环境缺失（如无 Node.js），未执行。**严禁标 PASS**。
- **NOT_RUN**：前置产物未就位/未选组/归属他人，未执行。**严禁标 PASS**。
- **INCONCLUSIVE**：执行了但无法裁决（GUI-only、需人工、冻结包疑点待裁决）。
- **BLOCKED**：门禁/政策阻断（核心门禁未开）。

组状态聚合优先级：FAIL > BLOCKED > INCONCLUSIVE >（无 PASS 时）NOT_RUN/SKIP > PASS。
组内 SKIP/NOT_RUN 计数在 JSON 与控制台全部可见，不被 PASS 掩盖。

### 已记录约定（避免误判）

- **全局旧包冒充防护**：系统 site-packages 可能存在全局旧版 eprj3_doctor。B5/I0 显式断言
  `eprj3_doctor.__file__` 位于全新 venv 内（JSON 记录实际 import 路径），CLI 用 venv
  绝对路径、清空 PYTHONPATH、仓库外 cwd。I2 钉住候选 src 跑既有套件，与 B5/I0 的 wheel
  隔离断言相互独立，不互相替代。
- **根草稿约定**：根 README 草稿的相对链接按"放置到仓库根"校验（同时允许文件相对解析）。
- **已知跟进范围**：扩展公开洁净度跟进范围内的开发机路径/断链记 INCONCLUSIVE"已知跟进中"，
  待归属方复扫报告复核归零；不永久 FAIL，不提前 PASS。
- **BOM**：实验目录内 PowerShell 写出的 JSON 带 UTF-8 BOM，本门统一 `utf-8-sig` 读取。
- **扩展能力边界**：轻量 TS 检查非完整 Python 引擎、无全部 18 断言、未与 Windows 完整联动、
  companion 仅原型。扩展组 PASS 不代表完整引擎能力。
- **格式边界**：现有 fixture 非官方格式零错误（不得宣称单文件校验零错误）；格式干净最小
  fixture 属批准快照核验项，缺失列合入后补齐。

## 5. 退出码

| 码 | 含义 |
|---|---|
| 0 | 无 FAIL 且必需组无 BLOCKED（overall 可能为 PASS / PASS_WITH_GAPS / PASS_PARTIAL / INCONCLUSIVE，以 JSON verdict 为准；**退出码 0 不等于最终放行**） |
| 1 | 存在 FAIL |
| 2 | 必需组 BLOCKED，或 final-candidate 阶段被门禁拒绝 |
| 3 | 用法/环境错误（无效仓库、非法分组） |

## 6. 输出与证据

- 机器可读 JSON：`schema_version=eprj3-doctor.competition-qa/v1`；含 phase、run_id、
  core_gate、environment（python/pip/node/npm/git/os/venv/studio.py 哈希）、逐组逐检查
  状态/详情/证据路径/复现命令/起止时间、summary、verdict、boundaries、facts。
- 证据目录：`<LAB_DIR>/test-results/qa/evidence-<runid>/`（子进程完整转录、MCP 会话、
  Studio HTTP 转录、REAL 回归逐运行结果、指纹与哈希清单、扫描结果）。
- 工作目录：`<LAB_DIR>/test-results/qa/work-<runid>/`（仓库外执行 cwd、中文空格路径副本、
  基线/规格文件、错误输入样本、REAL 交付副本）。大体积产物只进实验目录，不进源码树。
- 控制台：逐检查实时状态 + 分组汇总 + FAIL 详情（证据/复现）+ 环境边界 + verdict/退出码。

## 7. 与既有 verify.py 的关系

本门**调用**而非重写 `scripts/verify.py`：integration 组 I2 以子进程运行
`verify.py --integration`（源码级全量回归 + 官方校验器 + fixture 对象级断言）。
offline 组的 wheel/venv 隔离验证是 verify.py 不覆盖的**安装态**维度，二者互补不重复。

## 8. 自测

```powershell
python -m unittest discover -s tests -p "test_gate_*.py"
```

纯逻辑用例（状态聚合/退出码/阶段门禁/指纹排除/模式扫描/BOM 读取/断言重算/中性化范围），
随 verify.py 的 tests 发现一起运行；以唯一包名加载实现，避免与 tests/competition 包名冲突。
