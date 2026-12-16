# eprj3-doctor 合规自查与活动提交材料

> 同步时点：2026-12-16 交付阶段（RC1 冻结后）。技术基线 tag `rc1=0aef1b5`（产品源码冻结，`git diff rc1..HEAD -- src/` 为空）；冻结后提交仅证据/文档/核验锚点（见 `git log rc1..HEAD`，不以移动 HEAD 为锚）。
> 评委入口：`docs/JUDGES_GUIDE.md`；表单填写稿：`docs/SUBMISSION_FORM_DRAFT.md`；录屏清单：`docs/VIDEO_RECORDING_CHECKLIST.md`；首帖稿：`docs/COMMUNITY_FIRST_POST_FINAL.md`。

## 一、合规清单全面自查

| 序号 | 检查项 | 结论 | 实证依据 |
| --- | --- | --- | --- |
| 1 | 原创性 | 通过 | 解析器、最终一致性引擎、单位换算、11 项体检规则、报告器、CLI、MCP 服务器与语义验收器全部独立编写，未抄袭参考仓库代码（`easyeda-pro-eprj3-format` 仅作只读格式参考） |
| 2 | 新立项项目 | 通过 | 仓库于 2026-12-04 阶段 0 全新创建，首个 root commit 为 `18b290b` |
| 3 | 真实接入嘉立创 EDA 生态 | 通过 | 真实离线解析 `.eprj3` / `.esch2` / `.epcb2` / `.epan2`；`lceda-pro` 4.1.123 CLI 九项指标交叉验证 + round-trip + 官方 DRC 12 案对象级对照 + 官方对象 API 写入可行性（`docs/EDA_CROSSCHECK.md` §1-15）；接入官方 `validate-source.js`（固定 commit dd668f5b） |
| 4 | GitHub 公开仓库 | 通过 | `https://github.com/naixi000777/eprj3-doctor`（public；tag rc1 可见） |
| 5 | 中文 README | 通过 | 完整中文说明：30 秒上手、11 项规则适用范围、12 案例预期结果、MCP/评委入口、社区反馈入口、DRC 统一口径与冻结声明 |
| 6 | 目标验收表 | 通过 | `ACCEPTANCE.md` 27 项验收标准逐项附测试/命令/证据；机器可读 `docs/acceptance-manifest.json` 全证据可解析 |
| 7 | 至少 3 个可运行测试案例 | 通过 | 12 个可运行 fixture（good-board / floating-net / dup-refdes / silk-over-pad / sch-pcb-mismatch / no-outline / client-native-minimal / multiboard-scope / nc-minimal / dfm-clearance / dfm-annular / dfm-testpoint），均含输入工程、`expected.json`（对象级断言）与 `run.py`；本地与 CI 全量 **376 项测试（375 过 + 1 平台 skip）** |
| 8 | 演示视频要求 | ⏸ 搁置（本人决策 2026-12-16） | 视频需本人录制真实操作画面；逐段清单已备 `docs/VIDEO_RECORDING_CHECKLIST.md`（PASS/FAIL/INCONCLUSIVE 三结果对照）；录制后补链接进 README 与表单 |
| 9 | 连续 Commit 记录 | 通过 | 2026-12-04 阶段 0→4 连续提交；2026-12-16 多轮真实迭代（编码修复/规则/MCP/语义保护/DRC/矩阵/交付材料）至 `6669b1f`；冻结后仅证据/文档变更，无突击上传 |
| 10 | 话题保留 | 通过 | `README.md` 顶部完整保留 `#嘉立创EDA AI生态热身赛` |
| 11 | 开源许可 | 通过 | 根目录 `LICENSE` 标准 MIT；第三方工程不 vendor（许可证不兼容），来源/revision/sha256 见 `docs/real-projects-manifest.json` |
| 12 | 仅报一个赛道 | 通过 | 仅申报「工具生态赛道」；官网报名✅已完成（2026-12-16 本人确认） |
| 13 | 不属于 6 条不予立项情形 | 通过 | 非空壳/纯文档/套壳；不依赖破解/越权；无抄袭；可离线独立运行并通过 CI |
| 14 | AI 生态接入（加分项） | 已实现 | MCP stdio **6 工具**只读契约（check/parse/validate/list_rules/suggest_fixes/verify_fix）；`docs/MCP.md`、`docs/agent-integration.md` |
| 15 | 模型接入与兼容性（加分项） | 已实测 **6 家厂商 / 7 模型 / 26 组** | 冻结同版本重跑；24 共同基准 + 2 额外；逐 fixture prompt SHA 跨厂商一致；通道披露：第三方代理 uuapi 18 / 本机 agy CLI 4 / 本地反代 4 / 官方直连 0；`docs/AI_COMPAT_MATRIX.md` + `docs/compat-manifest.json`；零密钥入档 |
| 16 | 可运行性实证 | 通过 | 净室克隆+独立 venv 两轮（88c55b8 / rc1）+ 官方 MCP Inspector 2.13.0 协议级实测；`docs/VERIFICATION.md`、`docs/verify-evidence/`、`docs/SUBMISSION_REHEARSAL.md` |
| 17 | 修复独立验收（核心创新） | 已实现 | Verified Fix 语义 Diff：删器件/关规则/换配置/改网络→FAIL；未验证电气变化→INCONCLUSIVE；`docs/VERIFIED_FIX.md` + 8 用例 |
| 18 | 官方 API 修复闭环 | 已实现 | apply-fix 官方对象 API 后端（onlyXYChanged 读回校验）+ 副本/强制备份 + 坐标漂移防护；闭环演示 PASS 归档 `docs/closed-loop/` |
| 19 | 官方 DRC 交叉校准 | 已实现 | 12 案 = 9 支持范围内二分类（5 检出 + 4 排除）+ 1 边界 + 2 范围外；**不宣传普遍准确率 100%**；`docs/DRC_CROSSCHECK_EXTENDED.md` + 原始归档 |
| 20 | 覆盖率自证与隐私 | 已实现 | coverage 三态（FULL/PARTIAL/MINIMAL）+ 有效配置 sha256 + 脱敏诊断包 `--diagnostic-bundle`（隐私断言测试）；`docs/COVERAGE.md`、`docs/KNOWN_LIMITATIONS.md` |

