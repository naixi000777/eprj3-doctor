# 评委三分钟体验指南（CC1 历史冻结版操作说明）

> **当前版本入口：** 主产品已更新至 **v0.4.2**，最新说明见 [README](../../../README.md)、[ACCEPTANCE](../../../ACCEPTANCE.md) 与 [v0.4.2 发行说明](../../release/V0.4.2_RELEASE_NOTES.md)；下文保留 `v0.2.2/CC1` 历史记录。

#嘉立创EDA AI生态热身赛

> **状态：** **v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`；两 EXE 实测 NotSigned/timestamped=false，签名不作为目标/成果；回填提交 CI 由 lead 推送后核验），见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.2 公开说明](../../RELEASE_NOTES.md)。发布源干净树实际 full exit0：离线1093/1088/skip5、official-validator 3/3、合计1096/1091/5；12 fixtures PASS、证据238、provenance1116/unresolved0；独立干净克隆 offline1093/1086/skip7、official3/3、证据/provenance PASS；新专项92；Chrome 13/13+diff8/8；扩展源码未改，npm verify通过；发布源 GitHub Actions run `50111087730` 8/8 jobs成功（回填提交 CI 由 lead 推送后核验）。当前树许可台账/门禁1116扫描/unresolved=0、12 MIT approved roots、5 first-party（旧292/52不复当前树），最终发行物 provenance 全 PASS；隐私7/7撤回、238/27；旧 v0.2.1/v0.2.0 旧树残余/旧 raw/旧 tags/附件/Git历史/rc3 PNG 未撤回、不称旧历史清偿。模型全版本未重测、REAL最终JSON待产出、真实EDA客户端/干净VM/FIX40等未完成；可选 BOM 归一未实施、继续保守拆行；不称全部/独立验收完成。本页命令/逐案例数字保留 CC1 历史口径。

## 30 秒理解

**AI 帮你改板，Doctor 帮你验板。** 常规体检无新增告警不等于设计正确：连接器挪位、换料不同步、删器件冒充修复仍可能发生。项目把设计要求写成确定性声明式测试，由算法执行；模型自述不是通过依据，核心无需大模型。**离线体检/有限 DFM 不替代投板前完整官方 DRC，不保证完整电气正确，也不替代实物验证。**

## 3 分钟动手（历史 CC1 命令；当前修复线以新测试为准）

需要 Python 3.10+ 可取得旧 CC1 源码；下列记录基于冻结 CC1。当前 main 的修复改动后，是否同输出由新测试实际结果确认。

```powershell
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
```

`git clone` 需网络；`pip install .` 需构建依赖 `setuptools>=68.0`，离线新 venv 缺它时会失败。v0.2.2 已作为 unsigned prerelease 发布：静态版本0.2.2，`pyproject.toml` `readme="packaging/PYPI_README.md"` 稳定长描述；wheel隔离安装/版本/长描述、Windows洁净重建(0.2.2.0/0.2.2/NotSigned/timestamped=false、1222文件SHA256哈希/manifest通过)与发布EXE API 8/8、N-01/C-R09/低风险/隐私/provenance/packaging新增92专项、本地全量exit0(离线1093/1088/skip5、official3/3、合计1096/1091/5)、独立洁净克隆(offline1093/1086/skip7、official3/3)、发布源run `50111087730` 8/8成功均见[发布状态](../../RELEASE_STATUS.md)。历史 v0.2.1 已发布1001/999/2、v0.2.0 867/865/2等仅历史；旧v0.2.1 wheel不改内含预发布草案；旧v0.2.1树11目录/265文件等旧风险/旧tags/附件/Git历史/rc3 PNG未撤回、不称旧历史清偿。模型/REAL/真实客户端/干净VM/FIX40等边界保留；回填提交CI由lead推送后核验，不预称已绿。旧演示记录：打开本地 `127.0.0.1:8765` 后运行测试整体 FAIL，T001 显示 J1 位移 1.200 mm / 允许 0.050 mm（24 倍），T002 `no_new_findings` PASS；删 R4 的假修复案例 FAIL，完整外部锚下基线篡改 ERROR=2 是单独受控测试。案例是人工受控构造，不是自然 AI 实验或实物外壳失败；R1 采购受控改版见[快速开始](../quickstart/QUICKSTART.md)。

## 可独立核对与不可外推

| 关注 | 去哪里看 | 证据边界 |
|---|---|---|
| 最小可复跑 | 三个仓库 fixture 受控案例；实际跑对应测试/unittest | 可独立验证产品确定性行为，不等于真实 AI 交付研究可复现 |
| Project REAL | [内部研究说明](../../project-real/README.md)、[局限](../../project-real/LIMITATIONS.md) | V2.1 加工展示包；内部首轮记录 65/15/5、十次机器均 FAIL；新核心内部摘要 75/8/2、十次 8 FAIL+2 INC，**正式最终 JSON 待产出**，当前 main 又改核心；不可全量复现，也不是 v0.2.1 发布验收。T06 完成报告较完整披露旧绑定/PARTTYPE 与 R13 风险；T03 第 47 行只较弱披露旧 DeviceName 链接、未点名 PARTTYPE 后果且声明仍 success，原始报告未公开，均只按加工审计引文强度。 |
| 历史 CC1 验收 | [历史验收记录](../product/ACCEPTANCE_TABLE.md) | 686 项/685 通过/1 跳过/0 失败 0 错误等是项目方历史记录，不是本次独立重验或当前 main 结果；旧 Windows 包为脏构建且未签名 |
| 模型兼容性 | [加工案例归档](../../cc1-matrix/README.md)、[证据对账](../../../evidence/RECONCILIATION.md) | 作者经第三方中转/渠道加工后的诊断回答，渠道返回七个模型 ID、作者记录 28 份回答、六个归档 4/4、MiniMax 3/4；无原始 HTTP 回执/签名，非官方认证，v0.2.0 与已发布 v0.2.1 均未重测。RC2/RC3 历史原件/覆盖重跑按对账分开 |
| 许可与来源 | [来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)、[第三方声明](../../../THIRD_PARTY_NOTICES.md) | v0.2.2 已发布；当前树按机器台账/门禁（1116扫描/unresolved=0、12个明确MIT approved roots、5 first-party；旧292/52不复当前树），最终发行物 provenance wheel37/sdist115/source1116/eext16/Win1223/解包1223全PASS；旧v0.2.1旧派生11目录/265文件、旧raw、旧tags/附件/Git历史、rc3 14张旗舰PNG未撤回、不称旧历史清偿或法律意见；旧v0.3.1未内嵌Apache；P01/P03设计源不分发；可选BOM归一未实施。 |

## 不要混淆的口径

1. 1.2 mm（最小 fixture 演示，24 倍）与历史四层工程 2.0 mm/40 倍是不同板卡/数据；四层布局截图已从当前 main/CC1 树移除，但历史归档未清除。
2. 历史 CC1 冻结产品说明中的 18 种断言/13 MCP/扩展轻量子集/信任锚等不是本次已重验承诺；当前行为以实际代码、[新权威断言规范](../../DESIGN_TEST_SPEC.md)、修复后的测试为准。
3. 机器整体 FAIL、作者综合裁决、真实采购/DRC 风险与独立复验是不同层次；不把人工受控反例 TD-007 计 AI 自然错误率，不宣传提效倍数，不把旧项目方「独立验收」文字当公开独立认证。
4. 旧 RC3 的 537 项、RC2 的 376 项仅历史；不为当前版本预测通过数。具体修复/未执行项由负责人在新版本验收时给出真实结果。

反馈与提问：[GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)。现行入口见[根 README](../../../README.md)与[发布与证据状态](../../RELEASE_STATUS.md)。
