$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

$Python = "python"
& $Python -m venv .venv_server
& .\.venv_server\Scripts\python.exe -m pip install --upgrade pip
& .\.venv_server\Scripts\python.exe -m pip install -r requirements-server.txt
& .\.venv_server\Scripts\python.exe -m unittest tests.test_servidor_central_3_0 -v

Write-Host ""
Write-Host "SERVIDOR CENTRAL 3.0 - DEPENDENCIAS INSTALADAS"
Write-Host "Todavia no se ha publicado el servidor en internet."
Write-Host "Inicio local: powershell -ExecutionPolicy Bypass -File .\scripts\iniciar_servidor_windows.ps1"
