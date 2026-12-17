# 评委快速阅读入口（JUDGES_GUIDE，RC2 历史版本）

> **历史版本（RC2）｜不作为当前评审指南。** 本页保留的是 RC2 历史口径：373 项离线核验、376 项测试、六厂商 7 模型 26 组与当时的 MCP 工具数，均不代表 CC1，只供追溯。
>
> **现行入口：** 发布/证据口径以[发布与证据状态](RELEASE_STATUS.md)与[根 README](../README.md)为准。**v0.2.2 已作为 unsigned prerelease 公开发行**（最终发布源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`；两 EXE 实测 NotSigned/timestamped=false，签名不作为目标/成果；回填提交 CI 由 lead 推送后核验，不预称已绿），现行状态见[发布与证据状态](RELEASE_STATUS.md)与 [v0.2.2 公开说明](RELEASE_NOTES.md)。发布源 `c27e1f0…` 本地全量 exit0（离线1093/1088/skip5、official3/3、合计1096/1091/5；12 fixtures PASS、证据238、provenance1116/unresolved0）；独立干净克隆 offline1093/1086/skip7、official3/3、证据/provenance PASS；新增专项92；发布源 run `50111087730` 8/8 jobs成功。当前树许可台账 `files_scanned=1116 unresolved=0 approved_roots=12 first_party_roots=5`、最终发行物 provenance 全 PASS；证据隐私7/7撤回、238清单/27档案；旧292/52副本不再当前树，旧 tags/附件/Git历史/旧 easyeda 残余/rc3 PNG 未撤回、不称旧历史清偿。模型/REAL/真实 EDA客户端/干净VM/FIX40等边界保留；可选 BOM 归一未实施、继续保守拆行；不称全部/独立验收完成。

> 以下为 RC2 原文（历史资料）：来源均为仓库已有材料，本页不新建统计口径。RC2 候选冻结 `c287c76`（rc2-dev）；RC1 历史基线 `rc1=0aef1b5` 保留。候选冻结后提交仅证据/文档/核验锚点，**产品源码 src/ 与候选一致**（`git diff c287c76 -- src/` 为空）。

## 30 秒理解
eprj3-doctor = 嘉立创 EDA 专业版 `.eprj3` 工程的**离线体检 + AI 修复独立验收**工具。不开客户端、零第三方 Python 依赖，秒级出带位号/网络/坐标/源记录行号定位的报告；核心记忆点：**告警归零 ≠ 电路正确**——Verified Fix 语义 Diff 能识别「删器件/关规则/换配置/改网络」式假修复（FAIL），未验证的电气变化判 INCONCLUSIVE 而非 PASS。

## 3 分钟核心离线体验（无 EDA、无 API Key）
```bash
git clone https://github.com/naixi000777/eprj3-doctor.git && cd eprj3-doctor
pip install .
python scripts/verify.py --offline        # 373 项离线核验 + 12 fixture 对象级断言
eprj3-doctor check tests/fixtures/sch-pcb-mismatch/project   # 退出码 1，E005×2 定位到文件行号
```
集成核验（需 Node.js + 官方 format-skill 克隆到同级目录）：`python scripts/verify.py --integration`。

## 正确修复 vs 假修复 vs 未验证（对照命令）
```bash
python scripts/demo_closed_loop.py --out /tmp/correct   # 官方对象API移丝印 → resolved=1/new=0 → PASS
python scripts/demo_fake_fix.py   --out /tmp/fake       # 删 C3/C99 → 告警归零但 deleted+拓扑变化 → FAIL
python - <<'PY'                                          # 未验证电气变化 → INCONCLUSIVE
import shutil, tempfile, sys; sys.path.insert(0, 'src')
from pathlib import Path
from eprj3_doctor.project_parser import parse_eprj3_project
from eprj3_doctor.rules import run_rules
from eprj3_doctor.fix_contract import verify_fix
b = Path('tests/fixtures/good-board/project'); a = Path(tempfile.mkdtemp())/'a'
shutil.copytree(b, a)
p = a/'sch/Schematic1/P1.esch2'; t = p.read_text(encoding='utf-8')
p.write_text(t + '{"type":"WIRE","ticket":9999,"id":"w_x"}||{"netName":"GND"}|\n{"type":"LINE","ticket":9999,"id":"l_x"}||{"lineGroup":"w_x","startX":100,"startY":100,"endX":200,"endY":100}|\n', encoding='utf-8')
bi, ai = parse_eprj3_project(b).to_dict(), parse_eprj3_project(a).to_dict()
print(verify_fix(run_rules(bi), run_rules(ai), before_ir=bi, after_ir=ai)['verdict'])  # INCONCLUSIVE
PY
```

## 11 条规则适用范围
E001 悬空网络/引脚（显式 NC 豁免）· E002 位号重复/缺失（Board 级作用域）· E003 封装缺失 · W001 丝印压焊盘/出板框 · E004 线宽策略/载流估算（名称匹配仅策略提醒）· W002 BOM/LCSC C 号 · E005 原理图↔PCB 位号一致性（板级关联）· W003 板框缺失 · **E006 仅 LINE↔LINE 铜边间距预检查** · **W004 仅同心圆形孔子集** · **W005 测试点统计建议（info，默认关）**。铺铜/ARC 精确几何/槽孔/拼板实例/层次网络**显式不覆盖**（docs/KNOWN_LIMITATIONS.md、docs/DFM_RULES.md）。

## 官方客户端独立验证证据
docs/EDA_CROSSCHECK.md：§1-11 九项解析指标与 4.1.123 客户端逐项一致；§12 round-trip；§13 官方 DRC API 探针；§14 官方对象 API 写入五项可行性；§15 空操作噪声基线。原始输出 docs/eda-evidence/。
**DRC 对外统一口径**：12 案例 = 9 个支持范围内二分类（5 正确检出 + 4 正确排除）+ 1 边界 + 2 范围外；**不宣传普遍准确率 100%**（docs/DRC_CROSSCHECK_EXTENDED.md）。

## 六厂商兼容性矩阵入口
docs/AI_COMPAT_MATRIX.md + docs/compat-manifest.json（机器可读）：6 厂商 7 模型 26 组 = 24 共同基准 + 2 额外；冻结同版本、逐 fixture prompt SHA 跨厂商一致；通道披露：第三方代理 uuapi 18 组 / 本机 agy CLI 4 组 / 本地反代 4 组 / **官方直连 0**。复现：`python scripts/run_compat_matrix.py --vendors <name>`（密钥仅环境变量；本地反代免钥需 EPRJ3_AI_LOCAL_NO_KEY=1）。

## 立项目标 ↔ 验收证据索引
ACCEPTANCE.md 27 项 ↔ docs/acceptance-manifest.json（脚本生成、全证据可解析）↔ tests/（376 项：375 过 / 1 平台 skip）↔ evidence/checksums.sha256。一键复现：`python scripts/verify.py --all`。

## 真实限制与复现环境
- 离线静态预检查，**不替代投板前完整 DRC 与制造商审查**；原理图连通性为 guarded 保守保护（未重建引脚网络图）。
- 复现环境：Python 3.10+（CI 3.10/3.11/3.12 + Windows 3.11）；集成项需 Node.js + easyeda-format-skill（固定 commit dd668f5b）；客户端实验需 lceda-pro 4.1.123（无客户端时相关测试自动 skip，记 SKIP/INCONCLUSIVE，不记 PASS）。
- 第三方工程不 vendor（许可证不兼容），来源/revision/sha256 见 docs/real-projects-manifest.json。
- 冻结差异：`git diff rc1..HEAD -- src/` 空；scripts 仅 manifest 锚点 1 行；其余为文档/证据（f2f3cda）。
