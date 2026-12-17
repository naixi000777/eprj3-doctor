# 扩展兼容性现状（版本化）

| 对象 | 版本/状态 | TS对当前Python核心 | 当前证据 |
|---|---|---|---:|
| 正式Release附件 `f72d…cc3316` | 扩展 **0.3.3已发布**，70,781 B，`lceda-v0.3.3` unsigned Pre-release | **33/33一致，exit0** | [v0.3.3发布证据](../../../extensions/lceda/docs/evidence-v0.3.3/README.md) |
| 旧附件 `f0fa…bb1c38` | 扩展 **0.3.2历史已发布、冻结** | **31/33**（M9、C10不一致） | [v0.3.2历史自动证据](../../../extensions/lceda/docs/evidence-v0.3.2/README.md) |
| 发布前归档 `e766…` | 本地候选，从未上传 | 33/33 | [发布前历史快照](../../../extensions/lceda/docs/evidence-v0.3.3-prepublication/README.md) |

## v0.3.3已发布的修复

- **M9**：制造商型号按当前Python语义首尾`trim`后精确比较；`" 0603WAF1002T5E "`->`pass/procurement_spec_matches_design`。全空白仍`manufacturer_part_missing`，内部空白仍mismatch，不做其他归一。
- **C10**：ohm/ohms、farad/farads、henry/henries词形单位先赋正确量纲再剥离，忽略表达式内部空白；`"10 henries"`与`"10H"`判`equal`，大小写边界与当前Python一致。
- 实际发行归档经公开重下载核对：回归27/27、解包后菜单26/26、Chrome iframe18/18、变异4/4、关键lint exit0、TS/Python33/33。CI run `50141738398` 8/8成功。

## 实机与范围纪律

- **v0.3.3真实EDA V4.1.123限定冒烟通过**：最终字节真实导入后显示V0.3.3/已启用；已有本机原生工程`after-project`单板检查给12器件、0错误/0警告/12待核实、`INCONCLUSIVE`；C1定位后选中数量1并回读位号一致。范围、截图与限制见[v0.3.3发布证据](../../../extensions/lceda/docs/evidence-v0.3.3/README.md)。
- 该冒烟不外推到旧v0.3.2、其他EDA版本、所有工程或全部功能；未用原生工程注入M9/C10边界输入，语义由最终运行时自动测试验证。v0.3.2自身未做真实客户端复验，不能用v0.3.3结果替它背书。
- 仅轻量TS只读子集；多来源冲突合并、显式清空继承、完整基线信任锚、18种声明式断言属于Python核心。扩展不替代官方DRC/仿真/打样，未签名、未上架扩展广场、未获第三方认证。主产品仍v0.3.1。
