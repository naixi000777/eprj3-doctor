# MIT 派生测试样例（silk-over-pad）

SPDX-License-Identifier: MIT

来源分类：明确 MIT 许可派生（authorized derivative of `tests/fixtures/mit-example`）。

本目录为 v0.2.2 明确许可的替代样例，由仓库内 `tests/fixtures/mit-example` 经 `scripts/build_synthetic_fixtures.py` 确定性派生；运行时不读取旧 easyeda/eprj3-format 样例。
原上游权利人为 Jeason Liu（linxi27667），固定 revision `fb441236815e7c0d1c26ed79307064250c25a8cc`，来源 https://github.com/linxi27667/agent-eda-flow ，MIT License。

## 本目录的修改

脚本全文重写 V3 日志为规范 JSON，更新工程名与索引文件名；在 MIT 设计数据上将电源网重命名为 VCC、把 C2 位号重命名为 C3，并追加自创的两条 GND 走线和一个独立 GND 测试点焊盘。各案例再在临时派生结果上追加本案例所需的最小缺陷（见目录内 expected.json / human-truth.json）。这些是明确许可基础上的新派生，不是旧无许可 fixture 的改名、同字节复制或同源延续。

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

## 文件 SHA256（生成器产出，NOTICE 本身除外）

| 相对路径 | SHA256 |
|---|---|
| `expected.json` | `809cf1d6de5b228a1768ebb8dfeca9368d76fae0890e293957c6baeda8de7231` |
| `project/pcb/PCB1.epcb2` | `d75e4f3fffd1e8a4bb47e53d999d46ae3f6b6040a24ed5fe510cfac3d4c46c90` |
| `project/sch/Schematic1/P1.esch2` | `e8f22fb85cd4aa19abfbf83c5edcabaf0148ac8081b7a8923fc1da4e8706e900` |
| `project/sch/Schematic1/schematic1.ecfg` | `498357228cf9720c18e97dc475022bde070baaa9234ec7ce3917a2943ebf75c0` |
| `project/sch/Schematic1/Schematic1.evar` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `project/silk-over-pad.eprj3` | `d0264506fcad5aa810af0d7da79a3eb0dd8f5928f3cb4e6c3a4cb9bcb81288b4` |
| `run.py` | `8e494b48bcb85988cb54715eee774e98b0a9e912242093f4c559fb6be7a0c6d0` |
