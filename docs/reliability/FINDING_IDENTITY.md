# finding 身份与路径归一（TD-001）

## 设计
- `finding_fid` **保持不变**（保留原始文件路径大小写）：基线快照存储 fid 并参与 semantic_sha256，
  改动会破坏现有基线哈希与独立信任锚。
- 新增**匹配键**（仅用于跨快照匹配，不入快照）：
  - `fold_fid_file_case(fid)`：仅小写 fid 中 `file|designator|pin` 的**文件路径段**；
    对象 id 形式（含 ":" 无 "|"）原样保留。**绝不整体 lower()**（位号/网名/属性有真实大小写差异）。
  - `finding_match_key(finding)` = fold(finding_fid(finding))。
  - `baseline_fid_match_keys(fids)`：归一基线 fid 集合并检测歧义——若两个基线 fid 仅文件路径大小写不同
    （Linux 大小写敏感盘可能为独立文档）→ ambiguous=True，调用方回退**精确匹配**，不合并独立文档。

## 应用点
- `design_tests._assert_no_new_findings`：基线/当前均用匹配键；ambiguous 回退精确；
  输出 fid 保留原始路径；actual 披露 matching/file_case_ambiguous。
- `fix_contract.verify_fix` / `_analyze_scope`：resolved/remaining/new 计数用匹配键。

## 向后兼容
- 旧基线（原始大小写 fid）无需重生成：匹配时归一双方文件路径段即可命中。
- 不跳过完整性校验；不重新生成旧基线；semantic_sha256 不变（独立审查核实）。

## 反例覆盖（tests/test_reliability_finding_identity.py）
仅路径大小写变化→PASS / 位号网名大小写保留 / 对象 id fid 不变 / fid 保留原始路径 /
同对象不同规则区分 / 同规则不同对象区分 / 基线大小写敏感独立文档歧义 /
真实新增错误伴随大小写变化仍 FAIL / 同数量旧消失新出现 FAIL / 文件重命名对象 id 稳定 /
歧义基线回退精确 / 依赖规则关闭 INCONCLUSIVE。
