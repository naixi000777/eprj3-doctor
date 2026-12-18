# Windows x64 便携版构建（加固版）

本目录负责 EPRJ3 Doctor Studio Windows x64 onedir 构建。构建脚本只从源码读取输入，
所有生成物（`_build_info.json`、图标、PE 版本资源源文件、PyInstaller 缓存、发行包、ZIP）
均写入仓库外独立目录，不修改源码树。发行标识由包 `__version__` 推导的 `-BuildTag` 决定。

## 一键构建（普通用户权限，无需管理员）

在仓库根目录用 Windows PowerShell 5.1 或 PowerShell 7 执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File packaging\windows\build.ps1 `
  -OutDir "$env:TEMP\eprj3-doctor-build\dist" `
  -VenvDir "$env:TEMP\eprj3-doctor-build\venv" `
  -BuildDir "$env:TEMP\eprj3-doctor-build\work"
```

- 省略 `-OutDir` / `-VenvDir` / `-BuildDir` 时，默认位于
  `%TEMP%\eprj3-doctor-build\windows\{dist,venv,work}`，均在仓库外；
  也可用 `EPRJ3_BUILD_OUTDIR` / `EPRJ3_BUILD_VENVDIR` / `EPRJ3_BUILD_DIR` 覆盖。
- `-OutDir` / `-VenvDir` / `-BuildDir` 不得位于源码仓库内；脚本拒绝盘根、仓库路径及重解析点。
- `-PythonExe` 指定引导 venv 的 Python（缺省 `python` 或 `EPRJ3_BUILD_PYTHON`）。
- `-BuildTag` 缺省从包 `src/eprj3_doctor/__init__.py` 的 `__version__` 动态推导为
`release-<version>`（当前为 `release-0.3.2`），输出正常发行包名/ZIP，不再默认使用历史预集成或
  竞赛候选标签。只有显式传入历史标签时才保留相应阶段目录/说明行为；合法字符为字母数字和 `._-`。
- `-SkipInstall` 复用已装好的 venv，但仍强制校验工具链版本；`-SkipZip` 只出目录不打包。
- 首次构建需要网络安装固定版本依赖；脚本不再执行 `pip install --upgrade pip`，
  使用 venv 自带 pip 加 `--disable-pip-version-check --no-input --no-cache-dir` 仅安装精确 pin。

## 工具链锁定与校验

- `toolchain-lock.json`：锁定 CPython 3.11.9 x64 与全部构建/宿主依赖版本；
  `requirements-build.txt` 必须与锁文件逐个 `name==version` 一致。
- `check_toolchain.py`：`--python-only` 在建 venv 前校验宿主 Python；
  `--installed` 在构建前校验 venv 内全部实际发行版本；任何偏差非零退出并中止构建。
- 锁定版本：PyInstaller 6.22.3 / pyinstaller-hooks-contrib 2026.11 / pywebview 6.2.1 /
  pythonnet 3.2.1 / clr_loader 0.3.2 / tkinterdnd2 0.7.0 / pillow 13.0.0。
- 核心引擎零第三方运行时依赖；venv 依赖仅用于打包与窗口宿主。

## 可追溯与可重建核验

