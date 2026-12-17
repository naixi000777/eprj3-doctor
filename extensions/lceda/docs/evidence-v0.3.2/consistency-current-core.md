# TS / Python 双端一致性对照结果

- 生成时间：2026-12-17T19:33:44Z（轮次：independent-v032-evidence）
- 仓库 HEAD：3064f31e26b6a1ae68373544738aef33a987f93b (v0.3.1 published main; runtime source unchanged by this evidence run)
- 环境：node v24.19.0 / Python 3.11.9 / esbuild 0.24.2
- 物料快照内容哈希：`2851957c3fca1c1a5f9ea57c3ef86dd1c2d3fa289b5490238d5e09746b51831c`
- **用例总数：33；一致：31；不一致：2；全部一致：否**

## TS 模块修正记录

### FIX-1：物料判定在 mismatch/missing 分支也返回真实 valueMatch/compareStatus

- 文件：`extensions/lceda/src/doctor/materials.ts, extensions/lceda/src/doctor/types.ts`
- 差异：TS 在 supplier_manufacturer_mismatch / manufacturer_part_missing 提前返回时把 valueMatch 置 'unknown' 且不返回 compareStatus；RC3 evaluate_material_spec 无论 correspondence 如何都先计算 compare_electrical，返回真实 value_match 与 compare_status。
- 修正：part 存在时一律先计算 cmp/valueMatch/compareStatus，再走 correspondence→valueMatch 判定阶梯；所有 part-exists 分支携带 compareStatus；MaterialVerdict 增加 compareStatus 字段。
- 影响用例：M1, M2, M3, M4, M5, M7, M9

### FIX-2：量纲后缀 F/H/R 大小写敏感，与 RC3 re.search 一致

- 文件：`extensions/lceda/src/doctor/electrical.ts`
- 差异：TS 用 /[Ff]$/、/[Hh]$/、/[Rr]$/ 与 includes('r')，接受小写单位；RC3 仅匹配大写 F$/H$/R$ 与 'R' in s，且 \d+[kKM]\d+ 用 fullmatch。导致 10uf/10uh/10r 在 TS 可解析而 RC3 判 invalid。
- 修正：改为 /F$/、/H$/、/R$/(排除 \dR\d)、includes('R')、/^\d+[kKM]\d+$/（fullmatch）。
- 影响用例：C7, C8, C9

### FIX-3：lookupPart 精确键不 strip；manufacturer 原始值参与判定

- 文件：`extensions/lceda/src/doctor/materials.ts`
- 差异：TS lookupPart 对 supplier 做 trim、evaluateMaterialSpec 对 manufacturer 做 trim；RC3 lookup_part 用原始键 .get(supplier_part)、evaluate_material_spec 用原始 manufacturer 真值与相等比较。导致含空白的 supplier/manufacturer 在 TS 被规整后误判。
- 修正：lookupPart 用原始键查表（不 trim）；evaluateMaterialSpec 用 manufacturer 原始值（不 trim）做真值判定与相等比较。
- 影响用例：M8, M9

### FIX-4：尾部单位词仅 ohms/farads/henry（去掉 henries）

- 文件：`extensions/lceda/src/doctor/electrical.ts`
- 差异：TS 尾部单位词正则含 henries；RC3 仅 (ohms?|farads?|henry)。导致 '10 henries' 在 TS 被去词解析而 RC3 判 invalid。
- 修正：改为 /\s*(ohms?|farads?|henry)\s*$/i（与 RC3 一致，允许词前空白）。
- 影响用例：C10

### FIX-5：normStatus 仅 null 判 missing；compare 元数据仅文本退化一致分支为 string_exact

- 文件：`extensions/lceda/src/doctor/electrical.ts`
- 差异：TS normStatus 把空串判 missing，并在电气一致分支返回 compare='electrical'、文本不等分支返回 compare='string_exact'；RC3 _norm_status 仅 None 判 missing，detail.compare 仅在文本退化一致分支为 'string_exact'，其余分支无 compare 键。
- 修正：missing 仅在 a/b 为 null/undefined；电气一致→{status:'consistent'}（无 compare）；文本退化一致→{status:'consistent',compare:'string_exact'}；文本不等→{status:'unverified'}（无 compare）。
- 影响用例：N2, N3, N5

