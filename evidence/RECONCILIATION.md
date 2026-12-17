# FIX-10 真实证据失配对账与重建记录

> 生成依据：`evidence/reconciliation.json`（机器可读逐项账本）、实际旧/新文件 SHA-256 与 git 历史原始字节。本文与账本只陈述可复核事实；SHA-256 绑定文件字节，不替模型输出真实性、厂商官方认证或独立性背书。

## 1. 基线实跑（改动前）

- 审计基线日志：`run/head-evidence-check.log`（UTF-16，原始 43 条诊断）。
- 本代理改动前实跑 `python scripts/verify_evidence.py`：exit 1；**31 条 `MISMATCH` + 12 条 `MATRIX MISMATCH` = 43 条诊断，涉及 31 个文件**；无 `MISSING`、无 `UNTRACKED`（相对当时旧清单的已受管范围）。
- 旧清单 `evidence/checksums.sha256` 自 `d975319` 后未更新；旧清单 sha256 = `756eef7546720b7c4c0de1ce59205375ab0de76dcc74daaa684314eec3724adf`，逐字归档为 `evidence/archive/legacy/checksums.d975319.sha256`。
- 经 git blob 逐项核对：31 个旧哈希全部等于相应锚点提交中的原始字节；31 个当前哈希全部等于后继提交中的字节。没有行尾/编码误记，也没有用 `--write` 直接覆盖旧值。

## 2. 分类汇总

| 分类 | 文件数 | 性质 | 旧版本锚 | 当前字节来源 |
|---|---:|---|---|---|
| A. RC3 同路径重跑覆盖 | 24 | **重新采集**（Gemini/Kimi/Qwen 各 4 组：JSON + Markdown）；旧 RC2 原始记录被新回执覆盖 | `d975319` | `9b35fe5`（RC3 模型矩阵重跑） |
| B. 公开发布前脱敏 | 7 | **脱敏后处理**（仅机器路径→占位符，逐字节替换前后全等，判定/数值/回执标识不变）；v0.2.1 隐私修复后账本仍 7 项，但**当前仅 6 个 raw 原件在档，另 1 项显式隐私撤回** | 见逐项表（各文件最后原样提交） | `6e9be39`（公开发布候选） |
| 纯误记/换行/编码导致的内容变化 | 0 | 未发现 | — | — |

结论：43 条诊断中，31 条 `MISMATCH` 对应 31 个文件真实内容变化（24 个重新采集 + 7 个脱敏后处理）；另 12 条 `MATRIX MISMATCH` 是同一批重跑文件在旧矩阵中的哈希影子。根因不是校验器误报，而是清单与矩阵登记没有随两类后继而更新。上表的 31 是原始对账账本项数，不因 v0.2.1 对其中 1 份脱敏前 raw 的隐私撤回而删除历史对账项或改写旧哈希。

## 3. A 类：RC3 重跑原位覆盖（24 文件，重新采集）

`9b35fe5` 提交说明明确记载 RC3 模型矩阵重跑 12 组/3 厂商（Qwen、Kimi 经本地无钥反代，Gemini 经本机 agy CLI；候选源码 `704abfb`），并把新回执写回 `docs/ai-runs/` 的**原文件路径**。因此：

- JSON：请求时间、请求/会话标识、响应体、token usage 等随真实重跑改变；Kimi 4 组 `api_base` 从 `https://uuapi.io/v1` 改为 `http://127.0.0.1:8787/v1`，是通道改变的新采集，不是旧响应后处理。
- Markdown：对应组重新生成的回答报告，非旧报告格式转换。
- 旧 RC2 原始字节已保存在 `evidence/archive/rc2-pre-rc3/docs/ai-runs/`；**当前 `docs/ai-runs/` 的该 24 文件是 RC3 新记录，不再宣称是 RC2 原稿**。其余 14 组（DeepSeek 6、GLM 4、MiniMax 4）未重跑，仍是 RC2 原记录。

