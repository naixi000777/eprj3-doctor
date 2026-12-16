# 闭环重放说明

- 样例：`tests/fixtures/silk-over-pad/project`（before-project/ 为原件副本）
- after-project/ 为 safe 动作应用后的副本；run-log.json 含动作清单/复检三分类/重放命令
- 一键重放：`python scripts/demo_closed_loop.py`
- 客户端 round-trip 确认见 docs/EDA_CROSSCHECK.md 追加节
