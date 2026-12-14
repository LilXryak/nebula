#!/usr/bin/env bash

###############################################################################
# Nebula — Локальный запуск одной командой на Linux / macOS (без Docker)
# Автоматически настраивает backend/.venv (SQLite + InMemoryChannelLayer),
# применяет миграции, ставит зависимости frontend и запускает Daphne + Vite.
###############################################################################

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
FRONTEND_DIR="${ROOT_DIR}/nebula-frontend"
VENV_DIR="${BACKEND_DIR}/.venv"
VENV_PYTHON="${VENV_DIR}/bin/python"
VENV_DAPHNE="${VENV_DIR}/bin/daphne"
DEPS_MARKER="${VENV_DIR}/.deps_hash"

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
PURPLE='\033[0;35m'
NC='\033[0m'

step() { echo -e "\n${CYAN}==> $1${NC}"; }
ok()   { echo -e "${GREEN}[OK]${NC} $1"; }
err()  { echo -e "${RED}[ERROR]${NC} $1"; }

echo -e "${PURPLE}============================================================${NC}"
echo -e "${PURPLE}  Nebula — Локальный запуск (Linux/macOS, SQLite + Vite)${NC}"
echo -e "${PURPLE}============================================================${NC}"

# 1. Проверка Python и Node.js
step "Проверка Python 3 и Node.js"

if ! command -v python3 >/dev/null 2>&1; then
    err "python3 не найден. Установите Python 3.10+."
    exit 1
fi
if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
    err "Node.js / npm не найдены. Установите Node.js 18+."
    exit 1
fi

ok "Python: $(python3 --version)"
ok "Node.js: $(node --version) | npm: $(npm --version)"

# 2. Создание и подготовка backend/.venv
step "Настройка виртуального окружения backend/.venv"

if [[ ! -x "$VENV_PYTHON" ]]; then
    echo "Создаю локальное виртуальное окружение в ${VENV_DIR}..."
    python3 -m venv "$VENV_DIR"
fi

REQ_FILE="${BACKEND_DIR}/requirements.txt"
if command -v sha256sum >/dev/null 2>&1; then
    CURRENT_HASH=$(sha256sum "$REQ_FILE" | awk '{print $1}')
else
    CURRENT_HASH=$(shasum -a 256 "$REQ_FILE" | awk '{print $1}')
fi
SAVED_HASH=""
if [[ -f "$DEPS_MARKER" ]]; then
    SAVED_HASH=$(cat "$DEPS_MARKER")
fi

if [[ "$CURRENT_HASH" != "$SAVED_HASH" || ! -x "$VENV_DAPHNE" ]]; then
    echo "Устанавливаю зависимости Python в backend/.venv (requirements.txt + daphne)..."
    "$VENV_PYTHON" -m pip install --upgrade pip --quiet
    "$VENV_PYTHON" -m pip install -r "$REQ_FILE"
    if [[ ! -x "$VENV_DAPHNE" ]]; then
        "$VENV_PYTHON" -m pip install daphne
    fi
    echo "$CURRENT_HASH" > "$DEPS_MARKER"
    ok "Зависимости Python установлены"
else
    ok "Зависимости Python актуальны"
fi

# 3. Переменные окружения для локального режима
export USE_SQLITE="True"
export DEBUG="True"
export DOMAIN_NAME="localhost"
export ALLOWED_HOSTS="localhost,127.0.0.1"
export CORS_ALLOWED_ORIGINS="http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
export DEFAULT_ACCESS_PASSWORD="${DEFAULT_ACCESS_PASSWORD:-admin123}"
export DEFAULT_ADMIN_PASSWORD="${DEFAULT_ADMIN_PASSWORD:-$DEFAULT_ACCESS_PASSWORD}"
export MAX_UPLOAD_MB="${MAX_UPLOAD_MB:-20}"

# 4. Миграции SQLite
step "Применение миграций SQLite"
(
    cd "$BACKEND_DIR"
    "$VENV_PYTHON" manage.py migrate --noinput
)
ok "База данных SQLite готова (backend/db.sqlite3)"

# 5. Зависимости Frontend
step "Проверка зависимостей frontend (nebula-frontend)"
if [[ ! -d "${FRONTEND_DIR}/node_modules" ]]; then
    echo "Первый запуск: выполняю npm install в nebula-frontend/..."
    (
        cd "$FRONTEND_DIR"
        npm install
    )
    ok "Зависимости frontend установлены"
else
    ok "node_modules уже установлен"
fi

# 6. Запуск Backend (Daphne) и Frontend (Vite)
step "Запуск серверов Nebula"
echo ""
echo "------------------------------------------------------------"
echo -e "  Frontend:        ${GREEN}http://localhost:5173${NC}"
echo -e "  Backend API:     ${GREEN}http://127.0.0.1:8000/api/${NC}"
echo -e "  Django Admin:    ${GREEN}http://127.0.0.1:8000/admin/${NC}"
echo -e "  Пароль входа:    ${YELLOW}${DEFAULT_ACCESS_PASSWORD}${NC}"
echo -e "  Пароль админа:   ${YELLOW}${DEFAULT_ADMIN_PASSWORD}${NC} (панель «Настройки»)"
echo "  Остановка:       нажмите Ctrl+C"
echo "------------------------------------------------------------"
echo ""

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
    echo ""
    echo -e "${YELLOW}Останавливаю локальные серверы Nebula...${NC}"
    if [[ -n "$FRONTEND_PID" ]] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
        kill "$FRONTEND_PID" 2>/dev/null || true
    fi
    if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
        kill "$BACKEND_PID" 2>/dev/null || true
    fi
    wait 2>/dev/null || true
    ok "Серверы остановлены."
}

trap cleanup INT TERM EXIT

(
    cd "$BACKEND_DIR"
    exec "$VENV_DAPHNE" -b 127.0.0.1 -p 8000 nebula_app.asgi:application
) &
BACKEND_PID=$!

sleep 2
if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
    err "Backend завершился сразу после запуска."
    exit 1
fi

(
    cd "$FRONTEND_DIR"
    exec npm run dev -- --port 5173 --host
) &
FRONTEND_PID=$!

wait "$FRONTEND_PID"
