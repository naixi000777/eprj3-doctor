# evidence/：当前归档清单、对账账本与历史原件

本目录是 FIX-10 证据链修复后的入口，区分**当前受管证据**、**可验证对账账本**与**历史原件**，避免把被覆盖的旧稿当作当前文件。

| 路径 | 作用 |
|---|---|
| `checksums.sha256` | 当前受管证据清单（v0.2.2 隐私整理后 **238 项**；2026-12-18 修复损坏的 real_agent 任务 02 回执并归档旧坏字节后 **239 项**）：SHA-256 覆盖 `docs/verify-evidence`、`docs/ai-runs`、`docs/eda-evidence`、`docs/closed-loop`、`docs/rc2-*`、`benchmarks/agent_blind/results`、`docs/rc3/evidence/model-matrix-rc3.json`，以及 `evidence/archive/**` 中仍存的历史原件、修复前字节与版本锚；不含 **7 份**已按隐私撤回的脱敏前 raw 原件，7 份已脱敏当前副本仍各自单独登记哈希。 |
| `reconciliation.json` | 机器可读对账账本：旧清单 `d975319` → v0.2.2 的逐项映射（历史 `entries` 仍为 31 项）；含旧/新完整哈希、分类、历史原始件归档位置、版本锚、重跑元数据/脱敏核验，以及矩阵旧/新对照。**7 项脱敏记录全部**显式标记 `privacy_withheld: true`、`original_bytes_available: false` 与非空 `privacy_reason`；旧 `old_sha256` 仅保留为 legacy/账本历史摘要锚，不对应当前仓库中可取得的原件。v0.2.2 之后的字节变更记在 `subsequent_repairs`（当前 1 项 JSON 转义修复，旧坏字节在档），不混入历史 31 项。 |
| `RECONCILIATION.md` | 人可读对账报告：原始失配逐项解释、重建策略、矩阵口径、7/7 隐私撤回边界、历史披露及 2026-12-18 后续修复附记。 |
| `archive/legacy/` | 原样保存的旧 RC2 清单（`checksums.d975319.sha256`，SHA-256 `756eef…724adf`）与旧 RC2 兼容矩阵快照（`compat-manifest.d975319.json`）。 |
| `archive/rc2-pre-rc3/` | 24 个被 RC3 重跑原位覆盖的 RC2 原始 `docs/ai-runs` 文件（Gemini/Kimi/Qwen 各 4 组 JSON+MD），不是隐私原件，继续在档并硬校验。 |
| `archive/pre-publication/` | 发布前脱敏对账所用的 raw 原始件目录。**v0.2.2 起 7/7 已撤回，当前不存任何脱敏前 raw 文件**：v0.2.1 已移除 `google-adapter-identity.txt` 的 raw，v0.2.2 再移除另 6 份（closed-loop 2、eda-evidence 2、verify-evidence 2）。只保留它们的旧 SHA-256 摘要锚、路径/原因说明与对应的 7 份已脱敏当前文件；不复制 raw 进当前树或新发行源码 ZIP。 |
| `archive/repairs/` | v0.2.2 之后的显式修复前字节。现有 1 份：任务 02 `parse_raw.json` 被旧脱敏正则破坏转义后的原样副本（SHA256 `87576174…dec193`，为无效 JSON 属预期）；当前修复副本 SHA256 `87c193ff…ed04c`，两者以 `subsequent_repairs` 绑定。此旧字节已脱敏、不含本机路径，不属于 7 份隐私撤回。 |

## 核验命令

```powershell
python scripts/verify_evidence.py
python scripts/build_compat_manifest.py --check
python -m unittest tests.test_evidence_integrity tests.test_v022_privacy -v
python scripts/verify.py --all
```

