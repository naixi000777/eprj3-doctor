# 嘉立创 EDA 扩展 v0.3.3 已发布包证据与真实客户端复验

> **状态：已作为 GitHub unsigned Pre-release 公开发行；包内运行时与下面的最终附件逐字节对应。** 这是编辑器的 **v0.3.3**，主产品/Studio 仍是 **v0.3.1**，两条版本线独立。扩展是第三方 MIT 开源只读工具，不是嘉立创官方产品，不替代官方 DRC。

## 1. 发布身份与实际附件

| 对象 | 已核对事实 |
|---|---|
| 发布源提交 | `a3ae04943c97122b268563c25685d03ac39df86b`，已推送 `main`，提交说明 `release(lceda): prepare v0.3.3 package documentation`；扩展三个清单根版本均为 `0.3.3`，运行时修复在父提交 `35b13eff12498eaee164566c26cf0f0e6f4ca555` |
| annotated tag | **`lceda-v0.3.3`**，tag 对象 `8d21e9e92c7a4e312e843e0d675200fc43e1da83`，解引用到 `a3ae04943c97122b268563c25685d03ac39df86b`；远端 `refs/tags/lceda-v0.3.3` 与 peeled 引用均已核对。用独立前缀避免把扩展发行误当主产品同名版本 |
| GitHub Release | **id `486935481`**，[`lceda-v0.3.3`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.3)，标题 `EPRJ3 Doctor LCEDA extension 0.3.3 - M9/C10 semantic alignment (unsigned pre-release)`；API 读回 `draft=false`、`prerelease=true`、`published_at=2026-12-17T19:49:08Z`（上海时间 2026-12-18 03:49:08） |
| 发布源 CI | run **`50141738398`**，提交 `a3ae049…`，**completed / success，8/8 jobs 成功**：扩展验证、provenance、wheel 元数据、上游哨兵、Ubuntu 3.10/3.11/3.12 与 Windows 3.11 发布验证 |
| 后续文档回填 | 发布后的仓库证据提交只回填文档/证据；**不移动 tag、不改已上传附件**。归档内 README/CHANGELOG 是发布构建时冻结的版本说明，实际 Release 身份以本页和 [Release API 原始回执](release-api.json)为准 |

本次 Release 的 GitHub API 实际附件数为 **2**（不是复用或重传主产品资产）：

