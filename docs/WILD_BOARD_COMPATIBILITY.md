# 野生开源复杂 `.eprj3` 大板兼容压测报告（v1.2.0）

> 本报告记录 `EPRJ3 Doctor v1.2.0` 在 5 个外部公开 `.eprj3` 工程上的只读兼容压测结果。**全部外部工程仅在仓外临时目录浅克隆只读复测，不随本仓库分发**（保持仓库来源门禁 `verify_provenance.py --all-tree` `violations=0`）。

## 1. 压测样本清单

| 样本 | 上游仓库与路径 | 固定 Commit SHA | 许可 | 规模（器件 / 焊盘 / 走线 / 圆弧 / 过孔 / 铜皮 / 槽孔 / 多边形焊盘） |
|---|---|---|---|---|
| `RA6E2` | `easyeda/easyeda-viewer` (`samples/RA6E2-eprj3`) | `f7d4487768be0a56b4746c58dae6e3b0e3e2089a` | Apache-2.0 | 140 / 496 / 970 / 384 / 226 / 12 / 16 / 0（4 张 PCB 子文档，含 72 个 `SUTURE` 缝合孔） |
| `FinalCar` | `jzwsbdem/Balance-Car` (`PCB/FinalCar`) | `8a0356ac375851aab937d878b42e65909804170d` | MIT | 47 / 251 / 713 / 0 / 160 / 5 / 50 / 0（2 张 PCB 子文档） |
| `LED-Board` | `Aye10032/github-history-3d` (`hardware/LED-Board`) | `826759103c1a607c82307c167ed92c7dbb8f31aa` | MIT | 15 / 37 / 41 / 0 / 4 / 1 / 0 / 0 |
| `A1466` | `Heyi-2025/three-mode-trackpad` (`01_主板/EDA`) | `646ffecd843f71ae055c4724a38c8b08e7a9d714` | 无 SPDX（仅仓外只读测试） | 78 / 280 / 643 / 0 / 132 / 2 / 4 / 4 |
| `USB-Hub-2.0` | `xunjra/USB-Hub-2.0` | `44e628bb3dbfb87b1008a38992e26541d795be2b` | 无 SPDX（仅仓外只读测试） | 20 / 91 / 214 / 0 / 7 / 2 / 4 / 4（含 119 处热焊盘辐射线） |

## 2. 压测发现并修复的 6 项真实问题

1. **`log_parser.py` — `DOCHEAD.version` 兼容数值时间戳**：EasyEDA Pro `3.2.131` 导出的符号文档使用整数时间戳（如 `1715657288202`）作为 `DOCHEAD.version`；修复前导致 `RA6E2` 产生 30 条 `MALFORMED` 解析误报。修复后支持 `str | number | null`。
2. **`log_parser.py` — `POLY.path` 允许合法 `null`**：`Balance-Car` 中存在 4 条合法空 `POLY` 记录（`path: null`）；修复前产生 4 条 `MALFORMED` 误报并导致 `test`/`regression` 退码 `3`。修复后正常解析且非列表类型（如字符串）仍严格拦截。
3. **`physical_connectivity.py` — 多板 `comp_by_id` 作用域冲突修复**：`RA6E2` 包含 4 张 PCB 子文档且复用器件 ID `e0..e34`，旧版以裸 `component_id` 索引会导致跨板父器件相互覆盖。修复后改用 `(scope_key, component_id)` 精确作用域索引（仅无作用域合成记录保留回退）。
4. **`physical_connectivity.py` — 支持 `SUTURE` 缝合通孔与 `ROUND` 圆孔残余角半径**：识别嘉立创 EDA 全贯通缝合孔 `via_type="SUTURE"`（`RA6E2` 72 个），并忽略圆形 `ROUND` 通孔因孔型切换残留的非零无关 `hole_corner_radius_mm`（`Balance-Car` 2 个）。
5. **`physical_connectivity.py` — 支持 `SOLID POUR` 内热焊盘直线辐射线（thermal relief spoke）**：在同父 `SOLID POUR` 已含实心 `fill=True, strokeWidth=0` 铜区的前提下，将 `fill=False, strokeWidth>0` 的纯直线 `L` 辐射线按 `poured_to_mm(strokeWidth)` 建模为同层铜线；纯描边/网格/含圆弧描边仍保守记为 `indeterminate`。
6. **`physical_connectivity.py` — 闭合 `POLYGON` 焊盘与电镀 `Multi(12)` `SLOT` 槽孔通孔焊盘**：使仓库内置 ESP32 天气站真板从 `26/29`（9 不可判定）提升至 **`29/29`（0 不可判定 / 0 findings）**，并直接完整建模 `A1466` 与 `USB-Hub-2.0` 的全部槽孔与多边形焊盘。

