# 声明式验收与基线回归：AI 说“改好了”之后，拿什么签字

“已修复”“已优化布局”是模型的自述，不是验收证据。更可靠的产品工作流是：
人把**不可破坏的设计意图**写成可执行测试，把已经评审过的设计冻结为**语义基线**；
之后每一次改版，都用同一个确定性程序回答“哪些承诺被守住了、哪一条被谁改坏了”。

本文给出一个随仓库分发、可一条命令重放的真实样例。它不是新增规则，而是展示现有
`baseline / spec / test / regression` 如何把 EPRJ3 Doctor 的卖点落到可复核的产品故事。

## 1. 两个概念，先说到可执行

- **声明式验收**：把意图写成 JSON 测试，每条包含 `id`、`assert`、目标对象与阈值/期望值。
  判定器只读工程解析后的 IR，执行内置确定性断言；模型输出不参与 PASS/FAIL，不执行用户代码。
  结果区分 `PASS / FAIL / INCONCLUSIVE / ERROR / SKIP`，证据不足不会被当作通过。
- **基线回归**：先由原始工程生成语义基线（对象身份、位置/封装/标称值、焊盘网络、走线、板框、
  finding 指纹与有效检查配置等），再把它的 `semantic_sha256` 与 `full_semantic_sha256`
  同时钉进 spec。`test`/`regression` 只信冻结的存储快照；基线被替换、摘要对不上、配置被改，
  都会阻断为 `ERROR` 或 `INCONCLUSIVE`，不会用当前输入重算一份真值把自己判绿。

一句话：**规则负责“检查世界”，声明式测试负责“守护这块板被承诺不能动的东西”。**

## 2. 样例工程：五条能讲清楚的设计意图

样例在 [`examples/declarative-acceptance/`](../examples/declarative-acceptance/README.md)，
工程数据是仓库内已有 MIT 许可合成测试板 `good-board` 的逐字节副本（5V 输入 + NE555 呼吸灯驱动），
来源与许可保留在 [`NOTICE.md`](../examples/declarative-acceptance/NOTICE.md)。它是测试夹具，
不是可制造参考设计；选择它只为让每一步结果都能在本机离线复现。

可执行声明是 [`acceptance/design-tests.json`](../examples/declarative-acceptance/acceptance/design-tests.json)，
冻结真值是 [`acceptance/baseline.json`](../examples/declarative-acceptance/acceptance/baseline.json)。

### 2.1 spec 精读（节选）

```json
{
  "schema_version": "1.0",
  "strict": true,
  "baseline": {
    "file": "baseline.json",
    "sha256": "d479d25acac7655b658116d7b547ca76f86c658264a9fc36a5ec95ad107b1ed2",
    "full_sha256": "9259d5f89f5afcdd5771de9e57ad299bca37ee42897861c8a233546b2cb1d5be"
  },
  "tests": [
    {"id": "I01-J1-ANCHOR", "assert": "position_unchanged",
     "target": {"designator": "J1"}, "tolerance_mm": 0.05},
    {"id": "I03-GND-WIDTH", "assert": "track_width_min",
     "net": "GND", "min_mm": 0.25},
    {"id": "I04-J1-VCC", "assert": "preserve_pad_net",
     "target": {"designator": "J1", "pad": "1"}, "expected_net": "VCC"},
    {"id": "I05-NO-NEW-FINDINGS", "assert": "no_new_findings",
     "severity": ["error", "warning"],
     "rule_ids": ["E001", "E002", "E003", "E004", "E005", "E006",
                  "W001", "W002", "W003", "W004"]}
  ]
}
```

（节选省略了 `project`、第二条位置断言、I05 的 `name` 及格式空白；实际文件可直接被 CLI 加载。）

- `strict: true`：在样本中 `FAIL` 必然非零退出；任何 `INCONCLUSIVE/ERROR` 也不能混成绿。
- `baseline.file` 相对 spec 所在目录解析；两个 SHA256 同时约束旧语义快照与完整身份快照。
  只改 `sha256` 或只换基线文件都会在信任校验处被拦下。
