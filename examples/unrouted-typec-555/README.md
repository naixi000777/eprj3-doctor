# 未布线板公开样例：Type-C 555 呼吸灯

这是一块来自公开 MIT 仓库的**原生未布线 `.eprj3` 工程**：1 张原理图、10 个器件、26 个焊盘、8 个命名网络、**0 条走线/圆弧/过孔**。它用来演示 E007 **未连接网络（未布线多焊盘网络）**，也可作为原生文件解析、多网络告警和规则级体检回归的公开输入。

## 文件

| 路径 | 说明 |
|---|---|
| `project/` | 上游原生工程五个文件，保持原始字节；见 [NOTICE.md](NOTICE.md) 与 [LICENSE](LICENSE) |
| `net-connectivity.json` | 本样例使用的配置：启用 `net_connectivity`（E007，error） |
| `expected-summary.json` | 路径无关的预期摘要、E007 八个网络的定位与各网络焊盘数 |

上游：`linxi27667/agent-eda-flow`，commit `fb441236815e7c0d1c26ed79307064250c25a8cc`，子目录 `examples/case1-555-typec-breath-led/board_eprj3`，MIT。公开对照清单记录了同一固定提交与文件树哈希 `be6d745c6a206b1380c372b311c66538554e18c4f88818ae8e922fb9e6c350b8`。

## 一行运行

在仓库根目录、已安装 Python 3.10+ 的终端：

```console
eprj3-doctor check examples/unrouted-typec-555/project --config examples/unrouted-typec-555/net-connectivity.json --format json
```

在源码树中未安装时，Windows PowerShell：

```powershell
$env:PYTHONPATH = "src"
python -m eprj3_doctor.cli check examples/unrouted-typec-555/project --config examples/unrouted-typec-555/net-connectivity.json --format json
```

POSIX shell：

```sh
PYTHONPATH=src python -m eprj3_doctor.cli check examples/unrouted-typec-555/project --config examples/unrouted-typec-555/net-connectivity.json --format json
```

也可把 `--format json` 换成 `text` 直接阅读中文报告，或换成 `markdown`。存在 error 级发现时退出码为 **1**，这是检查检出问题的正常退出语义。

## 实测结果（v0.3.2 工作树的 E007 增量）

```text
总问题: 17 (error=8, warning=9, info=0)
  E007 net_connectivity : error × 8
  W001 silkscreen_clearance : warning × 9
passed=false，退出码=1
coverage.rules.net_connectivity = executed，objects_checked=8
```

E007 对八个命名网络各报一条 error；同网多个焊盘没有任何可见铜连接：

| 网络 | 铜焊盘数 | 首个定位焊盘 | 原生定位 |
|---|---:|---|---|
| GND | 6 | J1 | `pcb/PCB1.epcb2:488` |
| VBUS5V | 5 | J1 | `pcb/PCB1.epcb2:488` |
| PWR_LED_A | 2 | R1 | `pcb/PCB1.epcb2:494` |
| CTRL_CAP | 2 | U1 | `pcb/PCB1.epcb2:512` |
| DISCH_N | 3 | U1 | `pcb/PCB1.epcb2:512` |
| PWM_OUT | 2 | U1 | `pcb/PCB1.epcb2:512` |
| TIM_RC | 4 | U1 | `pcb/PCB1.epcb2:512` |
| BREATH_LED_A | 2 | R4 | `pcb/PCB1.epcb2:542` |

每条 finding 的 `extra` 给出该网络完整 `pad_ids`、`pad_count`、`routed_object_count=0`、板/PCB作用域及子集标识。`expected-summary.json` 保存了逐网络预期，自动化测试会在临时复制的样例上真实调用当前 CLI 对账，避免只验手写文档。

## E007 的规则边界

**启用即可可靠回答的问题**：同一物理 PCB 上，一个已分配网络、具有至少两个铜焊盘的多焊盘网络，是否完全没有被解析到的带网络铜布线对象 `LINE` / `ARC` / `VIA`？

- 至少两铜焊盘：SMD 与电镀导通孔焊盘计入；非电镀/`HOLE` 与未分配网络焊盘不参与本规则（E001 负责悬空/未分配/单端检查）。
- 按物理 PCB 文档作用域与网络名分组：两块板的同名网络不拼在一起，也不互相证明已布线。
- 全部铜布线对象：`LINE`、`ARC`、`VIA` 中带该网络名者；只要发现任一布线对象，E007 就不对该网络下结论。圆弧和过孔是真实布线，不能被误说成“零布线”。
- 没有发现任何布线对象时，结论是“尚未开始布线、没有铜连接路径”；它直接越过仅看悬空引脚/单端网络的旧体检盲区。

**明确不在这一保守子集内**：只要某网络已有任一走线，即使只是短桩、未连通到全部焊盘、走线端点未落焊盘、走线几何断裂、不同层拓扑错误，也不在 E007 当前判定范围；铜皮/铺铜几何、跨分割/器件内部连通、完整网络拓扑等价、制造连通性签核也不在内。它是未布线网络的确定性下限检查，结果应配合官方 DRC、完整布线后检查与人工复核。

**默认策略**：E007 默认 `enabled=false`，需要本项目式配置或 `--config` 显式开启。这样可以保持旧规则专属合成夹具与 v0.3.1 已冻结对照证据的历史语义；新公开样例自带启用配置。关闭时 coverage 明确显示 `disabled`，不会显示 `executed` 或让人误以为已经检查。需要常驻项目门禁时，把下面配置放进项目自己的 `.eprj3doctor.json` 或 CI 使用的配置文件：

```json
{"rules":{"net_connectivity":{"enabled":true,"severity":"error"}}}
```

## 修复方向

这些是 E007 检出的未完成布线，需要设计者在原生 EDA 中完成各网络铜线/圆弧/层间过孔连接，按载流与间距要求布板，然后重跑完整 DRC/DFM、网表连通性复核与制造签核。E007 报错揭示的是当前文件确实还没有铜布线；补上所有布线后它静默，也只说明走出了“多焊盘零布线”状态，其它连通与制造风险仍要由更完整工具链确认。本样例没有修改上游设计，也未在真实 EDA 客户端中将其布线完成。
