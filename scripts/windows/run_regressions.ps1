# Run the migrated Windows acceptance + regression suite against a built package.
# PRE-INTEGRATION orchestrator: isolates app data under the results dir, points
# evidence to lab/test-results/windows, and records every script's real exit code.
# Usage:
#   pwsh -File scripts\windows\run_regressions.ps1
#   Options: -PkgDir <dir> -ResultsDir <dir> -Python <exe> -ExpectTag <tag> -Only <name>
param(
    [string]$RepoRoot = "",
    [string]$PkgDir = "",
    [string]$ResultsDir = "",
    [string]$Python = "python",
    [string]$ExpectTag = "pre-integration-1",
    [string]$Only = ""
)
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

if (-not $RepoRoot) { $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path }
$RepoRoot = (Resolve-Path $RepoRoot).Path
# 整合实验目录由仓库相对推导（不出现字面机器前缀）；显式 -PkgDir/-ResultsDir 优先。
$LabDir = Join-Path (Split-Path $RepoRoot -Parent) "final-integration-lab"
if (-not $PkgDir) {
    $PkgDir = Join-Path $LabDir "build\windows\dist\EPRJ3-Doctor-Studio-Windows-x64-PRE-INTEGRATION"
}
if (-not $ResultsDir) { $ResultsDir = Join-Path $LabDir "test-results\windows" }
$PkgDir = (Resolve-Path $PkgDir).Path
New-Item -ItemType Directory -Force $ResultsDir | Out-Null
$ResultsDir = (Resolve-Path $ResultsDir).Path
$logs = Join-Path $ResultsDir "logs"
New-Item -ItemType Directory -Force $logs | Out-Null

# Isolate the app's user-data dir (reports/workspaces/run/edge-profile) into lab.
$env:LOCALAPPDATA = Join-Path $ResultsDir "appdata-local"
New-Item -ItemType Directory -Force $env:LOCALAPPDATA | Out-Null
$env:EPRJ3_WIN_REPO = $RepoRoot
$env:EPRJ3_WIN_PKG = $PkgDir
$env:EPRJ3_WIN_EVID = $ResultsDir
$env:EPRJ3_WIN_EXPECT_TAG = $ExpectTag
# never leak a debug flag into the suite baseline (scripts opt in per-child)
Remove-Item Env:EPRJ3_STUDIO_DEBUG -ErrorAction SilentlyContinue
# python stdout is piped (GBK locale) -> force UTF-8 so CJK/check marks survive
$env:PYTHONIOENCODING = "utf-8"

Write-Host "== Windows PRE-INTEGRATION regression suite ==" -ForegroundColor Cyan
Write-Host "repo: $RepoRoot"
Write-Host "pkg:  $PkgDir"
Write-Host "evid: $ResultsDir"
Write-Host "appdata(local): $env:LOCALAPPDATA"

$scripts = @(
    @{ name = "acceptance";     file = "acceptance_run.py" },
    @{ name = "regression-win2"; file = "regression_win2.py" },
    @{ name = "regression-win3"; file = "regression_win3.py" },
    @{ name = "regression-win4"; file = "regression_win4.py" },
    @{ name = "regression-win5"; file = "regression_win5.py" }
)
$summary = @()
foreach ($s in $scripts) {
    if ($Only -and $s.name -ne $Only) { continue }
    $path = Join-Path $PSScriptRoot $s.file
    $log = Join-Path $logs ($s.name + ".log")
    Write-Host "`n--- $($s.name) ---" -ForegroundColor Yellow
    $t0 = Get-Date
    & $Python $path 2>&1 | Tee-Object -FilePath $log
    $code = $LASTEXITCODE
    $dt = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
    Write-Host "--- $($s.name): exit=$code ($dt s) ---"
    $summary += @{ name = $s.name; script = $path; exit_code = $code; seconds = $dt; log = $log }
}
$out = @{
    stage = "PRE-INTEGRATION"
    expect_tag = $ExpectTag
    package = $PkgDir
    repo = $RepoRoot
    results_dir = $ResultsDir
    finished_at = (Get-Date).ToString("yyyy-MM-ddTHH:mm:sszzz")
    runs = $summary
}
$json = $out | ConvertTo-Json -Depth 5
[System.IO.File]::WriteAllText((Join-Path $ResultsDir "suite-summary.json"), $json, [System.Text.UTF8Encoding]::new($false))
$failed = @($summary | Where-Object { $_.exit_code -ne 0 })
Write-Host "`n== suite done: $($summary.Count) runs, failed=$($failed.Count) ==" -ForegroundColor $(if ($failed.Count) { 'Red' } else { 'Green' })
exit $(if ($failed.Count) { 1 } else { 0 })
