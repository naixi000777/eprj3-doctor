# RC3 第六轮评审 P0 整改报告（电气比较正确性 + 物料快照跨机器）

> **历史版本整改记录（RC3）｜不作为当前验收口径。** 文中 537 项测试等为 RC3 开发阶段历史结果；当前 CC1 为 686 项测试（685 通过 / 1 平台跳过 / 0 失败），当前入口见 [根 README](../../README.md) 与 [CC1 目标验收表](../final/product/ACCEPTANCE_TABLE.md)。

> 三个 P0 全部真实修复并复测。先归档整改前失败反例，再修复核心实现，再复测同一反例。
> 复现：`python scripts/rc3_p0_repro.py before|after`、`python scripts/rc3_p03_crossdir_replay.py`。
> 证据：evidence/p0-rectification/{before,after,crossdir-wheel}/。

## 统一修复：量纲感知 Decimal 电气比较器
新增 [electrical_value.py](../../src/eprj3_doctor/electrical_value.py)：`parse_electrical`（Decimal 精确归一化，保留量纲/单位/倍率/原始值）+ `compare_electrical`（量纲冲突→dimension_mismatch；默认标称值精确等价；显式用户 rel_tol 分离；无单位结合上下文；NaN/Inf/非法→invalid）。
**所有电气比较路径统一接入**（grep 确认 src 无残留 math.isclose/abs_tol）：
- design_tests.py `_assert_component_value_equals`（~340）、`_assert_procurement_spec_matches_design`（~508）。
- component_review.py `_norm_status`（~36，跨文档属性比较）。
- material_snapshot.py `evaluate_material_spec`（~60，物料校验）。

## P0-1 电气量纲错误 PASS — ✅ PASS（已修复）
**反例**：D 副本 R1 原理图+PCB Value→10kF，冻结 7 条规格验收。
- **整改前**（before/p01_frozen_10kF.json + original_formula_bug）：原 `math.isclose(rel_tol=1e-9,abs_tol=1e-9)` 丢弃量纲，`isclose(10kF,10k)=True`（10kF=capacitance vs 10k=dimensionless 数字同）；procurement_spec 路径 T007 错误 PASS。
- **整改后**（after/p01_frozen_10kF.json）：`overall=FAIL exit=1`，T003=FAIL（dimension_mismatch）、T007=FAIL（material_dimension_mismatch）。10kF 不能通过 10kΩ 电阻规格。
- 源码：electrical_value.compare_electrical 量纲冲突判定；design_tests.py ~508 物料比较接入 context_category（resistor→resistance）。

## P0-2 电容绝对容差错误 PASS — ✅ PASS（已修复）
**反例**：D 副本 C1 原理图+PCB Value→100pF，component_value_equals 要求 470pF scope=both。
- **整改前**：`math.isclose(1e-10, 4.7e-10, rel_tol=1e-9, abs_tol=1e-9)=True`（abs_tol=1e-9F=**1000pF** 吞没差异）→ 错误 PASS。
- **整改后**（after/p02_c1_100pF_vs_470pF.json）：`overall=FAIL exit=1`，reason=value_mismatch（Decimal 精确 1e-10 ≠ 4.7e-10）。
- 源码：electrical_value.py Decimal 精确比较，无跨量纲统一绝对容差；用户 rel_tol 显式分离。
- 回归覆盖（test_electrical_value.py）：100pF≠470pF/10pF≠100pF/22pF≠33pF/1nF≠100pF/100nF==0.1uF==100000pF/4.7kΩ==4700Ω==4K7/10kΩ≠10kF/10uH≠10uF/零值/极小值/非法单位/NaN/Infinity/无单位上下文/不确定类别。

## P0-3 物料快照跨机器复现 — ✅ PASS（已修复）
**反例**：冻结规格 T007 原含本机绝对路径；复制规格+快照到独立目录用相对路径从异 cwd 运行→ERROR。
- **整改前**：T007 material_snapshot=`<workspace>\eprj3-doctor-rc3\...`（绝对），无 expected_snapshot_sha256；异 cwd ERROR/material_snapshot_integrity。
- **整改后**：
  - 统一资源解析契约 `resolve_spec_resources(spec, base_dir)`（design_tests.py ~36）：相对 material_snapshot/baseline.file 以**规格文件目录**解析。CLI（cli_rc3.py ~164）/MCP（mcp_design.py `_resource_root`，内联规格须 resource_root 或 spec_path）/Studio（studio.py 规格加载）共用。
  - 冻结实验改用相对路径 `material_snapshot="resistors.json"` + 绑定 `expected_snapshot_sha256=2851957c3fca1c1a…`（快照复制到规格目录）。
  - 快照内部哈希与外部预期哈希分别校验（load_snapshot）。
- **跨目录 wheel 重放实证**（crossdir-wheel/crossdir-replay.json）：全新 wheel 安装于 site-packages（非 editable），独立目录「中文 空格 独立目录」，从 **C:\ cwd** 运行：
  A=FAIL / B=FAIL / C=FAIL（T007 采购 FAIL）/ **D=PASS 7/7** / control=FAIL，**ALL_MATCH=True**。评委克隆无需手改绝对路径。
- 回归（test_p0_regressions.py P03）：相对解析/中文空格路径/缺文件/错误绑定/内部篡改/正确绑定。

## 新增回归与完整回归
- 新增：test_electrical_value.py **13** + test_p0_regressions.py **8** = **21** 项。
- 完整：`verify --integration` **537 discovered / 536 passed / 0 failed / 0 errors / 1 平台 skip**（原 516 项无回归 + 21 新增；官方校验器 3 项 PASS）。
- 未扩大 SKIP、未放宽预期；原始历史证据与整改前反例保留（before/）。

## 三问题状态
| 问题 | 状态 |
|---|---|
| P0-1 电气量纲错误 PASS | **PASS**（10kF→FAIL dimension_mismatch） |
| P0-2 电容绝对容差错误 PASS | **PASS**（100pF≠470pF Decimal 精确） |
| P0-3 物料快照跨机器复现 | **PASS**（wheel 仓外异 cwd 中文空格重放 ALL_MATCH=True） |
