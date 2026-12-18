# 声明式验收样例的来源与许可

SPDX-License-Identifier: MIT

本目录是 EPRJ3 Doctor 的声明式验收与基线回归随仓库样例，不是新采集的第三方工程。

## 工程数据的来源

- `project/` 逐文件复制自本仓库 `tests/fixtures/good-board/project/`，工程字节未修改。
- `good-board` 是仓库内经过明确 MIT 许可再分发的派生测试样例，源自 `tests/fixtures/mit-example`，由 `scripts/build_synthetic_fixtures.py` 确定性派生；其上游为公开 MIT 许可项目 `agent-eda-flow`（作者 Jeason Liu / linxi27667），来源 <https://github.com/linxi27667/agent-eda-flow>，固定 revision `fb441236815e7c0d1c26ed79307064250c25a8cc`。
- 仓库内 `tests/fixtures/good-board/NOTICE.md` 记录了对原始设计的派生修改：规范化 V3 日志、重命名工程/电源网络与位号、追加自创的 GND 走线与测试点等。这些修改属于上游 MIT 许可范围内的派生；本样例沿用该已归档派生数据。
- 本目录的 `acceptance/design-tests.json`、`acceptance/baseline.json`、`README.md`、`evidence/` 以及生成它们的 `scripts/demo_declarative.py` 是为本仓库声明式验收演示新写的验收材料；基线文件由当前工程数据真实生成，证据由真实 CLI 重放生成。

## 原始 MIT 许可全文（再分发保留）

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
