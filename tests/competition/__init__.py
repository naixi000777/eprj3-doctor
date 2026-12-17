# -*- coding: utf-8 -*-
"""tests/competition — 竞赛发行质量门自身的单元测试（仅 stdlib，临时目录内自洽）。

这些用例验证质量门的判定逻辑（状态聚合/退出码/阶段门禁/指纹排除/模式扫描），
不执行真实 wheel 构建或网络操作；随 scripts/verify.py 的 tests 发现一起运行。
"""