| # | 当前文件（24 个中之一） | 旧 SHA-256（RC2，d975319） | 当前 SHA-256（RC3，9b35fe5） | 旧回执 → 当前重跑回执 |
|---:|---|---|---|---|
| 1 | `gemini-4-hydrogen-high-client-native-minimal.json` | `1d175331c66f3bfcfdfdf0e612ed4091844100c6c516051df0ac592d53a24b2b` | `b9fc61b84de7493e204e2c10cc94a0e8fbe32b27c1fc686b363a401290ff90e3` | `2026-12-16T12:37:06+00:00` / `eb0e3441-f4be-410d-a…` / `https://api.openai.com/v1` → `2026-12-16T16:40:51+00:00` / `bb87902e-19b0-401c-8…` / `https://api.openai.com/v1` |
| 2 | `gemini-4-hydrogen-high-client-native-minimal.md` | `273bbab9f52ce24dad63e16d6a398306ca1ea6f1b92b588ef053c0cdcaea9b82` | `c5908aa95cc25982d79785781e62956023beaf1bef827abf98f5a39a8e69a19a` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 3 | `gemini-4-hydrogen-high-good-board.json` | `11a2937fc9408b0ea1fbc0082d44e670ed07f0908a902601d7d63249538a6e6a` | `57c6e988d3460c43241c74f8f95761b45e2dc688d891446f2f8ed704ae20b60b` | `2026-12-16T12:36:07+00:00` / `78d75d42-80c4-4ae5-9…` / `https://api.openai.com/v1` → `2026-12-16T16:39:53+00:00` / `ed78a073-57bf-4dd4-a…` / `https://api.openai.com/v1` |
| 4 | `gemini-4-hydrogen-high-good-board.md` | `341c2b30d6a7d81f968ccfe181c32aaa13aff23102bc62b4bb08fbe051360923` | `96513b34a7119fe86ca67985cfb01c10f43cecd761e8a43d6254352fe01845c8` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 5 | `gemini-4-hydrogen-high-sch-pcb-mismatch.json` | `cb55c96963ce5ca053f4b138f207cb4d140a5bda160c1c1b931b98a1c86c98b8` | `f1cac64f4ce4f8b6e93ca713f7ce5cacf05d1877c697720a44d26be37e0f58e1` | `2026-12-16T12:36:31+00:00` / `4b5de519-e62c-4bd9-9…` / `https://api.openai.com/v1` → `2026-12-16T16:40:22+00:00` / `8816e9d0-a39f-41f3-a…` / `https://api.openai.com/v1` |
| 6 | `gemini-4-hydrogen-high-sch-pcb-mismatch.md` | `f00784d1f089ed4c020705ff72e4eb35eb6aa93f56fd4482c27d206bf825e5a9` | `c2c2fe172b3d978d7d1b9f8a429bfafa03d5ac3ec89f38d8dca775d028cdcaeb` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 7 | `gemini-4-hydrogen-high-silk-over-pad.json` | `230f99bf947dd1eab63820b0751e79af62c3ed25c941f0893b4913c55c4ced19` | `c082f723bc63d7b1ddad2fdb34a82692972facc9bac5d772ceedf0d2e3090aa7` | `2026-12-16T12:37:44+00:00` / `4d46a725-37d4-449d-a…` / `https://api.openai.com/v1` → `2026-12-16T16:41:40+00:00` / `b31da8c7-8792-484a-8…` / `https://api.openai.com/v1` |
| 8 | `gemini-4-hydrogen-high-silk-over-pad.md` | `c7b23a3ba4bfd4153a0c1e0b8da4b9fc6e55e23ac4a7e409fd5eb868abac0bed` | `6bc7a2a00780f44d156c37796ba0d8facf99dafb884db2b83cef3b9301c3392b` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 9 | `kimi-k3.1-pro-client-native-minimal.json` | `10c1e81505d5ed4ffcd47204e25af563b8031842cf06ed51b15f20a65ef279d1` | `54edc9dd70ad40c9d4f9eaffb9b52734878799d93b50bef215fc7b100638232e` | `2026-12-16T12:39:20+00:00` / `chatcmpl-6bcbc9e0523…` / `https://uuapi.io/v1` → `2026-12-16T16:34:16+00:00` / `01a27fb44d699109a97a…` / `http://127.0.0.1:8787/v1` |
| 10 | `kimi-k3.1-pro-client-native-minimal.md` | `2788ad85dbf7df7f17bc3fdea186a7d441e6dd47ed9e90f806b2e1fce2bc77d5` | `454662659a69183dacee97fc72350ef2290074f68beb31e3a7d4e665c64a962a` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 11 | `kimi-k3.1-pro-good-board.json` | `f34974ff1994c525192de655344c334be4b359134df1fd668768b027da3f0587` | `99eb61ec692fd812adfb14fc0f0912c2798f2ff51a39e6b23888a2f95095e426` | `2026-12-16T12:38:36+00:00` / `chatcmpl-0a3de75ce0b…` / `https://uuapi.io/v1` → `2026-12-16T16:29:22+00:00` / `01a27fb004d51fd6d176…` / `http://127.0.0.1:8787/v1` |
| 12 | `kimi-k3.1-pro-good-board.md` | `d88bd2ef46ddf9883c219af3d15750151366ce7c95198556329e9aaa471cb24c` | `9a48d74740938b0c7f0519ce007463e0d51dff08e278874183a93dceb6e26aea` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 13 | `kimi-k3.1-pro-sch-pcb-mismatch.json` | `ec722a932d8bc63a426c97e399aaaab1baa05dcdc1700c1aa5debabf20ec404d` | `d8c0ec63835388fab26cf1980d17eda2a3fbaa2c20d96543411a182d303c23b4` | `2026-12-16T12:38:48+00:00` / `chatcmpl-aacfce8a45d…` / `https://uuapi.io/v1` → `2026-12-16T16:30:34+00:00` / `01a27fb0c2f5cd24ac4e…` / `http://127.0.0.1:8787/v1` |
| 14 | `kimi-k3.1-pro-sch-pcb-mismatch.md` | `e0685a9403ff16c0d42362eb9146b3694584dfe5fe6e7cc94ac447bacef7d673` | `ff8746de05219675068ef429a3683786871222210cf94f934404eed6c23052af` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 15 | `kimi-k3.1-pro-silk-over-pad.json` | `92c06d98b82c8a269486b37bf42fb81472932e80d3becf4410d5d623aa7389f2` | `c6a78f90a4a3b470403456347e890768a39b27387ee537b5eb420a204b5b4e35` | `2026-12-16T12:39:33+00:00` / `chatcmpl-2d31fce87ef…` / `https://uuapi.io/v1` → `2026-12-16T16:37:55+00:00` / `01a27fb7a60ce1145cdb…` / `http://127.0.0.1:8787/v1` |
| 16 | `kimi-k3.1-pro-silk-over-pad.md` | `a5b0439804e37fb71a6cfa2b9aa262f4c52fb244107084a8ef40eb2574561469` | `fd52bab80d65f25651e1f91ed39776ce499c195049b4f0fe0fe07bed0139e275` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 17 | `qwen4-max-client-native-minimal.json` | `c72cc4b3f0380159f8249d655cebe6c2f7478598de936307acb2c15fedaa197a` | `d6abced2b2f26734ab692ec87094605af773b1f7ca44aef22dacf120a88ba4d8` | `2026-12-16T12:50:58+00:00` / `chatcmpl-1e5ec856-13…` / `http://127.0.0.1:8787/v1` → `2026-12-16T16:42:20+00:00` / `chatcmpl-b8713441-0c…` / `http://127.0.0.1:8787/v1` |
| 18 | `qwen4-max-client-native-minimal.md` | `641608c25ebeba2da71990575448b278702354c0b8ae372f4ba33846399d1031` | `58676fa90252650d116eda3f8cd1f00080622c691dd5ccfd7d570a8ba2e1492b` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 19 | `qwen4-max-good-board.json` | `225ad6525f3523ce88265418d661ef8f141160ec64c330f1e9b3091bef47da75` | `add0a82fcdcd561a7a5d9b58f65abd8a4ac503df70fe2d9a56ab1e51575fc6cb` | `2026-12-16T12:41:11+00:00` / `chatcmpl-2a685c64-08…` / `http://127.0.0.1:8787/v1` → `2026-12-16T16:25:44+00:00` / `chatcmpl-9316a3a8-bc…` / `http://127.0.0.1:8787/v1` |
| 20 | `qwen4-max-good-board.md` | `f12fd4132095dd6f8234ef03827c57821bf08868da689c41a510bf5f5e0cd870` | `573a225b6c1bd56e376d6d793c3feed2cd2fc9aa0244e11b452be82e136aac8f` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 21 | `qwen4-max-sch-pcb-mismatch.json` | `31fefd7bde25a7cc13d1134412db81b9daacbdb7d459db559f0657e8b1b347a2` | `4774386493c1a839f085fdb9316fc0eb7e5157c1c61f1c3377fab5f8f5459e19` | `2026-12-16T12:41:48+00:00` / `chatcmpl-f3168d4d-49…` / `http://127.0.0.1:8787/v1` → `2026-12-16T16:26:19+00:00` / `chatcmpl-997189e9-ad…` / `http://127.0.0.1:8787/v1` |
| 22 | `qwen4-max-sch-pcb-mismatch.md` | `da2118c755cd45f888d9a53426982dea710fdb04667ec41a74a93eb2ddd0b8d7` | `31657215575ec218eda44890da1714cfa2971f7635fa519dbe094c95ced6577c` | 对应同路径 JSON 重跑后重生成的 MD 报告 |
| 23 | `qwen4-max-silk-over-pad.json` | `67a6cd2033d48e54ff25a4e6a3fffc333e85d112bd1d95427ec6db182f05e6ba` | `1939b02c1969755491938a3d8f6118f5e86f5918d16333e52ebac63b458e78ce` | `2026-12-16T12:44:05+00:00` / `chatcmpl-c021083a-49…` / `http://127.0.0.1:8787/v1` → `2026-12-16T16:28:41+00:00` / `chatcmpl-5c7527b0-11…` / `http://127.0.0.1:8787/v1` |
| 24 | `qwen4-max-silk-over-pad.md` | `263a37d07def286c009297625c41f7fa72dfca893f082bd2120d3f19ad1026b7` | `0b02106458e8a655df5288d7fb6dc8ba9038593699361337af4b571ae5515094` | 对应同路径 JSON 重跑后重生成的 MD 报告 |

