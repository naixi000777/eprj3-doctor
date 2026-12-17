# evidence/：当前归档清单、对账账本与历史原件

本目录是 FIX-10 证据链修复后的入口，区分**当前受管证据**、**可验证对账账本**与**历史原件**，避免把被覆盖的旧稿当作当前文件。

| 路径 | 作用 |
|---|---|
| `checksums.sha256` | 当前受管证据清单：SHA-256 覆盖 `docs/verify-evidence`、`docs/ai-runs`、`docs/eda-evidence`、`docs/closed-loop`、`docs/rc2-*`、`benchmarks/agent_blind/results`、`docs/rc3/evidence/model-matrix-rc3.json`，以及 `evidence/archive/**` 中全部历史原件与版本锚。 |
| `reconciliation.json` | 机器可读对账账本：旧清单 `d975319` → 当前文件逐项映射（31 项）；含旧/新完整哈希、分类、原始件归档位置、版本锚、重跑元数据/脱敏核验，以及矩阵旧/新对照。 |
| `RECONCILIATION.md` | 人可读对账报告：原始失配逐项解释、重建策略、矩阵口径与边界。 |
| `archive/legacy/` | 原样保存的旧 RC2 清单（`checksums.d975319.sha256`，SHA-256 `756eef…724adf`）与旧 RC2 兼容矩阵快照（`compat-manifest.d975319.json`）。 |
| `archive/rc2-pre-rc3/` | 24 个被 RC3 重跑原位覆盖的 RC2 原始 `docs/ai-runs` 文件（Gemini/Kimi/Qwen 各 4 组 JSON+MD）。 |
| `archive/pre-publication/` | 7 个公开发布前脱敏的原始文件（脱敏前字节，仅历史追溯；当前候选文件是脱敏后字节）。 |

## 核验命令

```powershell
python scripts/verify_evidence.py
python scripts/build_compat_manifest.py --check
python scripts/verify.py --all
```

- `verify_evidence.py` 失败条件：缺失/篡改/未登记/重复路径、清单格式错误、矩阵悬浮/缺格/未登记/重复/计数不一致/行元数据与真实归档不符、对账账本缺项或原始件哈希不符。成功时 exit 0。
- `--write` 仅用于有意新增受管证据或**已经完成对账归档**的变更；若现有受管文件哈希变化却没有对应 `reconciliation.json` 条目（旧哈希=归档原件、新哈希=当前文件），会拒绝更新清单，不能用来抹平失配。
- `build_compat_manifest.py` 按真实归档重生成当前矩阵并校验归属；`--check` 对当前矩阵做全量复算。

## 当前口径（不要误读）

- 当前 `docs/ai-runs/` 的 24 个 Gemini/Kimi/Qwen 文件是 `9b35fe5` 的 **RC3 重跑新记录**；旧 RC2 原件只在 `evidence/archive/rc2-pre-rc3/`，不再位于当前目录。其余 14 组（DeepSeek 6、GLM 4、MiniMax 4）仍是 RC2 原记录。
- 当前 `docs/compat-manifest.json` 是**混合版本**的当前矩阵：14 组 `rc2-historical` + 12 组 `rc3-rerun`，`freeze_code_commit` 明确标为 `mixed:…`，逐 run 有 `run_set`/`freeze_code_commit`/`archive_sha256`。旧 `compat-manifest.d975319.json` 仅是 RC2 历史快照；旧 Kimi 通道计数（第三方代理 18 / 本地反代 4）不代表当前归档（第三方代理 14 / 本地反代 8）。
- SHA-256 只证明字节没有被改动；它不独立证明模型响应真实、不代表厂商官方认证，也不把旧 RC2/RC3 开发期结果说成新版本重测。
- 缺少真实客户端/付费模型 API 的 live 验证仍记 `NOT RUN`/`SKIP`，不伪造回执，不计入证据 PASS。
