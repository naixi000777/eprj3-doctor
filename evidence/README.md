# evidence/：当前归档清单、对账账本与历史原件

本目录是 FIX-10 证据链修复后的入口，区分**当前受管证据**、**可验证对账账本**与**历史原件**，避免把被覆盖的旧稿当作当前文件。

| 路径 | 作用 |
|---|---|
| `checksums.sha256` | 当前受管证据清单（v0.2.1 隐私修复后 **244 项**）：SHA-256 覆盖 `docs/verify-evidence`、`docs/ai-runs`、`docs/eda-evidence`、`docs/closed-loop`、`docs/rc2-*`、`benchmarks/agent_blind/results`、`docs/rc3/evidence/model-matrix-rc3.json`，以及 `evidence/archive/**` 中仍存的历史原件与版本锚；不含已按隐私撤回的 1 份 raw 原件。 |
| `reconciliation.json` | 机器可读对账账本：旧清单 `d975319` → 当前文件逐项映射（仍 31 项）；含旧/新完整哈希、分类、原始件归档位置、版本锚、重跑元数据/脱敏核验，以及矩阵旧/新对照。其中 `docs/ai-runs/google-adapter-identity.txt` 保留历史 `old_sha256` 锚，但显式标记 `privacy_withheld: true`、`original_bytes_available: false` 与非空 `privacy_reason`；旧哈希不对应当前仓库中可取得的原件。 |
| `RECONCILIATION.md` | 人可读对账报告：原始失配逐项解释、重建策略、矩阵口径与边界。 |
| `archive/legacy/` | 原样保存的旧 RC2 清单（`checksums.d975319.sha256`，SHA-256 `756eef…724adf`）与旧 RC2 兼容矩阵快照（`compat-manifest.d975319.json`）。 |
| `archive/rc2-pre-rc3/` | 24 个被 RC3 重跑原位覆盖的 RC2 原始 `docs/ai-runs` 文件（Gemini/Kimi/Qwen 各 4 组 JSON+MD）。 |
| `archive/pre-publication/` | 7 项公开发布前脱敏对账记录中，**6 个仍保存脱敏前 raw 原件**（仅历史追溯）；`google-adapter-identity.txt` 的 raw 因第 16 行含未脱敏本机用户目录路径，已从当前归档目录及当前清单移除，仅保留 legacy/账本中的旧哈希摘要锚与已脱敏的当前 `docs/ai-runs/google-adapter-identity.txt`。不再随当前树提供该旧 raw，不伪造或替换旧哈希；历史 Git 对象/已发布冻结附件不在本次当前树清理范围。 |

## 核验命令

```powershell
python scripts/verify_evidence.py
python scripts/build_compat_manifest.py --check
python scripts/verify.py --all
```

- `verify_evidence.py` 失败条件：缺失/篡改/未登记/重复路径、清单格式错误、矩阵悬浮/缺格/未登记/重复/计数不一致/行元数据与真实归档不符、对账账本缺项或原始件哈希不符。隐私撤回条目的例外是显式且严格的：必须 `privacy_withheld` 为 bool `true`、`original_bytes_available` 为 bool `false`、`privacy_reason` 非空，且对应 raw 路径**必须不存在**（若又放回 raw，即使哈希与旧锚一致也报 `PRIVACY_WITHHELD_BUT_PRESENT`）；其余 30 项（包括仍存的 6 个脱敏前 raw）原件缺失/哈希不符仍失败。成功时 exit 0，当前清单为 244 文件。
- `--write` 仅用于有意新增受管证据或**已经完成对账归档**的变更；若现有受管文件哈希变化却没有对应 `reconciliation.json` 条目（旧哈希=归档原件、新哈希=当前文件），会拒绝更新清单，不能用来抹平失配。唯一清单删除例外是上述显式隐私撤回条目：仅允许移除其 `archived_original` 对应行，且旧清单摘要必须等于条目 `old_sha256`；其他历史原件仍不允许静默删除。
- `build_compat_manifest.py` 按真实归档重生成当前矩阵并校验归属；`--check` 对当前矩阵做全量复算。

## 当前口径（不要误读）

- 当前 `docs/ai-runs/` 的 24 个 Gemini/Kimi/Qwen 文件是 `9b35fe5` 的 **RC3 重跑新记录**；旧 RC2 原件只在 `evidence/archive/rc2-pre-rc3/`，不再位于当前目录。其余 14 组（DeepSeek 6、GLM 4、MiniMax 4）仍是 RC2 原记录。
- 当前 `docs/compat-manifest.json` 是**混合版本**的当前矩阵：14 组 `rc2-historical` + 12 组 `rc3-rerun`，`freeze_code_commit` 明确标为 `mixed:…`，逐 run 有 `run_set`/`freeze_code_commit`/`archive_sha256`。旧 `compat-manifest.d975319.json` 仅是 RC2 历史快照；旧 Kimi 通道计数（第三方代理 18 / 本地反代 4）不代表当前归档（第三方代理 14 / 本地反代 8）。
- SHA-256 只证明字节没有被改动；它不独立证明模型响应真实、不代表厂商官方认证，也不把旧 RC2/RC3 开发期结果说成新版本重测。
- 缺少真实客户端/付费模型 API 的 live 验证仍记 `NOT RUN`/`SKIP`，不伪造回执，不计入证据 PASS。
- 当前树/当前归档不再携带含未脱敏用户目录路径的那份 raw；旧 raw 仍可能保留在未重写的 Git 历史对象与已发布冻结附件中，本目录的撤回声明不扩大到“历史对象已清除”或“当前所有历史许可风险已清偿”。
