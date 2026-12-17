# EPRJ3 Doctor Studio v0.2.1 开发候选验收台账（unsigned prerelease 草案，尚未发布）

> **当前结论：** v0.2.1 仍在开发/候选阶段，目标是 **unsigned prerelease**，尚未创建 tag/Release、尚未冻结构建、尚未宣称已发布或通过最终全量验证。本页只记录当前可核事实、候选验证口径与历史发布记录，**不宣称全部验收或独立最终验收完成**。现行唯一状态入口是 [发布与证据状态](docs/RELEASE_STATUS.md)；v0.2.1 草案见 [候选发行说明](docs/RELEASE_NOTES.md)。最终验证数、构建身份与发布资产由 lead 在冻结/实际发布后回填，本文不预填通过结果或新版本摘要。

## A. v0.2.1 开发候选当前台账

| 编号 | 项目 | 当前状态 | 实际证据/边界 |
|---|---|---|---|
| A1 | 版本与文档口径 | 源码 0.2.1；开发/候选口径已统一 | `pyproject.toml`、`src/eprj3_doctor/__init__.py` 均为 **0.2.1**；README/状态/验收/发行说明区分“当前未发布 v0.2.1 候选”和“历史已发布 v0.2.0”；不把版本号上升写成已构建或已发布。真实开发 provenance 见 [provenance](docs/DEVELOPMENT_PROVENANCE.md)，不重写历史、不补造原始会话或动机。 |
| A2 | 包内 METADATA / CANDIDATE | 源口径已更新；产物待冻结构建实测 | 打包源 `packaging/windows/docs/CANDIDATE.txt` 已改为 v0.2.1 unsigned prerelease 发布包口径，不再保留 0.2.0“修复候选/尚未公开发布”旧文字；wheel METADATA 由 0.2.1 源码版本派生。当前**没有**已实测并发布的 v0.2.1 wheel/Windows 包；最终隔离 venv 的 `__version__`/METADATA/CLI、Windows `_build_info`/FileVersion/ProductVersion/包内 CANDIDATE 与附件 hash 须由 lead 冻结后实测回填。包内发布口径文字本身不等于外部已发布。 |
| A3 | 最终全量验证 | **待冻结收尾，不预称 PASS** | v0.2.1 最终 `python scripts/verify.py --all`、fixtures、证据段、各专项回归的完整数字由 lead 在冻结前按真实结果回填。历史 v0.2.0 的 867/865/2 skip 不套给 v0.2.1；专项测试通过不扩大成全量/独立验收通过。 |
| A4 | 候选修复范围 | 开发项，逐项以实际代码/专项回归与最终冻结为准 | 多板语义 Diff 作用域身份与全几何；非法载荷 schema 隔离与 DELETE_DOC 归并；堆叠引脚完整状态/NC/歧义优先级与未知量纲；关规则演示 `config_changed` 与基线信任分离；BOM 分组/同 board_uuid 多 PCB 物理文档隔离/固定规则 id；Studio 多板 Diff 分组与语义行键盘可访问性。本文不把计划项直接写成发布版全量验收通过。 |
| A5 | 签名非目标 | 目标是 unsigned prerelease 草案 | 签名不列为 v0.2.1 目标；不称已签名、有效签名或正式稳定版，不对未构建的 EXE 预称 Authenticode 实测结果。若冻结产物无受信签名，待实测后如实记录。 |
| A6 | 证据完整性与归档隐私 | 隐私修复范围与验证见专项记录 | 当前归档不得保留含未脱敏本机用户目录路径的 raw 原件；旧摘要仅作 legacy 历史锚，不伪造哈希，不声称当前仓库仍可取得原件或已清除 Git 历史对象。账本/校验/回归的实际命令输出由证据与文档代理收尾记录；最终全量门禁仍由 lead 冻结前复跑。 |
| A7 | 第三方许可与示例替换 | **v0.2.1 许可风险未关闭，不称全部替换/清零** | 历史 `eprj3-example`（`easyeda/easyeda-eprj3-format @211ebee…`）缺 LICENSE，v0.2.0 发布时待确认；v0.2.1 专项已删除旧独立目录并新增明确 MIT 派生 `tests/fixtures/mit-example`、更新相关引用，其来源为 `typec-breath-led`/`agent-eda-flow @ fb441236…`（MIT），Notice 列明仅 10 个位号可见丝印 y +100 mil 的修改及逐文件哈希，详见 [来源事实](docs/legal/THIRD_PARTY_PROVENANCE.md) §2.2与 `THIRD_PARTY_NOTICES.md`。**但专项逐 SHA256 审计仍发现 11 个旧 easyeda 派生 fixture 目录、265 个当前文件与无明确许可旧例逐字节相同且无 NOTICE（good-board/project、dfm-testpoint 各 13；dfm-annular、dfm-clearance、sch-pcb-mismatch、silk-over-pad、no-outline、dup-refdes、floating-net 各 12；drc-cases 12 场景 144；multiboard-scope 约 11+）；当前仅 typec-breath-led 与 mit-example 来源已确认，残余派生待权利方确认/重派生，属未关闭风险。** 历史 rc3 旗舰 PNG 14 张仍存、Git 历史保留，**未清偿**；P01/P03 设计源不分发。 |
| A8 | 模型兼容性 | 加工案例，非认证；v0.2.1 未重测 | CC1 后 4 输入/28 份加工回答、渠道返回七个模型 ID、作者记录 27 份符合其判据、六个模型 ID 归档 4/4、MiniMax 3/4（M2 有可机械复核 ID 抄写异常）；原始完整回执/上游认证缺失。**v0.2.0 与 v0.2.1 候选均未重测模型**，不称官方认证/全部兼容。 |
| A9 | Project REAL | 内部研究展示，不可全量复现，正式最终 JSON 待产出 | 内部新核心摘要 75/8/2、十次 8 FAIL+2 INC 不是最终独立验收，也不是 v0.2.0 或 v0.2.1 候选验收；原始 runs/workspaces、冻结规格/基线与官方回执未公开。T06 披露较完整、T03 仅较弱披露旧 DeviceName 链接且未点名 PARTTYPE 后果，原始报告未公开，只按加工审计引文强度，不作全量认证或隐瞒判定。 |
| A10 | 扩展、真实环境与视频 | 不扩大历史 v0.2.0 已发布事实；v0.2.1 未宣称新扩展产物 | 历史 v0.3.2 已作为 v0.2.0 附件上传（见历史章节），真实 EDA 客户端 v0.3.2 复验未执行；未做独立干净 Windows 虚拟机最终验收；扩展广场上架未由本仓库宣称。**FIX40 视频简介未改**，B 站历史视频保留旧口径，不作新版本签名/模型重测证据。 |

