# 扩展与当前 Python 核心的兼容性（版本化）

## 当前状态

| 对象 | 版本 | TS/Python一致性 | 说明 |
|---|---|---|---|
| 公开Release附件 `f0fa…bb1c38` | 扩展0.3.2已发布 | **31/33**（M9、C10不一致） | 冻结二进制未修复；证据见[v0.3.2](evidence-v0.3.2/README.md) |
| 当前仓库源码/本地候选 `e766…` | 扩展0.3.3 **未发布** | **33/33一致，exit0** | M9/C10已修；证据见[v0.3.3候选](evidence-v0.3.3/README.md) |

**不能用v0.3.3候选的33/33给已发布v0.3.2背书。** v0.3.2附件保持原字节；只有后续正式发布的新`.eext`才能使用v0.3.3结果。

## v0.3.3修复内容

- M9：当前Python核心对manufacturer按首尾strip后的字符串精确比较；TS v0.3.3对齐，`" 0603WAF1002T5E "` -> pass/procurement_spec_matches_design；全空白missing，内部空白仍mismatch。
- C10：当前Python识别ohms/ohm、farads/farad、henries/henry并赋正确物理量纲，忽略表达式内部空白；TS v0.3.3对齐，`"10 henries"` 对 `"10H"` -> equal。
- 回归包含旧22项+新5项M9/C10/空白守卫=27/27；候选归档自动菜单26/26、真实Chrome iframe18/18、变异4/4、关键lint exit0。

## 边界

上述是自动对照，不是真实客户端认证。v0.3.2与v0.3.3候选的真实嘉立创EDA客户端均未复验，扩展广场上架、第三方认证未宣称。完整Python核心的声明式测试/基线/18断言不自动属于扩展；扩展不替代官方DRC，不修改工程。
