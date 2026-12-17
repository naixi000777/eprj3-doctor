# Windows x64 便携版构建与验证

> **状态（发布回填）：** 本页构建步骤保留历史说明；旧 CC1 包是脏工作树构建、未签名，不能代表 v0.2.0。**v0.2.0 已作为 unsigned Pre-release 发布**：已上传 `EPRJ3-Doctor-Studio-Windows-x64.zip` 20,265,911 B，SHA256 `c6a18232…beef6`；洁净 HEAD `caa6932…` 重建，`_build_info` head `caa6932…`、dirty=false、dirty_files=0、core0.2.0、tag `release-0.2.0`、input_fingerprint `83dc25853fae0736dafaf12da2d3b583b5b36d6a0ad2121f9e4e7ddcf7832991`；两 EXE FileVersion0.2.0.0、ProductVersion0.2.0、ProductName EPRJ3 Doctor Studio、Company eprj3-doctor contributors，**Authenticode两 EXE `NotSigned`**；包内1230文件哈希/输入清单通过，ZIP仅含当前CANDIDATE不含PRE-INTEGRATION。未做独立干净 Windows 虚拟机最终验收，未签名不写成有效签名；资产与限制见[发布与证据状态](../../RELEASE_STATUS.md)。
> 工具链实测环境：Windows 11 x64、Python 3.11.9、PyInstaller 6.22.3、pywebview 6.2.1、Node.js 不需要用于此构建。

## 1. 构建（普通用户权限，无需管理员）

在仓库根目录执行。构建依赖会安装到独立 venv；建议把 venv、PyInstaller 缓存与产物放在仓库外：

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
$env:EPRJ3_BUILD_OUTDIR = "$PWD\..\eprj3-build\dist"
$env:EPRJ3_BUILD_VENVDIR = "$PWD\..\eprj3-build\.venv"
pwsh -File packaging\windows\build.ps1 -BuildTag competition-candidate-1
```

等价显式参数写法：

```powershell
pwsh -File packaging\windows\build.ps1 `
  -BuildTag competition-candidate-1 `
  -OutDir "$PWD\..\eprj3-build\dist" `
  -VenvDir "$PWD\..\eprj3-build\.venv"
```

- 首次构建需要网络安装 `packaging/windows/requirements-build.txt` 中固定版本的构建依赖。
- 复用已装的 venv 可加 `-SkipInstall`；只生成目录不打包可加 `-SkipZip`。
- 脚本默认 `-BuildTag` 为 `pre-integration-1`，所以公开候选构建时必须显式传 `-BuildTag competition-candidate-1`。
- 构建脚本为 ASCII-only，兼容 Windows PowerShell 5.1 与 PowerShell 7。
- 核心 Python 包没有第三方运行时依赖；构建 venv 只包含打包与窗口宿主依赖。

构建脚本流程：隔离 venv → 生成 `_build_info.json` 追溯信息 → 生成图标 → PyInstaller onedir（双 EXE 共享 COLLECT）→ 组装 `samples/`、手册、LICENSE、第三方声明 → 生成包内 `SHA256SUMS.txt` → 生成 ZIP 与 `build-summary.json`。

## 2. 产物

| 项 | 值 |
|---|---|
| 产物目录 | `<OutDir>\EPRJ3-Doctor-Studio-Windows-x64\` |
| ZIP | `<OutDir>\EPRJ3-Doctor-Studio-Windows-x64.zip` |
| 冻结候选 ZIP SHA256 | `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260` |
| 冻结候选 ZIP 大小 | 20,140,015 B |
| 包内文件 | 1230 项；`SHA256SUMS.txt` 全部校验通过 |
| build_tag | `competition-candidate-1` |
| 基础 commit | `027030790f47238a6ea4ee0c93398bfb267fe8b6` |
| Python / PyInstaller | 3.11.9 / 6.22.3 |

> 重新构建的 ZIP 哈希不保证与冻结候选一致（PyInstaller 产物、文件时间戳与构建环境可能不同）。核验公开分发件时以 Release 公布的 SHA256 为准；核验源码对应关系时以 `_build_info.json`、源码指纹与包内文件清单为准。

## 3. 回归验证

冻结候选已实际执行并通过的本机检查：

- 74 项回归（5 个 Windows 套件 64 项 + `full_sha256` / 信任锚 10 项），0 失败；真实 WebView2 DOM 环境。
- ZIP 1230 项内容哈希全部通过。
- 独立验收复核：内置八视图、四个外部工程与 CLI 对照、未保存规格导出、双实例八份并发报告、正常退出与端口释放。
- Edge 应用窗口与默认浏览器回退链各 8 项通过；仅改进程级环境变量强制路径，不改系统配置。

回归脚本在 `scripts/windows/`。脚本会使用本机应用数据目录；如要完全隔离，请为子进程单独设置 `LOCALAPPDATA` / `EPRJ3_WIN_*` 环境变量，并确认不会影响正在运行的其他实例。

**未完成的环境验证**：没有在无开发环境的全新 Windows 10/11 虚拟机上重新做端到端实测；本机最小 PATH 模拟不等于干净系统实证。公开材料不把这一项写成已验证。

## 4. 打包与隐私说明

- 包内 `samples/` 来自仓库中已署名的 MIT fixture 与测试 fixture；`samples/NOTICE.md` 保留来源与 MIT 全文。
- 核心引擎只监听本机回环地址；工程只读解析，不修改原始工程。
- 普通发行不开启调试探针；诊断信息不包含工程内容与完整工程路径。
- 无代码签名证书；公开分发时应同时公布 SHA256 与来源说明。
- 包内第三方声明由 `packaging/windows/make_notices.py` 根据构建 venv 的包元数据生成；公开许可审计与未决项见 [第三方许可审计](../../legal/THIRD_PARTY_LICENSES.md)。
