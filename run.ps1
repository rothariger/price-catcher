# run.ps1 — Arranca price-catcher en modo desarrollo (backend + frontend)
# Uso:
#   .\run.ps1 [-SkipMigrations] [-Port 8000] [-BackendOnly] [-FrontendOnly]
#   .\run.ps1 -Sync                   # sincroniza todos los supers y sale
#   .\run.ps1 -Sync -Super mercadona  # sincroniza solo uno

param(
    [switch]$SkipMigrations,
    [switch]$BackendOnly,
    [switch]$FrontendOnly,
    [switch]$Sync,
    [string[]]$Super,
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Python = "$Root\venv\Scripts\python.exe"
$Manage = "$Root\manage.py"
$Frontend = "$Root\frontend"

function Write-Step($msg) {
    Write-Host "`n==> $msg" -ForegroundColor Cyan
}

function Write-Ok($msg) {
    Write-Host "    [OK] $msg" -ForegroundColor Green
}

function Write-Fail($msg) {
    Write-Host "    [ERROR] $msg" -ForegroundColor Red
}

# --- Modo Sync: sincroniza supers y sale ---
if ($Sync) {
    Write-Step "Verificando entorno virtual"
    if (-not (Test-Path $Python)) {
        Write-Fail "No se encontro venv en $Root\venv"
        exit 1
    }
    Write-Ok "venv encontrado"

    Write-Step "Sincronizando$( if ($Super) { ' ' + ($Super -join ', ') } else { ' todos los supermercados' } )..."
    if ($Super) {
        & $Python $Manage sync_prices --super @Super
    } else {
        & $Python $Manage sync_prices
    }
    exit $LASTEXITCODE
}

if (-not $FrontendOnly) {
    # --- Verificar venv ---
    Write-Step "Verificando entorno virtual"
    if (-not (Test-Path $Python)) {
        Write-Fail "No se encontro venv en $Root\venv"
        Write-Host "    Ejecuta: python -m venv venv && .\venv\Scripts\pip install -r requirements\base.txt"
        exit 1
    }
    Write-Ok "venv encontrado"

    # --- Verificar .env ---
    Write-Step "Verificando .env"
    if (-not (Test-Path "$Root\.env")) {
        Write-Fail ".env no encontrado. Copia .env.example y configura tus credenciales."
        exit 1
    }
    Write-Ok ".env encontrado"

    # --- Migraciones ---
    if (-not $SkipMigrations) {
        Write-Step "Aplicando migraciones"
        & $Python $Manage migrate --no-input
        if ($LASTEXITCODE -ne 0) {
            Write-Fail "Las migraciones fallaron. Revisa la conexion a la base de datos."
            exit 1
        }
        Write-Ok "Migraciones aplicadas"
    } else {
        Write-Host "`n    [SKIP] Migraciones omitidas (-SkipMigrations)" -ForegroundColor Yellow
    }

    # --- Registrar schedules Django Q (primera vez) ---
    Write-Step "Registrando schedules de Django Q"
    & $Python $Manage shell --command "
from apps.scrapers.tasks import register_schedules
register_schedules()
print('Schedules OK')
" 2>&1 | ForEach-Object { Write-Host "    $_" }

    # --- Arrancar Django Q cluster en background ---
    Write-Step "Iniciando worker Django Q (qcluster) en segundo plano"
    $qJob = Start-Job -ScriptBlock {
        param($py, $manage)
        & $py $manage qcluster
    } -ArgumentList $Python, $Manage
    Write-Ok "qcluster iniciado (Job ID: $($qJob.Id))"
}

if (-not $BackendOnly) {
    # --- Verificar node_modules del frontend ---
    Write-Step "Verificando dependencias del frontend"
    if (-not (Test-Path "$Frontend\node_modules")) {
        Write-Host "    Instalando dependencias npm..." -ForegroundColor Yellow
        Push-Location $Frontend
        npm install --silent
        Pop-Location
    }
    Write-Ok "Frontend listo"

    # --- Arrancar Vite en background ---
    Write-Step "Iniciando frontend Vue en http://localhost:5173"
    $viteJob = Start-Job -ScriptBlock {
        param($dir)
        Set-Location $dir
        npm run dev
    } -ArgumentList $Frontend
    Write-Ok "Vite iniciado (Job ID: $($viteJob.Id))"
}

if (-not $FrontendOnly) {
    # --- Arrancar servidor Django ---
    Write-Step "Iniciando servidor Django en http://127.0.0.1:$Port"
    Write-Host "    Backend:  http://127.0.0.1:$Port" -ForegroundColor White
    if (-not $BackendOnly) {
        Write-Host "    Frontend: http://localhost:5173" -ForegroundColor White
        Write-Host "    Admin:    http://127.0.0.1:$Port/admin/" -ForegroundColor White
    }
    Write-Host "    Presiona Ctrl+C para detener todo`n" -ForegroundColor Yellow

    try {
        & $Python $Manage runserver $Port
    } finally {
        Write-Step "Deteniendo servicios en segundo plano..."
        if ($qJob)    { Stop-Job -Job $qJob    -ErrorAction SilentlyContinue; Remove-Job -Job $qJob    -ErrorAction SilentlyContinue }
        if ($viteJob) { Stop-Job -Job $viteJob -ErrorAction SilentlyContinue; Remove-Job -Job $viteJob -ErrorAction SilentlyContinue }
        Write-Ok "Detenido. Hasta luego!"
    }
} else {
    # Solo frontend
    Write-Step "Frontend en ejecucion. Presiona Ctrl+C para detener."
    try {
        Wait-Job -Job $viteJob
    } finally {
        Stop-Job -Job $viteJob -ErrorAction SilentlyContinue
        Remove-Job -Job $viteJob -ErrorAction SilentlyContinue
    }
}

