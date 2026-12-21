# 嘉立创 EDA 扩展 v0.3.4 重打包证据与公开附件

> **状态：已作为 GitHub unsigned Pre-release 发布，随主产品 v0.4.0 同批重建。** 本版保留 v0.3.3 的运行时判定代码，更新清单版本、随包说明与回归输出元数据，并重新构建及验证。真实 EDA 客户端限定冒烟仍属于 v0.3.3 原包，未对 v0.3.4 新执行。

## 1. 发布身份与实际附件

| 对象 | 已核对事实 |
|---|---|
| 发布源码 | `6a7ed66c1b4e9942c1cacdbc57cf7ae04f9a7fd7`，已推送 `main`；父提交 `fdbb047…` 提升版本与说明，最终提交纳入 `npm run build` 重新生成并通过验证的 `iframe/doctor.html`。`package.json`、`extension.json`、`package-lock.json` 根版本均为 **0.3.4** |
| annotated tag | **`lceda-v0.3.4`**，tag 对象 `b1deb886c2a4001d772fcf0c21aaf3adefd15332`，解引用到上述发布源码 |
| GitHub Release | **id `488214951`**，[`lceda-v0.3.4`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.4)，标题 `EPRJ3 Doctor LCEDA extension 0.3.4 - rebuilt with v0.3.3 runtime (unsigned pre-release)`；`draft=false`、`prerelease=true` |
| 发布源 CI | [run `50344678556`](https://github.com/naixi000777/eprj3-doctor/actions/runs/50344678556)，提交 `6a7ed66…`，**completed/success，8/8 jobs 成功**，含 `extension-verification` |
| 发布后文档 | 主分支证据回填只写文档/证据；tag 与已上传附件保持原字节。归档内 README/CHANGELOG 是构建时随包冻结的版本说明，最终 Release 身份以本页和 API 读回为准 |

本 Release 实际有 **2 个附件**，API 返回 `state=uploaded`，摘要、大小与本地上传字节相同：

| 发布附件 | 字节数 | SHA-256 | GitHub asset |
|---|---:|---|---|
| [`eprj3-doctor_v0.3.4.eext`](https://github.com/naixi000777/eprj3-doctor/releases/download/lceda-v0.3.4/eprj3-doctor_v0.3.4.eext) | **72,325** | `d64ce67c33f044f480a6985153eda421dc5292d7bb31ef48eecf58a3108f1886` | id `902121684`，`sha256:d64ce67c…8f1886` |
| [`SHA256SUMS.txt`](https://github.com/naixi000777/eprj3-doctor/releases/download/lceda-v0.3.4/SHA256SUMS.txt) | **91** | `5dd583789ea69925a03863129adf8b0b09c350880de31fa086958749144807b9` | id `902121685`，`sha256:5dd58378…07b9` |

主产品 v0.4.0 Release（id `488214929`）的六个附件中也包含同一 `.eext` 字节（asset id `902120633`）。本版 `.eext` 与扩展校验和已经通过代理从公开 Release 重新下载，逐字节等于本地最终上传文件；API `state=uploaded`、大小和 `digest` 同样匹配。主产品六个附件的逐项核对范围见 [v0.4.0 发行说明](../../../../docs/release/V0.4.0_RELEASE_NOTES.md)。ZIP 含时间戳，其它时间重建会得到不同归档哈希；发布身份以上述实际上传字节为准。

### 实际附件内嵌成员

ZIP CRC 检查通过，共 **16 个文件条目 + 6 个目录项**，含根 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt`（10,882 B，SHA-256 `4822eb00…6222e4`）。解包成员与归档读取逐字节相同。

| 归档成员 | 字节数 | SHA-256 |
|---|---:|---|
| `extension.json` | 2,590 | `09e7adf37e10f0f91149f9cd8cc5582131acc28e7593c086ff4f9d64b27041cd` |
| `dist/index.js` | 49,231 | `318f19d64c42cd8c7d15a9eaf36ed9f8707fa25f4842918128e70b4e030c3475` |
| `iframe/doctor.html` | 61,321 | `b70b53e00bae35f04709e8a57d053a7e20e3454a6932d9a82a62a03cc04dccd0` |
| `README.md` | 6,684 | `ceb5a2297e533c36371507b0e402833fa565edc726b506493ea4e8a47c3f2b7a` |
| `CHANGELOG.md` | 7,820 | `6bb20732b181b4797e41594d1de677635bca8cb7e91639545ad542950e0fbf7c` |

`extension.json` 的 version 读回为 **0.3.4**。相对 v0.3.3，运行时判定逻辑保留 M9 制造商型号首尾空白与 C10 henries/量纲/表达式空白修复；没有新增编辑器检查规则。E007/E008 仅随主产品 Python 核心交付，不在本扩展轻量子集内。

## 2. 最终实际字节的自动化验证

| 检查 | 对象 | 实际结果 |
|---|---|---|
| 完整构建与套件 `npm run verify` | 发布源码最终树；`npm ci` 后从零构建 | **exit 0**；生成 `build/dist/eprj3-doctor_v0.3.4.eext` |
| 回归 | `tests/run_regression.mjs`，含继承 22 项与后续语义守卫 | **27/27，allPass=true**；输出版本 `0.3.4` |
| 菜单/核心契约 | 实际归档解包后的 `dist/index.js`，SHA-256 `318f19d6…03475` | **26/26，exit 0** |
| iframe + 本地真实 Chrome | 实际归档解包后的 `iframe/doctor.html`，SHA-256 `b70b53e0…cdccd0` | **18/18，exit 0**，浏览器 `chrome.exe` |
| 变异判别 | 发布源码构建产物 | **4/4，exit 0**：正常基线菜单 26/26、Chrome 18/18；旧 FIX-21 变体菜单 21/26 变红，旧 FIX-20 变体 Chrome 14/18 变红 |
| 关键 lint | 发布源码列明的 TS/构建/测试文件 | **exit 0** |
| TS / 当前 Python 0.4.0 核心一致性 | 发布源码 TS 判定模块对同提交 Python，33 个 M/C/N/S 用例；干净树 `6a7ed66…` | **33/33 一致，mismatch=0，allConsistent=true**；见 [JSON](consistency-33-of-33.json) 与 [Markdown](consistency-33-of-33.md) |

自动化中的菜单、iframe、变异与 TS/Python 对照是受控测试；它们针对实际重建字节运行，结果范围限于这些用例与适配器。

## 3. 与 v0.3.3 原包实机证据的关系

v0.3.3 历史附件 `eprj3-doctor_v0.3.3.eext`（70,781 B，SHA-256 `f72d8b1b…cc3316`）曾在本机嘉立创 EDA 专业版 V4.1.123 经客户端扩展管理器导入启用，显示 V0.3.3；在已有原生工程完成一次单板检查，面板显示 12 器件、0 错误/0 警告/12 待核实、INCONCLUSIVE，点击 C1 定位后右侧选中数量 1、位号回读一致。四张截图与限定范围保留在 [v0.3.3 证据](../evidence-v0.3.3/README.md)。

**v0.3.4 是重新寻址并重建的归档，没有再次导入客户端做冒烟。** 客户端实机结论只绑定 v0.3.3 的原始运行字节；v0.3.4 的证据是实际归档的自动构建、回归、真实 Chrome iframe、变异、lint、TS/Python 一致性和公开附件哈希。未做独立干净 VM、多板/全菜单矩阵、其他 EDA 版本、代码签名、扩展广场上架或第三方认证。

## 4. 复核方式

```powershell
gh release view lceda-v0.3.4 --repo naixi000777/eprj3-doctor `
  --json name,tagName,isPrerelease,isDraft,publishedAt,assets

gh release download lceda-v0.3.4 --repo naixi000777/eprj3-doctor --dir .\download-v034
Get-FileHash .\download-v034\eprj3-doctor_v0.3.4.eext -Algorithm SHA256

# 在 extensions/lceda 内构建并复核；或从下载归档解出后指定
npm ci
npm run build
node tests\run_regression.mjs
$env:EPRJ3_MENU_ARTIFACT = '<解包目录>\dist\index.js'
node tests\run_fix_regression.mjs
$env:EPRJ3_PANEL_ARTIFACT = '<解包目录>\iframe\doctor.html'
node tests\browser_fix_regression.mjs
python tests\compare.py
```

任何重建归档保留其自身字节与哈希；公开附件身份以上表与 Release API/下载读回为准。
