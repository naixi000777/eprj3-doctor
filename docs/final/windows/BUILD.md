# Windows x64 便携版构建与验证

> **当前状态（v0.2.1 已发布 unsigned prerelease）：** v0.2.1 已作为未签名 GitHub Pre-release 发布（提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、annotated tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>）。已上传 `EPRJ3-Doctor-Studio-Windows-x64.zip` **20,326,801 B，SHA256 `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f`**。从洁净 `36d5e0d…` 重建：`_build_info` `dirty=false`、`dirty_files=0`、core `0.2.1`、tag `release-0.2.1`、inputs 59、input_fingerprint `5105939df2f0c6041cc82c09090ff0b114192dbb90e193b5dd28d4152c6a3788`；两 EXE FileVersion `0.2.1.0`、ProductVersion `0.2.1`、**`NotSigned`**；包内 CANDIDATE 为 v0.2.1 unsigned prerelease 口径，1230 文件哈希/manifest 通过；实际启动内置 EXE API 的 8/8 声明视图均符合预期。签名不列为 v0.2.1 目标，不称已签名或正式稳定版；独立干净 Windows VM 最终验收未执行。本次发布后文档回填不改源码、构建物或附件。
>
> **历史 v0.2.0：** v0.2.0 已作为 unsigned Pre-release 发布：已上传 `EPRJ3-Doctor-Studio-Windows-x64.zip` 20,265,911 B，SHA256 `c6a18232…beef6`；历史洁净 HEAD `caa6932…` 重建 `_build_info` 记 core0.2.0、tag `release-0.2.0`、两 EXE FileVersion0.2.0.0/ProductVersion0.2.0、当时 `NotSigned`，历史包内1230文件哈希通过；真实 EDA 客户端 v0.3.2 复验与独立干净 Windows VM 验收未执行。历史资产与限制见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.0 历史发行说明](../../release/V0.2.0_RELEASE_NOTES.md)。
> 工具链实测环境：Windows 11 x64、Python 3.11.9、PyInstaller 6.22.3、pywebview 6.2.1、Node.js 不需要用于此构建。

## 1. 构建（普通用户权限，无需管理员）

在仓库根目录执行。构建依赖会安装到独立 venv；建议把 venv、PyInstaller 缓存与产物放在仓库外：

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
$env:EPRJ3_BUILD_OUTDIR = "$PWD\..\eprj3-build\dist"
$env:EPRJ3_BUILD_VENVDIR = "$PWD\..\eprj3-build\.venv"
pwsh -File packaging\windows\build.ps1 -BuildTag release-0.2.1
```

等价显式参数写法：

```powershell
pwsh -File packaging\windows\build.ps1 `
  -BuildTag release-0.2.1 `
  -OutDir "$PWD\..\eprj3-build\dist" `
  -VenvDir "$PWD\..\eprj3-build\.venv"
```

- 首次构建需要网络安装 `packaging/windows/requirements-build.txt` 中固定版本的构建依赖。
- 复用已装的 venv 可加 `-SkipInstall`；只生成目录不打包可加 `-SkipZip`。
- 当前脚本默认 `-BuildTag` 由 `__init__.py` 的版本派生为 `release-0.2.1`；不再默认 `pre-integration-1`，也不需要旧 `competition-candidate-1` 标签。发行等价标签才会让 EXE 的 ProductVersion 使用干净核心版本；实际发布的 tag 以 lead 冻结后创建者为准。
- 构建脚本为 ASCII-only，兼容 Windows PowerShell 5.1 与 PowerShell 7。
- 核心 Python 包没有第三方运行时依赖；构建 venv 只包含打包与窗口宿主依赖。

构建脚本流程：隔离 venv → 生成 `_build_info.json` 追溯信息 → 生成图标 → PyInstaller onedir（双 EXE 共享 COLLECT）→ 组装 `samples/`、手册、LICENSE、第三方声明 → 生成包内 `SHA256SUMS.txt` → 生成 ZIP 与 `build-summary.json`。

