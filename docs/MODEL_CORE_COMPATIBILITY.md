# 十家模型核心断言／回归兼容性实测

**结论：10 家厂商、10 个明确模型，最终 10/10 的回应均由 EPRJ3 Doctor 核心 CLI 实跑通过（原批实测于 v0.4.2，原始 10 份模型回执保持冻结，已由 `v1.0.0` 核心 CLI 复验 10/10 通过）。** 模型编写候选声明式测试，Doctor 的 `spec validate`、`test` 与 `regression` 做全部判定；本测试没有调用可选 `--ai-report`，模型的自然语言解释不参与任何 PASS/FAIL。

## 1. 这次兼容性与旧「AI 解读」实测的区别

| | 旧 [MODEL_COMPATIBILITY.md](MODEL_COMPATIBILITY.md) | 本文核心兼容性 |
|---|---|---|
| 运行路径 | `check --ai-report`，可选解释层 | `spec validate` → `test` → `regression`，核心验收 |
| 模型输出用途 | 解释已有报告，必须人工核对扩写 | 产出五条可执行声明，交给确定性引擎 |
| PASS 依据 | 调用成功 + 静态报告事实 + 人工质量备注 | 原始输出经 schema／语义核对后，实际核心结果逐阶段匹配预期 |
| 是否计入本报告 | 独立历史证据，不混入 | 十家各一个最终有效回应，逐条可复算 |

## 2. 冻结任务与核心判定

- **模型自变量：** 十家各选对应通道当前可用、最终返回身份与请求一致的模型；其余输入完全相同。
- **冻结提示词：** [prompt.txt](../benchmarks/model-core-compat/prompt.txt)，SHA-256 `ec1eddf1725c170003918c969a9a8e4782f274cfdb021f8f8d0f33974ce4a6bb`。模型只看到一个自然语言验收任务和断言接口，返回 `{"tests":[...]}`，不接收预期答案、不执行工具、不查看仓库。
- **冻结基线：** [examples/declarative-acceptance](../examples/declarative-acceptance/README.md) 的公开合成板副本、只读工程与 `baseline.json`。基线 SHA-256 `049e881599ed9b7c01e07f4562812ca84bdf60313a4ab8725350348746e4740e`；规格模板 SHA-256 `4af492103f5f37dd537f81542eab8e2dde440c070a0f0a688e6fe6c86fa94631`。
- **冻结改版：** 同一初始副本派生出 `initial`、`benign`（只移未受保护的 R4 +20 mil）、`damaged`（J1 位移、两段 GND 削细、J1.1 改网）、`restored`（恢复原始工程副本）。变异函数来自核心随包 demo，不调用模型。
- **统一调用条件：** 前 7 家经 OpenAI 兼容端点 `https://uuapi.io/v1/chat/completions` 采集并冻结原回执；阿里通义 Qwen 与蚂蚁百灵 Ling 经 OpenAI 兼容端点 `https://maas-api.antdigital.com/v1/chat/completions` 采集；字节豆包 Doubao 经火山方舟 OpenAI 兼容端点 `https://ark.cn-beijing.volces.com/api/v3/chat/completions` 采集。全部 10 家单条 user message 均为同一冻结提示词，`temperature=0`，不带工具、不带报告、不发送 `max_tokens`；每家最终一份 HTTP 200、`finish_reason=stop` 的真实回应归档。早期选型/限流探测不计入，最终回执覆盖前次同名临时文件。
- **核心包装：** 评分器只取候选 `tests`，注入冻结的 `schema_version/project/strict/baseline` 绑定，随后以工作树 `v1.0.0` 的真实命令 `python -m eprj3_doctor.cli ...` 对全部 10 家统一执行。候选 ID、name 可自由命名；评分按 `assert` 与字段语义映射到五个意图，不要求与参考稿同名。

每个模型必须命中以下五项且无额外／重复测试：

| 语义意图 | 核心断言 | 关键约束 |
|---|---|---|
| J1 装配位置 | `position_unchanged` | `target.designator=J1`, `tolerance_mm=0.05` |
| U1 装配位置 | `position_unchanged` | `target.designator=U1`, `tolerance_mm=0.05` |
| GND 线宽 | `track_width_min` | `net=GND`, `min_mm=0.25` |
| J1.1 网络 | `preserve_pad_net` | `target={J1,1}`, `expected_net=VCC` |
| 不新增 finding | `no_new_findings` | `severity={error,warning}`，`rule_ids` 完整为 E001–E006、W001–W004 共 10 条 |

**核心兼容 PASS 的十项条件：** 回应完整、返回模型身份一致、合法 JSON 恰好五条、ID 唯一、五项语义精确覆盖、`core_spec_valid`、初始 `test` 预期、无关 `benign` 回归预期、`damaged` 回归精确区分、`restored` 回归预期。任何模型输出只按这些确定条件计分，没有人工主观评分。

## 3. 十家最终实测

