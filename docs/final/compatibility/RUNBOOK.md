# 运行手册（RUNBOOK，正式实测前的内部框架归档）

> **历史范围说明：** 本页记录正式实测前内部框架的预算门禁、版本绑定与运行方法，属于归档。下文“当前阶段”“禁止 --live”“NOT_RUN_FINAL_VERSION”只描述**当时内部 runner** 的准备状态，不是 CC1 最终结果。
> **整改后口径：** 本页仅为历史准备手册，不主张当前版实测/认证。CC1 发行后的是作者加工诊断案例（[归档](../../cc1-matrix/README.md)）：渠道返回七个模型 ID，作者记录 28 份回答、六个归档 4/4、MiniMax 3/4；无原始完整回执、不等同官方认证、最新修复版未重测。本页脚本/`STATUS.json` 只作旧准备记录，历史 `compat-manifest` 已由证据代理另存旧件并重建，失配解释见[证据对账](../../../evidence/RECONCILIATION.md)。

## 环境
- Python 3.11.9，git 2.56。runner 自动把 `PYTHONPATH` 钉住 `<REPO_ROOT>/src` 并做**源身份预检**，确保运行绑定候选源码而非全局已安装包（site-packages 中可能存在旧安装，必须钉住）。
- 工作目录：`<REPO_ROOT>`（整合工作树，branch competition-final）。
- 建议 `$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'` 避免 Windows GBK 控制台乱码。

> 路径占位符：`<REPO_ROOT>` = 整合工作树根目录（branch competition-final）；`<LAB_DIR>` = 整合实验目录（内部证据/输出根，绝对路径仅留在实验目录输出）。命令均在 `<REPO_ROOT>` 下执行。

## 命令
```powershell
# 0) 样例哈希生成/校验
python scripts/competition/model-matrix/hash_samples.py
python scripts/competition/model-matrix/hash_samples.py --verify

# 1) dry-run（默认；计划/预算/凭证存在性/门禁，不调用模型）
python scripts/competition/model-matrix/run_matrix.py
python scripts/competition/model-matrix/run_matrix.py --vendors qwen,moonshot,google --max-calls 40 --per-vendor-cap 12

# 2) 离线 mock 全链路自测（SELFTEST/MOCK，永不计入）
python scripts/competition/model-matrix/run_matrix.py --selftest

# 3) 证据校验
python scripts/competition/model-matrix/validate_evidence.py <evidence_dir>

# 4) 版本绑定：查看 / 占位刷新 / INTERIM（核心合入后验证）/ FINAL（项目负责人冻结指纹后）
python scripts/competition/model-matrix/bind_version.py --show
python scripts/competition/model-matrix/bind_version.py --allow-preintegration
python scripts/competition/model-matrix/bind_version.py --interim --fingerprint-file <LAB_DIR>/test-results/model-matrix/fingerprint-post-core-merge.json
python scripts/competition/model-matrix/bind_version.py --final --final-fingerprint <FROZEN_FP> [--final-commit <C>] [--final-src-tree <T>] [--approved-snapshot <S>]

# 5) 真实调用（当时设计的多重门禁入口；正式公开实测未使用本页的禁调快照替代）
python scripts/competition/model-matrix/run_matrix.py --live --confirm-budget-cny <N> --vendors <...> --max-calls <N> --per-vendor-cap <N>
```

## 环境变量名清单（仅按名使用，绝不读取/打印/复制值）
每厂商密钥（uuapi/官方通道）：
`EPRJ3_KEY_DEEPSEEK` `EPRJ3_KEY_ZHIPU` `EPRJ3_KEY_MOONSHOT` `EPRJ3_KEY_MINIMAX` `EPRJ3_KEY_QWEN`
预留扩展（待用户确认渠道后启用）：
`EPRJ3_KEY_OPENAI` `EPRJ3_KEY_ANTHROPIC` `EPRJ3_KEY_BAIDU` `EPRJ3_KEY_DOUBAO`
每厂商 base（可覆盖为本地反代）：
`EPRJ3_DEEPSEEK_BASE` `EPRJ3_ZHIPU_BASE` `EPRJ3_MOONSHOT_BASE` `EPRJ3_MINIMAX_BASE` `EPRJ3_QWEN_BASE`（及对应扩展 *_BASE）
产品 AI 层：
`EPRJ3_AI_API_KEY` `EPRJ3_AI_MODEL` `EPRJ3_AI_API_BASE` `EPRJ3_AI_PROVIDER`（agy=Google CLI）`EPRJ3_AI_TEMPERATURE`（矩阵固定 0）`EPRJ3_AI_LOCAL_NO_KEY`（loopback 免钥=1）

