$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $Root

$Version = (& python packaging/version.py get).Trim()
if ($LASTEXITCODE -ne 0 -or -not $Version) {
    throw "Failed to read version from mediasorter/__init__.py"
}

python packaging/prepare_icons.py
if ($LASTEXITCODE -ne 0) { throw "Failed to generate packaging icons" }

python -m PyInstaller --noconfirm --clean --distpath dist --workpath build/pyinstaller packaging/MediaSorter.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

$Source = Join-Path $Root "dist\MediaSorter"
$Exe = Join-Path $Source "MediaSorter.exe"
if (-not (Test-Path $Exe)) { throw "Missing built app: $Exe" }

$Makensis = "${env:ProgramFiles(x86)}\NSIS\makensis.exe"
if (-not (Test-Path $Makensis)) {
    $Cmd = Get-Command makensis.exe -ErrorAction SilentlyContinue
    if ($Cmd) { $Makensis = $Cmd.Source }
}
if (-not (Test-Path $Makensis)) { throw "makensis.exe not found. Install NSIS first." }

$Icon = Join-Path $Root "build\packaging-icons\app_icon.ico"
$Output = Join-Path $Root "dist\MediaSorter-$Version-windows-x64-setup.exe"

& $Makensis "/DVERSION=$Version" "/DSOURCE=$Source" "/DOUTPUT=$Output" "/DICON=$Icon" (Join-Path $Root "packaging\windows\installer.nsi")
if ($LASTEXITCODE -ne 0) { throw "NSIS build failed" }
if (-not (Test-Path $Output)) { throw "Installer not produced: $Output" }

Write-Host "Built $Output"
