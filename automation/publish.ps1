#requires -version 5.1
<#
.SYNOPSIS
  Publish a tool folder to GitHub: repo metadata -> commit -> push -> build -> tag -> release.

.DESCRIPTION
  One command turns a working folder into a public, downloadable GitHub release.
  Idempotent: re-running pushes a new commit and (with a new -Version) a new release.
  Requires the GitHub CLI, authenticated once with: gh auth login

.EXAMPLE
  .\publish.ps1 -DryRun
  .\publish.ps1 -Visibility public -Version 1.0.0
  .\publish.ps1 -Version 1.0.1 -SkipBuild -Private

.NOTES
  Reads metadata from tool.json (name, slug, repo, version, description, topics, assets).
  Rollback: gh repo delete <owner>/<repo> --yes
#>
[CmdletBinding()]
param(
    [string]$ToolDir = (Split-Path $PSScriptRoot -Parent),
    [ValidateSet("public", "private")][string]$Visibility = "public",
    [string]$Version,
    [switch]$SkipBuild,
    [switch]$SkipRelease,
    [switch]$DryRun,
    [string]$Notes,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
# native stderr must not become a terminating error on Windows PowerShell 5.1
$PSNativeCommandUseErrorActionPreference = $false
Set-Location $ToolDir

function Step($n, $msg) { Write-Host "`n[$n] $msg" -ForegroundColor Cyan }
function Ok($msg)       { Write-Host "  ok  $msg" -ForegroundColor Green }
function Warn($msg)     { Write-Host "  !   $msg" -ForegroundColor Yellow }
function Die($msg)      { Write-Host "  FAIL $msg" -ForegroundColor Red; exit 1 }
function Capture($exe, $argv) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { return (& $exe @argv 2>&1 | Out-String).Trim() } finally { $ErrorActionPreference = $prev }
}
function Test-Cmd($exe, $argv) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    try { & $exe @argv *> $null; return ($LASTEXITCODE -eq 0) } finally { $ErrorActionPreference = $prev }
}
function Run($exe, $argv, [switch]$Quiet) {
    if ($DryRun) { Write-Host "  dry-run: $exe $($argv -join ' ')" -ForegroundColor DarkGray; return "" }
    $out = Capture $exe $argv
    if ($LASTEXITCODE -ne 0) {
        if (-not $Quiet) { $out -split "`n" | ForEach-Object { Write-Host "    $_" -ForegroundColor DarkYellow } }
        throw "$exe failed ($LASTEXITCODE)"
    }
    return $out
}

# ---------------------------------------------------------------- 0. preflight
Step 0 "Preflight"
foreach ($bin in "gh", "git", "python") {
    if (-not (Get-Command $bin -ErrorAction SilentlyContinue)) { Die "$bin is not on PATH" }
}
if (-not (Test-Path "tool.json")) { Die "tool.json not found in $ToolDir" }
$tool = Get-Content tool.json -Raw | ConvertFrom-Json
if (-not $Version) { $Version = $tool.version }
if (-not $DryRun) {
    $auth = Capture gh @("auth", "status")
    if ($auth -notmatch "Logged in") { Die "gh is not authenticated - run: gh auth login" }
    $owner = (Capture gh @("api", "user", "--jq", ".login")).Trim()
} else {
    $owner = "OWNER"
}
$repo = $tool.repo
$tag = "v$Version"
$repoUrl = "https://github.com/$owner/$repo"
Ok "tool=$($tool.name) version=$Version repo=$owner/$repo"
Ok "visibility=$Visibility dry-run=$($DryRun.IsPresent)"

# ---------------------------------------------------------------- 1. gitignore
Step 1 "Housekeeping"
$gitignore = @"
# build output (exe ships as a release asset, never in git)
dist/
build/
*.spec
build.log*
out/
__pycache__/
*.pyc
.venv/
"@
if (-not (Test-Path ".gitignore") -or (Get-Content .gitignore -Raw) -notmatch "dist/") {
    if ($DryRun) { Warn "would write .gitignore" } else { Set-Content .gitignore $gitignore -Encoding UTF8; Ok ".gitignore written" }
}

# ---------------------------------------------------------------- 2. build
Step 2 "Build release artifacts"
if ($SkipBuild) {
    Warn "skipped (-SkipBuild)"
} elseif (Test-Path "build.ps1") {
    if ($DryRun) { Warn "would run .\build.ps1 -Version $Version" }
    else {
        & .\build.ps1 -Version $Version | Out-Host
        if ($LASTEXITCODE -ne 0) { Die "build.ps1 failed" }
        Ok "built"
    }
} else {
    Warn "no build.ps1 - assuming artifacts already exist"
}

$exe = $tool.assets.exe
$zip = $tool.assets.zip -replace $tool.version, $Version
$sums = $tool.assets.sums
foreach ($f in @($exe, $zip, $sums)) {
    if (-not $DryRun -and -not (Test-Path $f)) { Die "missing artifact: $f" }
}
if (-not $DryRun) {
    $mb = [math]::Round((Get-Item $exe).Length / 1MB, 2)
    Ok "$exe ($mb MB)"
    Ok "$zip"
    Ok "$sums"
}

