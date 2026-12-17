#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Project FINAL — EPRJ3 Doctor Studio 竞赛发行统一质量门入口（整合协调决定）。

用法（仓库根目录）：
    python scripts/verify_competition_release.py --phase pre-integration
    python scripts/verify_competition_release.py --phase pre-integration --groups offline,integration
    python scripts/verify_competition_release.py --phase final-candidate   # 核心门禁未开时拒绝裁决（BLOCKED，退出码 2）
    python scripts/verify_competition_release.py --json <OUT_JSON> --lab-dir <LAB_DIR>

分组：offline,integration,windows,extension,real,documentation,release-artifacts（可多选 / all）。
状态：PASS/FAIL/SKIP/NOT_RUN/INCONCLUSIVE/BLOCKED；SKIP/环境缺失绝不标 PASS。
退出码：0=无 FAIL 且必需组无 BLOCKED；1=存在 FAIL；2=必需组 BLOCKED 或阶段拒绝；3=用法/环境错误。
说明：docs/final/qa/QUALITY_GATE.md。仅 Python 标准库；不触发付费模型调用；
不在模块加载期 import scripts/competition/model-matrix/（惰性边界，归属兼容性框架目录）。
"""
from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from competition.qa_gate import run_gate  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(run_gate())
