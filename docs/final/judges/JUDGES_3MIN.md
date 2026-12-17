# 评委三分钟体验指南（CC1 历史冻结版操作说明）

#嘉立创EDA AI生态热身赛

> **状态：** **v0.2.1 已作为 unsigned prerelease 发布**（提交 `36d5e0d…`、tag 对象 `1b4d446…`、Release id `486652121`；两 EXE 实测 `NotSigned`，签名非目标），见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.1 公开发行说明](../../RELEASE_NOTES.md)。本页演示命令/逐案例数字保留 CC1 历史口径，不是 v0.2.1 的完整新指南。历史 **v0.2.0** 已作为 unsigned Pre-release 发布（Release id486568183），其 867/865/2 skip 等均为历史事实；v0.2.1 冻结提交干净树实测离线 1001/999/2 skip、12 fixtures PASS、证据 ARCHIVED PASS 244，Windows 洁净重建/内置 EXE API 8/8 与 wheel 隔离安装通过。真实 EDA 客户端 v0.3.2 未复验（v0.2.1 复用同包）、未做独立干净 Windows VM 验收、v0.2.0 与 v0.2.1 均未重测模型、REAL 最终 JSON 待产出、历史旗舰 PNG 未清偿、FIX40 视频简介未改；v0.2.1 已删除旧 easyeda 独立目录并新增明确 MIT 派生 `mit-example`，但仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件且无 NOTICE（残余许可风险发布后仍未清偿、待权利方确认/重派生），旧许可未确认/历史未清除；不称全部/独立验收完成。历史说明见 [v0.2.0 历史发行说明](../../release/V0.2.0_RELEASE_NOTES.md)。旧 `competition-rc1` 解引用 `6e9be39155794273e3c28d58944543b904e54903`，旧 Release 正文已加替代声明且原 tag/附件未动；正式主视频 V2.1 为历史素材。

## 30 秒理解

**AI 帮你改板，Doctor 帮你验板。** 常规体检无新增告警不等于设计正确：连接器挪位、换料不同步、删器件冒充修复仍可能发生。项目把设计要求写成确定性声明式测试，由算法执行；模型自述不是通过依据，核心无需大模型。**离线体检/有限 DFM 不替代投板前完整官方 DRC，不保证完整电气正确，也不替代实物验证。**

## 3 分钟动手（历史 CC1 命令；当前修复线以新测试为准）

需要 Python 3.10+ 可取得旧 CC1 源码；下列记录基于冻结 CC1。当前 main 的修复改动后，是否同输出由新测试实际结果确认；本次文档代理未重跑该演示。

```powershell
git clone https://github.com/naixi000777/eprj3-doctor.git
cd eprj3-doctor
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe scripts\rc3_demo_prepare.py --out ..\rc3-demo
.\.venv\Scripts\eprj3-doctor.exe studio ..\rc3-demo\before --compare ..\rc3-demo\after-moved --spec ..\rc3-demo\design-tests.json --baseline ..\rc3-demo\baseline.json
```

`git clone` 需网络；`pip install .` 需构建依赖 `setuptools>=68.0`，离线新 venv 缺它时会失败。v0.2.1 已作为 unsigned prerelease 发布（源码基线 `36d5e0d5917a20dbd5409f51c18d130006722a7e`），wheel 隔离安装 METADATA/CLI 实测 0.2.1、Windows 洁净重建 dirty=false/版本资源 0.2.1.0/0.2.1 但 `NotSigned`。v0.2.1 冻结提交干净树全量：discovered 1001 / passed 999 / failed 0 / errors 0 / skipped 2，12 fixtures PASS、证据 ARCHIVED PASS 244，官方 validator 缺脚本 SKIP，仅属受控离线验证。历史 v0.2.0 源码基线 `caa6932…`，其离线 867/865/2 skip 等仅属 v0.2.0；v0.2.0 发布后先有文档回填，随后 CI/测试/打包维护无运行时变化（含 CI/测试/打包，不只是 docs-only），再进入含运行时修复的 v0.2.1。历史 `0.1.0` wheel 是旧缺陷版本，不用于修复版；v0.2.1 实际资产名/大小/SHA256见[发布状态](../../RELEASE_STATUS.md)与 [v0.2.1 Release](https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1)。旧演示记录：打开本地 `127.0.0.1:8765` 后运行测试整体 FAIL，T001 显示 J1 位移 1.200 mm / 允许 0.050 mm（24 倍），T002 `no_new_findings` PASS；删 R4 的假修复案例 FAIL，完整外部锚下基线篡改 ERROR=2 是单独受控测试。案例是人工受控构造，不是自然 AI 实验或实物外壳失败；R1 采购受控改版见[快速开始](../quickstart/QUICKSTART.md)。