A 类完整归档原件路径统一为：`evidence/archive/rc2-pre-rc3/{原相对路径}`（例如 `evidence/archive/rc2-pre-rc3/docs/ai-runs/`）。每项 `anchor_commit` 为 `d97531906990f52455fe844a3feaf52aadf2fa2f`，`current_source_commit` 为 `9b35fe559f711015548f10874310ffcdf705c154`。

## 4. B 类：公开发布前路径脱敏（7 文件后处理核验；当前 6 个 raw 在档 + 1 个隐私撤回）

`6e9be39` 为公开发布候选把开发者机器绝对路径替换为占位符。逐文件用旧/新 UTF-8 文本做替换后全等比较（`path_only_verified: true`），替换之外所有字节与判定一致；没有重新调用模型、没有重算指标。当时把脱敏前 raw 原样归档以便追溯；**v0.2.1 隐私修复发现其中 `google-adapter-identity.txt` 的 raw 第 16 行保留未脱敏本机用户目录路径，已把该 raw 从当前归档目录和当前 SHA-256 清单移除，仅保留 legacy/账本中的旧哈希摘要锚、账本隐私标记和已脱敏当前文件**。其他 6 个 raw 仍原样在档并继续硬校验；旧 raw 可能仍留在未重写的 Git 历史对象/已发布冻结附件，本修复不声称清除历史对象。

