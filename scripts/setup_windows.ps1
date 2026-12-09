# Prepare the existing checkout. Does not remove media or change .env.
param([switch]$WithOpenCV)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw 'Install Python 3.10+ and make python available on PATH.'
}
if (-not (Test-Path '.venv/Scripts/python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Python environment.' }
}
$py = Join-Path $PWD '.venv/Scripts/python.exe'
& $py -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed; existing data was not changed.' }
if ($WithOpenCV) {
    & $py -m pip install 'opencv-python-headless>=4.10,<5'
    if ($LASTEXITCODE -ne 0) { throw 'OpenCV installation failed.' }
}
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Warning 'FFmpeg not found on PATH. Studio also checks common installation folders. If absent, install with winget install Gyan.FFmpeg.'
}
Write-Host 'Run the test script before starting Studio. Existing credentials and data have not been changed.'
Write-Host '.venv/Scripts/python.exe -m studio.server'