### FIX-6：上下文 contextCategory 取量纲名（resistance/capacitance/inductance），与 RC3 _apply_context 一致

- 文件：`extensions/lceda/src/doctor/electrical.ts`
- 差异：TS finish() 用 CATEGORY_DIM[contextCategory]（类别名 resistor→resistance）解析上下文；但 RC3 _apply_context 接受量纲名 resistance，且 materials.ts 传入的正是量纲名 'resistance'。CATEGORY_DIM['resistance'] 为 undefined → 无单位值量纲未被解析 → 旗舰正常用例 M2/M3 与 C1/C2/C13 误判 inconclusive。
- 修正：finish() 改为：无单位且 contextCategory ∈ {resistance,capacitance,inductance} 时直接取该量纲（与 RC3 一致）。
- 影响用例：M2, M3, M5, C1, C2, C13

### FIX-7：simpleStatus 仅 null 判 missing（空串视为有效值）

- 文件：`extensions/lceda/src/doctor/electrical.ts`
- 差异：TS simpleStatus 用 !av||!bv 把空串判 missing；RC3 _simple_status 仅 None 判 missing，空串 strip 后相等 → consistent。导致 ''/'' 在 TS 判 missing 而 RC3 判 consistent。
- 修正：missing 仅在 a/b 为 null/undefined；其余 strip 后精确比较。
- 影响用例：S4

## 逐用例对照

| 用例 | 类型 | 名义期望 | TS 判定 | Python 判定 | 一致 |
|---|---|---|---|---|---|
| M1 | material | fail/supplier_manufacturer_mismatch | fail/supplier_manufacturer_mismatch (vm=mismatch,cs=not_equal) | fail/supplier_manufacturer_mismatch (vm=mismatch,cs=not_equal) | ✅ |
| M2 | material | pass/procurement_spec_matches_design | pass/procurement_spec_matches_design (vm=match,cs=equal) | pass/procurement_spec_matches_design (vm=match,cs=equal) | ✅ |
| M3 | material | pass/procurement_spec_matches_design | pass/procurement_spec_matches_design (vm=match,cs=equal) | pass/procurement_spec_matches_design (vm=match,cs=equal) | ✅ |
| M4 | material | fail/material_value_mismatch | fail/material_value_mismatch (vm=mismatch,cs=not_equal) | fail/material_value_mismatch (vm=mismatch,cs=not_equal) | ✅ |
| M5 | material | fail/material_dimension_mismatch | fail/material_dimension_mismatch (vm=mismatch,cs=dimension_mismatch) | fail/material_dimension_mismatch (vm=mismatch,cs=dimension_mismatch) | ✅ |
| M6 | material | inconclusive/no_trusted_source_for_supplier | inconclusive/no_trusted_source_for_supplier (vm=unknown,cs=None) | inconclusive/no_trusted_source_for_supplier (vm=unknown,cs=None) | ✅ |
| M7 | material | inconclusive/manufacturer_part_missing | inconclusive/manufacturer_part_missing (vm=match,cs=equal) | inconclusive/manufacturer_part_missing (vm=match,cs=equal) | ✅ |
| M8 | material | inconclusive/no_trusted_source_for_supplier | inconclusive/no_trusted_source_for_supplier (vm=unknown,cs=None) | inconclusive/no_trusted_source_for_supplier (vm=unknown,cs=None) | ✅ |
| M9 | material | fail/supplier_manufacturer_mismatch | fail/supplier_manufacturer_mismatch (vm=match,cs=equal) | pass/procurement_spec_matches_design (vm=match,cs=equal) | ❌ |
| C1 | compare | equal | equal | equal | ✅ |
| C2 | compare | equal | equal | equal | ✅ |
| C3 | compare | not_equal | not_equal | not_equal | ✅ |
| C4 | compare | dimension_mismatch | dimension_mismatch | dimension_mismatch | ✅ |
| C5 | compare | not_equal | not_equal | not_equal | ✅ |
| C6 | compare | inconclusive | inconclusive | inconclusive | ✅ |
| C7 | compare | invalid | invalid | invalid | ✅ |
| C8 | compare | invalid | invalid | invalid | ✅ |
| C9 | compare | invalid | invalid | invalid | ✅ |
| C10 | compare | invalid | invalid | equal | ❌ |
| C11 | compare | equal | equal | equal | ✅ |
| C12 | compare | equal | equal | equal | ✅ |
| C13 | compare | equal | equal | equal | ✅ |
| C14 | compare | inconclusive | inconclusive | inconclusive | ✅ |
| N1 | norm | consistent/string_exact | consistent/string_exact | consistent/string_exact | ✅ |
| N2 | norm | unverified | unverified | unverified | ✅ |
| N3 | norm | unverified | unverified | unverified | ✅ |
| N4 | norm | missing | missing | missing | ✅ |
| N5 | norm | consistent | consistent | consistent | ✅ |
| S1 | simple | consistent | consistent | consistent | ✅ |
| S2 | simple | confirmed_inconsistent | confirmed_inconsistent | confirmed_inconsistent | ✅ |
| S3 | simple | missing | missing | missing | ✅ |
| S4 | simple | missing | consistent | consistent | ✅ |
| S5 | simple | consistent | consistent | consistent | ✅ |