| # | 当前文件 | 旧 SHA-256（脱敏前） | 当前 SHA-256（脱敏后） | 原样锚点 | 脱敏内容与核验 |
|---:|---|---|---|---|---|
| 1 | `docs/ai-runs/google-adapter-identity.txt` | `f9b6327ce484da9c41835cf5643c0fcccae004da2196d78483653b32e661f379` | `3e5d8c5dec1e61d5fd15764041dd6a1243aa142afcaa7eb84801d3c25ba771c3` | `5ac97c0` | 本机用户目录替换为 <home>；仅脱敏路径，工具输出其余字节一致。 |
| 2 | `docs/closed-loop/after-project.apply-manifest.json` | `66f550d6b9ece68ae5d8853fcd1845124fe1a2bc67ac22f836b8db147438bf21` | `0dd92f226c3edb27e2f34070de7b41c85c312112d10df7eaf277584b65008132` | `5ac97c0` | source_project/work_dir 的工作区前缀替换为 <workspace>（2 处）；仅脱敏路径。 |
| 3 | `docs/closed-loop/run-log.json` | `50e5128468595c1f1935de2878fe2ad0e3d47aff5724fce731cb51eac038d0a6` | `ec77b2fd50b4b9bbcd4214f67547b5a89e3c1702896acc5d09d8e49fa4cbab14` | `0aef1b5` | apply_result.work_dir/manifest_path 的工作区前缀替换为 <workspace>（2 处）；仅脱敏路径。 |
| 4 | `docs/eda-evidence/detect.txt` | `8d7f059a6882f3f0f7fe15839ced01ad9e8389b0d80fb5f88b229493b2423953` | `ddebc2842a917025d723d7fadc43bf3fab5deaf414c10522eb38f3aff0fc026e` | `cb4c532` | EDA 安装绝对路径替换为 <lceda-install>（3 处）；仅脱敏路径。 |
| 5 | `docs/eda-evidence/open.txt` | `63b40c968128d66adbe5481a31ceb3968b552b2479476b3a6a8abde629876bfd` | `22f08c2d15704d442e364de83d97120a01426877ff51b05cf2f235e6d52d8423` | `cb4c532` | 打开工程结果的 path 中工作区前缀替换为 <workspace>；仅脱敏路径。 |
| 6 | `docs/verify-evidence/inspector-check-bad.json` | `498e18042e70d785ce9eae39c536242fe978f0729169fcaee44867c605a6e40e` | `e53754f9fb1ea0f254aa1b5071f86318cb09e2f3db0452ddc6f1437f08eb24da` | `fdbf72f` | content[0].text 内嵌报告 project.root_dir/index_file 的工作区前缀替换为 <workspace>（2 处）；仅脱敏路径，isError/判定不变。 |
| 7 | `docs/verify-evidence/inspector-check-good.json` | `f8ce811bace7a7728b5df0c27c4d1c18ed2a5c0cbd64258da2c7fac8b7a6cdfc` | `afe145cf57246fdb1d8e5e6ee45b162469e7ab90cf7ac8237ae9cd36ac81bf1c` | `fdbf72f` | content[0].text 内嵌报告 project.root_dir/index_file 的工作区前缀替换为 <workspace>（2 处）；仅脱敏路径，isError/判定不变。 |