---

## 二、社区试用反馈记录

- 查询时间：2026-12-16（`gh issue list --repo naixi000777/eprj3-doctor --state all`；首次 2026-12-04）
- 当前状态：**暂无反馈**（Issues 为空）。首帖稿已备（`docs/COMMUNITY_FIRST_POST_FINAL.md`），⏸ 发布搁置中（本人决策）；发布后据实追加反馈与闭环案例（跟踪表 `docs/COMMUNITY_TRACKING.md`）。

---

## 三、演示视频状态（由作者本人录制）

- **状态**：⏸ 搁置（本人决策 2026-12-16）；录制时以 `docs/VIDEO_RECORDING_CHECKLIST.md` 为准（9 段：精确命令/工程/预期/字幕/镜头时间/失败恢复；主视频 3:30–4:00 + 不剪辑实录）。
- 三结果必须同屏可辨：正确修复 **PASS** / 删器件假修复 **FAIL** / 未验证变化 **INCONCLUSIVE**。
- 录后：链接补进 README 与官网表单；简介含话题标签与复现命令。

---

## 四、官方活动页提交检查清单（可直接照填；详稿见 SUBMISSION_FORM_DRAFT.md）

| 活动页提交字段 | 填写内容 |
| --- | --- |
| 项目名称 | eprj3-doctor —— 嘉立创 EDA 工程离线体检与 AI 修复独立验收工具 |
| 参赛赛道 | 工具生态赛道 |
| 话题标签 | #嘉立创EDA AI生态热身赛 |
| GitHub 公开仓库链接 | https://github.com/naixi000777/eprj3-doctor （评委入口 docs/JUDGES_GUIDE.md） |
| 开源协议 | MIT License |
| 项目简介（一句话） | 不开客户端、零第三方依赖地离线体检 .eprj3 工程，并用工程语义 Diff 独立验收 AI/人工修复——识别「告警归零但电路改坏」的假修复。 |
| 演示视频链接 | 【待本人录制后填入】 |
| 核心功能与技术栈 | Python 3.10+ 标准库：V3 日志解析+最终一致性归并+单位换算；11 规则（含窄口径 DFM，显式不覆盖声明）；MCP 六工具只读；官方对象 API 修复后端+round-trip；Verified Fix 语义验收；coverage 三态+脱敏诊断包；可选 AI 诊断层（6 厂商实测）；verify.py 三入口五桶统计；CI 固定上游+5 job 跨平台。 |
| 验收标准文本 | 见 `ACCEPTANCE.md`（27 项全部实现；全量 376 项测试 375 过 1 平台 skip；12 个可运行 fixture；本地与 GitHub Actions CI 全绿）。 |
| 社区试用与反馈情况 | README 开放试用+Issue 模板+脱敏诊断包；截至本时点 Issues 暂无反馈（首帖搁置中，发布后据实更新）。 |
| 已知限制 | 离线静态预检查不替代完整 DRC/制造商审查；E006 仅 LINE↔LINE、W004 仅同心圆孔、W005 统计建议默认关；铺铜/ARC 精确几何/槽孔/拼板/层次网络不覆盖；原理图连通性 guarded 未重建；DRC 口径 12=9(5+4)+1+2，不宣传普遍 100%。 |
| 证据链接 | docs/JUDGES_GUIDE.md · ACCEPTANCE.md · docs/acceptance-manifest.json · docs/EDA_CROSSCHECK.md · docs/DRC_CROSSCHECK_EXTENDED.md · docs/AI_COMPAT_MATRIX.md · docs/VERIFIED_FIX.md · evidence/checksums.sha256 · CI run 49748554060 |

---

## 五、冻结与版本对应（评委复现锚点）

| 类别 | 提交 | 说明 |
| --- | --- | --- |
| 产品源码冻结 | `rc1 = 0aef1b5` | `git diff rc1..HEAD -- src/` 为空 |
| 核验工具锚点 | rc1 后首个 docs commit | scripts/build_compat_manifest.py 锚点 1 行（其余核验脚本变更在 rc1 前） |
| 文档/证据 | `f2f3cda` 及后续 docs commits | 矩阵归档规范命名/恢复、manifest、checksums、交付材料、计数同步 |
| CI | run 49773145141 等（见 Actions） | ubuntu 3.10/3.11/3.12 + windows 3.11 + upstream-compatibility 全绿 |
