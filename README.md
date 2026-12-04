# eprj3-doctor

#嘉立创EDA AI生态热身赛

**eprj3-doctor** 是一个面向嘉立创 EDA 专业版 `.eprj3` 工程的**离线静态解析与工程体检 CLI 工具**，无需启动 EDA 客户端即可直接解析磁盘上的 `.eprj3` 文件夹工程，输出结构化体检报告（终端摘要 / JSON / Markdown），方便本地自检与 CI/CD 流水线集成。

## 项目定位（工具生态赛道）

- **完全离线**：直接读取 `.eprj3` 文件夹中的 V3 日志文档（`||` 分隔的双 JSON 记录）与工程元信息，不依赖在线服务或客户端 GUI。
- **CI 友好**：支持非零退出码（Exit Code）、机器可读 JSON 报告与人类可读诊断摘要，可直接接入 GitHub Actions / GitLab CI。
- **确定性体检**：基于嘉立创 EDA 专业版官方 V3 格式规范与 `.eprj3` 目录结构，对工程完整性、最终一致性日志、原理图/PCB 基础规范与常见低级失误进行静态检查。

## 仓库结构

```text
eprj3-doctor/
├── README.md                 # 项目说明
├── ACCEPTANCE.md             # 14 项目标验收表
├── LICENSE                   # MIT 开源协议
├── pyproject.toml            # Python 包配置与 CLI 入口
├── .github/
│   └── workflows/
│       └── ci.yml            # CI 工作流骨架
├── src/
│   └── eprj3_doctor/         # 核心包目录（阶段 0 仅占位）
│       └── __init__.py
├── tests/
│   └── fixtures/             # .eprj3 测试样本目录
└── docs/                     # 设计与格式参考文档
```

## 当前进度

- [x] **阶段 0**：环境与权限修复、`lceda-pro` CLI 链路验证、GitHub 公开仓库初始化与验收基线建立
- [ ] **阶段 1**：`.eprj3` 离线解析器与 V3 日志最终一致性还原引擎
- [ ] **阶段 2**：核心体检规则集与多格式报告输出（Text / JSON / Markdown）
- [ ] **阶段 3**：CI 集成示例、样本测试与文档完善

## 验收标准

详见 [ACCEPTANCE.md](./ACCEPTANCE.md)。
