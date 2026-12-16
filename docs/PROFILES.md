# 工艺配置档 Profile 机制

`eprj3-doctor` 的 8 项体检规则阈值并非写死，而是通过**工艺配置档（Profile）**适配不同板厂工艺与设计场景。同一块板，换一档工艺/场景，体检结论随之变化——这正是工具通用性的体现。

## 1. 优先级链

配置按以下优先级**深合并**（后者覆盖前者，dict 递归合并、list 整体替换）：

```
DEFAULT_RULES_CONFIG  <  profile 预设  <  项目文件 .eprj3doctor.json 的 rules  <  显式 --config 文件
```

- `profile` 来源有二：CLI `--profile` 显式参数、工程根目录 `.eprj3doctor.json` 的 `"profile"` 字段。**两者冲突时显式 `--profile` 优先**。
- 项目文件的 `"rules"` 单条覆盖始终生效（比 profile 更具体）。
- 显式 `--config` 文件优先级最高。
- 未知 profile 名抛 `ValueError`，中文信息列出全部可用配置档；CLI 下捕获后以退出码 `2` 结束并在 stderr 打印该信息。
- 旧调用 `load_rules_config(path)` 完全兼容。

API 签名：

```python
load_rules_config(config_path=None, *, profile=None, project_dir=None) -> dict
```

## 2. 三档预设对照表

| 配置档 | 最小线宽 default | 电源网(VCC类)专项 | 丝印压焊盘余量 | 丝印出板框余量 | W001/W002 | 引脚吸附容差 | 适用场景 |
|---|---|---|---|---|---|---|---|
| `jlcpcb-standard` | **0.15 mm** (≈6mil) | min 0.30 mm @1A | 0.05 mm | 0 mm | 启用 | 0.5 (10mil) | 嘉立创常规工艺、量产保守设计（等同当前默认） |
| `jlcpcb-precision` | **0.10 mm** (≈4mil) | min 0.12 mm @0.5A | **0.10 mm** | **0.10 mm** | 启用 | 0.5 (10mil) | 精密/低电流精密板：允许更细线宽，但丝印/板框余量更严 |
| `prototype-relaxed` | **0.10 mm** | **清空**（无专项） | — | — | **关闭** | **1.0** (10mil) | 教学/打样宽松档：减少告警噪声，专注连通性/位号/封装等硬错误 |

> 电源网专项规则匹配 `^(VCC|VDD|VBUS|VIN|5V|12V|24V|PWR.*)$`。`min_width_mm` 为显式阈值；若缺省则按 IPC-2221 外层公式由 `current_a`/`copper_oz`/`temp_rise_c` 估算。

### 同一坏板三档结论差异（实测）

坏板 = 好板 `good-board` + 一条 **0.127 mm（5mil）VCC 细线** + **C1 丝印移到焊盘上**：

| 配置档 | E004 走线宽度 | W001 丝印 | error / warning | `passed` | CLI 退出码 | `--strict` 退出码 |
|---|---|---|---|---|---|---|
| `jlcpcb-standard` | **报错**（0.127 < 0.30） | 告警 | 1 / ≥1 | 否 | **1** | 1 |
| `jlcpcb-precision` | 通过（0.127 ≥ 0.12） | 告警（余量更严仍命中） | 0 / ≥1 | 是 | **0** | **1** |
| `prototype-relaxed` | 通过（0.127 ≥ 0.10） | **消失**（W001 关闭） | 0 / 0 | 是 | **0** | **0** |

三档结论两两不同：standard 报硬错误，precision 只剩更严的丝印告警，relaxed 完全干净。`--strict` 进一步把 precision（有告警）与 relaxed（无告警）的退出码区分开。

## 3. 工艺数值来源与查询日期

**查询日期：2026-12-16。** 线宽阈值是“设计规则阈值”而非板厂极限——常规档留余量，精密档贴近极限。

