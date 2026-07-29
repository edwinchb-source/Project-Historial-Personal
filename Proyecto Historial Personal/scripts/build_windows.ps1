$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $ProjectRoot

$Version = "4.1.6"
$AppName = "Workforce Planner"
$DataFolder = "MAININ Workforce Planner"
$BuildVenv = Join-Path $ProjectRoot ".venv-build"

if ($env:PYTHON_BIN) {
    $PythonSeed = $env:PYTHON_BIN
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $PythonSeed = "py"
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $PythonSeed = "python"
} else {
    throw "No se encontró Python 3."
}

if ($PythonSeed -eq "py") {
    & $PythonSeed -3 -c "import sys; assert sys.version_info >= (3, 10), 'Se requiere Python 3.10 o posterior'"
    if (-not (Test-Path "$BuildVenv\Scripts\python.exe")) {
        & $PythonSeed -3 -m venv $BuildVenv
    }
} else {
    & $PythonSeed -c "import sys; assert sys.version_info >= (3, 10), 'Se requiere Python 3.10 o posterior'"
    if (-not (Test-Path "$BuildVenv\Scripts\python.exe")) {
        & $PythonSeed -m venv $BuildVenv
    }
}

$Python = "$BuildVenv\Scripts\python.exe"
& $Python -m pip install --upgrade pip
& $Python -m pip install `
    -r requirements.txt `
    -r requirements-build.txt `
    -r requirements-distribution.txt
& $Python -c "import importlib.metadata, truststore; print('Dependencia truststore:', importlib.metadata.version('truststore'), '- importación verificada')"
& $Python -m compileall -q app_desktop.py assets config controllers models reports services views
& $Python -m unittest `
    tests.test_desktop_4_0 `
    tests.test_desktop_4_1_6_identidad `
    tests.test_portabilidad_2_7 `
    -v

Remove-Item -Recurse -Force "$ProjectRoot\build", "$ProjectRoot\dist" -ErrorAction SilentlyContinue
& $Python -m PyInstaller --noconfirm --clean packaging/mainin_workforce_planner.spec

$AppFolder = "$ProjectRoot\dist\$AppName"
$Executable = "$AppFolder\$AppName.exe"
if (-not (Test-Path $Executable)) {
    throw "PyInstaller no generó $Executable"
}

$DiagnosticFile = Join-Path $env:TEMP "workforce_planner_4_1_6_diagnostic.json"
$DiagnosticProcess = Start-Process `
    -FilePath $Executable `
    -ArgumentList @("--diagnostico-instalacion", "--salida-diagnostico", "`"$DiagnosticFile`"") `
    -PassThru `
    -Wait
if ($DiagnosticProcess.ExitCode -ne 0) {
    throw "La aplicación empaquetada no aprobó el diagnóstico de instalación."
}
$Diagnostic = Get-Content $DiagnosticFile -Raw | ConvertFrom-Json
if ($Diagnostic.status -eq "ERROR") {
    throw "El diagnóstico reportó errores."
}
Remove-Item $DiagnosticFile -Force -ErrorAction SilentlyContinue

$Architecture = if ($env:PROCESSOR_ARCHITECTURE) {
    $env:PROCESSOR_ARCHITECTURE.ToLowerInvariant()
} else {
    "x64"
}
$ReleaseDir = "$ProjectRoot\release\$Version\windows-$Architecture"
$PackageRoot = "$ReleaseDir\Workforce_Planner_$Version"
$PackageApp = "$PackageRoot\Aplicacion"
New-Item -ItemType Directory -Path $ReleaseDir -Force | Out-Null
Remove-Item -Recurse -Force $PackageRoot -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path $PackageApp -Force | Out-Null
Copy-Item "$AppFolder\*" $PackageApp -Recurse -Force
Copy-Item "packaging\INSTALAR_WORKFORCE_PLANNER.bat" $PackageRoot
Copy-Item "packaging\instalar_windows.ps1" $PackageRoot
Copy-Item "packaging\LEEME_WINDOWS.txt" $PackageRoot

$ZipPath = "$ReleaseDir\Workforce_Planner_${Version}_Windows_${Architecture}.zip"
Compress-Archive -Path "$PackageRoot\*" -DestinationPath $ZipPath -Force

& $Python scripts/generar_manifiesto_release.py `
    --platform "Windows" `
    --architecture $Architecture `
    --output "$ReleaseDir\MANIFIESTO_DESKTOP_4_1_6.json" `
    $ZipPath
(Get-FileHash $ZipPath -Algorithm SHA256).Hash.ToLowerInvariant() |
    Set-Content "$ZipPath.sha256" -Encoding ascii

$InnoCandidates = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
)
$Inno = $InnoCandidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if ($Inno) {
    & $Inno `
        "/DMyAppSource=$AppFolder" `
        "/DMyOutputDir=$ReleaseDir" `
        "packaging\mainin_workforce_planner.iss"
    Write-Host "Instalador EXE generado con Inno Setup."
} else {
    Write-Host "Inno Setup no está instalado; se generó el paquete ZIP con instalador asistido."
}

Write-Host ""
Write-Host "BUILD WINDOWS COMPLETADO"
Write-Host "DESKTOP 4.1.6: EMPAQUETADA"
Write-Host "Ejecutable: $Executable"
Write-Host "Paquete: $ZipPath"
Write-Host "Datos preservados: %APPDATA%\$DataFolder"
