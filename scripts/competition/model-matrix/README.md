# model-matrix（多模型兼容性最终测试框架的历史准备快照）

独立 CLI 入口目录（统一质量门入口不得在模块加载期 import 本目录，须惰性调用）。

> **范围说明：** 这是正式实测前的内部准备框架，下面“当前状态 NOT_RUN_FINAL_VERSION”仅指该内部 runner 的准备快照，不是 CC1 最终结果。CC1 正式公开矩阵见 [`docs/cc1-matrix/README.md`](../../../docs/cc1-matrix/README.md)：7 家参测、6 家四任务完整通过，MiniMax 3/4。

| 文件 | 作用 |
|---|---|
| `task_spec.json` | 统一任务规范（M1-M4 计数 + C1-C3 能力锚点）+ 版本绑定占位 |
| `vendors.json` | 厂商注册表（6 就绪 + 4 待确认；仅环境变量名，无密钥值） |
| `sample_hashes.json` | 样例内容 SHA256 清单 + 样例集合指纹（由 hash_samples.py 生成） |
| `matrix_lib.py` | 共享库：复用既有判定逻辑、厂商去重、状态机、预算、源身份预检、密钥扫描、证据哈希 |
| `hash_samples.py` | 样例哈希生成/校验 |
| `bind_version.py` | 版本指纹重绑定（门禁感知） |
| `run_matrix.py` | runner：dry-run 默认 / --selftest / --live（多重门禁） |
| `selftest.py` | 离线 mock 全链路自测（SELFTEST/MOCK，永不计入） |
| `validate_evidence.py` | 证据校验器（schema/哈希/密钥扫描/模式隔离/假 PASS 回归） |

文档见 `docs/final/compatibility/`（README/TASK_SPEC/EVIDENCE_SCHEMA/RUNBOOK/VENDOR_COVERAGE/STATUS.json）。
证据输出 `<LAB_DIR>/test-results/model-matrix/`（`<LAB_DIR>` = 实验目录 lab；绝对路径仅留 lab 输出与内部报告）。该准备框架的历史状态为 **NOT_RUN_FINAL_VERSION**；CC1 正式结果以公开矩阵为准。

快速开始：
```powershell
python scripts/competition/model-matrix/hash_samples.py --verify
python scripts/competition/model-matrix/run_matrix.py            # dry-run
python scripts/competition/model-matrix/run_matrix.py --selftest # 离线自测
```
