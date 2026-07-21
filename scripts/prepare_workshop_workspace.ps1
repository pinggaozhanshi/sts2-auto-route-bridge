param(
    [string]$GameDirectory = "D:\Steam\steamapps\common\Slay the Spire 2",
    [ValidateSet("Debug", "Release")]
    [string]$Configuration = "Release",
    [string]$PreviewImagePath = "",
    [ValidateSet("private", "public", "unlisted", "friends_only")]
    [string]$Visibility = "private",
    [switch]$SkipGameVersionCheck
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$manifestPath = Join-Path $projectRoot "bridge_mod\Sts2AutoRouteBridge.GameMod\Sts2AutoRouteBridge.json"
$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
$version = [string]$manifest.version

& (Join-Path $PSScriptRoot "package_release.ps1") `
    -GameDirectory $GameDirectory `
    -Configuration $Configuration `
    -SkipGameVersionCheck:$SkipGameVersionCheck
if ($LASTEXITCODE -ne 0) { throw "Release packaging failed" }

$releaseRoot = Join-Path $projectRoot "release"
$workspaceName = "Sts2AutoRouteBridge-Workshop"
$workspace = Join-Path $releaseRoot $workspaceName
$content = Join-Path $workspace "content"
$sourceMod = Join-Path $releaseRoot "Sts2AutoRouteBridge-v$version\Sts2AutoRouteBridge"
$releaseRootFull = [System.IO.Path]::GetFullPath($releaseRoot).TrimEnd('\')
$workspaceFull = [System.IO.Path]::GetFullPath($workspace)
if (-not $workspaceFull.StartsWith("$releaseRootFull\", [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to rebuild a Workshop workspace outside $releaseRootFull"
}

$modIdPath = Join-Path $workspace "mod_id.txt"
$existingModId = if (Test-Path -LiteralPath $modIdPath) {
    (Get-Content -LiteralPath $modIdPath -Raw).Trim()
} else {
    ""
}

if (Test-Path -LiteralPath $workspace) {
    Remove-Item -LiteralPath $workspace -Recurse -Force
}
New-Item -ItemType Directory -Path $content -Force | Out-Null
if (-not [string]::IsNullOrWhiteSpace($existingModId)) {
    Set-Content -LiteralPath $modIdPath -Value $existingModId -Encoding ascii
}
Copy-Item -LiteralPath (Join-Path $sourceMod "Sts2AutoRouteBridge.dll") -Destination $content -Force
Copy-Item -LiteralPath (Join-Path $sourceMod "Sts2AutoRouteBridge.json") -Destination $content -Force

$workshopJson = @{
    title = "STS2 Auto Route Bridge"
    description = "Local route overlay for Slay the Spire 2. Green is recommended, red maximizes campfires then question marks, and blue marks overlap. UI-only and safe for multiplayer clients."
    visibility = $Visibility
    changeNote = "Release ${version}: route-only cleanup, multiplayer-stable toggle positioning, and reliable native path overlays."
    tags = @('Tools & APIs', 'Utility', 'Simplified Chinese', 'English')
    dependencies = @()
    contentDescriptors = @()
    minBranch = $null
    maxBranch = $null
} | ConvertTo-Json -Depth 4
Set-Content -LiteralPath (Join-Path $workspace "workshop.json") -Value $workshopJson -Encoding utf8
Copy-Item -LiteralPath (Join-Path $projectRoot "docs\compatibility.md") -Destination $workspace -Force

if ([string]::IsNullOrWhiteSpace($PreviewImagePath)) {
    Write-Warning "No preview image supplied. Official ModUploader requires image.png smaller than 1 MB."
} else {
    $resolvedImage = (Resolve-Path -LiteralPath $PreviewImagePath).Path
    Copy-Item -LiteralPath $resolvedImage -Destination (Join-Path $workspace "image.png") -Force
}

Write-Host "Created Workshop workspace: $workspace"
Write-Host ('Upload with: ModUploader.exe upload -w "{0}"' -f $workspace)
