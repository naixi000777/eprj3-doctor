# 换件 / 重建 / 删除判定（TD-002）

`design_tests._assert_no_unexpected_deletions` 新增显式 `identity_mode`：
- **object_id（默认）**：保持既有物理图元 id 恒定语义（向后兼容，不静默改变约束含义）。
- **semantic**：工程语义唯一匹配，区分合法重建/换件、客户端重编号、真实删除、同名不同件、歧义。

## 语义匹配规则（可解释、确定性）
存在性身份证据 = **同板 UUID + 同位号 + 同封装 + 同焊盘编号集合**（物理封装与引脚布局）。
- tier 1：原始对象 id 仍存在 → 身份直接保留。
- tier 2：id 消失时按上述证据唯一匹配 → 保留（含 id 重编号/换件，记 rebuilt）。
- 无匹配 → 真实删除（missing）；同位号但封装/引脚不同 → 同名不同件（identity_changed）。
- 多候选 → 歧义 INCONCLUSIVE（不得通过）。
- 按 id 排序 + 消费集 → 顺序无关、数量守恒（删二建一可检出）。
- **单板板 UUID 漂移**：两侧均仅一块板时允许板 UUID 重生成（T05 实测）；多板严格按板 UUID 隔离，禁止跨板盲配。

## 判断分离
「对象是否被删除」「是否被合法修改」「其他设计约束是否保持」是不同判断。
合法替换（删除判定 PASS）**不代表**标称值/网络/采购身份正确——
component_unchanged / component_value_equals / preserve_pad_net / procurement 等独立断言保留判定能力。
器件绑定/标称值/焊盘网络/采购身份变化属合法修改，不在删除判定中吞掉。

## 授权
`allow_deletions`（designator/object_id）在两种模式均生效；授权移除 R18 不扩散到其他器件。

## 反例覆盖（tests/test_reliability_component_replacement.py，14 例）
仅 id 重编号 / 批量重编号 / 授权换件 / 未授权真实删除 / 同名不同封装 / 同名不同引脚 /
跨板不盲配 / 多候选歧义 / 删二建一 / 授权移除不扩散 / 顺序无关 / 默认 object_id 向后兼容 /
单板板 UUID 漂移 / 合法替换不免除标称值断言。

## 历史假修复反例
test_verified_fix / test_fix_contract 全部假修复拦截反例保持通过（全套 612/611 零失败）。
