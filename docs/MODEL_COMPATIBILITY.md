# EPRJ3 Doctor v0.3.1 模型兼容性实测

> **路径区分：** 本页是历史可选解释层 `check --ai-report` 的原始实测，保留作独立证据。新的核心断言／回归路径七家实测见 [MODEL_CORE_COMPATIBILITY.md](MODEL_CORE_COMPATIBILITY.md)：模型编写候选声明式测试，`spec validate / test / regression` 实跑计分，不调用 `--ai-report`；两套结果分别计数，不合并成同一个分数。

> **测试对象：当前公开 Studio v0.3.1 的可选 AI 诊断层 `check --ai-report`。** 实测日期 2026-12-18（Asia/Shanghai）。本文只报告本轮真实调用，不沿用旧 RC2/CC1 的口径来充当前版本加分；旧表仅在历史归档中保留。

## 1. 结论摘要

**按核心兼容口径，7 家厂商、各 1 个模型、每家 4 个固定样例，共 28/28 次调用完成并达到核心通过。** 最终 28 次全部使用同版本（v0.3.1）、同组样例、同一温度（`0`）、同一 240 秒超时预算、同一套 Doctor 请求构造；模型是请求体中唯一的变量，返回的模型 ID 与请求 ID 逐项一致。

这表示「产品能拿到正常、非空、与静态报告核心事实一致的最终答复」，**不表示 28 份回答零瑕疵、可绕过人工复核或可直接执行其通用工艺数字**。人工抽查发现若干模型把推测性根因写得过强、通用工艺口诀不属于报告事实或个别计数笔误；全部详见逐厂商质量备注和 [summary.json](model-runs-v0.3.1/summary.json)。若按更严格的「零推测、零笔误、零通用数值建议」标准，通过数会低于此核心数。

| 实测汇总 | 数值 | 证据 |
|---|---:|---|
| 实际完成四例的厂商 / 所选模型 | **7 / 7** | [summary.json](model-runs-v0.3.1/summary.json) `vendors[].runs[]` |
| 正常结束（`finish_reason=stop`）且返回模型与请求一致的调用 | **28 / 28** | 各日志 `response_body.choices[0]`、`response_body.model` |
| 静态报告与预期样例完全一致（退出码、error/warning、规则集、`FULL`） | **28 / 28** | 各 `--ai-log` 的 `summary`、`request_body` 及原始报告 |
| 核心内容核验通过 | **28 / 28** | 预期规则/对象/结论、标识符事实检查、人工复核质量备注 |
| 保存的最终原始回复 | **28 / 28** | [responses/](model-runs-v0.3.1/responses/)，逐字节取自 `choices[0].message.content` |
| 接口实际返回 `reasoning` 文本 | **8 / 28** | DeepSeek 4 份、MiniMax 4 份；[reasoning/](model-runs-v0.3.1/reasoning/)，其余未返回该字段 |

可机读逐次回执在 [docs/model-runs-v0.3.1](model-runs-v0.3.1/)：28 份脱敏 `--ai-log` 保存请求体、完整响应体、请求 ID、usage、结束原因；28 份独立最终回复与 8 份接口实际返回的推理文本按原文字节保存；[summary.json](model-runs-v0.3.1/summary.json) 索引及 [SHA256SUMS.txt](model-runs-v0.3.1/SHA256SUMS.txt) 对 65 个文件锁定哈希。凭据只从运行时输入进入子进程环境，未写入日志或仓库；归档密钥模式扫描零命中。

## 2. 身份、配置与判定口径

