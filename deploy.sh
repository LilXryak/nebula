#!/bin/bash

###############################################################################
# Nebula — Интерактивный мастер установки, настройки и обновления
# Поддержка: Ubuntu 20.04+ и Debian 11+
# Режимы:
#   1) Продакшен с доменом + автоматический SSL (Let's Encrypt)
#   2) Быстрый старт по IP / без домена (самоподписанный HTTPS)
#   3) HTTP-режим (за внешним прокси Cloudflare/Traefik/Caddy или тест)
###############################################################################

set -euo pipefail

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

info()    { echo -e "${BLUE}[INFO]${NC} $1"; }
success() { echo -e "${GREEN}[OK]${NC} $1"; }
warning() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error()   { echo -e "${RED}[ERROR]${NC} $1"; }

title() {
    echo ""
    echo -e "${PURPLE}============================================================${NC}"
    echo -e "${PURPLE}  $1${NC}"
    echo -e "${PURPLE}============================================================${NC}"
    echo ""
}

# Генерация случайной строки заданной длины (без спецсимволов, ломающих .env/URI)
gen_random() {
    local length="${1:-24}"
    if command -v openssl >/dev/null 2>&1; then
        openssl rand -base64 64 | tr -dc 'A-Za-z0-9' | head -c "$length"
    else
        tr -dc 'A-Za-z0-9' < /dev/urandom | head -c "$length"
    fi
}

