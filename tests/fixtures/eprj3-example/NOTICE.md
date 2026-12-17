# 第三方示例 fixture 来源与许可状态（eprj3-example）

> 本 NOTICE 记录可核来源、固定 revision、项目方修改与尚未确认的许可；不是权利方的授权文件。核对详情见 [第三方来源可核事实](../../../docs/legal/THIRD_PARTY_PROVENANCE.md)。

- 上游来源：`https://github.com/easyeda/easyeda-eprj3-format`
- 上游固定 revision：`211ebee8cb269a7c7b05950e4f9f1d443b293859`（提交时间 2026-10-28T11:29:48+08:00）
- 上游目录：`example/eprj3-example/`（README.md 与 13 个项目文件；本 fixture 对应该目录全部工程文件，不重复分发上游 README）
- 上游署名/机构：EasyEDA（嘉立创 EDA 官方格式文档仓库）；该仓库 `README.md` 未声明具体版权许可，固定 revision 的仓库树中**没有 LICENSE 或 NOTICE 文件**。
- **许可状态：待权利方确认。** 旧记录把 `easyeda-format-skill` 的 MIT 文本（Copyright (c) 2026 EasyEDA）套到本 fixture；实测本目录文件来自另一个仓库 `easyeda-eprj3-format`，该仓库在固定 revision 未提供 MIT 授权文本。因此本 NOTICE 不把本第三方示例声称为已核实 MIT；仅保留来源、署名与固定 revision 供追溯，并等待权利方确认再分发许可。项目自有的解析、规则与派生脚本仍按根 `LICENSE` 的 MIT 分发，此声明不改变第三方源文件本身的权利状态。
- 本次核对方法：从上述 upstream revision 读取 `example/eprj3-example/<相对路径>` blob，与本目录同路径逐字节比较。12/13 文件原始字节完全一致；唯一差异及大小写见下。

## 项目方修改声明

1. `sch/Schematic1/schematic1.ecfg`：上游路径为 `sch/Schematic1/Schematic1.ecfg`、首行 JSON `{"type":"DOCHEAD"}`；本仓库文件名为小写 `schematic1.ecfg`，首行改为 `{"type":"DOCHEAD","ticket":2}`，其余内容与上游一致（上游 756 字节 → 本地 767 字节）。这是项目方为测试做的显式修改，其他内容未改。
2. 测试/演示在临时目录从本 fixture 派生 `good-board`、`sch-pcb-mismatch`、`silk-over-pad`、`no-outline`、DFM/DRC 等变体；这些是本项目修改/派生的测试材料，不是上游原件。对应脚本与 `expected.json` 属项目 MIT 自有内容；派生物中仍保留的第三方表达如被再分发仍应受上条许可待确认约束。
3. 本目录只新增本 NOTICE 文档，不修改其余工程数据，不改变冻结 CC1 附件。

## 文件字节哈希（本仓库相对路径，SHA256 小写；也是固定 revision 对应上游 blob 的哈希，唯一差异除外）

| 相对路径 | SHA256 |
|---|---|
| `eprj3-example.eprj3` | `ffa09628574487bf78e8df9b7921747dac331d4d0c183cd1f919b68767d5d3cf` |
| `eprj3-intro.md` | `749e8ddf77d7a44c0ff3ad2f57faea974ed421b05102fd99777524651ef8ecc7` |
| `panel/Panel1.epan2` | `11e2927b0db1549ff1932fd4190945c54d0037ef8eaf79d4f3f4b636bf10d120` |
| `pcb/PCB1.epcb2` | `1677ee414708664f24042834c198720596552db914db84eb6ede23cc14b973b2` |
| `sch/Schematic1/P1.esch2` | `dd90ff6c46cad93f7edcccb9d7818d568a7eefed48a5c01832510964e513ef7b` |
| `sch/Schematic1/P2.esch2` | `c2e40ca68392bc482f2563d717a16cf9949cce413b0b3ce72b1f32747fd6aa1d` |
| `sch/Schematic1/P3.esch2` | `a3cb1dd4b2bcbc68853468bef316cbbc1b353fce10c9d5b9fa1d15f71df6db22` |
| `sch/Schematic1/schematic1.ecfg`（已修改；上游同名大写文件哈希 `89c83587bb67761dd9a093f04f083d9a757e5b941dce5907411fd06df4441422`） | `4ac90e90f4da3d3515f2de7f9addba98ab4249528a0cb6c1c57255cd2666e72b` |
| `sch/Schematic1/Schematic1.evar` | `3ff0c1d813f7ba5d2d09b8360ff8c6f9320b2d3ef549f0ddd4f08141d35da799` |
| `sch/Simulation1/Simulation1.ecfg` | `cee0e89f555f6310bc7329b3eac5f1749ca0eb1ebebef6fea8864e661806b1d5` |
| `sch/Simulation1/Simulide1.esch2` | `b3c269867199a9ddc860437709db61b5656491c68a82ad670adcbccf99d90970` |
| `sch/Simulation2/NGspice1.esch2` | `628f7a9cc00188b622eb8e6e90ed38e2d18839e9d5fdd32b424ca8e457536456` |
| `sch/Simulation2/Simulation2.ecfg` | `c6b7e1fb573ca658249b39d98848d9415afcb21c8726d5cb7639611fcc041230` |