## B. 历史已发布 v0.2.0（unsigned prerelease）实际记录

> 以下均是 v0.2.0 历史事实，保留用于追溯，不是 v0.2.1 候选的验证/构建/发布结果。v0.2.0 发布后先有文档回填，随后 CI、测试、打包可移植性维护**无运行时变化、含 CI/测试/打包维护**；再之后才进入含运行时修复的 v0.2.1 开发候选。

- **发布身份**：v0.2.0 已作为未签名 GitHub **Pre-release** 公开发行。产品源码基线提交 `caa6932ca177d81c5841bf4b7c7a1f3716039ee8`，annotated tag `v0.2.0` 对象 `ccaf0dc2f6204c0a72d0ba7e90e99ade61e43419` 解引用该提交；Release `id=486568183`，<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.0>，`prerelease=true`、`draft=false`。发布身份为 unsigned prerelease，当时两 EXE `NotSigned`，不称正式稳定版或已签名。
- **v0.2.0 当时验证**：最终预提交 `python scripts/verify.py --all` 记录离线 discovered **867** / passed **865** / failed **0** / errors **0** / inconclusive **0** / skipped **2**（symlink），Offline PASS；fixtures 全 PASS；证据段 PASS；官方 validator integration 缺脚本 SKIP，live EDA/模型未执行。这是 v0.2.0 发布前本地记录，不证明 v0.2.1 已通过。
- **v0.2.0 当时包事实**：洁净 HEAD `caa6932…` 重建的 `_build_info` 记 `dirty=false`、`dirty_files=0`、core `0.2.0`、tag `release-0.2.0`、input_fingerprint `83dc25853fae0736dafaf12da2d3b583b5b36d6a0ad2121f9e4e7ddcf7832991`；两 EXE FileVersion `0.2.0.0`、ProductVersion `0.2.0`、ProductName `EPRJ3 Doctor Studio`、Company `eprj3-doctor contributors`、`NotSigned`；历史包内 1230 文件哈希/输入清单通过。wheel 隔离 venv 当时实测 `__version__`/METADATA/CLI 为 0.2.0，安全语义经代理记录；v0.3.2 扩展包内嵌 Apache 原文与声明、经扩展代理回归记录，真实 EDA 客户端复验未执行。以上仅历史。
- **v0.2.0 已发布资产（历史 GitHub API 身份）**：

