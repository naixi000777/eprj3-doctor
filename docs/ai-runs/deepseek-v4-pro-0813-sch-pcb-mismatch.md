# eprj3-doctor 工程体检报告：eprj3-example

- **结论**：未通过 (FAIL)
- **总问题数**：2（Error: 2，Warning: 0，Info: 0）

## 问题明细

| 严重度 | 规则 | 问题描述 | 位号 | 网络 | 坐标 (mm) | 文件与行号 |
| --- | --- | --- | --- | --- | --- | --- |
| ERROR | `E005` 原理图与 PCB 位号不一致 | PCB 元件 C99 在原理图中没有对应器件（多余元件或位号不一致） | C99 | - | (16.212, 3.010) | `pcb/PCB1.epcb2:371` |
| ERROR | `E005` 原理图与 PCB 位号不一致 | 原理图器件 C3 未出现在 PCB 中（漏同步或位号不一致） | C3 | - | (147.320, -102.870) | `sch/Schematic1/P2.esch2:374` |

## BOM 汇总

| 器件型号 | 规格值 | LCSC C 号 | 数量 | 位号 |
| --- | --- | --- | --- | --- |
| CR0201-FW-4701GLF | 4.7kΩ | C2107912 | 6 | R1, R2, R5, R6, R3, R4 |
| UMK105CG181JV-F | 180pF | C2176712 | 3 | C1, C3, C2 |
| SMMS0850-100M | 10uH | C2977795 | 3 | L1, L3, L2 |

## AI 诊断建议（模型：deepseek-v4-pro-0813）

本次体检共发现 **2 条 error**，全部来自规则 **E005：原理图与 PCB 位号不一致**，无 warning、无 info，当前体检结果为 **不通过**。

---

## 一、根因分析

### 1. 规则归类

问题均属于 `sch_pcb_consistency`，且是同一类双向不一致的镜像表现：

| 作用域 | 报告内容 | 位置 | 关键标识 |
|---|---|---|---|
| `extra_in_pcb` | PCB 元件 C99 在原理图中没有对应器件 | `pcb/PCB1.epcb2`，line 371，坐标 x=16.211697mm，y=3.010225mm | `component_id: 28ce0dbf19655c97` |
| `missing_in_pcb` | 原理图器件 C3 未出现在 PCB 中 | `sch/Schematic1/P2.esch2`，line 374，坐标 x=147.32mm，y=-102.87mm | `component_id: 878b7700aa00b06f` |

### 2. 可能的工程成因

这两条错误共同指向 **原理图与 PCB 之间同步发生断裂**，常见原因包括：

- 原理图修改后没有执行“更新 PCB / 从原理图导入变更”，导致 PCB 仍保留旧状态。
- PCB 侧做过位号重排或元件替换，但没有反向更新回原理图。
- 工程中存在多个原理图配置与变体文件：  
  `sch/Schematic1/schematic1.ecfg`、`sch/Simulation1/Simulation1.ecfg`、`sch/Simulation2/Simulation2.ecfg`、`sch/Schematic1/Schematic1.evar`。  
  如果 PCB 绑定的同步配置或者当前激活的变体不是包含 C3 的那份原理图，就可能出现“原理图有 C3，PCB 没有”的差异。
- PCB 文件可能来自旧工程、旧版本或外部分支，与当前原理图不同步。

### 3. 特别提醒

报告中：

- C3 的 `component_id` 为 `878b7700aa00b06f`
- C99 的 `component_id` 为 `28ce0dbf19655c97`

两者 **component_id 不同**，因此不能仅凭本报告断定 C99 就是 C3 的旧位号，更不能直接机械地把 C99 改名为 C3 结案。需要人工确认设计意图后再处理。

---

## 二、修复清单

两条均为 `error`，优先级最高。建议先处理“缺器件”的 C3，再处理“多器件”的 C99；如果确认二者本来是同一器件的位号变更，则统一通过同步解决。

### P0-1：核对并补入原理图器件 C3

对应报告：`scope: missing_in_pcb`

**操作步骤：**

1. 打开原理图文件：  
   `sch/Schematic1/P2.esch2`
2. 根据报告坐标定位到 C3：  
   坐标 `x=147.32mm`，`y=-102.87mm`  
   或直接搜索位号 `C3`。
3. 检查 C3 的属性：
   - 封装是否存在且正确
   - 是否参与 PCB 同步
   - 是否被当前变体配置过滤或排除
4. 在嘉立创 EDA 专业版中执行原理图/PCB 同步，例如：  
   `设计 > 从原理图更新 PCB`/`导入变更`
5. 在差异列表中确认 C3 是“新增到 PCB”的变更，并应用。
6. 回到 `pcb/PCB1.epcb2`，确认 C3 已经出现在 PCB 中，且封装、位号、网络与原理图一致。

---

### P0-2：核对并清理 PCB 中多余元件 C99

对应报告：`scope: extra_in_pcb`

**操作步骤：**

1. 打开 PCB 文件：  
   `pcb/PCB1.epcb2`
2. 根据报告坐标定位到 C99：  
   坐标 `x=16.211697mm`，`y=3.010225mm`  
   或直接搜索位号 `C99`。
3. 检查 C99 的属性，尤其是：
   - 元件 ID：`28ce0dbf19655c97`
   - 封装、网络连接
4. 回到原理图侧全局查找 C99，确认是否真的不存在于任何原理图页。
5. 如果确认 C99 是多余元件：
   - 通过原理图/PCB 同步差异列表将“PCB 多余元件”移除；
   - 或在 PCB 中删除 C99。
6. 如果确认 C99 与原理图 C3 实际是同一设计位置，则不要暴力删除，应回到 P0-1 的同步流程一并处理。

---

### P0-3：统一同步配置并复测

**操作步骤：**

1. 检查工程中的原理图配置：
   - `sch/Schematic1/schematic1.ecfg`
   - `sch/Simulation1/Simulation1.ecfg`
   - `sch/Simulation2/Simulation2.ecfg`
2. 确认 `pcb/PCB1.epcb2` 绑定的是正确的原理图配置，避免仿真原理图或无关配置干扰同步。
3. 检查变体文件：  
   `sch/Schematic1/Schematic1.evar`  
   确认当前激活变体没有把 C3 等元件过滤掉。
4. 再次执行原理图/PCB 同步，确认差异列表中不再存在：
   - `extra_in_pcb: C99`
   - `missing_in_pcb: C3`
5. 重新运行体检，重点确认：
   - `E005` 清零
   - `total_findings` 为 0
   - `passed` 变为 `true`

---

## 三、修复后验证目标

处理完成后，体检汇总应达到：

```json
{
  "total_findings": 0,
  "error": 0,
  "warning": 0,
  "info": 0,
  "passed": true
}
```

如果在同步过程中发现其他规则问题，再按新的体检报告继续处理。