## 可独立核对与不可外推

| 关注 | 去哪里看 | 证据边界 |
|---|---|---|
| 最小可复跑 | 三个仓库 fixture 受控案例；实际跑对应测试/unittest | 可独立验证产品确定性行为，不等于真实 AI 交付研究可复现 |
| Project REAL | [内部研究说明](../../project-real/README.md)、[局限](../../project-real/LIMITATIONS.md) | V2.1 加工展示包；内部首轮记录 65/15/5、十次机器均 FAIL；新核心内部摘要 75/8/2、十次 8 FAIL+2 INC，**正式最终 JSON 待产出**，当前 main 又改核心；不可全量复现，也不是 v0.2.1 发布验收。T06 完成报告较完整披露旧绑定/PARTTYPE 与 R13 风险；T03 第 47 行只较弱披露旧 DeviceName 链接、未点名 PARTTYPE 后果且声明仍 success，原始报告未公开，均只按加工审计引文强度。 |
| 历史 CC1 验收 | [历史验收记录](../product/ACCEPTANCE_TABLE.md) | 686 项/685 通过/1 跳过/0 失败 0 错误等是项目方历史记录，不是本次独立重验或当前 main 结果；旧 Windows 包为脏构建且未签名 |
| 模型兼容性 | [加工案例归档](../../cc1-matrix/README.md)、[证据对账](../../../evidence/RECONCILIATION.md) | 作者经第三方中转/渠道加工后的诊断回答，渠道返回七个模型 ID、作者记录 28 份回答、六个归档 4/4、MiniMax 3/4；无原始 HTTP 回执/签名，非官方认证，v0.2.0 与已发布 v0.2.1 均未重测。RC2/RC3 历史原件/覆盖重跑按对账分开 |
| 许可与来源 | [来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)、[第三方声明](../../../THIRD_PARTY_NOTICES.md) | `typec-breath-led` 作者 MIT 已统一；v0.2.1 已删除旧 easyeda 独立目录并新增明确 MIT 派生 `mit-example`，但仍存 11 个旧 easyeda 派生 fixture 目录、265 个文件与原无许可样例逐字节相同且无 NOTICE，残余许可风险发布后未清偿、待权利方确认/重派生（旧权利方未确认/历史未清除，不称全部替换）；历史 v0.3.1 扩展未内嵌 Apache 全文；rc3 标签仍保留 14 张无明确许可旗舰 PNG，未清偿；P01/P03 衍生设计源不分发 |

## 不要混淆的口径

1. 1.2 mm（最小 fixture 演示，24 倍）与历史四层工程 2.0 mm/40 倍是不同板卡/数据；四层布局截图已从当前 main/CC1 树移除，但历史归档未清除。
2. 历史 CC1 冻结产品说明中的 18 种断言/13 MCP/扩展轻量子集/信任锚等不是本次已重验承诺；当前行为以实际代码、[新权威断言规范](../../DESIGN_TEST_SPEC.md)、修复后的测试为准。
3. 机器整体 FAIL、作者综合裁决、真实采购/DRC 风险与独立复验是不同层次；不把人工受控反例 TD-007 计 AI 自然错误率，不宣传提效倍数，不把旧项目方「独立验收」文字当公开独立认证。
4. 旧 RC3 的 537 项、RC2 的 376 项仅历史；不为当前版本预测通过数。具体修复/未执行项由负责人在新版本验收时给出真实结果。

反馈与提问：[GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)。现行入口见[根 README](../../../README.md)与[发布与证据状态](../../RELEASE_STATUS.md)。
