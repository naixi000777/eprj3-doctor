# 真正完成布线的严格门禁好板

这是由 MIT 上游 `linxi27667/agent-eda-flow @ fb441236…` 的四层 MCU/EMC 已布线参考板派生的**官方 CLI 保存副本**：13 器件、30 焊盘、159 条 `LINE`、10 个 `VIA`、8 网络。它不是未布线教学板。

原板被 Doctor 报 12 个 `W001`（位号丝印压焊盘），无 error。本次只调用官方 `eda.pcb_PrimitiveAttribute.modify` 将 12 个可见顶层位号移离焊盘，再调用 `eda.pcb_Document.save()`；未改器件位置、封装、网络、走线或过孔。关闭后重新打开磁盘副本检查。上游原始逐字节副本与修改前基线保留在 [case2 基准](../../benchmarks/ai-redesign-case2/README.md)；派生文件哈希、官方清理回执见 [SOURCE.json](SOURCE.json) 与 [official-cleanup.json](evidence/official-cleanup.json)。

## 推荐门禁（主分支源码）

从仓库根目录、已按主分支源码安装后执行：

```text
eprj3-doctor check examples/routed-emc-good/project --config examples/routed-emc-good/gate-main.json --strict --no-color
```

不安装时可在仓库根目录指向当前工作树：

```powershell
$env:PYTHONPATH = "src"
python -m eprj3_doctor.cli check examples/routed-emc-good/project --config examples/routed-emc-good/gate-main.json --strict --format json --no-color
```

（POSIX 可写 `PYTHONPATH=src python -m eprj3_doctor.cli ...`。）[gate-main.json](gate-main.json) 显式开启两项互补检查：

- **E007 `net_connectivity`**：多焊盘网络完全没有布线铜对象时报告“尚未开始布线”。
- **E008 `physical_connectivity`**：对已完整建模、已有布线铜对象的网络，构建同网铜导电图；焊盘之间实际分成多个连通分量时报告断路。

裸 `check` 保留 opt-in，避免把尚未布完的工程中间态默认拦下；**推荐门禁命令必须带配置**。E008 对圆弧、铜皮、特殊焊盘/过孔等未完整建模对象保持保守，明确披露覆盖范围，不把未判定当作通过，也不宣称完整电气签核。该规则与门禁配置属于主分支源码，尚未进入任何既有 wheel、EXE 或扩展发行包。

本次主分支实测：上述命令 **exit 0、0 error / 0 warning / 0 info、coverage `FULL`**。E007 `executed`，检查 **8** 个多焊盘网络；E008 `executed`，完整建模并检查 **6** 个网络、零断路发现，另对 `GND` 与 `VCC3V3` 的 2 个同网 `POUR` 对象如实披露为不可判定（`indeterminate_count=2, scope_complete=false`）。因此“零 finding”只表示已检查规则无发现；不是把依赖铜皮的两网冒充为已完整验证，也不是完整 DRC 签核。

## 证据范围

- 这是“确实已布线且在严格门禁下零 finding”的**好板**样例，不是任何特定产品的生产签核或完全 DRC 等价认证。
- 上游注明六端主控是通用 EMC 基准子集；本样例不把它冒称真实 48 脚量产器件。
- 上游许可见 [LICENSE](LICENSE)，完整派生来源见 [SOURCE.json](SOURCE.json)。
