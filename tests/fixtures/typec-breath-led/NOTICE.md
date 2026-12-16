# 第三方测试 fixture 署名（MIT 许可再分发）

本 fixture `typec-breath-led`（typec_555_breath_led，555+Type-C 呼吸灯板）来自公开 MIT 许可项目：

- 来源项目：agent-eda-flow（easyeda 官方 AI 硬件开发示例集）
- 来源 URL：https://github.com/easyeda/agent-eda-flow
- 子目录：examples/case1-555-typec-breath-led/board_eprj3
- 许可证：MIT License, Copyright (c) 2026 Jeason Liu (linxi27667)
- 检索时间：2026-12-16（RC2 真实工程压测期间获取，见 docs/real-projects-manifest.json）
- 用途：RC3 设计测试框架自包含测试 fixture（器件值/采购物料/引脚拓扑/位置约束回归）。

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

## 说明

- 本 fixture 为适配测试做了最小化保留（原始工程语义不变）；A/B/C/D 等变体由测试/脚本在临时目录从本 fixture 派生，不另行 vendor 完整副本。
- 大型真实工程（prompt-badge-4layer / STM32Ruler / RealPassKeyBand）不作为完整工程 vendor 进仓库；相关测试以 skipUnless 外部源方式运行，报告附来源/许可证。