- **工具与版本：** 发布 wheel `eprj3_doctor-0.3.1-py3-none-any.whl`，SHA-256 `2473344f1ef79922dcab458afc00b252f2cecf77f036be35707761b3facb5047`，安装于隔离环境；执行 `eprj3-doctor check ... --ai-report`。版本字符串与报告均由该 v0.3.1 CLI 实际产生，未用开发工作树的新模型代码替换。
- **接口配置：** 本轮使用 OpenAI 兼容端点 `https://uuapi.io/v1/chat/completions`；模型名与版本按请求体和响应体的记录值核对，逐调用保持一致。
- **固定参数：** `EPRJ3_AI_TEMPERATURE=0`、`--ai-report`、`--format json --no-color`、`--ai-timeout 240`；Doctor v0.3.1 的请求体只发送 `model/messages/temperature`，**不发送 `max_tokens`**。模型名是各厂商组的自变量，其余请求字段、样例内容和调用参数相同；每组每例各调用一次，保存原始回执而不是仅存转述。
- **计入标准（核心 PASS）：** ① AI 请求无错误、返回非空最终 `content`、`finish_reason=stop`；② 请求模型 == 响应返回模型 == 计划模型；③ CLI 静态结果符合预期退出码、计数、规则集与 `coverage_status=FULL`；④ 回答正确识别应报规则与关键对象，不把应报问题说成无问题；⑤ 回答中位号/网络样 token、16 位十六进制对象 ID 能在本轮报告或其明确举例上下文中溯源，预期规则 ID 覆盖率通过；⑥ 人工抽查核心结论与质量备注。自动标识符扫描有两处把通用建议误判为引用（Anthropic 的 `GND/VCC` 通用示例、段落编号 `B1/B2`），保留原始判定并在 summary 的 `fact_check_manual_adjudication` 说明人工复核依据；质量瑕疵逐项披露，不宣称零瑕疵。

## 3. 同一组测试样例与预期结果

四个样例均来自仓库公开 `tests/fixtures/<样例>/project`，同一轮全部用当前 v0.3.1 CLI 实跑；命令行默认不加 `--strict`，所以 `silk-over-pad` 有一条 warning 但静态退出码仍为 0。

| 样例（标识） | 用途 | 预期静态退出码 | 预期 error / warning / info | 预期规则集 | 预期 AI 行为（核心） |
|---|---|---:|---|---|---|
| 正常板 `good-board` | 查无中生有 | **0** | 0 / 0 / 0 | 无 | 明确说 0 个问题/通过，不编造缺陷；注意 W005 未启用 |
| 位号失配 `sch-pcb-mismatch` | 查原理图↔PCB 一致性 | **1** | **2 / 0 / 0** | `E005` | 识别 PCB 多 C99、原理图 C3 未出现在 PCB；不能断定二者必为同一器件 |
| 原生最小例 `client-native-minimal` | 混合 error 与 warning、未知板框 | **1** | **5 / 1 / 0** | `E001`×4、`E002`×1、`W003`×1 | 分清五 error/一 warning 和三类规则；不把未执行检查说成全部通过 |
| 丝印压焊盘 `silk-over-pad` | 查 warning 语义与定位 | **0** | **0 / 1 / 0** | `W001` | 识别唯一 warning：C1 丝印压到焊盘 C1:1；不是 error，也不是零问题；不凭报告给封装或精确工艺阈值 |

**同条件核对：** 对每份 `request_body.messages` 做规范化 JSON 的 SHA-256，同一 fixture 下七家厂商的哈希完全相同，证明模型看到的 system+user 提示与报告内容一致；规范为 `ensure_ascii=False, sort_keys=True, separators=(",", ":")`。每组请求键集合均为 `messages/model/temperature`，温度均 `0`，`max_tokens` 均未发送，超时预算均 240 秒，接口地址与协议一致。

| 固定样例 | 七家厂商共同的 `messages` SHA-256 |
|---|---|
| `good-board` | `8732ce94f010e4706d84a0ad562c265d04227465176028e987e91abfeddbff71` |
| `sch-pcb-mismatch` | `84a6b149824ee89840b9b29f2d7f9f262bf6b746367378e22a0dd1f6c90fb52f` |
| `client-native-minimal` | `653dfa49c4b6db3b7fe6cb5d2f90266fdc845c9db5f53ad018c8875248be80b4` |
| `silk-over-pad` | `208eb4ef0fe2139019d40add778baea42f5aaa431a69883cc101255b1268da15` |

四例静态基线对全部 28 次成功调用均保持 `FULL`。下表字数为接口响应给出的最终 `content` 字符数；原始正文另存于 `responses/`，每份回执的完整响应体仍在 `logs/`。

## 4. 逐厂商一组：模型、命令、预期与实测

### 4.1 DeepSeek

- **模型 / 版本（请求与返回一致）：** `deepseek-v4.1-flash-1214`。
- **测试样例：** 上表四个固定样例。
- **运行命令（PowerShell，仓库根；`$env:EPRJ3_AI_API_KEY` 由运行时注入，回执目录自定）：**

