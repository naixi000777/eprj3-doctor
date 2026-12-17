# Windows x64 便携版构建与验证

> **当前状态（v0.2.2 整改候选，尚未发布）：** 当前源码静态版本 **0.2.2**，目标是 unsigned prerelease；尚无 v0.2.2 tag/Release、最终 Windows 构建、附件哈希、版本资源/签名/内置 EXE 实测或最终 CI 结论，待 lead 冻结/构建后回填。`pyproject.toml` 的 `readme` 已指向稳定 `packaging/PYPI_README.md`（避免新 wheel 嵌入根 README 发布状态；旧 v0.2.1 wheel 不改，其内嵌长描述是构建时冻结的预发布草案）。打包源 `CANDIDATE.txt` 由打包代理维护为 v0.2.2 unsigned prerelease 发布口径，但不能当作已构建/已发布证明。独立干净 Windows VM 最终验收、真实 EDA 客户端 v0.3.2 复验未执行。
>
> **历史 v0.2.1（最近已发布，非 v0.2.2 产物）：** v0.2.1 已作为未签名 GitHub Pre-release 发布（提交 `36d5e0d5917a20dbd5409f51c18d130006722a7e`、tag 对象 `1b4d4466b84b86e3429f8a019403856fb42d9b46`、Release id `486652121`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.1>）。已上传 `EPRJ3-Doctor-Studio-Windows-x64.zip` 20,326,801 B，SHA256 `815b4ba9aebdf3463f047f4813f130b98b96147f4089d6e1ef5162a8117f5d4f`；洁净 `36d5e0d…` 重建 `_build_info` 记 dirty=false/dirty_files=0/core0.2.1/tag release-0.2.1/inputs59/input_fingerprint `5105939df2f0c6041cc82c09090ff0b114192dbb90e193b5dd28d4152c6a3788`；两 EXE FileVersion `0.2.1.0`、ProductVersion `0.2.1`、`NotSigned`；当时包内1230文件哈希/manifest通过，内置 EXE API 8/8 声明视图符合预期。历史资产/遗留风险见[发布与证据状态](../../RELEASE_STATUS.md)与 [v0.2.1 历史公开发行说明](../../release/V0.2.1_RELEASE_NOTES.md)。更早 v0.2.0 见 [v0.2.0 历史发行说明](../../release/V0.2.0_RELEASE_NOTES.md)：ZIP 20,265,911 B，`c6a18232…beef6`，历史两 EXE NotSigned。
> 工具链实测环境：Windows 11 x64、Python 3.11.9、PyInstaller 6.22.3、pywebview 6.2.1、Node.js 不需要用于此构建。

## 1. 构建（普通用户权限，无需管理员）

在仓库根目录执行。构建依赖会安装到独立 venv；建议把 venv、PyInstaller 缓存与产物放在仓库外：

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
$env:EPRJ3_BUILD_OUTDIR = "$PWD\..\eprj3-build\dist"
$env:EPRJ3_BUILD_VENVDIR = "$PWD\..\eprj3-build\.venv"
pwsh -File packaging\windows\build.ps1 -BuildTag release-0.2.2
```

等价显式参数写法：

```powershell
pwsh -File packaging\windows\build.ps1 `
  -BuildTag release-0.2.2 `
  -OutDir "$PWD\..\eprj3-build\dist" `
  -VenvDir "$PWD\..\eprj3-build\.venv"
```

- 首次构建需要网络安装 `packaging/windows/requirements-build.txt` 中固定版本的构建依赖。
- 复用已装的 venv 可加 `-SkipInstall`；只生成目录不打包可加 `-SkipZip`。
- 当前脚本默认 `-BuildTag` 由 `__init__.py` 的版本派生为 `release-0.2.2`；不再默认 `pre-integration-1`，也不需要旧 `competition-candidate-1` 标签。发行等价标签才会让 EXE 的 ProductVersion 使用干净核心版本；实际发布的 tag 以 lead 冻结后创建者为准。当前仅为构建/候选命令，不代表 v0.2.2 已构建/发布。
- 构建脚本为 ASCII-only，兼容 Windows PowerShell 5.1 与 PowerShell 7。
- 核心 Python 包没有第三方运行时依赖；构建 venv 只包含打包与窗口宿主依赖。

