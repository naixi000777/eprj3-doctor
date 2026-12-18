<!--
发布元数据（不进入正文；发布时从“正文开始”标记之后复制）

推荐标题：把“别动 J1”写成测试：EPRJ3 Doctor 的改版验收实践
备选标题（均按平台前端 4–40 字符校验）：
1. AI 改完板，除了 DRC，还该验收什么？
2. 没新增 error，J1 却偏了 0.127 mm：给改版做一次确定性回归
3. 从体检到改版回归：把硬件设计意图变成可执行测试
4. EPRJ3 Doctor：用基线和设计测试守住 PCB 改版意图

建议分类：技术干货（备选：使用技巧；以登录后实际可选分类为准）
建议简介（91 字符，平台简介上限 100）：
AI 改完板，告警没新增就代表验收通过吗？EPRJ3 Doctor 把连接器位置、封装等设计意图写成可执行测试，用基线回归给出可复核的 PASS/FAIL/INCONCLUSIVE。

封面已就绪（原创排版，不含官方 Logo）：
- oshwhub_cover.png（1150×800，PNG RGB，343139 字节）
- oshwhub_cover.jpg（1150×800，JPEG RGB，238022 字节）
均严格 23:16、小于 1 MiB。正文实跑数据来自隔离公开测试样例副本的受控位移，
仅用于解释 v0.3.1 的已有确定性回归功能，不是官方认证、官方 DRC 或真实 AI 改板记录。
-->

<!-- 正文开始 -->

# 把“别动 J1”写成测试：EPRJ3 Doctor 的改版验收实践

## 没新增报错，为什么还不宜直接收货？

“AI 改完了，重新检查也没新增报错。”这句话能说明检查范围内没有新冒出的同类问题，却没有回答工程师真正关心的事：我要求保留的连接器位置、封装和原有行为，是否还在？

改版中有许多意图难以由单条 DRC 规则完整表达：Type-C 口要对准外壳开孔，功率件不应顺手换封装，这次只改电源、不许删“碍事”的器件，也不应靠关闭规则让告警消失。更稳妥的做法，是把“这次必须满足什么”写成可执行测试，冻结认可状态为基线，改版后由确定性程序再验一次。AI 可以帮忙解释和修改，但它的自述不充当验收结论。

## 从体检到基线回归

EPRJ3 Doctor 是面向嘉立创 EDA 专业版 `.eprj3` 文件夹工程的第三方 MIT 开源工具，当前主产品 v0.3.1 为未签名预发行。它不只做一次离线体检，而是把设计意图写成 JSON 设计测试：`baseline create` 冻结基线，`spec init` 生成或编辑约束，改版后用 `test` 或 `regression` 重跑。结果分为 `PASS`、`FAIL`、`INCONCLUSIVE` 等，并给出断言、位号、坐标或文件定位；输入或覆盖不足时不会冒充通过。核心检查离线、无需模型 API Key，也不修改被检查工程。

## 实跑：其他三项仍通过，J1 的位移被单独拦住

在 Windows、Python 3.11.9 上，用公开仓库主分支快照 `78a2f7f` 的 CLI（版本字符串 `0.3.1`）实跑。安装要求 Python 3.10+，在克隆出的仓库根目录执行：

```powershell
git clone --depth 1 https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
# Windows PowerShell：. .\.venv\Scripts\Activate.ps1
# macOS / Linux：source .venv/bin/activate
python -m pip install .
```

把公开测试样例复制到隔离目录，生成基线和针对 J1 的四条测试：

```text
mkdir work
python -c "import shutil; shutil.copytree('tests/fixtures/typec-breath-led', 'work/board-before')"
eprj3-doctor baseline create ./work/board-before -o ./work/baseline.json
eprj3-doctor spec init ./work/board-before -o ./work/design-tests.json --designator J1 --lock position --lock footprint --lock no_delete --baseline ./work/baseline.json
eprj3-doctor spec validate ./work/design-tests.json
eprj3-doctor test ./work/board-before --spec ./work/design-tests.json --baseline ./work/baseline.json
```

生成的约束是：J1 位置不变、J1 封装不变、不允许非预期删除器件、禁止新增 error；位置演示容差为 0.05 mm，实际项目应按结构公差设定。未改动的样例实跑为 `PASS`：通过 4、失败 0、未知 0、错误 0，退出码 0。

