# 扩展 v0.3.3 候选版自动化证据（本地构建，尚未发布）

> **状态：本地 v0.3.3 候选证据，不是已上传资产或真实客户端认证。** 公开 Release 里的 `.eext` 仍是冻结的 v0.3.2 `f0fa…bb1c38`；本文的候选 `.eext` 未上传、未打 tag、未发布。

## 修了什么

- **M9 制造商空白**：`evaluateMaterialSpec` 对制造商型号仅做首尾 `trim` 后精确比较；全空白视为缺失，内部空白仍不归一。
- **C10 单位词与空白**：`parseElectrical` 忽略表达式内部空白；词形单位 ohm/ohms、farad/farads、henry/henries 先映射物理量纲再剥离，大小写不敏感；`"10 henries"` 与 `"10H"` 判为 equal。

## 本次实际重跑

| 检查 | 目标 | 结果 | 文件 |
|---|---|---:|---|
| 回归（含新增5条M9/C10/空白边界守卫） | v0.3.3源码构建 | **27/27，exit0** | [legacy-plus-alignment-regression.json](legacy-plus-alignment-regression.json) |
| 菜单/核心回归 | 候选 `.eext` 解包后的 `dist/index.js`（db9e3452…） | **26/26，exit0** | [candidate-artifact-menu.json](candidate-artifact-menu.json) |
| iframe 真实Chrome回归 | 候选 `.eext` 解包后的 `iframe/doctor.html`（1fcd42ee…） | **18/18，exit0** | [candidate-artifact-browser.json](candidate-artifact-browser.json) |
| 变异判别 | 正常绿、FIX-20/21注入旧bug变体红 | **4/4，exit0** | [mutation-check.json](mutation-check.json) |
| 关键源码/测试lint | 候选变更集 | **exit0** | [summary.json](summary.json) |
| TS/Python双端一致性 | TS src/doctor vs 当前 src/eprj3_doctor | **33/33一致，exit0** | [JSON](consistency-33-of-33.json)、[Markdown](consistency-33-of-33.md) |

## 候选构建与未完成边界

- 本地候选构建：`eprj3-doctor_v0.3.3.eext`，70,059 B，SHA256 `e766976fcbfe960841c450fe3fbb3d5d3ad0ee4377c058324a066773ea8d1989`；`dist/index.js` 48,910 B `db9e345292c037082c15d38f6eba1fd0dcd0aff21a66133ff390841454ed5f37`，`iframe/doctor.html` 61,000 B `1fcd42ee9d960435b78960b78da60289ef6992d625689936689103e3c4a510a1`。ZIP时间戳不保证字节可重现，以实际发布时上传附件和哈希为准。
- 已发布 v0.3.2 `f0fa…` 仍对应历史证据[v0.3.2](https://github.com/naixi000777/eprj3-doctor/tree/main/extensions/lceda/docs/evidence-v0.3.2)：公开二进制内是修复前TS，当前一致性实测31/33；不能用本页候选结果替它背书。
- **真实嘉立创EDA客户端/扩展广场/独立Windows VM均未复验。** 自动菜单/Chrome使用受控适配器，不等同真实工程/客户端端到端验收。
- 新版 `.eext` 需后续提交、版本标签、上传 Release 后才可对外提供；本目录只说明候选本地已测范围。

原始机器可读结果与文件哈希见 [summary.json](summary.json)、[SHA256SUMS](SHA256SUMS)。