# Автоопределение внешнего IPv4 сервера
detect_public_ip() {
    local ip=""
    for url in "https://api.ipify.org" "https://ifconfig.me/ip" "https://icanhazip.com"; do
        ip=$(curl -4 -fsS --max-time 4 "$url" 2>/dev/null | tr -d '[:space:]' || true)
        if [[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
            echo "$ip"
            return 0
        fi
    done
    # Fallback на локальный IP интерфейса
    ip=$(hostname -I 2>/dev/null | awk '{print $1}' || true)
    echo "${ip:-127.0.0.1}"
}

# Чтение значения ключа из существующего .env
read_env_value() {
    local key="$1"
    local file="${2:-.env}"
    if [[ -f "$file" ]]; then
        grep -E "^${key}=" "$file" 2>/dev/null | tail -n 1 | cut -d'=' -f2- | tr -d '\r' || true
    fi
}

# Проверка валидности IPv4
is_ipv4() {
    [[ "$1" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]
}

# Проверка валидности домена / поддомена
is_valid_domain() {
    [[ "$1" =~ ^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$ ]]
}

###############################################################################
# Определение директории проекта и проверка прав / ОС
###############################################################################

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

title "Nebula — Мастер развёртывания"

if [[ $EUID -ne 0 ]]; then
    error "Запустите скрипт с правами root: sudo bash deploy.sh"
    exit 1
fi

if [[ ! -f "docker-compose.yml" ]]; then
    error "Файл docker-compose.yml не найден в $PROJECT_DIR"
    error "Запускайте deploy.sh из корневой папки репозитория Nebula."
    exit 1
fi

if [[ ! -f /etc/os-release ]]; then
    error "Не удалось определить ОС (/etc/os-release не найден)."
    exit 1
fi

# shellcheck disable=SC1091
. /etc/os-release
OS_ID="${ID:-unknown}"
OS_LIKE="${ID_LIKE:-}"
DOCKER_DISTRO=""

if [[ "$OS_ID" == "ubuntu" ]]; then
    DOCKER_DISTRO="ubuntu"
    success "ОС определена: Ubuntu ${VERSION_ID:-}"
elif [[ "$OS_ID" == "debian" ]]; then
    DOCKER_DISTRO="debian"
    success "ОС определена: Debian ${VERSION_ID:-}"
elif [[ "$OS_LIKE" == *"debian"* || "$OS_LIKE" == *"ubuntu"* ]]; then
    DOCKER_DISTRO="debian"
    warning "Обнаружена Debian-совместимая ОС ($OS_ID ${VERSION_ID:-}). Продолжаю установку."
else
    error "Поддерживаются Ubuntu и Debian. Ваша ОС: $OS_ID"
    exit 1
fi

###############################################################################
# Проверка повторного запуска (обновление существующей установки)
###############################################################################

REUSE_ENV="no"
if [[ -f ".env" ]]; then
    EXISTING_DOMAIN=$(read_env_value "DOMAIN_NAME" ".env")
    EXISTING_TPL=$(read_env_value "NGINX_TEMPLATE" ".env")
    echo -e "${CYAN}Обнаружен существующий файл конфигурации .env${NC}"
    echo "  Текущий адрес: ${EXISTING_DOMAIN:-не задан} (шаблон Nginx: ${EXISTING_TPL:-https})"
    echo ""
    echo "Выберите действие:"
    echo "  1) Обновить и перезапустить Nebula с текущим .env (рекомендуется для обновлений)"
    echo "  2) Перенастроить параметры заново (сохраняя пароли БД и SECRET_KEY)"
    echo ""
    read -r -p "Ваш выбор [1]: " RERUN_CHOICE
    RERUN_CHOICE="${RERUN_CHOICE:-1}"

    if [[ "$RERUN_CHOICE" == "1" ]]; then
        REUSE_ENV="yes"
    fi
fi

###############################################################################
# Установка системных зависимостей и Docker (если ещё не установлены)
###############################################################################

ensure_docker() {
    title "Проверка Docker и базовых утилит"

    if ! command -v curl >/dev/null 2>&1 || ! command -v openssl >/dev/null 2>&1; then
        info "Установка curl и openssl..."
        apt-get update -qq
        DEBIAN_FRONTEND=noninteractive apt-get install -y -qq curl openssl ca-certificates gnupg
    fi

    if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
        success "Docker и Docker Compose уже установлены ($(docker --version | cut -d',' -f1))"
    else
        info "Установка Docker Engine и плагина Docker Compose для ${DOCKER_DISTRO}..."
        apt-get update -qq
        DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
            ca-certificates \
            curl \
            gnupg \
            lsb-release

        install -m 0755 -d /etc/apt/keyrings
        if [[ ! -f /etc/apt/keyrings/docker.gpg ]]; then
            curl -fsSL "https://download.docker.com/linux/${DOCKER_DISTRO}/gpg" \
                | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
            chmod a+r /etc/apt/keyrings/docker.gpg
        fi

        local codename
        codename="${VERSION_CODENAME:-$(lsb_release -cs)}"
        echo \
            "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/${DOCKER_DISTRO} ${codename} stable" \
            > /etc/apt/sources.list.d/docker.list

        apt-get update -qq
        DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
            docker-ce \
            docker-ce-cli \
            containerd.io \
            docker-buildx-plugin \
            docker-compose-plugin

        systemctl enable --now docker >/dev/null 2>&1 || true
        success "Docker и Docker Compose установлены"
    fi

    if [[ -n "${SUDO_USER:-}" ]]; then
        usermod -aG docker "$SUDO_USER" 2>/dev/null || true
    fi
}

ensure_docker

###############################################################################
# Быстрое обновление при сохранении существующего .env
###############################################################################

if [[ "$REUSE_ENV" == "yes" ]]; then
    title "Обновление и перезапуск Nebula"
    info "Сохраняю текущий .env, пересобираю и перезапускаю контейнеры..."
    docker compose pull --ignore-buildable 2>/dev/null || true
    docker compose build
    docker compose up -d --remove-orphans
    sleep 5
    docker compose ps
    success "Nebula успешно обновлён и запущен!"
    exit 0
fi

###############################################################################
# Интерактивный выбор режима развёртывания
###############################################################################

title "Выбор режима развёртывания"

echo "Выберите режим работы Nebula:"
echo -e "  ${BOLD}1)${NC} Продакшен с доменом + автоматический SSL (Let's Encrypt)"
echo "     Поддерживаются корневые домены (example.com) и поддомены (meet.example.com)."
echo -e "  ${BOLD}2)${NC} Быстрый старт по IP / без домена (самоподписанный HTTPS)"
echo "     Работает сразу без покупки домена! WebRTC требует HTTPS для не-localhost."
echo -e "  ${BOLD}3)${NC} HTTP-режим (за внешним прокси Cloudflare / Traefik / Caddy или тест)"
echo "     Nginx слушает только порт 80 без встроенного SSL."
echo ""
read -r -p "Выберите режим (1/2/3) [1]: " DEPLOY_MODE
DEPLOY_MODE="${DEPLOY_MODE:-1}"

if [[ "$DEPLOY_MODE" != "1" && "$DEPLOY_MODE" != "2" && "$DEPLOY_MODE" != "3" ]]; then
    error "Неверный выбор режима: $DEPLOY_MODE (ожидается 1, 2 или 3)"
    exit 1
fi

PUBLIC_IP=$(detect_public_ip)

DOMAIN_NAME=""
SERVER_NAMES=""
NGINX_TEMPLATE="https"
SSL_CERTS_DIR="./certs"
LETSENCRYPT_DIR="./certs"
SSL_CERT_PATH="/etc/nginx/certs/fullchain.pem"
SSL_KEY_PATH="/etc/nginx/certs/privkey.pem"
ALLOWED_HOSTS_VAL=""
CORS_ORIGINS_VAL=""
SESSION_COOKIE_SECURE_VAL="True"
CSRF_COOKIE_SECURE_VAL="True"
ACCESS_URL=""
ADD_WWW="no"
LE_EMAIL=""

if [[ "$DEPLOY_MODE" == "1" ]]; then
    title "Режим 1: Домен + Let's Encrypt SSL"
    info "Убедитесь, что A-запись домена указывает на IP этого сервера: ${PUBLIC_IP}"
    echo ""
    read -r -p "Введите домен или поддомен (например, meet.example.com): " DOMAIN_NAME
    DOMAIN_NAME=$(echo "$DOMAIN_NAME" | tr '[:upper:]' '[:lower:]' | sed 's|^https\?://||; s|/.*$||' | tr -d '[:space:]')

    if [[ -z "$DOMAIN_NAME" ]] || ! is_valid_domain "$DOMAIN_NAME"; then
        error "Некорректный домен: '$DOMAIN_NAME'"
        exit 1
    fi

    # Определяем, является ли домен поддоменом (кол-во точек >= 2)
    DOT_COUNT=$(echo "$DOMAIN_NAME" | tr -cd '.' | wc -c)
    if [[ "$DOT_COUNT" -eq 1 ]]; then
        read -r -p "Добавить также www.${DOMAIN_NAME} в SSL и Nginx? (y/N) [N]: " WWW_ANSWER
        if [[ "${WWW_ANSWER:-N}" =~ ^[YyДд]$ ]]; then
            ADD_WWW="yes"
        fi
    else
        info "Обнаружен поддомен (${DOMAIN_NAME}) — www.${DOMAIN_NAME} не добавляется."
    fi

    read -r -p "Email для уведомлений Let's Encrypt (Enter — пропустить): " LE_EMAIL

    NGINX_TEMPLATE="https"
    LETSENCRYPT_DIR="/etc/letsencrypt"
    SSL_CERT_PATH="/etc/letsencrypt/live/${DOMAIN_NAME}/fullchain.pem"
    SSL_KEY_PATH="/etc/letsencrypt/live/${DOMAIN_NAME}/privkey.pem"

    if [[ "$ADD_WWW" == "yes" ]]; then
        SERVER_NAMES="${DOMAIN_NAME} www.${DOMAIN_NAME}"
        ALLOWED_HOSTS_VAL="${DOMAIN_NAME},www.${DOMAIN_NAME},localhost,127.0.0.1"
        CORS_ORIGINS_VAL="https://${DOMAIN_NAME},https://www.${DOMAIN_NAME}"
    else
        SERVER_NAMES="${DOMAIN_NAME}"
        ALLOWED_HOSTS_VAL="${DOMAIN_NAME},localhost,127.0.0.1"
        CORS_ORIGINS_VAL="https://${DOMAIN_NAME}"
    fi
    ACCESS_URL="https://${DOMAIN_NAME}"

elif [[ "$DEPLOY_MODE" == "2" ]]; then
    title "Режим 2: Быстрый старт по IP (самоподписанный HTTPS)"
    info "Определён внешний IP сервера: ${PUBLIC_IP}"
    read -r -p "IP-адрес или хост сервера [${PUBLIC_IP}]: " DOMAIN_NAME
    DOMAIN_NAME="${DOMAIN_NAME:-$PUBLIC_IP}"
    DOMAIN_NAME=$(echo "$DOMAIN_NAME" | sed 's|^https\?://||; s|/.*$||' | tr -d '[:space:]')

    NGINX_TEMPLATE="https"
    SERVER_NAMES="_"
    SSL_CERTS_DIR="./certs"
    LETSENCRYPT_DIR="./certs"
    SSL_CERT_PATH="/etc/nginx/certs/fullchain.pem"
    SSL_KEY_PATH="/etc/nginx/certs/privkey.pem"
    ALLOWED_HOSTS_VAL="${DOMAIN_NAME},${PUBLIC_IP},localhost,127.0.0.1"
    CORS_ORIGINS_VAL="https://${DOMAIN_NAME}"
    ACCESS_URL="https://${DOMAIN_NAME}"

else
    title "Режим 3: HTTP-режим (за внешним прокси или локальный тест)"
    read -r -p "Публичный домен или IP сервера [${PUBLIC_IP}]: " DOMAIN_NAME
    DOMAIN_NAME="${DOMAIN_NAME:-$PUBLIC_IP}"
    DOMAIN_NAME=$(echo "$DOMAIN_NAME" | sed 's|^https\?://||; s|/.*$||' | tr -d '[:space:]')

    read -r -p "Внешний прокси (Cloudflare/Traefik/Caddy) отдаёт сайт по HTTPS? (Y/n) [Y]: " BEHIND_HTTPS
    BEHIND_HTTPS="${BEHIND_HTTPS:-Y}"

    NGINX_TEMPLATE="http"
    SERVER_NAMES="_"
    SSL_CERTS_DIR="./certs"
    LETSENCRYPT_DIR="./certs"
    ALLOWED_HOSTS_VAL="${DOMAIN_NAME},localhost,127.0.0.1"

    if [[ "$BEHIND_HTTPS" =~ ^[YyДд]$ ]]; then
        CORS_ORIGINS_VAL="https://${DOMAIN_NAME},http://${DOMAIN_NAME}"
        SESSION_COOKIE_SECURE_VAL="True"
        CSRF_COOKIE_SECURE_VAL="True"
        ACCESS_URL="https://${DOMAIN_NAME}"
    else
        CORS_ORIGINS_VAL="http://${DOMAIN_NAME},http://localhost,http://127.0.0.1"
        SESSION_COOKIE_SECURE_VAL="False"
        CSRF_COOKIE_SECURE_VAL="False"
        ACCESS_URL="http://${DOMAIN_NAME}"
    fi
fi

###############################################################################
# Интерактивная настройка приложения и TURN-сервера
###############################################################################

title "Параметры приложения Nebula"

# 1. Пароль доступа на сервер и отдельный пароль администратора
read -r -p "Требовать общий пароль для входа на сервер? (Y/n) [Y]: " REQ_PASS_ANS
REQ_PASS_ANS="${REQ_PASS_ANS:-Y}"
REQUIRE_ACCESS_PASSWORD_VAL="True"
DEFAULT_ACCESS_PASSWORD_VAL=""

if [[ "$REQ_PASS_ANS" =~ ^[YyДд]$ ]]; then
    REQUIRE_ACCESS_PASSWORD_VAL="True"
    read -r -p "Пароль для входа на сервер (Enter — сгенерировать надёжный автоматически): " INPUT_ACCESS_PASS
    if [[ -n "$INPUT_ACCESS_PASS" ]]; then
        DEFAULT_ACCESS_PASSWORD_VAL="$INPUT_ACCESS_PASS"
    else
        DEFAULT_ACCESS_PASSWORD_VAL=$(gen_random 14)
        success "Сгенерирован надёжный пароль входа (будет показан в конце установки)"
    fi
else
    REQUIRE_ACCESS_PASSWORD_VAL="False"
    DEFAULT_ACCESS_PASSWORD_VAL=""
    info "Вход на сервер будет открыт без общего пароля (можно включить позже в Настройках)."
fi

echo ""
info "Пароль администратора защищает встроенную панель настроек сервера (смена паролей, лимитов, STUN/TURN)."
read -r -p "Пароль администратора панели настроек (Enter — сгенерировать надёжный автоматически): " INPUT_ADMIN_PASS
if [[ -n "$INPUT_ADMIN_PASS" ]]; then
    DEFAULT_ADMIN_PASSWORD_VAL="$INPUT_ADMIN_PASS"
else
    DEFAULT_ADMIN_PASSWORD_VAL=$(gen_random 16)
    success "Сгенерирован надёжный пароль администратора (будет показан в конце установки)"
fi

# 2. Максимум участников в комнате (2..30)
read -r -p "Максимум участников в комнате по умолчанию (2-30) [12]: " MAX_PARTICIPANTS_VAL
MAX_PARTICIPANTS_VAL="${MAX_PARTICIPANTS_VAL:-12}"
if ! [[ "$MAX_PARTICIPANTS_VAL" =~ ^[0-9]+$ ]] || [[ "$MAX_PARTICIPANTS_VAL" -lt 2 || "$MAX_PARTICIPANTS_VAL" -gt 30 ]]; then
    warning "Некорректное значение '$MAX_PARTICIPANTS_VAL' (допустимо 2..30), установлено значение по умолчанию: 12"
    MAX_PARTICIPANTS_VAL="12"
fi

# 3. Встроенный TURN/TURNS-сервер (Coturn)
echo ""
info "Встроенный TURN/TURNS-сервер (Coturn) обеспечивает стабильные звонки за жёстким NAT, корпоративными файрволами и при троттлинге UDP (TCP + TLS 5349)."
DEFAULT_TURN_ANS="Y"
if [[ "$DEPLOY_MODE" == "3" ]]; then
    DEFAULT_TURN_ANS="N"
fi
read -r -p "Включить встроенный TURN/TURNS-сервер (Coturn)? (Y/n) [${DEFAULT_TURN_ANS}]: " ENABLE_TURN_ANS
ENABLE_TURN_ANS="${ENABLE_TURN_ANS:-$DEFAULT_TURN_ANS}"

ENABLE_TURN="no"
TURN_URLS_VAL=""
TURN_USERNAME_VAL=""
TURN_CREDENTIAL_VAL=""
TURN_EXTERNAL_IP_VAL=""
TURN_REALM_VAL="${DOMAIN_NAME}"
TURN_CERT_PATH_VAL="/etc/coturn/certs/fullchain.pem"
TURN_KEY_PATH_VAL="/etc/coturn/certs/privkey.pem"
COMPOSE_PROFILES_VAL=""

if [[ "$ENABLE_TURN_ANS" =~ ^[YyДд]$ ]]; then
    ENABLE_TURN="yes"
    read -r -p "Внешний IPv4 сервера для TURN [${PUBLIC_IP}]: " TURN_EXTERNAL_IP_VAL
    TURN_EXTERNAL_IP_VAL="${TURN_EXTERNAL_IP_VAL:-$PUBLIC_IP}"

    EXISTING_TURN_USER=$(read_env_value "TURN_USERNAME" ".env")
    EXISTING_TURN_CRED=$(read_env_value "TURN_CREDENTIAL" ".env")
    TURN_USERNAME_VAL="${EXISTING_TURN_USER:-nebula}"
    TURN_CREDENTIAL_VAL="${EXISTING_TURN_CRED:-$(gen_random 24)}"

    TURN_HOST="${DOMAIN_NAME}"
    if [[ "$TURN_HOST" == "localhost" || "$TURN_HOST" == "127.0.0.1" ]]; then
        TURN_HOST="$TURN_EXTERNAL_IP_VAL"
    fi

    if [[ "$DEPLOY_MODE" == "1" ]]; then
        TURN_CERT_PATH_VAL="/etc/letsencrypt/live/${DOMAIN_NAME}/fullchain.pem"
        TURN_KEY_PATH_VAL="/etc/letsencrypt/live/${DOMAIN_NAME}/privkey.pem"
        TURN_URLS_VAL="turns:${TURN_HOST}:5349?transport=tcp,turn:${TURN_HOST}:3478?transport=tcp,turn:${TURN_HOST}:3478?transport=udp"
        success "Coturn будет запущен с TURNS (5349/TCP TLS) + TURN (3478/TCP+UDP) и relay 49152-49252/UDP"
    elif [[ "$DEPLOY_MODE" == "2" ]]; then
        TURN_CERT_PATH_VAL="/etc/coturn/certs/fullchain.pem"
        TURN_KEY_PATH_VAL="/etc/coturn/certs/privkey.pem"
        TURN_URLS_VAL="turns:${TURN_HOST}:5349?transport=tcp,turn:${TURN_HOST}:3478?transport=tcp,turn:${TURN_HOST}:3478?transport=udp"
        success "Coturn будет запущен с TURNS (5349/TCP TLS) + TURN (3478/TCP+UDP) и relay 49152-49252/UDP"
    else
        TURN_URLS_VAL="turn:${TURN_HOST}:3478?transport=tcp,turn:${TURN_HOST}:3478?transport=udp"
        success "Coturn будет запущен на портах 3478 (TCP/UDP) и 49152-49252 (UDP)"
    fi
    COMPOSE_PROFILES_VAL="turn"
fi

###############################################################################
# Подготовка SSL-сертификатов
###############################################################################

mkdir -p "$PROJECT_DIR/certs"

if [[ "$DEPLOY_MODE" == "1" ]]; then
    title "Настройка SSL-сертификата Let's Encrypt"

    if ! command -v certbot >/dev/null 2>&1; then
        info "Установка certbot..."
        apt-get update -qq
        DEBIAN_FRONTEND=noninteractive apt-get install -y -qq certbot
    fi

    # Освобождаем порт 80 на время получения сертификата
    systemctl stop nginx 2>/dev/null || true
    systemctl disable nginx 2>/dev/null || true
    systemctl stop apache2 2>/dev/null || true
    docker compose stop nginx 2>/dev/null || true

    CERT_DOMAINS=(-d "$DOMAIN_NAME")
    if [[ "$ADD_WWW" == "yes" ]]; then
        CERT_DOMAINS+=(-d "www.${DOMAIN_NAME}")
    fi

    EMAIL_ARGS=(--register-unsafely-without-email)
    if [[ -n "$LE_EMAIL" ]]; then
        EMAIL_ARGS=(--email "$LE_EMAIL")
    fi

    if [[ -f "/etc/letsencrypt/live/${DOMAIN_NAME}/fullchain.pem" ]]; then
        info "Сертификат для ${DOMAIN_NAME} уже существует — проверяю актуальность..."
        certbot renew --quiet || true
    else
        info "Получение сертификата Let's Encrypt для ${SERVER_NAMES}..."
        if certbot certonly --standalone "${CERT_DOMAINS[@]}" --non-interactive --agree-tos "${EMAIL_ARGS[@]}"; then
            success "SSL-сертификат Let's Encrypt успешно получен"
        else
            error "Не удалось получить сертификат Let's Encrypt."
            error "Проверьте, что DNS-запись ${DOMAIN_NAME} указывает на ${PUBLIC_IP} и порт 80 открыт."
            exit 1
        fi
    fi

    # Автообновление SSL-сертификатов (перезапускает nginx и coturn при обновлении)
    cat > /etc/cron.d/nebula-certbot-renew << CRONEOF
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin
0 4 1,15 * * root certbot renew --quiet --pre-hook "docker compose -f ${PROJECT_DIR}/docker-compose.yml stop nginx" --post-hook "docker compose -f ${PROJECT_DIR}/docker-compose.yml start nginx && docker compose -f ${PROJECT_DIR}/docker-compose.yml restart coturn 2>/dev/null || true"
CRONEOF
    chmod 644 /etc/cron.d/nebula-certbot-renew
    success "Автообновление SSL настроено (/etc/cron.d/nebula-certbot-renew)"

elif [[ "$DEPLOY_MODE" == "2" ]]; then
    title "Генерация самоподписанного SSL-сертификата"

    if is_ipv4 "$DOMAIN_NAME"; then
        SAN_VALUE="IP:${DOMAIN_NAME}"
    else
        SAN_VALUE="DNS:${DOMAIN_NAME},IP:${PUBLIC_IP}"
    fi

    openssl req -x509 -nodes -days 825 -newkey rsa:2048 \
        -keyout "$PROJECT_DIR/certs/privkey.pem" \
        -out "$PROJECT_DIR/certs/fullchain.pem" \
        -subj "/CN=${DOMAIN_NAME}" \
        -addext "subjectAltName=${SAN_VALUE}" \
        2>/dev/null

    chmod 644 "$PROJECT_DIR/certs/fullchain.pem"
    chmod 600 "$PROJECT_DIR/certs/privkey.pem"
    success "Самоподписанный сертификат создан в ./certs/ (действует 825 дней)"
fi

###############################################################################
# Настройка файрвола (UFW)
###############################################################################

title "Настройка файрвола (UFW)"

if command -v ufw >/dev/null 2>&1; then
    ufw allow 22/tcp >/dev/null 2>&1 || true
    ufw allow 80/tcp >/dev/null 2>&1 || true
    if [[ "$NGINX_TEMPLATE" == "https" ]]; then
        ufw allow 443/tcp >/dev/null 2>&1 || true
    fi
    if [[ "$ENABLE_TURN" == "yes" ]]; then
        ufw allow 3478/tcp >/dev/null 2>&1 || true
        ufw allow 3478/udp >/dev/null 2>&1 || true
        ufw allow 5349/tcp >/dev/null 2>&1 || true
        ufw allow 5349/udp >/dev/null 2>&1 || true
        ufw allow 49152:49252/udp >/dev/null 2>&1 || true
        info "Открыты порты TURN/STUN: 3478, 5349 (TCP/UDP) и 49152-49252 (UDP)"
    fi
    if ! ufw status 2>/dev/null | grep -qi "Status: active"; then
        ufw --force enable >/dev/null 2>&1 || true
    fi
    success "Правила UFW применены"
else
    if [[ "$ENABLE_TURN" == "yes" ]]; then
        warning "UFW не установлен. Убедитесь, что открыты порты 80/443, а также 3478/5349 (TCP/UDP) и 49152-49252 (UDP) для TURN."
    else
        warning "UFW не установлен. Убедитесь, что открыты порты 80 и 443."
    fi
fi

###############################################################################
# Создание файла .env (с бережным сохранением пароля БД и SECRET_KEY)
###############################################################################

title "Создание конфигурации .env"

EXISTING_SECRET=$(read_env_value "SECRET_KEY" ".env")
EXISTING_DB_PASS=$(read_env_value "POSTGRES_PASSWORD" ".env")

if [[ -n "$EXISTING_SECRET" && "$EXISTING_SECRET" != *"change-me"* && "$EXISTING_SECRET" != *"your-super-secret"* ]]; then
    SECRET_KEY_VAL="$EXISTING_SECRET"
    info "Сохранён существующий SECRET_KEY"
else
    SECRET_KEY_VAL=$(gen_random 50)
fi

if [[ -n "$EXISTING_DB_PASS" && "$EXISTING_DB_PASS" != *"change-me"* && "$EXISTING_DB_PASS" != *"your-strong-db"* ]]; then
    DB_PASSWORD_VAL="$EXISTING_DB_PASS"
    info "Сохранён существующий пароль PostgreSQL (данные БД не будут затронуты)"
else
    DB_PASSWORD_VAL=$(gen_random 28)
fi

cat > "$PROJECT_DIR/.env" << EOF
# Сгенерировано мастером deploy.sh ($(date '+%Y-%m-%d %H:%M:%S'))

# Основные настройки
DEBUG=False
SECRET_KEY=${SECRET_KEY_VAL}
DOMAIN_NAME=${DOMAIN_NAME}
USE_SQLITE=False

# База данных PostgreSQL
POSTGRES_DB=nebula_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=${DB_PASSWORD_VAL}
DB_HOST=db
DB_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0

# Настройки приложения
REQUIRE_ACCESS_PASSWORD=${REQUIRE_ACCESS_PASSWORD_VAL}
DEFAULT_ACCESS_PASSWORD=${DEFAULT_ACCESS_PASSWORD_VAL}
DEFAULT_ADMIN_PASSWORD=${DEFAULT_ADMIN_PASSWORD_VAL}
MAX_UPLOAD_MB=20
MAX_PARTICIPANTS_PER_ROOM=${MAX_PARTICIPANTS_VAL}
ROOM_EXPIRY_HOURS=24
SHORT_CODE_LENGTH=6

# Безопасность
ALLOWED_HOSTS=${ALLOWED_HOSTS_VAL}
CORS_ALLOWED_ORIGINS=${CORS_ORIGINS_VAL}
SESSION_COOKIE_SECURE=${SESSION_COOKIE_SECURE_VAL}
CSRF_COOKIE_SECURE=${CSRF_COOKIE_SECURE_VAL}

# WebRTC STUN / TURN / TURNS
STUN_URLS=stun:stun.l.google.com:19302,stun:stun1.l.google.com:19302
TURN_URLS=${TURN_URLS_VAL}
TURN_USERNAME=${TURN_USERNAME_VAL}
TURN_CREDENTIAL=${TURN_CREDENTIAL_VAL}
TURN_EXTERNAL_IP=${TURN_EXTERNAL_IP_VAL}
TURN_REALM=${TURN_REALM_VAL}
TURN_CERT_PATH=${TURN_CERT_PATH_VAL}
TURN_KEY_PATH=${TURN_KEY_PATH_VAL}
COMPOSE_PROFILES=${COMPOSE_PROFILES_VAL}

# SSL / Nginx
NGINX_TEMPLATE=${NGINX_TEMPLATE}
SERVER_NAMES=${SERVER_NAMES}
LETSENCRYPT_DIR=${LETSENCRYPT_DIR}
SSL_CERTS_DIR=${SSL_CERTS_DIR}
SSL_CERT_PATH=${SSL_CERT_PATH}
SSL_KEY_PATH=${SSL_KEY_PATH}
HTTP_PORT=80
HTTPS_PORT=443
EOF

chmod 600 "$PROJECT_DIR/.env"
success "Файл .env создан (права 600)"

###############################################################################
# Сборка и запуск контейнеров
###############################################################################

title "Сборка и запуск Nebula"

info "Загрузка базовых образов и сборка сервисов..."
docker compose down --remove-orphans 2>/dev/null || true
docker compose build
docker compose up -d --remove-orphans

info "Ожидание готовности backend (до 60 сек)..."
BACKEND_READY="no"
for i in $(seq 1 30); do
    if docker compose exec -T backend python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health/', timeout=3)" >/dev/null 2>&1; then
        BACKEND_READY="yes"
        success "Backend готов и отвечает на /api/health/"
        break
    fi
    sleep 2
done

if [[ "$BACKEND_READY" != "yes" ]]; then
    warning "Backend всё ещё запускается (проверьте логи: docker compose logs -f backend)"
fi

###############################################################################
# Опциональное создание суперпользователя Django Admin
###############################################################################

title "Администратор Django Admin (опционально)"

info "Большинство настроек Nebula (пароль, лимит участников, STUN/TURN) доступны прямо в веб-интерфейсе."
read -r -p "Создать также суперпользователя для /admin/? (y/N) [N]: " CREATE_ADMIN_ANS
ADMIN_USER_CREATED=""
ADMIN_PASS_CREATED=""

if [[ "${CREATE_ADMIN_ANS:-N}" =~ ^[YyДд]$ ]]; then
    read -r -p "Имя пользователя Django Admin [admin]: " ADMIN_USERNAME
    ADMIN_USERNAME="${ADMIN_USERNAME:-admin}"
    read -r -p "Пароль Django Admin (Enter — сгенерировать случайно): " ADMIN_PASSWORD
    if [[ -z "$ADMIN_PASSWORD" ]]; then
        ADMIN_PASSWORD=$(gen_random 16)
    fi

    if docker compose exec -T \
        -e "NEBULA_ADMIN_USER=${ADMIN_USERNAME}" \
        -e "NEBULA_ADMIN_PASS=${ADMIN_PASSWORD}" \
        backend python manage.py shell -c "
import os
from django.contrib.auth import get_user_model
User = get_user_model()
u = os.environ['NEBULA_ADMIN_USER']
p = os.environ['NEBULA_ADMIN_PASS']
if not User.objects.filter(username=u).exists():
    User.objects.create_superuser(username=u, email=f'{u}@nebula.local', password=p)
    print('CREATED')
else:
    print('EXISTS')
" 2>/dev/null | grep -q "CREATED"; then
        ADMIN_USER_CREATED="$ADMIN_USERNAME"
        ADMIN_PASS_CREATED="$ADMIN_PASSWORD"
        success "Суперпользователь Django Admin '${ADMIN_USERNAME}' создан"
    else
        info "Пользователь '${ADMIN_USERNAME}' уже существует (или backend ещё не завершил миграции)."
    fi
fi

###############################################################################
# Итоговая сводка
###############################################################################

title "Установка Nebula завершена!"

CURL_FLAGS=(-fsS --max-time 5)
if [[ "$DEPLOY_MODE" == "2" ]]; then
    CURL_FLAGS+=(-k)
fi
if curl "${CURL_FLAGS[@]}" "${ACCESS_URL}/api/health/" >/dev/null 2>&1; then
    success "Проверка API пройдена: ${ACCESS_URL}/api/health/"
else
    info "Проверьте доступность через пару секунд: ${ACCESS_URL}/api/health/"
fi

echo ""
echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "  ${CYAN}Адрес Nebula:${NC}        ${ACCESS_URL}"
echo -e "  ${CYAN}Django Admin:${NC}        ${ACCESS_URL}/admin/"
if [[ "$REQUIRE_ACCESS_PASSWORD_VAL" == "True" ]]; then
    echo -e "  ${CYAN}Пароль входа:${NC}        ${GREEN}${DEFAULT_ACCESS_PASSWORD_VAL}${NC}"
else
    echo -e "  ${CYAN}Пароль входа:${NC}        отключён (свободный вход)"
fi
echo -e "  ${CYAN}Пароль админа:${NC}       ${YELLOW}${DEFAULT_ADMIN_PASSWORD_VAL}${NC} (панель «Настройки»)"
echo -e "  ${CYAN}Лимит в комнате:${NC}     ${MAX_PARTICIPANTS_VAL} участников"
if [[ "$ENABLE_TURN" == "yes" ]]; then
    echo -e "  ${CYAN}TURN/TURNS (Coturn):${NC} включён (${TURN_URLS_VAL})"
else
    echo -e "  ${CYAN}TURN/TURNS (Coturn):${NC} отключён"
fi
if [[ -n "$ADMIN_USER_CREATED" ]]; then
    echo -e "  ${CYAN}Django Admin логин:${NC}  ${ADMIN_USER_CREATED} / ${ADMIN_PASS_CREATED}"
fi
echo -e "${BOLD}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

if [[ "$DEPLOY_MODE" == "2" ]]; then
    echo ""
    warning "Используется самоподписанный SSL-сертификат."
    info "При первом открытии в браузере нажмите «Дополнительно -> Перейти на сайт»."
fi

echo ""
info "Совет: сменить пароль, название сайта, лимиты и STUN/TURN можно в любой момент в панели «Настройки» внутри Nebula."
echo ""
info "Полезные команды управления (из папки ${PROJECT_DIR}):"
echo "  docker compose ps              — статус контейнеров"
echo "  docker compose logs -f         — просмотр логов"
echo "  docker compose restart         — перезапуск сервисов"
echo "  docker compose down            — остановка"
echo "  sudo bash deploy.sh            — обновление или перенастройка"
echo ""
docker compose ps
