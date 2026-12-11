#requires -version 5.1
<#
.SYNOPSIS
  Render the launch pack (thin wrapper - the real work is in marketing.py so UTF-8 copy
  survives every console code page).

.EXAMPLE
  .\automation\marketing.ps1
  .\automation\marketing.ps1 -Check       # fail if any {{TOKEN}} is unresolved
#>
[CmdletBinding()]
param([switch]$Check)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$argv = @("automation\marketing.py")
if ($Check) { $argv += "--check" }
python @argv
exit $LASTEXITCODE
