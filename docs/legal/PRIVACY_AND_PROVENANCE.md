# 公开材料隐私、路径与来源说明

#嘉立创EDA AI生态热身赛

> **归档说明：** 本页是第二轮发行整改时点的审计记录；文中“尚未发布”“本轮未录制”等描述当时阶段，不代表最终状态。CC1 随后已作为 GitHub Pre-release `competition-rc1` 公开发布，正式主视频 V2.1 已公开；当前状态与入口以根 [README](../../README.md) 和[目标验收表](../final/product/ACCEPTANCE_TABLE.md)为准。

> 审计范围：第二轮发行整改候选源码树、公开文档、公开截图、冻结发行附件、Project REAL 展示包。  
> 审计日期：2026-12-17。只检查本候选涉及的文件，不浏览其他私人目录；发现问题只报告位置与类型，不在报告中复述实际凭据。

## 1. 已执行的检查

| 检查项 | 方法 | 结果 |
|---|---|---|
| Git 元数据/指针 | 遍历目录与文件，检查 `.git` 目录/文件、嵌套仓库 | 公开源码树无 `.git` 目录、无 `.git` 指针文件 |
| 构建缓存/无关产物 | 检查文件名与目录：`node_modules`、`.venv`、`venv`、`__pycache__`、`.pytest_cache`、旧 ZIP/wheel/eext、日志 | 源码候选无缓存目录、无旧发行 ZIP、无构建 venv |
| 开发机绝对路径 | 扫描盘符路径、`Users\...`、`/home/...`、工作区目录名 | 文档与公开证据中的个人路径已脱敏；产品源码中的平台标准路径、测试合成字符串与质量门检测正则单独分类，不作为隐私删除 |
| 内部流程材料 | 检查验收对话、蜂群/协作调度记录、内部版本门禁、临时日志、等待批准状态、内部路径 | 已从公开源码树移除内部验收报告、提交/视频草稿、独立代理原始日志与旧整合草稿 |
| 凭据类字符串 | 扫描 GitHub/OpenAI/AWS 形式 token、私钥块、Bearer、API key 赋值 | 命中均为测试合成夹具（见下），未发现真实凭据；未输出实际内容 |
| 个人数据 | 检查邮箱、用户目录、私人截图、账号、本机配置 | 未发现邮箱、真实账号信息或私人聊天截图 |
| 图片 | 逐张查看公开主视觉与关键截图；其余沿用 provenance 记录与哈希 | 关键截图仅显示本软件、演示工程与公开 EDA 界面，无用户名、私人路径或聊天内容 |
| 链接 | 检查 Markdown 相对链接与资产引用 | 公开入口已修复；仍留在冻结产品目录内的历史扩展文档链接问题单列，见第 5 节 |

## 2. 路径与内部材料处理分类

### A. 必须移除的个人环境路径

已对公开文档/证据中的工作区盘符路径、用户目录与临时目录等开发机绝对路径做脱敏，替换为 `<repo>`、`<workspace>`、`<home>`、`<temp>` 等清晰占位符，并保留真实技术语义。  
记录性文件（JSON/Markdown 日志）只改环境路径字段，不改 verdict、断言、哈希或计数；逐文件差异见公开发行交付的 `manifests/PUBLIC_DIFF.patch` 与 `manifests/DIFF.json`。

### B. 已参数化的脚本示例路径

历史复现脚本中的硬编码工作区路径已改为命令行参数或环境变量默认值，例如：

