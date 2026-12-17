# 声明式硬件设计测试规范 v1.0（RC3 历史存档，不是当前权威契约）

> **已被取代（整改口径）：** 当前权威规范是 [docs/DESIGN_TEST_SPEC.md](../DESIGN_TEST_SPEC.md)。本页保留 RC3 时期的设计说明仅用于版本追溯；下文任何与旧实现一致的宽松表述（如旧引脚拓扑/选板回退、`no_new_findings` 按禁用规则假 PASS、数值接受 bool/NaN/Inf、断言未知/拼错字段被忽略、缺上限 via 计数、SKIP/INCONCLUSIVE 严格退出语义等）**不再作为当前行为承诺**。当前契约按 FIX-14/15/16/17/34 收口：同板候选择一/未决保守，`no_new_findings` 依赖规则未 executed 时 INCONCLUSIVE/`relied_rule_disabled`，数值严格有限且拒绝 bool/非有限，18 种断言严格 schema 拒绝未知字段/非法类型/缺参数，`skip:true` 必须有非空 `skip_reason`，退出码与聚合按新版规范及实际测试。若本页与新版冲突，以新版为准；本页不随新规范逐条重写。

> 把硬件设计要求写成可版本管理、可被 AI 生成与消费的声明式测试。
> 确定性算法对真实工程 IR 执行验收；无 eval/exec，断言只能映射内置受支持操作；模型输出不决定 PASS/FAIL。

## 规格结构

```jsonc
{
  "schema_version": "1.0",
  "project": "ESP32-Controller",          // 可选，工程名
  "strict": false,                         // 可选，严格模式：INCONCLUSIVE/ERROR 亦退出 1
  "baseline": {                            // 可选但强烈建议；比较类断言必需
    "file": "baseline.json",               // 相对规格文件目录或绝对路径
    "sha256": "<64位语义哈希>"              // 信任锚点，由调用方/CI 独立保管才有防篡改意义
  },
  "tests": [ /* 非空数组，每条含稳定唯一 id */ ]
}
```

## 单条测试与结果

```jsonc
// 测试
{ "id": "T002", "name": "USB接口位置不得改变", "assert": "position_unchanged",
  "target": {"designator": "J1", "board": "Board1"}, "tolerance_mm": 0.05 }

// 结果
{ "id": "T002", "status": "FAIL", "assertion": "position_unchanged", "target": "J1",
  "expected": {"max_displacement_mm": 0.05, "x_mm": 5.588, "y_mm": 6.096},
  "actual": {"displacement_mm": 1.2, "dx_mm": 1.2, "dy_mm": 0.0, "x_mm": 6.788, "y_mm": 6.096},
  "reason": "position_out_of_tolerance",
  "before": {...}, "after": {...},
  "location": {"file": "pcb/PCB1.epcb2", "line": 488, "x_mm": 6.788, "y_mm": 6.096, "object_id": "..."},
  "evidence": [{"kind": "displacement_vector", "from": [5.588,6.096], "to": [6.788,6.096], "mm": 1.2}],
  "suggestion": "恢复连接器原始位置（位移 1.200mm 超过容差 0.050mm）" }
```

## 状态语义

| 状态 | 含义 |
|---|---|
| PASS | 具备充分证据且满足约束 |
| FAIL | 已确认违反约束 |
| INCONCLUSIVE | 缺失数据/身份不确定/覆盖不足（不得当作通过） |
| ERROR | 工具或测试规格执行错误 |
| SKIP | 显式跳过的可选测试（必须注明 skip_reason） |

## 10 种核心断言

| 断言 | 目标 | 关键参数 | 需基线 | 说明 |
|---|---|---|---|---|
| component_exists | designator | board? | 否 | 器件存在；歧义→INCONCLUSIVE |
| component_count | prefix?/board? | count/min/max | 否 | 数量精确/上下限 |
| component_value_equals | designator | expected_value, field? | 否 | 4.7k/4700/4K7 归一化；无法解释→INCONCLUSIVE |
| component_unchanged | designator | fields[] | 是 | model/footprint/value/position/angle/layer |
| footprint_unchanged | designator | — | 是 | 封装身份+焊盘编号集合 |
| position_unchanged | designator | tolerance_mm, check_angle?, check_layer? | 是 | 位移≤容差；角度周期归一化 |
| board_outline_unchanged | board? | tolerance_mm? | 是 | 逐顶点几何比较；曲线/未知→INCONCLUSIVE |
| preserve_pad_net | designator+pad | expected_net? | 视情况 | 焊盘网络映射；无 expected_net 需基线 |
| no_unexpected_deletions | — | allow_deletions[], scope? | 是 | 拦截未授权删除 |
| no_new_findings | — | severity[], rule_ids[] | 是 | 禁止新增问题；依赖规则关闭→INCONCLUSIVE |

## M4 硬件专业约束断言

| 断言 | 参数 | 需基线 | 说明 |
|---|---|---|---|
| pad_distance_max | from{designator,pad}, to{designator,pad}, max_mm | 否 | 焊盘**中心直线距离**上限（去耦电容到供电引脚）；披露 approx_copper_edge_mm 但不作判定依据；焊盘缺失→INCONCLUSIVE |
| track_width_min | net, min_mm | 否 | 关键网络已识别 LINE/ARC 最小线宽；无走线→INCONCLUSIVE；列出违规走线 |
| net_track_length_max | net, max_mm | 否 | 网络 LINE 段长度和上限；无走线→INCONCLUSIVE；semantics=line_segments_sum |
| via_count_change | max_increase? | 是 | 改版前后过孔数量增量上限 |

**语义边界（务必区分）**：焊盘中心直线距 ≠ 铜边间距 ≠ 实际走线路径长度。
pad_distance_max 判定中心距；铜边间距仅近似披露。线宽/长度仅统计已识别走线，
未识别拓扑→INCONCLUSIVE，不猜测。Studio 提供「硬件约束」可视化创建表单与测量线叠加。

## 聚合与退出码

聚合优先级：**FAIL > ERROR > INCONCLUSIVE > PASS**。INCONCLUSIVE/ERROR/未执行绝不掩盖 FAIL。
全部 SKIP（无有效执行）→ INCONCLUSIVE，不得虚假 PASS。空测试集 → 规格错误。

| 退出码 | 含义 |
|---|---|
| 0 | PASS（可含 SKIP） |
| 1 | FAIL（strict 下 INCONCLUSIVE/ERROR 亦 1） |
| 2 | 规格/用法错误 |
| 3 | 无 FAIL 但存在 INCONCLUSIVE/ERROR（CI 门禁可单独拦截） |

## 精确性约束

- 目标身份必须明确；多板工程按 board 隔离；同名歧义→INCONCLUSIVE 提示指定 board。
- 浮点比较用明确物理单位（mm）与容差；未知数据不当零值。
- 未支持断言不静默跳过；规格格式错误明确报错。
- 约束依赖规则被关闭不得通过；修改前后配置不一致需说明影响（INCONCLUSIVE 披露）。
- 一条断言失败不影响其他独立断言执行（异常隔离为 ERROR）。

## CLI

```
eprj3-doctor spec init <project> -o design-tests.json [--designator J1 ...] [--lock position ...] [--baseline baseline.json]
eprj3-doctor spec validate design-tests.json
eprj3-doctor test <project> --spec design-tests.json [--baseline baseline.json] [--strict] [-f json|text]
eprj3-doctor regression <before> <after> --spec design-tests.json [--baseline ...] [-f json|text]
```
