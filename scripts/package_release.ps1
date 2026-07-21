param(
    [string]$GameDirectory = "D:\Steam\steamapps\common\Slay the Spire 2",
    [ValidateSet("Debug", "Release")]
    [string]$Configuration = "Release",
    [switch]$SkipGameVersionCheck
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$gameRoot = (Resolve-Path -LiteralPath $GameDirectory).Path
$gameData = Join-Path $gameRoot "data_sts2_windows_x86_64"
$manifestPath = Join-Path $projectRoot "bridge_mod\Sts2AutoRouteBridge.GameMod\Sts2AutoRouteBridge.json"
$project = Join-Path $projectRoot "bridge_mod\Sts2AutoRouteBridge.GameMod\Sts2AutoRouteBridge.GameMod.csproj"
$nugetConfig = Join-Path $projectRoot "NuGet.Config"

if (-not (Test-Path -LiteralPath $manifestPath)) {
    throw "Mod manifest was not found at $manifestPath"
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
$version = [string]$manifest.version

if (-not $SkipGameVersionCheck) {
    $releaseInfoPath = Join-Path $gameRoot "release_info.json"
    if (-not (Test-Path -LiteralPath $releaseInfoPath)) {
        throw "Cannot verify game compatibility: release_info.json was not found"
    }
    $releaseInfo = Get-Content -LiteralPath $releaseInfoPath -Raw | ConvertFrom-Json
    $gameVersion = ([string]$releaseInfo.version).TrimStart('v')
    $minimumVersion = ([string]$manifest.min_game_version).TrimStart('v')
    if ([System.Version]$gameVersion -lt [System.Version]$minimumVersion) {
        throw "Game version $gameVersion is older than the mod minimum $minimumVersion"
    }
}

dotnet build $project --configuration $Configuration --configfile $nugetConfig -p:Sts2Dir=$gameData
if ($LASTEXITCODE -ne 0) { throw "Mod build failed" }

$output = Join-Path $projectRoot "bridge_mod\Sts2AutoRouteBridge.GameMod\bin\$Configuration\net10.0"
$releaseRoot = Join-Path $projectRoot "release"
$packageRoot = Join-Path $releaseRoot "Sts2AutoRouteBridge-v$version"
$modFolder = Join-Path $packageRoot "Sts2AutoRouteBridge"
$zipPath = Join-Path $releaseRoot "Sts2AutoRouteBridge-v$version.zip"
$releaseRootFull = [System.IO.Path]::GetFullPath($releaseRoot).TrimEnd('\')
$packageRootFull = [System.IO.Path]::GetFullPath($packageRoot)
if (-not $packageRootFull.StartsWith("$releaseRootFull\", [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to rebuild a release package outside $releaseRootFull"
}

if (Test-Path -LiteralPath $packageRoot) {
    Remove-Item -LiteralPath $packageRoot -Recurse -Force
}
if (Test-Path -LiteralPath $zipPath) {
    Remove-Item -LiteralPath $zipPath -Force
}
New-Item -ItemType Directory -Path $modFolder -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $output "Sts2AutoRouteBridge.dll") -Destination $modFolder -Force
Copy-Item -LiteralPath $manifestPath -Destination $modFolder -Force
Copy-Item -LiteralPath (Join-Path $projectRoot "docs\compatibility.md") -Destination $packageRoot -Force
Compress-Archive -Path $modFolder -DestinationPath $zipPath -CompressionLevel Optimal

Write-Host "Created release package: $zipPath"
Write-Host "Mod folder for manual install: $modFolder"
