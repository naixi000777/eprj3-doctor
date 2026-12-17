# 常见问题（FAQ）

#嘉立创EDA AI生态热身赛

> **当前口径：** 当前源码是尚未发布的 **v0.2.1 开发候选（unsigned prerelease 草案，签名不列为目标）**，尚无 v0.2.1 tag/Release/已上传附件或最终全量通过声明，见[发布与证据状态](../../RELEASE_STATUS.md)与[v0.2.1 候选草案](../../RELEASE_NOTES.md)。本 FAQ 主要保留 CC1 历史产品说明；历史 **v0.2.0** 已作为 unsigned Pre-release 发布（提交 `caa6932…`、annotated tag `v0.2.0`、Release id486568183），资产/历史验证/限制见状态页与 [v0.2.0 历史发行说明](../../release/V0.2.0_RELEASE_NOTES.md)。v0.2.0 的离线/证据预检867/865/2 skip PASS、fixtures全PASS 仅是历史；当时 Windows 两 EXE 洁净重建但 NotSigned、未做独立干净 Windows 虚拟机验收；扩展 v0.3.2 为 v0.2.0 历史附件（digest `f0fa…1c38`，历史本地重建新字节 `4c6a…d49bc` 非上传资产），真实 EDA 客户端未复验；v0.2.0 与 v0.2.1 均未重测模型、REAL 最终 JSON 待产出、历史旗舰 PNG 未清偿、FIX40 视频简介未改。v0.2.1 当前候选已删除旧 easyeda 独立目录并新增明确 MIT 派生 `mit-example`，但仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与原无许可样例逐字节相同且无 NOTICE，残余许可风险未清偿、待权利方确认/重派生；旧许可未由权利方确认/历史未清除，不称许可全部替换或清零。不称 v0.2.1 已通过全部/独立验收。模型仅作者加工诊断案例非官方认证；具体答案旧数字按历史读。

## 定位与能力

**Q1：Doctor 和嘉立创官方 DRC 是什么关系？能替代吗？**
不能替代。Doctor 是离线静态预检查 + 设计约束验收；官方 DRC 是投板前完整制造规则检查。Doctor 的 E006/W004 等是有限几何范围预检查，铺铜/ARC 精确几何/槽孔等显式不覆盖。**投板前仍须完整官方 DRC 与制造商审查。** 宣称「官方 DRC 通过」必须真实调用客户端并存证。

**Q2：需要大模型吗？AI 说改好了，Doctor 听谁的？**
核心不需要大模型，离线确定性运行。AI 可以辅助生成测试规格、解读失败，但 **PASS/FAIL 由确定性算法对真实工程数据判定，模型自述不是通过依据**。可选 AI 解读失败自动降级，不影响静态结论与退出码。

**Q3：支持哪些工程格式？**
已验证的嘉立创 EDA 专业版 **V3 文件夹工程**（`.eprj3` 索引 + sch/pcb/panel 源文件）。云端工程、2.x JSON 行格式、加密/私有化变体、其他 EDA 格式不在覆盖内。纯原理图/空工程会如实披露 coverage（MINIMAL/PARTIAL），不会假装全绿。

**Q4：「告警归零」和「验收通过」有什么区别？**
告警归零只是静态规则没报问题；验收通过要求你声明的设计约束全部满足且证据充分。删器件/关规则能让告警归零，但语义 Diff 会判 FAIL 或 INCONCLUSIVE；连接器挪 1.2mm 可能无新增告警，但位置约束 FAIL。**告警归零 ≠ 电路正确 ≠ 修复完成。**

**Q5：INCONCLUSIVE 是不是就是没问题？**
不是。INCONCLUSIVE = 数据不足/身份不确定/覆盖不足，**不得当 PASS**。聚合优先级 FAIL > ERROR > INCONCLUSIVE > PASS；strict 模式下 INCONCLUSIVE/ERROR 也返回非零退出码。按 `reason` 补齐输入（基线/规则配置/board 指定/物料快照）后重跑。

**Q6：18 种断言会不会执行任意代码？**
不会。规格是声明式 JSON，无 eval/exec，断言只能映射内置受支持操作；未支持断言不静默跳过，规格错误明确报错（退出码 2）。

## 安装与运行