每次构建在 `<BuildDir>\run-<UTC时间>-<pid>\` 新建独立 staging：

- `stage\_build_info.json`：`input_manifest` 逐文件列出相对路径、字节数、SHA256；
  另有整体 `input_fingerprint`、基线与 HEAD commit、脏文件清单、实际工具版本。
  `SOURCE_DATE_EPOCH` 可固定 `build_time`，使同输入生成的元数据字节稳定。
- `stage\assets\`：由 `assets\make_icon.py --out-dir` 生成图标；`stage\version\`：由
  `make_version_info.py` 生成两份 PyInstaller PE 版本资源；均不写源码树。
- `spec` 只接受位于 `EPRJ3_BUILD_STAGING` 内、经 `Path.is_relative_to` 与解析验证的
  `EPRJ3_BUILD_INFO` / `EPRJ3_BUILD_ICON` / 版本资源路径，同前缀兄弟目录不算在内。
- 独立只读核验脚本 **`verify_build.py`**：

  ```powershell
  # 核验包内输入清单/工具链与当前源码是否一致，并逐项校验包内 SHA256SUMS.txt
  python packaging\windows\verify_build.py `
    --package-dir "$env:TEMP\eprj3-doctor-build\dist\EPRJ3-Doctor-Studio-Windows-x64" `
    --source-root .
  ```

  `--build-info` 可单独核验某次构建的 `input_manifest` / 工具链；
  `--zip` 可额外逐条对比 ZIP 与解压包内容。输入缺失、内容变化、未登记文件、哈希不符均返回 1。
- 构建脚本自动运行 `verify_build.py`；ZIP 条目使用固定时间戳 `1980-01-01 00:00:00`
  与固定权限，减少归档层随机性。不同环境/签名/时间戳下的 EXE 并非承诺同字节；
  承诺的是输入清单可重算、包内容可核验。

## 产物（`-OutDir` 下）

- `EPRJ3-Doctor-Studio-Windows-x64/`（当前 0.3.2 正常发行 onedir 便携目录）
- `EPRJ3-Doctor-Studio-Windows-x64.zip`
- `build-summary.json`：ZIP 大小 / SHA256 / 解压大小、阶段标记、输入指纹、工具版本、
  两个 EXE 的签名/时间戳状态说明。
- 包内 `SHA256SUMS.txt`：除自身外全部文件的 SHA256；`_internal\_build_info.json` 为本次输入清单。
- 普通发行（含默认 `release-<version>`）仅随包当前状态的 `CANDIDATE.txt`（0.3.2 未签名 Studio 原生焊盘补丁预发行，
  如实列明未签名/无受信证书、真实 EDA 客户端 v0.3.2 未复验、未独立验收）；历史
  `PRE-INTEGRATION.txt` 不进入普通发行 ZIP。仅在显式遗留 `pre-integration` 标签构建时复制
  `PRE-INTEGRATION.txt` 并排除 `CANDIDATE.txt`。

## PE 版本资源与代码签名（如实披露）

- 两个主 EXE 均由 `make_version_info.py` 写入版本资源：`FileVersion=<core>.0`
（当前 0.3.2.0）；发行等价标签（`0.3.2` / `v0.3.2` / `release-0.3.2`）下
`ProductVersion=<core>`（当前 `0.3.2`），其他显式非发行标签为
  `ProductVersion=<core>+<BuildTag>`；`ProductName=EPRJ3 Doctor Studio`、
  `CompanyName=eprj3-doctor contributors`，GUI/CLI 的 `FileDescription` 与
  `OriginalFilename` 分别标识。`build.ps1` 生成两份独立版本资源文件并通过
  `EPRJ3_GUI_VERSION_FILE` / `EPRJ3_CLI_VERSION_FILE` 交给 `spec`，两个 EXE 的 `EXE(...)`
  各自收到 `version=` 参数。发布号随 `_build_info.json`、`build-summary.json` 归档。
- **默认不签名，产物保持 `NotSigned`，`build-summary.json` 中明确记录 `signature_status`。**
  构建脚本不生成、不自动选择自签名/开发证书，不把开发签名冒充可公开信任的发行签名。
- 有正式代码签名证书时可选显式签名：

  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File packaging\windows\build.ps1 `
    -Sign -CertThumbprint <CERT_THUMBPRINT> `
    -TimestampUrl https://<RFC3161-timestamp-authority>
  ```

  证书必须位于 `Cert:\CurrentUser\My`、带代码签名 EKU 与私钥、在有效期内；脚本调用
  Windows SDK `signtool.exe` 对两个 EXE 使用 SHA256 与 RFC3161 时间戳，并逐项要求
  `Get-AuthenticodeSignature` 返回 `Valid` 且存在 `TimeStamperCertificate`，否则构建失败。
  即使本地 `Valid`，公开信任仍取决于所选 CA 证书与时间戳服务；本仓库不提供证书或私钥。

## 结构

```
packaging/windows/
├── build.ps1                 加固构建入口（任意外部输出目录；ASCII-only）
├── toolchain-lock.json       Python / 构建工具版本锁
├── requirements-build.txt    精确 pin（须与锁文件一致）
├── check_toolchain.py        工具链校验（--python-only/--installed/--requirements）
├── verify_build.py           独立核验输入清单、工具链、包 SHA256、ZIP 内容
├── make_build_info.py        构建追溯 + 逐文件输入清单（只写仓库外）
├── make_version_info.py      双 EXE PE 版本资源源文件（staging）
├── make_notices.py           第三方声明生成
├── eprj3_studio.spec         PyInstaller onedir（双 EXE 共享 COLLECT；staging 路径约束）
├── assets/make_icon.py       原创图标，--out-dir 输出 staging
├── docs/                     用户手册与样例声明源
├── launcher/                 Windows 启动层（由 studio 加固任务另行维护）
└── entry_gui.py / entry_cli.py
```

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