- 断言只接受契约字段；未知字段、错误类型、空目标、非法阈值均返回规格错误（exit 2）。
- 每条测试有单一意图与明确 ID；失败的 `reason / expected / actual / location` 直接可读。

### 2.2 意图 → 断言 → 被破坏后的实际信息

| 测试 ID | 要守住的意图 | 断言与参数 | 初始状态 | 破坏性改版后的真实输出（见原始日志） |
|---|---|---|---|---|
| `I01-J1-ANCHOR` | 5V 输入连接器 J1 的装配位置属于结构约束，不能被顺手挪走；删除同样会判 `component_deleted` | `position_unchanged`，`J1`，`tolerance_mm: 0.05` | PASS：位移 `0.0 mm` | **FAIL** `position_out_of_tolerance`：实际位移 `1.27 mm`（`(5.588, 6.096) → (6.858, 6.096)`），超过 `0.05 mm`；定位 `pcb/PCB1.epcb2`、`object_id=57492103ba51e62b` |
| `I02-U1-ANCHOR` | NE555 主控 U1 的装配位置不可动 | `position_unchanged`，`U1`，`tolerance_mm: 0.05` | PASS：位移 `0.0 mm` | **PASS**：位移仍为 `0.0 mm`。没有被破坏的意图不会被泛化为红灯 |
| `I03-GND-WIDTH` | GND 已识别走线是供电回路，不得细于 0.25 mm | `track_width_min`，`net: GND`，`min_mm: 0.25` | PASS：2 段走线，最小 `0.254 mm` | **FAIL** `track_width_below_min`：最小 `0.1016 mm`，违例对象 `synth_track_gnd_a`、`synth_track_gnd_b` 均为 `0.1016 mm`；期望 `0.25 mm` |
| `I04-J1-VCC` | J1 的 1 号焊盘必须保持接在 VCC 供电网络 | `preserve_pad_net`，`J1` 的焊盘 `1`，`expected_net: VCC` | PASS：`VCC` | **FAIL** `pad_net_changed`：期望 `VCC`、实际 `GND`；定位到 J1 对象 `57492103ba51e62b` 的 PCB 原始位置 |
| `I05-NO-NEW-FINDINGS` | 10 条已启用的 error/warning 检查不得出现新增 finding | `no_new_findings`，`severity: [error, warning]`，显式 10 条 `rule_ids` | PASS：10 条依赖规则全部 `executed`，无新增 | **FAIL** `new_findings`：新增两条 `E004` error，fid 为 `E004:-:synth_track_gnd_a`、`E004:-:synth_track_gnd_b`；`config_changed: false`，消息为 GND 走线 `0.102 mm` 小于默认要求的 `0.150 mm` |

关键对照：`I05` 只看到 E004 新告警，**它看不到“J1 被挪了 1.27 mm”和“J1.1 被换到 GND”**；
`I01`、`I04` 把这类“规则可能不报警、但设计意图被改坏”的变更抓出来。反过来，
E004 的默认门槛是 `0.150 mm`，而项目选择把 GND 干线要求写得更严（`0.25 mm`），
这也是项目自己的意图，不应寄希望于某套通用规则恰好猜中。

`I05` 没有把默认关闭的 `testpoint_coverage`（W005）算进依赖；显式列出的 10 条均为默认启用规则，
依赖规则被关闭或覆盖缺失时该断言会如实 `INCONCLUSIVE`，不会以“没运行=没问题”蒙混过关。

## 3. 一条命令重放：初始绿 → 改版红 → 恢复绿

在仓库根目录：

```text
python scripts/demo_declarative.py
```

[`scripts/demo_declarative.py`](../scripts/demo_declarative.py) 只用 Python 标准库，用 `pathlib`
与相对路径定位文件，不写死盘符/反斜杠，Windows 与 POSIX 都可以运行。它**默认把当前工作树的
`src/` 注入子进程 `PYTHONPATH`，调用当前源码的 `eprj3_doctor.cli:main`**（本次实测报告
`eprj3-doctor 0.3.1`）；不会偷偷用全局环境里另一个旧版本。如已有同版本安装包，可用
`--doctor <可执行文件>` 显式切换，证据里的 `tool.backend` 会如实记录。