构建脚本流程：隔离 venv → 生成 `_build_info.json` 追溯信息 → 生成图标 → PyInstaller onedir（双 EXE 共享 COLLECT）→ 组装 `samples/`、手册、LICENSE、第三方声明 → 生成包内 `SHA256SUMS.txt` → 生成 ZIP 与 `build-summary.json`。

## 2. 产物

| 项 | 历史 CC1 冻结候选值（仅追溯，不是 v0.2.1 或 v0.2.2 产物） |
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

旧 CC1 冻结候选当时实际执行的本机检查（历史记录，不适用于未构建的 v0.2.2）：

- 74 项回归（5 个 Windows 套件 64 项 + `full_sha256` / 信任锚 10 项），0 失败；真实 WebView2 DOM 环境。
- ZIP 1230 项内容哈希全部通过。
- 独立验收复核：内置八视图、四个外部工程与 CLI 对照、未保存规格导出、双实例八份并发报告、正常退出与端口释放。
- Edge 应用窗口与默认浏览器回退链各 8 项通过；仅改进程级环境变量强制路径，不改系统配置。

回归脚本在 `scripts/windows/`。脚本会使用本机应用数据目录；如要完全隔离，请为子进程单独设置 `LOCALAPPDATA` / `EPRJ3_WIN_*` 环境变量，并确认不会影响正在运行的其他实例。

**未完成的环境验证**：没有在无开发环境的全新 Windows 10/11 虚拟机上重新做端到端实测；本机最小 PATH 模拟不等于干净系统实证。公开材料不把这一项写成已验证。

## 4. 打包与隐私说明

- 包内 `samples/` 的 v0.2.2 新构建应以当前树台账/许可治理为准：当前 `verify_provenance.py --all-tree` 实测 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`violations=0`；12 个 MIT roots（原 typec-breath-led、mit-example＋10 个由 mit-example 原创性再派生的新样例，每目录独立 NOTICE/SPDX/逐哈希，新字节/新 ID，非旧 easyeda 改名）与 5 个 first-party roots（drc-cases 自创合成＋4 个原本自有最小样例）。旧 10 board-shaped fixtures 的 292 个旧文件不再保留当前树；旧 v0.2.0/v0.2.1 已发布资产/Git 历史仍保留旧样本风险、未撤回，不称旧历史已清偿。最终 v0.2.2 Windows ZIP 实际打入的样本/Notice 与 `--release-zips` 复扫结果以冻结/发布后实测为准，当前不预称通过；详见[第三方声明](../../../THIRD_PARTY_NOTICES.md)与[来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)。
- 核心引擎只监听本机回环地址；工程只读解析，不修改原始工程。
- 普通发行不开启调试探针；诊断信息不包含工程内容与完整工程路径。
- v0.2.2 目标为 unsigned prerelease，签名不作为已宣称成果；当前未构建/未发布，不预称两 EXE 的 `NotSigned` 或已签名。历史 v0.2.1/v0.2.0 EXE 实测 `NotSigned` 属旧附件事实。v0.2.2 实际包/签名/附件哈希与验证待最终发布回填，现行阶段口径见[发布与证据状态](../../RELEASE_STATUS.md)及 [v0.2.2 整改与候选说明](../../RELEASE_NOTES.md)。
- 包内第三方声明由 `packaging/windows/make_notices.py` 根据构建 venv 的包元数据生成；公开许可审计与未决项见 [第三方许可审计](../../legal/THIRD_PARTY_LICENSES.md)。
