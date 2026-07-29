param(
    [Parameter(Mandatory = $true)]
    [string]$SourceDir,
    [string]$ApiUrl = ""
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$AppName = "Workforce Planner"
$DataFolder = "MAININ Workforce Planner"
$SourceDir = [System.IO.Path]::GetFullPath($SourceDir)
$SourceExecutable = Join-Path $SourceDir "$AppName.exe"
if (-not (Test-Path $SourceExecutable -PathType Leaf)) {
    throw "No se encontró el ejecutable en el paquete: $SourceExecutable"
}

$Running = Get-Process -Name $AppName -ErrorAction SilentlyContinue
if ($Running) {
    throw "Cierre Workforce Planner antes de instalar."
}

$ProgramsRoot = Join-Path $env:LOCALAPPDATA "Programs"
$TargetDir = Join-Path $ProgramsRoot $AppName
$StageDir = Join-Path $ProgramsRoot ".workforce_planner_stage_4_1_6"
$DataDir = Join-Path $env:APPDATA $DataFolder
$BackupsDir = Join-Path $DataDir "installation_backups"
$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$PreviousDir = Join-Path $BackupsDir "desktop_anterior_$Stamp"
$MovedPrevious = $false

New-Item -ItemType Directory -Path $ProgramsRoot -Force | Out-Null
New-Item -ItemType Directory -Path $BackupsDir -Force | Out-Null
Remove-Item -Recurse -Force $StageDir -ErrorAction SilentlyContinue

try {
    Copy-Item $SourceDir $StageDir -Recurse -Force
    if (-not (Test-Path (Join-Path $StageDir "$AppName.exe"))) {
        throw "La copia temporal no contiene el ejecutable."
    }

    if (Test-Path $TargetDir) {
        Move-Item $TargetDir $PreviousDir
        $MovedPrevious = $true
    }
    Move-Item $StageDir $TargetDir

    $TargetExecutable = Join-Path $TargetDir "$AppName.exe"
    $Shell = New-Object -ComObject WScript.Shell
    $DesktopShortcut = $Shell.CreateShortcut(
        (Join-Path ([Environment]::GetFolderPath("Desktop")) "$AppName.lnk")
    )
    $DesktopShortcut.TargetPath = $TargetExecutable
    $DesktopShortcut.WorkingDirectory = $TargetDir
    $DesktopShortcut.Save()

    $StartMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\MAININ"
    New-Item -ItemType Directory -Path $StartMenuDir -Force | Out-Null
    $StartShortcut = $Shell.CreateShortcut(
        (Join-Path $StartMenuDir "$AppName.lnk")
    )
    $StartShortcut.TargetPath = $TargetExecutable
    $StartShortcut.WorkingDirectory = $TargetDir
    $StartShortcut.Save()

    if ($ApiUrl.Trim()) {
        $Configure = Start-Process `
            -FilePath $TargetExecutable `
            -ArgumentList @(
                "--configurar-api",
                "`"$($ApiUrl.Trim())`"",
                "--timeout",
                "15"
            ) `
            -PassThru `
            -Wait
        if ($Configure.ExitCode -ne 0) {
            throw "No fue posible guardar la conexión central."
        }
    }

    $DiagnosticPath = Join-Path $DataDir "logs\diagnostico_instalacion.json"
    $Diagnostic = Start-Process `
        -FilePath $TargetExecutable `
        -ArgumentList @(
            "--diagnostico-instalacion",
            "--salida-diagnostico",
            "`"$DiagnosticPath`""
        ) `
        -PassThru `
        -Wait
    if ($Diagnostic.ExitCode -ne 0 -or -not (Test-Path $DiagnosticPath)) {
        throw "La instalación no aprobó el diagnóstico local."
    }

    Write-Host ""
    Write-Host "INSTALACIÓN VALIDADA"
    Write-Host "Aplicación: $TargetExecutable"
    Write-Host "Datos: $DataDir"
    if ($MovedPrevious) {
        Write-Host "Versión anterior recuperable: $PreviousDir"
    }
} catch {
    Remove-Item -Recurse -Force $StageDir -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force $TargetDir -ErrorAction SilentlyContinue
    if ($MovedPrevious -and (Test-Path $PreviousDir)) {
        Move-Item $PreviousDir $TargetDir
        Write-Host "La versión anterior fue restaurada."
    }
    throw
}
