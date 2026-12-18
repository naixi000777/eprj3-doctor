# EPRJ3 Doctor Studio Windows x64 portable build (repeatable, no admin required).
# Hardened build: pinned/verified Python toolchain, no pip self-upgrade, staged
# metadata outside the source checkout, PE version resources, optional real
# Authenticode signing, package SHA256 verification and external build summary.
#
# Usage (default -BuildTag is release-<package __version__>, e.g. release-0.4.0):
#   powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1 `
#       -OutDir <LAB_DIR>\dist -VenvDir <LAB_DIR>\.venv -BuildDir <LAB_DIR>\build
# Defaults live under %TEMP%\eprj3-doctor-build\windows and never inside repo.
# Options: -SkipInstall -SkipZip -PythonExe <path-to-pinned-python>
# Signing is OPTIONAL and never automatic: -Sign -CertThumbprint <thumbprint>
# [-TimestampUrl <RFC3161-url>] uses a CurrentUser\My code-signing certificate
# with private key and refuses missing cert, failed timestamp, or invalid result.
# NOTE: ASCII-only so Windows PowerShell 5.1 parses it regardless of BOM/codepage.
param(
    [string]$BuildTag = "",
    [string]$OutDir = "",
    [string]$VenvDir = "",
    [string]$BuildDir = "",
    [string]$PythonExe = "",
    [switch]$SkipInstall,
    [switch]$SkipZip,
    [switch]$Sign,
    [string]$CertThumbprint = "",
    [string]$TimestampUrl = "http://timestamp.digicert.com"
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$WIN = $PSScriptRoot
$REPO = (Resolve-Path (Join-Path $WIN "..\..")).Path
$REPO = [System.IO.Path]::GetFullPath($REPO)

function Get-NormalPath([string]$PathValue) {
    $full = [System.IO.Path]::GetFullPath($PathValue)
    if ($full.Length -gt 3) { $full = $full.TrimEnd('\', '/') }
    return $full
}

function Test-PathWithin([string]$Candidate, [string]$Root) {
    $c = Get-NormalPath $Candidate
    $r = Get-NormalPath $Root
    $cmp = [System.StringComparison]::OrdinalIgnoreCase
    if ($c.Equals($r, $cmp)) { return $true }
    $prefix = $r.TrimEnd('\') + '\'
    return $c.StartsWith($prefix, $cmp)
}

function Assert-SafeBuildDir([string]$PathValue, [string]$Label) {
    $full = Get-NormalPath $PathValue
    $root = [System.IO.Path]::GetPathRoot($full)
    if ($full -eq $root.TrimEnd('\', '/') -or $full -eq $root) {
        throw "$Label must not be a drive/filesystem root: $full"
    }
    if (Test-PathWithin $full $REPO) {
        throw "$Label must be outside the source repository: $full"
    }
    $probe = $full
    while ($probe -and -not (Test-Path -LiteralPath $probe)) {
        $parent = Split-Path -Path $probe -Parent
        if (-not $parent -or $parent -eq $probe) { break }
        $probe = $parent
    }
    if ($probe -and (Test-Path -LiteralPath $probe)) {
        $item = Get-Item -LiteralPath $probe -Force
        if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            throw "$Label has a symlink/reparse-point path component: $probe"
        }
        $real = (Resolve-Path -LiteralPath $probe).Path
        if (Test-PathWithin $real $REPO) {
            throw "$Label resolves inside the source repository: $real"
        }
    }
    return $full
}

# Default to the current package release (derived from __version__), never a
# historical pre-integration/competition-candidate label.
if (-not $BuildTag) {
    $initPy = Join-Path $REPO "src\eprj3_doctor\__init__.py"
    $initText = Get-Content -LiteralPath $initPy -Raw -Encoding UTF8
    $versionMatch = [regex]::Match($initText, '(?m)^__version__\s*=\s*"([^"]+)"')
    if (-not $versionMatch.Success) { throw "cannot read __version__ from $initPy" }
    $BuildTag = "release-" + $versionMatch.Groups[1].Value.Trim()
}
if ($BuildTag -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$') {
    throw "BuildTag must match [A-Za-z0-9][A-Za-z0-9._-]{0,79}"
}

$BUILD_BASE = Join-Path ([System.IO.Path]::GetTempPath()) "eprj3-doctor-build\windows"
if (-not $OutDir -and $env:EPRJ3_BUILD_OUTDIR) { $OutDir = $env:EPRJ3_BUILD_OUTDIR }
if (-not $VenvDir -and $env:EPRJ3_BUILD_VENVDIR) { $VenvDir = $env:EPRJ3_BUILD_VENVDIR }
if (-not $BuildDir -and $env:EPRJ3_BUILD_DIR) { $BuildDir = $env:EPRJ3_BUILD_DIR }
if (-not $OutDir) { $OutDir = Join-Path $BUILD_BASE "dist" }
if (-not $VenvDir) { $VenvDir = Join-Path $BUILD_BASE "venv" }
if (-not $BuildDir) { $BuildDir = Join-Path $BUILD_BASE "work" }

$DIST = Assert-SafeBuildDir $OutDir "OutDir"
$VENV = Assert-SafeBuildDir $VenvDir "VenvDir"
$BUILD_ROOT = Assert-SafeBuildDir $BuildDir "BuildDir"
$PY = Join-Path $VENV "Scripts\python.exe"
$VENV_SP = Join-Path $VENV "Lib\site-packages"
$COLLECT_NAME = "EPRJ3-Doctor-Studio-Windows-x64"
$PKG_NAME = $COLLECT_NAME
$PRE_INTEGRATION = [bool]($BuildTag -match "pre-integration")
$CANDIDATE = [bool]($BuildTag -match "competition-candidate")
if ($PRE_INTEGRATION) { $PKG_NAME = "$COLLECT_NAME-PRE-INTEGRATION" }
$PKG = Join-Path $DIST $PKG_NAME

Write-Host "== EPRJ3 Doctor Studio Windows build ==" -ForegroundColor Cyan
Write-Host "repo: $REPO"
Write-Host "tag: $BuildTag  pre_integration: $PRE_INTEGRATION  candidate: $CANDIDATE"
Write-Host "dist: $DIST"
Write-Host "venv: $VENV"
Write-Host "build dir: $BUILD_ROOT"

$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"

# 0. Verify pinned host Python and lock/requirements agreement before creating anything.
if (-not $PythonExe -and $env:EPRJ3_BUILD_PYTHON) { $PythonExe = $env:EPRJ3_BUILD_PYTHON }
if (-not $PythonExe) { $PythonExe = "python" }
$hostCmd = Get-Command $PythonExe -ErrorAction SilentlyContinue
if (-not $hostCmd) { throw "Pinned Python interpreter not found: $PythonExe" }
$HOST_PY = $hostCmd.Source
if (-not $HOST_PY) { $HOST_PY = $hostCmd.Path }
& $HOST_PY (Join-Path $WIN "check_toolchain.py") --requirements
if ($LASTEXITCODE -ne 0) { throw "toolchain lock/requirements verification failed" }
& $HOST_PY (Join-Path $WIN "check_toolchain.py") --python-only
if ($LASTEXITCODE -ne 0) { throw "host Python version mismatch (see toolchain-lock.json)" }

New-Item -ItemType Directory -Force -Path $DIST | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path -Path $VENV -Parent) | Out-Null
New-Item -ItemType Directory -Force -Path $BUILD_ROOT | Out-Null

# 1. Isolated venv: never auto-upgrade pip on every build; install exact pins only.
if (-not (Test-Path -LiteralPath $PY)) {
    Write-Host "[1/8] create build venv: $VENV"
    & $HOST_PY -m venv $VENV
    if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
}
if (-not $SkipInstall) {
    Write-Host "[1/8] install exact pinned build deps (no pip self-upgrade)"
    & $PY -m pip install --disable-pip-version-check --no-input --no-cache-dir -r (Join-Path $WIN "requirements-build.txt")
    if ($LASTEXITCODE -ne 0) { throw "build deps install failed" }
}
& $PY (Join-Path $WIN "check_toolchain.py") --requirements
if ($LASTEXITCODE -ne 0) { throw "toolchain lock/requirements verification failed" }
& $PY (Join-Path $WIN "check_toolchain.py") --installed
if ($LASTEXITCODE -ne 0) { throw "installed build toolchain does not match toolchain-lock.json" }

# 2. Fresh run-specific staging directory outside the source tree.
$STAMP = [DateTime]::UtcNow.ToString("yyyyMMdd-HHmmss")
$RUN_DIR = Join-Path $BUILD_ROOT ("run-" + $STAMP + "-" + $PID)
$seq = 1
while (Test-Path -LiteralPath $RUN_DIR) {
    $RUN_DIR = Join-Path $BUILD_ROOT ("run-" + $STAMP + "-" + $PID + "-" + $seq)
    $seq++
}
$STAGE = Join-Path $RUN_DIR "stage"
$ASSET_STAGE = Join-Path $STAGE "assets"
$VERSION_STAGE = Join-Path $STAGE "version"
$WORK = Join-Path $RUN_DIR "pyinstaller-work"
New-Item -ItemType Directory -Force -Path $ASSET_STAGE, $VERSION_STAGE, $WORK | Out-Null

# 3. Build info + per-run input manifest (written only into staging).
Write-Host "[2/8] generate build info and input manifest (staging)"
$BUILD_INFO = Join-Path $STAGE "_build_info.json"
& $PY (Join-Path $WIN "make_build_info.py") $BuildTag --out $BUILD_INFO
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $BUILD_INFO -PathType Leaf)) { throw "build info generation failed" }

# 4. Icon and PE version-resource sources into staging (source assets untouched).
Write-Host "[3/8] generate icon and PE version resources (staging)"
& $PY (Join-Path $WIN "assets\make_icon.py") --out-dir $ASSET_STAGE
if ($LASTEXITCODE -ne 0) { throw "icon generation failed" }
$ICON = Join-Path $ASSET_STAGE "app.ico"
if (-not (Test-Path -LiteralPath $ICON -PathType Leaf)) { throw "staged icon missing" }
& $PY (Join-Path $WIN "make_version_info.py") --build-tag $BuildTag --out-dir $VERSION_STAGE
if ($LASTEXITCODE -ne 0) { throw "PE version resource generation failed" }
$GUI_VERSION_FILE = Join-Path $VERSION_STAGE "version_gui.txt"
$CLI_VERSION_FILE = Join-Path $VERSION_STAGE "version_cli.txt"
foreach ($vf in @($GUI_VERSION_FILE, $CLI_VERSION_FILE)) {
    if (-not (Test-Path -LiteralPath $vf -PathType Leaf)) { throw "version resource file missing: $vf" }
}

# 5. PyInstaller onedir: all inputs read from verified staging + pinned venv.
Write-Host "[4/8] PyInstaller build (onedir, external work path)"
$env:EPRJ3_BUILD_STAGING = $STAGE
$env:EPRJ3_BUILD_INFO = $BUILD_INFO
$env:EPRJ3_BUILD_ICON = $ICON
$env:EPRJ3_GUI_VERSION_FILE = $GUI_VERSION_FILE
$env:EPRJ3_CLI_VERSION_FILE = $CLI_VERSION_FILE
Push-Location $WIN
try {
    & $PY -m PyInstaller --noconfirm --clean --distpath $DIST --workpath $WORK (Join-Path $WIN "eprj3_studio.spec")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
} finally { Pop-Location }

# 5b. Stage-specific package directory name; all removals are strictly bounded by OutDir.
if ($PKG_NAME -ne $COLLECT_NAME) {
    $collect = Join-Path $DIST $COLLECT_NAME
    if (-not (Test-Path -LiteralPath $collect -PathType Container)) { throw "PyInstaller COLLECT directory missing: $collect" }
    if (Test-Path -LiteralPath $PKG) {
        $pkgFull = (Resolve-Path -LiteralPath $PKG).Path
        if (-not (Test-PathWithin $pkgFull $DIST) -or (Test-PathWithin $pkgFull $REPO)) {
            throw "refusing to remove package directory outside OutDir boundary: $pkgFull"
        }
        $pkgItem = Get-Item -LiteralPath $pkgFull -Force
        if ($pkgItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) {
            throw "refusing to remove reparse-point package directory: $pkgFull"
        }
        Remove-Item -LiteralPath $pkgFull -Recurse -Force
    }
    Rename-Item -LiteralPath $collect -NewName $PKG_NAME
}
if (-not (Test-Path -LiteralPath $PKG -PathType Container)) { throw "package directory missing after PyInstaller: $PKG" }
$GUI_EXE_NAME = "EPRJ3 Doctor Studio.exe"
$CLI_EXE_NAME = "eprj3-doctor.exe"

# 6. Assemble package (samples / manual / licenses / notices).
Write-Host "[5/8] assemble package and record PE/signature status"
$samples = Join-Path $PKG "samples"
New-Item -ItemType Directory -Force -Path $samples | Out-Null
Copy-Item -Recurse -Force (Join-Path $REPO "tests\fixtures\typec-breath-led") (Join-Path $samples "typec-breath-led")
Copy-Item -Recurse -Force (Join-Path $REPO "tests\fixtures\sch-pcb-mismatch\project") (Join-Path $samples "sch-pcb-mismatch")
New-Item -ItemType Directory -Force -Path (Join-Path $samples "material-snapshot") | Out-Null
Copy-Item -Force (Join-Path $REPO "docs\rc3\evidence\material-snapshot\lcsc-resistors.json") (Join-Path $samples "material-snapshot\lcsc-resistors.json")
Copy-Item -Force (Join-Path $WIN "docs\SAMPLES_NOTICE.md") (Join-Path $samples "NOTICE.md")
Get-ChildItem (Join-Path $WIN "docs\*.txt") | Where-Object {
    $n = $_.Name
    if ($PRE_INTEGRATION -and $n -eq "CANDIDATE.txt") { return $false }
    # Ordinary releases (including release-<version>) and historical candidate
    # builds ship only CANDIDATE.txt; never include the obsolete pre-integration
    # notice that claims WAITING_INDEPENDENT_ACCEPTANCE.
    if (-not $PRE_INTEGRATION -and $n -eq "PRE-INTEGRATION.txt") { return $false }
    return $true
} | Copy-Item -Destination $PKG -Force
Copy-Item -Force (Join-Path $REPO "LICENSE") (Join-Path $PKG "LICENSE")
& $PY (Join-Path $WIN "make_notices.py") (Join-Path $PKG "THIRD_PARTY_NOTICES.txt") $VENV_SP
if ($LASTEXITCODE -ne 0) { throw "third-party notices generation failed" }

foreach ($exeName in @($GUI_EXE_NAME, $CLI_EXE_NAME)) {
    if (-not (Test-Path -LiteralPath (Join-Path $PKG $exeName) -PathType Leaf)) { throw "expected EXE missing: $exeName" }
}

# 7. Optional Authenticode signing. Never auto-select a random/dev certificate;
#    without -Sign the build stays explicitly unsigned and says so in summary.
if ($Sign) {
    if (-not $CertThumbprint -and $env:EPRJ3_SIGN_CERT_THUMBPRINT) { $CertThumbprint = $env:EPRJ3_SIGN_CERT_THUMBPRINT }
    if (-not $CertThumbprint) { throw "-Sign requires an explicit release code-signing certificate thumbprint" }
    if (-not $TimestampUrl -or $TimestampUrl -notmatch '^https?://') { throw "-Sign requires an RFC3161 timestamp URL (http/https)" }
    $normalizedThumb = ($CertThumbprint -replace '\s', '').ToUpperInvariant()
    $cert = Get-ChildItem -Path Cert:\CurrentUser\My -CodeSigningCert | Where-Object { $_.Thumbprint -eq $normalizedThumb } | Select-Object -First 1
    if (-not $cert) { throw "code-signing certificate with codeSigning EKU not found in CurrentUser\My: $normalizedThumb" }
    if (-not $cert.HasPrivateKey) { throw "code-signing certificate has no private key: $normalizedThumb" }
    if ($cert.NotAfter -lt (Get-Date) -or $cert.NotBefore -gt (Get-Date)) { throw "code-signing certificate is not currently valid: $normalizedThumb" }
    $signtoolCmd = Get-Command signtool.exe -ErrorAction SilentlyContinue
    $signtool = if ($signtoolCmd) { $signtoolCmd.Source } else { $null }
    if (-not $signtool) {
        $kitsRoot = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin"
        $candidate = Get-ChildItem -Path $kitsRoot -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending | ForEach-Object {
            Join-Path $_.FullName "x64\signtool.exe"
        } | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
        $signtool = $candidate
    }
    if (-not $signtool) { throw "signtool.exe not found (Windows SDK signing tools required for -Sign)" }
    Write-Host "[6/8] sign both shipped EXEs with explicit certificate + RFC3161 timestamp"
    foreach ($exeName in @($GUI_EXE_NAME, $CLI_EXE_NAME)) {
        $exePath = Join-Path $PKG $exeName
        & $signtool sign /sha1 $cert.Thumbprint /s My /fd sha256 /tr $TimestampUrl /td sha256 $exePath
        if ($LASTEXITCODE -ne 0) { throw "Authenticode signing or timestamping failed: $exeName" }
        $sigCheck = Get-AuthenticodeSignature -LiteralPath $exePath
        if ($sigCheck.Status -ne "Valid") { throw "Authenticode verification did not return Valid for ${exeName}: $($sigCheck.Status)" }
        if (-not $sigCheck.TimeStamperCertificate) { throw "missing trusted RFC3161 timestamp countersignature: $exeName" }
    }
}

$SIG_STATUS_PATH = Join-Path $STAGE "signature-status.json"
$sigRecords = @()
foreach ($exeName in @($GUI_EXE_NAME, $CLI_EXE_NAME)) {
    $sigInfo = Get-AuthenticodeSignature -LiteralPath (Join-Path $PKG $exeName)
    $signer = $null
    if ($sigInfo.SignerCertificate) { $signer = $sigInfo.SignerCertificate.Subject }
    $sigRecords += [pscustomobject]@{
        file = $exeName
        status = $sigInfo.Status.ToString()
        signer = $signer
        timestamped = [bool]($null -ne $sigInfo.TimeStamperCertificate)
        timestamp_utc = $(if ($sigInfo.TimeStamperCertificate) { $sigInfo.TimeStamperCertificate.NotBefore.ToUniversalTime().ToString("o") } else { $null })
    }
}
$sigRecords | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $SIG_STATUS_PATH -Encoding UTF8

# 8. SHA256SUMS + independent manifest/package verification.
Write-Host "[7/8] generate SHA256SUMS.txt and independently verify manifest/package"
$shaScript = @'
import hashlib, pathlib, sys
pkg = pathlib.Path(sys.argv[1]).resolve(strict=True)
lines = []
for p in sorted(pkg.rglob('*')):
    if p.is_file() and p.name != 'SHA256SUMS.txt':
        if not p.resolve().is_relative_to(pkg):
            raise SystemExit(f'package member escapes package dir: {p}')
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        lines.append(f'{h}  {p.relative_to(pkg).as_posix()}')
(pkg / 'SHA256SUMS.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print(f'[sha256] {len(lines)} files')
'@
& $PY -c $shaScript $PKG
if ($LASTEXITCODE -ne 0) { throw "SHA256 generation failed" }
& $PY (Join-Path $WIN "verify_build.py") --package-dir $PKG --source-root $REPO
if ($LASTEXITCODE -ne 0) { throw "independent build manifest/package verification failed" }

# 9. Reproducible-input ZIP + external build summary (including honest signature state).
if (-not $SkipZip) {
    Write-Host "[8/8] pack deterministic-entry ZIP and write build-summary.json"
    $zipScript = @'
import hashlib, json, pathlib, sys, zipfile
dist = pathlib.Path(sys.argv[1]).resolve(strict=True)
pkg = pathlib.Path(sys.argv[2]).resolve(strict=True)
tag = sys.argv[3]
pre = sys.argv[4] == '1'
cand = sys.argv[5] == '1'
sig_path = pathlib.Path(sys.argv[6])
if not pkg.is_relative_to(dist):
    raise SystemExit('package is outside OutDir')
zip_path = dist / f'{pkg.name}.zip'
if not zip_path.resolve().is_relative_to(dist):
    raise SystemExit('zip path escapes OutDir')
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted(pkg.rglob('*')):
        if p.is_file():
            rel = p.relative_to(dist).as_posix()
            info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
zip_sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
unpacked = sum(p.stat().st_size for p in pkg.rglob('*') if p.is_file())
if pre:
    note = 'PRE-INTEGRATION: not a final candidate; reliability core NOT merged (gate WAITING_INDEPENDENT_ACCEPTANCE).'
elif cand:
    note = 'Unified candidate competition-candidate-1; pending independent technical re-verification; not publicly released.'
else:
    note = ''
signatures = json.loads(sig_path.read_text(encoding='utf-8-sig')) if sig_path.is_file() else []
if isinstance(signatures, dict):
    signatures = [signatures]
all_valid = bool(signatures) and all(r.get('status') == 'Valid' for r in signatures)
all_timestamped = bool(signatures) and all(bool(r.get('timestamped')) for r in signatures)
bi = json.loads((pkg / '_internal' / '_build_info.json').read_text(encoding='utf-8-sig'))
summary = {
    'package': pkg.name, 'build_tag': tag,
    'pre_integration': pre, 'candidate': cand,
    'stage_note': note,
    'zip': str(zip_path), 'zip_bytes': zip_path.stat().st_size,
    'zip_sha256': zip_sha, 'unpacked_bytes': unpacked,
    'zip_member_timestamps': 'fixed-1980-01-01',
    'input_fingerprint': bi.get('input_fingerprint'),
    'input_files': bi.get('input_files'),
    'core_version': bi.get('core_version'),
    'python': bi.get('python'),
    'pyinstaller': bi.get('pyinstaller'),
    'signature_requested': any(r.get('status') not in ('NotSigned', None) for r in signatures),
    'signature_status': signatures,
    'all_authenticode_valid': all_valid,
    'all_timestamped': all_timestamped,
    'release_signature_note': 'Valid means local Authenticode chain validation; public trust depends on the signer certificate and timestamp authority.',
}
(dist / 'build-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'[zip] {zip_path} ({zip_path.stat().st_size/1048576:.2f} MB)')
print(f'[zip] sha256={zip_sha}')
print('[signature] ' + ', '.join('{0}={1}/timestamped={2}'.format(r.get('file'), r.get('status'), r.get('timestamped')) for r in signatures))
'@
    & $PY -c $zipScript $DIST $PKG $BuildTag $(if ($PRE_INTEGRATION) { '1' } else { '0' }) $(if ($CANDIDATE) { '1' } else { '0' }) $SIG_STATUS_PATH
    if ($LASTEXITCODE -ne 0) { throw "ZIP packing failed" }
}

Write-Host "== build complete ==" -ForegroundColor Green
Write-Host "package dir: $PKG"
if (-not $SkipZip) { Write-Host "zip: $(Join-Path $DIST ($PKG_NAME + '.zip'))" }
Write-Host "build staging: $RUN_DIR"
Write-Host "signature state recorded at: $SIG_STATUS_PATH"
