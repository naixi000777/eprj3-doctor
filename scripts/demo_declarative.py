#!/usr/bin/env python3
"""源码树便捷入口：显式使用当前工作树的 ``src/`` 重放随包声明式样例。

核心实现与样例在 ``src/eprj3_doctor/demo_declarative.py`` 与
``src/eprj3_doctor/examples/declarative-acceptance/``。安装 wheel 后运行
``eprj3-doctor demo``，使用同一实现和同一份随包样例。

用法（仓库根目录）::

    python scripts/demo_declarative.py
    python scripts/demo_declarative.py --evidence-dir <目录>
    python scripts/demo_declarative.py --doctor <同版本 CLI>
"""

from __future__ import annotations

import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    repo = Path(__file__).resolve().parents[1]
    src = str(repo / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from eprj3_doctor.demo_declarative import main as packaged_main

    return packaged_main(argv, generator="scripts/demo_declarative.py")


if __name__ == "__main__":
    raise SystemExit(main())
