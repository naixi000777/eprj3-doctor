# 原创合成 DRC 几何样例（drc-cases）

SPDX-License-Identifier: MIT

来源分类：原创合成（first-party original synthesis），并非 MIT fixture 的派生。

本目录 12 个最小 PCB 工程由 v0.2.2 迁移脚本 `scripts/build_synthetic_fixtures.py` 从零写出的合成几何记录生成，不复制任何旧无许可工程数据，也不来自第三方项目。工程仅含本案所需的 LINE/ARC/PAD 图元；作者为 EPRJ3 Doctor contributors，随本项目以 MIT License 发布。

## 项目 MIT 许可全文

MIT License

Copyright (c) 2026 eprj3-doctor contributors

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
| `01-same-layer-diffnet-violation/human-truth.json` | `45318f8f26fb6a20c2e59ae367dd4509614547ce7d41c63213e53759e15e603a` |
| `01-same-layer-diffnet-violation/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `01-same-layer-diffnet-violation/project/01-same-layer-diffnet-violation.eprj3` | `1fbed8e54772b1a44aad6fcf54104552b47559792f80f057b6090dbbb7a63fa1` |
| `01-same-layer-diffnet-violation/project/pcb/PCB1.epcb2` | `7cb8f55b728e0b6d5095f9c86ad6a7107384999cb9555ad19c25ee288243d8e6` |
| `02-same-layer-diffnet-ok/human-truth.json` | `dbdfab00582b915e7177878ef3caa38bc174d91247867af157aefc0eaf65b570` |
| `02-same-layer-diffnet-ok/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `02-same-layer-diffnet-ok/project/02-same-layer-diffnet-ok.eprj3` | `fe8a2bd86dc9fea01530708dd47dc9c25893acc66351bb78f7b5c2d7ada43cd7` |
| `02-same-layer-diffnet-ok/project/pcb/PCB1.epcb2` | `106c9d47a2cd95e4febb32cc732267c0eb1ac9a878a7a685a04ef82dedcd8641` |
| `03-same-net-close/human-truth.json` | `9f22993fe85232c755c29d74f5bf8bac181a8f14bb4edfee66b8aafaa4c98e6e` |
| `03-same-net-close/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `03-same-net-close/project/03-same-net-close.eprj3` | `f442c4d017335baac2dd7df4a5a635a5774e4ac41f5c0e6a3635ca0a1b2d3977` |
| `03-same-net-close/project/pcb/PCB1.epcb2` | `2dc4fbdf0fabed9f4ec5697861c2e7f0051e578ec5aa95a179897721144fc22c` |
| `04-diff-layer-projection-cross/human-truth.json` | `921c394310381387ab650b3d4e02e7a8208f71e90aa2491ddc51e8eedd944935` |
| `04-diff-layer-projection-cross/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `04-diff-layer-projection-cross/project/04-diff-layer-projection-cross.eprj3` | `6690a0970945659be22355c432dba8bdb4b8db5a2102cb98c0ef532699380d31` |
| `04-diff-layer-projection-cross/project/pcb/PCB1.epcb2` | `148bb2ec8e2987dbc341b4a91d8fc03a01018e523fdf2cf5aecfd282cb704049` |
| `05-below-threshold/human-truth.json` | `b2230448e3ebf9be8ce0f4b0f9ade9ce251f1c22607a48ab01d6836bef963bc0` |
| `05-below-threshold/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `05-below-threshold/project/05-below-threshold.eprj3` | `1be36d66e8e6dbba38b60f255eb1f2e44d272559121cc6e009d94b6f22c0bbd9` |
| `05-below-threshold/project/pcb/PCB1.epcb2` | `424bb28c32f4dc3cc6f884870a87badef9bb9a756dc1d7b076bab2fa3a7d4ed2` |
| `06-at-threshold/human-truth.json` | `53ee2d0ab496e56d9dcbfe0d0e6edb687feb76e5fbad3e2a2a0dc31f8f08ca8e` |
| `06-at-threshold/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `06-at-threshold/project/06-at-threshold.eprj3` | `9d0bd3ed82cbf5bad47c274c81c5e6da7ad82957cf52a2d77fbb80ee0a080461` |
| `06-at-threshold/project/pcb/PCB1.epcb2` | `b8ebfb709e91b77238633f14123b0cba6fa58c39ba1f86186e9afe2d2f75b167` |
| `07-above-threshold/human-truth.json` | `c345800c4b5841c138e8c889025eb99e26575cda45880ff61d2ec381fa7bc49f` |
| `07-above-threshold/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `07-above-threshold/project/07-above-threshold.eprj3` | `93a4d1c147751dffb16241c0bcd1aa57a499d518164bacdb5d189733d4a4554b` |
| `07-above-threshold/project/pcb/PCB1.epcb2` | `c85051b3ef6652927ebccc417a5654d3497caf3322ad06c136e3d690251ad37c` |
| `08-crossing-tracks/human-truth.json` | `b82ee5d5eba92faa7968716da256762aa0827e41a06c972988e51f67a920d625` |
| `08-crossing-tracks/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `08-crossing-tracks/project/08-crossing-tracks.eprj3` | `5434e360abea2ee253c182ffb4426b65bee9b423f9f874aa7a3a92f92253c1f3` |
| `08-crossing-tracks/project/pcb/PCB1.epcb2` | `47cf83a6353ecb99b2eda59a48660472962844fecfe9219c5c96edfd2aa49545` |
| `09-parallel-tracks/human-truth.json` | `0b08c46a72c0d45e893f854624f2fced81c92e8e9e5d3af235449041dcf42fb5` |
| `09-parallel-tracks/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `09-parallel-tracks/project/09-parallel-tracks.eprj3` | `baba5b5eac70244a58cad3d49155a8481bb5f5334c6a3da50f7bf874384706ba` |
| `09-parallel-tracks/project/pcb/PCB1.epcb2` | `9688451428c046bfd2a4accdc809394790f20d5b8e7513fad19e7d0934e8dd31` |
| `10-endpoint-near/human-truth.json` | `7ad977a5287561cd70470db2563832cb062ebcfe46fa9879caa139ab01b2c506` |
| `10-endpoint-near/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `10-endpoint-near/project/10-endpoint-near.eprj3` | `5bb8595d7c9e664f4ed7a43a1f8ec4bcfdb32d13d67a21578655b9282b8778df` |
| `10-endpoint-near/project/pcb/PCB1.epcb2` | `36e6aa55e025d42df099a4e823be24e3a8caf046e45a9d0e2352db661d12e297` |
| `11-unsupported-arc/human-truth.json` | `10240dd32d39092270dc5bfc479d7dd19c124d9fb9de8c1882425c3f6db9c771` |
| `11-unsupported-arc/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `11-unsupported-arc/project/11-unsupported-arc.eprj3` | `a220b55f7c65e78029fd4f12f39829ad472627d9e3bb5877a96df618db21100d` |
| `11-unsupported-arc/project/pcb/PCB1.epcb2` | `1beb47229be24d4dade26a58842b4158e02c31ad5fbc7f223201a83464dafa85` |
| `12-unsupported-pad-pad/human-truth.json` | `cb066c9537f7b59bcf39a6868a960e2f11c1f0d631edd3fcb6626554b9884960` |
| `12-unsupported-pad-pad/project/.eprj3doctor.json` | `560fbbf7c1f9496da196cc4fae17e6e0e480bae665517c59d842b0a1f65bf6b3` |
| `12-unsupported-pad-pad/project/12-unsupported-pad-pad.eprj3` | `fcaf877d2a3a1f6f7626f0d1d7d2d61aa8e7546f37e8c58aabe250276b9cd316` |
| `12-unsupported-pad-pad/project/pcb/PCB1.epcb2` | `65c080b0646e18ee4d4a245be3f3f6e211bf46cdc846be402a03004304a90e30` |
