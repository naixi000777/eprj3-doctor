# 更新日志

## 0.3.1（功能冻结·定位核验强化，同步独立复验修复）
- 定位身份核验严格化：`(t.designator ?? '') !== actualDesignator` —— 检查后位号被清空也不得宣称「身份核验一致」。
- 定位选择核验严格化：`!selOk || !selectedIds?.includes(t.primitiveId)` —— 选择接口返回成功但实际选中集不含目标器件时不得显示定位成功。
- 补对应回归（位号清空→identity_mismatch、选中集不含目标→select_failed），并确认单板 R1 / 跨板 R606 定位保持正常。
- 保留 v0.3.0 证据（regression-p0-v0.3.0.json、probe-multiboard-locate-v0.3.0.json、截图 52–58）。

## 0.3.0（独立复验定向整改）
- **P0-1 采集状态机**：`collectPcbComponents` 返回 `{status: ok/empty/read_failed/not_ready, components, error}`，不再以空数组掩盖失败。面板/菜单区分读取失败、真实空板、未就绪、部分板失败；读取失败撤销旧结论与定位，不显示「无错误/已覆盖」；部分板失败显示「未完整检查」并保留已读板真实错误。
- **P0-2 多板定位身份核验**：每条问题携带 projectUuid+pcbUuid+器件 ID+板名；定位先核对工程、打开目标板、等待就绪、确认当前文档、回读实际 PCB UUID 与位号后再选择缩放；不可靠跨板跳转禁用非当前板定位并提示手动切板重查；工程/对象变更提示刷新。
- **P1 覆盖按模式生成**：物料/选中模式仅 MATERIAL，不再固定宣称四项全运行。
- **P1 物料分 reason 提示**：manufacturer_part_missing / value_uninterpretable / no_trusted_source_for_supplier 分别提示；旗舰 R1 补制造商型号 0603WAF5101T5E→5.1kΩ（C23186）可信反查证据；只呈现已证实字段，不过度断言三方都不同。

## 0.2.4
- 采集健壮性（验收发现）：`collectPcbComponents` 对无 PCB 激活时官方 getAll 抛 TypeError 做 try/catch 兜底 + 短重试（切换工程/打开文档首帧未就绪），失败返回空数组不崩溃。
- 许可统一为 MIT（根 LICENSE）；extension.json 声明 banner；engines.eda 放宽为 >=3.2.0；版本三处统一。

## 0.2.3
- 结果面板改为**单文件内联** bundle（iframe 安全资源规则不加载外部 `<script src>`），面板自带 eda 自采集+检查+渲染+定位。
- 面板增加模式切换（检查当前PCB/检查当前工程/物料一致性/审查选中器件）、错误可视化兜底。

## 0.2.2
- 面板入口错误可视化（诊断用）。

## 0.2.1
- TS 判定模块对齐 RC3 语义（7 项修正：量纲上下文、valueMatch/compareStatus、F/H/R 大小写、精确键不 strip、尾部单位词、normStatus/simpleStatus 空值语义），TS/Python 双端 33/33 一致。

## 0.2.0
- MVP：菜单（检查当前工程/检查当前PCB/审查当前器件/物料一致性检查/打开结果面板/清除定位标记/运行环境探针/关于与帮助）。
- 确定性检查 E002-PCB/W002/E003-PCB/物料采购身份一致性；中文 iframe 结果面板；点击定位（选择+缩放+临时标记）。
- 旗舰物料三方不一致案例（C23186/C23189/C25804 冻结快照）。

## 0.1.1
- 增加 activationEvents.onStartupFinished（修复菜单不渲染）；激活日志。

## 0.1.0
- 首个可导入探针版：官方 SDK 模板、extension.json、菜单注册、运行环境探针、关于。真实客户端 V4.1.123 导入成功。