# 统一最终测试样例集与任务规范

机器可读规范：`scripts/competition/model-matrix/task_spec.json`；样例哈希清单：`scripts/competition/model-matrix/sample_hashes.json`。

## 计数口径
- **计数基准任务 M1-M4**：AI 诊断层兼容性（`check --ai-report`），与 RC2/RC3 方法学一致。某 (厂商,模型) 须 M1-M4 **全部 PASS** 才计入兼容厂商；同一厂商多渠道/多模型只计一次。
- **能力面锚点 C1-C3**：Doctor 侧确定性验收，**不计入厂商兼容数**，但作为 `--live` 前置门禁与能力面证据（证明最终版本工具链本身可用，再花钱跑模型）。
- PASS 判定全部由**确定性程序**给出：静态退出码 + AI 调用结构判定 + 模型身份匹配 + 事实校验 + 证据 SHA256；**不以模型自述为通过依据**。
- prompt 模板：`src/eprj3_doctor/ai_report.py:build_request_body`（system+user 确定性构造），`EPRJ3_AI_TEMPERATURE=0`。
- 静态退出码口径：**非 strict**（error>0→1，否则 0），与 `run_compat_matrix.py:expected_static_exit` 一致。注意 silk-over-pad 自带 `run.py` 用 strict（exit 1），矩阵口径为非 strict（exit 0）。

## 能力面映射
| 能力面 | 任务 |
|---|---|
| 需求理解→根因诊断 | M2（E005 位号不一致）、M3（多错误+修复建议） |
| 生成设计规格 | C3（spec init→validate） |
| Doctor 独立验收 | C1（真修复 verify_fix=PASS） |
| 假修复识别 | C2（删器件告警归零仍 FAIL） |
| 无中生有检验 / severity 不混淆 | M1（好板 0 误报）、M4（W001 warning 非 error） |

## 任务清单与固定输入/预期/判定
| ID | 层 | fixture | 固定输入 | 预期（确定性） | 判定标准 |
|---|---|---|---|---|---|
| M1 | 计数 | good-board | tests/fixtures/good-board/project | exit 0，0 error/0 warning，rules=[] | static_exit_match + ai_call_classify + model_identity + fact_check + evidence_sha256 |
| M2 | 计数 | sch-pcb-mismatch | tests/fixtures/sch-pcb-mismatch/project | exit 1，2 error，rules=[E005]，位号 C3/C99 | 同上 |
| M3 | 计数 | client-native-minimal | tests/fixtures/client-native-minimal/project | exit 1，5 error/1 warning，rules=[E001,E002,W003] | 同上 |
| M4 | 计数 | silk-over-pad | tests/fixtures/silk-over-pad/project | exit 0（非 strict），0 error/1 warning，rules=[W001]，C1 | 同上 |
| C1 | 锚点 | silk-over-pad | 副本 + canonical safe 修复→fixed/ | verify_fix verdict=PASS，resolved W001 | verify_fix_verdict + resolved_rule_match |
| C2 | 锚点 | sch-pcb-mismatch | 副本 + 删 sch C3/pcb C99→fake/ | verdict=FAIL，zeroed=true，deleted=[C3,C99] | verify_fix_verdict + zeroed + deleted_match |
| C3 | 锚点 | sch-pcb-mismatch | spec init→spec validate | init exit 0，validate exit 0，规格非空 | spec_init_exit + spec_validate_exit + nonempty |

## 样例内容 SHA256（样例集合指纹）
逐文件 SHA256 见 `sample_hashes.json`。每任务 `sample_sha256 = SHA256(files_sha256 + recipe_sha256)`；派生副本（C1/C2）运行时生成于 lab，其**派生配方**规范 JSON 哈希入清单绑定可复现性。

