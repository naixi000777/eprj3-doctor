# 扩展与当前 Python 核心的兼容性（版本化）

> **最新入口：** 扩展 **`v0.4.1`** 已正式上架[嘉立创 EDA 扩展广场](https://jlc-ext.com/item/naixi000777/eprj3-doctor)（随主产品 `v1.1.1` Release 提供离线包，历史独立 Release 归档为 **`lceda-v0.3.5`**），请优先查看 [扩展 README](../README.md)、[CHANGELOG](../CHANGELOG.md) 与 [evidence-v0.3.5](evidence-v0.3.5/README.md)；下文保留 `v0.3.3` 对照记录。

## 当前状态

| 对象 | 版本 | TS/Python一致性 | 说明 |
|---|---|---|---|
| 公开重新下载的 v0.3.3 附件 `f72d…cc3316` | 扩展 **0.3.3 已发布**（`lceda-v0.3.3`，unsigned Pre-release） | **33/33一致，exit0** | M9/C10已修；实际附件解包后菜单26/26、Chrome iframe18/18；真实EDA限定冒烟通过。见[v0.3.3发布证据](evidence-v0.3.3/README.md) |
| 旧 Release 的冻结附件 `f0fa…bb1c38` | 扩展 **0.3.2 历史已发布、字节不变** | **31/33**（M9、C10不一致） | 仍是修复前TS；本版自身未做真实客户端复验。见[v0.3.2证据](evidence-v0.3.2/README.md) |
| 发布前本地候选 `e766…` | 从未上传，历史快照 | 33/33 | 仅保存发布前记录；不是发布附件。见[发布前候选证据](evidence-v0.3.3-prepublication/README.md) |

**不能用v0.3.3的33/33给旧v0.3.2背书；也不要把未上传的候选归档 `e766…` 当公开发行物。** 正式发行物的整体SHA256是 `f72d8b1b6d2b96fb3e552804cd94542dfc2e754633636464994db11263cc3316`（70,781 B），运行时 `dist/index.js` 与 `iframe/doctor.html` 哈希与候选测试对象相同。主产品/Studio 仍为v0.3.1，版本独立。

## v0.3.3修复内容

- M9：当前Python核心对manufacturer按首尾strip后的字符串精确比较；TS v0.3.3对齐，`" 0603WAF1002T5E "` -> pass/procurement_spec_matches_design；全空白missing，内部空白仍mismatch。
- C10：当前Python识别ohms/ohm、farads/farad、henries/henry并赋正确物理量纲，忽略表达式内部空白；TS v0.3.3对齐，`"10 henries"` 对 `"10H"` -> equal。大小写边界保持与当前Python一致。
- 回归包含旧22项+新5项M9/C10/空白守卫=27/27；最终发布附件自动菜单26/26、Chrome iframe18/18、变异4/4、关键lint exit0。发布源CI `50141738398` 8/8成功。

## 真实客户端与边界

- **v0.3.3限定实机冒烟通过**：本机嘉立创EDA专业版V4.1.123，真实导入最终字节（与公开重下载相同），管理器显示V0.3.3/已启用；已有原生工程`after-project`菜单执行检查，面板显示v0.3.3、`Board1`、12器件/0错误/0警告/12待核实、`INCONCLUSIVE`；点C1定位后选中数量1并回读位号C1一致。截图和范围见[v0.3.3发布证据](evidence-v0.3.3/README.md)。
- 该冒烟不等于所有功能/所有工程认证，也未用原生工程注入M9/C10专用边界输入；这两项由最终运行时的自动对照与回归验证。v0.3.2自身真实客户端未复验，历史v0.3.1的旧数字只属当时版本。独立干净VM、其他EDA版本、扩展广场上架、第三方认证、代码签名均未宣称。
- 扩展是编辑器内轻量只读TS子集；多来源冲突合并、显式清空继承、完整基线信任锚、18种声明式断言属于Python核心，扩展不替代官方DRC/仿真/打样。
