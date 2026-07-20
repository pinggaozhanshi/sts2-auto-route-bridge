param(
    [string]$GameDirectory = "D:\Steam\steamapps\common\Slay the Spire 2",
    [ValidateSet("Debug", "Release")]
    [string]$Configuration = "Release",
    [switch]$SkipGameVersionCheck
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$gameRoot = (Resolve-Path -LiteralPath $GameDirectory).Path
$target = Join-Path $gameRoot "mods\Sts2AutoRouteBridge"
if (-not $target.StartsWith($gameRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to deploy outside the game directory"
}

$gameData = Join-Path $gameRoot "data_sts2_windows_x86_64"
$project = Join-Path $projectRoot "bridge_mod\Sts2AutoBattleBridge.GameMod\Sts2AutoBattleBridge.GameMod.csproj"
$nugetConfig = Join-Path $projectRoot "NuGet.Config"
$manifestPath = Join-Path $projectRoot "bridge_mod\Sts2AutoBattleBridge.GameMod\Sts2AutoRouteBridge.json"

if (-not $SkipGameVersionCheck) {
    $releaseInfoPath = Join-Path $gameRoot "release_info.json"
    if (-not (Test-Path -LiteralPath $releaseInfoPath)) {
        throw "Cannot verify Slay the Spire 2 version: release_info.json was not found in $gameRoot"
    }
    if (-not (Test-Path -LiteralPath $manifestPath)) {
        throw "Mod manifest was not found at $manifestPath"
    }

    $releaseInfo = Get-Content -LiteralPath $releaseInfoPath -Raw | ConvertFrom-Json
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    $gameVersionText = ([string]$releaseInfo.version).TrimStart('v')
    $minimumVersionText = ([string]$manifest.min_game_version).TrimStart('v')
    try {
        $gameVersion = [System.Version]$gameVersionText
        $minimumVersion = [System.Version]$minimumVersionText
    }
    catch {
        throw "Unable to parse game/mod version: game=$gameVersionText minimum=$minimumVersionText"
    }

    if ($gameVersion -lt $minimumVersion) {
        throw "Game version $gameVersionText is older than this mod's minimum supported version $minimumVersionText"
    }
    if ($gameVersion -gt $minimumVersion) {
        Write-Warning "Game version $gameVersionText is newer than the version this build was tested against ($minimumVersionText). The install will continue, but check the game log after launch."
    }
}

dotnet build $project --configuration $Configuration --configfile $nugetConfig -p:Sts2Dir=$gameData
if ($LASTEXITCODE -ne 0) { throw "Mod build failed" }

$gameProcess = Get-Process -Name "SlayTheSpire2" -ErrorAction SilentlyContinue
if ($null -ne $gameProcess) {
    throw "Slay the Spire 2 is still running. Close the game before installing the updated mod."
}

$modOutput = Join-Path $projectRoot "bridge_mod\Sts2AutoBattleBridge.GameMod\bin\$Configuration\net10.0"
New-Item -ItemType Directory -Path $target -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $modOutput "Sts2AutoRouteBridge.dll") -Destination $target -Force
Copy-Item -LiteralPath (Join-Path $projectRoot "bridge_mod\Sts2AutoBattleBridge.GameMod\Sts2AutoRouteBridge.json") -Destination $target -Force
Write-Host "Installed STS2 Auto Route Bridge to $target"
