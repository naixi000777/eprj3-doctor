# M4-3 官方客户端网表独立交叉验证（尝试记录与局限）

> 复现：`python scripts/rc3_official_crosscheck.py`；探查脚本 scripts/lceda_netlist_probe.js。

## 已执行的真实尝试
- lceda-pro **4.1.123** 服务已连接（`doctor` connected:true，bridgeVersion 匹配）。
- `open --path typec_555_breath_led.eprj3 --headless` 成功建立会话（两个 session 实测）。
- 调用官方 API（编辑器命令空间 `eda`）：
  - `eda.sch_Netlist.getNetlist('Protel2' / 'JLCEDA')` → **返回空字符串**（0 字符，无报错）。
  - `eda.pcb_Net.getNetlist('Protel2' / 'JLCEDA' / 'PADS' / 无参)` → **返回空**。
  - `eda.sch_SourceNetlist.getNetlistInRegion(...)` → **SYS_ApiError：尚未实现**。
  - `eda.sch_Document.activate()` 后再导出 → 仍空。
- 枚举值经 API 报错确认：Allegro / PADS / Protel2 / JLCEDA / EasyEDA / DISA / DSNET。

## 结论（如实，不伪造）
- **headless 会话下官方网表导出返回空**，源网表区域查询 API 未实现。
- **可见渲染会话同样返回空**（session 7c60c0ad，headless:false，窗口已渲染，getNetlist('Protel2') 返回 ""，durationMs 3）。
- 官方网表独立交叉验证**当前环境未能产出有效网表**，需可见/在线渲染会话或后续 API 支持。
- 不伪造交叉通过结果；保留「官方网表交叉验证」为**待补能力**（明确未知状态）。
- 复现脚本：scripts/rc3_visible_netlist.py（可见会话）、scripts/rc3_official_crosscheck.py（headless）。
- **官方制造文件导出路径亦不可用**（第六轮研究）：headless 会话下 `eda.pcb_ManufactureData` / `eda.sch_ManufactureData`
  为空对象（Object.keys=[]），`getNetlistFile()` / `getBomFile()` 抛 TypeError（undefined）。
  制造文件/网表导出 API 需完整渲染的在线客户端会话，headless 不暴露。
- 已研究路径汇总：getNetlist（多空格式均空）、sch_SourceNetlist.getNetlistInRegion（未实现）、
  pcb/sch_ManufactureData.getNetlistFile/getBomFile（空对象）。均如实记录，不伪造交叉通过。

## 已完成的独立核对（替代证据）
- 引脚级提取（pin_topology.extract_pin_nets）基于页级 pins/wire_lines/net_flag 坐标并查集，
  J1 pin1→VBUS5V/pin2→GND，U1(NE555) 8 引脚网络与器件 pinout 一致。
- 原始源文件 mil 值独立核对（如旗舰过孔 holeDiameter:12 / viaDiameter:20.5 → 0.3048/0.5207mm）。
- sch/PCB 连接一致性内部核对（case1 J1/U1/R1 全 consistent；good-board C1 号映射差异如实判 INCONCLUSIVE）。
- 网络重命名 vs 真实连接变化由连通分区指纹区分（test_pin_topology 验证）。

## 归档
official-netlist-raw.json（API 原始返回）、tool-pin-nets.json（工具引脚网络）、crosscheck-result.json。
official-sch-netlist.txt 为空（headless 导出空，如实保留）。

## 后续
- 在可见/在线 lceda-pro 会话重试 getNetlist，或经官方网表导出文件（.net）独立比对。
- 引脚级完整映射（含器件 pin-pad 映射表）以消除非极性器件号映射歧义。
