[CmdletBinding()]
param(
    [switch]$Reload,
    [int]$Port = 8123,
    [string]$Host = "127.0.0.1",
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"

Set-Location -Path $PSScriptRoot

$venvDir = Join-Path $PSScriptRoot ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
$requirementsFile = Join-Path $PSScriptRoot "requirements.txt"
$envFile = Join-Path $PSScriptRoot ".env"
$envExampleFile = Join-Path $PSScriptRoot ".env.example"
$installMarker = Join-Path $venvDir ".requirements_installed"

Write-Host "Project root: $PSScriptRoot"

if (-not (Test-Path $venvPython)) {
    Write-Host "Creating virtual environment .venv"
    python -m venv .venv
}

if (-not (Test-Path $envFile) -and (Test-Path $envExampleFile)) {
    Write-Host "Creating .env from .env.example"
    Copy-Item $envExampleFile $envFile
}

if (-not $SkipInstall) {
    $needInstall = $true

    if ((Test-Path $installMarker) -and (Test-Path $requirementsFile)) {
        $requirementsTime = (Get-Item $requirementsFile).LastWriteTimeUtc
        $markerTime = (Get-Item $installMarker).LastWriteTimeUtc
        if ($markerTime -ge $requirementsTime) {
            $needInstall = $false
        }
    }

    if ($needInstall) {
        Write-Host "Installing dependencies"
        & $venvPython -m pip install --upgrade pip
        & $venvPython -m pip install -r $requirementsFile
        Set-Content -Path $installMarker -Value "installed at $(Get-Date -Format s)" -Encoding UTF8
    }
    else {
        Write-Host "Dependencies already up to date"
    }
}

$portInUse = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($null -ne $portInUse) {
    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $($portInUse.OwningProcess)" |
        Select-Object ProcessId, ExecutablePath, CommandLine

    Write-Host "Port $Port is already in use" -ForegroundColor Yellow
    $processInfo | Format-List
    throw "Please free port $Port or run .\start.ps1 -Port <another-port>"
}

$uvicornArgs = @(
    "-m",
    "uvicorn",
    "main:app",
    "--host",
    $Host,
    "--port",
    $Port
)

if ($Reload) {
    $uvicornArgs += "--reload"
}

Write-Host "Starting FastAPI server"
Write-Host "Docs: http://$Host`:$Port/api/docs"

& $venvPython @uvicornArgs
