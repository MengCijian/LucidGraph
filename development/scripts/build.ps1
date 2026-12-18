$ErrorActionPreference = 'Stop'
$developmentRoot = Split-Path -Parent $PSScriptRoot
$applicationRoot = if ((Split-Path -Leaf $developmentRoot) -eq 'development') { Split-Path -Parent $developmentRoot } else { $developmentRoot }
Push-Location -LiteralPath $developmentRoot
try {
    $pythonExe = Join-Path $developmentRoot '.venv\Scripts\python.exe'
    $runtimeExe = Join-Path $applicationRoot 'LucidGraph.exe'
    $running = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -and [IO.Path]::GetDirectoryName($_.Path) -eq $applicationRoot })
    if ($running.Count -gt 0) { throw 'Please close LucidGraph before rebuilding.' }
    & $pythonExe scripts\make_icon.py
    if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed' }
    & $pythonExe scripts\third_party.py
    if ($LASTEXITCODE -ne 0) { throw 'License inventory failed' }
    $stageRoot = Join-Path $developmentRoot 'work\build-stage'
    $env:LUCIDGRAPH_DEBUG = '0'
    & $pythonExe -m PyInstaller --clean --noconfirm --distpath $stageRoot --workpath work\pyinstaller LucidGraph.spec
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed' }
    $bundleRoot = Join-Path $stageRoot 'LucidGraph'
    if (Test-Path -LiteralPath (Join-Path $bundleRoot 'data')) { throw 'Staging must not contain user data' }
    if (-not (Test-Path -LiteralPath (Join-Path $applicationRoot 'samples'))) { throw 'Shared samples directory missing' }
    $targetInternal = Join-Path $applicationRoot '_internal'
    $nextInternal = Join-Path $applicationRoot '_internal.next'
    $backupInternal = Join-Path $applicationRoot '_internal.old'
    if (Test-Path -LiteralPath $nextInternal) { Remove-Item -LiteralPath $nextInternal -Recurse -Force }
    if (Test-Path -LiteralPath $backupInternal) { Remove-Item -LiteralPath $backupInternal -Recurse -Force }
    Copy-Item -LiteralPath (Join-Path $bundleRoot '_internal') -Destination $nextInternal -Recurse -Force
    try {
        if (Test-Path -LiteralPath $targetInternal) {
            Rename-Item -LiteralPath $targetInternal -NewName '_internal.old'
        }
        Rename-Item -LiteralPath $nextInternal -NewName '_internal'
        Copy-Item -LiteralPath (Join-Path $bundleRoot 'LucidGraph.exe') -Destination $runtimeExe -Force
    } catch {
        if (-not (Test-Path -LiteralPath $targetInternal) -and (Test-Path -LiteralPath $backupInternal)) {
            Rename-Item -LiteralPath $backupInternal -NewName '_internal'
        }
        throw
    }
    if (Test-Path -LiteralPath $backupInternal) {
        Remove-Item -LiteralPath $backupInternal -Recurse -Force
    }
    Copy-Item -LiteralPath (Join-Path $developmentRoot 'docs\USER_GUIDE.md') -Destination (Join-Path $applicationRoot '使用说明.md') -Force
    if (-not (Test-Path -LiteralPath $runtimeExe)) { throw 'LucidGraph executable missing after copy' }
    $resolvedStage = (Resolve-Path -LiteralPath $stageRoot).Path
    if ($resolvedStage -ne [IO.Path]::GetFullPath((Join-Path $developmentRoot 'work\build-stage'))) { throw 'Unexpected staging path' }
    if (((Get-Item -LiteralPath $resolvedStage).Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected staging link' }
    Remove-Item -LiteralPath $resolvedStage -Recurse -Force
    $pyinstallerWork = Join-Path $developmentRoot 'work\pyinstaller'
    if (Test-Path -LiteralPath $pyinstallerWork) {
        Remove-Item -LiteralPath $pyinstallerWork -Recurse -Force
    }
    Write-Output "Built: $runtimeExe (clean _internal replacement; pyinstaller cache cleaned)"
} finally { Pop-Location }

