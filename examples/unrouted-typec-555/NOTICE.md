# 来源、许可与修改说明

## 上游

- 项目：`linxi27667/agent-eda-flow`
- 仓库：<https://github.com/linxi27667/agent-eda-flow>
- 固定提交：`fb441236815e7c0d1c26ed79307064250c25a8cc`
- 路径：`examples/case1-555-typec-breath-led/board_eprj3`
- 许可：MIT；上游根目录 `LICENSE` 原文保存在本目录 [LICENSE](LICENSE)，版权行为 `Copyright (c) 2026 Jeason Liu (linxi27667)`。
- 上游未对本样例或 EPRJ3 Doctor 结果作额外担保或背书；样例作者与工具作者分别署名。

## 原样保留的上游源文件

`project/` 下五个文件与上述固定提交的对应文件逐字节相同；没有改板、补线路、改网络名、转换格式或重新封装：

| 相对 `project/` | 字节数 | SHA-256 |
|---|---:|---|
| `typec_555_breath_led.eprj3` | 1,784 | `69d3dbe3e446931b57d2529145f35cae3c4ddf963f61683118950348cd3ca84d` |
| `pcb/PCB1.epcb2` | 148,240 | `a7be115c022e7d0eda0f6320d6668e43ea1009b5245a66f564e441ca69820a16` |
| `sch/Schematic1/P1.esch2` | 258,513 | `f70e87ac5dd8193d3a399ce686203a1b6d7584d4c54ed2c33852b890851b4891` |
| `sch/Schematic1/Schematic1.ecfg` | 308 | `498357228cf9720c18e97dc475022bde070baaa9234ec7ce3917a2943ebf75c0` |
| `sch/Schematic1/Schematic1.evar` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

工程文件树 SHA-256（与公开官方 DRC 对照清单的固定绑定一致）：`be6d745c6a206b1380c372b311c66538554e18c4f88818ae8e922fb9e6c350b8`。

## EPRJ3 Doctor 新增内容

`README.md`、`net-connectivity.json`、`expected-summary.json` 与自动化测试为本项目新增，按仓库根 [MIT](../../LICENSE) 提供。它们不改变上游工程文件。`LICENSE` 为上游 MIT 原文副本，不纳入本项目版权范围。

初次公开用途是让 E007 的可审计输入、启用配置、真实退出码与八条未布线网络定位能被任何人离线复跑。后续重分支、改板或修复应另存副本/另建样例，保留这份固定输入与其历史结果。