- 仍存的 6 个脱敏前 raw 原件归档在 `evidence/archive/pre-publication/{原相对路径}`；每项 `current_source_commit`=`6e9be39155794273e3c28d58944543b904e54903`。`google-adapter-identity.txt` 的账本条目 `category=redaction_home_path`、`old_sha256=f9b632…f379`（完整值见 JSON）与 `archived_original` 历史路径字符串保留作历史锚，但新增 `privacy_withheld: true`、`original_bytes_available: false`、非空 `privacy_reason`；`old_sha256` 不再宣称有可取得的当前归档原件，不得用脱敏后字节或其他文件冒充旧哈希。
- 这 7 个文件的“候选当前证据”是脱敏后字节，因此当前清单绑定当前脱敏件；6 个在档 raw 仅作历史追溯，1 个隐私撤回 raw 不再随当前树提供。当前 `evidence/checksums.sha256` 共 **244 项**（原 245 项仅移除该 raw 行，其余哈希行未改写）；`reconciliation.json` 仍 31 条逐项账本，其中仅该条 `privacy_withheld=true`。约束与放回 raw 的负向门禁见 [evidence/README.md](README.md)。

## 5. 兼容矩阵重建（`docs/compat-manifest.json`）

- 旧 `docs/compat-manifest.json`（RC2 快照）已原样归档：`evidence/archive/legacy/compat-manifest.d975319.json`；其旧哈希/来源提交记录在 `evidence/reconciliation.json#historical_matrix_snapshot`。
- 旧矩阵不只是哈希过期：12 组重跑行的 `requested_at`/`request_id` 仍是 RC2 旧值；Kimi 4 组通道已变，旧矩阵仍计为第三方代理。旧通道计数：第三方代理 **18**、CLI **4**、官方直连 **0**、本地反代 **4**；按当前真实归档为 **14 / 4 / 0 / 8**。
- 已按真实归档用修订后的 `scripts/build_compat_manifest.py` 重生成当前矩阵：`schema_version` 保持 1，`totals` **不变**（vendors=6、models=7、common_benchmark_runs=24、extra_model_runs=2、total_runs=26；结构 6×4 无缺格、无重复/悬浮/未登记）。
- 当前顶层 `freeze_code_commit` 明确为 `mixed:rc2=c287c768…;rc3-rerun=704abfb…`，并写 `run_sets`：`rc2-historical` 14 组（RC2 冻结 `c287c76`）、`rc3-rerun` 12 组（RC3 候选 `704abfb`，src tree `799e7b0…`，来自 `docs/rc3/evidence/model-matrix-rc3.json`）。逐 run 新增 `run_set`/`freeze_code_commit`/`archive_sha256`，不再把 26 组都标成 RC2 同版本。
- 生成器对归属不明的新归档宁可报错而不默认套用任一版本；RC3 版本锚与旧 RC2 快照都参与归属判定。

