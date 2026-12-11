#requires -version 5.1
<#
.SYNOPSIS
  Scaffold the next tool in the same shape as this one, so publishing stays one command.

.DESCRIPTION
  Copies the reusable parts (build, assets, automation, CI, licence, docs skeleton)
  into ..\<Name>\ and rewrites every "StartupLens"/"StartupLens" reference.

.EXAMPLE
  .\automation\new-tool.ps1 -Name Ffqueue -Tagline "Batch-convert folders with ffmpeg, no command line"
  cd ..\Ffqueue ; .\build.ps1 ; .\automation\publish.ps1
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Name,
    [Parameter(Mandatory = $true)][string]$Tagline,
    [string]$Slug,
    [string]$Description = "",
    [string]$Source = (Split-Path $PSScriptRoot -Parent)
)
$ErrorActionPreference = "Stop"
$Source = (Resolve-Path $Source).Path
if (-not $Slug) { $Slug = $Name.ToLower() }
$dest = Join-Path (Split-Path $Source -Parent) $Name
if (Test-Path $dest) { throw "$dest already exists" }
if (-not $Description) { $Description = $Tagline }

# ---- copy the reusable skeleton
$files = @(
    "LICENSE", ".gitignore",
    "build.ps1",
    "assets\make_icon.py", "assets\make_version.py", "assets\png.py", "assets\shot.py",
    "automation\publish.ps1", "automation\marketing.ps1", "automation\marketing.py",
    "automation\new-tool.ps1",
    ".github\workflows\release.yml"
)
foreach ($f in $files) {
    $from = Join-Path $Source $f
    if (-not (Test-Path $from)) { continue }
    $to = Join-Path $dest $f
    New-Item -ItemType Directory -Force (Split-Path $to -Parent) | Out-Null
    Copy-Item $from $to
}

# ---- fresh tool metadata
$tool = [ordered]@{
    name        = $Name
    slug        = $Slug
    repo        = $Name
    version     = "1.0.0"
    tagline     = $Tagline
    description = $Description
    homepage    = ""
    license     = "MIT"
    platform    = "Windows 10/11 x64"
    author      = $env:USERNAME
    topics      = @($Slug, "windows", "portable", "cli", "windows-11")
    keywords    = @()
    assets      = [ordered]@{
        exe        = "dist/$Name.exe"
        zip        = "dist/$Name-1.0.0-win64.zip"
        sums       = "dist/SHA256SUMS.txt"
        screenshot = "docs/screenshot.png"
    }
}
$tool | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $dest "tool.json") -Encoding UTF8

# ---- rename references in the copied scripts
Get-ChildItem $dest -Recurse -Include *.ps1, *.yml, *.py | ForEach-Object {
    $t = Get-Content $_.FullName -Raw
    $t = $t -replace "StartupLens", $Name -replace "StartupLens", $Slug
    Set-Content $_.FullName $t -Encoding UTF8 -NoNewline
}

# ---- entrypoint + docs skeleton
$app = @"
"""$Name entrypoint - replace with the real implementation."""
import sys
import tkinter as tk
from tkinter import ttk


def main() -> int:
    root = tk.Tk()
    root.title("$Name")
    root.geometry("960x600")
    ttk.Label(root, text="$Name", font=("Segoe UI Semibold", 18)).pack(pady=24)
    ttk.Label(root, text="$Tagline").pack()
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
"@
New-Item -ItemType Directory -Force (Join-Path $dest "tests") | Out-Null
Set-Content (Join-Path $dest "app.py") $app -Encoding UTF8

$readme = @"
# $Name

**$Tagline**

[![Download](../../releases/latest)](../../releases/latest)

> Scaffolded by ``automation\new-tool.ps1`` on $(Get-Date -Format yyyy-MM-dd).
> Replace this section with the real story: what it does, who it is for, why it exists.

## Install

Grab ``$Name.exe`` from [Releases](../../releases/latest). Portable, no installer.

## Why

- TODO: the problem, in one paragraph
- TODO: what makes this different from the obvious alternative

## Usage

TODO: screenshots and three-step quick start.

## License

MIT
"@
Set-Content (Join-Path $dest "README.md") $readme -Encoding UTF8

$changelog = @"
# Changelog

## [1.0.0] - $(Get-Date -Format yyyy-MM-dd)
### Added
- Initial scaffold
"@
Set-Content (Join-Path $dest "CHANGELOG.md") $changelog -Encoding UTF8

Write-Host "scaffolded $Name at $dest" -ForegroundColor Green
Write-Host "next:" -ForegroundColor DarkGray
Write-Host "  cd `"$dest`"" -ForegroundColor DarkGray
Write-Host "  python assets\make_icon.py ; .\build.ps1" -ForegroundColor DarkGray
Write-Host "  .\automation\publish.ps1 -Visibility public" -ForegroundColor DarkGray
