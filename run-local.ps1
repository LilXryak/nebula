<#
.SYNOPSIS
    Nebula — Локальный запуск одной командой на Windows (без Docker, PostgreSQL и Redis).
.DESCRIPTION
    Автоматически создаёт виртуальное окружение Python (.venv в backend/),
    устанавливает зависимости (requirements.txt + daphne), выполняет миграции SQLite,
    устанавливает npm-зависимости фронтенда при первом запуске и поднимает
    Backend (Daphne ASGI на 127.0.0.1:8000) + Frontend (Vite на http://localhost:5173).
#>

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "nebula-frontend"
$VenvDir = Join-Path $BackendDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvDaphne = Join-Path $VenvDir "Scripts\daphne.exe"
$DepsMarker = Join-Path $VenvDir ".deps_hash"

function Write-Step($Message) {
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-Ok($Message) {
    Write-Host "[OK] $Message" -ForegroundColor Green
}

function Write-Err($Message) {
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

Write-Host "============================================================" -ForegroundColor Magenta
Write-Host "  Nebula - Local Dev Launcher (Windows / SQLite + Vite)" -ForegroundColor Magenta
Write-Host "============================================================" -ForegroundColor Magenta

# 1. Проверка Python
Write-Step "Проверка Python и Node.js"
$SystemPython = $null
if (Get-Command python -ErrorAction SilentlyContinue) {
    $SystemPython = "python"
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $SystemPython = "py"
} else {
    Write-Err "Python 3 не найден в PATH. Установите Python 3.10+ с https://www.python.org/"
    exit 1
}

$NpmCmd = if (Get-Command npm.cmd -ErrorAction SilentlyContinue) {
    "npm.cmd"
} elseif (Get-Command npm -ErrorAction SilentlyContinue) {
    "npm"
} else {
    $null
}

if (-not (Get-Command node -ErrorAction SilentlyContinue) -or -not $NpmCmd) {
    Write-Err "Node.js / npm не найдены в PATH. Установите Node.js 18+ с https://nodejs.org/"
    exit 1
}
Write-Ok "Python: $(& $SystemPython --version 2>&1)"
Write-Ok "Node.js: $(node --version) | npm: $(& $NpmCmd --version)"

# 2. Создание и подготовка .venv в backend/
Write-Step "Настройка виртуального окружения backend/.venv"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Создаю локальное виртуальное окружение в $VenvDir ..."
    if ($SystemPython -eq "py") {
        & py -3 -m venv $VenvDir
    } else {
        & $SystemPython -m venv $VenvDir
    }
    if ($LASTEXITCODE -ne 0) {
        Write-Err "Не удалось создать виртуальное окружение .venv"
        exit 1
    }
}

$ReqFile = Join-Path $BackendDir "requirements.txt"
$CurrentHash = (Get-FileHash -Path $ReqFile -Algorithm SHA256).Hash
$SavedHash = if (Test-Path $DepsMarker) { (Get-Content $DepsMarker -Raw).Trim() } else { "" }

if ($CurrentHash -ne $SavedHash -or -not (Test-Path $VenvDaphne)) {
    Write-Host "Устанавливаю зависимости Python в backend/.venv (requirements.txt + daphne)..."
    & $VenvPython -m pip install --upgrade pip --quiet
    & $VenvPython -m pip install -r $ReqFile
    if ($LASTEXITCODE -ne 0) {
        Write-Err "Ошибка установки requirements.txt"
        exit 1
    }
    if (-not (Test-Path $VenvDaphne)) {
        & $VenvPython -m pip install daphne
        if ($LASTEXITCODE -ne 0) {
            Write-Err "Ошибка установки daphne"
            exit 1
        }
    }
    Set-Content -Path $DepsMarker -Value $CurrentHash
    Write-Ok "Зависимости Python установлены"
} else {
    Write-Ok "Зависимости Python актуальны"
}

# 3. Переменные окружения для локального режима SQLite + InMemoryChannelLayer
$env:USE_SQLITE = "True"
$env:DEBUG = "True"
$env:DOMAIN_NAME = "localhost"
$env:ALLOWED_HOSTS = "localhost,127.0.0.1"
$env:CORS_ALLOWED_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
if (-not $env:DEFAULT_ACCESS_PASSWORD) {
    $env:DEFAULT_ACCESS_PASSWORD = "admin123"
}
if (-not $env:DEFAULT_ADMIN_PASSWORD) {
    $env:DEFAULT_ADMIN_PASSWORD = $env:DEFAULT_ACCESS_PASSWORD
}
if (-not $env:MAX_UPLOAD_MB) {
    $env:MAX_UPLOAD_MB = "20"
}

# 4. Миграции Django
Write-Step "Применение миграций SQLite"
Push-Location $BackendDir
try {
    & $VenvPython manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) {
        Write-Err "Миграции завершились с ошибкой"
        exit 1
    }
    Write-Ok "База данных SQLite готова (backend/db.sqlite3)"
} finally {
    Pop-Location
}

# 5. Зависимости Frontend
Write-Step "Проверка зависимостей frontend (nebula-frontend)"
$NodeModulesDir = Join-Path $FrontendDir "node_modules"
if (-not (Test-Path $NodeModulesDir)) {
    Write-Host "Первый запуск: выполняю npm install в nebula-frontend/ ..."
    Push-Location $FrontendDir
    try {
        & $NpmCmd install
        if ($LASTEXITCODE -ne 0) {
            Write-Err "Ошибка npm install"
            exit 1
        }
    } finally {
        Pop-Location
    }
    Write-Ok "Зависимости frontend установлены"
} else {
    Write-Ok "node_modules уже установлен"
}

# 6. Запуск Backend (Daphne) и Frontend (Vite)
Write-Step "Запуск серверов Nebula"
Write-Host ""
Write-Host "------------------------------------------------------------" -ForegroundColor DarkCyan
Write-Host "  Frontend:        http://localhost:5173" -ForegroundColor Green
Write-Host "  Backend API:     http://127.0.0.1:8000/api/" -ForegroundColor Green
Write-Host "  Django Admin:    http://127.0.0.1:8000/admin/" -ForegroundColor Green
Write-Host "  Пароль входа:    $($env:DEFAULT_ACCESS_PASSWORD)" -ForegroundColor Yellow
Write-Host "  Пароль админа:   $($env:DEFAULT_ADMIN_PASSWORD) (панель «Настройки»)" -ForegroundColor Yellow
Write-Host "  Остановка:       нажмите Ctrl+C в этом окне" -ForegroundColor Gray
Write-Host "------------------------------------------------------------" -ForegroundColor DarkCyan
Write-Host ""

$BackendProc = $null
try {
    $BackendProc = Start-Process -FilePath $VenvDaphne `
        -ArgumentList "-b", "127.0.0.1", "-p", "8000", "nebula_app.asgi:application" `
        -WorkingDirectory $BackendDir `
        -NoNewWindow `
        -PassThru

    Start-Sleep -Seconds 2
    if ($BackendProc.HasExited) {
        Write-Err "Backend завершился сразу после запуска (код $($BackendProc.ExitCode))."
        exit 1
    }

    Push-Location $FrontendDir
    try {
        & $NpmCmd run dev -- --port 5173 --host
    } finally {
        Pop-Location
    }
} finally {
    Write-Host ""
    Write-Host "Останавливаю локальные серверы Nebula..." -ForegroundColor Yellow
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue
    }
    Write-Ok "Серверы остановлены."
}
