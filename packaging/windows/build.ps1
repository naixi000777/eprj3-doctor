# EPRJ3 Doctor Studio Windows x64 portable build (repeatable, no admin required).
# PRE-INTEGRATION stage: builds from the competition-final integration worktree.
# Usage (from the integration worktree root; <LAB_DIR> = integration experiment dir, not shipped):
#   pwsh -File packaging\windows\build.ps1 `
#        -OutDir <LAB_DIR>\build\windows\dist `
#        -VenvDir <LAB_DIR>\build\windows\.venv
#   Options: -BuildTag pre-integration-1  -SkipInstall  -SkipZip
# Defaults keep the legacy layout (repo\dist + packaging\windows\.venv) so the
# script also works standalone; env EPRJ3_BUILD_OUTDIR / EPRJ3_BUILD_VENVDIR override.
# NOTE: this script is intentionally ASCII-only so Windows PowerShell 5.1 parses it
# correctly regardless of file BOM / system code page.
param(
    [string]$BuildTag = "pre-integration-1",
    [string]$OutDir = "",
    [string]$VenvDir = "",
    [switch]$SkipInstall,
    [switch]$SkipZip
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$WIN = $PSScriptRoot
$REPO = (Resolve-Path (Join-Path $WIN "..\..")).Path
# env-first overrides; otherwise relative defaults (no literal machine paths).
if (-not $OutDir -and $env:EPRJ3_BUILD_OUTDIR) { $OutDir = $env:EPRJ3_BUILD_OUTDIR }
if (-not $VenvDir -and $env:EPRJ3_BUILD_VENVDIR) { $VenvDir = $env:EPRJ3_BUILD_VENVDIR }
if (-not $OutDir) { $OutDir = Join-Path $REPO "dist" }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$DIST = (Resolve-Path $OutDir).Path
if (-not $VenvDir) { $VenvDir = Join-Path $WIN ".venv" }
$VENV = $VenvDir
$PY = Join-Path $VENV "Scripts\python.exe"
$VENV_SP = Join-Path $VENV "Lib\site-packages"
$COLLECT_NAME = "EPRJ3-Doctor-Studio-Windows-x64"
$PKG_NAME = $COLLECT_NAME
$PRE_INTEGRATION = [bool]($BuildTag -match "pre-integration")
$CANDIDATE = [bool]($BuildTag -match "competition-candidate")
if ($PRE_INTEGRATION) { $PKG_NAME = "$COLLECT_NAME-PRE-INTEGRATION" }
$PKG = Join-Path $DIST $PKG_NAME
$WORK = Join-Path $DIST "pyinstaller-work"

Write-Host "== EPRJ3 Doctor Studio Windows build ==" -ForegroundColor Cyan
Write-Host "repo: $REPO"
Write-Host "tag: $BuildTag  pre_integration: $PRE_INTEGRATION  candidate: $CANDIDATE"
Write-Host "dist: $DIST"
Write-Host "venv: $VENV"

# 1. Isolated build venv (never inside the source tree when -VenvDir points to lab)
if (-not (Test-Path $PY)) {
    Write-Host "[1/7] create build venv: $VENV"
    python -m venv $VENV
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
}
if (-not $SkipInstall) {
    Write-Host "[1/7] install build deps (isolated venv)"
    & $PY -m pip install --upgrade pip | Out-Null
    & $PY -m pip install -r (Join-Path $WIN "requirements-build.txt")
    if ($LASTEXITCODE -ne 0) { throw "build deps install failed" }
}

# 2. Real build info (base RC3 vs actual build input fingerprint, incl. uncommitted changes)
Write-Host "[2/7] generate build info (traceability)"
& $PY (Join-Path $WIN "make_build_info.py") $BuildTag
if ($LASTEXITCODE -ne 0) { throw "build info generation failed" }

# 3. Icon
Write-Host "[3/7] generate product icon"
& $PY (Join-Path $WIN "assets\make_icon.py")
if ($LASTEXITCODE -ne 0) { throw "icon generation failed" }

# 4. PyInstaller onedir (two EXEs, one COLLECT); work cache stays in OutDir (lab)
Write-Host "[4/7] PyInstaller build (onedir)"
Push-Location $WIN
try {
    & $PY -m PyInstaller --noconfirm --clean --distpath $DIST --workpath $WORK (Join-Path $WIN "eprj3_studio.spec")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
} finally { Pop-Location }

# 4b. PRE-INTEGRATION package dir name (COLLECT name is fixed in the spec)
if ($PKG_NAME -ne $COLLECT_NAME) {
    $collect = Join-Path $DIST $COLLECT_NAME
    if (Test-Path $PKG) {
        # only ever remove a package dir inside our own OutDir
        if ((Resolve-Path $PKG).Path.StartsWith($DIST)) { Remove-Item -Recurse -Force $PKG }
    }
    Rename-Item $collect $PKG_NAME
}

# 5. Assemble package (samples / manual / licenses / PRE-INTEGRATION notice)
Write-Host "[5/7] assemble package"
$samples = Join-Path $PKG "samples"
New-Item -ItemType Directory -Force $samples | Out-Null
Copy-Item -Recurse -Force (Join-Path $REPO "tests\fixtures\typec-breath-led") (Join-Path $samples "typec-breath-led")
Copy-Item -Recurse -Force (Join-Path $REPO "tests\fixtures\sch-pcb-mismatch\project") (Join-Path $samples "sch-pcb-mismatch")
New-Item -ItemType Directory -Force (Join-Path $samples "material-snapshot") | Out-Null
Copy-Item -Force (Join-Path $REPO "docs\rc3\evidence\material-snapshot\lcsc-resistors.json") (Join-Path $samples "material-snapshot\lcsc-resistors.json")
Copy-Item -Force (Join-Path $WIN "docs\SAMPLES_NOTICE.md") (Join-Path $samples "NOTICE.md")
# Chinese user manual + stage notice: copy docs .txt except the non-applicable notice (ASCII script safe).
Get-ChildItem (Join-Path $WIN "docs\*.txt") | Where-Object {
    $n = $_.Name
    if ($PRE_INTEGRATION -and $n -eq "CANDIDATE.txt") { return $false }
    if ($CANDIDATE -and $n -eq "PRE-INTEGRATION.txt") { return $false }
    return $true
} | Copy-Item -Destination $PKG -Force
Copy-Item -Force (Join-Path $REPO "LICENSE") (Join-Path $PKG "LICENSE")
& $PY (Join-Path $WIN "make_notices.py") (Join-Path $PKG "THIRD_PARTY_NOTICES.txt") $VENV_SP
if ($LASTEXITCODE -ne 0) { throw "third-party notices generation failed" }

# 6. SHA256SUMS
Write-Host "[6/7] generate SHA256SUMS.txt"
$shaScript = @'
import hashlib, pathlib, sys
pkg = pathlib.Path(sys.argv[1])
lines = []
for p in sorted(pkg.rglob('*')):
    if p.is_file() and p.name != 'SHA256SUMS.txt':
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        lines.append(f'{h}  {p.relative_to(pkg).as_posix()}')
(pkg / 'SHA256SUMS.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print(f'[sha256] {len(lines)} files')
'@
& $PY -c $shaScript $PKG
if ($LASTEXITCODE -ne 0) { throw "SHA256 generation failed" }

# 7. ZIP + build summary
if (-not $SkipZip) {
    Write-Host "[7/7] pack ZIP"
    $zipScript = @'
import hashlib, json, pathlib, sys, zipfile
dist = pathlib.Path(sys.argv[1]); pkg = pathlib.Path(sys.argv[2]); tag = sys.argv[3]
pre = sys.argv[4] == '1'
cand = sys.argv[5] == '1'
zip_path = dist / f'{pkg.name}.zip'
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted(pkg.rglob('*')):
        if p.is_file():
            z.write(p, p.relative_to(dist).as_posix())
zip_sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
unpacked = sum(p.stat().st_size for p in pkg.rglob('*') if p.is_file())
if pre:
    note = 'PRE-INTEGRATION: not a final candidate; reliability core NOT merged (gate WAITING_INDEPENDENT_ACCEPTANCE).'
elif cand:
    note = 'Unified candidate competition-candidate-1; pending independent technical re-verification; not publicly released.'
else:
    note = ''
summary = {
    'package': pkg.name, 'build_tag': tag,
    'pre_integration': pre, 'candidate': cand,
    'stage_note': note,
    'zip': str(zip_path), 'zip_bytes': zip_path.stat().st_size,
    'zip_sha256': zip_sha, 'unpacked_bytes': unpacked,
}
(dist / 'build-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'[zip] {zip_path} ({zip_path.stat().st_size/1048576:.2f} MB)')
print(f'[zip] sha256={zip_sha}')
print(f'[unpacked] {unpacked/1048576:.2f} MB')
'@
    & $PY -c $zipScript $DIST $PKG $BuildTag $(if ($PRE_INTEGRATION) { '1' } else { '0' }) $(if ($CANDIDATE) { '1' } else { '0' })
    if ($LASTEXITCODE -ne 0) { throw "ZIP packing failed" }
}

Write-Host "== build complete ==" -ForegroundColor Green
Write-Host "package dir: $PKG"
Write-Host "zip: $(Join-Path $DIST ($PKG_NAME + '.zip'))"