- `verify_evidence.py` 失败条件：缺失/篡改/未登记/重复路径、清单格式错误、矩阵悬浮/缺格/未登记/重复/计数不一致/行元数据与真实归档不符、对账账本缺项或原始件哈希不符。隐私撤回例外显式且严格：`privacy_withheld` 必须为 bool `true`、`original_bytes_available` 必须为 bool `false`、`privacy_reason` 必须非空，且对应 raw `archived_original` 路径**必须以任何文件/目录/symlink 形式都不存在**；若放回 raw，即使哈希与旧锚一致也报 `PRIVACY_WITHHELD_BUT_PRESENT`，同时按旧原件摘要扫描受管当前树，改名/复制到其它受管路径报 `PRIVACY_ORIGINAL_BYTES_PRESENT`。`redaction_*` 类别的 7 条记录强制保持 `privacy_withheld=true`（去掉隐私字段、把 raw 当普通历史原件重新登记会报 `PRIVACY_WITHHELD_REQUIRED`）。其余 24 项重跑归档原件缺失/哈希不符仍失败，不获得隐私豁免。`subsequent_repairs` 每项须为 `repair_*` 类别，旧/新 SHA256 不同且分别匹配归档旧字节与当前文件；当前文件哈希变化而未登记会被拒绝。成功时 exit 0，当前清单为 **239 文件**（v0.2.2 的历史口径为 238；新增的是任务 02 旧坏回执归档）。
- 7 份脱敏副本是当前证据而非旧原件：每项同时核对当前文件 SHA-256 = `new_sha256` = `checksums.sha256[path]`，且不等于 `old_sha256`。篡改任一脱敏副本会报 `NEW_SHA_MISMATCH`/`MISMATCH`，不会因为其条目被标隐私撤回而跳过。
- `--write` 仅用于有意新增受管证据或**已经完成对账归档**的变更；若现有受管文件哈希变化却没有对应 `reconciliation.json` 的 `entries` 或 `subsequent_repairs` 条目（旧哈希=归档原件、新哈希=当前文件），会拒绝更新清单，不能用来抹平失配。唯一清单删除例外是上述显式隐私撤回条目：只允许移除其 `archived_original` 对应行，且旧清单摘要必须等于条目 `old_sha256`，标志、原因、原件不可用必须齐全，受管树内不得存在旧原件路径/旧字节；否则拒绝且清单字节不变。其他历史原件仍不允许静默删除，脱敏副本行不可被移除或改写成旧锚。v0.2.2 从 244→238 正是经此门禁移除 7 份撤回 raw 中剩余的 6 行；2026-12-18 从 238→239 是经同一门禁登记 `subsequent_repairs` 并新增任务 02 旧坏回执归档，不回改任何历史计数。
- `build_compat_manifest.py` 按真实归档重生成当前矩阵并校验归属；`--check` 对当前矩阵做全量复算。

## 当前口径（不要误读）

- 当前 `docs/ai-runs/` 的 24 个 Gemini/Kimi/Qwen 文件是 `9b35fe5` 的 **RC3 重跑新记录**；旧 RC2 原件只在 `evidence/archive/rc2-pre-rc3/`，不再位于当前目录。其余 14 组（DeepSeek 6、GLM 4、MiniMax 4）仍是 RC2 原记录。
- 当前 `docs/compat-manifest.json` 是**混合版本**的当前矩阵：14 组 `rc2-historical` + 12 组 `rc3-rerun`，`freeze_code_commit` 明确标为 `mixed:…`，逐 run 有 `run_set`/`freeze_code_commit`/`archive_sha256`。旧 `compat-manifest.d975319.json` 仅是 RC2 历史快照；旧 Kimi 通道计数（第三方代理 18 / 本地反代 4）不代表当前归档（第三方代理 14 / 本地反代 8）。
- SHA-256 只证明字节没有被改动；它不独立证明模型响应真实、不代表厂商官方认证，也不把旧 RC2/RC3 开发期结果说成新版本重测。
- 缺少真实客户端/付费模型 API 的 live 验证仍记 `NOT RUN`/`SKIP`，不伪造回执，不计入证据 PASS。
- **撤回不是删除历史**：v0.2.2 只保证当前工作树、当前受管清单、当前 `evidence/archive/**` 与新发行的源码/归档物不再携带这 7 份 raw。旧 Git 历史对象/提交/tag（含 v0.2.1 `36d5e0d` 及更早历史中的 6 份、v0.2.1 之前含 google raw 的历史等）、已经发布的旧附件/包/可能的缓存或他人克隆仍可能含有原始字节；本次未重写历史、未改旧 tag、未撤回旧 Release，也不声称能从所有历史/外部分发撤回。强合规处置由作者/发布负责人另行评估干净重建与平台下架。