> dry-run/selftest 仅做 `name in os.environ` 存在性检查，不访问值。`--live` 真实调用时密钥值仅进入产品 CLI 子进程 env（与既有 runner 一致），绝不日志/落盘/复制。Google 走本机 agy CLI，无需密钥。

## 预算控制与成本策略
- 默认 dry-run；`--max-calls`（总上限，默认 40）、`--per-vendor-cap`（每厂商上限，默认 12 = 4 任务×3 尝试）、`--max-retries`（每组 ≤2，硬上限）。
- `--live` 须 `--confirm-budget-cny <N>` 显式授权；超上限→BLOCKED_BUDGET，不静默超额。
- 成本估算参考历史计划：26 组约 9 万 token 量级；增量付费集中在 uuapi 代理通道（DeepSeek/GLM/Kimi/MiniMax），Qwen 本地反代免钥、Google 本机 CLI 订阅无增量。**实际金额以通道计价为准，须用户确认余额/单价后授权，不虚构费用**。
- 失败处理：瞬时失败退避重试 ≤2；非瞬时失败直接 FAIL 不重试；失败归档保留隔离目录，不污染正式归档；任一 FAIL 不更新正式清单。

## --live 门禁（全部满足才可能执行）
1. version_binding.phase=FINAL-CANDIDATE 且 final_fingerprint 已绑定（项目负责人冻结）、rebind_required_before_live=false
2. 核心门禁已批准（status=APPROVED 或 APPROVED_FOR_INTEGRATION，且 approved_snapshot/approved_fingerprint 非空）
3. 样例哈希校验无漂移
4. 源身份预检通过（运行绑定源码）
5. `--confirm-budget-cny` 显式授权

> 当时准备状态：核心门禁已批准（APPROVED_FOR_INTEGRATION），版本已 FINAL-CANDIDATE 绑定（final_fingerprint=`bd4b0ceb…`，rebind_required_before_live=false）；当时仅预算/渠道尚未授权，故内部 runner 的 `--live` 被拒绝。该记录不代表 CC1 正式实测未完成；正式结果见 [CC1 多模型实测](../../cc1-matrix/README.md)。

## 版本绑定阶段
- **PRE-INTEGRATION**：占位基线（核心合入前）。
- **INTERIM-POST-CORE-MERGE**：核心门禁批准后，以当时 post-core-merge **工作树源码指纹**（compute_fingerprint，非 git HEAD:src，因合入为未提交变更）做 interim 绑定，验证绑定路径可用；保持 rebind_required_before_live=true、final=null。
- **FINAL-CANDIDATE（已完成）**：项目负责人冻结最终指纹后完成 `--final --final-fingerprint <FROZEN_FP>` 重绑，置 rebind_required_before_live=false，解锁 --live 的版本门禁。当时 final_fingerprint=`bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`（工作树未提交源码指纹；final_src_tree=null 不适用）。
- binding_history 记录 interim→final 轨迹。历史 RC2/RC3 结果不得计入最终版本。

## 正式归档晋升（由项目负责人统筹，不在本 runner 自动执行）
本 runner 证据只落本框架输出目录（`<LAB_DIR>/test-results/model-matrix/`）。最终计数须：把 LIVE PASS 归档经项目负责人统筹晋升 `docs/ai-runs`（发行质量门范围）→ 运行权威 `scripts/validate_ai_runs.py` 事实校验 + `scripts/build_compat_manifest.py` 清单核验 → 通过后由项目负责人确认翻 STATUS.json。runner 不自动写 docs/ai-runs、不自动翻 STATUS。
