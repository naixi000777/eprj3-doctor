# 明确 MIT 许可的自包含测试 fixture（mit-example）

本目录是 `tests/fixtures/mit-example`，为规则与解析器回归提供一个**有明确 MIT 许可的干净派生测试板**。它不是上游原样副本：唯一设计数据修改见下文，原始 MIT 样本 `tests/fixtures/typec-breath-led` 保持不动。

## 上游来源与权利人

- 来源项目：agent-eda-flow（作者 Jeason Liu / linxi27667）
- 来源 URL：https://github.com/linxi27667/agent-eda-flow
- 固定 revision：`fb441236815e7c0d1c26ed79307064250c25a8cc`
- 子目录：`examples/case1-555-typec-breath-led/board_eprj3`
- 仓库内直接来源：`tests/fixtures/typec-breath-led`（该目录的 NOTICE 与 `docs/real-projects-manifest.json` 同源记录；固定 revision 的仓库 `LICENSE` 为 MIT）
- 许可证：MIT License, Copyright (c) 2026 Jeason Liu (linxi27667)
- 用途：替代原先没有明确许可的规则测试样本，作为解析、规则和 DFM 回归的自包含 MIT fixture；不依赖网络。

## 派生修改声明

本工程文件的布局、器件、铜箔、网络、原理图和物料数据均来自上述 MIT 样本；派生只做以下一项便于干净基线回归的修改：

1. `pcb/PCB1.epcb2` 中 10 个元件实例可见的 `Designator` 丝印 `ATTR`：保持 x 与内容不变，y 统一增加 100 mil（顶排 240→340、中排 520→620、底排 800→900）。涉及位号 J1/R1/D1/U1/R2/R3/C1/C2/R4/D2。这样把位号丝印移离焊盘，得到 standard 档 0 findings 的对照板；没有修改任何焊盘、铜箔、网络、器件或原理图。除该设计文件外的工程 JSON 与源样本字节一致；本 NOTICE 是该派生目录适用的许可与修改声明。
2. 原始 `tests/fixtures/typec-breath-led` 未修改。其原始工程在本仓库的真实规则实测会有 9 条 `W001 silk_on_pad` warning；本派生不声称为原样上游样本，也不把这些公开字段修改伪装成上游原始状态。

## 文件 SHA256（本目录相对路径，小写）

| 相对路径 | SHA256 |
|---|---|
| `pcb/PCB1.epcb2`（派生修改） | `f79a2cf14f495b477ddd33e7205c0bb00fbc457a49e95e89bc102d43b3e2e405` |
| `sch/Schematic1/P1.esch2` | `f70e87ac5dd8193d3a399ce686203a1b6d7584d4c54ed2c33852b890851b4891` |
| `sch/Schematic1/Schematic1.ecfg` | `498357228cf9720c18e97dc475022bde070baaa9234ec7ce3917a2943ebf75c0` |
| `sch/Schematic1/Schematic1.evar` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `typec_555_breath_led.eprj3` | `a668643e08c6d991026fecf1694af8a3765411d681cabb1693e150ed1a358490` |

## MIT 许可全文（再分发须保留）

MIT License

Copyright (c) 2026 Jeason Liu (linxi27667)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