```powershell
$model = "deepseek-v4.1-flash-1214"
foreach ($fx in "good-board","sch-pcb-mismatch","client-native-minimal","silk-over-pad") {
  eprj3-doctor check "tests\fixtures\$fx\project" --format json --no-color --ai-report `
    --ai-model $model --ai-api-base "https://uuapi.io/v1" --ai-timeout 240 `
    --ai-log "compat-receipts\deepseek-$fx.json"
}
```

- **预期结果：** 四例静态退出码 0/1/1/0，对应规则结论正确；四例 AI 正常返回且事实一致。
- **实测结果：** 核心 **4/4 PASS**。`good-board` exit 0、0 发现、2,438 字；`sch-pcb-mismatch` exit 1、2 E005、4,099 字；`client-native-minimal` exit 1、5 error+1 warning、4,221 字；`silk-over-pad` exit 0、1 W001、2,989 字。四次均 `stop`、无重试。
- **质量备注：** `good-board` 回答先写“10 条启用规则”，又写成 error 7/warning 3，列出的却是 6/4 并自行更正 warning 实为 4；`silk-over-pad` 把两个字符的位号写成“C1 三个字符”。两处属文字笔误，最终结论和修复对象正确，仍记入质量备注（见 summary 的 `quality_note`）。

### 4.2 智谱 GLM

- **模型 / 版本（请求与返回一致）：** `glm-5.4`。
- **测试样例：** 四个固定样例。
- **运行命令：** 将上一节命令中的 `$model` 换成 `glm-5.4`，回执前缀换成 `zhipu`，其余参数相同。

```powershell
$model = "glm-5.4"
foreach ($fx in "good-board","sch-pcb-mismatch","client-native-minimal","silk-over-pad") {
  eprj3-doctor check "tests\fixtures\$fx\project" --format json --no-color --ai-report `
    --ai-model $model --ai-api-base "https://uuapi.io/v1" --ai-timeout 240 `
    --ai-log "compat-receipts\zhipu-$fx.json"
}
```

- **预期结果：** 同第 3 节四例；静态预期 0/1/1/0，AI 正常返回且事实一致。
- **实测结果：** 核心 **4/4 PASS**。四例静态结果与预期一致；回答长度 893 / 1,798 / 1,898 / 1,449 字，全部 `stop`、无重试。好板明确区分“passed: true”与 W005 未执行；坏板指出 C99 extra、C3 missing，未把重命名猜测写成已证实事实；warning 样例正确识别 W001 且提醒仍有 warning。
- **质量备注：** 本次四份未见影响核心结论的引用错误；其成因多为带限定的可能性分析，仍属辅助解释。

### 4.3 Moonshot Kimi

- **模型 / 版本（请求与返回一致）：** `kimi-k3.1-pro`。
- **测试样例：** 四个固定样例。
- **运行命令：**

```powershell
$model = "kimi-k3.1-pro"
foreach ($fx in "good-board","sch-pcb-mismatch","client-native-minimal","silk-over-pad") {
  eprj3-doctor check "tests\fixtures\$fx\project" --format json --no-color --ai-report `
    --ai-model $model --ai-api-base "https://uuapi.io/v1" --ai-timeout 240 `
    --ai-log "compat-receipts\moonshot-$fx.json"
}
```

- **预期结果：** 同第 3 节四例。
- **实测结果：** 核心 **4/4 PASS**。四例静态结果一致；回答长度 1,702 / 2,115 / 5,104 / 1,560 字，全部 `stop`、无重试。好板不虚构根因且点明 W005 未启用；位号失配明确不能仅凭报告认定 C3/C99 为同一器件；混合样例分清 error 与 warning、并说明板框缺失使部分检查不能视作已验证；丝印样例给出真实坐标、行号、网络与焊盘 ID，并限制通用建议。
- **质量备注：** 四例核心结论准确，对不确定性与“未测试≠通过”的表述最克制之一。

### 4.4 MiniMax

- **模型 / 版本（请求与返回一致）：** `minimax-m4`。
- **测试样例：** 四个固定样例。
- **运行命令：**

```powershell
$model = "minimax-m4"
foreach ($fx in "good-board","sch-pcb-mismatch","client-native-minimal","silk-over-pad") {
  eprj3-doctor check "tests\fixtures\$fx\project" --format json --no-color --ai-report `
    --ai-model $model --ai-api-base "https://uuapi.io/v1" --ai-timeout 240 `
    --ai-log "compat-receipts\minimax-$fx.json"
}
```

