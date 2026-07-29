$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Test-Path ".\.venv_server\Scripts\python.exe")) {
    throw "No existe .venv_server. Ejecute primero scripts\instalar_servidor_windows.ps1"
}
$HostAddress = if ($env:MAININ_SERVER_HOST) { $env:MAININ_SERVER_HOST } else { "127.0.0.1" }
$Port = if ($env:MAININ_SERVER_PORT) { $env:MAININ_SERVER_PORT } else { "8765" }
& .\.venv_server\Scripts\python.exe -m uvicorn server.app:app --host $HostAddress --port $Port