- `rc3_flagship_prepare.py`：`EPRJ3_FLAGSHIP_SOURCE` / `EPRJ3_FLAGSHIP_OUT`
- `rc3_profile.py` / `rc3_annular_investigation.py` / `rc3_perf_true_cold.mjs`：`EPRJ3_FLAGSHIP_BOARD` / `EPRJ3_FLAGSHIP_AFTER`
- `rc3_visible_netlist.py` / `rc3_official_crosscheck.py`：`EPRJ3_LCEDA_EXE` / `EPRJ3_RC3_DEMO`
- `rc3_agent_experiment.py` / `rc3_agent_abc_experiment.py` / `rc3_p0_1_repro.py` / `rc3_package_smoke.py`：`EPRJ3_RC3_DEMO`
- `rc3_candidate_reproduce.py`：`EPRJ3_VALIDATE_SOURCE_JS`
- `rc3_cdp_smoke.mjs`：`EPRJ3_CDP_SMOKE_PNG`

### C. 可保留的公开历史证据

保留 RC2/RC3 真实运行结果、测试结果、Project REAL 报告、证据索引、来源与固定 revision。保留公开 GitHub 地址、官方物料来源、模型名称/版本、历史版本标签与缺陷记录；不把这些正常事实当作隐私删除。

### D. 影响首次体验的引用

在第二轮发行整改时点，公开根 README、快速开始、评委指南、Windows/扩展入口、Release 候选说明已按当时状态修正命令、版本号、哈希与统计口径。随后 CC1 已公开发行，最终状态已统一更新至根 README、[评委指南](../final/judges/JUDGES_3MIN.md)、[快速开始](../final/quickstart/QUICKSTART.md)、[目标验收表](../final/product/ACCEPTANCE_TABLE.md)与[发行记录](../final/release/RELEASE_CANDIDATE.md)；旧内部流程文档不再作为普通用户入口。

### E. 冻结文件与后续分发边界

- 产品指纹范围内的冻结旧文档继续保留原样以维持 `bd4b0ceb…` 指纹（见第 5 节）；公开入口、当前状态与已知边界统一在 `docs/final/` 与根 README 维护。
- ~~是否在公开发行时移除未声明许可的旗舰工程历史截图~~（第二轮已实际移除 15 张并从第二轮公开候选修正引用；见[第三方许可审计](THIRD_PARTY_LICENSES.md)）。
- Project REAL 第三方改版设计源保持不分发；如未来扩大分发范围，再按第三方许可审计单独评估。

## 3. 移除的内部过程材料（不在公开源码树）

为保证普通用户拿到的仓库不包含验收对话、调度记录和旧草稿，公开源码树移除了以下类别（原始冻结快照仍由交付方只读保留）：

- 内部验收报告与过程对话目录；
- 旧 `docs/SUBMISSION_*`、`VIDEO_*`、`COMMUNITY_*`、更新模板与阶段性交付草稿；
- 独立代理原始实验日志；
- 旧版 README/Release Notes 草稿与整合迁移说明；
- 第三方研究页面整页抓取副本（保留来源链接，不复制上游页面）；
- 旧 `README_DRAFT.md`、`RELEASE_NOTES_DRAFT.md` 等重复材料。

## 4. 凭据类扫描：命中与判定

以下命中均为**测试合成夹具**，不是实际凭据，因此未删除测试、未改写测试语义：

| 文件 | 类型 | 判定 |
|---|---|---|
| `scripts/competition/model-matrix/selftest.py`（密钥扫描自测行） | OpenAI 形式的假 key 字符串 / `api_key=` 赋值 | 测试注释明确标明 synthetic fixture，用于验证扫描器能命中 |
| `tests/competition/test_gate_helpers.py`（密钥扫描自测行） | 假 OpenAI key、假 AWS key、假 RSA 私钥头 | 单元测试拼接的扫描器夹具，不是真实密钥 |
| `tests/test_ai_report.py`（mock 配置行） | `MOCK_API_KEY = "sk-mock-test-key"` | 单元测试 mock 值 |

未发现邮箱地址、真实 GitHub token、AWS key、私钥文件、Bearer token 或生产账号凭据。质量门与本次审计均不打印命中值。

## 5. 仍保留在冻结产品目录中的历史项（不修改以保持指纹）

