# 扩展 v0.3.2 自动化验证证据（已发布冻结包）

> **版本说明（历史冻结包）：** 本目录专门记录旧Release附件v0.3.2 `f0fa…` 的自动重跑状态，其中M9/C10仍是已知不一致（31/33），v0.3.2自身未做真实客户端复验。后续已正式发布v0.3.3 `f72d…`并修复重跑33/33、完成限定实机冒烟，见[v0.3.3发布与实机证据](../evidence-v0.3.3/README.md)；不能用新版结果替v0.3.2附件背书，v0.3.2附件仍保持原字节。

本目录回答一个具体问题：**公开下载的 `eprj3-doctor_v0.3.2.eext` 与当前扩展代码，到底有哪些行为经过自动验证，哪些没有。**

## 核验对象

| 对象 | 标识 |
|---|---|
| 公开附件 `eprj3-doctor_v0.3.2.eext` | 69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38` |
| 附件内 `dist/index.js` | 48,591 B，SHA256 `b52a2d297f4fb6d9b99ef959a8655ef534461f39ba0074d134b58698c286e7f0` |
| 附件内 `iframe/doctor.html` | 60,681 B，SHA256 `db522de7c1d02378cd2d6a53d4dcb99cd9473228ace7c32faf28aba01dfab6d9` |

从公开附件解包后，内嵌运行时文件哈希与本地由当前源码重建的对应文件一致。ZIP 整体因时间戳不保证逐字节重现，因此不把本地重建 ZIP 的哈希当成上传附件哈希。

**冻结包内文档说明：** 公开附件是已冻结的发布字节，其内嵌 `README.md`/`CHANGELOG.md` 是构建时旧文本，仍可能含历史口径；仓库当前源码树已用本页与修订后的文档作勘误。旧附件未被替换，本次未重新发布 `.eext`；运行时文件哈希与公开附件相同，修订的是仓库文档与测试报告。

## 本次实际重跑结果

环境：Windows，Node v24.19.0，Python 3.11.9，本机 Google Chrome。原始机器可读结果见 [summary.json](summary.json)、[SHA256SUMS](SHA256SUMS)。

| 检查 | 输入/证据 | 结果 |
|---|---|---|
| 菜单与核心回归 | 从公开附件解包的 `dist/index.js`；[published-artifact-menu.json](published-artifact-menu.json) | **26/26，exit 0** |
| iframe 真实浏览器回归 | 从公开附件解包的 `iframe/doctor.html`，真实 Chrome；[published-artifact-browser.json](published-artifact-browser.json) | **18/18，exit 0** |
| 继承的旧版回归用例 | 当前源码构建的 suite，测试标注版本更新为 0.3.2；[legacy-regression.json](legacy-regression.json) | **22/22，exit 0** |
| 注入旧 bug 的判别力检查 | 正常基线绿；跳过 wait 的 FIX-21 变体应红，忽略交接/丢 warning 的 FIX-20 变体应红；[mutation-check.json](mutation-check.json) | **4/4，exit 0** |
| 关键源码/测试 lint | 扩展变更集 | **exit 0，无告警输出** |
| TS 扩展与当前 Python 核心一致性 | `tests/compare.py` 对当前 `src/eprj3_doctor`；[consistency-current-core.json](consistency-current-core.json)、[consistency-current-core.md](consistency-current-core.md) | **33 例中 31 一致、2 不一致，exit 1；这不是通过项** |

### 必须单独披露的两项不一致

- **M9 制造商型号空白**：输入 `" 0603WAF1002T5E "`，扩展 TS 判 `fail / supplier_manufacturer_mismatch`，当前 Python 核心判 `pass / procurement_spec_matches_design`。
- **C10 单位词 `henries`**：`"10 henries"` 对 `"10H"`，扩展 TS 判 `invalid`，当前 Python 核心判 `equal`。

历史文档中的 **33/33** 是早期 TypeScript 对旧 RC3 Python 的对照结果，不是 v0.3.2 对当前 Python 的结果，也不是公开附件的运行结果。该漂移现作为后续扩展版本待修项；本目录不把它写成通过。

## 没有做的验证

- 本次没有把 v0.3.2 导入真实嘉立创 EDA 客户端重跑 GUI。`docs/final/extension/evidence/` 里的真实客户端截图和 acceptance 是 **历史 v0.3.1**，不能证明 v0.3.2 的界面行为。
- 自动化菜单/浏览器回归使用受控适配器/模拟数据，属于可重复的自动测试，不是真实客户端或实物板认证。
- 未进行扩展广场上架、代码签名或与 Python 核心的联合端到端验收。

## 复现方式

在仓库 `extensions/lceda` 目录安装依赖并构建后：

```powershell
node tests\run_regression.mjs
node tests\run_fix_regression.mjs
node tests\browser_fix_regression.mjs
node tests\mutation_check.mjs
python tests\compare.py
```

验证公开附件中的实际代码，可解压发布附件后令 `EPRJ3_MENU_ARTIFACT` 指向解出的 `dist/index.js`、`EPRJ3_PANEL_ARTIFACT` 指向 `iframe/doctor.html`，再分别运行第二、第三个脚本。`tests/compare.py` 的 `repoHead` 现在记录实际检出的 Git HEAD；当前核心的预期差异是 31/33，而不是历史 33/33。
