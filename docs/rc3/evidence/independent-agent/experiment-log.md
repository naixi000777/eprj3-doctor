# 独立 Agent 使用实验日志（eprj3-doctor RC3）

- 执行者：独立 AI Agent（`independent-agent`，由 lead 派发），全程无人工 scripting、无文件手改工程。
- 时间：2026-12-16 23:37–23:40（Asia/Shanghai）
- 任务（用户原话）：确认 (1) J1 USB 连接器改板后位置不变（容差 ≤0.05mm）；(2) 改板未引入新的错误级问题。
- 工程：before = `D:\dshwork\rc3-demo\before`；after = `D:\dshwork\rc3-demo\after-moved`（两者只读，未做任何修改）。
- 工具：`D:\dshwork\eprj3-doctor-rc3\.venv\Scripts\eprj3-doctor.exe`（v0.1.0），工作目录 `D:\dshwork\eprj3-doctor-rc3`。

## 一、自主学习步骤

1. 阅读 `docs/AGENT_QUICKSTART.md`（调用纪律：只读、告警归零≠电路正确）。
2. 阅读 `docs/rc3/DESIGN_TEST_SPEC.md`：掌握 `position_unchanged`（tolerance_mm，需基线）与 `no_new_findings`（severity 过滤，需基线，依赖 fid 稳定指纹跨快照对齐）断言语法、状态语义（INCONCLUSIVE 不得当 PASS）与退出码（0=PASS，1=FAIL，2=规格错误，3=INCONCLUSIVE/ERROR）。
3. 阅读 `docs/rc3/BASELINE_FORMAT.md`：基线 = 语义快照 + `semantic_sha256` 信任锚点；`spec.baseline.sha256` 绑定防基线被单独替换。
4. `eprj3-doctor --help` 及 `baseline create / spec init / test / regression --help` 确认参数。

## 二、实际执行的命令序列与输出摘要

以下 `$exe` = `D:\dshwork\eprj3-doctor-rc3\.venv\Scripts\eprj3-doctor.exe`，`$ev` = 本目录。

### 1. 对 before 建基线

```powershell
& $exe baseline create D:\dshwork\rc3-demo\before -o "$ev\baseline-before.json"
```

输出（exit=0）：

```
[baseline] 已写入 …\baseline-before.json
  semantic_sha256=ebeca51d2baa49647bfc9694f324a531e684642832a82e5c2a34bb0faef7adc1
  器件 10 / 焊盘 26 / 走线 0 / 网络 8
```

`baseline inspect` 关键事实：工程 `typec_555_breath_led`，单板 PCB1；J1（USB_5V_IN，HDR_2P，Type-C 5V）位于 **x=5.588mm, y=6.096mm**，angle=0，顶层；coverage=FULL（50 文档 / 1471 记录 / 0 跳过）；基线 findings = 9 条 W001 silkscreen_clearance **warning，0 error**。

### 2. 生成测试规格（spec init，自动绑定基线哈希）

```powershell
& $exe spec init D:\dshwork\rc3-demo\before -o "$ev\design-tests.json" --designator J1 --lock position --baseline "$ev\baseline-before.json"
```

生成的规格恰好覆盖两条需求（见 `design-tests.json`）：T001 `position_unchanged` J1 tolerance_mm=0.05；T002 `no_new_findings` severity=["error"]；`baseline.sha256` 已写入基线语义哈希。

### 3. 校验规格

```powershell
& $exe spec validate "$ev\design-tests.json"
# {"ok": true, "errors": []}  exit=0
```

### 4. 回归验收（before → after-moved，绑定基线）

```powershell
& $exe regression D:\dshwork\rc3-demo\before D:\dshwork\rc3-demo\after-moved --spec "$ev\design-tests.json" -f json | Out-File "$ev\regression-result.json" -Encoding utf8
# exit=1（FAIL）
```

### 5. 对 after-moved 单独 test（交叉验证，基线经 spec.baseline 绑定）

```powershell
& $exe test D:\dshwork\rc3-demo\after-moved --spec "$ev\design-tests.json" -f json | Out-File "$ev\test-after-result.json" -Encoding utf8
# exit=1（FAIL），结果与 regression 完全一致
```

### 6. 原始工程完整性核验（附加）

用 venv Python 按基线 `source.file_hashes` 逐一 SHA-256 比对 before 全部 5 个文件：`before_tree_intact=True`，原始工程零接触。

## 三、关键机器结果（摘自 regression-result.json / test-after-result.json）

- `overall_status=FAIL`，`exit_code=1`，counts: pass=1 / fail=1 / inconclusive=0 / error=0，`coverage_status=FULL`，`baseline_warnings=[]`（基线哈希匹配，无篡改警告）。

### T001 position_unchanged J1 → **FAIL**（reason=position_out_of_tolerance）

| 项 | before | after |
|---|---|---|
| x_mm | 5.588 | 6.788 |
| y_mm | 6.096 | 6.096 |
| angle / layer | 0° / 顶层 | 0° / 顶层（不变） |

- 位移向量 evidence：from [5.588, 6.096] → to [6.788, 6.096]，**displacement_mm = 1.200**（dx=+1.2, dy=0）。
- 容差 0.050mm，实际超差 **24 倍**。定位：`pcb/PCB1.epcb2` 行 488，object_id `57492103ba51e62b`。
- 工具建议：恢复连接器原始位置。

### T002 no_new_findings severity=["error"] → **PASS**

- `new_count=0`，`config_changed=false`（规则配置前后一致，不存在靠关规则蒙混）。
- after 体检汇总：error=0 / warning=9 / info=0，9 条全部为原有 W001 silkscreen_clearance（丝印压焊盘）warning，与基线 fid 集合一致，无新增。

## 四、最终结论与工程解释

1. **J1 位置约束不满足**：改板把 J1 沿 +X 平移了 1.2mm（Y、角度、层均未变），远超 0.05mm 容差。J1 是 USB Type-C 供电入口，属于结构强约束器件——位置通常由外壳开孔/插拔对位决定，1.2mm 偏移足以造成插拔干涉或无法对位，必须回退到 (5.588, 6.096)。
2. **未引入新的错误级问题**：error 前后均为 0，新增 findings（error 级）为 0，且规则配置未变、coverage=FULL，该 PASS 是真实干净而非漏检。原有 9 条丝印压焊盘 warning 属遗留问题，不在本次验收范围。
3. **整体判定 FAIL**（聚合优先级 FAIL > PASS）：本次改板不可接受，需恢复 J1 原位后重跑同一规格复验。
4. 方法论说明：所有判定来自工具确定性算法对真实工程 IR 的执行（无模型裁量）；基线 semantic_sha256 绑定使「基线被单独改动」可被检测；INCONCLUSIVE=0 表明两条结论均有充分证据。

## 五、归档清单（本目录）

| 文件 | 内容 |
|---|---|
| `experiment-log.md` | 本日志 |
| `baseline-before.json` | before 工程基线（semantic_sha256=ebeca51d…7adc1） |
| `design-tests.json` | 声明式测试规格（T001/T002，绑定基线哈希） |
| `regression-result.json` | regression before→after 机器结果（FAIL） |
| `test-after-result.json` | test after-moved 机器结果（与 regression 一致） |

复现命令（任意机器，只需该 .venv）：

```powershell
& $exe baseline create D:\dshwork\rc3-demo\before -o baseline-before.json
& $exe spec init D:\dshwork\rc3-demo\before -o design-tests.json --designator J1 --lock position --baseline baseline-before.json
& $exe regression D:\dshwork\rc3-demo\before D:\dshwork\rc3-demo\after-moved --spec design-tests.json -f json
```