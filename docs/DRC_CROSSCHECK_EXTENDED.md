# 官方 DRC 对照扩充报告（评审 P0.3：≥10 几何正反例）

> **范围声明（重要，RC2 P1-1）**：本报告是 **E006 指定对象级（LINE↔LINE 铜边间距）对照**，
> **不是整个工程官方 DRC 全通过**。12 案官方原始 DRC `state` 均为 `failed`、`failedItems` 均为 0，
> 但每案 `totalCount` 仍有 **17～19 条违规**，其中绝大多数为**非目标违规**：
> 全 12 案合计 `No Connection`×203、`Netlist Error`×12（单对象/网表类，非 E006 间距对照目标），
> 与目标相关的 `Safe Spacing` 仅 7 条。`state=failed` 由这些非目标违规触发，`failedItems=0` 表示检查项本身未失败。
> 因此 **5TP/4TN/1 边界/2 范围外** 的口径**仅针对目标 LINE↔LINE 间距对象对**，
> 不得宣传为「整个工程官方 DRC 全通过」或「普遍 100% 准确」。非目标违规如实保留在 `drc-raw.json`，不忽略。

- **生成脚本**：`scripts/eda_drc_crosscheck.py --cases`
- **案例目录**：`tests/fixtures/drc-cases`（仓库相对）
- **原始归档**：`docs/rc2-drc-crosscheck/cases/<name>/drc-raw.json` + `crosscheck.json`（仓库相对）
- **参照客户端**：嘉立创EDA专业版 `lceda-pro`（本机 PATH，4.1.123；探针见 `docs/EDA_CROSSCHECK.md` §13）
- **官方检查**：`pcb_Drc.checkDetailed()` + `getAllRuleConfigurations()`（真实 DRC，非离线模拟）
- **支持范围**：双方均为 IR 内 **LINE** 走线的对象对；ARC/焊盘/铺铜等范围外官方违规**单独披露，不计 FN**。
- **阈值对齐**：各案例 `project/.eprj3doctor.json` 将离线 E006 `min_clearance_mm` 设为 **0.102mm**，
  与官方默认 Track↔Track 安全间距（配置矩阵 0.102mm，精确值 0.10199878mm ≈ 4.0157mil）对齐，使正反例可比。
- **INCONCLUSIVE 语义**：官方 `state=incomplete` 或 `failedItems>0` 或客户端超时/未跑 → 记 INCONCLUSIVE，**绝不把空违规当通过**。
- **真值来源**：`human_constructed`（人工构造几何，`human-truth.json`）；**人工真值列与官方结果列分开**，不以人工预期冒充官方。

## 1. 案例对照表（人工真值 / 官方状态 / 官方判定 / 分类）

| 案例 | 人工真值 expected | 间隙 gap_mm | 官方状态 official_state | 官方是否报目标对 | 分类 | TP/FP/FN |
| --- | --- | --- | --- | --- | --- | --- |
| 01-same-layer-diffnet-violation | violation | 0.0508 | failed | 是 | **TP** | 1/0/0 |
| 02-same-layer-diffnet-ok | clean | 0.254 | failed | 否 | **TN** | 0/0/0 |
| 03-same-net-close | clean | 0.0508 | failed | 否 | **TN** | 0/0/0 |
| 04-diff-layer-projection-cross | clean | 0.0 | failed | 否 | **TN** | 0/0/0 |
| 05-below-threshold | violation | 0.092 | failed | 是 | **TP** | 1/0/0 |
| 06-at-threshold | boundary | 0.102 | failed | 否 | **BOUNDARY** | 0/0/0 |
| 07-above-threshold | clean | 0.112 | failed | 否 | **TN** | 0/0/0 |
| 08-crossing-tracks | violation | 0.0 | failed | 是 | **TP** | 1/0/0 |
| 09-parallel-tracks | violation | 0.0762 | failed | 是 | **TP** | 1/0/0 |
| 10-endpoint-near | violation | 0.0508 | failed | 是 | **TP** | 1/0/0 |
| 11-unsupported-arc | out_of_scope | 0.0 | failed | 是 | **OUT_OF_SCOPE** | 0/0/0 |
| 12-unsupported-pad-pad | out_of_scope | 0.0508 | failed | 是 | **OUT_OF_SCOPE** | 0/0/0 |

> 「官方是否报目标对」= 官方违规明细中是否出现 `human-truth.pair_ids` 指定的对象对（与人工预期无关，纯官方实测）。
>
> `official_state=failed` 是官方 DRC 状态机语义「检查完整且确有违规」（含孤立焊盘/走线的 No Connection、原理图-PCB Netlist Error 等背景噪声），**不是检查失败**；
> 各案例 `failedItems=0` 且 `state≠incomplete`，结果完整可信。`state=incomplete`/`failedItems>0`/超时才记 INCONCLUSIVE。

## 2. 分类汇总

| 分类 | 案例数 | 案例 |
| --- | --- | --- |
| TP | 5 | 01-same-layer-diffnet-violation, 05-below-threshold, 08-crossing-tracks, 09-parallel-tracks, 10-endpoint-near |
| TN | 4 | 02-same-layer-diffnet-ok, 03-same-net-close, 04-diff-layer-projection-cross, 07-above-threshold |
| FP | 0 | — |
| FN | 0 | — |
| BOUNDARY | 1 | 06-at-threshold |
| OUT_OF_SCOPE | 2 | 11-unsupported-arc, 12-unsupported-pad-pad |
| INCONCLUSIVE | 0 | — |

## 3. 支持范围内 precision / recall（仅已断言范围内案例，排除 boundary/out_of_scope/inconclusive）

- 纳入案例数：9
- TP=5，FP=0，FN=0
- **precision** = 5/5 = 1.000
- **recall** = 5/5 = 1.000

## 4. 范围外官方违规披露（E006 不覆盖对象）

- 范围外官方违规对象对总数：**2**
- 未覆盖对象类型清单：SMD Pad, Track

| 案例 | 范围外官方对数 | 范围外对象对 | 对象类型 |
| --- | --- | --- | --- |
| 11-unsupported-arc | 1 | c11_arc↔c11_line | Track |
| 12-unsupported-pad-pad | 1 | c12_pad1↔c12_pad2 | SMD Pad |

## 5. INCONCLUSIVE / 客户端超时案例清单（官方未跑出可用结果）

无。全部案例官方均跑出完整结果（`failedItems=0` 且 `state≠incomplete`）。

## 6. 边界案例（06-at-threshold）官方判定记录

- 06-at-threshold：gap=0.102mm（要求 0.102mm，官方精确阈值 0.10199878mm）。官方状态 `failed`，官方是否报目标对：False。离线 E006 报目标对：False。**边界不硬断言方向，仅记录。**