以下文件位于产品指纹或样例指纹覆盖范围。为保持 `product_source_fingerprint = bd4b0ceb5107a368a7390f0b512115462a5ba10c91ecd32dccca8746eae014cc`、`verification_samples_fingerprint = 53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498` 与冻结二进制对应关系，本轮**没有修改**它们：

- `packaging/windows/README.md`：历史构建说明，仍含旧验收状态与旧内部路径措辞；公开入口改用 `docs/final/windows/BUILD.md`。
- `packaging/windows/docs/CANDIDATE.txt`、旧构建说明：保留验收前状态。公开文档已说明其历史性质。
- `extensions/lceda/README.md`、`extensions/lceda/docs/*`：扩展冻结版本的历史验收/迁移文档；公开入口改用 `docs/final/extension/` 下的重写指南。
- `extensions/lceda/docs/research/*`：项目自写研究笔记（不是整页抓取副本），含历史内部留档引用；不构成个人隐私或凭据泄露。
- `packaging/windows/launcher/` 中的系统目录、程序目录、本地路由与盘符字符串，以及部分测试中的扫描器自测：平台标准路径、路由或合成断言，不是个人账号信息。
- **测试文件中的真实开发机路径（已单独核查）**：`tests/test_annular_regression.py:16` 的 `FLAGSHIP = Path(r"D:\dshwork\rc3-demo-flagship\before")` 和 `tests/test_hardware_constraints.py:20` 的 `PROMPT_BADGE = Path(r"D:\dshwork\tmp-realscan\prompt-badge-4layer\board\rev3-4layer")` 是真实本机工作区路径，用于 `skipUnless` 可选外部工程测试，不是合成夹具；未包含用户名或凭据。为保持样例指纹本轮不修改，建议未来版本改为环境变量/命令行参数（会改变样例指纹，需 YG 批准）。`tests/competition/test_gate_helpers.py:87-95` 则是**合成测试数据**（假路径、假 OpenAI/AWS key、假私钥头），不是真实个人路径或真实凭据。详见 [TEST_PRIVACY_NOTES.md](TEST_PRIVACY_NOTES.md)。

这些冻结目录内历史文档的旧状态继续保留，以不改变产品指纹与已发布附件；它们不作为当前版本状态依据。公开入口与状态口径由 `docs/final/`、根 README 和 `competition-rc1` Release 统一维护。

## 6. 截图与视频来源

- 公开关键截图来自真实运行，来源、版本、采集方式与 SHA256 见 `docs/final/assets/provenance.json`。
- **第二轮许可处置**：未声明许可的 `prompt-badge-4layer` 布局截图共 15 张（`studio-flagship-2mm.png`、`flagship-*.png`、`m3-flagship-*.png`）已从第二轮公开候选移除；历史冻结资料保留不动，不重写 Git 历史。
- 第二轮审计时点尚未发布视频；此后 V2.1 正式主视频与社区短片已完成独立验收，正式主视频已在 [B 站](https://www.bilibili.com/video/BV1BFmozxEVS/)公开。公开仓库仍不包含内部录制 runbook。
- 扩展截图包含嘉立创 EDA 客户端界面；项目自述为“第三方开源工具，非嘉立创官方产品”，不主张对客户端 UI 或商标的权利。
- 截图不含私人聊天内容、用户账号、个人目录或密钥。

## 7. 可复核方式

- 公开候选文件清单与哈希：交付目录 `manifests/SOURCE_FILES.json`、`manifests/SHA256SUMS.txt`。
- 冻结原件与公开副本差异：`manifests/DIFF.json`、`manifests/PUBLIC_DIFF.patch`。
- 自动扫描记录：`evidence/audit-final.json`、`evidence/audit-after-path-sanitize.json`、`evidence/audit-initial.json`。
- 指纹：`manifests/FINGERPRINTS.json` 与 `manifests/FINGERPRINTS_original.json`。