| 厂商 | 请求模型 = 返回模型 | 最终回应字符 | 调用耗时* | 核心结果 |
|---|---|---:|---:|---|
| DeepSeek | `deepseek-v4.1-flash-1214` | 656 | 3.625 s | **通过** |
| 智谱 GLM | `glm-5.4` | 599 | 2.688 s | **通过** |
| Moonshot Kimi | `kimi-k3.1-pro` | 756 | 5.578 s | **通过** |
| MiniMax | `minimax-m4` | 654 | 8.235 s | **通过** |
| OpenAI | `gpt-6.3-astra` | 648 | 7.765 s | **通过** |
| Google | `gemini-3.8-flash` | 759 | 17.593 s | **通过** |
| Anthropic | `claude-sonnet-4-6` | 639 | 4.329 s | **通过** |
| 阿里通义 Qwen | `qwen4-max` | 675 | 3.25 s | **通过** |
| 蚂蚁百灵 Ling | `ling-3.2-flash` | 631 | 4.422 s | **通过** |
| 字节豆包 Doubao | `doubao-seed-2-2-turbo-261215` | 636 | 3.688 s | **通过** |

\* 最终有效回执内部计时的模型 HTTP 调用耗时，不是评测总耗时；不同厂商请求的完成时刻、返回文本长度已原样记录。OpenAI、Anthropic 使用当前凭据组实际返回 HTTP 200 的列表内模型；具体名称以表内与原始回执为准。上述端点均为第三方 OpenAI 兼容通道，本报告描述的是“各厂商模型经对应通道”的兼容性，而非厂商官方直连认证。

### 3.1 所有十家的核心输出

| 厂商 | 规格校验 | 初始 `test` | 只移 R4 的 `regression` | 破坏性 `regression` | 恢复后 `regression` | 核心兼容 |
|---|---|---|---|---|---|---:|
| DeepSeek | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |
| 智谱 GLM | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |
| Moonshot Kimi | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |
| MiniMax | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |
| OpenAI | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |
| Google | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |
| Anthropic | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |
| 阿里通义 Qwen | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |
| 蚂蚁百灵 Ling | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |
| 字节豆包 Doubao | `ok=true` | PASS, exit0, 5/5 | PASS, exit0, 5/5 | **FAIL, exit1, 1 PASS / 4 FAIL** | PASS, exit0, 5/5 | **通过** |

统一的破坏性回归不是“整板泛红”：十家的 U1 位置断言全部保持 **PASS**，被实际破坏的四项分别以 `position_out_of_tolerance`（J1 位移 1.27 mm > 容差 0.05 mm）、`track_width_below_min`（GND 最小 0.1016 mm < 0.25 mm）、`pad_net_changed`（J1.1 由 VCC 变 GND）、`new_findings`（新增 E004）判 **FAIL**。这证明模型给出的测试确实进入核心断言执行与改版回归，且只拦被声明的破坏。

## 4. 机器可读证据与复算

- [results/summary.json](../benchmarks/model-core-compat/results/summary.json)：十家请求/返回身份、原始回应字符数与哈希、语义映射、十项条件和四阶段完整核心 JSON。
- [results/responses](../benchmarks/model-core-compat/results/responses)：十份真实 HTTP 回执，保留请求体哈希、时间、耗时、状态、完整响应体；无凭据值。凭据只在运行时进入进程环境；记录器对密钥值做替换。最终收入只有各厂商成功的 200/stop 回应。
- [results/core](../benchmarks/model-core-compat/results/core)：每家模型被包装后的规格 `authored-spec.json`、`spec-validate.json` 和四阶段原始核心 JSON 输出，可直接核对 PASS/FAIL、exit code、reason、对象与定位。
- [results/SHA256SUMS.txt](../benchmarks/model-core-compat/results/SHA256SUMS.txt)：锁定回执、核心原始输出与 summary 的文件哈希。
- [run_compat.py](../benchmarks/model-core-compat/run_compat.py)：冻结任务、调用、规范化与核心计分实现。`collect` 只从 `EPRJ3_KEY_*` 环境变量读取凭据；`evaluate` 不联网。

复算核心判定只需仓库与 Python 3.10+：

```sh
python benchmarks/model-core-compat/run_compat.py evaluate
```

重跑模型调用会重新产生网络请求与费用，不属于离线复算；本报告不包含或要求任何密钥。

## 5. 结论范围

这是十家各一个模型、一次冻结任务、每个候选五条断言、同一组四阶段核心实跑的小型协议兼容性测试，不是模型能力排名。任务已经把断言接口和意图写清楚，十家全部通过说明它们能按此协议生成可由核心解析、验证并执行的声明式验收规格；高分存在任务上限，不推出模型会正确处理任意板级设计意图，也不把模型回应当作验收结论。旧可读 `--ai-report` 的 7 家/7 模型/28 次调用继续是独立的历史可选层证据，与本报告 10 家/10 模型/10 次最终核心回应分别计数。
