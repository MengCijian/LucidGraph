$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $projectRoot
try {
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $projectRoot '.runtime'
    $env:UV_PYTHON_BIN_DIR = Join-Path $projectRoot '.runtime\bin'
    $env:UV_CACHE_DIR = Join-Path $projectRoot '.cache\uv'
    $uvExe = Join-Path $projectRoot '.bootstrap\bin\uv.exe'
    if (-not (Test-Path -LiteralPath $uvExe)) {
        throw 'Bootstrap uv is not present. Install uv locally, or create .venv with Python 3.11 and install requirements.lock.'
    }
    & $uvExe python install 3.11 --no-registry
    if ($LASTEXITCODE -ne 0) { throw 'Python bootstrap failed' }
    & $uvExe venv --relocatable --python 3.11 .venv
    if ($LASTEXITCODE -ne 0) { throw 'Environment creation failed' }
    & $uvExe pip sync requirements.lock --python .venv\Scripts\python.exe --index-url https://pypi.org/simple
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
    & '.\.venv\Scripts\python.exe' scripts\make_samples.py
} finally {
    Pop-Location
}
