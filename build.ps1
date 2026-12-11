# StartupLens - build the single-file Windows exe.
#   .\build.ps1              -> dist\StartupLens.exe + dist\StartupLens-1.0.0.zip + SHA256SUMS.txt
#   .\build.ps1 -Console     -> console build (handy for debugging the CLI)
param(
    [switch]$Console,
    [string]$Version = "1.0.0"
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Get-Command pyinstaller -ErrorAction SilentlyContinue)) {
    python -m pip install --quiet pyinstaller
}
if (-not (Test-Path "assets\icon.ico")) {
    python assets\make_icon.py | Out-Null
}

# stamp the requested version into the resource (generated, never hand-edited)
python assets\make_version.py $Version | Out-Null

$mode = "--console"   # GUI hides its own console; CLI needs a real console for exit codes
$name = if ($Console) { "StartupLens-debug" } else { "StartupLens" }

$pyArgs = @(
    "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", $mode,
    "--name", $name,
    "--icon", "assets\icon.ico",
    "--version-file", "assets\version_info.txt",
    "--exclude-module", "unittest",
    "--exclude-module", "pydoc",
    "--exclude-module", "email",
    "--hidden-import", "startuplens.gui",
    "--hidden-import", "startuplens.cli",
    "--paths", "src",
    "app.py"
)
$log = "build.log"
$p = Start-Process python -ArgumentList $pyArgs -NoNewWindow -Wait -PassThru `
    -RedirectStandardOutput $log -RedirectStandardError "$log.err"
if ($p.ExitCode -ne 0) {
    Get-Content "$log.err" -Tail 20
    throw "pyinstaller failed ($($p.ExitCode))"
}

$exe = "dist\$name.exe"
if (-not (Test-Path $exe)) { throw "missing $exe" }

if (-not $Console) {
    $zip = "dist\StartupLens-$Version-win64.zip"
    if (Test-Path $zip) { Remove-Item $zip -Force }
    Compress-Archive -Path $exe, "LICENSE", "README.md" -DestinationPath $zip -CompressionLevel Optimal
    $sums = @(
        (Get-FileHash $exe -Algorithm SHA256),
        (Get-FileHash $zip -Algorithm SHA256)
    ) | ForEach-Object { "$($_.Hash.ToLower())  $(Split-Path $_.Path -Leaf)" }
    $sums | Set-Content "dist\SHA256SUMS.txt" -Encoding ASCII
    Write-Host ("[ok] {0}  {1:N2} MB" -f $exe, ((Get-Item $exe).Length / 1MB))
    Write-Host ("[ok] {0}  {1:N2} MB" -f $zip, ((Get-Item $zip).Length / 1MB))
    Get-Content "dist\SHA256SUMS.txt" | ForEach-Object { Write-Host "     $_" }
} else {
    Write-Host ("[ok] {0}  {1:N2} MB" -f $exe, ((Get-Item $exe).Length / 1MB))
}