# ---------------------------------------------------------------- 3. git
Step 3 "Commit + push"
if (-not (Test-Path ".git")) {
    Run git @("init", "-q", "-b", "main") | Out-Null
    Ok "git init"
}
$idEmail = if ($DryRun) { "" } else { Capture git @("config", "user.email") }
if (-not $idEmail) {
    if ($DryRun) { Warn "would set local git identity" }
    else {
        Run git @("config", "user.email", "$owner@users.noreply.github.com") | Out-Null
        Run git @("config", "user.name", $owner) | Out-Null
        Ok "local git identity set to $owner"
    }
}
Run git @("add", "-A") | Out-Null
$dirty = if ($DryRun) { "(dry-run)" } else { Capture git @("status", "--porcelain") }
if ($dirty) {
    Run git @("commit", "-q", "-m", "release: $($tool.name) $Version") | Out-Null
    Ok "committed $(($dirty -split "`n").Count) changed paths"
} else {
    Ok "nothing to commit"
}

$repoExists = $false
if (-not $DryRun) {
    $repoExists = Test-Cmd gh @("repo", "view", "$owner/$repo", "--json", "name")
}
if (-not $repoExists) {
    Run gh @("repo", "create", "$owner/$repo", "--$Visibility", "--source", ".",
             "--remote", "origin", "--push", "--description", $tool.description) | Out-Null
    Ok "repo created and pushed"
} else {
    $hasRemote = if ($DryRun) { $false } else { (Capture git @("remote")).Length -gt 0 }
    if (-not $hasRemote) { Run git @("remote", "add", "origin", "$repoUrl.git") | Out-Null }
    Run git @("push", "-u", "origin", "main") | Out-Null
    Ok "pushed to existing repo"
}

# ---------------------------------------------------------------- 4. metadata
Step 4 "Repo metadata (description, homepage, topics)"
if ($DryRun) {
    Warn "description/topics will be applied to the real repo on a live run"
}
Run gh @("repo", "edit", "$owner/$repo", "--description", $tool.description) | Out-Null
$topicArgs = @("repo", "edit", "$owner/$repo")
foreach ($t in $tool.topics) { $topicArgs += @("--add-topic", $t) }
Run gh @($topicArgs) | Out-Null
if ($tool.homepage) { Run gh @("repo", "edit", "$owner/$repo", "--homepage", $tool.homepage) | Out-Null }
Ok "description + $($tool.topics.Count) topics set"

# ---------------------------------------------------------------- 5. release
Step 5 "Tag + release"
if ($SkipRelease) {
    Warn "skipped (-SkipRelease)"
} else {
    $exists = $false
    if (-not $DryRun) {
        $exists = Test-Cmd gh @("release", "view", $tag, "--repo", "$owner/$repo")
    }
    if ($exists -and -not $Force) { Warn "release $tag already exists - bump -Version or pass -Force" }
    else {
        if ($Notes -and (Test-Path $Notes)) { $notesText = Get-Content $Notes -Raw }
        elseif (Test-Path "CHANGELOG.md") { $notesText = (Get-Content CHANGELOG.md -Raw) }
        else { $notesText = "$($tool.name) $Version" }
        $notesFile = Join-Path $env:TEMP "$($tool.slug)-$tag-notes.md"
        if (-not $DryRun) { Set-Content $notesFile $notesText -Encoding UTF8 }

        Run git @("tag", "-fa", $tag, "-m", "$($tool.name) $Version") | Out-Null
        Run git @("push", "-f", "origin", $tag) | Out-Null
        if ($exists) { Run gh @("release", "delete", $tag, "--repo", "$owner/$repo", "--yes") | Out-Null }
        Run gh @("release", "create", $tag,
                 "$exe", "$zip", "$sums",
                 "--repo", "$owner/$repo",
                 "--title", "$($tool.name) $Version",
                 "--notes-file", $notesFile) | Out-Null
        Ok "release $tag published"
    }
}

# ---------------------------------------------------------------- 6. verify
Step 6 "Verify"
if ($DryRun) {
    Warn "dry run - verify steps skipped"
} else {
    $assetsJson = Capture gh @("release", "view", $tag, "--repo", "$owner/$repo", "--json", "assets")
    $assets = ($assetsJson | ConvertFrom-Json).assets
    Ok "assets: " + (($assets | ForEach-Object { "$($_.name) $([math]::Round($_.size/1KB)) KB" }) -join ", ")
    $exeAsset = $assets | Where-Object { $_.name -like "*.exe" } | Select-Object -First 1
    if ($exeAsset) { Ok "exe on release: $([math]::Round($exeAsset.size/1MB,2)) MB" }
    $topicsJson = Capture gh @("repo", "view", "$owner/$repo", "--json", "repositoryTopics")
    $topicNames = (($topicsJson | ConvertFrom-Json).repositoryTopics | ForEach-Object { $_.name }) -join ","
    Ok "topics: $topicNames"
}

Write-Host "`n$($tool.name) $Version is live: $repoUrl/releases/tag/$tag" -ForegroundColor Cyan
Write-Host "Next: run automation\marketing.ps1 to regenerate the launch pack." -ForegroundColor DarkGray
