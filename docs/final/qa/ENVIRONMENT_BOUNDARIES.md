# 环境边界声明（发布前 Release QA 历史记录）

> **归档说明：** 本页记录发布前质量门执行环境与当时门禁阶段；其中门禁“未开/未合入”是历史状态，不代表 CC1 最终状态。当前已公开交付见[目标验收表](../product/ACCEPTANCE_TABLE.md)。

## 本机执行环境（实测）

- OS：Windows（本机开发机，非干净系统）；Python 3.11.9；pip 26.2.2；
  node v24.19.0；npm（npm.cmd）；git 2.56；PyInstaller 6.22.3（系统已装，本门未调用）；
  `build` 模块缺失——wheel 构建用 `python -m pip wheel --no-deps`，**不安装 build**。
- 每轮真实环境快照写入 JSON `environment` 字段（含 venv Python、studio.py SHA256、
  git HEAD/branch/core.autocrlf），以执行时实测为准。

## 明确边界（不得夸大）

1. **本机最小 PATH 模拟 ≠ 干净 Windows 实证**：仅把 PATH 收敛到 System32 运行包内
   CLI；未安装虚拟机、未重装系统、未改用户系统配置、未验证 VC++ 运行库/WebView2 缺失
   场景。干净 Windows 结论只能来自真实干净机器（已验收的独立 Windows 复验除外）。
2. **GUI-only 项不自动化**：画布渲染、点击交互、WebView2 外壳行为标
   INCONCLUSIVE/MANUAL，以真实 DOM 回归与真实截图为准；本门不做假 PASS。
3. **单 Python 版本**：wheel/venv 隔离验证在 3.11.9 上进行；3.10/3.12 跨版本矩阵以
   CI 为准，本机未重复执行。
4. **核心可靠性门禁**：未开期间 real 组核心执行 BLOCKED；本门未执行任何可靠性新实现代码，
   未合入、未重写。开启后以批准快照执行并与独立技术复验证据核对。
5. **外部链接不联网验证**：http(s) 链接只计数；存在性需人工或后续联网审计。
6. **禁止项**：不 commit/push/tag/PR/公开发布/上传/登录/赛事提交/外部消息/新增付费
   模型调用/读私有密钥；不改其他工作树与独立验收目录；不扫描无关工作区。
7. **冻结产物不擅自修改**：已冻结验收包内若发现疑点（如开发机路径），标 INCONCLUSIVE
   待裁决是否重打包。
8. **内部文档与公开面**：docs/final/qa/ 公开面文档按中性化口径（无内部角色名/决定编号/
   内部验收对话/过程词）；开发机路径用占位符。内部验收资产不随仓库分发；内部报告可保留绝对路径。
9. **退出码 0 ≠ 最终放行**：PASS_WITH_GAPS / PASS_PARTIAL / INCONCLUSIVE 均可在退出码 0
   出现；是否冻结候选以 JSON verdict + 项目负责人裁决为准。
10. **全局安装污染防护**：系统 site-packages 可能存在全局旧版 eprj3_doctor；本门所有安装态
    验证断言 import 位置在全新 venv 内并记录实际路径，绝不以全局包冒充 wheel 结果。
    既有套件子进程测试以 PYTHONPATH 钉住候选 src（等价 CI 安装当前候选），与 wheel 隔离断言独立。
11. **浏览器回退与干净 VM**：浏览器回退在实测证据就位前 INCONCLUSIVE；干净 Win10/11
    VM=SIMULATED（本机最小 PATH 模拟），永不标 PASS。
12. **扩展能力边界**：v0.3.1 为轻量 TS 检查（非完整 Python 引擎、无全部 18 断言、
    未与 Windows 完整联动、companion 仅原型）；扩展组 PASS 仅指包结构/身份/重建等价。
13. **路径参数化**：公开面文档以 `<REPO_ROOT>/<LAB_DIR>/<ACCEPTANCE_DIR>/<WORKSPACE_ROOT>`
    占位；独立验收资产不随仓库分发。
14. **错误输入修复**：错误输入中文提示修复（退出码/判定逻辑零改动）后，本门以 C1/C2
    重跑验证判定不变，C3 验证 traceback 消除；修复后重建 wheel 与新包，出 addendum JSON，
    原始记录保留对照。