## 不一致明细

- **M9**（material）：{"overall": {"ts": "fail", "py": "pass"}, "reason": {"ts": "supplier_manufacturer_mismatch", "py": "procurement_spec_matches_design"}, "correspondence": {"ts": "mismatch", "py": "match"}}
- **C10**（compare）：{"status": {"ts": "invalid", "py": "equal"}}

## 用例说明

- M1：R1 旗舰：C23189 官方对应 0603WAF5601T5E(5.6k)，工程写 0603WAF5101T5E(实为 C23186)
- M2：R2 正常
- M3：R3 正常
- M4：值不符
- M5：量纲不符（电容 vs 电阻）
- M6：无快照权威记录
- M7：缺制造商型号
- M8：探针：supplier 含空白。RC3 lookup_part 精确键匹配不 strip → 无记录
- M9：探针：manufacturer 含空白。RC3 不 strip → 与官方型号不等 → mismatch
- C1：电阻上下文：无单位 10k 解析为 resistance
- C2：嵌入式记法 4K7=4.7k
- C3：小容量差异不得被绝对容差吞没
- C4：量纲冲突 FAIL 级
- C5：两侧均无单位：10000≠10 → not_equal（任务名义 inconclusive，RC3 实际 not_equal）
- C6：无上下文：无单位 vs 显式单位、数值同 → inconclusive(expected_unitless_vs_explicit_unit)
- C7：探针：小写 f。RC3 F$ 大小写敏感 → 10uf 不可解析 → invalid
- C8：探针：小写 h。RC3 H$ 大小写敏感 → invalid
- C9：探针：小写 r。RC3 R 判定大小写敏感且乘数类不含 r → invalid
- C10：探针：RC3 尾部单位词仅 ohms/farads/henry，不含 henries → invalid
- C11：显式用户相对容差 1%：50≤100.5 → equal
- C12：零值精确相等
- C13：嵌入式 4R7=4.7Ω
- C14：无上下文：显式单位 vs 无单位、数值同 → inconclusive(actual_unitless_vs_explicit_unit)
- N1：文本型号相等 → 退化 strip 精确比较 consistent
- N2：文本型号不等 → unverified
- N3：无上下文电气比较 inconclusive → 文本不等 → unverified
- N4：一侧缺失
- N5：电气相等 → consistent（RC3 detail 无 compare 键）
- S1：身份字段相等
- S2：身份字段不等
- S3：一侧 None
- S4：两侧空
- S5：strip 后相等

## 复现

```powershell
$env:PATH = $env:PATH -replace '"',''
python extensions/lceda/tests/compare.py
```
