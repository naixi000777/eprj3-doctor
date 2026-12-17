# Windows x64 便携版构建

本目录从 `eprj3-doctor-windows` 工作树的已验收 Windows 成果迁移而来
（来源清单与差异见 `docs/final/windows/MIGRATION.md`）。批准可靠性核心已合入，
统一候选 `competition-candidate-1` 待独立技术复验；尚未公开发布。
构建脚本按 `-BuildTag` 区分阶段标识（预集成 / 统一候选）。

## 一键构建（普通用户权限，无需管理员）

从整合工作树根目录（`eprj3-doctor-final`）：

```powershell
pwsh -File packaging\windows\build.ps1 `
     -OutDir <LAB_DIR>\build\windows\dist `
     -VenvDir <LAB_DIR>\build\windows\.venv
```

> `<LAB_DIR>` = 整合实验目录（不随仓库分发）的本地绝对路径；亦可用环境变量
> `EPRJ3_BUILD_OUTDIR` / `EPRJ3_BUILD_VENVDIR` 覆盖。脚本默认值由仓库相对推导，不含开发机绝对路径。

- `-BuildTag` 缺省 `pre-integration-1`（包名/ZIP 追加 `-PRE-INTEGRATION`，附 `PRE-INTEGRATION.txt`）；
  传 `competition-candidate-1` 出统一候选（附 `CANDIDATE.txt`「统一候选，待独立技术复验」）。
- `-OutDir` 缺省 `<repo>\dist`；`-VenvDir` 缺省 `packaging\windows\.venv`。
  正式构建一律把 venv / PyInstaller 工作缓存 / 产物指向整合实验目录，不进源码树。
- `-SkipInstall` 复用已装好的 venv；`-SkipZip` 只出目录不打包。

产物（`-OutDir` 下）：
- `EPRJ3-Doctor-Studio-Windows-x64-PRE-INTEGRATION/`（onedir 便携目录）
- `EPRJ3-Doctor-Studio-Windows-x64-PRE-INTEGRATION.zip`
- `build-summary.json`（ZIP 大小 / SHA256 / 解压大小 / pre_integration 标记）
- `pyinstaller-work/`（构建缓存，可删）

构建依赖安装在隔离 venv（`requirements-build.txt` 固定版本）：
pyinstaller 6.22.3 / pyinstaller-hooks-contrib 2026.11 / pywebview 6.2.1 /
pythonnet 3.2.1 / clr_loader 0.3.1 / tkinterdnd2 0.7.0 / pillow 13.0.0。
核心引擎零第三方运行时依赖；venv 依赖仅用于打包与窗口宿主。

## 结构

```
packaging/windows/
├── build.ps1                 可重复构建脚本（-OutDir/-VenvDir 参数化）
├── requirements-build.txt    固定版本构建依赖
├── eprj3_studio.spec         PyInstaller onedir（双 EXE 共享 COLLECT）
├── entry_gui.py / entry_cli.py
├── make_build_info.py        构建追溯（base RC3 + 实际输入指纹）
├── make_notices.py           第三方声明生成（venv site-packages 可参数化）
├── launcher/                 Windows 启动层（首页/宿主/演示/生命周期）
│   ├── main.py server.py state.py demos.py winhost.py appinfo.py
│   └── static/               原创中文首页 + Studio 桥接脚本
├── assets/make_icon.py       原创图标（ICO/SVG 同源设计，构建期生成）
└── docs/                     使用说明.txt / SAMPLES_NOTICE.md / PRE-INTEGRATION.txt
```

回归与验收脚本位于 `scripts/windows/`（acceptance_run.py、regression_win2..5.py、
run_regressions.ps1），对打包产物运行，证据输出到 lab/test-results/windows/。

## 宿主方案实测结论（rc3-win5 独立验收）

1. **PyInstaller onedir + WebView2 独立窗口（pywebview EdgeChromium）**：首选。
   Win11 自带 WebView2 运行时；原生目录对话框与原生拖放（含完整路径）。
2. **Edge --app 独立窗口 + 原生控制台**：WebView2 不可用时的回退。
3. **默认浏览器 + 原生控制台（tkinter）**：最终回退；控制台提供明确退出。

回退链代码：`launcher/winhost.py` `choose_mode()` / `run_host()`；
WebView2 探测 `launcher/appinfo.py` `webview2_version()`（注册表 pv 值）。

## 开发模式运行（不打包）

```powershell
$env:PYTHONPATH = "src;packaging\windows"
python -m launcher.main --no-window   # 服务模式，打印 URL
```

## 测试探针默认关闭

`/launch/api/debug/dom` 仅在 `EPRJ3_STUDIO_DEBUG=1` 且 WebView2 宿主可用时启用；
普通发行不设置该变量，探针返回 403。回归脚本仅在子进程环境显式开启。
