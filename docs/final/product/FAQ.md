# 常见问题（FAQ）

#嘉立创EDA AI生态热身赛

> 回答口径：`competition-candidate-1`（CC1）已通过独立技术验收，并作为 GitHub Pre-release **`competition-rc1`** 发布；正式主视频 V2.1 已在 B 站公开；CC1 多厂商实测为 7 家参测、6 家完整通过。未实测或未独立确认的事项不写成已验证。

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
CLI 需要 Python 3.10+（核心运行时零第三方依赖）。`git clone` 需网络；源码 `pip install .` 需要构建依赖 `setuptools>=68.0`，离线新 venv 缺少它时 `pip install --no-index .` 会失败；已有 wheel 可用 `pip install --no-index --no-deps` 离线安装。便携版免安装（自带运行时），可从 [competition-rc1 的 Windows x64 ZIP](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/EPRJ3-Doctor-Studio-Windows-x64.zip) 下载；也可按 [Windows 构建文档](../windows/BUILD.md) 本地构建。需要源码时使用 [competition-rc1 Release](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1)；[RC3 Release](https://github.com/naixi000777/eprj3-doctor/releases/tag/rc3) 仅为历史基线。

**Q8：便携版双击没反应/被 SmartScreen 拦？**
当前构建未代码签名，SmartScreen/杀软可能提示；包内附 SHA256SUMS 与可重复构建供核验。WebView2 缺失时自动回退 Edge `--app` / 默认浏览器+控制台，不阻塞使用。**干净 Windows 10/11 虚拟机实证尚未完成**；已有证据是本机 WebView2 环境和本机模拟缺失依赖环境，不能冒充干净 VM。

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
不是「全部通过」口径：RC3 `verify.py --integration` = **537 项 / 536 通过 / 1 平台跳过 / 零失败**，这是 **RC3 公开基线历史结果**。独立验收当前候选为 **686 项 / 685 通过 / 1 平台跳过 / 0 失败 / 0 错误**；缺 Node.js 时集成项记 SKIP，不混入 PASS，也不以历史数字冒充最终结果。

**Q17：多模型兼容性是最终版本的结果吗？**
是，CC1 已完成正式实测：7 家厂商参测，DeepSeek、智谱 GLM、OpenAI、Google、Anthropic、Moonshot AI 共 **6 家四任务全部通过（4/4）**；MiniMax 为 3/4，M2 把对象 ID `878b7700aa00b06f` 写成 `878b7704aa00b06f`，保留为事实失败。公开 4 份输入、28 份最终自然结束回答及离线复核脚本，见 [CC1 多厂商实测矩阵](../../cc1-matrix/README.md)。任务仅是给定体检报告的诊断与建议，不等于自动布板、通用准确率或官方认证；请求均经第三方中转，型号依据请求/响应记录，输出上限因模型而异。RC2（6 厂商/7 模型/26 组）与 RC3（3 厂商/3 模型/12 组）仍只作历史记录，不计入 CC1。

**Q18：Project REAL 里 AI 是不是完全没发现问题？**
不是。T03/T06 中 AI 均**主动披露**了旧库绑定残留（T03 原始报告第 47 行、T06 第 35–38 行）；Doctor 的价值是独立定位跨来源一致性风险并以官方回读确认，不是「AI 隐瞒」。十次严格整体验收均 FAIL、工具自身误报逐项记录、TD-007 人工反例单列——完整诚实口径见 [Project REAL](../../project-real/README.md)。

**Q19：1.2mm 和 2.0mm 两个连接器案例什么关系？**
两套独立案例，不混用：便携版内置最小演示 = case1 fixture J1 移动 **1.2mm**（容差 0.05mm，24 倍）；历史真实四层工程 prompt-badge-4layer 受控改版 = J1 移动 **2.0mm**（40 倍）。四层工程布局截图因上游许可不明确已从第二轮公开候选移除；板卡/数据不混用。

**Q20：在哪里反馈问题？**
[GitHub Issues](https://github.com/naixi000777/eprj3-doctor/issues)。附脱敏工程片段或 `check --diagnostic-bundle issue.zip`（默认去除路径/用户名/工程名/网络名/位号/型号/BOM/坐标，写包后打印清单供预览）。

**Q21：可靠性核心合入后，是不是所有漏报/错误 PASS 都修好了？**
不是，也不这样宣传。核心已合入并通过独立验收：REAL 新核心对照中**仅 1 条是真实采购漏报修复**（control-order 受控反例 PASS→FAIL），9 条 INCONCLUSIVE→PASS 属「未决转通过·证据补全」（不宣传为漏报修复），7 条真实误报消除；修复后**多数任务整体仍 FAIL/INCONCLUSIVE**（理由合理、证据正确，追求正确结论不追求全绿）。T03/T06 底层旧器件绑定风险仍保留（`device_binding_residue` FAIL）。详见[目标验收表](ACCEPTANCE_TABLE.md) B13 与 [REAL 回归对照矩阵](../../reliability/REAL_REGRESSION_MATRIX.md)。
