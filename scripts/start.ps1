param([int]$Port = 8000, [switch]$Demo, [switch]$Offline)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (!(Test-Path .venv/Scripts/python.exe)) { throw 'Complete the Python setup in README.md first.' }
if (!(Test-Path frontend/dist/index.html) -or (Get-Item frontend/dist/index.html).LastWriteTime -lt (Get-Item frontend/src/main.tsx).LastWriteTime) {
    npm --prefix frontend run build
    if ($LASTEXITCODE) { throw 'Frontend build failed.' }
}
if ($Offline -or $Demo) { $env:CLAIMDESK_LIVE = '0' }
$env:CLAIMDESK_DEMO = if ($Demo) { '1' } else { '0' }
$entry = if ($Demo) { 'claimdesk.api:app' } else { 'claimdesk.server:create_app' }
& .venv/Scripts/python.exe -m uvicorn $entry --host 127.0.0.1 --port $Port --no-access-log
exit $LASTEXITCODE
