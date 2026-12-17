# 冻结基准与原始缺陷复现

> **内部历史研究记录（RC3 基线）｜不作为当前验收口径。** 本页复现的是 RC3 时期冻结基准 `0270307`，其中 537 项测试合计为 RC3 历史结果，不计入 CC1；文中所称独立验收/外部 summary 属作者内部档案记录，不是公开可核最终验收，新核心正式最终 JSON 待产出。现行口径只以[发布与证据状态](../RELEASE_STATUS.md)与[根 README](../../README.md)为准。

## 基准核实
```
git worktree list
  eprj3-doctor-reliability  0270307 [reliability-hardening]
git rev-parse HEAD                       -> 027030790f47238a6ea4ee0c93398bfb267fe8b6
git rev-parse HEAD:src                   -> 799e7b03f987052ca19a9c63fa86daef99050c6a
git rev-parse origin/main                -> 027030790f47238a6ea4ee0c93398bfb267fe8b6
git rev-list -n1 rc3                     -> 027030790f47238a6ea4ee0c93398bfb267fe8b6
```
工作树干净（无未提交修改、无额外提交）。主仓库 HEAD `602b0a0` 落后远程 11 提交，未以其为开发起点。

## RC3 测试基线（冻结版实际运行）
`python scripts/verify.py --integration`：
```
offline:            discovered=534 passed=533 failed=0 errors=0 skipped=1
official-validator: discovered=3   passed=3   failed=0 errors=0 skipped=0
合计:               discovered=537 passed=536 failed=0 errors=0 skipped=1
```
skip 原因：`test_guard_symlink_escape` 当前 Windows 环境不支持创建符号链接。

## 原始缺陷复现（冻结 RC3，证据见 rel-repro/phase0_evidence.json）

### TD-007 受控采购错误 PASS
`control-order/delivery` 仅改 `pcb/pcb2.epcb2` 中 R12 的 `COMPONENT.attrs['Supplier Part']`
C23162→C21190（3 字节）。独立 ATTR 与器件库不变。
- RC3 subset（T06-01/04/05）：正常 T06B 与变异 control-order **均 3/3 PASS**（错误放行）。
- RC3 读回 supplier_part.sch=pcb=C23162，procurement_risk=false。
- 官方 PCB BOM 实际：control-order R12 = 4.7kΩ / 0603WAF4701T5E / **C21190**（1kΩ 物料）。
- 根因实证：R12 实例独立 ATTR 仅 Footprint/Designator/Device；采购身份在 COMPONENT.attrs（内嵌）；
  RC3 只读独立 ATTR（None）→ 回退器件库 C23162 → 忽略内嵌 C21190。

### TD-006 板关联丢失 E005 激增
| 工程 | E005 | scopes | sch board_uuid |
|---|---|---|---|
| P02 original | 6 | missing 3 + extra 3 | 34c6956cb1ceb989 ×76 |
| R04-T04 | 45 | extra 45 | '' ×76 |
| R03-T03A | 45 | extra 45 | '' ×76 |

仅内存恢复原理图板关联（其他不变）：T04/T03-A 45→6。PCB 位号→ID 映射零变化。确证为板关联丢失伪影。

### TD-004 引脚网络缺证据误判
P01 original 与 R02-T02 的 J2：`overall=mismatch`，`mismatch_count=0`，`inconclusive_count=4`
（四脚均 no_net_source，PCB 网络 GND/3.3V_SW/OLED_SCL/OLED_SDA）。0 确证却判 mismatch。

### TD-001 路径大小写伪影
R01-T01：RC3 no_new_findings 报大量新增 error；将 fid 文件路径段大小写归一后几乎全部命中基线
（GPT 独立核实 133/133）。客户端保存 MCU.esch2→mcu.esch2 / PCB1.epcb2→pcb1.epcb2，文档 UUID 与内容不变。

## 原始资料未改写证明
matrix-harness 对全部输入树（交付/原始/spec/baseline/物料快照）运行前后 sha256 比对一致；
RC3 侧结果与 `独立验收 REAL/summary.json` 逐项一致（`rc3-side-summary.json` baseline_reproduced=True）。