| 资产 | 大小（字节） | SHA256 |
|---|---:|---|
| `eprj3_doctor-0.2.0-py3-none-any.whl` | 274,386 | `d9b77743fb7ed558ec41c4e91714c9471a606bbacf078cc1ec04f4fdcfe3a5a6` |
| `EPRJ3-Doctor-Studio-Windows-x64.zip` | 20,265,911 | `c6a18232025b21cad9bb8d9df3089c0808487e8d3f100bea17c8c9402a3beef6` |
| `eprj3-doctor_v0.3.2.eext` | 69,382 | `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| `eprj3-doctor-0.2.0-source.zip` | 18,495,900 | `c428b2c848a240aa6f405c29c9859548f5dbe131e8cbb2ad9f9e58c601d7420e` |
| `SHA256SUMS.txt` | 395 | `841a781db7c3a6e8afd414d7ff3669040a182e1c44303f06551750c007f5633d` |

- **旧 Release 处置**：旧 `competition-rc1` Release id `485689953` 的原 tag/附件未动，正文已加历史预发行/已知缺陷/由 v0.2.0 替代声明并保留原正文；旧附件仅历史追溯。v0.2.0 扩展本地洁净重建字节 `4c6a8594…debd49bc` 是历史本地 ignored 新字节（JSZip 时间戳非确定性），不是上传附件 digest。详细记录见 [v0.2.0 历史发行说明](docs/release/V0.2.0_RELEASE_NOTES.md)。

## C. 历史 CC1 记录（只适用于 `competition-rc1` 冻结快照）

| 项目 | 历史记录（未重新认证，不与 v0.2.0/v0.2.1 混算） |
|---|---|
| 历史身份 | CC1 `competition-candidate-1` Pre-release 标签 `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，Tree `a0245cdfa68f375ef328adffbb86f5cf5883c123`；旧 tag/附件未动，正文已标注被 v0.2.0 替代。 |
| 历史测试数字 | 项目方记录 686 项中 685 通过、1 平台跳过、0 失败、0 错误；核心 643 中 642 通过、1 跳过。完整独立验收原件未公开，只属旧冻结项目方记录，不与 v0.2.0 的 867/865/2 skip 或 v0.2.1 候选混算。 |
| 历史产品规格/Windows | CC1 的 18 断言/13 MCP/旧 Windows 脏构建未签名等保留历史口径；旧 Windows ZIP 哈希只证旧附件完整性。 |
| 历史模型 | 加工案例非官方认证，v0.2.0 与 v0.2.1 未重测。历史 RC2 机器清单锚为 6 家厂商 / 7 个模型 / 26 组运行（24 组共同基准 + 2 组额外模型补充）；当前 `docs/ai-runs` 混有 14 组 RC2 原件与 12 组 RC3 重跑件，旧件另存，逐项见[证据对账](evidence/RECONCILIATION.md)。 |
| 历史 Project REAL | V2.1 内部研究不可全量复现，正式最终 JSON 待产出，T03/T06 只按加工引文强度。 |
| 历史许可 | 旧 v0.3.1 未内嵌 Apache；v0.2.0 扩展 v0.3.2 已上传包内嵌原文；旧 easyeda 示例无明确许可，rc3 旗舰 PNG 14 张未清偿，P01/P03 设计源不分发。v0.2.1 的示例替换事实另见来源页，不反写历史。 |

## D. 证据边界与未完成项

- **未发布**：v0.2.1 尚无 tag/Release/实际附件/最终全量通过记录；最终发布事实由 lead 回填。unsigned prerelease 是目标；签名不是本轮目标，未声称新版本已签名或稳定。
- **未扩大宣称**：真实 EDA 客户端 v0.3.2（及后续新包）复验未执行；未做独立干净 Windows 虚拟机最终验收；v0.2.1 模型未重测；Project REAL 正式最终 JSON 待产出；历史旗舰 PNG 与旧 rc3 归档未清偿；FIX40 视频简介未改；扩展广场上架未宣称。
- 有限离线 DFM 不替代官方完整 DRC，不保证完整电气/实物正确；官方 validator 缺外部脚本与 live 项未跑时仍记 SKIP/NOT RUN，不写成通过。

## E. 核对命令

```bash
python scripts/verify_evidence.py          # 当前清单/矩阵/账本；隐私移除规则见 evidence/README.md
python scripts/build_compat_manifest.py --check
python scripts/verify.py --all             # 最终候选由 lead 冻结前实跑并回填；不上旧数冒充 v0.2.1
python docs/cc1-matrix/verify.py           # 仅 CC1 归档哈希/机械一致性；SELF-REPORTED，不补模型原始回执
```

历史正式说明见 [v0.2.0 历史发行说明](docs/release/V0.2.0_RELEASE_NOTES.md)，当前候选草案见 [v0.2.1 候选发行说明](docs/RELEASE_NOTES.md)，实际发布与限制以 [发布与证据状态](docs/RELEASE_STATUS.md)为准；旧 CC1 详细材料保留在 [CC1 历史验收记录](docs/final/product/ACCEPTANCE_TABLE.md)。
