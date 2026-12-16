# RC2 P1-4 单文件 HTML 工程差异报告样例

由 `scripts/render_diff_report.py`（渲染器 `src/eprj3_doctor/html_report.py`，纯 Python 标准库）
基于 `tests/fixtures/` 真实 fixture 生成。四个样例覆盖全部四态 verdict：

| 文件 | verdict | 场景 |
| --- | --- | --- |
| `pass-silk-over-pad.html` | PASS | silk-over-pad → good-board：丝印压焊盘真修复，告警归零且无白名单外变化（含 SVG 简图） |
| `pass-with-remaining-silk-over-pad.html` | PASS_WITH_REMAINING | silk-over-pad → 自身：未修复对照，遗留 1 条 W001（含 SVG 简图） |
| `fail-deleted-components.html` | FAIL | sch-pcb-mismatch 副本删除 sch C3 / pcb C99：告警归零但删器件改坏工程，语义 Diff 拦截（含 SVG 简图，红点=被删器件） |
| `inconclusive-minimal-coverage.html` | INCONCLUSIVE | 空工程（仅索引文件）→ coverage_status=MINIMAL，覆盖不足不得冒充 PASS |
| `no-op-pass-good-board-e005.html` | PASS（no_op_clean） | 好板自比 scope E005：目标原本无违规，**无操作健康态**（中性横幅，非「成功修复」），含 SVG 简图 |

**无操作 vs 真实修复横幅**（顶部统计区）：`no_op=true` 且 `fix_performed=false`（no_op_clean）→ 中性色
「无操作健康态：目标原本无违规或已修好，本次未修复任何问题」；`fix_performed=true`（resolved_clean）→
绿色「本次实际消除 N 个问题」。二者视觉可辨（对比 `no-op-pass-good-board-e005.html` 与 `pass-silk-over-pad.html`）。
PASS_WITH_REMAINING / FAIL / INCONCLUSIVE 不加横幅，保留各自徽章。

**scope 多条件语义**：「验收目标分析」区块注明 `match_mode`——并集（any，默认）=命中规则或位号任一；
交集（all）=须同时命中所列规则与位号条件，避免误读 `{rule_ids,designators}` 为交集。

所有样例：单文件、内联 CSS、无 CDN / 外部资源 / 脚本，离线双击即可打开；中文展示；
工程内容全量 `html.escape` 转义；含 file:line 定位与「验证覆盖边界」说明。
SVG 为板级示意简图（板框 bbox + 器件锚点），页面内明确声明未覆盖焊盘/走线/丝印几何、
不构成完整 PCB 渲染。

## 复现命令（cwd=仓库根，`$env:PYTHONPATH='<repo>\src'`）

```powershell
# PASS（真修复）
python scripts/render_diff_report.py --before tests/fixtures/silk-over-pad/project `
  --after tests/fixtures/good-board/project --svg `
  --out docs/rc2-html-sample/pass-silk-over-pad.html --title "修复验收样例：PASS（丝印压焊盘真修复）"

# PASS_WITH_REMAINING（未修复对照）
python scripts/render_diff_report.py --before tests/fixtures/silk-over-pad/project `
  --after tests/fixtures/silk-over-pad/project --svg `
  --out docs/rc2-html-sample/pass-with-remaining-silk-over-pad.html --title "修复验收样例：PASS_WITH_REMAINING（未修复对照）"

# INCONCLUSIVE（空工程：临时目录放一个仅含 {"name":"empty","format":"folder","profile":{}} 的 empty.eprj3）
python scripts/render_diff_report.py --before <empty-project> --after <empty-project> `
  --out docs/rc2-html-sample/inconclusive-minimal-coverage.html --title "修复验收样例：INCONCLUSIVE（空工程覆盖不足）"

# no_op PASS（好板自比 scope E005，目标原本无违规 → 无操作健康态横幅）
python scripts/render_diff_report.py --before tests/fixtures/good-board/project `
  --after tests/fixtures/good-board/project --svg --scope-json docs/rc2-html-sample/scope-e005.json `
  --out docs/rc2-html-sample/no-op-pass-good-board-e005.html --title "修复验收样例：PASS 无操作健康态（好板自比 scope E005）"
```

`scope-e005.json` 内容为 `{"rule_ids": ["E005"]}`；如需交集语义可加 `"match_mode": "all"` 并同时给
`rule_ids` 与 `designators`。

FAIL 样例的 after 工程：复制 `tests/fixtures/sch-pcb-mismatch/project` 到临时目录，
删除 `sch/Schematic1/P2.esch2` 中 id=`878b7700aa00b06f`（C3）与 `pcb/PCB1.epcb2` 中
id=`28ce0dbf19655c97`（C99）的 COMPONENT 记录行（保留 ATTR 子行，同
`tests/test_verified_fix.py::_delete_component_lines`），再：

```powershell
python scripts/render_diff_report.py --before tests/fixtures/sch-pcb-mismatch/project `
  --after <删器件副本> --svg `
  --out docs/rc2-html-sample/fail-deleted-components.html --title "修复验收样例：FAIL（删器件假修复）"
```

目标化验收可加 `--scope-json scope.json`（`{"rule_ids":[...],"designators":[...]}`）。
回归测试：`python -m unittest tests.test_html_report -v`。
