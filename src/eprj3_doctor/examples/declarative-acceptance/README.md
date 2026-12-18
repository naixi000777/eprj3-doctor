# 声明式验收样例：把“不要改坏”写成可执行测试

这个随仓库分发的小样例回答一个具体问题：**AI（或人）说“改好了”，怎样用确定性证据验收？**

样例沿用仓库内 MIT 许可的 `good-board` 合成测试板：一个 5V 输入 + NE555 呼吸灯驱动的小板。它不是可制造参考设计；这里用它演示一条真实的产品工作流，而不是做电气签核。

## 设计意图（先写清楚，再让工具执行）

1. 5V 输入连接器 `J1`、主控 `U1` 的装配位置是结构约束，不能被自动改版顺手挪走；删除器件同样会被位置断言抓到。
2. `GND` 已识别走线是供电回路，不得细于 `0.25 mm`。
3. `J1` 的 1 号焊盘必须保持连接 `VCC`，不能被误改到其它网络。
4. 改版不得在已启用的 `error`/`warning` 检查中新增 finding。

没有被声明的对象不被冻结：样例故意移动未受保护的电阻 `R4`（+20 mil），5 条测试仍全部通过。

## 一条命令重放

安装发行包后，无需克隆仓库即可从当前目录运行随包样例（Windows / POSIX 相同）：

```text
eprj3-doctor demo
eprj3-doctor demo --evidence-dir ./my-demo-evidence
```

`eprj3-doctor demo` 使用 wheel 内的样例副本与当前安装的同版本 CLI，默认把证据写到当前目录的 `eprj3-doctor-demo-evidence/`，并在结束时打印各阶段真实状态、退出码与证据路径。

在源码仓库根目录也可直接执行（显式使用当前工作树源码，只依赖 Python 与仓内文件）：

```text
python scripts/demo_declarative.py
```

脚本默认使用当前工作树的源码 CLI（`PYTHONPATH=<repo>/src`），不调用模型、不联网、不依赖仓库外工程。它把样例复制到临时目录，真实执行 `spec validate`、`baseline create` 并核对摘要绑定、`test` 与 `regression`，并把原始输出与 SHA256 归档到 `evidence/`。这里的两次改版是**脚本直接编辑 PCB 原始记录的确定性离线模拟**，不是 AI 生成，也不是嘉立创 EDA 客户端交互。

实测结果（基线 0 finding；`I05` 显式纳入的 10 条规则全部 `executed`，默认关闭的 W005 如实排除在外）：

| 阶段 | CLI 命令 | 结果 |
|---|---|---|
| 初始版 | `test project --spec acceptance/design-tests.json` | **PASS**，exit 0，5/5 |
| 无关改版：只移动 `R4` | `regression initial benign` | **PASS**，exit 0，5/5（证明不是冻结整板） |
| 破坏性改版：挪 `J1`、削细两段 `GND`、改 `J1.1` 网络 | `regression initial damaged` | **FAIL**，exit 1，1 PASS / 4 FAIL |
| 用初始 PCB 恢复后 | `regression initial restored` | **PASS**，exit 0，5/5 |
| 恢复后独立复验 | `test restored` | **PASS**，exit 0，5/5 |

破坏性改版被抓到的 4 条：

- `I01-J1-ANCHOR` / `position_unchanged`：`position_out_of_tolerance`，`J1` 实际位移 `1.27 mm`，容差 `0.05 mm`，定位 `pcb/PCB1.epcb2` 的对象 `57492103ba51e62b`。
- `I03-GND-WIDTH` / `track_width_min`：`track_width_below_min`，最小线宽 `0.1016 mm < 0.25 mm`，点名 `synth_track_gnd_a`、`synth_track_gnd_b`。
- `I04-J1-VCC` / `preserve_pad_net`：`pad_net_changed`，`J1.1` 期望 `VCC`、实际 `GND`。
- `I05-NO-NEW-FINDINGS` / `no_new_findings`：`new_findings`，两条新增 `E004`（`E004:-:synth_track_gnd_a`、`E004:-:synth_track_gnd_b`），配置未变。
- `I02-U1-ANCHOR` 仍为 PASS：只报告真正被破坏的意图，不是整板泛红。

## 文件导航

- `project/`：可被 CLI 直接解析的样例工程。来源与许可见 [NOTICE.md](NOTICE.md)。
- `acceptance/design-tests.json`：5 条可执行声明，绑定基线语义摘要。
- `acceptance/baseline.json`：由该工程生成的冻结语义基线。
- `evidence/summary.json`：一次真实重放的机读摘要（环境、CLI 版本/后端、哈希、改版差异、逐断言结果、原始日志哈希）。
- `evidence/SHA256SUMS.json`：`summary.json` 与 `logs/` 全部原始输出的 SHA256。
- `evidence/logs/`：`spec validate`、`baseline create`、初始 `test`、三次 `regression` 与最终 `test` 的原始 stdout/stderr。

完整原理解读、逐条意图映射、自有用法的命令和边界见 [声明式验收与基线回归](../../docs/DECLARATIVE_ACCEPTANCE.md)。