脚本流程全部是真实 CLI 子进程，不直接 import 断言函数“演结果”：

1. 把 `project/`、`acceptance/` 复制到系统临时目录，生成新的
   `generated/baseline.json`，并核对它的语义摘要、完整摘要、快照、源工程树哈希与仓内固定
   baseline/spec 完全一致；`spec validate` 返回 `ok=true`。
2. 对复制出的初始工程跑 `test`：**PASS**，exit 0，5/5。
3. 在独立副本上做**无关改版**：只把未受保护的电阻 R4 沿 X 移动 20 mil（0.508 mm，原始记录
   `x: 220 → 240`），再跑 `regression`：**PASS**，exit 0，5/5。证明测试不是冻结整板。
4. 在另一份独立副本上做**破坏性改版**：把 J1 的 X 从 `220 mil` 改到 `270 mil`（1.27 mm）、
   把 GND 两段走线宽度从 `10 mil` 改成 `4 mil`、把 J1.1 的网络从 `VCC` 改为 `GND`。
   `regression`：**FAIL**，exit 1，1 PASS / 4 FAIL，`INCONCLUSIVE=0`、`ERROR=0`、`SKIP=0`；
   具体断言、对象、阈值和原因见上表及原始 JSON。
5. **恢复**：复制坏改版副本，只用原始工程中的 `pcb/PCB1.epcb2` 覆盖回去；校验全部工程文件
   哈希与初始一致。先跑 `regression`：**PASS**，exit 0，5/5；再对恢复后的独立工程跑最终
   `test`：**PASS**，exit 0，5/5。

> **来源标注**：这是**确定性离线演示**。两次改版由脚本直接编辑 PCB 原始 V3 记录模拟，
> **不是 AI/模型生成，也不是嘉立创 EDA 官方客户端交互录像**。若后续加入真实 AI 或官方 EDA
> 的改版素材，应单独标明来源与运行方式，不能与本脚本混称为“AI 改版”。

实测绑定（重新生成的基线与仓内固定值一致）：

```text
semantic_sha256      = d479d25acac7655b658116d7b547ca76f86c658264a9fc36a5ec95ad107b1ed2
full_semantic_sha256 = 9259d5f89f5afcdd5771de9e57ad299bca37ee42897861c8a233546b2cb1d5be
```

仓内证据（均由脚本真实写出，非手填）：

- [`evidence/summary.json`](../examples/declarative-acceptance/evidence/summary.json)：机读摘要
  （运行环境、CLI 版本/后端、基线核对、改版字段差异、逐阶段结果与日志 SHA256）。
- [`evidence/SHA256SUMS.json`](../examples/declarative-acceptance/evidence/SHA256SUMS.json)：
  `summary.json` 与 `logs/` 全部文件的字节数和 SHA256，可独立复算。
- 原始 CLI 输出：[初始 test](../examples/declarative-acceptance/evidence/logs/03-initial-test.stdout.json)、
  [无关改版 regression](../examples/declarative-acceptance/evidence/logs/04-benign-regression.stdout.json)、
  [破坏性改版 regression](../examples/declarative-acceptance/evidence/logs/05-damaged-regression.stdout.json)、
  [恢复后 regression](../examples/declarative-acceptance/evidence/logs/06-restored-regression.stdout.json)、
  [最终 test](../examples/declarative-acceptance/evidence/logs/07-restored-final-test.stdout.json)。

## 4. 卖点不是“规则更多”，而是设计意图可验收、改坏可追责

规则库回答的是通用问题：“这条走线相对默认工艺下限是否偏细？”它是执行手段，数量和几何覆盖
会继续演进，但**项目特有的“什么不能动、为什么”无法只靠规则数量表达**：为什么是 J1 而不是
R4？为什么 GND 要 0.25 mm 而不只是默认的 0.150 mm？为什么 J1.1 丢网比多一条告警更严重？
这些是设计意图。