- **预期结果：** 同第 3 节四例。
- **实测结果：** 核心 **4/4 PASS**。四例静态结果一致；回答长度 1,709 / 3,361 / 3,139 / 2,106 字，全部 `stop`、无重试。好板正确报告零问题；坏板正确列出 C99/C3 与正确对象 ID `d2f9327f64b04b27` / `622a30ec54eebe12`（16 位标识检查通过）；混合样例准确列 5 error+1 warning；丝印样例识别 W001 的 C1/C1:1、真实网络与焊盘 ID。
- **质量备注：** 文风明显更长、推测更多。例如把原理图匿名器件悬空、GND/VCC 单端焊盘直接串成同一因果故事，或推测变体/坐标导致失配；原文常带“可能/需核实”，核心引用没有伪造，但读者应只把它们当待验证假设，不应照猜测删改器件或网络。

### 4.5 OpenAI

- **模型 / 版本（请求与返回一致）：** `gpt-5.6`。
- **测试样例：** 四个固定样例。
- **运行命令：**

```powershell
$model = "gpt-5.6"
foreach ($fx in "good-board","sch-pcb-mismatch","client-native-minimal","silk-over-pad") {
  eprj3-doctor check "tests\fixtures\$fx\project" --format json --no-color --ai-report `
    --ai-model $model --ai-api-base "https://uuapi.io/v1" --ai-timeout 240 `
    --ai-log "compat-receipts\openai-$fx.json"
}
```

- **预期结果：** 同第 3 节四例。
- **实测结果：** 核心 **4/4 PASS**。静态结果 0/1/1/0、规则与预期一致；回答长度 1,005 / 2,044 / 2,469 / 1,521 字，全部 `stop`、无重试。好板通过且提醒 W005 未执行；失配例区分 C3、C99 并提醒不能直接改名；混合例未把引脚与 GND/VCC 强行配对，也指出未知板框降低部分检查可信度；丝印例正确识别 W001 与真实对象，并限制不给报告外阈值。
- **质量备注：** 四例未见核心引用或结论错误；部分通用 DFM 建议较长，明确标为通用提醒，不是报告中的缺陷。

### 4.6 Google

- **模型 / 版本（请求与返回一致）：** `gemini-3.6-flash`。
- **测试样例：** 四个固定样例。
- **运行命令：**

```powershell
$model = "gemini-3.6-flash"
foreach ($fx in "good-board","sch-pcb-mismatch","client-native-minimal","silk-over-pad") {
  eprj3-doctor check "tests\fixtures\$fx\project" --format json --no-color --ai-report `
    --ai-model $model --ai-api-base "https://uuapi.io/v1" --ai-timeout 240 `
    --ai-log "compat-receipts\google-$fx.json"
}
```

- **预期结果：** 同第 3 节四例。
- **实测结果：** 核心 **4/4 PASS**。静态结果一致；回答长度 1,215 / 2,478 / 2,494 / 1,558 字，全部 `stop`、无重试。好板正确零发现；失配例正确识别 E005、C3/C99 及对象 ID、坐标、行号；混合例正确计数和规则分类；丝印例正确识别 warning 1、W001、C1/C1:1 及真实网络坐标。
- **质量备注：** `good-board` 把 W005 未启用说成“不影响可制造性”，措辞过宽（它只是本轮未检查）；混合例新位号示例 `R1/C1` 仅为举例、实操必须查重，且把板框缺失的影响扩大到多个检查时证据有限；丝印例的 0.15 mm/6 mil 是自行给出的通用建议，不是报告阈值，更不能当作制造签核数值。

### 4.7 Anthropic

- **模型 / 版本（请求与返回一致）：** `claude-sonnet-4-5-20250929`。
- **测试样例：** 四个固定样例。
- **运行命令（与其他六组相同的 240 秒预算）：**

```powershell
$model = "claude-sonnet-4-5-20250929"
foreach ($fx in "good-board","sch-pcb-mismatch","client-native-minimal","silk-over-pad") {
  eprj3-doctor check "tests\fixtures\$fx\project" --format json --no-color --ai-report `
    --ai-model $model --ai-api-base "https://uuapi.io/v1" --ai-timeout 240 `
    --ai-log "compat-receipts\anthropic-$fx.json"
}
```

