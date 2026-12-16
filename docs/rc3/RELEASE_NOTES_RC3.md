# EPRJ3 Doctor Studio RC3（Pre-release）

#嘉立创EDA AI生态热身赛 · 工具生态赛道

**让 PCB 像软件一样拥有自动化测试；让 AI 每一次改板都能被独立验收。**

> Pre-release：候选已通过独立技术质量门与净室复现；正式比赛提交/社区首帖/主视频由负责人发布。

## 核心能力
- **硬件自动化测试框架**：18 种声明式断言（器件/标称值/封装/位置/板框/焊盘网络/禁删/禁新增问题 + 焊盘距离/网络线宽/走线长度/过孔增量 + 跨文档标称值一致/采购身份一致/权威物料规格/引脚网络一致），五态判定 PASS/FAIL/INCONCLUSIVE/ERROR/SKIP + CI 退出码。
- **统一量纲感知 Decimal 电气比较器**：标称值精确等价，量纲冲突检测（10kF≠10kΩ），小容量精确（100pF≠470pF），无跨量纲统一绝对容差。
- **基线信任锚点**：语义指纹冻结 + 完整性/绑定校验，拦截篡改基线假 PASS。
- **跨文档物料一致性**：原理图/PCB/BOM 三方对照 + 本地可信物料快照（哈希校验、可移植相对路径）。
- **EPRJ3 Doctor Studio**：标准库本地 HTTP（仅 127.0.0.1）+ 原生 Canvas 真实 PCB 画布，双画布同步对比/差异叠加/约束锁定/规则聚合/单文件 HTML 报告。
- **AI Agent 原生**：13 个 MCP 工具；模型输出不决定 PASS/FAIL，验收来自确定性逻辑。

## 质量门
- 测试：**537 项 / 536 通过 / 1 平台跳过 / 零失败**（offline 534/533/1 环境 skip；官方格式集成 3/3）。相比 RC2 新增 161 项。
- 三个评审 P0（电气量纲/小电容精度/物料快照跨机器）已修复并独立复测。
- GitHub Actions CI 全绿（ubuntu 3.10/3.11/3.12 + windows 3.11 + upstream-compat）。
- 净室复现：从公开 rc3 标签全新克隆 + 正式 wheel 安装 + 仓外验证 ALL_PASS。
- 源码冻结 tree：`799e7b03f987052ca19a9c63fa86daef99050c6a`。

## 外部用户最短安装
```bash
pip install git+https://github.com/naixi000777/eprj3-doctor.git@rc3
eprj3-doctor --version
```

## 一键 Studio 演示（自包含，无需 EDA/模型 API/外部工程）
```bash
git clone https://github.com/naixi000777/eprj3-doctor.git && cd eprj3-doctor
git checkout rc3 && pip install .
python scripts/rc3_demo_prepare.py --out ../rc3-demo --studio
# 浏览器打开 http://127.0.0.1:8765 → 运行测试 → 点 T001 失败 → 画布定位 J1 + 位移箭头
```

## 已知局限
- 官方完整 pin-pad 映射 API + 在线网表交叉验证为可选增强（headless API 返回空/未实现，已如实记录）。
- 引脚级拓扑为可靠子集；非极性器件号映射歧义 → INCONCLUSIVE。
- 离线 DFM 为有限几何预检查，不替代投板前完整官方 DRC。
- 详见 docs/rc3/KNOWN_LIMITATIONS.md。

## 第三方许可
署名 MIT fixture（agent-eda-flow, Jeason Liu）；大型真实工程不 vendor（THIRD_PARTY_NOTICES.md）。