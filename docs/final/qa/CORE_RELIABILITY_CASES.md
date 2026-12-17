# 核心可信度用例清单（发布前内部质量门历史记录）

> **归档说明：** 本页记录可靠性核心合入前的门禁计划与反例清单，属于历史工程记录；后续核心已通过独立验收并合入 CC1。当前状态见[目标验收表](../product/ACCEPTANCE_TABLE.md)。

> 门禁：`<LAB_DIR>/integration/CORE_GATE.json`。未开（WAITING_INDEPENDENT_ACCEPTANCE）期间
> **本清单只是计划与用例；不执行、不重写可靠性实现、不合入**。开启后以批准快照在隔离目录
> 用安装态 wheel 执行，与独立技术复验证据逐项核对。
> 反例资产：`<ACCEPTANCE_DIR>/Reliability*`（只读复制到隔离目录后方可测试）与
> 整合工作树 `tests/fixtures/multiboard-scope`（只读）。

## 用例表

| # | 用例 | 资产/命令（门禁开后，用批准 wheel 新环境） | 预期（正确可解释，非全 PASS） |
|---|---|---|---|
| CR-01 | 采购实际错误不得 PASS（conflict 方向） | `eprj3-doctor test conflict/delivery --spec purchase.json --strict -f json` | 独立 ATTR 与 COMPONENT.attrs 冲突、官方 BOM 取独立来源：已证实的真实采购不一致必须 FAIL；保留冲突来源/绑定值/证据 |
| CR-02 | 采购反向不得冒充官方（inverse 方向） | `... test inverse/delivery --spec purchase.json --strict` | 不得把另一来源冒充官方导出；可独立冲突提示，证据不足时 INCONCLUSIVE；两方向都测，保留正常控制 |
| CR-03 | 原理图/PCB 冲突不得 PASS | conflict/inverse + 组件审查/CLI/MCP 同步检查 | 跨端冲突不得静默 PASS；三端输出口径一致 |
| CR-04 | 显式清空不得跨端补值 | `... test emptySP/delivery --spec sp-only-spec.json --strict`（另 emptyMP/emptyVal/nullSP） | 官方 PCB BOM 真实为空的字段不得被原理图填回；区分显式清空/来源缺失/合法继承 |
| CR-05 | 固定绑定残留保留 | 旧绑定（device_binding_residue） | 旧绑定残留必须被拦截，不得因新逻辑放行 |
| CR-06 | 锁定采购号捕获真实 BOM 变化 | `... test control-order/delivery --spec lock-spec.json --strict`（基线由 R06-T06B/delivery 生成） | 仅锁 R12 supplier_part、实际采购号变化：必须 FAIL（语义投影需覆盖该字段）；补测型号/标称值/明确清空 |
| CR-07 | 旧基线迁移边界 | 旧格式基线 + 新字段断言 | 旧基线缺字段→INCONCLUSIVE 并提示迁移；不得让旧哈希替新字段背书；保留旧格式校验与独立外部锚 |
| CR-08 | 真实删除不得 PASS / 不存在目标不得 PASS | `... regression tests/fixtures/multiboard-scope/project multi-drop --spec semantic-strict.json -f json` 与 `--spec object_id-strict.json` | 两板共用图元 ID；仅删 PCB2 R6：no_unexpected_deletions 与 PCB2 R6 component_exists 不得同时 PASS；板/文档限定身份+一对一消费；对照不删件/仅重编号/真实删件/删后保留另一板同 ID |
| CR-09 | 指定不存在板不得回退全局 | `... test R06-T06B/delivery --spec wrong-board-spec.json --strict` | R12 指定 DOES_NOT_EXIST：断言不得全 PASS；明确无此板/器件→非通过，无法可靠关联→INCONCLUSIVE |
| CR-10 | 规则禁用不能假修复 / 缺证据不得错误 PASS | 禁用规则后复跑 + 缺证据场景 | 禁用规则不得把 FAIL 洗成 PASS（coverage/disabled 必须可见）；缺证据→INCONCLUSIVE |
| CR-11 | 基线篡改不得 PASS（信任锚） | swap/rehash/downgrade/删摘要/重算摘要 + `--expect-full-sha256` 外部锚 | 替换合法基线/降级 schema/篡改后重算哈希均被阻断（ERROR，baseline_integrity_blocked）；正常绑定 PASS |
| CR-12 | 跨板同 ID 与重复位号 | multiboard-scope + dup-refdes fixture | 板/文档限定唯一身份；重复位号按对象级断言精确命中 |

## 数据诚实边界（独立技术复验已裁定，回归必须遵守）

- 状态变化中仅少数行 PASS→FAIL；**不得宣传"十个真实漏报已修复"**。
- T05 的未配对错误（U8 未分配网络焊盘 + 单端网络 + E004）需分别核实对象/网络/几何，否则标未核实；保守失败保留。
- 人工构造反例不纳入十次自然实验统计；新核心首轮 85→75P/8F/2I、十次严格整体 8 FAIL/2 INCONCLUSIVE 为独立复验事实。
- 官方格式工具对实际交付 PCB 有 error/warning：不得称"单文件校验零错误"。
- 交付需完整源码快照（含新增模块与测试文件）在冻结基线新目录还原核验；不得靠现有工作树补未跟踪文件掩盖。

## 执行前置（门禁开启后）

1. 用户正式转交独立技术复验通过结论 + 具体可合入版本/快照/指纹（CORE_GATE.json → APPROVED/APPROVED_FOR_INTEGRATION）；
2. 项目负责人主持逐文件复核合入（共享层冲突仲裁）；
3. 本门 `--phase final-candidate` 裁决；real 组用例在隔离目录用批准 wheel 执行，结果存 `<LAB_DIR>/test-results/qa/`。

## 格式干净最小 fixture（批准快照核验项）

- 现有 fixture **非官方格式零错误**（实测 good-board validate=45 error/7 warning）；不得宣称"单文件校验零错误"。
- 独立技术复验已要求可靠性专项"另补格式干净的最小 fixture，不抹去真实回执"。
- **本轮不自行构造**；合入时核查批准快照是否包含：缺失则列为合入后补齐（项目负责人协调，属允许修复的"缺失资源"）。
  本门 I3 仅断言无副作用+退出码↔ok 语义一致。