再从 `work/board-before` 复制出 `work/board-after`，只在副本中做受控改动：用脚本把 J1 的 X 坐标增加 5 个工程文件单位，工具报告位移 0.127 mm；规格和基线保持原样。现实中相当于在 EDA 副本里移动连接器后另存。然后运行：

```text
eprj3-doctor regression ./work/board-before ./work/board-after --spec ./work/design-tests.json --baseline ./work/baseline.json
```

实际终端输出：

```text
设计测试验收: FAIL  (退出码 1)
  通过 3 / 失败 1 / 未知 0 / 错误 0 / 跳过 0  (共 4)
  ✘ [FAIL] T001 position_unchanged 目标=J1 原因=position_out_of_tolerance
      实际: {"displacement_mm": 0.127, "dx_mm": 0.127, "dy_mm": 0.0, "x_mm": 5.715, "y_mm": 6.096}
      建议: 恢复连接器原始位置（位移 0.127mm 超过容差 0.050mm）
  ✔ [PASS] T002 footprint_unchanged 目标=J1 原因=footprint_unchanged
  ✔ [PASS] T003 no_unexpected_deletions 目标=* 原因=no_unexpected_deletions
  ✔ [PASS] T004 no_new_findings 目标=* 原因=no_new_findings
```

这就是具体反例：**T004“禁止新增 error”仍然 PASS，但 J1 已经偏了 0.127 mm，基线回归把这条被破坏的设计意图单独判为 FAIL。** 没有新增报错，不等于关键位置没动。以上是公开测试样例副本上的受控演示，不是 AI 修改真实板的结果，也不可外推为所有工程都会得到同一结果。

## 真实官方 CLI 改板：Doctor 抓住回归，修复后才导出

为验证不是只会在离线样例里工作，我们在官方嘉立创 EDA 专业版 CLI `4.1.123.e61f456f`（`HALF_OFFLINE`）上，对 MIT 公开功能示例板 `agent-eda-flow/case2 fixed_board` 的独立副本实际操作位号丝印。编辑由 AI 代理经官方 API 完成，Doctor 是独立只读门禁：

| 阶段 | 官方 API 的真实动作 | Doctor 0.3.1 严格检查 |
|---|---|---|
| 原始副本 | — | exit 1；12 条 W001，丝印位号压焊盘 |
| AI 清理 | 逐个移动 12 个位号丝印，保存并核对落盘 | **exit 0**；0 finding，`FULL` |
| 受控回归 | 官方 API 刻意把 R1 位号移回焊盘中心 | **exit 1**；1 条 W001，定位“丝印 R1 压到焊盘 R1:1” |
| 修复与导出 | R1 移回清晰位置，重开从磁盘读回，再调用官方制造 getter | **exit 0**；0 finding，`FULL`，随后导出成功 |

修复后官方导出 Gerber ZIP（20,559 字节，12 个制造层文件、2 个钻孔文件）、BOM XLSX 与贴片坐标 XLSX；逐个验证了 ZIP CRC、实际层内容与工作表中的位号。要特别说明：第二次移动 R1 是**为验证回归门禁而刻意做的可逆故障注入**，不是正常迭代事故；它证明“官方 API 说保存成功”“规则曾通过”之后，改坏仍会被独立抓到。EMC 示例的 BOM 字段稀疏，导出成功不等于可采购或可直接量产。原始回执、代码、边界与复现脚本在仓库 `docs/OFFICIAL_CLI_LOOP.md`。

## 适用边界与试用邀请

Doctor 是独立开源项目，不代表嘉立创官方产品、联合研发或认证；扩展 v0.3.3 与主产品 v0.3.1 是不同版本线，证据不混用。它做有限规则与设计约束的确定性验收，不替代官方完整 DRC/DFM、电气验证、仿真或投板签核。

仓库与演示：<https://github.com/naixi000777/eprj3-doctor> · [完整项目使用指南](https://www.bilibili.com/video/BV1qMUvzeEma/) · [kimi-r05 实测证据短片](https://www.bilibili.com/video/BV1BMUvzeEus/)。如果你有专业版工程，建议先复制副本，从 README 的公开案例或上面的 `spec init` 开始。欢迎按仓库 issue 模板反馈真实兼容性与验收体验：误报／漏报请附版本、规则编号、期望行为和脱敏输出；适合进一步测试的开源工程可按“开源工程兼容性测试申请”提交。请勿上传不便公开的完整原理图、BOM 或私密工程。

本项目参加嘉立创 EDA AI 生态热身赛工具生态赛道。**#嘉立创EDA AI生态热身赛**

<!-- 正文结束 -->