| 发布附件 | 字节数 | SHA-256 | GitHub asset |
|---|---:|---|---|
| [`eprj3-doctor_v0.3.3.eext`](https://github.com/naixi000777/eprj3-doctor/releases/download/lceda-v0.3.3/eprj3-doctor_v0.3.3.eext) | **70,781** | `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316` | id `897535711`、`state=uploaded`、API `digest=sha256:f72d8b1b…cc3316` |
| [`SHA256SUMS.txt`](https://github.com/naixi000777/eprj3-doctor/releases/download/lceda-v0.3.3/SHA256SUMS.txt) | **91** | `945279706e871b54d46e2537f1d4ccba0a799541a073145691d25a60102957a2` | id `897535712`、`state=uploaded`、API `digest=sha256:94527970…2957a2` |

- 用公开 Release 重新下载两个附件到仓库外的独立目录，逐字节重算大小与 SHA256，均与清单、GitHub API `size`/`digest` 和本地已导入预检档相同；清单里的文件哈希匹配。
- 本地发布预检档、从 `lceda-v0.3.3` 洁净导出的构建产物、公开重新下载的附件三者 SHA256 同为 `f72d8b1b…cc3316`。这是对实际上传字节的核验，不以“重建过所以应当相同”代替。
- ZIP 含时间戳；其他时间重建可能得到不同整体归档哈希。发布身份以上表为准。

### 实际附件内嵌的关键字节

| 归档成员 | 字节数 | SHA-256 |
|---|---:|---|
| `extension.json` | 2,590 | `4fa549ce6e7f366eeb077d3821dcca56f7f177be8938e2136b022a8a6095d8ca` |
| `dist/index.js` | 48,910 | `db9e345292c037082c15d38f6eba1fd0dcd0aff21a66133ff390841454ed5f37` |
| `iframe/doctor.html` | 61,000 | `1fcd42ee9d960435b78960b78da60289ef6992d625689936689103e3c4a510a1` |
| `README.md`（随包冻结） | 5,148 | `e49d7f0f624f22cd836aba12fbb08067e131b529328a495e6f2c6802b4c73e22` |
| `CHANGELOG.md`（随包冻结） | 5,937 | `0f9599e20b03677ce74269b540904e4467bf6737611d8aa9e867767888209292` |

包内 README 不再写“尚未发布/未来 Release”，改为指向版本化证据；它仍不能随发布后回填自动变化。早期公开的 v0.3.2 `f0fa…` 与全部旧 tags/Releases/附件保持原字节，不把本页结果回填到旧版。

## 2. 最终发布字节的自动化核验

以下均为发布前对同一候选字节的最终重跑；公开下载后的归档重新解包，又在**下载物解包目录**上重跑了菜单 26/26 与 Chrome 18/18（最后两项生成时间 19:49:40Z / 19:49:42Z，工件哈希仍为下表两个值）。

| 检查 | 目标 | 实际结果 | 机器可读证据 |
|---|---|---|---|
| 回归（旧 22 项 + M9/C10 与空白边界 5 条守卫） | 标签导出源码及构建 `dist/index.js` | **27/27，exit 0**，`version=0.3.3` | [source-regression.json](source-regression.json) |
| 菜单/核心契约 | 最终发布归档解包后的 `dist/index.js`，SHA256 `db9e3452…` | **26/26，exit 0** | [published-asset-menu.json](published-asset-menu.json) |
| iframe + 本地真实 Chrome | 最终发布归档解包后的 `iframe/doctor.html`，SHA256 `1fcd42ee…`；本机 `chrome.exe` | **18/18，exit 0** | [published-asset-browser.json](published-asset-browser.json) |
| 变异判别 | 正常归档绿；在临时副本注入旧 FIX-21（跳过就绪等待）与 FIX-20（丢弃交接/重算丢 warning） | **4/4，exit 0**：正常 26/26、18/18；两个旧 bug 变体分别红为菜单 21/26、iframe 14/18，捕获失败断言 | [mutation-check.json](mutation-check.json) |
| TS / 当前 Python 核心一致性 | 标签导出的 TS 判定模块对同提交 Python 核心，33 个 M/C/N/S 用例 | **33/33 一致，mismatch=0，exit 0**；快照 SHA256 `2851957c…` | [JSON](consistency-33-of-33.json)、[Markdown](consistency-33-of-33.md) |
| 关键源码/测试 lint | 最终标签导出 | **exit 0** | 下表 summary；CI `extension-verification` 独立通过 `npm run verify` |

M9/C10 的语义证据：`" 0603WAF1002T5E "` 对可信制造商型号现为 `pass / procurement_spec_matches_design`，全空白为 `manufacturer_part_missing`，内部空白仍 mismatch；`"10 henries"` 与 `"10H"` 均解析为电感 10 H，比较 `equal`，大小写敏感边界保持与当前 Python 一致。相对冻结 v0.3.2 的 31/33，v0.3.3 修复的正是 M9、C10 两项；其他历史差异说明保留在一致性报告的修正记录中，不应误读为 v0.3.3 又做了那些历史变更。

自动菜单、Chrome iframe、变异与 TS/Python 对照是可重复的受控测试；它们不等同真实客户端认证，也不能证明所有真实工程或全功能正确。原始生成的 `artifact` 标签只做了可读化（标明是公开下载归档的成员），断言结果与哈希未改。

## 3. 真实嘉立创 EDA 客户端实机冒烟

**环境与对象：** 本机 Windows 桌面，嘉立创 EDA 专业版 **V4.1.123**（`D:\lceda-pro\lceda-pro.exe`）；通过客户端真实“高级 → 扩展管理器 → 导入”选择最终预检归档 `eprj3-doctor_v0.3.3.eext`（SHA256 `f72d8b1b…cc3316`，与公开发行下载物逐字节相同）。升级前该客户端已装有历史 **V0.3.1** 并显示已启用。

| 步骤 | 客户端实际显示/响应 | 证据 |
|---|---|---|
| 导入并查看已安装 | 已安装详情显示 **V0.3.3**、**已启用**；详情区渲染的是新包的“版本与发布记录”（v0.3.3、修复 M9/C10、说明内嵌文档冻结），不是旧的 v0.3.1 文案 | [截图 01](screenshots/01-installed-enabled-v033.png) |
| 打开本机已有原生工程并查看菜单 | 标题 `after-project | 嘉立创EDA(专业版) - V4.1.123`；项目树含 `Board1 → Schematic1 / PCB1`；打开 PCB1 后 `高级 → EPRJ3 Doctor` 列出检查当前工程/当前 PCB、审查当前器件、物料一致性、打开结果面板、清除标记、探针、关于 | [截图 02](screenshots/02-extension-menu.png) |
| 菜单执行“检查当前工程” | 原生 iframe 打开并显示 **v0.3.3**。工程 `eprj3-example`，范围工程 `1/1 板`，`Board1`，**12 器件、错误 0、警告 0、待核实 12**，状态 **INCONCLUSIVE · 需关注**；实际运行 4 项并披露轻量子集覆盖。C1/C2 等显示待核实，证据给出来源供应商编号 `C2176712` 与 `no_trusted_source_for_supplier` | [截图 03](screenshots/03-check-current-project.png) |
| 点击第一项 C1 的“定位” | 面板顶部显示“**已定位：板 31fcc6617aca97ff · 位号 C1（回读校验一致）**”，编辑器右侧顶部“**选中数量 1**”，属性面板显示位号 **C1**、值 **180pF**、供应商 **LCSC**、供应商编号 **C2176712**、制造商 TAIYO YUDEN 等；PCB 视图随机选改变 | [截图 04](screenshots/04-locate-c1-readback.png) |

**可以得出的结论：** 真实 V4.1.123 客户端能导入并启用本次发布的 v0.3.3，能加载真实扩展菜单、读取本机原生工程的 PCB、通过菜单把报告交给原生 iframe 展示、保持“待核实不等同通过”的保守结论，并对 C1 完成一次选择/缩放且回读位号一致。

**没有扩大到：** 这是单机、单编辑器版本、单工程（实际显示仅覆盖 Board1）的一次实机冒烟；没有对多板、每个菜单项、所有 API 或所有真实工程做端到端矩阵。没有修改该原生工程去注入 M9/C10 的专用边界输入；这两项由最终构建运行时的自动语义对照和回归负责。未做独立干净 Windows VM、其他 EDA 版本、代码签名、扩展广场上架或第三方认证。该工程中的 12 条“待核实”是冻结采购快照无对应权威条目的保守结果，不应写成全部通过或产品故障。

实机观察来自对真实桌面窗口的操作与截图；[摘要](real-client-smoke.json) 是人工整理的观察索引，不冒充客户端仪器日志。截图 01 对左侧本机目录和底部其他路径加色块遮罩，截图 02 裁掉含本机目录的侧栏，保留版本、菜单和主体；03/04 为原始窗口截图，不含本机用户目录。原始未公开发布的观察图仍在仓库外的工作目录。

## 4. 历史候选快照与本目录的区别

发布前的本地候选证据冻结保存在 [evidence-v0.3.3-prepublication](../evidence-v0.3.3-prepublication/README.md)：它记录候选构建 `e766976f…`、当时未上传/未打 tag 的状态与本地自动结果，**对那个时刻是真实的**。正式发行改用发布前整理的中性内嵌文档重新构建，归档整体哈希变为 `f72d8b1b…`（运行时 `dist/index.js`、`iframe/doctor.html` 哈希不变），并新增正式 Release、公开重下载、实机复验。不要把历史候选归档 `e766…` 与正式发行 `f72d…` 混为同一字节；本页是当前版本化事实。

## 5. 复核方式

```powershell
# 读回发布对象和资产摘要（公开仓库无需登录也可查询）
gh release view lceda-v0.3.3 --repo naixi000777/eprj3-doctor `
  --json name,tagName,isPrerelease,isDraft,publishedAt,assets

# 下载到新目录，重算并对照本页/清单
gh release download lceda-v0.3.3 --repo naixi000777/eprj3-doctor --dir .\download-v033
Get-FileHash .\download-v033\eprj3-doctor_v0.3.3.eext -Algorithm SHA256

# 在仓库源码环境内，将测试指向公开下载后解包的成员
$env:EPRJ3_MENU_ARTIFACT = '.\download-v033\extracted\dist\index.js'
node extensions\lceda\tests\run_fix_regression.mjs
$env:EPRJ3_PANEL_ARTIFACT = '.\download-v033\extracted\iframe\doctor.html'
node extensions\lceda\tests\browser_fix_regression.mjs
```

原始机器可读汇总见 [summary.json](summary.json)，所有随本文分发的文本/JSON/截图哈希见 [SHA256SUMS](SHA256SUMS)。