声明式验收把这些意图变成可版本管理、可评审、可重复执行的测试；基线回归再把它们接到
“AI/人改版前 → 改版后”的真实差异上。于是验收结果从“模型说没问题 / 规则没报错”推进为：
**具体承诺、具体对象、具体偏差、具体文件与阈值，以及可回到已知-good 状态的证据链**。
规则仍在幕后执行，产品主角是**可执行的设计意图 + 基线回归门禁**。

诚实边界：

- 当前确定性引擎支持 18 种断言、内置规则数量有限。样例只用了 4 种断言、5 条测试、8 次真实
  CLI 调用；不主张“规则更多”或“几何能力更强”。
- 它不替代完整 DRC/DFM、铺铜连通/铜账本核对、几何真值验证、电气仿真、独立断言平台或打样签核。
- 样例是 MIT 派生合成夹具，初始 0 finding 只表示该夹具在当前默认配置下体检干净，不代表真实板
  电气正确或可制造。`track_width_min` 只统计指定网络的已识别 `LINE/ARC`；
  `preserve_pad_net` 校验 PCB 焊盘网络映射；`position_unchanged` 校验 PCB 器件放置（并捕获删除）；
  `no_new_findings` 依赖显式列出的已启用规则及未变的配置，不能推断未覆盖的电气语义。
- 演示中的“修复”是把坏副本回滚到原始 PCB 字节，验证同一套测试能从红回到绿；
  它不宣称本样例经过 `apply-fix` 自动修好了这些语义修改。
- 基线是评审后的已知-good 快照。请把 spec 与基线摘要一起评审、固定；有意改变设计时，
  先更新意图和测试，再重新生成并复核基线，而不是把测试删掉或随手重绑换绿。
  CI 可用 `--expect-sha256` / `--expect-full-sha256` 独立锚定摘要，防配套文件被同时替换。

## 5. 在自己的工程上使用

在仓库根目录完成安装后，通用流程如下（把 `acceptance/` 换成你自己的验收目录；spec 与
baseline 放同一目录最省心）：

```text
eprj3-doctor baseline create <工程目录> -o acceptance/baseline.json
eprj3-doctor spec init <工程目录> -o acceptance/design-tests.json --baseline acceptance/baseline.json --designator J1 --designator U1 --lock position --lock no_delete
# 按真实意图编辑 acceptance/design-tests.json，补充焊盘网络、关键线宽、告警回归等断言
eprj3-doctor spec validate acceptance/design-tests.json
eprj3-doctor test <工程目录> --spec acceptance/design-tests.json --strict -f json
eprj3-doctor regression <改版前工程> <改版后工程> --spec acceptance/design-tests.json --strict -f json
```

- `spec init` 是起点模板：按 `--designator` 指定的器件生成位置/删除等锁定项，并带一个
  `no_new_findings`；它不会自动知道你的关键焊盘网络或线宽下限，这些需要像本样例那样写明。
  `strict: true` 也可直接写入 spec，效果与命令行 `--strict` 一致。
- 退出码：`0` 表示 PASS；`1` 表示 FAIL（strict 下 `INCONCLUSIVE/ERROR` 也是 1）；
  `2` 表示规格/用法错误；非 strict 下无 FAIL 但存在 `INCONCLUSIVE/ERROR` 为 `3`。
  CI 门禁应检查退出码，而不是 grep 一句“通过”。
- 验收只应锁定有理由的意图，给正常优化留出空间：样例故意不锁 R4，它的移动仍全通过。
  想让某条成功改版成为新基线时，重新 `baseline create` 并把 spec 中两个摘要一起评审更新；
  `INCONCLUSIVE`、规则被关闭或基线被替换不应通过重绑摘要来“处理”。

离线自动化测试 [`tests/test_declarative_example.py`](../tests/test_declarative_example.py) 会：
在临时目录真实重跑本脚本，校验初始/无关/破坏/恢复的逐断言结果与证据，再把重跑得到的原始 CLI
输出与仓内 `evidence/logs/` 逐字节比对，并复算 `SHA256SUMS.json` 中每个文件的 SHA256。
因此仓内证据是否过期、是否只是静态文案，会被测试直接抓出。