| 数值 | 来源 | 说明 |
|---|---|---|
| 1oz 单/双面最小线宽/线距 **0.10/0.10 mm (4/4mil)**；多层 **0.09/0.09 mm (3.5/3.5mil)**，BGA 局部 3mil | [JLCPCB – How to Avoid Pitfalls in PCB Design](https://jlcpcb.com/blog/how-to-avoid-pitfalls-in-pcb-design) | 精密档 default 0.10mm 对应双面 4mil 极限/多层推荐基线 |
| 常规 2/4 层 1oz 最小线宽线距 4mil 或 3.5mil；**实际设计通常 ≤6mil (0.15mm)** 留余量 | [嘉立创 EDA wiki – PCB 设计中的安全间距](https://wiki.lceda.cn/zh-hans/design-production/pcb-design/knowledge-point/safety-spacing.html) | 常规档 default 0.15mm 即此保守设计值 |
| 最小线宽：多层 3.5mil / 双面 4mil / BGA 局部 3mil | [嘉立创 – 多层 PCB 最新工艺能力参数](https://www.jlc.com/portal/t7i38752.html) | 与上一行互相印证 |
| HDI 最小线宽/线距 3mil/3mil，极限 2.7mil/2.7mil；外形公差 ±0.1mm(Precision)/±0.2mm(Regular) | [JLCPCB – Rigid PCB Manufacturing Capabilities](https://jlcpcb.com/capabilities/PCB-Prototype) | 精密档命名与“更严余量”取向参考 |
| 2oz 双面 0.16/0.16mm (6.5/6.5mil) 等铜厚相关极限 | [JLCPCB – How to Avoid Pitfalls in PCB Design](https://jlcpcb.com/blog/how-to-avoid-pitfalls-in-pcb-design) | 厚铜需更宽线宽，可用 `--config` 调 `copper_oz`/阈值 |

**丝印余量（pad_margin_mm / outline_margin_mm）与电源网电流假设**：嘉立创工艺能力页的丝印章节本次抓取被截断，未能逐字核对板厂丝印-焊盘极限间距，故 `0.05 / 0.10 mm` 等余量为**示例阈值，可按板厂工艺单调整**。电源网 `min_width_mm` 由 IPC-2221 外层公式估算（1oz、温升 10°C）：1A ≈ 0.30mm（常规档），0.5A ≈ 0.115mm → 取 0.12mm（精密档，面向低电流精密板）。

> 说明：lead 初始建议精密档电源网 min 0.20mm，但 0.127mm 细 VCC 在 0.20mm 下仍会报错、无法与常规档拉开差异。按 lead 授权调整为 **0.12mm@0.5A**，使三档对同一坏板结论确实不同（见上表），且 0.5A 的 IPC-2221 估算值与 0.12mm 物理自洽。

## 4. 项目级配置 `.eprj3doctor.json`

放在**工程根目录**（与 `.eprj3` 索引同级），格式：

```json
{
  "profile": "jlcpcb-precision",
  "rules": {
    "track_width_current": { "default_min_width_mm": 0.12 },
    "silkscreen_clearance": { "enabled": false }
  }
}
```

- `"profile"`：选档（可省略；省略则用默认或 CLI `--profile`）。
- `"rules"`：单条规则覆盖（可省略），深合并到所选档之上。
- 文件不存在时静默跳过；文件非 JSON 对象、`rules` 非对象、profile 名未知均抛 `ValueError`（中文信息）。

示例：量产工程固定常规档并关掉 BOM C 号告警：

```json
{ "profile": "jlcpcb-standard", "rules": { "bom_and_lcsc_part": { "enabled": false } } }
```

## 5. CLI 用法

```bash
# 选档体检
eprj3-doctor check ./my-board --profile jlcpcb-precision

# 项目文件已写 profile 时，无需 --profile 自动生效
eprj3-doctor check ./my-board

# --profile 与 --config 叠加（config 优先级最高）
eprj3-doctor check ./my-board --profile jlcpcb-precision -c ./tight_rules.json

# 显式 --profile 覆盖项目文件里的 profile
eprj3-doctor check ./my-board --profile prototype-relaxed

# 严格模式：有 warning 也返回非零
eprj3-doctor check ./my-board --profile jlcpcb-precision --strict
```

退出码：`0` 通过（无 error，且非 strict 或无 warning）；`1` 存在 error（或 strict 下存在 warning）；`2` 配置错误（如项目文件 profile 名未知）。`--profile` 的合法取值即 `PROFILES` 键，argparse 会拒绝未知名。

## 6. MCP 用法

MCP `check_project` 工具的 `profile` 参数由 **lead 接线中，见 `check_project` schema**。接线后其语义与 CLI `--profile` 一致：选档并叠加项目 `.eprj3doctor.json` 与显式规则覆盖，优先级链同上。在 lead 完成接线前，MCP 侧仍走默认配置；如需选档，可先在工程根目录写入 `.eprj3doctor.json` 的 `"profile"` 字段（项目配置解析已在 `load_rules_config` 内生效）。

## 7. 自定义 profile

两种途径，无需改源码：

1. **项目文件 / `--config` 写 rules 覆盖**（推荐）：任意规则的任意字段都可覆盖，例如把某档的线宽阈值、丝印余量、开关、`net_rules` 电流假设改成自家板厂工艺单的值。`net_rules` 是 list，覆盖时整体替换。

   ```json
   {
     "rules": {
       "track_width_current": {
         "copper_oz": 2.0,
         "default_min_width_mm": 0.16,
         "net_rules": [
           { "pattern": "^(VCC|5V)$", "current_a": 2.0, "min_width_mm": 0.8 }
         ]
       }
     }
   }
   ```

2. **新增内置预设**：在 `src/eprj3_doctor/rules_config.py` 的 `PROFILES` 字典里加一个 `名 -> 规则覆盖 dict` 条目（深合并到 `DEFAULT_RULES_CONFIG`）。CLI `--profile` 的 choices 自动取自 `PROFILES` 键，无需额外改动。

自定义阈值请以板厂工艺单为准，并保留设计余量（参考常规档 ≤6mil 的保守取向）。