以上修复均已由纯原创合成 MIT 夹具回归覆盖：[`tests/test_wild_compat_fixes.py`](../tests/test_wild_compat_fixes.py)、[`tests/test_physical_connectivity_polygon_slot.py`](../tests/test_physical_connectivity_polygon_slot.py)。

## 3. 修复前后实测对比

| 样本 | 修复前 `PARSE` 误报 → 修复后 | 默认耗时 / 全量 opt-in 耗时 | `E007` 检查网数 | 修复前 `E008` 建模 (indet) → 修复后 | 剩余 `indeterminate` 构成与发现 |
|---|---:|---:|---:|---:|---|
| `RA6E2` | `30 → 0` | `0.802s / 0.858s` | 172 | `35 (298) → 33 (307)` | 多板作用域修复后如实披露 `74` 个背面 SMD 焊盘 + `233` 个 `TEARDROP` 泪滴；`72` 个 `SUTURE` 孔已全部清零；`test` 对跨板重复位号 `C1` 保守输出 `INCONCLUSIVE/ambiguous_designator` |
| `FinalCar` | `4 → 0` | `0.712s / 0.772s` | 49 | `2 (172) → 3 (170)` | `2` 个圆孔残余角半径已清零；剩余 `170` 全为 `TEARDROP` 泪滴；报出 `1` 条 `GND`（含孤立过孔/焊盘待检查）；`test`/`regression` 从 `rc=3` 恢复为 `rc=0` |
| `LED-Board` | `0 → 0` | `0.159s / 0.160s` | 10 | `7 (5) → 7 (4)` | 热焊盘辐条已清零（`POUR: 1 → 0`）；剩余 `4` 个为背面器件 SMD 焊盘 |
| `A1466` | `0 → 0` | `0.426s / 0.503s` | 56 | **`56 (0)`** | **整板 56/56 全建模（0 不可判定）**；检出 `GND` 1 处无焊盘孤立死铜皮岛（62 个 GND 焊盘本身连通） |
| `USB-Hub-2.0` | `0 → 0` | `0.245s / 0.447s` | 20 | `19 (2) →` **`20 (0)`** | **整板 20/20 全建模（0 不可判定，0 opens）**；119 处热焊盘辐射线全部建模 |

> **全 5 块工程解析误报合计：`34 → 0`，全程零崩溃。**

## 4. 保守边界（明确不猜测）

- **背面贴片器件 SMD 焊盘（`comp.layer_id == 2`）**：在 `RA6E2` 非对称背面器件 `LDO1`（`layer_id=2, angle=90°`）上实测确认当前 `project_parser.py` 尚未实现背面封装局部坐标镜像（未镜像偏位约 `1.3–2.3 mm`）。为守住“零猜测、不误报/不漏报”原则，`E008` 明确保持将其标为 `unsupported_pad_layer`（`indeterminate`），待镜像坐标规范化校验完成后再纳入。
- **`TEARDROP` 泪滴对象**：当前版本保持保守标为 `unmodeled_copper_object`（`indeterminate`），不以外接框近似泪滴几何。

## 5. 仓外复现方式

```powershell
$corpus = Join-Path $env:TEMP "eprj3-wild-corpus"
git clone --depth 1 https://github.com/jzwsbdem/Balance-Car.git "$corpus\Balance-Car"
eprj3-doctor check "$corpus\Balance-Car\PCB\FinalCar" --no-color
```