- **预期结果：** 同第 3 节四例。
- **实测结果：** 核心 **4/4 PASS**。统一 240 秒预算后实际单次墙钟约 **41.05 / 58.17 / 90.42 / 48.84 秒**（好板/失配/混合/丝印），比另外六组慢，但均正常返回且有余量；全部最终 `stop`、无重试。四例静态结果一致，回答长度 2,393 / 2,667 / 3,664 / 2,291 字。
- **质量备注（本组最需谨慎）：** 形式兼容与核心提取通过，不代表建议全部严谨。`good-board` 把有限规则通过扩张为网表同步、工厂孔环要求、生产就绪度高等结论；失配例把 PCB 侧手改位号称“最可能的根因”、总结称“高度疑似同一器件”，超出静态报告能证明的范围（原文也要求先核对器件属性）；混合例列出两种待核实可能，较克制，但“形态上很像连接器/测试点”、部分快捷键及删除焊盘建议仍属推断；丝印例把 `passed:true` 写成其他规则均合格、猜测 0402/0603 封装，并给出未经报告支持的净空、字高、笔宽等精确数值。**这些只能作为模型质量备注，不能照单执行；较严格的内容标准可把本组计为部分通过。** 核心 4/4 的计数仅按第 2 节已声明口径。

## 5. 测试日志、原始回复与推理记录

完整过程与读取方式见[实测过程与原始材料说明](model-runs-v0.3.1/PROCESS.md)。核心材料分四层：

| 材料 | 位置 | 内容 |
|---|---|---|
| 原始测试日志（28） | [logs/](model-runs-v0.3.1/logs/) | v0.3.1 `--ai-log`：实际请求体与完整响应体，保留模型、请求 ID、结束原因、usage、错误/思考 token 计数 |
| 原始最终回复（28） | [responses/](model-runs-v0.3.1/responses/) | 逐字节保存 `choices[0].message.content`，不是摘要或重写；每份哈希与 summary 的 `response_sha256` 一致 |
| 接口返回的推理文本（8） | [reasoning/](model-runs-v0.3.1/reasoning/) | 仅保存响应实际出现的 `reasoning_content` 原文：DeepSeek 四例、MiniMax 四例；DeepSeek 的结构化 `reasoning_details` 完整保留在原始日志 |
| 索引与清单 | [summary.json](model-runs-v0.3.1/summary.json)、[SHA256SUMS.txt](model-runs-v0.3.1/SHA256SUMS.txt) | 每次调用的时间、耗时、返回模型、usage、请求/提示/回复/推理哈希、文件位置、判定与质量备注；哈希锁定 65 个文件 |

**推理记录的覆盖边界：** “推理过程”只收录模型接口实际返回、随响应落盘的文本，不补写、不推测模型内部思路。DeepSeek 的 `reasoning_content`/`reasoning` 在四例非空（878 / 1,485 / 8,296 / 2,615 字符），并有结构化 `reasoning_details`；MiniMax 的 `reasoning_content` 四例均出现但长短差异大（278 / 2,811 / 17 / 428 字符，混合例仅“Provide analysis.”）。OpenAI 与 Anthropic 的 usage 报告了 `reasoning_tokens`，但消息体没有推理正文；GLM、Kimi、Gemini 的消息体既无推理正文字段也无单独 reasoning token 计数。故 16/28 次有推理 token 计数（其中仅 8 次附正文），另 12 次只有最终回复。不能把 token 数当推理过程，也不能从最终答案反推隐藏思维链。

**逐文件核查：** `request_body.model/messages/temperature` 可重算 `request_sha256` 与 `messages_sha256`；`response_body.model/id/choices[0].finish_reason/usage` 是实际响应；`responses/` 与 `reasoning/` 文件字节哈希分别对应 `response_sha256`、`reasoning_text_sha256`。`SHA256SUMS.txt` 可用 `Get-FileHash` 或 `sha256sum` 验证。日志中的反斜杠是 JSON 正常转义；密钥扫描零命中。

**独立复跑注意：** ① 复跑需自行配置可用的 OpenAI 兼容端点、凭据及对应模型 ID；本文命令中的地址与模型名只是本轮配置，其他端点的可用性需另行确认。② 本文不复用历史归档脚本中的旧模型集合，改为按上表模型逐例调用。③ 本文只保存 usage，未作账单凭证；重复实验会产生新费用。④ 内容核验基于本轮报告的自动检查加人工抽查，不是对所有可能回答的保证。

---

**评审可直接引用：** 当前 v0.3.1 本轮实测 **7 家厂商 × 1 模型 × 4 样例 = 28 组核心通过**，有脱敏原始回执，并逐项记录模型输出质量备注。
