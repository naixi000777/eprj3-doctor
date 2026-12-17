# scripts/windows — Windows 回归与验收（PRE-INTEGRATION）

迁移自 `eprj3-doctor-windows` rc3-win5 已验收回归套件，判定逻辑不变，
仅路径/标签参数化。全部对**打包产物**运行（非源码），证据写入 lab。

| 脚本 | 作用 |
|---|---|
| `smoke_dev.py` | 开发模式进程内冒烟（打包前快速失败；非正式证据） |
| `acceptance_run.py` | 发行验收 17 项 + 性能 + 真实窗口截图 |
| `regression_win2.py` | GUI DOM↔CLI 交叉对照、导出 HTML/JSON 一致、同秒/双实例不覆盖 |
| `regression_win3.py` | 规格变更全入口失效、未保存应用导出绑定、迟到结果、追溯 |
| `regression_win4.py` | 无规格取消无副作用、dirty_files 完整、明确提交不伪装 |
| `regression_win5.py` | 外层校验按钮无副作用（不创建空规格）、保留路径、追溯 |
| `run_regressions.ps1` | 编排器：隔离 LOCALAPPDATA 到 lab、注入 EPRJ3_WIN_*、汇总退出码 |

## 环境变量（参数化注入点）

- `EPRJ3_WIN_REPO`：仓库根（默认脚本上两级）。
- `EPRJ3_WIN_PKG`：便携包目录（默认 `<repo>/dist/EPRJ3-Doctor-Studio-Windows-x64`）。
- `EPRJ3_WIN_EVID`：证据根（默认 `<repo>/dist`）。
- `EPRJ3_WIN_EXPECT_TAG`：win3/win5 追溯项期望的 build_tag（默认各自原标签；
  编排器设为 `pre-integration-1`）。
- `LOCALAPPDATA`：应用数据目录；编排器指向 `<ResultsDir>/appdata-local` 实现隔离。

## 运行

```powershell
# 先构建（见 packaging/windows/README.md），再：
pwsh -File scripts\windows\run_regressions.ps1
# 单项：
pwsh -File scripts\windows\run_regressions.ps1 -Only regression-win5
```

GUI 项经真实 WebView2 DOM 探针（子进程显式 `EPRJ3_STUDIO_DEBUG=1`）驱动与读取；
普通发行该探针默认关闭（403）。无法自动化的 GUI 人工项在报告中标
INCONCLUSIVE/MANUAL，不标 PASS。