## 6. 重建后的可验证闭环

- `evidence/archive/`：**30 个当前仍存的历史原始件**（24 个 RC2 重跑前原件 + 6 个仍存的脱敏前 raw）+ 1 项已撤回 raw 的历史摘要锚（不再有文件）+ 旧 RC2 清单/旧矩阵快照；`evidence/archive/.gitattributes` 以 `* binary` 保护历史原始字节不被行尾转换，当前归档案卷共 33 个文件（另含 `.gitattributes`、旧清单、旧矩阵）。
- `evidence/reconciliation.json`：31 项逐文件账本（旧/新完整 SHA-256、分类、归档原件路径、版本锚、重跑元数据/脱敏说明）与矩阵对照；其中 `google-adapter-identity.txt` 显式标记 `privacy_withheld: true`、`original_bytes_available: false`、非空 `privacy_reason`，其余 30 项不豁免原件要求。
- `evidence/checksums.sha256`：对当前仍存受管证据、原档原件与版本锚维护的 244 项清单；v0.2.1 隐私修复仅移除 1 行 raw，旧值先经账本门禁核对才更新，不是裸 `--write` 抹平。当前已脱敏 `docs/ai-runs/google-adapter-identity.txt` 仍绑定 `3e5d8c5…71c3`。
- `scripts/verify_evidence.py`：校验文件存在/缺失/篡改/未登记/重复之外，还校验：(1) 旧→新每项变更必须有账本且新哈希=当前文件、31 项无漏记；旧哈希=归档原始件对 30 项成立，隐私撤回的 1 项只核对 legacy 旧摘要锚并强制 raw 不存在（存在即失败，即使哈希正确也报隐私冲突），不得伪造旧哈希；(2) 矩阵无幻影/未登记/缺格/重复格，计数由真实行复算，行内哈希与重跑元数据由当前归档独立复算匹配；(3) `--write` 遇未入账的既有哈希变化会拒绝写入，仅允许显式隐私撤回条目对应的清单行被移除且旧摘要必须等于账本 `old_sha256`。
- `.github/workflows/ci.yml`：发布门禁实际执行 `python scripts/verify.py --all`（含真实仓库 `scripts/verify_evidence.py`），另加扩展 `npm run verify` job（以最终扩展脚本为准）；回归测试同时校验真实清单/矩阵并做临时目录篡改负向测试。

## 7. 边界与需同步口径

- 本次保存的是历史原件与可验证字节绑定，不新增外部模型调用，不把 RC3 的 12 组重跑包装成 6 厂商全部同版本重测，也不把中转通道称为官方直连认证。
- **隐私撤回边界**：当前仓库/当前归档不再携带 `google-adapter-identity.txt` 的未脱敏 raw；旧摘要仍作为历史锚保留、未改写，已脱敏当前文件未改。该撤回不重写 Git 历史、不撤回已发布冻结附件，也不等于“所有旧字节从所有历史位置清除”；如未来重写仓库历史/发布新证据包须另行评估。
- `docs/rc3/MODEL_MATRIX_RC3.md`、README/发布说明等等对外文档由 `docs-fixes`/lead 同步：旧 RC2 被覆盖的 24 文件只存在于证据归档，当前目录对应字节是 RC3 重跑；旧矩阵仅历史归档，当前矩阵为混合版本。
- 本机运行环境缺少的外部 live 项（真实 EDA 客户端、付费模型 API）在 `verify.py --all` 仍只记 SKIP/NOT RUN，不作为 PASS，也不伪造实时复测。
