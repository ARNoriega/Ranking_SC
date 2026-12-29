$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot
$env:PYTHONDONTWRITEBYTECODE = "1"

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command py -ErrorAction SilentlyContinue
}
if (-not $python) {
    throw "No se encontro Python en PATH."
}

Write-Host "Ejecutando las pruebas..." -ForegroundColor Cyan
& $python.Source -B -m pytest -q
if ($LASTEXITCODE -ne 0) {
    throw "Las pruebas fallaron. La aplicacion no se iniciara."
}

Write-Host "Pruebas correctas." -ForegroundColor Green
Write-Host "Iniciando la aplicacion visual..." -ForegroundColor Cyan
& $python.Source -B -m application.visual
if ($LASTEXITCODE -ne 0) {
    throw "La aplicacion termino con errores."
}
