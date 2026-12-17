# EPRJ3 Doctor · 工程体检与验收 —— 嘉立创 EDA 专业版原生扩展

> 第三方开源工具（MIT），**不是嘉立创官方产品**。
> #嘉立创EDA AI生态热身赛 · 工具生态赛道

## 当前发布与版本记录

- **最新已发布扩展：v0.3.3（GitHub unsigned Pre-release）**。发行入口 [`lceda-v0.3.3`](https://github.com/naixi000777/eprj3-doctor/releases/tag/lceda-v0.3.3)（Release id `486935481`，annotated tag 对象 `8d21e9e9…` → 发布源 `a3ae0494…`）。实际附件 `eprj3-doctor_v0.3.3.eext`：**70,781 B，SHA256 `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316`**。`package.json`、`extension.json`、`package-lock.json` 根版本一致；相对 v0.3.2，修复 M9 制造商型号首尾空白和 C10 词形单位/电气表达式空白两项与当前 Python 核心的差异。发布任务只属编辑器扩展，主产品/Studio 仍为 v0.3.1。
- 本 README 与 `CHANGELOG.md` 随 `.eext` 在构建时冻结；发布后的工作树文档已回填。**Release API 读回、公开下载物哈希、自动化复跑、真实客户端范围与原始证据，以[版本化发布与证据记录](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.3/README.md)为准**。包内 README 是中性版本说明，不会随之后回填更新。
- 早期 Release 里的 **v0.3.2** `eprj3-doctor_v0.3.2.eext`（69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`）保持原字节，不含下面的 v0.3.3 修复；不要把它与 v0.3.3 的附件或结果混用。

## 可复核验证

| 检查对象 | 已验证内容 | 证据 |
|---|---|---|
| v0.3.2 冻结附件 `f0fa…` | 菜单 26/26、Chrome iframe 18/18、继承回归 22/22、变异 4/4；相对当前 Python 核心为 **31/33**（M9、C10 不一致属于该旧二进制） | [v0.3.2 已发布包证据](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.2/README.md) |
| v0.3.3 已发布附件 `f72d…` | 公开重下载与预检/标签构建哈希一致；TS/当前 Python 核心 **33/33 一致**、回归 **27/27**、下载物解包后菜单 **26/26**、本地 Chrome iframe **18/18**、变异 **4/4**、关键 lint exit0；真实 EDA V4.1.123 完成安装/启用/真实原生工程检查/报告展示/一次 C1 定位回读的限定冒烟 | [v0.3.3 发布证据](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/evidence-v0.3.3/README.md) |

**v0.3.3 两处修复：**
- **M9**：制造商型号仅按当前 Python 语义做首尾空白 `trim` 后精确比较；全空白仍为缺失，内部空白、大小写和任意型号仍不模糊匹配。
- **C10**：电气量词 ohms/ohm、farads/farad、henries/henry 先赋物理量纲再剥离；同时忽略电气表达式的空白，大小写规则保持与当前 Python 一致。因此 `"10 henries"` 与 `"10H"` 都为电感 10H 并判 equal。

真实 EDA 冒烟覆盖本机 V4.1.123、最终附件哈希、既有 `after-project` 原生工程的一次单板检查和一次定位；未用原生工程注入 M9/C10 专用边界输入，未做全菜单/多板/其他版本矩阵或独立第三方认证。自动菜单、Chrome iframe 和变异回归使用受控适配器，不自动等同于真实客户端认证。

## v0.3.2 相对 v0.3.1 的历史改动

统一菜单/iframe 报告交接、缺采购身份不显示绿色通过、空选中/换板失败不冒充成功、多板读取就绪与 UUID/位号回读、覆盖仅轻量子集、内嵌 Apache-2.0 原文及声明。详见[根 CHANGELOG](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/CHANGELOG.md)。

## 安装、构建与测试

- **从发布附件安装**：下载 [`eprj3-doctor_v0.3.3.eext`](https://github.com/naixi000777/eprj3-doctor/releases/download/lceda-v0.3.3/eprj3-doctor_v0.3.3.eext) 和 [`SHA256SUMS.txt`](https://github.com/naixi000777/eprj3-doctor/releases/download/lceda-v0.3.3/SHA256SUMS.txt)，核对上列字节数与 SHA256。客户端路径：`高级(A) → 扩展管理器(E) → 导入`，选择下载的 `.eext`。本机 V4.1.123 已按此路径导入并显示 `V0.3.3 / 已启用`；首次升级后若菜单未刷新，正常重启客户端即可。仍在使用旧 v0.3.2 的客户端需单独导入 v0.3.3，旧附件不会自动变为新版。
- **从源码构建**：在 `extensions/lceda` 中执行 `npm ci`、`npm run build`，生成 `build/dist/eprj3-doctor_v0.3.3.eext`。要求 Node.js ≥ 20.17；本机重建的 ZIP 时间戳可以改变归档整体哈希，公开附件身份只认实际 Release 下载物。
- **自动测试：**

```powershell
node tests\run_regression.mjs          # 27/27（v0.3.3）
node tests\run_fix_regression.mjs      # 26/26
node tests\browser_fix_regression.mjs  # 18/18，需本机 Chrome
node tests\mutation_check.mjs          # 4/4
python tests\compare.py                # 33/33，exit 0
```

没有正确安装 Chrome 时浏览器回归不能当成通过。历史 v0.3.1 真实客户端材料见[历史证据索引](https://github.com/naixi000777/eprj3-doctor/blob/main/docs/final/extension/evidence/INDEX.md)，只作历史参考。

## 功能范围与诚实边界

扩展是编辑器内的**轻量、只读 TypeScript 检查层**：位号缺失/板内重复、封装信息、BOM C 号缺失、三种冻结快照电阻的采购身份提示，并给面板证据与视图定位。它不修改设计，不拥有 Python 核心全部规则/18 种声明式断言/信任锚，不替代官方 DRC、仿真或打样认证。详见 [COMPATIBILITY.md](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/COMPATIBILITY.md)、[KNOWN_LIMITATIONS.md](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/docs/KNOWN_LIMITATIONS.md)。

自研扩展 MIT；模板许可及第三方来源见 [THIRD_PARTY_NOTICES.md](https://github.com/naixi000777/eprj3-doctor/blob/main/extensions/lceda/THIRD_PARTY_NOTICES.md)（包内同名字段随归档提供）与包内 `LICENSES/Apache-2.0.txt`。