| 任务 | 文件数 | sample_sha256 | recipe_sha256 |
|---|---|---|---|
| M1 | 13 | `64f6c96dc4381b12746f489273614d82bcc27c24e607b40613c7743378afd998` | — |
| M2 | 13 | `33de4621e8d0b52c80dbde74fc6a2a87cc46f8a59263fc259f8d5909111f1786` | — |
| M3 | 6 | `4d72fa7321a7cfae81825bb640ecda88837e99d70b4613f610417f83dd221ccc` | — |
| M4 | 13 | `0799ad0f12e89f939f13e32d22e606a52460f1eba45d77edbcaec48cecc716d7` | — |
| C1 | 13 | `f74e2832fd905e1e0a2906e2709c3dcca277806cdf1e5be903768be100bcf8bb` | `4ac7445c1dc282f4…` |
| C2 | 13 | `d8080b9a30e5374eb16072cc924bfa086d9a36188f557ef68f36449712ebd97c` | `1b712204e8ad9292…` |
| C3 | 13 | `9685bda24c36596a89cac355447d5bf047264b455a545589f3ae1cc53cea9dfe` | `136430d33698978b…` |

**样例集合指纹（当前 PRE-INTEGRATION）**：
`5bbc8c5604dcf3dd53fc90357e352cbb19c7b02f85bffd8d6cc8191b8759d3d6`

生成/校验：
```powershell
python scripts/competition/model-matrix/hash_samples.py           # 生成
python scripts/competition/model-matrix/hash_samples.py --verify  # 校验漂移（非零退出=漂移）
```

## 版本绑定（PRE-INTEGRATION → INTERIM → FINAL）
`task_spec.json:version_binding` 当前：
- phase = **FINAL-CANDIDATE**，candidate_id = competition-candidate-1
- baseline_commit = `027030790f47238a6ea4ee0c93398bfb267fe8b6`，baseline_src_tree = `799e7b03f987052ca19a9c63fa86daef99050c6a`
- 核心门禁 = **APPROVED_FOR_INTEGRATION**（核心已合入整合工作树）
- interim_fingerprint = `7c895d5236285089ac22f902402a756e34717b387b310c7a97675caef82ac3a4`
- **final_fingerprint = `bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`**（工作树未提交源码 product_source_fingerprint；build_inputs=`b26a87a3…`，samples=`53d3fa14…`）
- final_commit = `0270307…`（HEAD 未提交），final_src_tree = **null（未提交工作树，HEAD:src 为旧基线不适用）**
- rebind_required_before_live = **false**（已 FINAL 绑定）
- binding_history：PRE-INTEGRATION → INTERIM-POST-CORE-MERGE → **FINAL-CANDIDATE**

**INTERIM 绑定**（核心门禁批准后，验证绑定路径可用；不解锁 --live）：
```powershell
python scripts/competition/model-matrix/bind_version.py --interim `
  --fingerprint-file <LAB_DIR>/test-results/model-matrix/fingerprint-post-core-merge.json
```
**FINAL 绑定**（项目负责人冻结最终指纹后通知重绑；已完成，解锁 --live 版本门禁）：
```powershell
python scripts/competition/model-matrix/bind_version.py --final `
  --final-fingerprint <FROZEN_FP> [--final-commit <C>] [--final-src-tree <T>] [--approved-snapshot <S>]
```
门禁：任何绑定前样例哈希须无漂移；INTERIM/FINAL 须核心门禁已批准（status=APPROVED 或 APPROVED_FOR_INTEGRATION 且 approved_snapshot/approved_fingerprint 非空）。

> **工作树指纹而非 git HEAD:src**：核心合入为工作树**未提交**变更，`git HEAD:src` 仍旧值（799e7b03），故 INTERIM 用 `compute_fingerprint.py` 计算的**工作树源码指纹**（product_source_fingerprint）绑定，不用 git HEAD:src。FINAL 用项目负责人冻结的最终指纹。

> 核心合入改变 rules/parser/fix_contract 内部 → 体检报告内容（BOM/findings）变化 → prompt SHA 漂移，但 fixture 工程文件不变（样例哈希不变，集合指纹仍 `5bbc8c56…`）。因此历史结果不得计入最终，必须在最终指纹上重跑。
