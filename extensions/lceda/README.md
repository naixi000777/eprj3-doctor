# EPRJ3 Doctor · 工程体检与验收 —— 嘉立创 EDA 专业版原生扩展

> 第三方开源工具（MIT），**不是嘉立创官方产品**。
> #嘉立创EDA AI生态热身赛 · 工具生态赛道

## 当前已发布包 vs 仓库候选

- **公开 Release 里的最新扩展附件仍是 v0.3.2**：[eprj3-doctor_v0.3.2.eext](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.3.1/eprj3-doctor_v0.3.2.eext)，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`。该字节自v0.2.0起发布并被后续Release复用，保持冻结，内置TS逻辑尚未包含下面的v0.3.3修复。
- **仓库源码当前为扩展 v0.3.3 本地候选，尚未发布**。`package.json`、`extension.json`、`package-lock.json` 根版本均为 `0.3.3`；修复了已发布v0.3.2相对当前Python核心的 M9/C10 两项差异。本候选无新tag/Release/上传附件，不能把本地构建冒充公开发行物。
- 真实嘉立创EDA客户端对v0.3.2与v0.3.3候选均未复验；扩展广场上架、第三方认证、代码签名未宣称。

## 版本化证据

| 对象 | 可复核结果 | 证据 |
|---|---|---|
| 已发布 v0.3.2 `f0fa…` | 源码变化后的附件自动回归：菜单26/26、Chrome iframe18/18、继承22/22、变异4/4；对当前Python核心为 **31/33**（M9、C10不一致，该二进制未修） | [v0.3.2证据](docs/evidence-v0.3.2/README.md) |
| 本地 v0.3.3候选 `e766…`（未发布） | **TS/当前Python 33/33一致**；新增M9/C10边界守卫后回归27/27；候选归档解包后的菜单26/26、真实Chrome iframe18/18、变异4/4、关键lint exit0 | [v0.3.3候选证据](docs/evidence-v0.3.3/README.md) |

**v0.3.3两处修复：**
- **M9**：制造商型号仅按当前Python语义做首尾空白 `trim` 后精确比较；全空白仍为缺失，内部空白、大小写和任意型号仍不模糊匹配。
- **C10**：电气量词 ohms/ohm、farads/farad、henries/henry 先赋物理量纲再剥离；同时忽略电气表达式的空白，大小写规则保持与当前Python一致。因此 `"10 henries"` 与 `"10H"` 都为电感10H并判equal。

## v0.3.2相对v0.3.1的历史改动

统一菜单/iframe报告交接、缺采购身份不显示绿色通过、空选中/换板失败不冒充成功、多板读取就绪与UUID/位号回读、覆盖仅轻量子集、内嵌Apache-2.0原文及声明。详见[根 CHANGELOG](CHANGELOG.md)。

## 安装、构建与测试

- **使用已发布附件（v0.3.2）**：客户端 高级→扩展管理器→导入，选择上面的公开附件。其实行为与限制见[v0.3.2证据](docs/evidence-v0.3.2/README.md)，不要按v0.3.3候选的修复效果理解它。
- **试用v0.3.3候选**：在 `extensions/lceda` 中 `npm install`、`npm run build` 生成本地 `build/dist/eprj3-doctor_v0.3.3.eext` 后导入。要求Node.js≥20.17；ZIP时间戳可能改变整体哈希，官方附件身份以未来Release为准。
- **自动测试**：

```powershell
node tests\run_regression.mjs          # 候选预期 27/27
node tests\run_fix_regression.mjs      # 候选 26/26
node tests\browser_fix_regression.mjs  # 候选 18/18，真实本机Chrome
node tests\mutation_check.mjs          # 4/4
python tests\compare.py                # 候选 33/33，exit0
```

没有正确安装Chrome时浏览器回归不能当成通过。历史v0.3.1真实客户端材料见[历史证据索引](../../docs/final/extension/evidence/INDEX.md)，只作历史参考。

## 功能范围与诚实边界

扩展是编辑器内的**轻量、只读TypeScript检查层**：位号缺失/板内重复、封装信息、BOM C号缺失、三种冻结快照电阻的采购身份提示，并给面板证据与视图定位。它不修改设计，不拥有Python核心全部规则/18种声明式断言/信任锚，不替代官方DRC、仿真或打样认证。自动回归使用受控适配器，不等同真实工程/客户端验收。详见[COMPATIBILITY.md](docs/COMPATIBILITY.md)、[KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md)。

自研扩展MIT；模板许可及第三方来源见根 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md)、[LICENSE](LICENSE)。
