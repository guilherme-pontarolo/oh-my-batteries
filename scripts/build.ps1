# Builds dist\OhMyBatteries\ and, if Inno Setup is installed, installer\Output\OhMyBatteries-Setup-<version>.exe
$ErrorActionPreference = "Continue"  # native tools log to stderr; we check $LASTEXITCODE
Set-Location (Split-Path $PSScriptRoot -Parent)
$py = if ($env:PYTHON) { $env:PYTHON } elseif (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
          "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc -and $env:GITHUB_ACTIONS) {
    Write-Error "Inno Setup (ISCC.exe) not found: a release must include the installer."
    exit 1
}

& $py scripts/make_icon.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $py -m PyInstaller --noconfirm oh-my-batteries.spec
if ($LASTEXITCODE) { exit $LASTEXITCODE }
if (-not (Test-Path dist\OhMyBatteries\_internal\hid*.pyd)) {
    Write-Error "hidapi is missing from the build: the app would crash at startup."
    exit 1
}

$version = (& $py -c "import oh_my_batteries; print(oh_my_batteries.__version__)").Trim()
if ($iscc) {
    & $iscc "/DAppVersion=$version" installer\oh-my-batteries.iss
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} else {
    Write-Host "Inno Setup not found: skipping the installer."
}
