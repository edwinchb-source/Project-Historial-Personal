$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

$Python = if ($env:PYTHON_BIN) { $env:PYTHON_BIN } else { "python" }
& $Python -m pip install --upgrade pip
& $Python -m pip install -r requirements.txt -r requirements-build.txt
& $Python -m compileall .
& $Python -m unittest discover -s tests -p "test_*.py"

Remove-Item -Recurse -Force build, dist, release -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path release | Out-Null
& $Python -m PyInstaller --noconfirm --clean packaging/mainin_workforce_planner.spec

$Folder = "dist\MAININ Workforce Planner"
if (-not (Test-Path $Folder)) {
    throw "PyInstaller no generó $Folder"
}
$Zip = "release\MAININ_Workforce_Planner_4.0.0_Windows_x64.zip"
Compress-Archive -Path "$Folder\*" -DestinationPath $Zip -Force
Write-Host "BUILD WINDOWS COMPLETADO"
Write-Host "Carpeta: $Folder"
Write-Host "Paquete ZIP: $Zip"
Write-Host "Datos de usuario: %APPDATA%\MAININ Workforce Planner"
