# -*- coding: utf-8 -*-
"""PyInstaller 控制台 CLI 入口（与 pip 安装的 eprj3-doctor 命令一致）。"""
import sys

from eprj3_doctor.cli import main

if __name__ == "__main__":
    sys.exit(main())
