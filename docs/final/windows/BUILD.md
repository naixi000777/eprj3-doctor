# Windows x64 便携版构建与验证

> **当前状态（v0.2.2 已发布 unsigned prerelease）：** v0.2.2 已作为 GitHub unsigned prerelease 公开发行（最终源码提交 `c27e1f0cbb15877b12d82a85b1dda69f6331e876`、annotated tag 对象 `ed3dfad021dda8a7a6e8f45088023c6ac42dde28`、Release id `486751144`、<https://github.com/naixi000777/eprj3-doctor/releases/tag/v0.2.2>、`prerelease=true`、`draft=false`）。已上传 `EPRJ3-Doctor-Studio-Windows-x64.zip` **20,293,044 B，SHA256 `435fa7cb360298958ea88f928940dea329a73b3129e89c87460f49f6d4eb616f`**。从 tag `c27e1f0…` 洁净重建：`_internal/_build_info` core0.2.2、build_tag `release-0.2.2`、head_commit `c27e1f0…`、working_tree_dirty=false、dirty_files=[]、inputs59、input_fingerprint `da631a6a65d89fc380dcad7966659d186a5505f023ad3defd315a47ba0925d79`；两 EXE FileVersion `0.2.2.0`、ProductVersion `0.2.2`、**NotSigned/timestamped=false**；构建生成1222文件SHA256，独立 `verify_build.py` 核验输入/manifest/package SHA/ZIP一致，含SHA扫描1223文件 provenance PASS。实际启动发布EXE `--no-window` API health version `0.2.2 · release-0.2.2`、headless build head `c27e1f0…`，8/8声明视图符合预期。签名不作为目标/成果，不称已签名或正式稳定版；独立干净Windows VM最终验收、真实EDA客户端v0.3.2复验未执行。回填提交托管CI由lead推送后核验。
>
> **历史 v0.2.1（非 v0.2.2 产物）：**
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

- 包内 `samples/` 与当前 v0.2.2 发布树许可治理以台账为准：`verify_provenance.py --all-tree` 实测 `files_scanned=1116 unresolved=0 identical=0 modified_same_origin=0 approved_roots=12 first_party_roots=5`、`violations=0`；12 个 MIT roots（原 typec-breath-led、mit-example＋10 个由 mit-example 原创性再派生的新样例，每目录 NOTICE/SPDX/逐哈希，新字节/新 ID，非旧 easyeda 改名）与 5 first-party roots（drc-cases 自创合成＋4 个原本自有最小样例）。旧 10 board-shaped fixtures 292 旧文件不再保留当前树；旧 v0.2.0/v0.2.1 已发布资产/Git 历史仍保留旧样本风险、未撤回，不称旧历史已清偿。最终发布物复核：wheel37、sdist115、source ZIP1116、eext16、Win ZIP1223、解包目录1223 全 PASS violations0；脚本修复真实 setuptools sdist 目录成员误报，安全目录成员接受、link/special 仍拒绝（回归在最终 tag）。旧 v0.2.1 wheel 内嵌草案不改；详见[第三方声明](../../../THIRD_PARTY_NOTICES.md)与[来源事实](../../legal/THIRD_PARTY_PROVENANCE.md)。
- 核心引擎只监听本机回环地址；工程只读解析，不修改原始工程。
- 普通发行不开启调试探针；诊断信息不包含工程内容与完整工程路径。
- v0.2.2 已发布为 unsigned prerelease；两 EXE 实测 `NotSigned`/`timestamped=false`，签名不作为本轮目标/成果，不称已签名或正式稳定版。实际包/签名/附件哈希与验证以[发布与证据状态](../../RELEASE_STATUS.md)及 [v0.2.2 公开发行说明](../../RELEASE_NOTES.md)为准；旧 v0.2.1/v0.2.0 历史 EXE 亦 NotSigned。
- 包内第三方声明由 `packaging/windows/make_notices.py` 根据构建 venv 的包元数据生成；公开许可审计与未决项见 [第三方许可审计](../../legal/THIRD_PARTY_LICENSES.md)。