**Q7：Windows 上要不要装 Python？便携版在哪下载？**
CLI 需要 Python 3.10+（核心运行时零第三方依赖）。`git clone` 需网络；源码 `pip install .` 需要构建依赖 `setuptools>=68.0`，离线新 venv 缺少它时 `pip install --no-index .` 会失败；已有 wheel 可用 `pip install --no-index --no-deps` 离线安装。**v0.2.1 尚未发布，当前没有 v0.2.1 便携版下载链接或可声称已构建的 v0.2.1 包。** 实际已发布的修复版仍是历史 v0.2.0 unsigned prerelease，可从 [v0.2.0 Windows x64 ZIP](https://github.com/naixi000777/eprj3-doctor/releases/download/v0.2.0/EPRJ3-Doctor-Studio-Windows-x64.zip) 下载并核对[状态页历史资产表](../../RELEASE_STATUS.md)；也可按 [Windows 构建文档](../windows/BUILD.md) 了解当前 v0.2.1 候选源码构建（须自行验证，文档不宣称已构建通过）。旧 [competition-rc1](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1) 与 [RC3](https://github.com/naixi000777/eprj3-doctor/releases/tag/rc3) 仅为历史基线，不推荐作为修复版。

**Q8：便携版双击没反应/被 SmartScreen 拦？**
历史 v0.2.0 构建未代码签名，SmartScreen/杀软可能提示；包内附 SHA256SUMS 与可重复构建供核验。WebView2 缺失时自动回退 Edge `--app` / 默认浏览器+控制台，不阻塞使用。**v0.2.1 目标是 unsigned prerelease、签名不是目标；尚未构建，不预称其 SmartScreen/签名实测结果。干净 Windows 10/11 虚拟机实证尚未完成**；已有证据是本机 WebView2 环境和本机模拟缺失依赖环境，不能冒充干净 VM。

**Q9：扩展导入后菜单不出现？**
重导入 `.eext` 或禁用再启用；必要时重载编辑器窗口/重启客户端让菜单重新注册。检查类菜单需 **PCB 文档激活**上下文；原理图/首页上下文只有面板/探针/关于。务必用 `npm run build` 正式包（面板已单文件内联；官方 iframe 不加载外部 `<script src>`，直接打包模板会空白）。

**Q10：扩展提示「外部交互」错误？**
基础检查**不需要**该权限（物料用包内冻结快照，不联网）。仅启用本地伴随服务才需开启「外部交互」且目标服务配 CORS；未开启时官方 API 明文始终 throw。正式扩展 v0.3.1 未内置伴随服务联动，`companion/` 仅为原型，不代表已有 Windows 便携版与扩展的完整端到端联动。

**Q11：中文/空格路径、GBK 控制台乱码？输入错误有提示吗？**
中文与空格路径已实测支持；CLI/MCP 强制 stdout/stderr UTF-8。宿主侧仍乱码时检查是否按 UTF-8 解码子进程输出。工程/路径/JSON 等**输入错误已有清晰中文提示**（「[输入错误] 原因 + 目标 + 详情 + 建议」），退出码 1、不输出体检/测试报告、不构成 PASS（不是裸 traceback，也不是假通过）。

## 数据与判定

**Q12：物料判定覆盖多少料号？其余怎么办？**
首版权威判定仅覆盖冻结快照内 3 条贴片电阻（C23186/C23189/C25804，立创商城公开页核实）。其余 C 号「待核实」（inconclusive），不猜测电气参数，不自动替换物料。**一致 ≠ 已核实。** 快照需用户/CI 提供并独立锚定哈希。

**Q13：为什么我改了基线就 ERROR？旧基线提示「迁移未决」是 bug 吗？**
改了基线就 ERROR 是信任校验在起作用：基线内容哈希与绑定 sha 对不上 → ERROR 退出码 2 阻断（strict=false 也不放行）。解析器升级会改变语义哈希，需以当前代码重生成基线并更新绑定（预期行为，不是 bug）。CI 用 `--expect-sha256` 独立保管预期摘要，防配套文件同时被换。
**v2 基线迁移未决是预期行为，不是 bug**：合入后基线升级为 v2（`full_semantic_sha256` 完整语义哈希覆盖有效采购身份）。旧基线/旧规格用于采购身份锁定时，若证据不足会明确 INCONCLUSIVE（`baseline_migration_required` / `baseline_full_anchor_required`），提示「用新版重建基线」或「规格绑定 `full_sha256`（CLI `--expect-full-sha256` / CI 独立持有）」——这是防合法基线替换的保护，不是故障。

![v2 基线迁移未决：INCONCL. + baseline_full_anchor_required](../assets/candidate-trust-pending.png)

*公开发行候选实拍：迁移未决横幅与 `baseline_full_anchor_required` 提示。*

**Q14：多板工程同名器件（两块板都有 R1）怎么办？**
指定 `target.board` 隔离；同名歧义未指定时保守 INCONCLUSIVE，提示指定板。扩展侧定位已做跨板回读核验（v0.3.1：身份不符/选中集不含目标均不显示定位成功）。

**Q15：Doctor 会改我的工程吗？上传吗？**
不会。核心全部只读；`apply-fix` 仅 safe 动作且只写副本/强制备份；Studio 仅绑定 127.0.0.1，不上传工程；扩展定位仅视图操作（选择/缩放/临时标记），不写工程。API Key 仅环境变量，源码与证据零密钥。

## 证据与参赛

**Q16：537 项测试（RC3 历史口径）是全部通过吗？**
不是「全部通过」口径：RC3 旧记录 537/536/1 skip、CC1 历史项目方记录 686/685/1 skip 都只属历史，不能代替 v0.2.0 或 v0.2.1 结果。v0.2.0 最终预提交 `scripts/verify.py --all` 历史离线段记录 discovered 867 / passed 865 / failed 0 / errors 0 / inconclusive 0 / skipped 2（symlink），Offline PASS；fixtures全PASS、证据段PASS（归档），仅是历史 v0.2.0 发布前本地预检，官方 validator 缺脚本 SKIP、live EDA/模型未跑，不等同全部/独立验收完成。**v0.2.1 的最终全量数待冻结后实测回填，不沿用本数、不预称通过**；真实客户端、干净VM、模型重测、REAL最终JSON等限制见状态页。

**Q17：多模型兼容性是最终版本的结果吗？**
不是 v0.2.0 或 v0.2.1 候选的认证结果。CC1 发行后补充的是作者经第三方中转/渠道调用后整理的加工诊断案例：4 份固定输入、渠道返回七个模型 ID、28 份回答；作者记录 27 份符合其判据、六个模型 ID 归档判定 4/4、MiniMax 归档 3/4（M2 将输入 C3 的对象 ID `878b7700aa00b06f` 写成 `878b7704aa00b06f`，此差异可由机械探针复核）。公开包没有原始 HTTP 请求/响应、完整回执或上游身份认证；**不等同任何厂商官方认证，不说明通用准确率、自动布板能力或修复版本兼容**；输出上限有差异、记录时间晚于旧 Release。v0.2.0 与 v0.2.1 开发/候选均未重测模型。本地 [verify.py](../../cc1-matrix/verify.py) 只核归档哈希/字面输入与标签一致性/有限 ID 探针并标明自报局限。RC2/RC3 历史记录按[证据对账](../../../evidence/RECONCILIATION.md)分开，不冒作当前结论。

**Q18：Project REAL 里 AI 是不是完全没发现问题？**
不能简单概括为「均充分披露」或「均未发现」。V2.1 加工审计称 T06 完成报告第 35–38 行较完整准确披露旧器件绑定、PARTTYPE 与 R13 共享风险；T03 第 47 行披露旧 DeviceName 链接残留，但**未显式点名 Protel2 PARTTYPE 后果、完成声明仍标 success**，披露较弱；原始 final-report/workspaces 未公开，只能核加工引文，不断言隐瞒。Project REAL 是内部研究展示，不能全量复现；冻结 RC3 十次机器内部记录均 FAIL、作者工具误报与 TD-007 受控反例单列；内部新核心摘要 75/8/2 正式最终 JSON 待产出，且当前 main 核心之后又改，不称最终独立验收，也不是 v0.2.1 候选验收。见 [Project REAL](../../project-real/README.md) 与[当前状态](../../RELEASE_STATUS.md)。

**Q19：1.2mm 和 2.0mm 两个连接器案例什么关系？**
两套独立案例，不混用：最小演示 = case1 fixture J1 移动 **1.2mm**（容差 0.05mm，24 倍）；历史四层工程 prompt-badge-4layer 受控改版 = J1 移动 **2.0mm**（40 倍）。四层布局图当前 main/CC1 树已移除，但 rc3 标签及历史归档仍有许可未明确的图，未清偿/未撤回旧 Release；板卡/数据不混用。

**Q20：在哪里反馈问题？**
[GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)。附脱敏工程片段或 `check --diagnostic-bundle issue.zip`（默认去除路径/用户名/工程名/网络名/位号/型号/BOM/坐标，写包后打印清单供预览）。

**Q21：可靠性核心合入后，是不是所有漏报/错误 PASS 都修好了？**
不是，也不这样宣传。作者内部对照记录称仅 1 条已确认采购漏报修复是受控反例 control-order（不计自然 AI），其余变化被作者解释为误报消除、证据补全或保守未决，多数任务整体仍 FAIL/INCONCLUSIVE。这些新核心数字来自内部 summary，**正式最终 JSON 待产出**，不是公开独立验收，当前 main 又改核心；T03/T06 底层绑定仍是真实风险。详见[内部研究对照](../evidence/RELIABILITY_COMPARISON.md)及[当前状态](../../RELEASE_STATUS.md)，不标「已最终独立验收」。
