# GitHub Actions 一键工程体检

两个入口，同一套体检语义（`eprj3-doctor check`，零第三方依赖，Python 3.11）：

| 入口 | 文件 | 触发方式 | 适用场景 |
| --- | --- | --- | --- |
| 本仓库 workflow | [.github/workflows/project-check.yml](../.github/workflows/project-check.yml) | `workflow_dispatch` + `workflow_call` | 本仓库 fixtures 体检；外部仓库复用调用 |
| 外部复制模板 | [templates/github-actions/eprj3-check.yml](../templates/github-actions/eprj3-check.yml) | `push` / `pull_request` + `workflow_dispatch` | 任意工程仓库直接复制接入 |

与现有 [ci.yml](../.github/workflows/ci.yml)（release-verification / upstream-compatibility）相互独立，互不影响。

## 外部仓库最短集成（3 步）

1. 复制 [templates/github-actions/eprj3-check.yml](../templates/github-actions/eprj3-check.yml) 到你的仓库 `.github/workflows/eprj3-check.yml`。
2. 修改文件顶部 `env.PROJECT_PATH` 为你的工程目录（相对仓库根目录，默认 `"."`；也支持 `.eprj3` 索引文件路径）。
3. push / PR 自动触发；或在 Actions 页手动 **Run workflow**（`project_path` input 可临时覆盖路径）。

完成后每次运行都会在 run 页面留下 artifact **eprj3-report**（`report.json` + `report.md`），体检失败也能下载。

也可以不复制文件，直接复用本仓库的可复用 workflow（要求本仓库默认分支已包含该文件）：

```yaml
jobs:
  doctor:
    uses: naixi000777/eprj3-doctor/.github/workflows/project-check.yml@main
    with:
      project_path: path/to/your/project   # 相对你的仓库根目录
      strict: true
      doctor_ref: 6e9be39155794273e3c28d58944543b904e54903
```

注意 `@main` 固定的是 **workflow 定义**的版本，`doctor_ref` 固定的是 **体检器安装**的版本，两者独立。

## inputs 一览

| input | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `project_path` | string | 本仓库 workflow：`tests/fixtures/good-board/project`；外部模板：`"."` | 工程目录或 `.eprj3` 索引文件路径（相对仓库根目录）。外部模板 push/PR 触发时改用 `env.PROJECT_PATH` |
| `strict` | boolean | `false` | 严格模式：存在 warning 也返回非零退出码（见下） |
| `doctor_ref` | string | `6e9be39155794273e3c28d58944543b904e54903`（CC1 产品提交，`competition-rc1` 解引用） | 体检器版本（SHA / tag / branch）；默认一键体检即验收 CC1 |

## strict 语义与退出码传播

- 默认：`error > 0` → 退出码 1 → job 失败；warning 不影响退出码。
- `strict=true`：`warning > 0` 也退出 1（error 判定不变）。
- CLI **先写 `report.json` / `report.md` 再判定退出码**，上传步骤 `if: always()`：check 失败 job 失败，但 artifact 已上传，可下载复盘。
- 路径不存在等用法错误退出码 2，此时可能无报告；`if-no-files-found: warn` 保证 artifact 步骤不掩盖 check 步骤本身的失败。

## 报告下载

- 网页：run 页面底部 **Artifacts → eprj3-report**。
- CLI：`gh run download <run-id> -n eprj3-report -D eprj3-report`（在本仓库目录下可加 `-R naixi000777/eprj3-doctor`）。

## 固定版本依赖说明

- 体检器通过 `pip install git+https://github.com/naixi000777/eprj3-doctor.git@<doctor_ref>` 安装。`.github/workflows/project-check.yml` 的 `workflow_dispatch` 与 `workflow_call` 两处默认值均固定为 CC1 产品提交 `6e9be39155794273e3c28d58944543b904e54903`（与 `competition-rc1` 解引用一致），保证默认运行可复现。
- `templates/github-actions/eprj3-check.yml` 属于计入产品指纹的早期外部接入模板，保留创建时默认引用以保证冻结产物身份不变；复制到外部仓库使用时，请将 `doctor_ref` 显式设为当前 CC1 产品提交 `6e9be39155794273e3c28d58944543b904e54903`，或直接调用上述可复用 workflow 的当前默认值。
- 本仓库 dispatch / 本地复用：`actions/checkout` 也固定 `ref=doctor_ref`，体检器与 fixtures 快照一致；想体检最新代码可把 `doctor_ref` 设为目标分支或 SHA。
- 外部仓库 `workflow_call`：checkout 的是**调用方仓库**（默认调用方 SHA），体检器版本仅由 `doctor_ref` 的 pip 安装固定。
- 本仓库内调用（dispatch / 本地 `uses: ./.github/workflows/project-check.yml`）直接 `pip install .`，安装当前 checkout 的代码。

## 本仓库实测记录

### 早期默认版本历史实测（RC 时期，2026-12-16）

> 历史记录：以下为 RC 时期旧默认引用的实测，仅保留供追溯，不代表 CC1 默认值。当前默认已固定为 CC1 产品提交 `6e9be391…`。

| # | 命令 | 预期 | run id | 实测结论 |
| --- | --- | --- | --- | --- |
| 1 | `gh workflow run project-check.yml -f project_path=tests/fixtures/good-board/project` | success（退出 0），artifact 可下载 | [49738108276](https://github.com/naixi000777/eprj3-doctor/actions/runs/49738108276) | ✅ success；`gh run download` 取得 report.json（`passed=true`，0 findings）+ report.md |
| 2 | `gh workflow run project-check.yml -f project_path=tests/fixtures/sch-pcb-mismatch/project -f strict=true` | failure（2×E005 error，退出 1），artifact 仍可 `gh run download` | [49738139111](https://github.com/naixi000777/eprj3-doctor/actions/runs/49738139111) | ✅ failure：`Run project check` 退出 1、job 失败，`Upload report` 仍 success；artifact 含 E005×2 |

artifact 内容摘要（`gh run download <run-id> -n eprj3-report` 实测下载核验）：

- run 49738108276：`report.json` `summary.passed=true`、`total_findings=0`；`report.md` 1692 B。
- run 49738139111：`report.json` `summary.passed=false`、`error=2 / warning=0`、`by_rule.sch_pcb_consistency=2`，findings 为 E005×2（「PCB 元件 C99 在原理图中没有对应器件」「原理图器件 C3 未出现在 PCB 中」）；`report.md` 2182 B，含 E005 条目。
- 退出码传播验证：run 2 步骤结论 `Run project check=failure`、`Upload report=success`——check 失败 job 失败，但报告已上传可下载。

本地冒烟（PYTHONPATH=src，Python 3.11.9，报告写临时目录）：good-board 退出 0（0 findings）；sch-pcb-mismatch `--strict` 退出 1（error=2, warning=0, rule=sch_pcb_consistency），两份报告均先落盘——与线上实测一致。
