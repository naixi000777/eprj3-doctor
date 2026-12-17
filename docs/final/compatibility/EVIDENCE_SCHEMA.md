# 证据目录结构与 Schema

## 目录结构（每次运行独立隔离）
```
<LAB_DIR>/test-results/model-matrix/<mode>-<run-id>/
  results.json          # 运行汇总 + 逐 run 记录 + 能力锚点 + 单元检查 + 期望核验
  manifest.json         # 逐文件 SHA256 防篡改清单 + manifest_fingerprint
  validation.json       # 证据校验器结果（selftest 时写入）
  plan.json             # dry-run 计划（仅 dry-run）
  archives/             # AI 调用原始归档（--ai-log 产物，json+md）
  capability/C1|C2|C3/  # 能力锚点派生工程 + verify.json / spec.json + 日志
```
证据**只写本框架输出目录**；绝不写 `docs/ai-runs`（正式归档晋升由项目负责人统筹原 runner 下游核验后进行）。

## 逐 run 记录 schema（results.json:matrix_results[] / results[]）
| 字段 | 说明 |
|---|---|
| task_id | M1-M4 / C1-C3 / * |
| vendor / canonical_vendor | 厂商标识 / 去重规范名 |
| requested_model | 请求模型快照（--ai-model） |
| response_model | **实际响应模型**（response_body.model；agy 通道无此字段→身份链另证） |
| channel / channel_type | 运行渠道 / 渠道类型（代理/CLI/本地反代/官方直连/mock） |
| requested_at | 请求时间 ISO8601 UTC |
| status / reason | 状态机状态 / 判定原因 |
| mode | DRYRUN / SELFTEST / MOCK / LIVE |
| counted | 是否计入实测（**仅 LIVE 且 PASS 才可能 true**；其余恒 false） |
| static_check_pass / ai_call_pass | 静态退出码符合预期 / AI 调用真实成功（分离判定） |
| model_identity_match | response_model == requested_model |
| request_id | 通道请求标识（OpenAI id / agy conversation_id） |
| exit_code / retry_count / tokens | 静态退出码 / 重试次数 / total_tokens（如实，无则 null） |
| evidence_path / evidence_sha256 | 原始归档相对路径 / 内容 SHA256 |

## 状态机
状态：`NOT_RUN, PENDING, RUNNING, PASS, FAIL, RETRY_WAIT, RATE_LIMITED, SKIP_NO_CREDENTIAL, SKIP_PENDING_CHANNEL, BLOCKED_BUDGET, BLOCKED_VERSION, BLOCKED_GATE, ERROR`。
转移：
- NOT_RUN → PENDING / SKIP_NO_CREDENTIAL / SKIP_PENDING_CHANNEL / BLOCKED_VERSION / BLOCKED_GATE / BLOCKED_BUDGET
- PENDING → RUNNING / BLOCKED_BUDGET / SKIP_NO_CREDENTIAL
- RUNNING → PASS / FAIL / RETRY_WAIT / RATE_LIMITED / ERROR
- RETRY_WAIT → RUNNING / FAIL；RATE_LIMITED → RETRY_WAIT / FAIL
- PASS / FAIL / ERROR / SKIP_* / BLOCKED_* 为终态

重试策略：仅**瞬时失败**（ai_error_or_degraded/model_error/network/timeout/rate_limited/no_archive/archive_unreadable）可重试，每组 ≤2 次（硬上限）；**非瞬时**（model_mismatch/empty_response/empty_content/unparseable/archive_invalid/fact_check_fail/static_exit_mismatch）不重试，直接 FAIL。限流→RATE_LIMITED→退避重试或 FAIL。

## 计数与防假 PASS 规则
1. 仅 `mode=LIVE` 且 `status=PASS` 的记录 `counted=true`；SELFTEST/MOCK/DRYRUN 恒 `counted=false`。
2. PASS 必须 `static_check_pass=true` **且** `ai_call_pass=true`；空响应/错误/降级/模型不匹配 → FAIL（绝不因静态退出码正确而假 PASS）。
3. PASS 必须 `response_model == requested_model`（模型身份链；错误模型不得计指定模型成功）。
4. 厂商去重：按 `canonical_vendor` 聚合，同厂商多渠道/多模型只计一次。
5. 最终计数还须下游事实核验（`validate_ai_runs.py`）通过 + 项目负责人确认；runner 不自动翻 STATUS.json。

## 防篡改与密钥卫生
- `manifest.json` 对每个证据文件计算 SHA256；`manifest_fingerprint = SHA256(规范排序文件集)`。校验器逐文件比对 + 指纹比对。
- 每条 run 的 `evidence_sha256` 须与归档实际内容一致。
- 密钥扫描：对全部证据文本做模式匹配（sk-…/Bearer …/api_key=…/EPRJ3_KEY_*=…），命中即校验失败；合法 sha256 字段豁免。**证据中绝不出现密钥值**。

## 校验器
```powershell
python scripts/competition/model-matrix/validate_evidence.py <evidence_dir>
```
任一失败→非零退出。校验项：schema 必需字段、mode 合法、非 LIVE 不得 counted、PASS 须 static+ai 全 true、模型身份、证据哈希、manifest 指纹、密钥扫描。
