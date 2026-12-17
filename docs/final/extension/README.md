# EPRJ3 Doctor 原生扩展（版本化状态）

> 第三方开源工具（MIT），非嘉立创官方产品。

## 已发布包与源码候选分开看

- **公开Release附件：扩展v0.3.2已发布、冻结**：`eprj3-doctor_v0.3.2.eext`，69,382 B，SHA256 `f0fa7dc0775ab53a831b8f67470f201efc756f76cc14710ccf0151837ebb1c38`。其内TS为修复前逻辑，对当前Python核心实测 **31/33**（M9、C10不一致）。[v0.3.2证据](../../../extensions/lceda/docs/evidence-v0.3.2/README.md)。
- **当前仓库源码：扩展v0.3.3本地候选，尚未发布**：修复M9/C10后对当前Python核心 **33/33一致**；新增边界守卫后回归27/27；本地候选包自动菜单26/26、真实Chrome iframe18/18、变异4/4、lint exit0。[v0.3.3候选证据](../../../extensions/lceda/docs/evidence-v0.3.3/README.md)。尚无v0.3.3 tag/Release/上传附件，不能把它当公开已发布包。

## 当前可核验材料

- [当前兼容性对照](COMPATIBILITY.md)、[当前验证现状](VERIFIED_BEHAVIORS.md)、[构建安装说明](INSTALL_GUIDE.md)、[能力边界](CAPABILITY_BOUNDARY.md)、[已知限制](KNOWN_LIMITATIONS.md)。
- [历史v0.3.1真实客户端证据索引](evidence/INDEX.md)：10份脱敏acceptance与10张截图只对应旧v0.3.1；**不是v0.3.2或v0.3.3的客户端实测**。

## 它做什么

在嘉立创EDA专业版内只读查看当前工程/PCB，执行轻量位号、封装、BOM与三种冻结电阻快照的采购身份检查，在原生iframe展示证据并定位器件。它不修改设计，不是完整Python验收核心，不拥有全部规则/18种设计断言，不替代官方DRC或实物认证。

## 诚实边界

v0.3.2相对v0.3.1修改了报告交接、假绿、多板就绪/定位与许可等运行时，不能沿用v0.3.1客户端结果。v0.3.3候选又改了TS判定语义。**两个版本均未在真实嘉立创EDA客户端复验**，均未签名、未上架扩展广场。自动菜单/Chrome回归用受控适配器，不等同真实客户端或独立第三方认证。