## 2. 产物

| 项 | 历史 CC1 冻结候选值（仅追溯，不是当前 v0.2.1 产物） |
|---|---|
| 产物目录 | `<OutDir>\EPRJ3-Doctor-Studio-Windows-x64\` |
| ZIP | `<OutDir>\EPRJ3-Doctor-Studio-Windows-x64.zip` |
| 历史冻结候选 ZIP SHA256 | `833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260` |
| 历史冻结候选 ZIP 大小 | 20,140,015 B |
| 包内文件 | 1230 项；`SHA256SUMS.txt` 全部校验通过 |
| build_tag | `competition-candidate-1` |
| 基础 commit | `027030790f47238a6ea4ee0c93398bfb267fe8b6` |
| Python / PyInstaller | 3.11.9 / 6.22.3 |

> 重新构建的 ZIP 哈希不保证与冻结候选一致（PyInstaller 产物、文件时间戳与构建环境可能不同）。核验公开分发件时以 Release 公布的 SHA256 为准；核验源码对应关系时以 `_build_info.json`、源码指纹与包内文件清单为准。

## 3. 回归验证

旧 CC1 冻结候选当时实际执行的本机检查（历史记录，不适用于未构建的 v0.2.1）：

- 74 项回归（5 个 Windows 套件 64 项 + `full_sha256` / 信任锚 10 项），0 失败；真实 WebView2 DOM 环境。
- ZIP 1230 项内容哈希全部通过。
- 独立验收复核：内置八视图、四个外部工程与 CLI 对照、未保存规格导出、双实例八份并发报告、正常退出与端口释放。
- Edge 应用窗口与默认浏览器回退链各 8 项通过；仅改进程级环境变量强制路径，不改系统配置。

回归脚本在 `scripts/windows/`。脚本会使用本机应用数据目录；如要完全隔离，请为子进程单独设置 `LOCALAPPDATA` / `EPRJ3_WIN_*` 环境变量，并确认不会影响正在运行的其他实例。

**未完成的环境验证**：没有在无开发环境的全新 Windows 10/11 虚拟机上重新做端到端实测；本机最小 PATH 模拟不等于干净系统实证。公开材料不把这一项写成已验证。

## 4. 打包与隐私说明

- 包内 `samples/` 来自仓库中已署名的 MIT fixture 与测试 fixture；`samples/NOTICE.md` 保留来源与 MIT 全文。历史 v0.2.0 发布时仍包含许可待确认的 easyeda 示例；v0.2.1 已删除旧独立目录并新增明确 MIT 派生 `mit-example`、迁移相关引用，但当前发布树仍有 11 个旧 easyeda 派生 fixture 目录、265 个文件与原无许可样例逐字节相同且无 NOTICE，残余许可风险发布后仍未清偿、待权利方确认/重派生，不称许可清零。实际来源与 hash 见[第三方来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)与 fixture NOTICE；已发布 v0.2.1 包的样本/Notice 以实际上传附件为准，不从当前树回写历史包或假设许可风险已消除。
- 核心引擎只监听本机回环地址；工程只读解析，不修改原始工程。
- 普通发行不开启调试探针；诊断信息不包含工程内容与完整工程路径。
- v0.2.1 已发布为 unsigned prerelease，签名不列为目标；两 EXE 实测 `NotSigned`，不称已签名或正式稳定版。发布事实与核验过的 SHA256、来源和限制以[发布与证据状态](../../RELEASE_STATUS.md)及 [v0.2.1 公开发行说明](../../RELEASE_NOTES.md)为准。
- 包内第三方声明由 `packaging/windows/make_notices.py` 根据构建 venv 的包元数据生成；公开许可审计与未决项见 [第三方许可审计](../../legal/THIRD_PARTY_LICENSES.md)。
